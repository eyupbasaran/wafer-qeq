"""Fixed host FP64 projected PCG screen; no SDK, network or dense global matrix."""
from pathlib import Path
import argparse
import hashlib
import importlib.util
import json
import math
import os
import subprocess
import sys
import time

import numpy as np
import scipy

HERE=Path(__file__).resolve().parent
OLD=HERE.parent/'exact_source_solver_screen_v1'
CASES=(('identity',1),('identity',6),('atom_morton',6),('strength6_seed',6))
TOLS=(1e-6,1e-8)
HELPERS={'screen.py':'323bf11eef7767dc05b6b675eebea51a91ae76d79c84ec06eba5ceefd1564715',
         'preflight.py':'57a54ded82a63830afeea5e45a90c3d0f29ea8f60e7c7ad66ee09c17d161e1b4',
         'preflight-v1/result.json':'119361a5b27fcf363ec77a0660dc2b824eb2c8ff778ec3e6c8033c4a726160db',
         'preflight-v1/permutations.npz':'b49ccdd6745ff641146f200263993689e3f591d4a7c2133fadc3928305501d23'}


def sha(path):
    h=hashlib.sha256()
    with Path(path).open('rb') as f:
        for data in iter(lambda:f.read(1048576),b''):h.update(data)
    return h.hexdigest()


def require(value,message):
    if not bool(value):raise ValueError(message)


def write_json(path,data):
    with Path(path).open('x',encoding='utf8') as f:json.dump(data,f,indent=2,allow_nan=False)


def helpers():
    for name,digest in HELPERS.items():require(sha(OLD/name)==digest,'Authenticated helper '+name)
    # These authenticated modules only define helpers; their main guards do not run.
    if str(OLD) not in sys.path:sys.path.insert(0,str(OLD))
    spec=importlib.util.spec_from_file_location('preserved_scalar_screen',OLD/'screen.py')
    mod=importlib.util.module_from_spec(spec);spec.loader.exec_module(mod)
    return mod


def project(v):
    v=np.asarray(v,dtype=np.float64)
    require(v.ndim==1 and len(v)>0 and np.isfinite(v).all(),'Projection finite vector')
    return v-math.fsum(v)/len(v)


def constrained_inverse(apply,n):
    w=np.asarray(apply(np.ones(n)),dtype=np.float64)
    d=math.fsum(w)
    require(w.shape==(n,) and np.isfinite(w).all() and math.isfinite(d) and d>0,'Positive finite constraint denominator')
    def action(r):
        y=apply(r)
        return y-w*(math.fsum(y)/d)
    return action,w,d


def observed_projected_cg(matrix,chi,apply,tol,maxiter=500,state=None):
    require(0<tol<1 and isinstance(maxiter,int) and maxiter>0,'Positive fixed tolerance/cap')
    n=len(chi)
    require(matrix.shape==(n,n),'Matrix/vector shape')
    state={} if state is None else state
    q=np.zeros(n,dtype=np.float64)
    r=-project(chi)
    denominator=float(np.linalg.norm(r))
    counters={'initial_H_applications':0,'krylov_H_applications':0,'true_check_H_applications':0,
              'initial_orthogonal_projections':1,'operator_output_projections':0,
              'q_reprojections':0,'r_reprojections':0,'p_reprojections':0,'residual_replacements':0,
              'preconditioner_base_setup_actions':1,'constrained_preconditioner_actions':0,
              'constraint_sums_setup':1,'constraint_sums_recurrence':0,'completed_updates':0}
    vector_names=('q','r','p','Hp','PHp','z')
    scalar_names=('rho','alpha','beta','pHp','pPHp','p_norm2','recursive_eta','q_sum','r_sum','p_sum','z_sum')
    trace={k:[] for k in vector_names+scalar_names}
    trace['q'].append(q.copy());trace['r'].append(r.copy())
    trace['recursive_eta'].append(1. if denominator else 0.)
    trace['q_sum'].append(0.);trace['r_sum'].append(math.fsum(r))
    state.update(trace=trace,counters=counters,last_q=q.copy())
    C,w,d=constrained_inverse(apply,n)
    state.update(w=w,d=d)
    if denominator==0:return q,trace,counters,{'reason':'EXACT_ZERO_PROJECTED_RHS','recursive_eta':0.,'denominator':0.}
    def prec(residual):
        counters['constrained_preconditioner_actions']+=1
        counters['constraint_sums_recurrence']+=1
        z=C(residual);rho=float(np.dot(residual,z))
        trace['z'].append(z.copy());trace['rho'].append(rho);trace['z_sum'].append(math.fsum(z))
        require(np.isfinite(z).all() and math.isfinite(rho) and rho>0,'Nonpositive/nonfinite r^T C r')
        return z,rho
    z,rho=prec(r);p=z.copy()
    reason='MAXITER'
    for iteration in range(maxiter):
        trace['p'].append(p.copy());trace['p_sum'].append(math.fsum(p))
        a=matrix@p;counters['krylov_H_applications']+=1
        trace['Hp'].append(a.copy())
        pp=float(np.dot(p,p));php=float(np.dot(p,a))
        trace['pHp'].append(php);trace['p_norm2'].append(pp)
        require(np.isfinite(a).all() and math.isfinite(php) and pp>0 and php>0,'Nonpositive/nonfinite p^T H p')
        v=project(a);counters['operator_output_projections']+=1
        trace['PHp'].append(v.copy())
        curvature=float(np.dot(p,v));trace['pPHp'].append(curvature)
        require(math.isfinite(curvature) and curvature>0,'Nonpositive/nonfinite p^T P H p')
        alpha=rho/curvature;trace['alpha'].append(alpha)
        q=q+alpha*p;r=r-alpha*v
        require(np.isfinite(q).all() and np.isfinite(r).all(),'Nonfinite completed iterate')
        counters['completed_updates']+=1
        trace['q'].append(q.copy());trace['r'].append(r.copy())
        trace['q_sum'].append(math.fsum(q));trace['r_sum'].append(math.fsum(r))
        state['last_q']=q.copy()
        eta=float(np.linalg.norm(r)/denominator);trace['recursive_eta'].append(eta)
        if eta<=tol:reason='RECURSIVE_TARGET';break
        if iteration+1==maxiter:break
        z,newrho=prec(r)
        beta=newrho/rho;trace['beta'].append(beta)
        p=z+beta*p;rho=newrho
    return q,trace,counters,{'reason':reason,'recursive_eta':trace['recursive_eta'][-1],'denominator':denominator}


