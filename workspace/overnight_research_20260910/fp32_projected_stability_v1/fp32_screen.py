"""Prospective fixed mixed-scalar-path numerical screen. CPU only, no SDK."""
from pathlib import Path
import argparse
import contextlib
import hashlib
import importlib.util
import io
import json
import math
import os
import subprocess
import sys
import time
import numpy as np
import scipy
from scipy import sparse
from scipy.linalg import cho_factor,cho_solve
from scipy.sparse.linalg import splu

HERE=Path(__file__).resolve().parent
PREVIOUS=HERE.parent/'projected_solver_screen_v1'
OLD=HERE.parent/'exact_source_solver_screen_v1'
PREVIOUS_SHA='702936234159b0dc7738f3f280528ee2afa04045df115730f73361768ff7c913'
WATER=HERE.parent/'water_spmv_v1/host/evidence-v1'
WATER_META_SHA='21e83d5dc6ca68521aa9a426ab374d3a2a24cdca48aba37a109c16a1e0132a2c'
WATER_ARRAY_SHA='33b104fa435d8c75d1be2eefd0adda7bb722a86aab8e8a5d5139fa990c5c39a9'
PRECONDS=('jacobi','strength6')
ARMS=('fp32','fp64_scalar')
TOLS=(1e-4,1e-6,1e-8)


def require(v,msg):
    if not bool(v):raise ValueError(msg)


def sha(path):
    h=hashlib.sha256()
    with Path(path).open('rb') as f:
        for data in iter(lambda:f.read(1048576),b''):h.update(data)
    return h.hexdigest()


def write_json(path,data):
    with Path(path).open('x',encoding='utf8') as f:json.dump(data,f,indent=2,allow_nan=False)


def previous():
    path=PREVIOUS/'projected_screen.py';require(sha(path)==PREVIOUS_SHA,'Previous helper identity')
    spec=importlib.util.spec_from_file_location('previous_projected_helpers',path)
    mod=importlib.util.module_from_spec(spec);spec.loader.exec_module(mod)
    return mod


def p64(v):
    v=np.asarray(v,dtype=np.float64)
    return v-math.fsum(v)/len(v)


class Arithmetic:
    def __init__(self,arm):
        require(arm in ARMS,'Scalar arm')
        self.R=np.float32 if arm=='fp32' else np.float64
    def sum(self,v):
        return np.sum(np.ascontiguousarray(v,dtype=self.R),dtype=self.R)
    def dot(self,a,b):
        return self.sum(np.multiply(np.asarray(a,dtype=self.R),np.asarray(b,dtype=self.R),dtype=self.R))
    def div(self,a,b):return np.divide(self.R(a),self.R(b),dtype=self.R)
    def sqrt(self,a):return np.sqrt(self.R(a),dtype=self.R)
    def norm(self,v):return self.sqrt(self.dot(v,v))
    def project(self,v):
        require(v.dtype==np.float32 and v.ndim==1,'FP32 projected vector')
        mean=np.float32(self.div(self.sum(v),len(v)))
        return np.subtract(v,mean,dtype=np.float32)


