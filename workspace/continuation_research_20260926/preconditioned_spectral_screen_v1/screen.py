"""Fixed host-only screen of preconditioned low/high spectral corrections."""
import os
for key in ('OPENBLAS_NUM_THREADS','MKL_NUM_THREADS','OMP_NUM_THREADS','NUMEXPR_NUM_THREADS'):
    os.environ[key]='1'
import argparse, hashlib, importlib.util, json, time
from pathlib import Path
import numpy as np
from scipy import sparse
from scipy.sparse.linalg import LinearOperator, eigsh

HERE=Path(__file__).resolve().parent
PRIOR=HERE.parent/'spectral_coarse_ceiling_v1/screen.py'
PRIOR_SHA='a2dc84e13c223dfa400c5603ae036de4cc7fa842100263df3227cca66c4ddff9'

def prior():
    raw=PRIOR.read_bytes()
    if hashlib.sha256(raw).hexdigest()!=PRIOR_SHA: raise ValueError('Frozen prior screen')
    spec=importlib.util.spec_from_file_location('frozen_coarse',PRIOR)
    m=importlib.util.module_from_spec(spec); exec(compile(raw,str(PRIOR),'exec'),m.__dict__)
    return m

def factors(h):
    l=1/np.sqrt(h.diagonal()); u=l/np.linalg.norm(l)
    def t(v): return v-u*(u@v) if v.ndim==1 else v-u[:,None]*(u@v)[None,:]
    def f(v): return l*t(v) if v.ndim==1 else l[:,None]*t(v)
    def ft(v): return t(l*v if v.ndim==1 else l[:,None]*v)
    return l,u,t,f,ft

