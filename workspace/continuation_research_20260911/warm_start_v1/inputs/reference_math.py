"""Frozen reference arithmetic extracted verbatim from the reviewed R1_1000 generator."""
from __future__ import annotations
import math
import numpy as np
from scipy import sparse
from scipy.sparse.linalg import splu

AUX_RTOL = 1e-11
ETA_LIMIT = 1e-11
NEUTRAL_LIMIT = 1e-10
CROSS_Q_SCALE = 1e-10


def require(condition, message):
    if not bool(condition):
        raise ValueError(message)


def p64(vector):
    vector = np.asarray(vector, dtype=np.float64)
    return vector - math.fsum(vector) / len(vector)


def represented_inputs(h64, raw_values, expected_n=3000):
    require(sparse.isspmatrix_csr(h64) and h64.dtype == np.float64 and
            h64.shape == (expected_n, expected_n) and h64.has_canonical_format,
            'Qualified source must be canonical FP64 CSR with expected dimensions')
    require(np.isfinite(h64.data).all() and (h64 - h64.T).nnz == 0,
            'Finite exactly symmetric source matrix')
    require(raw_values.dtype == np.float64 and raw_values.shape == (expected_n, 13) and
            np.isfinite(raw_values).all(), 'Exact source atom-value ABI')
    require(np.array_equal(raw_values[:, 6], -raw_values[:, 0]) and
            np.all(raw_values[:, 7] == -1.), 'Source raw auxiliary RHS signs')
    h32 = h64.astype(np.float32)
    chi = raw_values[:, 0].astype(np.float32)
    require(h32.has_canonical_format and np.isfinite(h32.data).all() and
            np.isfinite(chi).all() and (h32 - h32.T).nnz == 0,
            'Represented matrix/chi must be finite, canonical and exactly symmetric')
    require(np.array_equal(h32.indptr, h64.indptr) and np.array_equal(h32.indices, h64.indices),
            'Casting must preserve all stored source coordinates')
    diagonal = h32.diagonal().astype(np.float64)
    require(np.isfinite(diagonal).all() and np.all(diagonal > 0.), 'Positive represented diagonal')
    B = (1. / diagonal).astype(np.float32)
    require(np.isfinite(B).all() and np.all(B > 0.), 'Positive finite stored Jacobi inverse')
    inputs = {'chi': chi, 'B': B, 'w': B.copy()}
    delta = h32.astype(np.float64) - h64
    quantization = {
        'coordinate_pattern_exact': True,
        'coefficient_max_abs': float(np.max(np.abs(h32.data.astype(np.float64) - h64.data))),
        'coefficient_frobenius': float(np.linalg.norm(h32.data.astype(np.float64) - h64.data)),
        'coefficient_operator_inf': float(np.max(np.asarray(abs(delta).sum(axis=1)).ravel())),
        'chi_max_abs': float(np.max(np.abs(chi.astype(np.float64) - raw_values[:, 0]))),
        'stored_zero_coefficients_after_cast': int(np.count_nonzero(h32.data == 0.)),
        'H64_charge_reference_computed': False,
    }
    return h32, inputs, quantization


