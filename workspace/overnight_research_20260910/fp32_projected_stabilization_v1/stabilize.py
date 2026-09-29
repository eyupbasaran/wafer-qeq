"""Frozen local-only maintenance/restarted-residual screen; no SDK/network."""
from pathlib import Path
from collections import Counter
import argparse
import importlib.util
import json
import math
import os
import subprocess
import sys
import time
import numpy as np

HERE=Path(__file__).resolve().parent
DUAL=HERE.parent/'fp32_dual_control_v1/dual_control.py'
DUAL_SHA='8009f59fdd82bcdef9aa39ac121fc1a069a6d35b1072ef4f3948061e94121354'
PLAN_SHA='6dc3ff98b1123ea43a2bc634ec7dc7604ba29e3084dab69e1ec59582263e3e56'
PRECONDS=('jacobi','strength6');POLICIES=('M','R32','R64');TOLS=(1e-6,1e-8)
U32=2.**-24


def sha(p):
    import hashlib
    h=hashlib.sha256()
    with Path(p).open('rb') as f:
        for data in iter(lambda:f.read(1048576),b''):h.update(data)
    return h.hexdigest()


def require(v,msg):
    if not bool(v):raise ValueError(msg)


def write_json(p,data):
    with Path(p).open('x',encoding='utf8') as f:json.dump(data,f,indent=2,allow_nan=False)


def helpers():
    require(sha(DUAL)==DUAL_SHA,'Frozen input loader')
    spec=importlib.util.spec_from_file_location('frozen_dual_loader',DUAL)
    d=importlib.util.module_from_spec(spec);spec.loader.exec_module(d)
    return d,d.shared()


class Ops:
    def __init__(self,H,chi,B,perm,w,reference=None,reference64=None):
        self.H=H;self.H64=H.astype(np.float64);self.chi=chi;self.B=B;self.perm=perm;self.w=w
        self.reference=reference;self.reference64=reference64;self.count=Counter();self.helper=helpers()[1]
        require(H.dtype==chi.dtype==B.dtype==w.dtype==np.float32,'FP32 input contract')
        require(np.isfinite(H.data).all() and np.isfinite(chi).all(),'Finite operator/RHS')
        self.den64=self.norm64(self.project64(chi.astype(np.float64),'setup'),'setup')
    def sum32(self,v,purpose):
        self.count['sum32_'+purpose]+=1;self.count['global_scalar_reductions_fp32']+=1
        return np.sum(np.ascontiguousarray(v,dtype=np.float32),dtype=np.float32)
    def dot(self,a,b,purpose):
        self.count['dot32_'+purpose]+=1
        return self.sum32(self.mul(a,b,'dot_products'),purpose)
    def div(self,a,b,purpose):
        self.count['division32_'+purpose]+=1
        return np.divide(np.float32(a),np.float32(b),dtype=np.float32)
    def norm(self,v,purpose):
        value=self.dot(v,v,purpose);self.count['sqrt32_'+purpose]+=1
        return np.sqrt(value,dtype=np.float32)
    def mul(self,a,b,purpose):
        self.count['vector32_multiply_'+purpose]+=1
        return np.multiply(a,b,dtype=np.float32)
    def add(self,a,b,purpose):
        self.count['vector32_add_'+purpose]+=1
        return np.add(a,b,dtype=np.float32)
    def sub(self,a,b,purpose):
        self.count['vector32_subtract_'+purpose]+=1
        return np.subtract(a,b,dtype=np.float32)
    def neg(self,a,purpose):
        self.count['vector32_negate_'+purpose]+=1
        return np.negative(a,dtype=np.float32)
    def project(self,v,purpose,passes=1):
        require(v.dtype==np.float32,'Projection dtype')
        for _ in range(passes):
            self.count['projection32_'+purpose]+=1
            mean=self.div(self.sum32(v,'projection_'+purpose),len(v),'projection_'+purpose)
            v=self.sub(v,mean,'projection_'+purpose)
        return v
    def Hproduct(self,v,purpose,high=False):
        self.count[('H64_' if high else 'H32_')+purpose]+=1
        out=self.H64@v.astype(np.float64) if high else self.H@v
        require(out.dtype==(np.float64 if high else np.float32),'Sparse product dtype')
        return out
    def sum64(self,v,purpose):
        self.count['sum64_'+purpose]+=1;self.count['global_scalar_reductions_fp64']+=1
        return math.fsum(np.asarray(v,dtype=np.float64))
    def project64(self,v,purpose):
        self.count['projection64_'+purpose]+=1;self.count['division64_'+purpose]+=1
        self.count['vector64_subtract_'+purpose]+=1
        return v-self.sum64(v,'projection_'+purpose)/len(v)
    def norm64(self,v,purpose):
        self.count['norm64_'+purpose]+=1;self.count['global_scalar_reductions_fp64']+=1
        return float(np.linalg.norm(v))
    def neutrality(self,v,purpose):
        v=v.astype(np.float64);s=self.sum64(v,purpose+'_charge');a=self.sum64(np.abs(v),purpose+'_abs')
        self.count['division64_'+purpose]+=1
        return {'sum':s,'sum_abs':abs(s),'l1':a,'scaled':abs(s)/a if a else 0.}
    def precondition(self,r,d):
        self.count['base_inverse_actions']+=1
        self.count['base_inverse_vector32_multiplications']+=1 if self.B.ndim==1 else 6
        self.count['base_inverse_vector32_additions']+=0 if self.B.ndim==1 else 6
        y=self.helper.apply_base(self.B,self.perm,r)
        c=self.div(self.sum32(y,'constraint'),d,'constraint')
        z=self.sub(y,self.mul(self.w,c,'constraint'),'constraint')
        rho=self.dot(r,z,'rho');self.count['constrained_inverse_actions']+=1
        return y,z,rho
    def certificate(self,q,purpose='certificate'):
        hp=self.Hproduct(q,purpose,high=True);self.count['vector64_add_'+purpose]+=1
        raw=hp+self.chi.astype(np.float64);g=self.project64(raw,purpose)
        num=self.norm64(g,purpose);self.count['division64_'+purpose]+=1
        eta=num/self.den64 if self.den64 else num
        neutral=self.neutrality(q,purpose)
        rec={'true_eta':float(eta),'charge_sum_abs':neutral['sum_abs'],
             'charge_sum_scaled_l1':neutral['scaled'],'charge_l1':neutral['l1']}
        if self.reference is not None:
            err=q.astype(np.float64)-self.reference
            self.count['audit_reference_max_reductions']+=1;self.count['audit_reference_rms_reductions']+=1
            rec.update(charge_error_max_abs=float(np.max(np.abs(err))),charge_error_rms=float(np.sqrt(np.mean(err*err))))
        if self.reference64 is not None:
            self.count['audit_reference_max_reductions']+=1
            rec['charge_error_vs_h64_reference_max_abs']=float(np.max(np.abs(q.astype(np.float64)-self.reference64)))
        return rec,g,raw


