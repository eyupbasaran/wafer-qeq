"""Common reference-free monotone lattice endpoint policy, original gate intact."""
import numpy as np
from common import ROOT,load
from candidate import propose
old=load('lattice_preserved_matched_engines',ROOT/'matched_projected_controls_20261001_v1/engines.py')
Inverse=old.Inverse
class LatticeEndpoint:
    def __init__(self,*args,**kwargs):
        self.correction_attempts=0;self.repair_records=[]
        super().__init__(*args,**kwargs)
    def checkpoint(self,x,label):
        ok=super().checkpoint(x,label)
        last=self.checkpoints[-1]
        if label not in ('library_return','direct_return') or ok or last['eta']>float(np.float32(5e-7)) or last['xi']<=2**-24:return ok
        v,record=propose(self.q,self.guard);self.repair_records.append(record)
        for key,value in record['counts'].items():self.op.count['lattice_'+key]+=value
        if v is None:return False
        self.budget();self.correction_attempts+=1
        hp,raw,r,eta,charge,l1,xi=self.op.online(v,self.den)
        ok=bool(eta<=np.float32(5e-7) and xi<=np.float32(2**-24))
        self.arrays.append((v.copy(),hp.copy(),raw.copy(),r.copy()))
        self.checkpoints.append(dict(label=label+'_lattice',updates=self.updates,eta=float(eta),xi=float(xi),charge=float(charge),l1=float(l1),accepted=ok))
        self.q=v
        return ok
class ProjectedCG(LatticeEndpoint,old.ProjectedCG):pass
class ConstrainedCG(LatticeEndpoint,old.ConstrainedCG):pass
class Minres(LatticeEndpoint,old.Minres):pass
class Direct(LatticeEndpoint,old.Direct):pass
