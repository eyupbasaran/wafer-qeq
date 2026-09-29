"""Fixed ordinary two-auxiliary-system PCG control, no network/SDK."""
from pathlib import Path
import argparse
import csv
import importlib.util
import json
import math
import os
import subprocess
import sys
import time
import numpy as np
from scipy import sparse

HERE=Path(__file__).resolve().parent
SHARED=HERE.parent/'fp32_projected_stability_v1'
PREP=SHARED/'preparation-v1'
SHARED_SHA='5a114af6b3ab8922e0e63828dd06308b507e2db0a267a3f75a57c69fbdeb3f2c'
PREP_SHA='97ef3d3e3b2031d24da677e7a76dd144f0f84a9c6c7a67b23726b108f901c9c1'
PRECONDS=('jacobi','strength6');ARMS=('fp32','fp64_scalar');TOLS=(1e-4,1e-6,1e-8);RHS=('s','t_raw')


def sha(path):
    import hashlib
    h=hashlib.sha256()
    with Path(path).open('rb') as f:
        for data in iter(lambda:f.read(1048576),b''):h.update(data)
    return h.hexdigest()


def require(v,msg):
    if not bool(v):raise ValueError(msg)


def write_json(path,data):
    with Path(path).open('x',encoding='utf8') as f:json.dump(data,f,indent=2,allow_nan=False)


def shared():
    path=SHARED/'fp32_screen.py';require(sha(path)==SHARED_SHA,'Frozen arithmetic helper')
    spec=importlib.util.spec_from_file_location('shared_fp32_arithmetic',path)
    mod=importlib.util.module_from_spec(spec);spec.loader.exec_module(mod)
    return mod


def load_inputs():
    require(sha(PREP/'result.json')==PREP_SHA,'Preparation metadata identity')
    meta=json.loads((PREP/'result.json').read_bytes());require(meta['status']=='PASS_FROZEN_PREPARATION','Preparation gate')
    require(sha(PREP/'h32_csr.npz')==meta['h32_sha256'] and sha(PREP/'arrays.npz')==meta['arrays_sha256'],'Prepared arrays identity')
    for path,digest in meta['input_hashes'].items():require(sha(path)==digest,'Preserved source identity')
    H=sparse.load_npz(PREP/'h32_csr.npz')
    with np.load(PREP/'arrays.npz',allow_pickle=False) as z:arrays={name:z[name] for name in z.files}
    return H,arrays,meta


def finish_identity(meta):
    require(sha(PREP/'result.json')==PREP_SHA and sha(PREP/'h32_csr.npz')==meta['h32_sha256'] and sha(PREP/'arrays.npz')==meta['arrays_sha256'],'Prepared evidence changed')
    require(sha(SHARED/'fp32_screen.py')==SHARED_SHA,'Shared arithmetic changed')
    for path,digest in meta['input_hashes'].items():require(sha(path)==digest,'Preserved source changed')


