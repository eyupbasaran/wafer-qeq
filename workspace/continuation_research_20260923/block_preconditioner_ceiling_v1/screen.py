"""Seven prospective idealized FP64 controls. Never imports the native solver."""
import os
for key in ('OPENBLAS_NUM_THREADS','MKL_NUM_THREADS','OMP_NUM_THREADS','NUMEXPR_NUM_THREADS'):
    os.environ[key]='1'
import hashlib, importlib.util, json, math, time
from pathlib import Path
import numpy as np
from scipy import sparse
from scipy.linalg import cho_factor, cho_solve

HERE=Path(__file__).resolve().parent
INPUT=Path('C:/Users/eyupa/Documents/ChatGPT/SC Asia/experiments/resident_solver_v1/cpu_control997_v1')
PINS={'inputs/h32_csr.npz':'762d698c587afed8fa16e09a7946b3fee3e844ec3c4d4936ba6bf52305bb7421',
 'inputs/solver-inputs.npz':'6de80db4ea3708c018a216a2f7534716c42d7979ff2ea70e4c2fe47e42c19331',
 'inputs/permutation.npz':'0589af575fe66a19fe30980607c9f0657cf54e952f8699d7b6a38f4e3a11c182',
 'audit_inputs/reference.npz':'c4982c3643fa4061200017bdbf6db91b1015471e859d7a692711acef0fcba8e9'}
AUDITOR_SHA='0cb71b84c63f840d5e08c9b86eb22ea6f9de01985237e9638e2a32ed6f268085'
CASES=[('jacobi',1,'identity')]+[(f'block{b}-{order}',b,order) for b in (3,12,48) for order in ('identity','seed0')]

def need(ok,message):
    if not bool(ok):raise ValueError(message)
def ident(path):
    raw=Path(path).read_bytes();return dict(bytes=len(raw),sha256=hashlib.sha256(raw).hexdigest())
def save(path,value):
    with Path(path).open('x',encoding='utf8') as f:json.dump(value,f,indent=2,allow_nan=False);f.write('\n')
def proj(v):return v-math.fsum(map(float,v))/v.size
def dot(x,y):return math.fsum(float(a)*float(b) for a,b in zip(x,y))
def norm(x):return math.sqrt(dot(x,x))

def make_preconditioner(h,size,perm):
    started=time.monotonic();n=h.shape[0];hp=h[perm,:][:,perm].tocsr();blocks=[]
    for i in range(0,n,size):
        block=hp[i:min(i+size,n),i:min(i+size,n)].toarray()
        c=cho_factor(block,lower=True,check_finite=True)
        inverse=cho_solve(c,np.eye(len(block)),check_finite=True)
        inverse=(inverse+inverse.T)*0.5
        np.linalg.cholesky(inverse)
        blocks.append(inverse)
    m=sparse.block_diag(blocks,format='csr')
    invperm=np.argsort(perm)
    def apply_raw(r):return (m@r[perm])[invperm]
    w=apply_raw(np.ones(n));den=math.fsum(map(float,w));need(den>0,'Positive constraint denominator')
    def apply(r):
        z=apply_raw(r);return z-w*(math.fsum(map(float,z))/den)
    return apply,dict(setup_host_seconds=time.monotonic()-started,stored_dense_coefficients=int(m.nnz),
        number_blocks=len(blocks),largest_block=max(len(b) for b in blocks),block_cholesky_passed=True,
        setup_and_application_native_cost_known=False)

def solve(h,chi,apply,guard):
    rhs=-proj(chi);den=norm(rhs);need(den>0,'Nonzero projected RHS')
    q=np.zeros_like(rhs);r=rhs.copy();z=apply(r);p=proj(z);rho=dot(r,z)
    trace=[];algorithm_h=0;diagnostic_h=0;status='CAP'
    for step in range(1,201):
        guard();v=proj(h@p);algorithm_h+=1;curvature=dot(p,v)
        need(rho>0 and curvature>0,'Positive preconditioned CG scalars')
        alpha=rho/curvature;q=proj(q+alpha*p);r=proj(r-alpha*v)
        true=proj(h@q+chi);diagnostic_h+=1;eta=norm(true)/den
        trace.append(dict(step=step,eta_true=eta,eta_recursive=norm(r)/den,rho=rho,curvature=curvature))
        if eta<=5e-7:status='TRUE_RESIDUAL_RETURN';break
        z=apply(r);next_rho=dot(r,z);p=proj(z+(next_rho/rho)*p);rho=next_rho
    return q,dict(status=status,updates=len(trace),algorithm_Hp=algorithm_h,
        diagnostic_Hq=diagnostic_h,trace=trace,stopping_rule='FP64 true projected eta <= 5e-7',
        arithmetic='FP64 idealized control',native_prediction=False)

