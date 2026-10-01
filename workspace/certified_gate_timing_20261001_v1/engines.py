"""Frozen recurrences and residual gate; explicit selectable neutrality policy."""
import time
import numpy as np
from common import ROOT,load,need
old=load('certified_integration_preserved_engines',ROOT/'matched_projected_controls_20261001_v1/engines.py')
prefix=load('certified_integration_preserved_prefix',ROOT/'controller_release_qualification_20261001_v1/candidate.py')
predicate=load('certified_integration_frozen_predicate',ROOT/'certified_neutrality_filter_20261001_v1/candidate.py')
Inverse=old.Inverse
class Endpoint:
    def __init__(self,*args,**kwargs):
        self.policy=kwargs.pop('policy');need(self.policy in ('legacy','certified'),'Closed gate policy')
        self.correction_attempts=0;self.repair_records=[];self.certificates=[];self.certificate_arrays={}
        super().__init__(*args,**kwargs)
    def adjudicate(self):
        c=self.checkpoints[-1];c['legacy_accepted']=c['accepted'];c['neutrality_policy']=self.policy
        if self.policy=='certified' and c['eta']<=float(np.float32(5e-7)):
            start=time.perf_counter_ns();decision,trace=predicate.evaluate(self.q)
            self.certificates.append(dict(checkpoint=len(self.checkpoints)-1,decision=decision,whole_call_wall_ns=time.perf_counter_ns()-start))
            self.certificate_arrays.update({f'cert_{len(self.checkpoints)-1}_{k}':v for k,v in trace.items()})
            need(decision['status']=='FINITE','Valid certified endpoint')
            c['accepted']=bool(decision['accepted']);c['certificate_index']=len(self.certificates)-1
        else:c['certificate_index']=None
        return c['accepted']
    def checkpoint(self,x,label):
        super().checkpoint(x,label);ok=self.adjudicate();last=self.checkpoints[-1]
        if label not in ('library_return','direct_return') or ok or last['eta']>float(np.float32(5e-7)):return ok
        v,record=prefix.propose(self.q,self.guard);self.repair_records.append(record)
        for key,value in record['counts'].items():self.op.count['lattice_'+key]+=value
        if v is None:return False
        self.budget();self.correction_attempts+=1
        hp,raw,r,eta,charge,l1,xi=self.op.online(v,self.den)
        self.arrays.append((v.copy(),hp.copy(),raw.copy(),r.copy()))
        self.checkpoints.append(dict(label=label+'_lattice',updates=self.updates,eta=float(eta),xi=float(xi),charge=float(charge),l1=float(l1),accepted=bool(eta<=np.float32(5e-7) and xi<=np.float32(2**-24))))
        self.q=v;return self.adjudicate()
    def trace(self):
        result=super().trace();result.update(self.certificate_arrays);return result
class ProjectedCG(Endpoint,old.ProjectedCG):pass
class ConstrainedCG(Endpoint,old.ConstrainedCG):pass
class Minres(Endpoint,old.Minres):pass
class Direct(Endpoint,old.Direct):pass