def joint(metrics,tol):
    return metrics['true_eta']<=tol and metrics['charge_sum_scaled_l1']<=U32


def reasons(policy,k,eta,tol,maxiter):
    result=[]
    if policy!='M' and k%16==0:result.append('PERIOD16')
    if eta<=tol:result.append('RECURSIVE_CANDIDATE')
    if k==maxiter:result.append('CAP')
    return result


def save(state,key,value):state['trace'].setdefault(key,[]).append(np.asarray(value).copy())


def iterate(H,chi,B,perm,w,policy,tol,maxiter=500,state=None,reference=None,reference64=None):
    require(policy in POLICIES and 0<tol<1 and isinstance(maxiter,int) and maxiter>0,'Case contract')
    state={} if state is None else state;op=Ops(H,chi,B,perm,w,reference,reference64)
    state.update(op=op,trace={},checkpoints=[],preconditioners=[],steps=[],counts=op.count)
    q=np.zeros_like(chi);state['last_q']=q.copy()
    r=op.neg(op.project(chi,'initial',2),'initial');den=op.norm(r,'recursive_denominator');d=op.sum32(w,'constraint_setup')
    state.update(denominator=den,d=d);save(state,'initial_r',r)
    require(np.isfinite(den) and np.isfinite(d) and d>0,'Positive finite setup')
    if den==0:
        metrics,g,raw=op.certificate(q);state.update(endpoint=metrics,endpoint_g=g,endpoint_raw=raw)
        return q,{'reason':'ZERO_PROJECTED_RHS','status':'VERIFIED_JOINT_NUMERICAL_TARGET' if joint(metrics,tol) else 'ZERO_RHS_TRUE_CHECK_FAIL'},state
    def prec(r,origin,step):
        y,z,rho=op.precondition(r,d)
        state['preconditioners'].append({'origin':origin,'step':step})
        for k,v in [('prec_r',r),('prec_y',y),('prec_z',z),('prec_rho',rho)]:save(state,k,v)
        require(np.isfinite(z).all() and np.isfinite(rho) and rho>0,'Nonpositive/nonfinite r^T C r')
        return z,rho
    z,rho=prec(r,'INITIAL',0);p=z.copy()
    for step in range(1,maxiter+1):
        state['steps'].append({'step':step,'completed':False,'transition':None})
        for key,value in [('step_q_before',q),('step_r_before',r),('step_p_candidate',p),('step_rho',rho)]:save(state,key,value)
        p=op.project(p,'search',2);save(state,'step_p',p)
        hp=op.Hproduct(p,'krylov');save(state,'step_Hp',hp)
        php=op.dot(p,hp,'pHp');save(state,'step_pHp',php)
        require(np.isfinite(hp).all() and np.isfinite(php) and php>0,'Nonpositive/nonfinite p^T H p')
        v=op.project(hp,'operator');save(state,'step_PHp',v)
        pv=op.dot(p,v,'pPHp');save(state,'step_pPHp',pv)
        require(np.isfinite(pv) and pv>0,'Nonpositive/nonfinite p^T P H p')
        alpha=op.div(rho,pv,'alpha');save(state,'step_alpha',alpha)
        q=op.add(q,op.mul(alpha,p,'q_update'),'q_update')
        r=op.project(op.sub(r,op.mul(alpha,v,'r_update'),'r_update'),'residual',2)
        require(np.isfinite(q).all() and np.isfinite(r).all(),'Nonfinite iterate')
        op.count['completed_updates']+=1;state['steps'][-1]['completed']=True;state['last_q']=q.copy()
        for key,value in [('step_q_after',q),('step_r_after',r)]:save(state,key,value)
        eta=op.div(op.norm(r,'recursive_norm'),den,'recursive_ratio');save(state,'step_recursive_eta',eta)
        require(np.isfinite(eta),'Finite recursive candidate ratio')
        why=reasons(policy,step,float(eta),tol,maxiter)
        if why:
            before_counts=dict(op.count);save(state,'checkpoint_q_before',q);save(state,'checkpoint_r_before',r)
            q=op.project(q,'charge_checkpoint',2);state['last_q']=q.copy();save(state,'checkpoint_q_after',q)
            metrics,g,raw=op.certificate(q)
            for key,value in [('checkpoint_g64',g),('checkpoint_raw64',raw)]:save(state,key,value)
            cp={'step':step,'reasons':why,'recursive_eta':float(eta),**metrics,'stationarity_pass':metrics['true_eta']<=tol,
                'neutrality_pass':metrics['charge_sum_scaled_l1']<=U32,'joint_pass':joint(metrics,tol),
                'r_neutrality':op.neutrality(r,'checkpoint_r_audit'),'p_neutrality':op.neutrality(p,'checkpoint_p_audit'),
                'counts_before':before_counts,'counts_after_certificate':dict(op.count),'restart':False}
            state['checkpoints'].append(cp);state.update(endpoint=metrics,endpoint_g=g,endpoint_raw=raw)
            if cp['joint_pass']:
                state['steps'][-1]['transition']='RETURN_VERIFIED'
                return q,{'reason':'CANONICAL_JOINT_GATE','status':'VERIFIED_JOINT_NUMERICAL_TARGET'},state
            if policy=='M' or step==maxiter:
                status='ITERATION_CAP' if step==maxiter else 'MAINTAINED_CANDIDATE_TRUE_CHECK_FAIL'
                state['steps'][-1]['transition']='RETURN_FAILED_CHECK'
                return q,{'reason':why,'status':status},state
            if policy=='R32':
                fresh=op.add(op.Hproduct(q,'replacement'),chi,'replacement_gradient')
                r=op.neg(op.project(fresh,'replacement',2),'replacement')
                save(state,'replacement_g32',fresh)
            else:
                op.count['vector64_negate_replacement']+=1;op.count['vector64_to32_replacement']+=1
                r=op.project(np.asarray(-g,dtype=np.float32),'replacement',2)
            save(state,'replacement_r32',r);cp['restart']=True;op.count['residual_replacements']+=1;op.count['restarts']+=1
            z,rho=prec(r,'RESTART',step);p=z.copy();cp['counts_after_restart']=dict(op.count)
            state['steps'][-1]['transition']='RESTART'
        else:
            z,newrho=prec(r,'RECURRENCE',step)
            beta=op.div(newrho,rho,'beta');save(state,'ordinary_beta',beta);save(state,'ordinary_beta_step',np.int64(step))
            p=op.add(z,op.mul(beta,p,'p_update'),'p_update');rho=newrho
            state['steps'][-1]['transition']='BETA'
    raise AssertionError('Every cap must return through checkpoint')