def main():
    out=HERE/'result-v1';need(not out.exists(),'Fresh screen output');out.mkdir()
    start=time.monotonic()
    def guard():need(time.monotonic()-start<105,'Fixed scientific screen deadline')
    for name,sha in PINS.items():need(ident(INPUT/name)['sha256']==sha,'Pinned '+name)
    source=ident(Path(__file__));plan=ident(HERE/'PLAN.md')
    save(out/'intent.json',dict(cases=CASES,pins=PINS,source=source,plan=plan,cap=200,tolerance=5e-7,
        scientific_solves_max=7,cpu_only=True,automatic_retry=False))
    need(ident(INPUT/'audit_control.py')['sha256']==AUDITOR_SHA,'Independent auditor identity')
    spec=importlib.util.spec_from_file_location('independent_endpoint_checker',INPUT/'audit_control.py')
    audit=importlib.util.module_from_spec(spec);spec.loader.exec_module(audit)
    h=sparse.load_npz(INPUT/'inputs/h32_csr.npz').astype(np.float64)
    with np.load(INPUT/'inputs/solver-inputs.npz',allow_pickle=False) as z:chi=z['chi'].astype(np.float64)
    with np.load(INPUT/'inputs/permutation.npz',allow_pickle=False) as z:seed0=z['new_to_old'].copy()
    need(h.shape==(3000,3000) and h.nnz==1259670 and (h-h.T).nnz==0,'Frozen complete symmetric matrix')
    need(np.array_equal(np.sort(seed0),np.arange(3000)),'Bijection')
    cases=[]
    for name,size,order in CASES:
        guard();perm=np.arange(3000) if order=='identity' else seed0
        apply,setup=make_preconditioner(h,size,perm)
        q,result=solve(h,chi,apply,guard)
        # Only now expose reference charges to this returned endpoint.
        with np.load(INPUT/'audit_inputs/reference.npz',allow_pickle=False) as z:ref=z['q_reference'].copy();kkt=z['kkt_reference'].copy()
        need(norm(np.r_[h@ref+chi+kkt[-1],math.fsum(map(float,ref))])/norm(chi)<1e-11,'Saved KKT consistency')
        quality=audit.quality(h,chi,q,ref)
        with (out/(name+'.npz')).open('xb') as f:np.savez_compressed(f,q=q)
        record=dict(name=name,block_size=size,order=order,setup=setup,**result,endpoint=quality,
            vector=ident(out/(name+'.npz')))
        save(out/(name+'.json'),record);cases.append(record)
    for name,sha in PINS.items():need(ident(INPUT/name)['sha256']==sha,'Input unchanged')
    need(ident(Path(__file__))==source and ident(HERE/'PLAN.md')==plan,'Prospective sources unchanged')
    base=cases[0]['updates']
    summary=[dict(name=c['name'],updates=c['updates'],update_reduction_fraction=1-c['updates']/base,
        accepted=c['endpoint']['offline_joint_pass'],eta=c['endpoint']['projected_relative_residual'],
        charge=c['endpoint']['charge_max_abs_error'],coefficients=c['setup']['stored_dense_coefficients']) for c in cases]
    report=dict(status='PASS_FIXED_HOST_FP64_SCREEN',source=source,plan=plan,case_count=7,summary=summary,
        native_execution=False,native_fit_qualified=False,speedup_qualified=False,new_algorithm_claimed=False,
        endpoint_auditor_sha256=AUDITOR_SHA,wall_seconds=time.monotonic()-start)
    save(out/'result.json',report);print(json.dumps(report,indent=2))
if __name__=='__main__':main()
