"""Same FP64 CG engine; common constrained inverse and identical return gates."""
import numpy as np
from common import ROOT,load,need
strong=load('matched_preserved_strong_engines',ROOT/'library_controls_20261001_v1/engines.py')
ProjectedCG,Minres,Direct=strong.ProjectedCG,strong.Minres,strong.Direct
class Inverse:
    """FP64 B and C(B)=B-(B1)(B1)'/(1'B1); construction paid once per reuse scope."""
    def __init__(self,diagonal=None,G=None):
        need((diagonal is None)!=(G is None),'Exactly one represented B')
        self.diagonal=None if diagonal is None else np.asarray(diagonal,dtype=np.float64).copy()
        self.G=None if G is None else G.astype(np.float64);self.GT=None if G is None else self.G.T.tocsr()
        if self.G is not None:
            self.G.sort_indices();self.GT.sort_indices()
            need(np.all(self.G.diagonal()>0) and np.isfinite(self.G.data).all(),'Positive finite triangular G')
        else:need(np.all(self.diagonal>0) and np.isfinite(self.diagonal).all(),'Positive finite diagonal')
        self.n=len(self.diagonal) if G is None else G.shape[0]
        self.B_calls=0;self.G_calls=0;self.GT_calls=0;self.C_calls=0;self.w=None;self.den=None
    def B(self,x):
        self.B_calls+=1
        if self.G is None:return self.diagonal*x
        self.G_calls+=1;y=self.G@x;self.GT_calls+=1;return self.GT@y
    def initialize_constraint(self):
        need(self.w is None,'Constraint initialization once')
        self.w=self.B(np.ones(self.n,dtype=np.float64));self.den=float(np.sum(self.w,dtype=np.float64))
        need(np.isfinite(self.w).all() and np.isfinite(self.den) and self.den>0,'Positive constant denominator')
    def C(self,x):
        need(self.w is not None,'Initialized constraint');self.C_calls+=1
        return self.B(x)-self.w*(np.dot(self.w,x)/self.den)
    def counts(self):return dict(B=self.B_calls,G=self.G_calls,GT=self.GT_calls,C=self.C_calls)
class ConstrainedCG(ProjectedCG):
    def __init__(self,op,H,chi,inverse,guard=lambda:None):
        self.inverse=inverse;need(inverse.n==H.shape[0] and inverse.w is not None,'Matching initialized inverse')
        super().__init__(op,H,chi,guard)
    def psolve(self,x):
        self.guard();self.m+=1
        return self.inverse.C(x)+np.mean(x,dtype=np.float64)
