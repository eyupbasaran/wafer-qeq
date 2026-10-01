"""Five fixed reference-free corrections; no adaptive coordinate selection."""
import math
import numpy as np
from common import load,PARENT,RULES,need
prefix=load('saved_parent_prefix',PARENT/'candidate.py')
def propose(q,rule,guard=lambda:None):
    need(rule in RULES and q.dtype==np.float32 and q.ndim==1 and len(q)>0 and np.isfinite(q).all(),'Finite FP32 proposal input')
    before=q.copy();guard()
    if rule=='prefix':return prefix.propose(q,guard)
    v=q.copy();index=None
    with np.errstate(over='ignore',invalid='ignore'):
        if rule=='mean64':
            mean=math.fsum(map(float,q))/len(q)
            v=(q.astype(np.float64)-mean).astype(np.float32)
        else:
            index=0 if rule=='first' else len(q)-1 if rule=='last' else int(np.argmax(np.abs(q)))
            v[index]=np.float32(-math.fsum(float(x) for j,x in enumerate(q) if j!=index))
    need(np.array_equal(before.view('u4'),q.view('u4')),'No input mutation')
    if not np.isfinite(v).all():return None,dict(reason='NONFINITE_PROPOSAL',index=index)
    return v,dict(reason='ONE_FIXED_PROPOSAL',index=index,
        changed_indices=np.flatnonzero(v.view('u4')!=q.view('u4')).tolist(),
        max_change=float(np.max(abs(v.astype(np.float64)-q.astype(np.float64)))))
