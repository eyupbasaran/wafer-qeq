"""Fixed FP64 constrained-PCG screen; no imports with source-case side effects."""
from pathlib import Path
import hashlib,json,math,time
import numpy as np
from scipy import sparse

MILESTONES=(('primary',1e-6,1e-6),('sensitivity',1e-8,1e-8))
NEUTRALITY=1e-10
REDUCTIONS=('sum_initial_projection','norm_rhs','sum_constraint_setup','sum_constraint_action',
 'dot_rho','dot_pHp_diagnostic','dot_pnorm_diagnostic','sum_operator_projection','dot_pPHp',
 'norm_recursive','sum_certificate_projection','norm_certificate','sum_neutrality','max_charge_error')

def require(ok,message):
    if not bool(ok):raise ValueError(message)
def sha(path):
    h=hashlib.sha256()
    with Path(path).open('rb') as f:
        for block in iter(lambda:f.read(1048576),b''):h.update(block)
    return h.hexdigest()
def write_json(path,value):
    with Path(path).open('x',encoding='utf8') as f:json.dump(value,f,indent=2,allow_nan=False)
def write_npz(path,arrays):
    with Path(path).open('xb') as f:np.savez_compressed(f,**arrays)
def canonical_groups(groups,n,rows=3):
    g=np.asarray(groups)
    require(g.ndim==2 and g.shape==(n//rows,rows) and n%rows==0 and g.dtype.kind in 'iu','Exact group shape/type')
    require(np.array_equal(np.sort(g.ravel()),np.arange(n)),'Exact group cover')
    return np.sort(g.astype(np.int64,copy=False),axis=1)

class CholeskyBlocks:
    """Canonical vector I/O, sorted group internals, common separate FP64 operations."""
    def __init__(self,h,groups,jacobi=False):
        require(sparse.isspmatrix_csr(h) and h.dtype==np.dtype('f8') and h.shape[0]==h.shape[1],'FP64 square CSR')
        self.n=h.shape[0];self.groups=canonical_groups(groups,self.n);self.jacobi=bool(jacobi)
        diag=h.diagonal();require(np.isfinite(diag).all() and np.all(diag>0),'Positive finite diagonal')
        self.diagonal=diag.copy();self.lower=None;start=time.perf_counter()
        if jacobi:
            self.info=dict(kind='Jacobi division',blocks=self.n,block_size=1,minimum_block_eigenvalue=float(diag.min()),
                           maximum_factorization_error=0.,cholesky_all_pass=True)
        else:
            r=3;blocks=np.empty((len(self.groups),r,r),dtype=np.float64)
            for i,group in enumerate(self.groups):blocks[i]=h[group][:,group].toarray()
            require(np.isfinite(blocks).all() and np.array_equal(blocks,blocks.transpose(0,2,1)),'Exact block symmetry')
            minimum=float(np.linalg.eigvalsh(blocks).min());require(minimum>0,'Numerically positive small blocks')
            self.lower=np.linalg.cholesky(blocks)
            error=float(np.max(np.abs(self.lower@self.lower.transpose(0,2,1)-blocks)))
            require(error<=2e-12*max(1.,float(np.max(np.abs(blocks)))),'Small Cholesky factorization check')
            self.info=dict(kind='Common Cholesky triangular solves; no cached inverse',blocks=len(self.groups),block_size=3,
                           minimum_block_eigenvalue=minimum,maximum_factorization_error=error,cholesky_all_pass=True)
        self.info.update(setup_host_seconds=time.perf_counter()-start,
                         global_spd_certificate=False,vector_io_order='Canonical original source row order')
    def apply(self,vector):
        v=np.asarray(vector);require(v.shape==(self.n,) and v.dtype==np.dtype('f8'),'Base inverse vector ABI')
        if self.jacobi:return v/self.diagonal
        rhs=v[self.groups];y=np.empty_like(rhs);x=np.empty_like(rhs);L=self.lower
        for i in range(3):
            y[:,i]=rhs[:,i]
            for j in range(i):y[:,i]-=L[:,i,j]*y[:,j]
            y[:,i]/=L[:,i,i]
        for i in range(2,-1,-1):
            x[:,i]=y[:,i]
            for j in range(i+1,3):x[:,i]-=L[:,j,i]*x[:,j]
            x[:,i]/=L[:,i,i]
        result=np.empty(self.n,dtype=np.float64);result[self.groups]=x
        return result

def new_counters():
    names=('H_krylov','H_certificate','B_setup_actions','B_recurrence_actions','C_actions','completed_updates',
           'q_axpy','r_axpy','p_axpy','C_axpy','projection_vector_subtractions','scalar_alpha_divisions','scalar_beta_divisions',
           'scalar_constraint_divisions','attempts','q_reprojections','r_reprojections','p_reprojections','residual_replacements')+REDUCTIONS
    return {name:0 for name in names}
def snapshot(c):
    return dict(c,H_total=c['H_krylov']+c['H_certificate'],logical_scalar_reductions=sum(c[k] for k in REDUCTIONS),
                B_total_actions=c['B_setup_actions']+c['B_recurrence_actions'])
def project(v,c,name):
    c[name]+=1;c['projection_vector_subtractions']+=1
    return v-math.fsum(v)/len(v)
def certificate_metrics(projected_gradient,q,qref,denominator,c):
    c['norm_certificate']+=1;c['sum_neutrality']+=1;c['max_charge_error']+=1
    value=float(np.linalg.norm(projected_gradient))
    eta=value/denominator if denominator else (0. if value==0 else math.inf)
    return dict(true_eta=eta,charge_error_max=float(np.max(np.abs(q-qref))),neutrality_abs=abs(math.fsum(q)))
def satisfied(metrics,eta,qerror):
    return metrics['true_eta']<=eta and metrics['charge_error_max']<=qerror and metrics['neutrality_abs']<=NEUTRALITY

def observe(h,chi,qref,base,maxiter=500,checkpoint=None,guard=None):
    """One continuous trajectory. checkpoint(name,arrays,record) persists each attempt.

    The guard is parent-supplied; it may raise on deadline/RSS/output bounds. Every
    completed or failed attempt is exposed to checkpoint before this function returns.
    """
    chi=np.asarray(chi);qref=np.asarray(qref);n=len(chi)
    require(chi.dtype==qref.dtype==np.dtype('f8') and chi.shape==qref.shape==(n,),'FP64 vector ABI')
    require(h.shape==(n,n) and n==base.n and np.isfinite(chi).all() and np.isfinite(qref).all(),'Problem shape/finiteness')
    require(type(maxiter) is int and 0<maxiter<=500,'Iteration cap')
    checkpoint=checkpoint or (lambda name,arrays,record:None);guard=guard or (lambda:None)
    c=new_counters();milestones={key:None for key,_,_ in MILESTONES};q=np.zeros(n,dtype=np.float64)
    trace=[];reason='ERROR';failure=None;last_metrics=None;last_attempt=0
    initial={};p=z=None;rho=None;w=None;d=None;attempted_checkpoints=set()
    def result():
        summary=dict(status=reason,error=failure,counts=snapshot(c),milestones=milestones,
                     final_metrics=last_metrics,last_attempt=last_attempt,maxiter=maxiter,
                     initial_guess='neutral zero',operator_order='canonical source CSR; no ownership permutation',
                     scalar_semantics='FP64 numpy.dot/numpy.linalg.norm; math.fsum projections/constraint sums',
                     preconditioner=base.info,global_spd_certificate=False,
                     reference_charge_gate='Offline oracle, not a deployable stopping policy',
                     performance_result=None)
        return q.copy(),summary,trace
    def emit(name,arrays,record):
        require(name not in attempted_checkpoints,'Duplicate checkpoint attempt')
        attempted_checkpoints.add(name)
        item=dict(record,counts=snapshot(c));trace.append(dict(name=name,record=item))
        checkpoint(name,arrays,item)
    def constrain(residual):
        c['B_recurrence_actions']+=1;y=base.apply(residual);c['C_actions']+=1
        c['sum_constraint_action']+=1;c['scalar_constraint_divisions']+=1
        scalar=math.fsum(y)/d;c['C_axpy']+=1;value=y-w*scalar
        c['dot_rho']+=1;rr=float(np.dot(residual,value))
        return value,rr
    def milestone_check(metrics,iteration):
        for key,eta,qerr in MILESTONES:
            if milestones[key] is None and satisfied(metrics,eta,qerr):milestones[key]=dict(iteration=iteration,metrics=metrics.copy(),counts=snapshot(c))
        return milestones['sensitivity'] is not None
    try:
        guard();projected_chi=project(chi,c,'sum_initial_projection');r=-projected_chi
        c['norm_rhs']+=1;denominator=float(np.linalg.norm(projected_chi))
        c['B_setup_actions']+=1;w=base.apply(np.ones(n,dtype=np.float64));c['sum_constraint_setup']+=1;d=math.fsum(w)
        require(np.isfinite(w).all() and math.isfinite(d) and d>0,'Positive finite constraint denominator')
        initial.update(q=q.copy(),r=r.copy(),constraint_w=w.copy(),constraint_d=np.array(d),projected_chi=projected_chi.copy())
        # q0=0 is known exactly; its gradient is chi and requires no H*0.
        last_metrics=certificate_metrics(projected_chi,q,qref,denominator,c)
        if milestone_check(last_metrics,0):
            reason='PASS_TIGHT_JOINT_GATE';emit('initial',initial,dict(metrics=last_metrics,denominator=denominator));return result()
        require(denominator>0,'Zero projected RHS but reference/gates inconsistent')
        z,rho=constrain(r);initial.update(z=z.copy(),rho=np.array(rho))
        require(np.isfinite(z).all() and math.isfinite(rho) and rho>0,'Nonpositive/nonfinite r^T C r')
        p=z.copy();initial['p']=p.copy()
        emit('initial',initial,dict(metrics=last_metrics,denominator=denominator))
        for step in range(1,maxiter+1):
            last_attempt=step;payload=dict(q_before=q.copy(),r_before=r.copy(),p=p.copy(),z=z.copy(),rho=np.array(rho))
            record=dict(attempt=step,status='ATTEMPT_FAILED')
            try:
                guard();c['attempts']+=1
                c['H_krylov']+=1;a=h@p;payload['Hp']=a.copy()
                c['dot_pnorm_diagnostic']+=1;pp=float(np.dot(p,p))
                c['dot_pHp_diagnostic']+=1;php=float(np.dot(p,a));record.update(p_norm2=pp,pHp=php)
                require(np.isfinite(a).all() and math.isfinite(pp) and math.isfinite(php) and pp>0 and php>0,'Nonpositive/nonfinite p^T H p')
                v=project(a,c,'sum_operator_projection');payload['PHp']=v.copy()
                c['dot_pPHp']+=1;curvature=float(np.dot(p,v));record['pPHp']=curvature
                require(math.isfinite(curvature) and curvature>0,'Nonpositive/nonfinite p^T P H p')
                c['scalar_alpha_divisions']+=1;alpha=rho/curvature;record['alpha']=alpha
                c['q_axpy']+=1;q=q+alpha*p;c['r_axpy']+=1;r=r-alpha*v
                payload.update(q_after=q.copy(),r_after=r.copy())
                require(np.isfinite(q).all() and np.isfinite(r).all(),'Nonfinite completed update')
                c['completed_updates']+=1;c['norm_recursive']+=1;record['recursive_eta']=float(np.linalg.norm(r)/denominator)
                c['H_certificate']+=1;gradient=h@q+chi;payload['true_gradient']=gradient.copy()
                residual=project(gradient,c,'sum_certificate_projection');payload['true_stationarity']=residual.copy()
                require(np.isfinite(residual).all(),'Nonfinite true stationarity')
                last_metrics=certificate_metrics(residual,q,qref,denominator,c);record['metrics']=last_metrics.copy()
                reached=milestone_check(last_metrics,step);record['status']='COMPLETED_UPDATE'
                if reached:
                    reason='PASS_TIGHT_JOINT_GATE';emit(f'attempt-{step:04d}',payload,record);break
                if step==maxiter:
                    reason='CAP_WITHOUT_TIGHT_GATE';emit(f'attempt-{step:04d}',payload,record);break
                newz,newrho=constrain(r);payload['z_next']=newz.copy();record['rho_next']=newrho
                require(np.isfinite(newz).all() and math.isfinite(newrho) and newrho>0,'Nonpositive/nonfinite r^T C r')
                c['scalar_beta_divisions']+=1;beta=newrho/rho;record['beta']=beta
                c['p_axpy']+=1;p=newz+beta*p;payload['p_next']=p.copy();z=newz;rho=newrho
                require(np.isfinite(p).all(),'Nonfinite next direction')
                emit(f'attempt-{step:04d}',payload,record)
            except BaseException as exc:
                record['error']=repr(exc)
                if f'attempt-{step:04d}' not in attempted_checkpoints:emit(f'attempt-{step:04d}',payload,record)
                raise
    except BaseException as exc:
        failure=repr(exc);reason='RESOURCE_OR_TIME_BOUND' if isinstance(exc,TimeoutError) else 'BREAKDOWN_OR_ERROR'
        if not trace and initial:emit('initial-failed',initial,dict(error=failure))
    return result()
