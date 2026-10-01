"""Common bounded endpoint neutralization; old recurrence and gates unchanged."""
import numpy as np
from common import ROOT,load,need
old=load('neutralized_preserved_matched_engines',ROOT/'matched_projected_controls_20261001_v1/engines.py')
Inverse=old.Inverse
class NeutralityEndpoint:
    def __init__(self,*args,**kwargs):
        self.correction_attempts=0
        super().__init__(*args,**kwargs)
    def checkpoint(self,x,label):
        ok=super().checkpoint(x,label)
        if label not in ('library_return','direct_return'):return ok
        for attempt in (1,2):
            last=self.checkpoints[-1]
            if ok or last['eta']>float(np.float32(5e-7)) or last['xi']<=2**-24:break
            self.guard();self.correction_attempts+=1
            # The inherited checkpoint applies exactly P2 and the complete paid
            # H gate. It does not access a reference or change a recurrence.
            ok=super().checkpoint(self.q.copy(),label+'_neutrality_'+str(attempt))
        return ok
class ProjectedCG(NeutralityEndpoint,old.ProjectedCG):pass
class ConstrainedCG(NeutralityEndpoint,old.ConstrainedCG):pass
class Minres(NeutralityEndpoint,old.Minres):pass
class Direct(NeutralityEndpoint,old.Direct):pass