def reference_metrics(h32, chi32, arrays, counts=None):
    """Four scalar H applications; no factorization or solve in this checker."""
    n = len(chi32)
    for key in ('aux_s', 'aux_t', 'q_aux', 'q_kkt'):
        require(arrays[key].dtype == np.float64 and arrays[key].shape == (n,) and
                np.isfinite(arrays[key]).all(), 'Finite FP64 reference vector ' + key)
    for key in ('u_aux', 'lambda_kkt'):
        require(arrays[key].dtype == np.float64 and arrays[key].shape == () and
                np.isfinite(arrays[key]).item(), 'Finite FP64 reference scalar ' + key)
    A = h32.astype(np.float64)
    chi = chi32.astype(np.float64)
    ones = np.ones(n, dtype=np.float64)
    aux = np.column_stack((arrays['aux_s'], arrays['aux_t']))
    rhs = np.column_stack((-chi, -ones))
    aux_product = A @ aux
    if counts is not None:
        counts['validation_scalar_H_applications'] += 2
    aux_residual = rhs - aux_product
    relative = np.linalg.norm(aux_residual, axis=0) / np.linalg.norm(rhs, axis=0)
    denominator = float(np.linalg.norm(p64(chi)))
    require(math.isfinite(denominator) and denominator > 0., 'Nonzero projected chi')
    raw_aux = A @ arrays['q_aux'] + chi
    if counts is not None:
        counts['validation_scalar_H_applications'] += 1
    raw_kkt = A @ arrays['q_kkt'] + chi
    if counts is not None:
        counts['validation_scalar_H_applications'] += 1
    eta_aux = float(np.linalg.norm(p64(raw_aux)) / denominator)
    eta_kkt = float(np.linalg.norm(p64(raw_kkt)) / denominator)
    neutral_aux, neutral_kkt = abs(math.fsum(arrays['q_aux'])), abs(math.fsum(arrays['q_kkt']))
    cross = float(np.max(np.abs(arrays['q_aux'] - arrays['q_kkt'])))
    cross_limit = CROSS_Q_SCALE * max(1., float(np.max(np.abs(arrays['q_kkt']))))
    kkt_equation = raw_kkt + float(arrays['lambda_kkt'])
    full_kkt_residual = np.r_[kkt_equation, math.fsum(arrays['q_kkt'])]
    metrics = {
        'auxiliary_relative_residuals': relative.tolist(),
        'true_projected_eta_aux': eta_aux, 'true_projected_eta_kkt': eta_kkt,
        'charge_sum_aux_abs': neutral_aux, 'charge_sum_kkt_abs': neutral_kkt,
        'q_aux_kkt_max_abs': cross, 'q_aux_kkt_limit': cross_limit,
        'kkt_equation_linf': float(np.max(np.abs(kkt_equation))),
        'kkt_full_relative_l2': float(np.linalg.norm(full_kkt_residual) / np.linalg.norm(chi)),
        'lambda_plus_u_abs': abs(float(arrays['lambda_kkt']) + float(arrays['u_aux'])),
        'canonical_projected_rhs_l2': denominator,
    }
    require(all(math.isfinite(v) for v in (*relative.tolist(), eta_aux, eta_kkt,
            neutral_aux, neutral_kkt, cross, *[v for v in metrics.values() if isinstance(v, float)])),
            'Finite reference metrics')
    gates = {'auxiliary_relative_residuals': bool(np.all(relative <= AUX_RTOL)),
             'true_projected_stationarity_aux': eta_aux <= ETA_LIMIT,
             'true_projected_stationarity_kkt': eta_kkt <= ETA_LIMIT,
             'neutrality_aux': neutral_aux <= NEUTRAL_LIMIT,
             'neutrality_kkt': neutral_kkt <= NEUTRAL_LIMIT,
             'auxiliary_kkt_charge_agreement': cross <= cross_limit,
             # Supplementary saved-reference consistency gate, approved before
             # actual reference results: projected residual alone cannot check lambda.
             'saved_kkt_full_relative_residual': metrics['kkt_full_relative_l2'] <= AUX_RTOL}
    return metrics, gates


def compute_reference(h32, chi32, state=None, counts=None, guard=lambda: None):
    state = {} if state is None else state
    counts = {} if counts is None else counts
    counts.update(factorizations_started=0, factorizations_completed=0,
                  solve_calls_started=0, solve_calls_completed=0,
                  scalar_rhs_solutions_completed=0, validation_scalar_H_applications=0)
    n = len(chi32)
    A = h32.astype(np.float64).tocsc()
    chi = chi32.astype(np.float64)
    ones = np.ones(n, dtype=np.float64)
    guard()
    counts['factorizations_started'] += 1
    lu = splu(A)
    counts['factorizations_completed'] += 1
    counts['solve_calls_started'] += 1
    aux = lu.solve(np.column_stack((-chi, -ones)))
    counts['solve_calls_completed'] += 1
    counts['scalar_rhs_solutions_completed'] += 2
    state['aux_s'], state['aux_t'] = aux[:, 0].copy(), aux[:, 1].copy()
    require(np.isfinite(aux).all(), 'Finite auxiliary reference')
    tsum = math.fsum(aux[:, 1])
    require(math.isfinite(tsum) and tsum != 0., 'Nonzero auxiliary constraint denominator')
    u = math.fsum(aux[:, 0]) / tsum
    state['u_aux'] = np.asarray(u, dtype=np.float64)
    state['q_aux'] = aux[:, 0] - u * aux[:, 1]
    del lu
    guard()
    K = sparse.bmat([[A, sparse.csc_matrix(ones[:, None])],
                     [sparse.csc_matrix(ones[None, :]), sparse.csc_matrix((1, 1))]], format='csc')
    counts['factorizations_started'] += 1
    lu_kkt = splu(K)
    counts['factorizations_completed'] += 1
    counts['solve_calls_started'] += 1
    kkt = lu_kkt.solve(np.r_[-chi, 0.])
    counts['solve_calls_completed'] += 1
    counts['scalar_rhs_solutions_completed'] += 1
    state['q_kkt'], state['lambda_kkt'] = kkt[:-1].copy(), np.asarray(kkt[-1], dtype=np.float64)
    del lu_kkt
    guard()
    metrics, gates = reference_metrics(h32, chi32, state, counts=counts)
    return state, metrics, gates

