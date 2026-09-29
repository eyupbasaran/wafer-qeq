"""Independent segmented-CSR block-tree audit, no source I/O or solver."""
import math
import numpy as np


def kahan_rows(H, q):
    """Canonical CSR Kahan with separately rounded products and four ops/term.

    Independent column-of-row-position sweep: no production model, padded
    data layout, source solver or callback is imported. Every active CSR term
    is used once in its original row order. Return the Kahan sum, not sum+c.
    """
    need(H.format == 'csr' and H.dtype == np.float32 and H.has_canonical_format
         and H.has_sorted_indices, 'Kahan canonical FP32 CSR')
    need(q.dtype == np.float32 and q.shape == (H.shape[1],), 'Kahan q shape/dtype')
    need(np.isfinite(H.data).all() and np.isfinite(q).all(), 'Kahan finite inputs')
    lengths = np.diff(H.indptr)
    total = np.zeros(H.shape[0], dtype=np.float32)
    correction = np.zeros_like(total)
    terms = np.multiply(H.data, q[H.indices], dtype=np.float32)
    need(np.isfinite(terms).all(), 'Kahan finite separately rounded products')
    for ordinal in range(int(lengths.max(initial=0))):
        rows = np.flatnonzero(lengths > ordinal)
        positions = H.indptr[rows] + ordinal
        y = np.subtract(terms[positions], correction[rows], dtype=np.float32)
        t = np.add(total[rows], y, dtype=np.float32)
        c = np.subtract(np.subtract(t, total[rows], dtype=np.float32), y, dtype=np.float32)
        need(np.isfinite(y).all() and np.isfinite(t).all() and np.isfinite(c).all(), 'Kahan finite intermediates')
        total[rows] = t
        correction[rows] = c
    return total


def need(value, why):
    if not bool(value):raise AssertionError(why)


def bits(a,b,why):
    a,b=np.asarray(a),np.asarray(b)
    need(a.dtype==b.dtype==np.float32 and a.shape==b.shape and np.array_equal(a.view(np.uint32),b.view(np.uint32)),why)


class SegmentedBlockAudit:
    """Build segments directly from canonical full-CSR positions, not block slices."""
    def __init__(self,H,columns=75,blocks=40):
        need(H.format=='csr' and H.dtype==np.float32 and H.has_canonical_format and H.has_sorted_indices,'canonical FP32 CSR')
        need(H.shape[1]==columns*blocks and H.shape[0]>0,'partition coverage')
        self.H=H;self.columns=columns;self.blocks=blocks;self.n=H.shape[0]
        rows=np.repeat(np.arange(self.n,dtype=np.int64),np.diff(H.indptr))
        self.keys=rows*blocks+(H.indices//columns)
        need(len(self.keys)==H.nnz and np.all(self.keys[1:]>=self.keys[:-1]),'canonical row/block segmentation')
        self.counts=np.bincount(self.keys,minlength=self.n*blocks)
        starts=np.r_[0,np.cumsum(self.counts[:-1])]
        self.positions=np.arange(H.nnz,dtype=np.int64)-starts[self.keys]
        need(np.all(self.positions>=0) and np.all(self.positions<self.counts[self.keys]),'complete segment positions')
        self.widths=np.asarray([1<<(max(1,int(c))-1).bit_length() for c in self.counts],dtype=np.int64)
        self.maxwidth=int(self.widths.max());self.globalwidth=1<<(blocks-1).bit_length()
        self.groups={int(w):np.flatnonzero(self.widths==w) for w in np.unique(self.widths)}
        self.stats=dict(active_products=H.nnz,local_tree_additions=int(np.sum(self.widths-1)),
            local_positive_zero_padding=int(np.sum(self.widths)-H.nnz),
            global_tree_additions=self.n*(self.globalwidth-1),global_positive_zero_padding=self.n*(self.globalwidth-blocks),
            maximum_local_tree_width=self.maxwidth,global_tree_width=self.globalwidth,partial_values=self.n*blocks)

    def apply(self,q):
        need(q.dtype==np.float32 and q.shape==(self.H.shape[1],),'q FP32 shape')
        # Every original coefficient produces exactly one independently rounded
        # term at its original canonical position within its row/block segment.
        terms=np.zeros((self.n*self.blocks,self.maxwidth),dtype=np.float32)
        terms[self.keys,self.positions]=np.multiply(self.H.data,q[self.H.indices],dtype=np.float32)
        partial=np.empty(self.n*self.blocks,dtype=np.float32)
        for width,which in self.groups.items():
            level=terms[which,:width].copy()
            while level.shape[1]>1:level=np.add(level[:,::2],level[:,1::2],dtype=np.float32)
            partial[which]=level[:,0]
        partial=partial.reshape(self.n,self.blocks)
        level=np.zeros((self.n,self.globalwidth),dtype=np.float32);level[:,:self.blocks]=partial
        while level.shape[1]>1:level=np.add(level[:,::2],level[:,1::2],dtype=np.float32)
        need(np.isfinite(partial).all() and np.isfinite(level).all(),'finite audit blocks/merge')
        return partial,level[:,0]


def sum32(v):return np.sum(np.ascontiguousarray(v),dtype=np.float32)


def projector(v):
    for _ in range(2):v=np.subtract(v,np.divide(sum32(v),np.float32(len(v)),dtype=np.float32),dtype=np.float32)
    return v


def online(h,chi,q,den):
    raw=np.add(h,chi,dtype=np.float32);r=np.negative(projector(raw),dtype=np.float32)
    norm=np.sqrt(sum32(np.multiply(r,r,dtype=np.float32)),dtype=np.float32)
    eta=np.divide(norm,den,dtype=np.float32);s=sum32(q);l1=sum32(np.abs(q))
    xi=np.divide(abs(s),l1,dtype=np.float32) if l1 else np.float32(0)
    return dict(Hq32=h,g32=raw,r_fresh32=r,eta32=np.asarray(eta),charge_sum32=np.asarray(s),
                charge_l1_32=np.asarray(l1),xi32=np.asarray(xi)),bool(eta<=np.float32(5e-7) and xi<=np.float32(2**-24))


def gap_metrics(computed,true_residual):
    delta=computed.astype(np.float64)-true_residual
    return dict(max_abs=float(np.max(np.abs(delta))),l2=math.sqrt(math.fsum(float(x)*float(x) for x in delta)))



