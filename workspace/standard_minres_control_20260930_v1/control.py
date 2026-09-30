"""Standard FP64 library recurrence, frozen FP32 checkpoint gate; no references."""
import numpy as np
from scipy.sparse.linalg import LinearOperator, minres

class Accepted(Exception):pass
class Control:
    def __init__(self,op,H,chi,guard=lambda:None):
        self.op=op;self.n=H.shape[0];self.guard=guard
        self.H=H.astype(np.float64);self.chi=chi.astype(np.float64)
        if (self.H-self.H.T).nnz:raise ValueError('Exact symmetry required')
        self.diagonal=np.r_[1/self.H.diagonal(),1.]
        if not np.all(np.isfinite(self.diagonal)) or not np.all(self.diagonal>0):raise ValueError('Positive finite M')
        self.h64=0;self.m=0;self.updates=0;self.callbacks=[];self.checkpoints=[];self.arrays=[]
        self.A=LinearOperator((self.n+1,self.n+1),matvec=self.matvec,dtype=np.float64)
        self.M=LinearOperator(self.A.shape,matvec=self.psolve,dtype=np.float64)
    def budget(self):
        self.guard()
        if self.h64+self.op.count['H32_checkpoint']>=400:raise RuntimeError('Actual H cap400')
    def matvec(self,x):
        self.budget();self.h64+=1
        return np.r_[self.H@x[:-1]+x[-1],np.sum(x[:-1],dtype=np.float64)]
    def psolve(self,x):
        self.guard();self.m+=1;return self.diagonal*x
    def checkpoint(self,x,label):
        self.budget();op=self.op
        q=op.project(np.asarray(x[:self.n],dtype=np.float32),'charge_checkpoint',2)
        hp,raw,r,eta,charge,l1,xi=op.online(q,self.den)
        ok=bool(eta<=np.float32(5e-7) and xi<=np.float32(2**-24))
        self.arrays.append((q.copy(),hp.copy(),raw.copy(),r.copy()))
        self.checkpoints.append(dict(label=label,updates=self.updates,eta=float(eta),xi=float(xi),charge=float(charge),l1=float(l1),accepted=ok))
        self.q=q
        return ok
    def callback(self,x):
        self.guard();self.updates+=1;self.callbacks.append(x.copy())
        if self.updates%16==0 and self.checkpoint(x,'periodic'):raise Accepted()
    def solve(self,q0):
        self.den=self.op.norm(-self.op.project(self.op.chi,'initial_denominator',2),'recursive_denominator')
        x0=np.r_[q0.astype(np.float64),0.];info=None
        ok=self.checkpoint(x0,'initial')
        if not ok:
            try:
                x,info=minres(self.A,np.r_[-self.chi,0.],x0=x0,rtol=1e-10,maxiter=200,
                    M=self.M,callback=self.callback,check=True,show=False,shift=0.)
                ok=self.checkpoint(x,'library_return')
            except Accepted:ok=True
        status=dict(status='ONLINE_CANDIDATE_RETURNED' if ok else 'ONLINE_REJECTED',library_info=info,
            updates=self.updates,H64=self.h64,H32_checkpoint=self.op.count['H32_checkpoint'],M_products=self.m,
            endpoint=self.checkpoints[-1])
        return self.q,status
    def trace(self):
        return dict(callback_kkt=np.asarray(self.callbacks,dtype=np.float64).reshape(-1,self.n+1),
            checkpoint_q=np.stack([x[0] for x in self.arrays]),checkpoint_Hq=np.stack([x[1] for x in self.arrays]),
            checkpoint_raw=np.stack([x[2] for x in self.arrays]),checkpoint_r=np.stack([x[3] for x in self.arrays]))
