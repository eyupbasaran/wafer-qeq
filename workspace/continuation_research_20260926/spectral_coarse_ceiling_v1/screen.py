"""Three prospective FP64 spectral-coarse controls; no native-performance claim."""
import os
for key in ('OPENBLAS_NUM_THREADS','MKL_NUM_THREADS','OMP_NUM_THREADS','NUMEXPR_NUM_THREADS'):
    os.environ[key]='1'
import argparse
import importlib.util
import json
from pathlib import Path
import time
import numpy as np
from scipy import sparse
from scipy.linalg import cho_factor, cho_solve
from scipy.sparse.linalg import LinearOperator, eigsh

HERE=Path(__file__).resolve().parent
HELPER=HERE.parents[1]/'continuation_research_20260923/block_preconditioner_ceiling_v1/screen.py'
HELPER_SHA='326daa62b8876cb271c4b6b66a083c1c9f14e9deeab3f232f7febe38bab0c5a4'


def helper():
    import hashlib
    raw=HELPER.read_bytes()
    if hashlib.sha256(raw).hexdigest()!=HELPER_SHA:
        raise ValueError('Fixed prior FP64 solver helper')
    spec=importlib.util.spec_from_file_location('spectral_prior_control',HELPER)
    m=importlib.util.module_from_spec(spec)
    exec(compile(raw,str(HELPER),'exec'),m.__dict__)
    return m


def project(a):
    return a-np.mean(a,axis=0)


def balanced(h, z, base, guard=lambda:None):
    z=project(z)
    z,_=np.linalg.qr(z,mode='reduced')
    az=project(h@z)
    e=(z.T@az); e=(e+e.T)*0.5
    factor=cho_factor(e,lower=True)
    calls=[0]
    def apply(r):
        guard(); calls[0]+=1
        w=cho_solve(factor,z.T@r)
        v=base(r-az@w)
        t=cho_solve(factor,az.T@v)
        return v+z@(w-t)
    return apply,dict(z=z,az=az,e=e,calls=calls)