def case_name(order,block,tol):return f'{order}_b{block}_eta{tol:.0e}'.replace('-','m')


def trace_arrays(state):
    out={key:np.asarray(value,dtype=np.float64) for key,value in state.get('trace',{}).items()}
    if 'w' in state:out['constraint_w']=state['w'];out['constraint_d']=np.asarray(state['d'])
    if 'last_q' in state:out['last_q_permuted']=state['last_q']
    return out


def run_case(args):
    out=args.output_dir;out.mkdir(exist_ok=False)
    started=time.perf_counter();state={}
    result={'schema':'projected-source-cg-case-v1','status':'FAIL','ordering':args.order,'block_size':args.block,
            'eta_target':args.tol,'maxiter':500,'charge_sum_abs_gate':1e-10,'initial_guess':'neutral zero',
            'preconditioner':'C=B-(B1)(B1)^T/(1^TB1)','numpy_version':np.__version__,'scipy_version':scipy.__version__,
            'script_sha256':sha(Path(__file__)),'performance_result':None}
    try:
        require((args.order,args.block) in CASES and args.tol in TOLS,'Fixed case contract')
        old=helpers();h,_,vectors,_,ref,paths=old.load_inputs()
        with np.load(OLD/'preflight-v1/permutations.npz',allow_pickle=False) as z:perm=z[args.order]
        require(np.array_equal(np.sort(perm),np.arange(len(perm))),'Permutation exact cover')
        hp=h[perm][:,perm].tocsr();chi=vectors['raw_atom_values'][:,0]
        apply,pinfo=old.make_preconditioner(hp,args.block,args.order)
        result['base_preconditioner']=pinfo
        xp,trace,counts,stop=observed_projected_cg(hp,chi[perm],apply,args.tol,state=state)
        require(stop['denominator']>0,'Source projected RHS must be nonzero')
        q=np.empty_like(xp);q[perm]=xp
        raw=h@q+chi;counts['true_check_H_applications']+=1
        true=project(raw);true_denom=float(np.linalg.norm(project(chi)))
        counts.update(true_stationarity_projections=1,true_denominator_projections=1,total_H_applications=counts['krylov_H_applications']+1)
        eta=float(np.linalg.norm(true)/true_denom);neutral=abs(math.fsum(q));error=q-ref['q_kkt']
        data=trace_arrays(state)
        data.update(permutation=perm,solution_original_order=q,true_stationarity_original_order=true,
                    raw_gradient_original_order=raw,reference_charge_error_original_order=error)
        with (out/'vectors.npz').open('xb') as f:np.savez_compressed(f,**data)
        result.update(stop=stop,counts=counts,iterations=counts['completed_updates'],true_eta=eta,
                      true_stationarity_linf=float(np.max(np.abs(true))),charge_sum_abs=neutral,
                      q_error_reference_max_abs=float(np.max(np.abs(error))),
                      q_error_reference_rms=float(np.sqrt(np.mean(error**2))),
                      lambda_value=-math.fsum(raw)/len(raw),
                      maximum_trace_charge_sum_abs=max(abs(x) for x in trace['q_sum']),
                      minimum_pHp=min(trace['pHp']),minimum_pPHp=min(trace['pPHp']),minimum_rCr=min(trace['rho']),
                      vectors_sha256=sha(out/'vectors.npz'),constraint_denominator=state['d'],
                      input_hashes={str(p):digest for p,digest in paths.items()},helper_hashes=HELPERS)
        for path,digest in paths.items():require(sha(path)==digest,'Preserved source changed')
        for name,digest in HELPERS.items():require(sha(OLD/name)==digest,'Preserved helper changed')
        result['status']='PASS' if stop['reason']=='RECURSIVE_TARGET' and eta<=args.tol and neutral<=1e-10 else 'FAIL_TRUE_TARGET_OR_NEUTRALITY_OR_CAP'
    except Exception as exc:
        result['exception']=type(exc).__name__+': '+str(exc)
        if state:
            with (out/'partial-vectors.npz').open('xb') as f:np.savez_compressed(f,**trace_arrays(state))
            result.update(partial_vectors_sha256=sha(out/'partial-vectors.npz'),counts=state.get('counters'))
    result['host_elapsed_seconds']=time.perf_counter()-started
    write_json(out/'result.json',result)
    print(json.dumps({k:result.get(k) for k in ('status','ordering','block_size','eta_target','iterations','true_eta','q_error_reference_max_abs','exception')}),flush=True)
    return 0 if result['status']=='PASS' else 1