def arrays(state):
    result={k:np.asarray(v) for k,v in state.get('trace',{}).items()}
    for key in ('last_q','denominator','d','endpoint_g','endpoint_raw'):
        if key in state:result[key]=np.asarray(state[key])
    return result


def name(p,m,t):return f'{p}_{m}_eta{t:.0e}'.replace('-','m')


def case(args):
    out=args.output_dir;out.mkdir(exist_ok=False);start=time.perf_counter();state={};loader=None;meta=None
    rec={'status':'NUMERICAL_BREAKDOWN','preconditioner':args.precond,'policy':args.policy,'eta_target':args.tol,
         'neutrality_scaled_threshold':U32,'source_sha256':sha(Path(__file__)),'plan_sha256':sha(HERE/'PLAN.md'),
         'performance_result':None,'host_certification_required':True}
    try:
        require(rec['source_sha256']==args.source_sha and rec['plan_sha256']==PLAN_SHA,'Frozen source/plan')
        require(args.precond in PRECONDS and args.policy in POLICIES and args.tol in TOLS,'Exactly fixed case')
        loader,_=helpers();H,z,meta=loader.load_inputs();B=z['B_'+args.precond];w=z['w_'+args.precond]
        perm=z['identity' if args.precond=='jacobi' else 'strength6_permutation']
        with np.errstate(over='raise',invalid='raise',divide='raise',under='ignore'):
            q,stop,state=iterate(H,z['chi32'],B,perm,w,args.policy,args.tol,state=state,
                                reference=z['q_reference_h32'],reference64=z['q_reference_h64'])
        rec.update(stop=stop,status=stop['status'])
    except Exception as exc:
        rec['exception']=repr(exc)
        if 'op' in state and np.isfinite(state['last_q']).all():
            try:
                metrics,g,raw=state['op'].certificate(state['last_q'],'failure_endpoint_audit')
                state.update(endpoint=metrics,endpoint_g=g,endpoint_raw=raw)
            except Exception as inner:rec['endpoint_exception']=repr(inner)
    if state:
        raw=arrays(state)
        with (out/'vectors.npz').open('xb') as f:np.savez_compressed(f,**raw)
        rec.update(vectors_sha256=sha(out/'vectors.npz'),counts=dict(state['counts']),
                   updates=state['counts']['completed_updates'],checkpoints=state['checkpoints'],
                   preconditioner_events=state['preconditioners'],steps=state['steps'],endpoint=state.get('endpoint'))
    if meta is not None:
        try:
            loader.finish_identity(meta);require(sha(Path(__file__))==args.source_sha and sha(HERE/'PLAN.md')==PLAN_SHA,'Frozen files changed')
        except Exception as exc:rec.update(status='IDENTITY_FAILURE',identity_exception=repr(exc))
    rec['host_elapsed_seconds']=time.perf_counter()-start;write_json(out/'result.json',rec)
    print(json.dumps({k:rec.get(k) for k in ('status','preconditioner','policy','eta_target','updates','endpoint','exception')}),flush=True)
    return 0 if rec['status']=='VERIFIED_JOINT_NUMERICAL_TARGET' else 1