def iterate(H,b,B,perm,arm,tol,maxiter=500,state=None):
    require(H.dtype==b.dtype==B.dtype==np.float32 and 0<tol<1 and maxiter>0,'FP32 case contract')
    helper=shared();a=helper.Arithmetic(arm);R=a.R
    state={} if state is None else state
    trace={k:[] for k in ('x','r','p','Hp','z','rho','alpha','beta','pHp','recursive_eta')}
    count={'completed_updates':0,'initial_H_applications':0,'krylov_H_applications':0,
           'inverse_actions':0,'true_residual_H_applications':0,'recurrence_projections':0,
           'residual_replacements':0,'restarts':0}
    x=np.zeros_like(b);r=b.copy();den=a.norm(b)
    trace['x'].append(x.copy());trace['r'].append(r.copy());trace['recursive_eta'].append(R(1) if den else R(0))
    state.update(trace=trace,counts=count,R=R,last_x=x.copy(),denominator=den)
    require(np.isfinite(den),'Finite norm denominator')
    if den==0:return x,{'reason':'EXACT_ZERO_RHS','recursive_eta':0.},state
    def prec(v):
        z=helper.apply_base(B,perm,v);count['inverse_actions']+=1
        rho=a.dot(v,z);trace['z'].append(z.copy());trace['rho'].append(rho)
        require(np.isfinite(z).all() and np.isfinite(rho) and rho>0,'Nonpositive/nonfinite r^T B r')
        return z,rho
    z,rho=prec(r);p=z.copy();reason='MAXITER'
    for i in range(maxiter):
        trace['p'].append(p.copy());v=H@p;count['krylov_H_applications']+=1;trace['Hp'].append(v.copy())
        require(v.dtype==np.float32,'FP32 CSR output contract')
        pv=a.dot(p,v);trace['pHp'].append(pv)
        require(np.isfinite(v).all() and np.isfinite(pv) and pv>0,'Nonpositive/nonfinite p^T H p')
        alpha=a.div(rho,pv);trace['alpha'].append(alpha)
        x=np.add(x,np.multiply(np.float32(alpha),p,dtype=np.float32),dtype=np.float32)
        r=np.subtract(r,np.multiply(np.float32(alpha),v,dtype=np.float32),dtype=np.float32)
        require(np.isfinite(x).all() and np.isfinite(r).all(),'Nonfinite iterate')
        count['completed_updates']+=1;trace['x'].append(x.copy());trace['r'].append(r.copy());state['last_x']=x.copy()
        eta=a.div(a.norm(r),den);trace['recursive_eta'].append(eta);require(np.isfinite(eta),'Nonfinite recursive ratio')
        if float(eta)<=tol:reason='RECURSIVE_TARGET';break
        if i+1==maxiter:break
        z,rhon=prec(r);beta=a.div(rhon,rho);trace['beta'].append(beta)
        p=np.add(z,np.multiply(np.float32(beta),p,dtype=np.float32),dtype=np.float32);rho=rhon
    return x,{'reason':reason,'recursive_eta':float(trace['recursive_eta'][-1])},state


def trace_arrays(state):
    output={}
    for key,values in state.get('trace',{}).items():
        output[key]=np.asarray(values,dtype=np.float32 if key in ('x','r','p','Hp','z') else state['R'])
    for key in ('last_x','denominator'):
        if key in state:output[key]=np.asarray(state[key])
    return output


def true_residual(H,b,x):
    residual=b.astype(float)-H.astype(float)@x.astype(float)
    den=float(np.linalg.norm(b.astype(float)))
    return residual,float(np.linalg.norm(residual)/den) if den else float(np.linalg.norm(residual))


def classify(reason,true_relative,target):
    if reason=='RECURSIVE_TARGET':return 'VERIFIED_TRUE_RHS_TARGET' if true_relative<=target else 'RECURSIVE_TARGET_TRUE_RHS_FAIL'
    return 'ITERATION_CAP' if reason=='MAXITER' else reason


def reconstruct(s,t,arm):
    require(s.dtype==t.dtype==np.float32 and s.shape==t.shape,'FP32 auxiliary endpoints')
    a=shared().Arithmetic(arm);den=a.sum(t);ss=a.sum(s)
    require(np.isfinite(den) and den!=0 and np.isfinite(ss),'Finite nonzero neutrality denominator')
    u=a.div(ss,den);u32=np.float32(u)
    q=np.subtract(s,np.multiply(u32,t,dtype=np.float32),dtype=np.float32)
    require(np.isfinite(q).all() and np.isfinite(u),'Finite reconstructed charge')
    tabs=math.fsum(np.abs(t.astype(float)))
    return q,u,u32,{'represented_sum_s':float(ss),'represented_sum_t':float(den),
                     'denominator_to_absolute_sum_ratio':abs(float(den))/tabs if tabs else 0.,
                     'denominator_cancellation_flag':abs(float(den))<=1e-6*tabs}


def case_name(p,a,t,r):return f'{p}_{a}_tol{t:.0e}_{r}'.replace('-','m')