def run_batch(out):
    out.mkdir(exist_ok=False)
    sequence=[(order,block,tol) for order,block in CASES for tol in TOLS]
    manifest={'schema':'projected-source-eight-case-screen-v1','status':'RUNNING','case_timeout_seconds':120,
              'batch_timeout_seconds':900,'script_sha256':sha(Path(__file__)),'plan_sha256':sha(HERE/'PLAN.md'),
              'case_sequence':[case_name(*c) for c in sequence],'thread_environment':
              {'OPENBLAS_NUM_THREADS':'1','OMP_NUM_THREADS':'1','MKL_NUM_THREADS':'1'},'cases':[],'performance_result':None}
    write_json(out/'intent.json',manifest)
    env=dict(os.environ);env.update(manifest['thread_environment'])
    start=time.perf_counter()
    for order,block,tol in sequence:
        name=case_name(order,block,tol);record={'name':name,'ordering':order,'block_size':block,'eta_target':tol}
        remaining=900-(time.perf_counter()-start)
        if remaining<=0:record['status']='NOT_STARTED_BATCH_CAP';manifest['cases'].append(record);continue
        capture=out/(name+'-capture');capture.mkdir(exist_ok=False)
        argv=[sys.executable,'-B',str(Path(__file__).resolve()),'case','--order',order,'--block',str(block),
              '--tol',str(tol),'--output-dir',str(out/name)]
        with (capture/'stdout.txt').open('xb') as stdout,(capture/'stderr.txt').open('xb') as stderr:
            try:
                process=subprocess.run(argv,stdout=stdout,stderr=stderr,env=env,timeout=min(120,remaining),check=False)
                record['exit_code']=process.returncode;path=out/name/'result.json'
                record['status']=json.loads(path.read_bytes())['status'] if path.exists() else 'FAIL_NO_RESULT'
                if path.exists():record['result_sha256']=sha(path)
            except subprocess.TimeoutExpired:record.update(status='TIMEOUT',exit_code=124)
        write_json(capture/'result.json',record);manifest['cases'].append(record)
        print(name,record['status'],flush=True)
    manifest['status']='PASS_ALL_8' if all(c['status']=='PASS' for c in manifest['cases']) else 'COMPLETE_WITH_FAILED_OR_UNRUN_CASES'
    manifest['host_elapsed_seconds']=time.perf_counter()-start
    write_json(out/'batch.json',manifest)
    return 0 if manifest['status']=='PASS_ALL_8' else 1


def main():
    p=argparse.ArgumentParser();sub=p.add_subparsers(dest='mode',required=True)
    c=sub.add_parser('case');c.add_argument('--order',required=True);c.add_argument('--block',type=int,required=True)
    c.add_argument('--tol',type=float,required=True);c.add_argument('--output-dir',type=Path,required=True)
    b=sub.add_parser('batch');b.add_argument('--output-dir',type=Path,required=True)
    args=p.parse_args()
    return run_case(args) if args.mode=='case' else run_batch(args.output_dir)


if __name__=='__main__':raise SystemExit(main())
