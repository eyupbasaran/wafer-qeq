"""Solver-only schema; no reference loader exists in this module."""
import numpy as np
from scipy import sparse
from common import HERE,ROOT,INPUT_ROOT,need,read,sha,DEADLINE,datetime,timezone
def verify():
    f=read(HERE/'FREEZE.json')
    for path,pin in f['files'].items():need(sha(ROOT/path)==pin,'Frozen source/solver-only input '+path)
    need((DEADLINE-datetime.now(timezone.utc)).total_seconds()>600,'Closure margin')
    return dict(f,identity=sha(HERE/'FREEZE.json'))
def index(case):return read(INPUT_ROOT/'inputs-v1'/case/'INDEX.json')
def load_frame(frame,n):
    path=INPUT_ROOT/frame['path'];need(sha(path)==frame['sha256'],'Frozen solver frame')
    with np.load(path,allow_pickle=False) as z:
        need(set(z.files)=={'data','indices','indptr','shape','chi'},'Closed solver-only schema')
        need(tuple(z['shape'])==(n,n),'Frame shape')
        H=sparse.csr_matrix((z['data'].copy(),z['indices'].copy(),z['indptr'].copy()),shape=(n,n));chi=z['chi'].copy()
    need(H.dtype==chi.dtype==np.float32 and H.has_canonical_format and H.has_sorted_indices,'FP32 canonical representation')
    need(H.nnz==frame['nnz'] and np.isfinite(H.data).all() and np.isfinite(chi).all() and chi.shape==(n,),'Finite exact geometry')
    need((H-H.T).nnz==0 and np.all(H.diagonal()>0),'Symmetry and positive diagonal')
    return H,chi