def make_base(h32,perm,kind):
    require(h32.dtype==np.float32 and h32.shape[0]==h32.shape[1],'FP32 preconditioner source')
    n=h32.shape[0]
    require(np.array_equal(np.sort(perm),np.arange(n)),'Permutation cover')
    if kind=='jacobi':
        diagonal=h32.diagonal().astype(np.float64)
        require(np.all(diagonal>0) and np.isfinite(diagonal).all(),'Positive diagonal')
        B=(1./diagonal).astype(np.float32)
        require(np.isfinite(B).all() and np.all(B>0),'Positive finite stored Jacobi')
        return B,{'minimum_source_block_eigenvalue':float(diagonal.min()),'minimum_stored_inverse_eigenvalue':float(B.min()),'exact_stored_symmetry':True}
    require(kind=='strength6' and n%6==0,'Fixed six-row block')
    blocks=np.empty((n//6,6,6),dtype=np.float32);minh=np.inf;minb=np.inf;maxres=0.
    for j in range(n//6):
        ids=perm[j*6:j*6+6]
        H=h32[ids][:,ids].toarray().astype(np.float64)
        require(np.array_equal(H,H.T),'Exact source block symmetry')
        eig=float(np.linalg.eigvalsh(H)[0]);require(eig>0,'Source block numerical SPD')
        inv=cho_solve(cho_factor(H,lower=True),np.eye(6))
        B=((inv+inv.T)*0.5).astype(np.float32)
        require(np.isfinite(B).all() and np.array_equal(B,B.T),'Stored inverse finite exact symmetry')
        be=float(np.linalg.eigvalsh(B.astype(np.float64))[0]);require(be>0,'Stored inverse numerical SPD')
        minh=min(minh,eig);minb=min(minb,be);maxres=max(maxres,float(np.max(np.abs(H@B.astype(float)-np.eye(6)))))
        blocks[j]=B
    return blocks,{'minimum_source_block_eigenvalue':minh,'minimum_stored_inverse_eigenvalue':minb,
                   'exact_stored_symmetry':True,'maximum_stored_inverse_residual':maxres}


def apply_base(B,perm,r):
    require(r.dtype==np.float32 and B.dtype==np.float32,'FP32 inverse action inputs')
    if B.ndim==1:return np.multiply(B,r,dtype=np.float32)
    x=r[perm].reshape(-1,6);out=np.zeros_like(x,dtype=np.float32)
    for j in range(6):
        product=np.multiply(B[:,:,j],x[:,j,None],dtype=np.float32)
        out=np.add(out,product,dtype=np.float32)
    canonical=np.empty_like(r);canonical[perm]=out.reshape(-1)
    return canonical


def check_device_coefficients(h32):
    require(sha(WATER/'manifest.json')==WATER_META_SHA and sha(WATER/'arrays.npz')==WATER_ARRAY_SHA,'Preserved device fixture identity')
    with np.load(WATER/'arrays.npz',allow_pickle=False) as z:
        values=z['input_csr_value_bits'];packed=z['input_csr_slot_packed'];ptr=z['input_csr_rowptr']
        checked=0
        for owner in range(1000):
            start=3*owner;lo,hi=h32.indptr[start],h32.indptr[start+3];count=int(hi-lo)
            require(np.array_equal(values[owner,:count],h32.data[lo:hi].view(np.uint32)),'Device coefficient bit mismatch')
            require(np.array_equal(ptr[owner],h32.indptr[start:start+4]-lo),'Device CSR row lengths')
            cols=h32.indices[lo:hi];owned=np.arange(start,start+3)
            halo=np.unique(cols[(cols<start)|(cols>=start+3)])
            combined=np.r_[owned,halo]
            slots=np.empty(packed.shape[1]*2,dtype=np.uint32)
            slots[0::2]=packed[owner]&np.uint32(65535);slots[1::2]=packed[owner]>>np.uint32(16)
            require(np.all(slots[:count]<len(combined)),'Device CSR slot range')
            require(np.array_equal(combined[slots[:count]],cols),'Device source-column mapping')
            checked+=count
    return {'status':'PASS_ALL_ACTIVE_COEFFICIENT_BITS_AND_COLUMNS','checked_entries':checked,
            'manifest_sha256':WATER_META_SHA,'bundle_sha256':WATER_ARRAY_SHA}


def prepare(out):
    out.mkdir(exist_ok=False);start=time.perf_counter()
    result={'status':'FAIL_PREPARATION','script_sha256':sha(Path(__file__)),'plan_sha256':sha(HERE/'PLAN.md')}
    try:
        old=previous().helpers();h64,_,v,_,ref64,paths=old.load_inputs()
        require(h64.has_sorted_indices,'Canonical source CSR order')
        H=h64.astype(np.float32);chi=v['raw_atom_values'][:,0].astype(np.float32)
        require(np.isfinite(H.data).all() and np.isfinite(chi).all() and (H-H.T).nnz==0,'H32 finite symmetry')
        with np.load(OLD/'preflight-v1/permutations.npz',allow_pickle=False) as z:perm=z['strength6_seed'].copy()
        coefficient_check=check_device_coefficients(H)
        identity=np.arange(3000,dtype=np.int64)
        bj,infoj=make_base(H,identity,'jacobi');bs,infos=make_base(H,perm,'strength6')
        wj=apply_base(bj,identity,np.ones(3000,dtype=np.float32));ws=apply_base(bs,perm,np.ones(3000,dtype=np.float32))
        for w in (wj,ws):
            for arm in ARMS:require(Arithmetic(arm).sum(w)>0,'Positive scalar-path constraint denominator')
        A=H.astype(np.float64).tocsc();ch=chi.astype(np.float64);ones=np.ones(3000)
        aux=splu(A).solve(np.column_stack((-ch,-ones)))
        ratio=math.fsum(aux[:,0])/math.fsum(aux[:,1]);qa=aux[:,0]-ratio*aux[:,1]
        K=sparse.bmat([[A,sparse.csc_matrix(ones[:,None])],[sparse.csc_matrix(ones[None,:]),sparse.csc_matrix((1,1))]],format='csc')
        kr=splu(K).solve(np.r_[-ch,0.]);qref=kr[:-1];lam=float(kr[-1])
        require(np.isfinite(aux).all() and np.isfinite(kr).all(),'Finite references')
        rr=np.column_stack((-ch,-ones))-A@aux
        rel=np.linalg.norm(rr,axis=0)/np.linalg.norm(np.column_stack((-ch,-ones)),axis=0)
        den=np.linalg.norm(p64(ch));require(den>0,'Nonzero canonical projected RHS')
        true=p64(A@qref+ch);eta=float(np.linalg.norm(true)/den)
        qdiff=float(np.max(np.abs(qa-qref)));neutral=max(abs(math.fsum(qa)),abs(math.fsum(qref)))
        require(np.all(rel<=1e-11) and eta<=1e-11 and neutral<=1e-10 and qdiff<=1e-10*max(1,float(np.max(np.abs(qref)))),'Independent H32 reference gates')
        D=H.astype(np.float64)-h64;dv=H.data.astype(np.float64)-h64.data;dq=qref-ref64['q_kkt']
        sparse.save_npz(out/'h32_csr.npz',H)
        with (out/'arrays.npz').open('xb') as f:
            np.savez_compressed(f,chi32=chi,identity=identity,strength6_permutation=perm,
                                B_jacobi=bj,B_strength6=bs,w_jacobi=wj,w_strength6=ws,
                                q_reference_h32=qref,q_aux_reference_h32=qa,aux_reference_h32=aux,
                                lambda_reference_h32=np.asarray(lam),q_reference_h64=ref64['q_kkt'])
        build=io.StringIO()
        with contextlib.redirect_stdout(build):np.show_config();scipy.show_config()
        result.update(status='PASS_FROZEN_PREPARATION',h32_sha256=sha(out/'h32_csr.npz'),arrays_sha256=sha(out/'arrays.npz'),
                      input_hashes={str(p):d for p,d in paths.items()},device_coefficients=coefficient_check,
                      preconditioners={'jacobi':infoj,'strength6':infos},
                      reference={'auxiliary_relative_residuals':rel.tolist(),'true_projected_eta':eta,
                                 'q_aux_kkt_max_abs':qdiff,'max_reference_charge_sum_abs':neutral},
                      quantization={'pattern_exact':np.array_equal(H.indices,h64.indices) and np.array_equal(H.indptr,h64.indptr),
                                    'coefficient_max_abs':float(np.max(np.abs(dv))),'coefficient_frobenius':float(np.linalg.norm(dv)),
                                    'coefficient_operator_inf':float(abs(D).sum(axis=1).max()),
                                    'chi_max_abs':float(np.max(np.abs(ch-v['raw_atom_values'][:,0]))),
                                    'q_h32_vs_h64_max_abs':float(np.max(np.abs(dq))),'q_h32_vs_h64_rms':float(np.sqrt(np.mean(dq*dq)))},
                      numpy_version=np.__version__,scipy_version=scipy.__version__,build_configuration=build.getvalue(),source_frame_only=True)
        for path,digest in paths.items():require(sha(path)==digest,'Preserved source changed')
        require(sha(WATER/'manifest.json')==WATER_META_SHA and sha(WATER/'arrays.npz')==WATER_ARRAY_SHA,'Preserved device inputs changed')
    except Exception as exc:result['exception']=repr(exc)
    result['host_elapsed_seconds']=time.perf_counter()-start;write_json(out/'result.json',result)
    print(json.dumps(result,indent=2));return 0 if result['status']=='PASS_FROZEN_PREPARATION' else 1


def iterate(H,chi,B,perm,w,arm,tol,maxiter=500,state=None):
    require(H.dtype==np.float32 and chi.dtype==np.float32,'FP32 operator inputs')
    require(0<tol<1 and isinstance(maxiter,int) and maxiter>0,'Positive target/cap');a=Arithmetic(arm);R=a.R
    state={} if state is None else state
    vn=('q','r','p','Hp','PHp','z');sn=('rho','alpha','beta','pHp','pPHp','recursive_eta')
    trace={name:[] for name in vn+sn}
    counts=dict(initial_H_applications=0,krylov_H_applications=0,true_check_H_applications=0,
                initial_projection=1,operator_output_projections=0,constrained_preconditioner_actions=0,
                q_reprojections=0,r_reprojections=0,p_reprojections=0,residual_replacements=0,
                completed_updates=0,constraint_setup_sums=1,constraint_recurrence_sums=0)
    q=np.zeros(len(chi),dtype=np.float32);r=np.negative(a.project(chi),dtype=np.float32)
    denominator=a.norm(r);d=a.sum(w)
    state.update(trace=trace,counts=counts,R=R,last_q=q.copy(),denominator=denominator,d=d)
    require(np.isfinite(d) and d>0,'Nonpositive/nonfinite constraint denominator')
    trace['q'].append(q.copy());trace['r'].append(r.copy())
    trace['recursive_eta'].append(R(1) if denominator else R(0))
    if denominator==0:return q,{'reason':'EXACT_ZERO_PROJECTED_RHS','recursive_eta':0.},state
    require(np.isfinite(denominator) and denominator>0,'Invalid recursive denominator')
    def prec(res):
        y=apply_base(B,perm,res);c=np.float32(a.div(a.sum(y),d))
        z=np.subtract(y,np.multiply(w,c,dtype=np.float32),dtype=np.float32)
        rho=a.dot(res,z);counts['constrained_preconditioner_actions']+=1;counts['constraint_recurrence_sums']+=1
        trace['z'].append(z.copy());trace['rho'].append(rho)
        require(np.isfinite(z).all() and np.isfinite(rho) and rho>0,'Nonpositive/nonfinite r^T C r')
        return z,rho
    z,rho=prec(r);p=z.copy();reason='MAXITER'
    for i in range(maxiter):
        trace['p'].append(p.copy());hp=H@p;counts['krylov_H_applications']+=1;trace['Hp'].append(hp.copy())
        require(hp.dtype==np.float32,'SciPy matvec silently changed output dtype')
        php=a.dot(p,hp);trace['pHp'].append(php)
        require(np.isfinite(hp).all() and np.isfinite(php) and php>0,'Nonpositive/nonfinite p^T H p')
        v=a.project(hp);counts['operator_output_projections']+=1;trace['PHp'].append(v.copy())
        pv=a.dot(p,v);trace['pPHp'].append(pv)
        require(np.isfinite(pv) and pv>0,'Nonpositive/nonfinite p^T P H p')
        alpha=a.div(rho,pv);trace['alpha'].append(alpha)
        q=np.add(q,np.multiply(np.float32(alpha),p,dtype=np.float32),dtype=np.float32)
        r=np.subtract(r,np.multiply(np.float32(alpha),v,dtype=np.float32),dtype=np.float32)
        require(np.isfinite(q).all() and np.isfinite(r).all(),'Nonfinite iterate')
        counts['completed_updates']+=1;trace['q'].append(q.copy());trace['r'].append(r.copy());state['last_q']=q.copy()
        eta=a.div(a.norm(r),denominator);trace['recursive_eta'].append(eta)
        require(np.isfinite(eta),'Nonfinite recursive eta')
        if float(eta)<=tol:reason='RECURSIVE_TARGET';break
        if i+1==maxiter:break
        z,rhonew=prec(r);beta=a.div(rhonew,rho);trace['beta'].append(beta)
        p=np.add(z,np.multiply(np.float32(beta),p,dtype=np.float32),dtype=np.float32);rho=rhonew
    return q,{'reason':reason,'recursive_eta':float(trace['recursive_eta'][-1])},state


def serialize_state(state):
    arrays={}
    for key,values in state.get('trace',{}).items():
        dtype=np.float32 if key in ('q','r','p','Hp','PHp','z') else state['R']
        arrays[key]=np.asarray(values,dtype=dtype)
    for key in ('last_q','denominator','d'):
        if key in state:arrays[key]=np.asarray(state[key])
    return arrays


def endpoint(H,chi,q,ref):
    raw=H.astype(np.float64)@q.astype(np.float64)+chi.astype(np.float64)
    g=p64(raw);den=float(np.linalg.norm(p64(chi.astype(np.float64))))
    q64=q.astype(np.float64);err=q64-ref;qs=abs(math.fsum(q64));l1=math.fsum(np.abs(q64))
    record={'true_eta':float(np.linalg.norm(g)/den) if den else float(np.linalg.norm(g)),
            'charge_sum_abs':qs,'charge_sum_scaled_l1':qs/l1 if l1 else 0.,
            'charge_error_max_abs':float(np.max(np.abs(err))),'charge_error_rms':float(np.sqrt(np.mean(err*err)))}
    return record,g,raw


def classify(reason,true_eta,target):
    if reason=='RECURSIVE_TARGET':
        return 'VERIFIED_TRUE_STATIONARITY_TARGET' if true_eta<=target else 'RECURSIVE_TARGET_TRUE_ETA_FAIL'
    return 'ITERATION_CAP' if reason=='MAXITER' else reason


def run_case(args):
    out=args.output_dir;out.mkdir(exist_ok=False);start=time.perf_counter();state={}
    record={'status':'NUMERICAL_BREAKDOWN','preconditioner':args.precond,'scalar_arm':args.arm,'eta_target':args.tol,
            'script_sha256':sha(Path(__file__)),'source_reference':'canonical H32/chi32 KKT','performance_result':None}
    H=chi=ref=None
    try:
        require(args.precond in PRECONDS and args.arm in ARMS and args.tol in TOLS,'Fixed case')
        prep=args.preparation;result_path=prep/'result.json'
        require(sha(result_path)==args.preparation_sha,'Frozen preparation metadata')
        meta=json.loads(result_path.read_bytes());require(meta['status']=='PASS_FROZEN_PREPARATION','Preparation gate')
        require(meta['script_sha256']==sha(Path(__file__)) and meta['plan_sha256']==sha(HERE/'PLAN.md'),'Frozen source/plan')
        require(sha(prep/'h32_csr.npz')==meta['h32_sha256'] and sha(prep/'arrays.npz')==meta['arrays_sha256'],'Prepared arrays hashes')
        H=sparse.load_npz(prep/'h32_csr.npz')
        with np.load(prep/'arrays.npz',allow_pickle=False) as z:
            chi=z['chi32'];ref=z['q_reference_h32'];B=z['B_'+args.precond];w=z['w_'+args.precond]
            perm=z['identity' if args.precond=='jacobi' else 'strength6_permutation'];q64ref=z['q_reference_h64']
        with np.errstate(over='raise',invalid='raise',divide='raise',under='ignore'):
            q,stop,state=iterate(H,chi,B,perm,w,args.arm,args.tol,state=state)
        record.update(stop=stop,preparation_sha256=args.preparation_sha)
        record['status']='RECURSIVE_TARGET' if stop['reason']=='RECURSIVE_TARGET' else 'ITERATION_CAP'
    except Exception as exc:record['exception']=repr(exc)
    if state and H is not None and np.isfinite(state['last_q']).all():
        q=state['last_q'];metrics,g,raw=endpoint(H,chi,q,ref);state['counts']['true_check_H_applications']+=1
        record.update(metrics,counts=state['counts'],iterations=state['counts']['completed_updates'])
        if record['status']=='RECURSIVE_TARGET':record['status']=classify('RECURSIVE_TARGET',metrics['true_eta'],args.tol)
        arrays=serialize_state(state);arrays.update(solution=q,canonical_true_stationarity=g,canonical_raw_gradient=raw,
                                                    permutation=perm,B32=B,w32=w,reference_charge_error=q.astype(float)-ref)
        with (out/'vectors.npz').open('xb') as f:np.savez_compressed(f,**arrays)
        record.update(vectors_sha256=sha(out/'vectors.npz'),charge_error_vs_h64_reference_max_abs=float(np.max(np.abs(q.astype(float)-q64ref))))
        if state['trace']['r']:
            gap=state['trace']['r'][-1].astype(float)+g
            record['recursive_true_residual_gap_relative']=float(np.linalg.norm(gap)/np.linalg.norm(p64(chi.astype(float))))
    elif state:
        with (out/'partial-vectors.npz').open('xb') as f:np.savez_compressed(f,**serialize_state(state))
        record.update(partial_vectors_sha256=sha(out/'partial-vectors.npz'),counts=state.get('counts'))
    if 'meta' in locals():
        try:
            require(sha(args.preparation/'result.json')==args.preparation_sha,'Preparation metadata changed')
            require(sha(args.preparation/'h32_csr.npz')==meta['h32_sha256'] and sha(args.preparation/'arrays.npz')==meta['arrays_sha256'],'Prepared arrays changed')
            for path,digest in meta['input_hashes'].items():require(sha(path)==digest,'Preserved source changed')
            require(sha(Path(__file__))==meta['script_sha256'] and sha(HERE/'PLAN.md')==meta['plan_sha256'],'Frozen source/plan changed')
        except Exception as exc:record.update(status='EVIDENCE_IDENTITY_FAILURE',identity_exception=repr(exc))
    record.update(host_elapsed_seconds=time.perf_counter()-start,neutrality_acceptance='Reported independently; no physical charge acceptance gate')
    write_json(out/'result.json',record)
    print(json.dumps({k:record.get(k) for k in ('status','preconditioner','scalar_arm','eta_target','iterations','true_eta','charge_sum_abs','charge_error_max_abs','exception')}),flush=True)
    return 0 if record['status']=='VERIFIED_TRUE_STATIONARITY_TARGET' else 1


def name(precond,arm,tol):return f'{precond}_{arm}_eta{tol:.0e}'.replace('-','m')


def batch(out,prep):
    out.mkdir(exist_ok=False);seq=[(p,a,t) for p in PRECONDS for a in ARMS for t in TOLS]
    ps=sha(prep/'result.json');require(json.loads((prep/'result.json').read_bytes())['status']=='PASS_FROZEN_PREPARATION','Preparation passed')
    record={'status':'RUNNING','case_sequence':[name(*c) for c in seq],'case_timeout_seconds':120,'batch_timeout_seconds':900,
            'maxiter':500,'preparation_sha256':ps,'script_sha256':sha(Path(__file__)),'plan_sha256':sha(HERE/'PLAN.md'),
            'thread_environment':{'OPENBLAS_NUM_THREADS':'1','OMP_NUM_THREADS':'1','MKL_NUM_THREADS':'1'},'cases':[]}
    write_json(out/'intent.json',record);env=dict(os.environ);env.update(record['thread_environment']);start=time.perf_counter()
    for p,a,t in seq:
        n=name(p,a,t);r={'name':n,'preconditioner':p,'scalar_arm':a,'eta_target':t};remaining=900-(time.perf_counter()-start)
        if remaining<=0:r['status']='NOT_STARTED_BATCH_CAP';record['cases'].append(r);continue
        cap=out/(n+'-capture');cap.mkdir(exist_ok=False)
        argv=[sys.executable,'-B',str(Path(__file__).resolve()),'case','--precond',p,'--arm',a,'--tol',str(t),
              '--preparation',str(prep),'--preparation-sha',ps,'--output-dir',str(out/n)]
        with (cap/'stdout.txt').open('xb') as stdout,(cap/'stderr.txt').open('xb') as stderr:
            try:
                done=subprocess.run(argv,stdout=stdout,stderr=stderr,timeout=min(120,remaining),env=env,check=False)
                r['exit_code']=done.returncode;rp=out/n/'result.json';r['status']=json.loads(rp.read_bytes())['status'] if rp.exists() else 'FAIL_NO_RESULT'
                if rp.exists():r['result_sha256']=sha(rp)
            except subprocess.TimeoutExpired:r.update(status='TIMEOUT',exit_code=124)
        write_json(cap/'result.json',r);record['cases'].append(r);print(n,r['status'],flush=True)
    record['status']='FIXED_BATCH_COMPLETE_NO_QEQ_ACCEPTANCE_CLAIM' if all(c['status'] not in ('TIMEOUT','NOT_STARTED_BATCH_CAP','FAIL_NO_RESULT') for c in record['cases']) else 'PARTIAL_FIXED_BATCH'
    record['host_elapsed_seconds']=time.perf_counter()-start;write_json(out/'batch.json',record);return 0


def main():
    p=argparse.ArgumentParser();sub=p.add_subparsers(dest='mode',required=True)
    prep=sub.add_parser('prepare');prep.add_argument('--output-dir',type=Path,required=True)
    c=sub.add_parser('case')
    for field in ('precond','arm','preparation-sha'):c.add_argument('--'+field,required=True)
    c.add_argument('--tol',type=float,required=True);c.add_argument('--preparation',type=Path,required=True);c.add_argument('--output-dir',type=Path,required=True)
    b=sub.add_parser('batch');b.add_argument('--output-dir',type=Path,required=True);b.add_argument('--preparation',type=Path,required=True)
    args=p.parse_args()
    if args.mode=='prepare':return prepare(args.output_dir)
    if args.mode=='case':return run_case(args)
    return batch(args.output_dir,args.preparation)


if __name__=='__main__':raise SystemExit(main())
