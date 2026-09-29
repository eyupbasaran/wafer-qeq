"""Fixed host-only exact-source replication. No dense global matrix or SDK."""
from pathlib import Path
import argparse
import hashlib
import json
import math
import os
import subprocess
import sys
import time

import numpy as np
import scipy
from scipy.linalg import cho_factor, cho_solve, solve_triangular
from scipy.sparse.linalg import LinearOperator, cg

from preflight import HERE, SOURCE, load_inputs, require, sha

PREFLIGHT_SHA='119361a5b27fcf363ec77a0660dc2b824eb2c8ff778ec3e6c8033c4a726160db'
PERMUTATIONS_SHA='b49ccdd6745ff641146f200263993689e3f591d4a7c2133fadc3928305501d23'
ORDERS=('identity','atom_morton','strength6_seed')
BLOCKS=(1,3,6)
TOLERANCES=(1e-6,1e-8)
RHS=('s','t_raw')


def make_preconditioner(matrix,block_size,ordering):
    n=matrix.shape[0]
    require(block_size in BLOCKS and n%block_size==0,'Fixed block size')
    require(ordering in ORDERS,'Fixed ordering')
    diagonal=matrix.diagonal()
    require(np.isfinite(diagonal).all() and np.all(diagonal>0),'Positive finite diagonal')
    if block_size==1:
        return lambda x:x/diagonal,{'kind':'Jacobi','minimum_block_eigenvalue':float(diagonal.min()),
            'minimum_inverse_block_eigenvalue':float((1/diagonal).min()),'cholesky_all_pass':True,
            'maximum_block_asymmetry':0.,'maximum_inverse_asymmetry':0.,'maximum_inverse_residual':0.}
    inverse=np.empty((n//block_size,block_size,block_size),dtype=np.float64)
    eye=np.eye(block_size)
    mineig=np.inf;mininv=np.inf;maxres=0.;maxasym=0.;maxiasym=0.
    for index,start in enumerate(range(0,n,block_size)):
        # Only r-by-r diagonal blocks are made dense; r is at most six.
        block=matrix[start:start+block_size,start:start+block_size].toarray()
        require(np.array_equal(block,block.T),'Small block exact symmetry')
        mineig=min(mineig,float(np.linalg.eigvalsh(block)[0]))
        require(mineig>0,'Small block numerical positivity')
        if ordering=='strength6_seed':
            inv=cho_solve(cho_factor(block,lower=True),eye)
            kind='cached inverse from cho_factor/cho_solve, matching old strength control'
        else:
            L=np.linalg.cholesky(block)
            Linv=solve_triangular(L,eye,lower=True,check_finite=False)
            inv=Linv.T@Linv
            kind='cached inverse L^-T L^-1, matching old identity/Morton pilot'
        mininv=min(mininv,float(np.linalg.eigvalsh((inv+inv.T)*0.5)[0]))
        require(mininv>0,'Inverse block numerical positivity')
        maxres=max(maxres,float(np.max(np.abs(block@inv-eye))))
        maxasym=max(maxasym,float(np.max(np.abs(block-block.T))))
        maxiasym=max(maxiasym,float(np.max(np.abs(inv-inv.T))))
        inverse[index]=inv
    return lambda x:np.einsum('bij,bj->bi',inverse,x.reshape(-1,block_size)).reshape(-1),{
        'kind':kind,'minimum_block_eigenvalue':mineig,'minimum_inverse_block_eigenvalue':mininv,
        'cholesky_all_pass':True,'maximum_block_asymmetry':maxasym,
        'maximum_inverse_asymmetry':maxiasym,'maximum_inverse_residual':maxres}


def observed_cg(matrix,b,apply,rtol,maxiter=500,audit_state=None):
    curvature=[];rayleigh=[];preconditioned=[];iterations=[0]
    state={} if audit_state is None else audit_state
    state.update(curvature=curvature,rayleigh=rayleigh,preconditioned=preconditioned,iterations=iterations)
    def mv(p):
        q=matrix@p
        pp=float(np.dot(p,p));pq=float(np.dot(p,q))
        curvature.append(pq)
        rayleigh.append(pq/pp if pp else 0.)
        require(np.isfinite(q).all() and np.isfinite(pq) and pp>0 and pq>0,'Nonpositive/nonfinite encountered p^T H p')
        return q
    def pmv(r):
        z=apply(r)
        rz=float(np.dot(r,z));preconditioned.append(rz)
        require(np.isfinite(z).all() and np.isfinite(rz) and rz>0,'Nonpositive/nonfinite encountered r^T M^-1 r')
        return z
    def callback(x):
        iterations[0]+=1
        state['last_completed_iterate']=x.copy()
        require(np.isfinite(x).all(),'Nonfinite CG iterate')
    op=LinearOperator(matrix.shape,matvec=mv,dtype=np.float64)
    M=LinearOperator(matrix.shape,matvec=pmv,dtype=np.float64)
    x,info=cg(op,b,x0=None,M=M,rtol=rtol,atol=0.,maxiter=maxiter,callback=callback)
    require(iterations[0]==len(curvature)==len(preconditioned),'Expected SciPy zero-start CG call accounting')
    return x,{'cg_info':int(info),'iterations':iterations[0],
        'krylov_operator_calls':len(curvature),'preconditioner_calls':len(preconditioned),
        'initial_residual_operator_calls':0,'zero_start_initial_residual':'r=b; SciPy skips H*0',
        'encountered_curvatures_positive':all(c>0 for c in curvature),
        'minimum_encountered_pHp':min(curvature,default=None),
        'minimum_encountered_rayleigh_quotient':min(rayleigh,default=None),
        'minimum_encountered_rM_inv_r':min(preconditioned,default=None)}, {
        'p_H_p':np.asarray(curvature),'p_H_p_over_p_p':np.asarray(rayleigh),
        'r_M_inv_r':np.asarray(preconditioned)}


def case_name(order,block,tol,rhs):
    return f'{order}_b{block}_tol{tol:.0e}_{rhs}'.replace('-','m')


def run_case(args):
    output=args.output_dir
    output.mkdir(exist_ok=False)
    record={'schema':'fixed-exact-source-scalar-cg-case-v1','status':'FAIL','ordering':args.order,
        'block_size':args.block,'rtol':args.tol,'atol':0.,'maxiter':500,'rhs':args.rhs,'initial_guess':'zero',
        'numpy_version':np.__version__,'scipy_version':scipy.__version__,'script_sha256':sha(Path(__file__)),
        'label':'strength6_split_r3' if args.order=='strength6_seed' and args.block==3 else args.order,
        'performance_result':None}
    started=time.perf_counter()
    audit_state={}
    try:
        require(args.order in ORDERS and args.block in BLOCKS and args.tol in TOLERANCES and args.rhs in RHS,'Case outside fixed plan')
        require(sha(HERE/'preflight-v1/result.json')==PREFLIGHT_SHA,'Preflight identity')
        require(sha(HERE/'preflight-v1/permutations.npz')==PERMUTATIONS_SHA,'Permutation bundle identity')
        h,_,vectors,_,ref,paths=load_inputs()
        with np.load(HERE/'preflight-v1/permutations.npz',allow_pickle=False) as z:perm=z[args.order]
        require(np.array_equal(np.sort(perm),np.arange(h.shape[0])),'Permutation cover')
        B=h[perm][:,perm].tocsr()
        a=vectors['raw_atom_values'];rhs_index=0 if args.rhs=='s' else 1
        b=a[:,6+rhs_index][perm]
        prepare=time.perf_counter();apply,pinfo=make_preconditioner(B,args.block,args.order)
        record['preconditioner']=pinfo
        record['preconditioner_host_seconds']=time.perf_counter()-prepare
        begin=time.perf_counter();xp,counts,trace=observed_cg(B,b,apply,args.tol,audit_state=audit_state)
        record['solve_host_seconds']=time.perf_counter()-begin
        x=np.empty_like(xp);x[perm]=xp
        # One explicit canonical source residual product, outside CG accounting.
        residual=a[:,6+rhs_index]-h@x
        relative=float(np.linalg.norm(residual)/np.linalg.norm(a[:,6+rhs_index]))
        expected=ref['s'] if args.rhs=='s' else ref['t_raw']
        error=x-expected
        with (output/'vectors.npz').open('xb') as handle:
            np.savez_compressed(handle,solution_original_order=x,true_residual_original_order=residual,**trace)
        record.update(counts,true_relative_residual=relative,true_residual_linf=float(np.max(np.abs(residual))),
            audit_residual_operator_calls=1,
            solution_reference_error_linf=float(np.max(np.abs(error))),
            solution_reference_error_relative_l2=float(np.linalg.norm(error)/np.linalg.norm(expected)),
            vectors_sha256=sha(output/'vectors.npz'),
            permutation_sha256=hashlib.sha256(perm.astype('<i8').tobytes()).hexdigest(),
            source_matrix_sha256=paths[SOURCE/'validation-v1/source_hessian_csr.npz'],
            source_vectors_sha256=paths[SOURCE/'validation-v1/source_vectors.npz'])
        for path,digest in paths.items():require(sha(path)==digest,'Preserved input changed')
        record['status']='PASS' if counts['cg_info']==0 and relative<=args.tol else 'FAIL_TRUE_RESIDUAL_OR_CG'
    except Exception as error:
        record['exception']=type(error).__name__+': '+str(error)
        if audit_state:
            partial={key:np.asarray(audit_state[key]) for key in ('curvature','rayleigh','preconditioned','iterations')}
            if 'last_completed_iterate' in audit_state:partial['last_completed_iterate_permuted']=audit_state['last_completed_iterate']
            with (output/'partial-vectors.npz').open('xb') as handle:np.savez_compressed(handle,**partial)
            record['partial_vectors_sha256']=sha(output/'partial-vectors.npz')
    record['elapsed_host_seconds']=time.perf_counter()-started
    with (output/'result.json').open('x',encoding='utf8') as handle:json.dump(record,handle,indent=2,allow_nan=False)
    print(json.dumps({k:record.get(k) for k in ('status','ordering','block_size','rtol','rhs','iterations','true_relative_residual','exception')}),flush=True)
    return 0 if record['status']=='PASS' else 1


def run_batch(output):
    output.mkdir(exist_ok=False)
    cases=[(o,b,t,r) for o in ORDERS for b in BLOCKS for t in TOLERANCES for r in RHS]
    manifest={'schema':'exact-source-fixed-36-solve-screen-v1','status':'RUNNING','planned_scalar_cases':36,
        'maxiter':500,'per_scalar_case_timeout_seconds':120,'batch_timeout_seconds':900,
        'source_script_sha256':sha(Path(__file__)),'preflight_sha256':PREFLIGHT_SHA,
        'case_sequence':[case_name(*c) for c in cases],
        'thread_environment':{'OPENBLAS_NUM_THREADS':'1','OMP_NUM_THREADS':'1','MKL_NUM_THREADS':'1'},
        'performance_result':None,'cases':[]}
    with (output/'intent.json').open('x',encoding='utf8') as handle:json.dump(manifest,handle,indent=2)
    env=dict(os.environ);env.update(manifest['thread_environment'])
    start=time.perf_counter()
    for order,block,tol,rhs in cases:
        name=case_name(order,block,tol,rhs)
        remaining=900-(time.perf_counter()-start)
        record={'name':name,'ordering':order,'block_size':block,'rtol':tol,'rhs':rhs}
        if remaining<=0:
            record['status']='NOT_STARTED_BATCH_CAP';manifest['cases'].append(record);continue
        capture=output/(name+'-capture');capture.mkdir(exist_ok=False)
        argv=[sys.executable,'-B',str(Path(__file__).resolve()),'case','--order',order,'--block',str(block),
              '--tol',str(tol),'--rhs',rhs,'--output-dir',str(output/name)]
        began=time.perf_counter()
        with (capture/'stdout.txt').open('xb') as stdout,(capture/'stderr.txt').open('xb') as stderr:
            try:
                done=subprocess.run(argv,stdout=stdout,stderr=stderr,timeout=min(120,remaining),env=env,check=False)
                record['exit_code']=done.returncode
                path=output/name/'result.json'
                record['status']=json.loads(path.read_bytes())['status'] if path.is_file() else 'FAIL_NO_RESULT'
                if path.is_file():record['result_sha256']=sha(path)
            except subprocess.TimeoutExpired:
                record.update(exit_code=124,status='TIMEOUT')
        record['case_host_wall_seconds']=time.perf_counter()-began
        manifest['cases'].append(record)
        with (capture/'result.json').open('x',encoding='utf8') as handle:json.dump(record,handle,indent=2)
        print(name,record['status'],flush=True)
    manifest['status']='PASS_ALL_36' if all(c['status']=='PASS' for c in manifest['cases']) else 'COMPLETE_WITH_FAILED_OR_UNRUN_CASES'
    manifest['elapsed_host_seconds']=time.perf_counter()-start
    with (output/'batch.json').open('x',encoding='utf8') as handle:json.dump(manifest,handle,indent=2,allow_nan=False)
    return 0 if manifest['status']=='PASS_ALL_36' else 1


def main():
    parser=argparse.ArgumentParser()
    sub=parser.add_subparsers(dest='mode',required=True)
    case=sub.add_parser('case')
    case.add_argument('--order',required=True);case.add_argument('--block',type=int,required=True)
    case.add_argument('--tol',type=float,required=True);case.add_argument('--rhs',required=True)
    case.add_argument('--output-dir',type=Path,required=True)
    batch=sub.add_parser('batch');batch.add_argument('--output-dir',type=Path,required=True)
    args=parser.parse_args()
    return run_case(args) if args.mode=='case' else run_batch(args.output_dir)


if __name__=='__main__':raise SystemExit(main())
