"""Source-ordered auxiliary PCG formulas in explicitly rounded FP32, not LAMMPS emulation."""
import numpy as np

F=np.float32

def need(ok,message):
    if not bool(ok):raise ValueError(message)

def vec(v):
    need(v.dtype==F and v.ndim==1 and np.isfinite(v).all(),'Finite FP32 vector')

def add(a,b):return np.add(a,b,dtype=F)
def sub(a,b):return np.subtract(a,b,dtype=F)
def mul(a,b):return np.multiply(a,b,dtype=F)
def div(a,b):return np.divide(a,b,dtype=F)
def total(v):return np.sum(np.ascontiguousarray(v),dtype=F)
def dot(a,b):return total(mul(a,b))

def predict(sh,th):
    need(sh.dtype==th.dtype==F and sh.shape==th.shape and sh.ndim==2 and sh.shape[0]==4,'Four owned FP32 history slots')
    need(np.isfinite(sh).all() and np.isfinite(th).all(),'Finite histories')
    s=sub(mul(F(4),add(sh[0],sh[2])),add(mul(F(6),sh[1]),sh[3]))
    t=add(th[2],mul(F(3),sub(th[0],th[1])))
    vec(s);vec(t)
    return s,t

def reconstruct(s,t):
    vec(s);vec(t);need(s.shape==t.shape,'Equal auxiliary shapes')
    ss,ts=total(s),total(t)
    need(np.isfinite(ss) and np.isfinite(ts) and ts!=0,'Finite nonzero t sum')
    u=div(ss,ts);q=sub(s,mul(u,t));vec(q)
    need(np.isfinite(u),'Finite neutrality multiplier')
    return q,u,ss,ts

def solve(H,b,B,x0,imax=400,tol=F(1e-6),guard=lambda:None,state=None):
    for v in (b,B,x0):vec(v)
    need(b.shape==B.shape==x0.shape and np.all(B>0),'Consistent positive Jacobi inputs')
    need(H.format=='csr' and H.dtype==F and H.has_canonical_format and H.has_sorted_indices and H.shape==(b.size,b.size),'Canonical FP32 CSR')
    need(type(imax) is int and imax>=1 and np.asarray(tol).dtype==F and 0<tol<1,'Source loop contract')
    state={} if state is None else state
    trace={key:[] for key in ('x','r','z','d','Hd','rho','eta','alpha','beta','dHd')}
    state['trace']=trace
    guard();x=x0.copy();hx=H@x;vec(hx);r=sub(b,hx);z=mul(r,B);d=z.copy()
    bnorm=np.sqrt(dot(b,b),dtype=F);need(np.isfinite(bnorm) and bnorm>0,'Positive RHS norm')
    rho=dot(r,z);need(np.isfinite(rho) and rho>=0,'Nonnegative finite preconditioned residual')
    eta=div(np.sqrt(rho,dtype=F),bnorm)
    state.update(Hx0=hx,bnorm=np.asarray(bnorm,dtype=F))
    def endpoint():
        for key,value in (('x',x),('r',r),('z',z),('d',d),('rho',rho),('eta',eta)):
            need(np.isfinite(value).all(),'Finite recurrence state')
            trace[key].append(value.copy())
    endpoint()
    status='SOURCE_TARGET'
    for _ in range(1,imax):
        if eta<=tol:break
        guard();hd=H@d;vec(hd);curvature=dot(d,hd)
        need(np.isfinite(curvature) and curvature>0 and rho>0,'Positive curvature and active residual')
        alpha=div(rho,curvature);x=add(x,mul(alpha,d));r=sub(r,mul(alpha,hd))
        z=mul(r,B);newrho=dot(r,z)
        need(np.isfinite(newrho) and newrho>=0,'Nonnegative updated residual')
        beta=div(newrho,rho);d=add(z,mul(beta,d));rho=newrho
        eta=div(np.sqrt(rho,dtype=F),bnorm)
        for key,value in (('Hd',hd),('alpha',alpha),('beta',beta),('dHd',curvature)):
            trace[key].append(value.copy())
        endpoint()
    else:status='ITERATION_CAP'
    arrays={key:np.asarray(value,dtype=F).reshape((-1,b.size) if key in ('x','r','z','d','Hd') else (-1,)) for key,value in trace.items()}
    arrays.update(Hx0=hx,bnorm=np.asarray(bnorm,dtype=F))
    return dict(arrays=arrays,status=status)

def counts(updates,n,nnz):
    """Logical elementary work, excluding data movement/reduction implementation costs."""
    return dict(initial_H_products=1,krylov_H_products=updates,completed_updates=updates,
        logical_sum_reductions=2+2*updates,inverse_actions=1+updates,
        inverse_scalar_multiplies=n*(1+updates),vector_multiplies=3*n*updates,
        vector_add_sub=n*(1+3*updates),dot_scalar_multiplies=n*(2+2*updates),
        scalar_divisions=1+3*updates,scalar_square_roots=2+updates,
        H_coefficient_multiplies=nnz*(1+updates),source_returned_matvecs=1+updates)