def run_case(args):
    out=args.output_dir;out.mkdir(exist_ok=False);state={};start=time.perf_counter();meta=None
    record={'status':'NUMERICAL_BREAKDOWN','preconditioner':args.precond,'scalar_arm':args.arm,'rhs':args.rhs,
            'relative_rhs_target':args.tol,'script_sha256':sha(Path(__file__)),'plan_sha256':sha(HERE/'PLAN.md'),
            'preparation_sha256':PREP_SHA,'shared_arithmetic_sha256':SHARED_SHA,'performance_result':None}
    try:
        require(record['script_sha256']==args.source_sha and record['plan_sha256']==args.plan_sha,'Fixed launched contract')
        require(args.precond in PRECONDS and args.arm in ARMS and args.rhs in RHS and args.tol in TOLS,'Fixed scalar case')
        H,z,meta=load_inputs();B=z['B_'+args.precond];perm=z['identity' if args.precond=='jacobi' else 'strength6_permutation']
        b=np.negative(z['chi32'],dtype=np.float32) if args.rhs=='s' else np.full(H.shape[0],-1,dtype=np.float32)
        with np.errstate(over='raise',invalid='raise',divide='raise',under='ignore'):
            x,stop,state=iterate(H,b,B,perm,args.arm,args.tol,state=state)
        record.update(stop=stop,status='RECURSIVE_TARGET' if stop['reason']=='RECURSIVE_TARGET' else 'ITERATION_CAP')
    except Exception as exc:record['exception']=repr(exc)
    if state and np.isfinite(state['last_x']).all():
        x=state['last_x'];residual,rel=true_residual(H,b,x);state['counts']['true_residual_H_applications']+=1
        ref=z['aux_reference_h32'][:,0 if args.rhs=='s' else 1]
        record.update(true_relative_residual=rel,iterations=state['counts']['completed_updates'],counts=state['counts'],
                      auxiliary_error_max_abs=float(np.max(np.abs(x.astype(float)-ref))),
                      recursive_true_gap_relative=float(np.linalg.norm(residual-state['trace']['r'][-1].astype(float))/np.linalg.norm(b.astype(float))))
        if record['status']=='RECURSIVE_TARGET':record['status']=classify('RECURSIVE_TARGET',rel,args.tol)
        arrays=trace_arrays(state);arrays.update(solution=x,true_residual=residual,rhs32=b,permutation=perm,B32=B)
        with (out/'vectors.npz').open('xb') as f:np.savez_compressed(f,**arrays)
        record['vectors_sha256']=sha(out/'vectors.npz')
    elif state:
        with (out/'partial-vectors.npz').open('xb') as f:np.savez_compressed(f,**trace_arrays(state))
        record.update(partial_vectors_sha256=sha(out/'partial-vectors.npz'),counts=state.get('counts'))
    if meta is not None:
        try:finish_identity(meta);require(sha(Path(__file__))==args.source_sha and sha(HERE/'PLAN.md')==args.plan_sha,'Launched source changed')
        except Exception as exc:record.update(status='EVIDENCE_IDENTITY_FAILURE',identity_exception=repr(exc))
    record['host_elapsed_seconds']=time.perf_counter()-start;write_json(out/'result.json',record)
    print(json.dumps({k:record.get(k) for k in ('status','preconditioner','scalar_arm','rhs','relative_rhs_target','iterations','true_relative_residual','exception')}),flush=True)
    return 0 if record['status']=='VERIFIED_TRUE_RHS_TARGET' else 1


