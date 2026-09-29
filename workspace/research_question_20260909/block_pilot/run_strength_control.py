"""Simple standard strength-greedy six-row grouping; CPU falsification control."""
from pathlib import Path
import hashlib
import json
import time
import numpy as np
from scipy import sparse
from scipy.linalg import cho_factor,cho_solve
from scipy.sparse.linalg import cg,LinearOperator

P=Path(__file__).resolve().parent
S=P.parent/'workload_pilot'/'water3000_reconstruction_v1'
t0=time.perf_counter()
A=sparse.load_npz(S/'candidate_hessian_csr.npz')
z=np.load(S/'candidate_vectors.npz',allow_pickle=False)
N=A.shape[0]
diag=A.diagonal()
assert N%6==0 and np.all(diag>0)
available=np.ones(N,dtype=bool)
groups=[]
for _ in range(N//6):
    seed=int(np.flatnonzero(available)[0])
    chosen=[seed]
    available[seed]=False
    scores=np.zeros(N)
    while len(chosen)<6:
        recent=chosen[-1]
        begin,end=A.indptr[recent:recent+2]
        columns=A.indices[begin:end]
        scores[columns]+=np.abs(A.data[begin:end])/np.sqrt(diag[recent]*diag[columns])
        ranked=np.where(available,scores,-np.inf)
        nxt=int(np.argmax(ranked))  # deterministic lowest-index tie break
        assert available[nxt]
        chosen.append(nxt)
        available[nxt]=False
    groups.append(chosen)
groups=np.array(groups)
assert np.array_equal(np.sort(groups.ravel()),np.arange(N))
group_seconds=time.perf_counter()-t0
lengths=np.diag(z['cell'])
# Periodic centroid: unwrap around the group's first atom, then wrap the mean.
gp=z['positions'][groups]
delta=gp-gp[:,:1]
delta-=lengths*np.rint(delta/lengths)
centroid=np.mod((gp[:,:1]+delta).mean(axis=1),lengths)
q=np.floor(centroid/lengths*1024).astype(np.uint64)
key=np.zeros(len(groups),dtype=np.uint64)
for bit in range(10):
    for axis in range(3):
        key |= ((q[:,axis]>>np.uint64(bit))&np.uint64(1))<<np.uint64(3*bit+axis)
orders={'strength_greedy_seed_order':groups.ravel(),'strength_greedy_centroid_morton':groups[np.argsort(key,kind='stable')].ravel()}
records=[]
for name,perm in orders.items():
    B=A[perm][:,perm].tocsr()
    halo=[];floors=[];local=[];wordhops=0;peers=[]
    for owner,start in enumerate(range(0,N,6)):
        row=B[start:start+6]
        c=row.indices
        remote=np.unique(c[(c<start)|(c>=start+6)])
        halo.append(len(remote));local.append(int(np.sum((c>=start)&(c<start+6))))
        floors.append(int(row.nnz*6+7*4+8*len(remote)))
        source_owner=remote//6
        peers.append(len(np.unique(source_owner)))
        wordhops+=int(np.sum(np.abs(source_owner%25-owner%25)+np.abs(source_owner//25-owner//25)))
    for bs in [1,3,6]:
        prepare=time.perf_counter()
        if bs==1:
            D=B.diagonal()
            M=LinearOperator(B.shape,matvec=lambda v:v/D,dtype=np.float64)
            mineig=float(D.min());maxerr=0.0
        else:
            inverse=[];mineig=np.inf;maxerr=0.0
            for begin in range(0,N,bs):
                block=B[begin:begin+bs,begin:begin+bs].toarray()
                eigen=np.linalg.eigvalsh(block)
                mineig=min(mineig,float(eigen[0]))
                assert eigen[0]>0 and np.array_equal(block,block.T)
                inv=cho_solve(cho_factor(block,lower=True),np.eye(bs))
                assert np.linalg.eigvalsh((inv+inv.T)*0.5)[0]>0
                maxerr=max(maxerr,float(np.max(np.abs(block@inv-np.eye(bs)))))
                inverse.append(inv)
            inverse=np.array(inverse)
            M=LinearOperator(B.shape,matvec=lambda v:np.einsum('ijk,ik->ij',inverse,v.reshape(-1,bs)).reshape(-1),dtype=np.float64)
        prep_seconds=time.perf_counter()-prepare
        solves=[]
        for tolerance in [5e-6,1e-8]:
            for rhs_name in ['b_s','b_t']:
                b=z[rhs_name][perm]
                niter=[0]
                def callback(x):niter[0]+=1
                begin=time.perf_counter()
                x,info=cg(B,b,M=M,rtol=tolerance,atol=0.0,maxiter=500,callback=callback)
                seconds=time.perf_counter()-begin
                true_residual=float(np.linalg.norm(B@x-b)/np.linalg.norm(b))
                assert info==0 and true_residual<=tolerance
                solves.append({'rhs':rhs_name,'tolerance':tolerance,'iterations':niter[0],'true_relative_residual':true_residual,'host_seconds':seconds})
        factor_entries=6 if bs==1 else 3*(bs+1)
        record={'ordering':name,'block_size':bs,'solves':solves,'minimum_block_eigenvalue':mineig,'factor_inverse_max_error':maxerr,'preconditioner_prep_host_seconds':prep_seconds,'ownership':{'rows_per_owner':6,'owners':500,'unique_remote_inputs_total':int(sum(halo)),'unique_remote_inputs_max':int(max(halo)),'local_nnz_fraction':float(sum(local)/B.nnz),'mean_remote_owner_count':float(np.mean(peers)),'max_remote_owner_count':int(max(peers)),'max_matrix_factor_two_rhs_halo_bytes':int(max(floors)+4*factor_entries),'remaining_from_48KiB_bytes':int(49152-max(floors)-4*factor_entries),'unicast_manhattan_wordhop_proxy_25x20':wordhops},'ownership_caveat':'Bytes exclude all code, runtime, local vectors, routes, alignment and scratch. Word-hops are a one-copy-per-unique-remote-input unicast proxy, not measured traffic, multicast schedule, or device latency.'}
        records.append(record)
        print(name,bs,[(v['tolerance'],v['rhs'],v['iterations']) for v in solves],record['ownership'],flush=True)
result={'schema':'standard-strength-grouping-control-v1','status':'PASS','matrix_sha256':hashlib.sha256((S/'candidate_hessian_csr.npz').read_bytes()).hexdigest(),'script_sha256':hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),'group_construction':'Lowest unassigned input index seeds each six-row group. Grow by maximal sum of normalized absolute H_ij/sqrt(H_ii H_jj) to existing group; lowest index breaks ties. This is a simple standard heuristic, not a claimed method. No molecular labels.','preprocessing_host_seconds':group_seconds,'group_count':len(groups),'group_order_sha256':hashlib.sha256(groups.astype('<i8').tobytes()).hexdigest(),'records':records,'elapsed_host_seconds':time.perf_counter()-t0,'caveat':'CPU FP64 candidate-reconstruction falsification control only; no exact-export chemistry qualification or WSE execution.'}
with (P/'strength_control_results_v1.json').open('x',encoding='utf-8') as f:json.dump(result,f,indent=2)
print('TOTAL_SECONDS',result['elapsed_host_seconds'],flush=True)
