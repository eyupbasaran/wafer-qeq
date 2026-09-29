"""Ordinary linear charge prediction from at most two candidate-owned histories."""
import hashlib
import numpy as np


def need(ok,message):
    if not bool(ok):raise ValueError(message)


def digest(value):
    return hashlib.sha256(value.tobytes(order='C')).hexdigest()


class ChargeHistory:
    def __init__(self,n):
        need(type(n) is int and 0<n<=3000,'Bounded positive charge length')
        self.n=n;self._entries=[];self._pending=None;self._next=997

    def _validate(self,value):
        need(isinstance(value,np.ndarray) and value.dtype==np.float32 and value.shape==(self.n,)
             and np.isfinite(value).all(),'Finite shape-exact FP32 charge history')

    def _state(self):
        return dict(algorithm_history_vectors_after=len(self._entries),
            algorithm_history_bytes_after=sum(v.nbytes for _,v,_ in self._entries),
            retained_steps=[step for step,_,_ in self._entries])

    def prepare(self,step):
        need(type(step) is int and step==self._next and self._pending is None,'One consecutive predictor preparation')
        need(len(self._entries)==min(step-997,2),'Expected candidate-owned history depth')
        for old_step,value,pin in self._entries:
            self._validate(value);need(digest(value)==pin,'Unchanged owned history bytes')
        meta=dict(kind='zero' if step==997 else 'previous_charge' if step==998 else 'linear_charge',
            predecessors=[dict(step=s,charge_sha256=pin) for s,_,pin in self._entries],
            fp32_multiplies=0,fp32_subtracts=0,input_copy_elements=0,input_copy_bytes=0,
            zero_initialization_elements=0,algorithm_history_vectors_before=len(self._entries),
            algorithm_history_bytes_before=sum(v.nbytes for _,v,_ in self._entries),
            algorithm_history_capacity_vectors=2,algorithm_history_capacity_bytes=2*self.n*4,
            temporary_input_bytes=self.n*4)
        if step==997:
            incoming=np.zeros(self.n,dtype=np.float32);meta['zero_initialization_elements']=self.n
        elif step==998:
            incoming=self._entries[-1][1].copy()
            meta.update(input_copy_elements=self.n,input_copy_bytes=self.n*4)
        else:
            with np.errstate(over='raise',invalid='raise',divide='raise',under='ignore'):
                incoming=np.multiply(np.float32(2),self._entries[-1][1],dtype=np.float32)
                np.subtract(incoming,self._entries[-2][1],out=incoming,dtype=np.float32)
            meta.update(fp32_multiplies=self.n,fp32_subtracts=self.n)
        self._validate(incoming)
        meta['incoming_charge_sha256']=digest(incoming)
        self._pending=step
        return incoming,meta

    def no_commit(self):
        return dict(committed=False,returned_charge_sha256=None,history_copy_elements=0,
                    history_copy_bytes=0,**self._state())

    def commit(self,step,returned):
        need(type(step) is int and step==self._pending,'Commit only the prepared frame')
        self._validate(returned)
        pin=digest(returned)
        # Release the obsolete owned history before allocating the new copy:
        # even during rotation, no third history vector is retained.
        if len(self._entries)==2:self._entries.pop(0)
        self._entries.append((step,returned.copy(),pin))
        self._pending=None;self._next=step+1
        return dict(committed=True,returned_charge_sha256=pin,history_copy_elements=self.n,
                    history_copy_bytes=self.n*4,**self._state())
