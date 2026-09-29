"""Reference-free canonical-row FP32 Kahan checkpoint Hq; no reassociation."""
import numpy as np

F = np.float32

class KahanRows:
    def __init__(self, H):
        if not (H.format == 'csr' and H.dtype == F and H.has_canonical_format
                and H.has_sorted_indices and H.shape[0] == H.shape[1]):
            raise ValueError('Canonical square FP32 CSR required')
        self.n = H.shape[0]
        lengths = np.diff(H.indptr)
        self.groups = []
        for k in range(int(lengths.max(initial=0))):
            rows = np.flatnonzero(lengths > k)
            positions = H.indptr[rows] + k
            self.groups.append((rows, H.indices[positions].copy(), H.data[positions].copy()))
        self.stats = dict(
            coefficient_products_per_call=int(H.nnz),
            add_sub_operations_per_call=4*int(H.nnz),
            accumulation_order='canonical CSR row order; zero initial sum and correction',
            persistent_numpy_bytes=sum(a.nbytes for group in self.groups for a in group),
            accumulator_bytes_per_call=8*self.n,
            maximum_active_rows=max((len(g[0]) for g in self.groups), default=0),
            maximum_row_entries=int(lengths.max(initial=0)),
            memory_note='CPU model only; array bytes exclude Python objects and transient gather/ufunc arrays; not a per-PE footprint',
        )

    def __call__(self, vector):
        if vector.dtype != F or vector.shape != (self.n,):
            raise ValueError('FP32 vector required')
        total = np.zeros(self.n, dtype=F)
        correction = np.zeros(self.n, dtype=F)
        for rows, columns, values in self.groups:
            product = np.multiply(values, vector[columns], dtype=F)
            adjusted = np.subtract(product, correction[rows], dtype=F)
            updated = np.add(total[rows], adjusted, dtype=F)
            correction[rows] = np.subtract(
                np.subtract(updated, total[rows], dtype=F), adjusted, dtype=F)
            total[rows] = updated
        if not np.isfinite(total).all():
            raise FloatingPointError('Nonfinite Kahan Hq')
        return total

