"""Full-row FP32 checkpoint arithmetic only; no reference or native execution."""
import hashlib
import importlib.util
from pathlib import Path
import numpy as np
HERE=Path(__file__).resolve().parent
PARENT=HERE.parents[1]/'parallel_checkpoint_screen_v1/compensation_local_v1/model.py'
PARENT_SHA='a9b31fa9d2e4d6a6b78ec3c7f3da6e6f5bc9ffb1845e2a10a64616be01322612'
ARMS=('naive','neumaier')

def need(ok,label):
    if not bool(ok):raise ValueError(label)

raw=PARENT.read_bytes();need(hashlib.sha256(raw).hexdigest()==PARENT_SHA,'Pinned separately rounded FP32 primitives')
spec=importlib.util.spec_from_file_location('fullrow_solver_primitives',PARENT)
P=importlib.util.module_from_spec(spec);exec(compile(raw,str(PARENT),'exec'),P.__dict__)

def modeled_spmv(h,q,arm):
    need(arm in ARMS,'Exactly naive or Neumaier full-row arithmetic')
    partials,counts=P.local_partials(h,q,arm,False,width=1,band=h.shape[1])
    need(partials.shape==counts.shape==(h.shape[0],1),'Exactly one full-row partial')
    need(np.array_equal(counts[:,0],np.diff(h.indptr)),'Every row coefficient once in increasing CSR order')
    # Neumaier finish already rounded s+c; adding another owner reduction would change this model.
    return partials[:,0].copy(),counts[:,0].copy()
