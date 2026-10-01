"""Hoisted exact PCG adapter and practical FP64 library-return controls."""
import numpy as np
from scipy.sparse.linalg import LinearOperator, cg, minres
from common import ROOT,load,need
prior=load('preserved_equal_stop_engines',ROOT/'equal_stop_controls_20261001_v1/engines.py')
Direct=prior.Direct

class PreparedPCG:
    """Compile once per arm/sequence; invocation is deliberately single-threaded."""
    def __init__(self,ops):
        self.operator=None;self.calls=0;namespace=dict(ops.core.__dict__)
        def once(H,chi,B,w,arm):
            op=self.operator
            need(op is not None and self.calls==0 and H is op.H and chi is op.chi and B is op.B and w is op.w,'Matching single operator')
            self.calls+=1;return op
        namespace['Ops']=once
        self.source=prior.pcg_source(ops.core)
        exec(compile(self.source,'hoisted-equal-stop-pcg','exec'),namespace)
        self.iterate=namespace['iterate']
    def solve(self,operator,q0,guard=lambda:None,state=None):
        need(self.operator is None,'No concurrent/reentrant prepared PCG')
        self.operator=operator;self.calls=0
        try:
            result=self.iterate(operator.H,operator.chi,operator.B,operator.w,'kahan_hq',q0,state=state,guard=guard)
            need(self.calls==1,'Exactly one operator constructor');return result
        finally:self.operator=None

class Minres(prior.old.Control):
    def callback(self,x):
        self.guard();self.updates+=1;self.callbacks.append(x.copy())
    def solve(self,q0):
        self.den=self.op.norm(-self.op.project(self.op.chi,'initial_denominator',2),'recursive_denominator')
        ok=self.checkpoint(np.r_[q0.astype(np.float64),0.],'initial');info=None
        self.lambda_initial=-float(np.mean(self.arrays[0][2].astype(np.float64)))
        self.x_initial=np.r_[self.q.astype(np.float64),self.lambda_initial]
        self.library_x=self.x_initial.copy()
        if not ok:
            self.library_x,info=minres(self.A,np.r_[-self.chi,0.],x0=self.x_initial,rtol=1e-10,maxiter=200,
                M=self.M,callback=self.callback,check=True,show=False,shift=0.)
            ok=self.checkpoint(self.library_x,'library_return') and info==0
        return self.q,dict(status='ONLINE_CANDIDATE_RETURNED' if ok else 'ONLINE_REJECTED',library_info=info,
            updates=self.updates,H64=self.h64,H32_checkpoint=self.op.count['H32_checkpoint'],M_products=self.m,
            lambda_initial=self.lambda_initial,endpoint=self.checkpoints[-1],stopping='LIBRARY_RTOL_1e-10_THEN_FP32_GATE')
    def trace(self):
        r=super().trace();r.update(x_initial=self.x_initial.copy(),library_x=self.library_x.copy());return r

class ProjectedCG(prior.old.Control):
    """A=PHP+J, M=P diag(H)^-1 P+J, J=11'/n. On the neutral subspace A=PHP.

    No new algorithm claim. For SPD H, both full-space operators are SPD.
    Every H/M call is charged; only initial and library-return FP32 gates apply.
    """
    def __init__(self,op,H,chi,guard=lambda:None):
        super().__init__(op,H,chi,guard)
        self.A=LinearOperator((self.n,self.n),matvec=self.matvec,dtype=np.float64)
        self.M=LinearOperator(self.A.shape,matvec=self.psolve,dtype=np.float64)
    @staticmethod
    def project(x):return x-np.mean(x,dtype=np.float64)
    def matvec(self,x):
        self.budget();self.h64+=1
        return self.project(self.H@self.project(x))+np.mean(x,dtype=np.float64)
    def psolve(self,x):
        self.guard();self.m+=1
        return self.project(self.diagonal[:-1]*self.project(x))+np.mean(x,dtype=np.float64)
    def callback(self,x):
        self.guard();self.updates+=1;self.callbacks.append(x.copy())
    def solve(self,q0):
        self.den=self.op.norm(-self.op.project(self.op.chi,'initial_denominator',2),'recursive_denominator')
        ok=self.checkpoint(q0.astype(np.float64),'initial');info=None
        self.x_initial=self.project(self.q.astype(np.float64));self.library_x=self.x_initial.copy()
        if not ok:
            self.library_x,info=cg(self.A,-self.project(self.chi),x0=self.x_initial,rtol=1e-10,atol=0.,maxiter=200,
                M=self.M,callback=self.callback)
            ok=self.checkpoint(self.library_x,'library_return') and info==0
        return self.q,dict(status='ONLINE_CANDIDATE_RETURNED' if ok else 'ONLINE_REJECTED',library_info=info,
            updates=self.updates,H64=self.h64,H32_checkpoint=self.op.count['H32_checkpoint'],M_products=self.m,
            endpoint=self.checkpoints[-1],stopping='LIBRARY_RTOL_1e-10_THEN_FP32_GATE')
    def trace(self):
        return dict(callback_q64=np.asarray(self.callbacks,dtype=np.float64).reshape(-1,self.n),
            x_initial=self.x_initial.copy(),library_x=self.library_x.copy(),
            checkpoint_q=np.stack([x[0] for x in self.arrays]),checkpoint_Hq=np.stack([x[1] for x in self.arrays]),
            checkpoint_raw=np.stack([x[2] for x in self.arrays]),checkpoint_r=np.stack([x[3] for x in self.arrays]))