def main(output):
    c=prior(); s=c.helper(); out=Path(output).resolve()
    s.need(out.parent==HERE and not out.exists(),'Exclusive direct output')
    for name,sha in s.PINS.items(): s.need(s.ident(s.INPUT/name)['sha256']==sha,'Pinned '+name)
    s.need(s.ident(s.INPUT/'audit_control.py')['sha256']==s.AUDITOR_SHA,'Pinned endpoint checker')
    out.mkdir(); started=time.monotonic(); source=s.ident(__file__); plan=s.ident(HERE/'PLAN.md')
    def guard(): s.need(time.monotonic()-started<105,'Fixed cooperative bound')
    s.save(out/'intent.json',dict(cases=['jacobi','low32','high8','high32','ends32'],
        source=source,plan=plan,prior_sha256=PRIOR_SHA,input_pins=s.PINS,
        arpack_calls=2,k=32,ncv=96,tol=1e-7,maxiter=1000,seed=260926,
        solves_max=5,automatic_retry=False,native_execution=False))
    try:
        h=sparse.load_npz(s.INPUT/'inputs/h32_csr.npz').astype('f8'); n=h.shape[0]
        s.need(h.shape==(3000,3000) and h.nnz==1259670 and (h-h.T).nnz==0,'Original complete symmetric H')
        l,u,t,f,ft=factors(h); lift=float(np.max(l*l)*np.max(np.asarray(abs(h).sum(axis=1))))+1
        spectra={}; bases={}
        for name,which in (('low','SA'),('high','LA')):
            calls=[0]; begin=time.monotonic()
            def mv(v):
                guard(); calls[0]+=1
                return ft(h@f(v))+(lift*u*(u@v) if name=='low' else 0)
            op=LinearOperator((n,n),matvec=mv,dtype='f8')
            v0=t(np.random.default_rng(260926).standard_normal(n))
            values,vectors=eigsh(op,k=32,which=which,ncv=96,tol=1e-7,maxiter=1000,v0=v0)
            order=np.argsort(values) if name=='low' else np.argsort(-values)
            values=values[order]; vectors=vectors[:,order]; z=f(vectors)
            residual=ft(h@z)-vectors*values
            rel=np.linalg.norm(residual,axis=0)/np.maximum(np.abs(values),1e-300)
            s.need(np.all(values>0) and rel.max()<5e-6 and np.max(abs(z.sum(axis=0)))<1e-6,'Qualified '+name+' preconditioned modes')
            with (out/(name+'-basis.npz')).open('xb') as fp:
                np.savez_compressed(fp,z=z,v=vectors,eigenvalues=values,relative_residual=rel)
            bases[name]=z
            spectra[name]=dict(eigenvalues=values.tolist(),eigen_relative_residual_max=float(rel.max()),
                eigensolver_H_products=calls[0],residual_check_H_products=32,
                host_seconds=time.monotonic()-begin,basis=s.ident(out/(name+'-basis.npz')))
        # No RHS or reference charge has been loaded before both basis checks.
        with np.load(s.INPUT/'inputs/solver-inputs.npz',allow_pickle=False) as z: chi=z['chi'].astype('f8')
        base,_=s.make_preconditioner(h,1,np.arange(n))
        definitions=[('jacobi',None),('low32',bases['low']),('high8',bases['high'][:,:8]),
            ('high32',bases['high']),('ends32',np.column_stack((bases['low'][:,:16],bases['high'][:,:16])))]
        cases=[]
        for name,basis in definitions:
            guard(); begin=time.monotonic(); rank=0 if basis is None else basis.shape[1]
            if rank: apply,state=c.balanced(h,basis,base,guard)
            else:
                state=dict(calls=[0])
                def apply(r): state['calls'][0]+=1; return base(r)
            setup=time.monotonic()-begin; begin=time.monotonic()
            q,result=s.solve(h,chi,apply,guard)
            with (out/(name+'.npz')).open('xb') as fp: np.savez_compressed(fp,q=q)
            entry=dict(name=name,rank=rank,**result,preconditioner_applications=state['calls'][0],
                extra_rank_vector_reductions=2*state['calls'][0] if rank else 0,
                extra_global_dot_scalars=2*rank*state['calls'][0],setup_AZ_H_products=rank,
                stored_Z_and_AZ_coefficients=2*n*rank,coarse_dense_coefficients=rank*rank,
                setup_host_seconds=setup,solve_host_seconds=time.monotonic()-begin,
                vector=s.ident(out/(name+'.npz')),native_cost_known=False)
            s.save(out/(name+'.json'),entry); cases.append(entry)
        with np.load(s.INPUT/'audit_inputs/reference.npz',allow_pickle=False) as z:
            ref=z['q_reference'].copy(); kkt=z['kkt_reference'].copy()
        s.need(s.norm(np.r_[h@ref+chi+kkt[-1],sum(ref)])/s.norm(chi)<1e-11,'Saved reference consistency')
        path=s.INPUT/'audit_control.py'; spec=importlib.util.spec_from_file_location('independent_quality',path)
        audit=importlib.util.module_from_spec(spec); spec.loader.exec_module(audit)
        summary=[]
        for entry in cases:
            with np.load(out/(entry['name']+'.npz'),allow_pickle=False) as z: q=z['q'].copy()
            quality=audit.quality(h,chi,q,ref); s.save(out/(entry['name']+'-endpoint.json'),quality)
            summary.append(dict(name=entry['name'],rank=entry['rank'],updates=entry['updates'],
                update_reduction_fraction=1-entry['updates']/cases[0]['updates'],endpoint=quality,
                extra_rank_vector_reductions=entry['extra_rank_vector_reductions'],
                extra_global_dot_scalars=entry['extra_global_dot_scalars']))
        for name,sha in s.PINS.items(): s.need(s.ident(s.INPUT/name)['sha256']==sha,'Unchanged '+name)
        s.need(source==s.ident(__file__) and plan==s.ident(HERE/'PLAN.md'),'Prospective source/plan unchanged')
        result=dict(status='PASS_FIXED_PRECONDITIONED_SPECTRAL_HOST_SCREEN',summary=summary,spectra=spectra,
            setup_H_products=sum(v['eigensolver_H_products']+v['residual_check_H_products'] for v in spectra.values()),
            preconditioned_extreme_ratio=spectra['high']['eigenvalues'][0]/spectra['low']['eigenvalues'][0],
            native_execution=False,FP32_qualified=False,speedup_qualified=False,new_algorithm_claimed=False,
            basis_reuse_across_frames_tested=False,
            deserves_cost_followup=any(r['rank'] and r['update_reduction_fraction']>=0.30 and r['endpoint']['offline_joint_pass'] for r in summary),
            source=source,plan=plan,wall_seconds=time.monotonic()-started)
        s.save(out/'result.json',result); print(json.dumps(result,indent=2))
    except Exception as exc:
        s.save(out/'failure.json',dict(error=repr(exc),wall_seconds=time.monotonic()-started)); raise

if __name__=='__main__':
    p=argparse.ArgumentParser(); p.add_argument('--output',required=True,type=Path); main(p.parse_args().output)
