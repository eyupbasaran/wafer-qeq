"""Host-only forward naive Hp / adjacent balanced-pairwise Hq; no device prediction."""
import hashlib
import importlib.util
from pathlib import Path
import sys
sys.dont_write_bytecode=True
import numpy as np
HERE=Path(__file__).resolve().parent
PARENT=HERE.parent/'fullrow_solver_screen_v1/model.py'
PARENT_SHA='9d7afb5a1767edc926b191d091df96dffde499dc7475bb201db6313e55ef179b'
raw=PARENT.read_bytes()
if hashlib.sha256(raw).hexdigest()!=PARENT_SHA:raise ValueError('Pinned full-row naive model')
spec=importlib.util.spec_from_file_location('pairwise_forward_parent',PARENT)
F=importlib.util.module_from_spec(spec);exec(compile(raw,str(PARENT),'exec'),F.__dict__)
P=F.P


def padded_lengths(lengths):
    lengths=np.asarray(lengths)
    P.need(lengths.ndim==1 and np.issubdtype(lengths.dtype,np.integer) and np.all(lengths>=0),'Nonnegative integer row lengths')
    # Empty rows have a single +0 leaf and perform no addition.
    return np.asarray([1 if int(n)<2 else 1<<(int(n)-1).bit_length() for n in lengths],dtype=np.int64)


def modeled_spmv(h,q,arm):
    P.need(arm in ('naive','pairwise'),'Exactly forward naive or fixed adjacent pairwise')
    if arm=='naive':return F.modeled_spmv(h,q,'naive')
    P.validate_matrix(h,q,1,h.shape[1])
    lengths=np.diff(h.indptr);padded=padded_lengths(lengths)
    products=P.mul(h.data,q[h.indices])
    answer=np.zeros(h.shape[0],dtype='f4');visited=np.zeros(h.shape[0],dtype='i4')
    for size in np.unique(padded):
        rows=np.flatnonzero(padded==size);slots=np.arange(int(size),dtype=np.int64)
        valid=slots[None,:]<lengths[rows,None]
        at=h.indptr[rows,None]+slots[None,:]
        level=np.zeros((len(rows),int(size)),dtype='f4')
        level[valid]=products[at[valid]]
        visited[rows]=valid.sum(axis=1,dtype=np.int32)
        while level.shape[1]>1:
            # No NumPy reduction, sorting, compensation or cross-row merge.
            level=P.add(level[:,0::2],level[:,1::2])
        answer[rows]=level[:,0]
    P.need(np.array_equal(visited,lengths) and int(visited.sum())==h.nnz,'Every coefficient product appears in its row exactly once')
    return P.regular(answer),visited