def preflight(out):
    out.mkdir(exist_ok=False);loader,helper=helpers();H,z,meta=loader.load_inputs();checks={}
    for p in PRECONDS:
        B=z['B_'+p];w=z['w_'+p];perm=z['identity' if p=='jacobi' else 'strength6_permutation']
        require(np.array_equal(helper.apply_base(B,perm,np.ones(3000,dtype=np.float32)),w),'Preserved w action')
        if B.ndim==1:minimum=float(B.min());require(minimum>0,'Positive stored inverse')
        else:
            require(np.array_equal(B,B.transpose(0,2,1)),'Exact stored block symmetry')
            minimum=float(np.linalg.eigvalsh(B.astype(np.float64))[:,0].min());require(minimum>0,'Numerical stored block SPD')
        checks[p]={'minimum_stored_inverse_eigenvalue':minimum,'constraint_denominator_fp32':float(np.sum(w,dtype=np.float32))}
    op=Ops(H,z['chi32'],z['B_jacobi'],z['identity'],z['w_jacobi'],z['q_reference_h32'],z['q_reference_h64'])
    rounded=z['q_reference_h32'].astype(np.float32);metrics,g,raw=op.certificate(rounded,'rounded_reference_audit')
    with (out/'rounded-reference.npz').open('xb') as f:np.savez_compressed(f,q32=rounded,g64=g,raw64=raw)
    loader.finish_identity(meta)
    rec={'status':'PASS_AUTHENTICATED_PREPARATION','source_sha256':sha(Path(__file__)),'plan_sha256':sha(HERE/'PLAN.md'),
         'preparation_sha256':loader.PREP_SHA,'preconditioners':checks,'rounded_reference_diagnostic':metrics,
         'rounded_reference_warning':'Pointwise rounding of one reference is not an optimal representability bound or a solver start.',
         'diagnostic_counts':dict(op.count),'rounded_reference_sha256':sha(out/'rounded-reference.npz')}
    write_json(out/'result.json',rec);print(json.dumps(rec,indent=2));return 0