def batch(out):
    out.mkdir(exist_ok=False);source_sha=sha(Path(__file__));plan_sha=sha(HERE/'PLAN.md')
    seq=[(p,a,t,r) for p in PRECONDS for a in ARMS for t in TOLS for r in RHS]
    _,_,meta=load_inputs();finish_identity(meta)
    rec={'status':'RUNNING','source_sha256':source_sha,'plan_sha256':plan_sha,'preparation_sha256':PREP_SHA,
         'shared_arithmetic_sha256':SHARED_SHA,'maxiter':500,'case_timeout_seconds':120,'batch_timeout_seconds':900,
         'case_sequence':[case_name(*c) for c in seq],'thread_environment':{'OPENBLAS_NUM_THREADS':'1','OMP_NUM_THREADS':'1','MKL_NUM_THREADS':'1'},'cases':[]}
    write_json(out/'intent.json',rec);env=dict(os.environ);env.update(rec['thread_environment']);start=time.perf_counter()
    for p,a,t,r in seq:
        n=case_name(p,a,t,r);entry={'name':n,'preconditioner':p,'scalar_arm':a,'target':t,'rhs':r};remaining=900-(time.perf_counter()-start)
        if remaining<=0:entry['status']='NOT_STARTED_BATCH_CAP';rec['cases'].append(entry);continue
        capture=out/(n+'-capture');capture.mkdir(exist_ok=False)
        argv=[sys.executable,'-B',str(Path(__file__).resolve()),'case','--precond',p,'--arm',a,'--tol',str(t),'--rhs',r,
              '--source-sha',source_sha,'--plan-sha',plan_sha,'--output-dir',str(out/n)]
        with (capture/'stdout.txt').open('xb') as stdout,(capture/'stderr.txt').open('xb') as stderr:
            try:
                done=subprocess.run(argv,stdout=stdout,stderr=stderr,timeout=min(120,remaining),env=env,check=False)
                entry['exit_code']=done.returncode;rp=out/n/'result.json';entry['status']=json.loads(rp.read_bytes())['status'] if rp.exists() else 'FAIL_NO_RESULT'
                if rp.exists():entry['result_sha256']=sha(rp)
            except subprocess.TimeoutExpired:entry.update(status='TIMEOUT',exit_code=124)
        write_json(capture/'result.json',entry);rec['cases'].append(entry);print(n,entry['status'],flush=True)
    rec['status']='FIXED_24_CASE_BATCH_COMPLETE' if all(e['status'] not in ('TIMEOUT','FAIL_NO_RESULT','NOT_STARTED_BATCH_CAP') for e in rec['cases']) else 'PARTIAL_FIXED_BATCH'
    rec['host_elapsed_seconds']=time.perf_counter()-start;write_json(out/'batch.json',rec);return 0


