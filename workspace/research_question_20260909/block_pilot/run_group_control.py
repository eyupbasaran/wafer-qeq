"""Independent inferred-water-group block control; CPU FP64 only."""
from pathlib import Path
import hashlib
import json
import time
import numpy as np
from scipy import sparse
from scipy.spatial import cKDTree
from scipy.linalg import cho_factor, cho_solve
from scipy.sparse.linalg import LinearOperator, cg

P = Path(__file__).resolve().parent
S = P.parent / 'workload_pilot' / 'water3000_reconstruction_v1'
tstart = time.perf_counter()
A = sparse.load_npz(S/'candidate_hessian_csr.npz')
z = np.load(S/'candidate_vectors.npz',allow_pickle=False)
oxygen = np.flatnonzero(z['atom_types']==1)
hydrogen = np.flatnonzero(z['atom_types']==2)
lengths = np.diag(z['cell'])
positions = np.mod(z['positions'],lengths)
dist,near = cKDTree(positions[oxygen],boxsize=lengths).query(positions[hydrogen],k=2)
counts = np.bincount(near[:,0],minlength=len(oxygen))
unambiguous = bool(np.all(dist[:,0]<1.3) and np.all(dist[:,1]>1.3) and np.all(counts==2))
group_checks = {'all_H_have_unique_O_within_1_3A':unambiguous,'nearest_OH_min':float(dist[:,0].min()),'nearest_OH_max':float(dist[:,0].max()),'second_nearest_OH_min':float(dist[:,1].min()),'O_assigned_H_count_min':int(counts.min()),'O_assigned_H_count_max':int(counts.max()),'interpretation':'Geometrically inferred water groups, not authenticated molecule IDs; nonreactive grouping used only as a numerical control.'}
result = {'schema':'inferred-water-block-control-v1','group_checks':group_checks,'records':[],'matrix_sha256':hashlib.sha256((S/'candidate_hessian_csr.npz').read_bytes()).hexdigest(),'vectors_sha256':hashlib.sha256((S/'candidate_vectors.npz').read_bytes()).hexdigest(),'script_sha256':hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),'caveat':'Reconstructed candidate matrix; no exact trajectory export or chemistry validation, CPU FP64 only. No WSE timing. Local preconditioner SPD is verified; global matrix SPD is not certified here.'}
if unambiguous:
    groups = np.array([[o,*hydrogen[near[:,0]==k].tolist()] for k,o in enumerate(oxygen)])
    assert np.array_equal(np.sort(groups.ravel()),np.arange(A.shape[0]))
    u = (positions[oxygen]/lengths*1024).astype(np.uint64)
    keys = np.zeros(len(oxygen),dtype=np.uint64)
    for bit in range(10):
        for dim in range(3):
            keys |= ((u[:,dim]>>np.uint64(bit))&np.uint64(1))<<np.uint64(3*bit+dim)
    orders={'inferred_water_O_input_order':groups.ravel(),'inferred_water_O_morton':groups[np.argsort(keys,kind='stable')].ravel()}
    for name,order in orders.items():
        B=A[order][:,order].tocsr()
        for bs in [1,3,6,12]:
            begin=time.perf_counter()
            if bs==1:
                diagonal=B.diagonal()
                assert np.all(diagonal>0)
                operator=LinearOperator(B.shape,matvec=lambda v:v/diagonal,dtype=np.float64)
                mineig=float(diagonal.min())
                err=0.0
            else:
                invs=[]
                mineig=np.inf
                err=0.0
                for start in range(0,len(order),bs):
                    C=B[start:start+bs,start:start+bs].toarray()
                    assert np.array_equal(C,C.T)
                    mineig=min(mineig,float(np.linalg.eigvalsh(C)[0]))
                    assert mineig>0
                    inverse=cho_solve(cho_factor(C,lower=True,check_finite=True),np.eye(bs),check_finite=True)
                    assert np.linalg.eigvalsh((inverse+inverse.T)*0.5)[0]>0
                    err=max(err,float(np.max(np.abs(C@inverse-np.eye(bs)))))
                    invs.append(inverse)
                invs=np.array(invs)
                operator=LinearOperator(B.shape,matvec=lambda v:np.einsum('ijk,ik->ij',invs,v.reshape(-1,bs)).reshape(-1),dtype=np.float64)
            prep=time.perf_counter()-begin
            solves=[]
            for tol in ([5e-6,1e-8] if bs in [1,3,12] else [5e-6]):
                for rhsname in ['b_s','b_t']:
                    counter=[0]
                    def callback(x):counter[0]+=1
                    rhs=z[rhsname][order]
                    begin=time.perf_counter()
                    x,info=cg(B,rhs,M=operator,rtol=tol,atol=0.0,maxiter=500,callback=callback)
                    elapsed=time.perf_counter()-begin
                    residual=float(np.linalg.norm(rhs-B@x)/np.linalg.norm(rhs))
                    assert info==0 and residual<=tol
                    solves.append({'rhs':rhsname,'rtol':tol,'iterations':counter[0],'true_relative_residual':residual,'host_seconds':elapsed})
            ownership=[]
            for rows in [6,12]:
                if bs>rows:continue
                halos=[]
                nnzs=[]
                local=[]
                floor=[]
                for start in range(0,len(order),rows):
                    R=B[start:start+rows]
                    cols=R.indices
                    remote=np.unique(cols[(cols<start)|(cols>=start+rows)])
                    halos.append(len(remote));nnzs.append(R.nnz)
                    local.append(np.sum((cols>=start)&(cols<start+rows)))
                    # FP32 value, u16 column, u32 row pointer, both RHS halo, Cholesky factor.
                    factor_entries=rows if bs==1 else rows*(bs+1)//2
                    floor.append(6*R.nnz+4*(rows+1)+8*len(remote)+4*factor_entries)
                ownership.append({'rows_per_owner':rows,'owners':len(order)//rows,'remote_inputs_total':int(sum(halos)),'remote_inputs_max':int(max(halos)),'local_nnz_fraction':float(sum(local)/B.nnz),'row_matrix_storage_max_bytes':int(6*max(nnzs)+4*(rows+1)),'matrix_factor_two_rhs_halo_max_bytes':int(max(floor)),'remaining_from_48KiB_bytes':49152-int(max(floor)),'caveat':'Remaining must also fit code/runtime/routes/owner vectors/scratch; not a fit certificate.'})
            rec={'ordering':name,'block_size':bs,'minimum_block_eigenvalue':mineig,'factor_inverse_error_max':err,'prep_host_seconds':prep,'solves':solves,'ownership':ownership}
            result['records'].append(rec)
            print(name,bs,[(a['rtol'],a['rhs'],a['iterations']) for a in solves],flush=True)
result['host_elapsed_seconds']=time.perf_counter()-tstart
with (P/'inferred_group_results_v1.json').open('x',encoding='utf-8') as f:json.dump(result,f,indent=2)
print('GROUP_CHECKS',group_checks,flush=True)
print('TOTAL_SECONDS',result['host_elapsed_seconds'],flush=True)
