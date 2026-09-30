"""Same local LAPACK arithmetic, paid dense gather instead of CSR slicing."""
import math
import numpy as np
from scipy import sparse, linalg


def need(condition, label):
    if not bool(condition):
        raise ValueError(label)


def build_factor(H, graph, guard=lambda: None):
    need(H.format == 'csr' and H.dtype == np.float64 and H.has_canonical_format,
         'Canonical FP64 input')
    need(H.shape == graph.shape and H.shape[0] <= 3000, 'Bounded matching geometry')
    guard()
    dense = H.toarray(order='C')
    need(dense.nbytes <= 72_000_000, 'Dense temporary bound')
    data = []; indices = []; indptr = [0]; errors = []; normalization = []
    for i in range(H.shape[0]):
        guard()
        nb = graph.indices[graph.indptr[i]:graph.indptr[i+1]]
        si = np.r_[nb[nb < i], i]
        A = dense[np.ix_(si, si)]
        need(np.array_equal(A, A.T), 'Exact local symmetry')
        L = linalg.cholesky(A, lower=True, check_finite=True)
        rhs = np.zeros(si.size); rhs[-1] = 1
        y = linalg.cho_solve((L, True), rhs, check_finite=True)
        need(np.isfinite(y).all() and y[-1] > 0, 'Finite positive local normalization')
        g = y / math.sqrt(y[-1]); err = float(np.linalg.norm(A @ y - rhs))
        need(err <= 1e-10, 'Local solve residual')
        nrm = float(g @ A @ g)
        need(abs(nrm-1) <= 1e-10, 'Unit local GHGt diagonal')
        data.extend(g); indices.extend(si); indptr.append(len(data))
        errors.append(err); normalization.append(nrm)
    G = sparse.csr_matrix((np.asarray(data, dtype=np.float64),
        np.asarray(indices, dtype=np.int32), np.asarray(indptr, dtype=np.int32)), shape=H.shape)
    G.sort_indices(); GT = G.T.tocsr(); GT.sort_indices(); G32 = G.astype(np.float32)
    need(np.isfinite(G32.data).all() and np.all(G32.diagonal() > 0), 'FP32 factor cast/diagonal')
    need(np.max(np.diff(G.indptr)) <= 32 and np.max(np.diff(GT.indptr)) <= 32, 'Both degree bounds')
    del dense
    return G, GT, G32, np.asarray(errors), np.asarray(normalization)