def analyze(out):
    out.mkdir(exist_ok=False);H,z,meta=load_inputs();helper=shared();ep=HERE/'evidence-v1'
    batch_meta=json.loads((ep/'batch.json').read_bytes());require(len(batch_meta['cases'])==24,'Fixed 24-case inventory')
    lookup={};raw={};snapshots={};preserved={ep/'batch.json':sha(ep/'batch.json')};audit_H=0
    for item in batch_meta['cases']:
        rp=ep/item['name']/'result.json';require(sha(rp)==item['result_sha256'],'Case result hash')
        rec=json.loads(rp.read_bytes());vp=rp.parent/'vectors.npz';require(sha(vp)==rec['vectors_sha256'],'Raw trace hash')
        with np.load(vp,allow_pickle=False) as a:
            x=a['solution'];b=a['rhs32'];res,rel=true_residual(H,b,x);audit_H+=1
            require(rel==rec['true_relative_residual'] and np.array_equal(res,a['true_residual']),'Scalar true residual recheck')
            require(np.array_equal(x,a['x'][-1]),'Scalar endpoint matches trace')
            c=rec['counts'];k=rec['iterations']
            require(k==len(a['x'])-1==len(a['r'])-1==len(a['alpha']),'Completed update counts')
            require(c['krylov_H_applications']==len(a['Hp'])==len(a['p'])==len(a['pHp']),'H count')
            require(c['inverse_actions']==len(a['z'])==len(a['rho']),'Inverse count')
            require(c['recurrence_projections']==c['residual_replacements']==c['restarts']==0,'No repairs')
            R=np.float32 if rec['scalar_arm']=='fp32' else np.float64
            require(all(a[key].dtype==np.float32 for key in ('x','r','p','Hp','z')),'Vector dtypes')
            require(all(a[key].dtype==R for key in ('rho','alpha','beta','pHp','recursive_eta')),'Scalar dtypes')
        lookup[item['name']]=rec;raw[item['name']]=x;preserved[rp]=sha(rp);preserved[vp]=sha(vp)
    projected_path=SHARED/'analysis-v1/result.json'
    require(sha(projected_path)=='ad44ecfe5baa821ff5a95576f560b3f189b5558e8e83eb0e9a83047fbac1ae5c','Preserved projected analysis')
    projected=json.loads(projected_path.read_bytes());pairs=[]
    for precond in PRECONDS:
        for arm in ARMS:
            for tol in TOLS:
                names=[case_name(precond,arm,tol,r) for r in RHS];s,t=[raw[n] for n in names]
                q,u,u32,info=reconstruct(s,t,arm);metrics,g,gradient=helper.endpoint(H,z['chi32'],q,z['q_reference_h32']);audit_H+=1
                statuses=[lookup[n]['status'] for n in names]
                pair_status='BOTH_RECURSIVE_ENDPOINTS' if all(lookup[n].get('stop',{}).get('reason')=='RECURSIVE_TARGET' for n in names) else 'INCOMPLETE_AUXILIARY_PAIR_DIAGNOSTIC'
                record=dict(preconditioner=precond,scalar_arm=arm,numeric_target_label=tol,pair_status=pair_status,
                            scalar_statuses=statuses,iterations_s_t=[lookup[n]['iterations'] for n in names],
                            scalar_krylov_H_products=sum(lookup[n]['counts']['krylov_H_applications'] for n in names),
                            true_relative_auxiliary_residuals=[lookup[n]['true_relative_residual'] for n in names],
                            scalar_terminal_case_names=names,**metrics,**info,
                            q_eta_target_diagnostic=metrics['true_eta']<=tol,
                            q_error_vs_h64_reference_max_abs=float(np.max(np.abs(q.astype(float)-z['q_reference_h64']))),
                            u_R=float(u),u32=float(u32),pair_check_H_applications=1,pair_check_FP64_projection_calls=2)
                earlier=next(p for p in projected['cases'] if p['preconditioner']==precond and p['scalar_arm']==arm and p['target']==tol)
                record['projected_comparator']={k:earlier[k] for k in ('status','updates','krylov_H_applications','true_eta','charge_sum_abs','charge_error_max_abs')}
                pairs.append(record);pairname=case_name(precond,arm,tol,'pair')
                snapshots[pairname+'_q']=q;snapshots[pairname+'_u_R']=np.asarray(u);snapshots[pairname+'_u32']=np.asarray(u32)
                snapshots[pairname+'_true_stationarity']=g;snapshots[pairname+'_raw_gradient']=gradient
    with (out/'pairs.npz').open('xb') as f:np.savez_compressed(f,**snapshots)
    finish_identity(meta)
    for p,digest in preserved.items():require(sha(p)==digest,'Preserved output changed')
    rec={'status':'PASS_SAVED_SCALAR_AND_PAIR_RECHECKS_NO_QEQ_ACCEPTANCE','batch_sha256':sha(ep/'batch.json'),
         'source_sha256':batch_meta['source_sha256'],'analysis_source_sha256':sha(Path(__file__)),
         'preparation_sha256':PREP_SHA,'pairs':pairs,'scalar_cases':list(lookup.values()),
         'scalar_status_counts':{s:sum(r['status']==s for r in lookup.values()) for s in set(r['status'] for r in lookup.values())},
         'analysis_H_applications':audit_H,'analysis_FP64_projection_calls':24,'iterative_solvers_executed':0,
         'pairs_sha256':sha(out/'pairs.npz'),'projected_analysis_sha256':sha(projected_path),
         'scope':'Host ordinary dual PCG stress control only; different stopping metrics from direct solve, no equal-accuracy policy or hardware-speedup claim.'}
    write_json(out/'result.json',rec)
    cols=['preconditioner','scalar_arm','numeric_target_label','iterations_s_t','scalar_statuses','true_eta','charge_sum_abs','charge_error_max_abs']
    with (out/'summary.csv').open('x',encoding='utf8',newline='') as f:
        w=csv.DictWriter(f,fieldnames=cols);w.writeheader()
        for r in pairs:w.writerow({k:r[k] for k in cols})
    print(json.dumps({'scalar_status_counts':rec['scalar_status_counts'],'pairs':pairs},indent=2));return 0


def main():
    p=argparse.ArgumentParser();sub=p.add_subparsers(dest='mode',required=True)
    c=sub.add_parser('case')
    for f in ('precond','arm','rhs','source-sha','plan-sha'):c.add_argument('--'+f,required=True)
    c.add_argument('--tol',type=float,required=True);c.add_argument('--output-dir',type=Path,required=True)
    for mode in ('batch','analyze'):sub.add_parser(mode).add_argument('--output-dir',type=Path,required=True)
    args=p.parse_args()
    return run_case(args) if args.mode=='case' else batch(args.output_dir) if args.mode=='batch' else analyze(args.output_dir)


if __name__=='__main__':raise SystemExit(main())