def batch(out):
    out.mkdir(exist_ok=False);source=sha(Path(__file__));require(sha(HERE/'PLAN.md')==PLAN_SHA,'Approved plan')
    pf=HERE/'preflight-v1/result.json';pre=json.loads(pf.read_bytes())
    require(pre['source_sha256']==source and pre['plan_sha256']==PLAN_SHA and pre['status']=='PASS_AUTHENTICATED_PREPARATION','Preflight matches source')
    loader,_=helpers();_,_,meta=loader.load_inputs();loader.finish_identity(meta)
    seq=[(p,m,t) for p in PRECONDS for m in POLICIES for t in TOLS]
    rec={'status':'RUNNING','source_sha256':source,'plan_sha256':PLAN_SHA,'preflight_sha256':sha(pf),
         'case_sequence':[name(*c) for c in seq],'case_timeout_seconds':120,'batch_timeout_seconds':900,'maxiter':500,
         'thread_environment':{'OPENBLAS_NUM_THREADS':'1','OMP_NUM_THREADS':'1','MKL_NUM_THREADS':'1'},'cases':[]}
    write_json(out/'intent.json',rec);env=dict(os.environ);env.update(rec['thread_environment']);start=time.perf_counter()
    for p,m,t in seq:
        n=name(p,m,t);entry={'name':n,'preconditioner':p,'policy':m,'target':t};remaining=900-(time.perf_counter()-start)
        if remaining<=0:entry['status']='NOT_STARTED_BATCH_CAP';rec['cases'].append(entry);continue
        capture=out/(n+'-capture');capture.mkdir(exist_ok=False)
        argv=[sys.executable,'-B',str(Path(__file__).resolve()),'case','--precond',p,'--policy',m,'--tol',str(t),
              '--source-sha',source,'--output-dir',str(out/n)]
        with (capture/'stdout.txt').open('xb') as stdout,(capture/'stderr.txt').open('xb') as stderr:
            try:
                done=subprocess.run(argv,stdout=stdout,stderr=stderr,timeout=min(120,remaining),env=env,check=False)
                entry['exit_code']=done.returncode;rp=out/n/'result.json'
                entry['status']=json.loads(rp.read_bytes())['status'] if rp.exists() else 'FAIL_NO_RESULT'
                if rp.exists():entry['result_sha256']=sha(rp)
            except subprocess.TimeoutExpired:entry.update(status='TIMEOUT',exit_code=124)
        write_json(capture/'result.json',entry);rec['cases'].append(entry);print(n,entry['status'],flush=True)
    rec['status']='FIXED_12_CASE_BATCH_COMPLETE' if all(e['status'] not in ('TIMEOUT','NOT_STARTED_BATCH_CAP','FAIL_NO_RESULT','IDENTITY_FAILURE') for e in rec['cases']) else 'PARTIAL_FIXED_BATCH'
    rec['host_elapsed_seconds']=time.perf_counter()-start;loader.finish_identity(meta);write_json(out/'batch.json',rec);return 0


def main():
    p=argparse.ArgumentParser();sub=p.add_subparsers(dest='mode',required=True)
    c=sub.add_parser('case')
    for field in ('precond','policy','source-sha'):c.add_argument('--'+field,required=True)
    c.add_argument('--tol',type=float,required=True);c.add_argument('--output-dir',type=Path,required=True)
    for mode in ('preflight','batch'):sub.add_parser(mode).add_argument('--output-dir',type=Path,required=True)
    a=p.parse_args();return case(a) if a.mode=='case' else preflight(a.output_dir) if a.mode=='preflight' else batch(a.output_dir)


if __name__=='__main__':raise SystemExit(main())