def main(output):
    s=helper(); output=Path(output).resolve()
    s.need(output.parent==HERE and not output.exists(),'Fresh direct screen output')
    for name,sha in s.PINS.items(): s.need(s.ident(s.INPUT/name)['sha256']==sha,'Pinned original '+name)
    s.need(s.ident(s.INPUT/'audit_control.py')['sha256']==s.AUDITOR_SHA,'Pinned independent endpoint checker')
    output.mkdir(); start=time.monotonic()
    def guard(): s.need(time.monotonic()-start<105,'Bounded cooperative host screen')
    source=s.ident(__file__); plan=s.ident(HERE/'PLAN.md')
    s.save(output/'intent.json',dict(ranks=[0,8,32],source=source,plan=plan,helper_sha256=HELPER_SHA,
        input_pins=s.PINS,seed=260926,k=32,ncv=96,maxiter=1000,eigen_tolerance=1e-7,
        solves_max=3,automatic_retry=False,native_execution=False))
    try:
        h=sparse.load_npz(s.INPUT/'inputs/h32_csr.npz').astype('f8')
        s.need(h.shape==(3000,3000) and h.nnz==1259670 and (h-h.T).nnz==0,'Original complete symmetric H')
        n=h.shape[0]; lift=float(np.max(np.asarray(abs(h).sum(axis=1))))+1
        eigen_calls=[0]
        def mv(v):
            guard(); eigen_calls[0]+=1
            return project(h@project(v))+lift*np.mean(v)
        op=LinearOperator((n,n),matvec=mv,dtype='f8')
        rng=np.random.default_rng(260926); v0=project(rng.standard_normal(n))
        eigen_start=time.monotonic()
        eigenvalues,basis=eigsh(op,k=32,which='SA',ncv=96,tol=1e-7,maxiter=1000,v0=v0)
        order=np.argsort(eigenvalues); eigenvalues=eigenvalues[order]; basis=basis[:,order]
        residual=project(h@basis)-basis*eigenvalues
        relative=np.linalg.norm(residual,axis=0)/np.maximum(np.abs(eigenvalues),1e-300)
        s.need(np.all(eigenvalues>0) and float(relative.max())<5e-6 and
            float(np.max(np.abs(basis.sum(axis=0))))<1e-6,'Neutral positive low-mode residuals')
        eigen_seconds=time.monotonic()-eigen_start
        with (output/'basis.npz').open('xb') as f:
            np.savez_compressed(f,z=basis,eigenvalues=eigenvalues,relative_residuals=relative)
        # Basis construction has never loaded chi or reference charges.
        with np.load(s.INPUT/'inputs/solver-inputs.npz',allow_pickle=False) as z:
            chi=z['chi'].astype('f8')
        base,base_setup=s.make_preconditioner(h,1,np.arange(n))
        cases=[]
        for rank in (0,8,32):
            guard(); build=time.monotonic()
            if rank:
                apply,state=balanced(h,basis[:,:rank],base,guard)
            else:
                state=dict(calls=[0])
                def apply(r): state['calls'][0]+=1; return base(r)
            construction=time.monotonic()-build
            begin=time.monotonic(); q,result=s.solve(h,chi,apply,guard)
            elapsed=time.monotonic()-begin
            name='rank%d'%rank
            with (output/(name+'.npz')).open('xb') as f: np.savez_compressed(f,q=q)
            entry=dict(name=name,rank=rank,**result,preconditioner_applications=state['calls'][0],
                extra_rank_vector_reductions=2*state['calls'][0] if rank else 0,
                extra_global_dot_scalars=2*rank*state['calls'][0],
                setup_AZ_H_products=rank,stored_Z_and_AZ_coefficients=2*n*rank,
                coarse_dense_coefficients=rank*rank,ideal_FP32_basis_bytes_per_three_row_owner=24*rank,
                coarse_root_FP32_matrix_bytes_if_replicated_or_root_stored=4*rank*rank,
                coarse_setup_host_seconds=construction,solve_host_seconds=elapsed,
                vector=s.ident(output/(name+'.npz')),native_cost_known=False)
            s.save(output/(name+'.json'),entry); cases.append(entry)
        # Reference is withheld until every trajectory has terminated.
        with np.load(s.INPUT/'audit_inputs/reference.npz',allow_pickle=False) as z:
            ref=z['q_reference'].copy(); kkt=z['kkt_reference'].copy()
        s.need(s.norm(np.r_[h@ref+chi+kkt[-1],sum(ref)])/s.norm(chi)<1e-11,'Saved KKT consistency')
        path=s.INPUT/'audit_control.py'; spec=importlib.util.spec_from_file_location('spectral_independent_quality',path)
        audit=importlib.util.module_from_spec(spec); spec.loader.exec_module(audit)
        summary=[]
        for entry in cases:
            with np.load(output/(entry['name']+'.npz'),allow_pickle=False) as z: q=z['q'].copy()
            quality=audit.quality(h,chi,q,ref)
            s.save(output/(entry['name']+'-endpoint.json'),quality)
            summary.append(dict(rank=entry['rank'],updates=entry['updates'],
                update_reduction_fraction=1-entry['updates']/cases[0]['updates'],
                endpoint=quality,extra_rank_vector_reductions=entry['extra_rank_vector_reductions'],
                extra_global_dot_scalars=entry['extra_global_dot_scalars']))
        for name,sha in s.PINS.items(): s.need(s.ident(s.INPUT/name)['sha256']==sha,'Inputs unchanged '+name)
        s.need(source==s.ident(__file__) and plan==s.ident(HERE/'PLAN.md'),'Prospective source/plan unchanged')
        result=dict(status='PASS_FIXED_HOST_SPECTRAL_CEILING_SCREEN',summary=summary,eigen_setup_host_seconds=eigen_seconds,
            eigen_setup_H_products=eigen_calls[0]+32,eigensolver_matvec_H_products=eigen_calls[0],
            basis_residual_check_H_products=32,lowest_eigenvalue=float(eigenvalues[0]),
            largest_selected_eigenvalue=float(eigenvalues[-1]),eigen_relative_residual_max=float(relative.max()),
            basis=s.ident(output/'basis.npz'),native_execution=False,FP32_qualified=False,
            speedup_qualified=False,new_algorithm_claimed=False,basis_reuse_across_frames_tested=False,
            deserves_cost_followup=any(r['rank'] and r['update_reduction_fraction']>=0.30 and r['endpoint']['offline_joint_pass'] for r in summary),
            source=source,plan=plan,wall_seconds=time.monotonic()-start)
        s.save(output/'result.json',result); print(json.dumps(result,indent=2))
    except Exception as exc:
        s.save(output/'failure.json',dict(status='FAIL_SPECTRAL_CEILING_SCREEN',error=repr(exc),wall_seconds=time.monotonic()-start))
        raise


if __name__=='__main__':
    parser=argparse.ArgumentParser(); parser.add_argument('--output',type=Path,required=True)
    main(parser.parse_args().output)
