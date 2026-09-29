"""Deterministic complete-row and blocked FP32 associations, not a native emulator."""
from collections import Counter
import numpy as np


def require(value, message):
    if not bool(value):
        raise ValueError(message)


def same_bits(a, b):
    return a.dtype == b.dtype == np.float32 and a.shape == b.shape and np.array_equal(a.view('u4'), b.view('u4'))


class RaggedRows:
    def __init__(self, H):
        require(H.format == 'csr' and H.dtype == np.float32 and H.has_canonical_format and H.has_sorted_indices, 'Canonical FP32 CSR')
        require(np.isfinite(H.data).all(), 'Finite coefficients')
        self.shape = H.shape
        self.groups = []
        lengths = np.diff(H.indptr).astype(np.int64)
        widths = np.asarray([1 << (max(1, int(n))-1).bit_length() for n in lengths], dtype=np.int64)
        self.widths = widths
        self.stats = dict(active_products=int(H.nnz), tree_additions=int(np.sum(widths-1)),
            positive_zero_padding=int(np.sum(widths)-H.nnz), maximum_row_width=int(widths.max()),
            nonempty_rows=int(np.count_nonzero(lengths)))
        for width in np.unique(widths):
            rows = np.flatnonzero(widths == width)
            positions = H.indptr[rows, None]+np.arange(int(width))[None, :]
            active = positions < H.indptr[rows+1, None]
            ids = positions[active]
            self.groups.append((rows, int(width), active, H.indices[ids].copy(), H.data[ids].copy()))

    def apply(self, q):
        require(q.dtype == np.float32 and q.shape == (self.shape[1],) and np.isfinite(q).all(), 'FP32 vector')
        out = np.empty(self.shape[0], dtype=np.float32)
        for rows, width, active, columns, coefficients in self.groups:
            terms = np.zeros((len(rows), width), dtype=np.float32)
            terms[active] = np.multiply(coefficients, q[columns], dtype=np.float32)
            while terms.shape[1] > 1:
                terms = np.add(terms[:, 0::2], terms[:, 1::2], dtype=np.float32)
            out[rows] = terms[:, 0]
        require(np.isfinite(out).all(), 'Finite row tree')
        return out


class BlockedRows:
    def __init__(self, H, block_columns=75, block_count=40, guard=lambda: None):
        require(type(block_columns) is int and type(block_count) is int and block_columns > 0 and block_count > 0,
            'Positive block geometry')
        require(H.shape[1] == block_columns*block_count, 'Exact block coverage')
        self.shape = H.shape
        self.block_columns, self.block_count = block_columns, block_count
        self.global_width = 1 << (block_count-1).bit_length()
        self.blocks = []
        for x in range(block_count):
            guard()
            self.blocks.append(RaggedRows(H[:, x*block_columns:(x+1)*block_columns].tocsr()))
        self.stats = dict(active_products=sum(b.stats['active_products'] for b in self.blocks),
            local_tree_additions=sum(b.stats['tree_additions'] for b in self.blocks),
            local_positive_zero_padding=sum(b.stats['positive_zero_padding'] for b in self.blocks),
            global_tree_additions=H.shape[0]*(self.global_width-1),
            global_positive_zero_padding=H.shape[0]*(self.global_width-block_count),
            maximum_local_tree_width=max(b.stats['maximum_row_width'] for b in self.blocks),
            global_tree_width=self.global_width, partial_values=H.shape[0]*block_count)
        require(self.stats['active_products'] == H.nnz, 'Every source coefficient used exactly once')

    def apply(self, q, counts=None, guard=lambda: None):
        counts = Counter() if counts is None else counts
        require(q.dtype == np.float32 and q.shape == (self.shape[1],), 'Blocked vector shape')
        partials = np.zeros((self.shape[0], self.block_count), dtype=np.float32)
        for x, block in enumerate(self.blocks):
            guard()
            counts['local_block_product_attempts'] += 1
            partials[:, x] = block.apply(q[x*self.block_columns:(x+1)*self.block_columns])
            counts['local_block_products_completed'] += 1
            counts['blocked_active_products_completed'] += block.stats['active_products']
            counts['blocked_local_tree_additions_completed'] += block.stats['tree_additions']
        terms = np.zeros((self.shape[0], self.global_width), dtype=np.float32)
        terms[:, :self.block_count] = partials
        while terms.shape[1] > 1:
            terms = np.add(terms[:, 0::2], terms[:, 1::2], dtype=np.float32)
        counts['blocked_global_tree_additions_completed'] += self.stats['global_tree_additions']
        require(np.isfinite(terms).all(), 'Finite global row tree')
        return terms[:, 0].copy(), partials


def project2(v):
    require(v.dtype == np.float32 and v.ndim == 1, 'FP32 projector')
    for _ in range(2):
        mean = np.divide(np.sum(np.ascontiguousarray(v), dtype=np.float32), np.float32(len(v)), dtype=np.float32)
        v = np.subtract(v, mean, dtype=np.float32)
    return v


def norm32(v):
    product = np.multiply(v, v, dtype=np.float32)
    return np.sqrt(np.sum(np.ascontiguousarray(product), dtype=np.float32), dtype=np.float32)


def online32(hq, chi, q, denominator):
    require(hq.dtype == chi.dtype == q.dtype == np.float32 and hq.shape == chi.shape == q.shape, 'Online inputs')
    require(np.asarray(denominator).dtype == np.float32 and denominator > 0, 'Frozen FP32 denominator')
    raw = np.add(hq, chi, dtype=np.float32)
    fresh = np.negative(project2(raw), dtype=np.float32)
    eta = np.divide(norm32(fresh), denominator, dtype=np.float32)
    total = np.sum(np.ascontiguousarray(q), dtype=np.float32)
    l1 = np.sum(np.ascontiguousarray(np.abs(q)), dtype=np.float32)
    xi = np.divide(np.abs(total), l1, dtype=np.float32) if l1 else np.float32(0)
    require(all(np.isfinite(v).all() for v in (raw, fresh, eta, total, l1, xi)), 'Finite online values')
    arrays = dict(Hq32=hq.copy(), g32=raw, r_fresh32=fresh, eta32=np.asarray(eta),
                  charge_sum32=np.asarray(total), charge_l1_32=np.asarray(l1), xi32=np.asarray(xi))
    return arrays, dict(eta_online=float(eta), xi_online=float(xi), charge_sum_online=float(total),
        candidate=bool(eta <= np.float32(5e-7) and xi <= np.float32(2**-24)))

