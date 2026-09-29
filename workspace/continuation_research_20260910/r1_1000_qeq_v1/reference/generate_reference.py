"""One represented-H32 reference; solver inputs contain no reference arrays."""
from __future__ import annotations

import argparse
import hashlib
import json
import math
import os
from pathlib import Path
import sys
import time

for _key in ('OMP_NUM_THREADS', 'OPENBLAS_NUM_THREADS', 'MKL_NUM_THREADS',
             'BLIS_NUM_THREADS', 'NUMEXPR_NUM_THREADS', 'VECLIB_MAXIMUM_THREADS'):
    os.environ[_key] = '1'
os.environ['PYTHONDONTWRITEBYTECODE'] = '1'
sys.dont_write_bytecode = True

import numpy as np
import scipy
from scipy import sparse
from scipy.sparse.linalg import splu

CASE = 'R1_1000'
SOURCE_FILES = ('source_hessian_csr.npz', 'source_vectors.npz')
SOLVER_FILES = ('h32_csr.npz', 'solver-inputs.npz')
AUX_RTOL = 1e-11
ETA_LIMIT = 1e-11
NEUTRAL_LIMIT = 1e-10
CROSS_Q_SCALE = 1e-10


def require(condition, message):
    if not bool(condition):
        raise ValueError(message)


def sha(path):
    h = hashlib.sha256()
    with Path(path).open('rb') as stream:
        for chunk in iter(lambda: stream.read(1048576), b''):
            h.update(chunk)
    return h.hexdigest()


def valid_sha(value):
    return isinstance(value, str) and len(value) == 64 and all(c in '0123456789abcdef' for c in value)


def write_json(path, record):
    with Path(path).open('x', encoding='utf-8') as stream:
        json.dump(record, stream, indent=2, allow_nan=False)
        stream.write('\n')


def write_npz(path, arrays):
    with Path(path).open('xb') as stream:
        np.savez_compressed(stream, **arrays)


def identity(path):
    return {'bytes': Path(path).stat().st_size, 'sha256': sha(path)}


def p64(vector):
    vector = np.asarray(vector, dtype=np.float64)
    return vector - math.fsum(vector) / len(vector)


def authenticate_validation(path, expected_sha):
    require(valid_sha(expected_sha), 'Invalid source-validation pin')
    raw = Path(path).read_bytes()
    require(hashlib.sha256(raw).hexdigest() == expected_sha, 'Source-validation pin mismatch')
    record = json.loads(raw)
    require(record.get('schema') == 'r1-1000-sparse-source-qualification-v1' and
            record.get('case_id') == CASE and record.get('status') == 'PASS_SOURCE_FRAME',
            'New evolved source validation must pass')
    require(record.get('failed_gates') == [] and isinstance(record.get('gates'), dict) and
            len(record['gates']) > 0 and all(type(v) is bool and v for v in record['gates'].values()),
            'All source gates must be true booleans')
    require(set(record['outputs']) == set(SOURCE_FILES), 'Exact source output inventory')
    paths = {}
    for name in SOURCE_FILES:
        spec = record['outputs'][name]
        require(type(spec.get('bytes')) is int and spec['bytes'] > 0 and valid_sha(spec.get('sha256')),
                'Malformed source output identity')
        file = Path(path).parent / name
        require(not file.is_symlink() and identity(file) == spec, 'Source output identity mismatch')
        paths[name] = file
    return record, paths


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


def main(argv=None):
    start_wall, start_cpu = time.monotonic(), time.process_time()
    p = argparse.ArgumentParser(description=__doc__)
    for key in ('source-validation', 'plan', 'output'):
        p.add_argument('--' + key, type=Path, required=True)
    p.add_argument('--validation-sha256', required=True)
    p.add_argument('--plan-sha256', required=True)
    args = p.parse_args(argv)
    out = args.output.resolve()
    out.mkdir(exist_ok=False)
    (out / 'solver-only').mkdir()
    (out / 'reference').mkdir()
    arrays, counts = {}, {}
    record = {'schema': 'r1-1000-represented-h32-reference-v1', 'case_id': CASE,
              'status': 'FAIL_REPRESENTED_H32_REFERENCE', 'script_sha256': sha(__file__),
              'source_validation_sha256': args.validation_sha256, 'plan_sha256': args.plan_sha256,
              'thresholds': {'aux_relative_l2': AUX_RTOL, 'projected_eta': ETA_LIMIT,
                             'neutrality_abs': NEUTRAL_LIMIT, 'cross_q_scaled': CROSS_Q_SCALE,
                             'saved_kkt_full_relative_l2': AUX_RTOL},
              'scope': 'One new represented-H32 reference; no trajectory or device execution',
              'numpy_version': np.__version__, 'scipy_version': scipy.__version__}
    write_json(out / 'intent.json', record)
    def guard():
        require(sha(__file__) == record['script_sha256'], 'Generator source changed')
        if time.monotonic() - start_wall > 120. or time.process_time() - start_cpu > 120.:
            raise TimeoutError('120-second reference budget exceeded; no retry')
    try:
        require(valid_sha(args.plan_sha256) and sha(args.plan) == args.plan_sha256, 'Approved plan pin mismatch')
        source_record, source_paths = authenticate_validation(args.source_validation, args.validation_sha256)
        record['source_outputs'] = source_record['outputs']
        record['source_validation_path'] = str(args.source_validation.resolve())
        record['source_metadata'] = source_record['source_metadata']
        h64 = sparse.load_npz(source_paths['source_hessian_csr.npz'])
        with np.load(source_paths['source_vectors.npz'], allow_pickle=False) as z:
            raw_values = z['raw_atom_values'].copy()
        h32, inputs, quantization = represented_inputs(h64, raw_values)
        record['quantization'] = quantization
        record['geometry'] = {'n': h32.shape[0], 'nnz': int(h32.nnz),
                              'maximum_row_nnz': int(np.max(np.diff(h32.indptr)))}
        sparse.save_npz(out / 'solver-only' / 'h32_csr.npz', h32)
        write_npz(out / 'solver-only' / 'solver-inputs.npz', inputs)
        guard()
        arrays, metrics, gates = compute_reference(h32, inputs['chi'], state=arrays, counts=counts, guard=guard)
        record.update(metrics=metrics, gates=gates, failed_gates=[k for k, v in gates.items() if not v])
        write_npz(out / 'reference' / 'reference-vectors.npz', arrays)
        require(all(gates.values()), 'Represented-H32 reference numerical gate failed')
        authenticate_validation(args.source_validation, args.validation_sha256)
        require(sha(args.plan) == args.plan_sha256, 'Approved plan changed')
        guard()
        manifest = {'schema': 'r1-1000-fp32-solver-only-v1', 'case_id': CASE,
                    'files': {name: sha(out / 'solver-only' / name) for name in SOLVER_FILES},
                    'n': h32.shape[0], 'nnz': int(h32.nnz),
                    'vector_names': ['chi', 'B', 'w'], 'vector_dtype': 'float32'}
        require(set(p.name for p in (out / 'solver-only').iterdir()) == set(SOLVER_FILES),
                'Solver-only exact pre-manifest inventory')
        write_json(out / 'solver-only' / 'manifest.json', manifest)
        record['status'] = 'PASS_REPRESENTED_H32_REFERENCE'
        record['limitations'] = [
            'Reference applies to stored H32/chi32 interpreted in FP64, not the original H64 system.',
            'Independent factorizations cross-check equations; successful LU is not an SPD proof or forward-error bound.',
            'No physical equilibrium, chemical accuracy, solver convergence or device performance claim.',
            'Solver-only artifacts contain no H64 or reference values.']
    except Exception as exc:
        record['exception'] = {'type': type(exc).__name__, 'message': str(exc)}
        if arrays and not (out / 'reference' / 'reference-vectors.npz').exists():
            write_npz(out / 'reference' / 'partial-reference-vectors.npz', arrays)
    record['counts'] = counts
    record['outputs'] = {str(path.relative_to(out)).replace('\\', '/'):
                         identity(path) for directory in ('solver-only', 'reference')
                         for path in (out / directory).iterdir() if path.is_file()}
    record['resources'] = {'active_wall_seconds': time.monotonic() - start_wall,
                           'process_cpu_seconds': time.process_time() - start_cpu,
                           'budget_seconds': 120., 'parent_hard_process_bound_required': True}
    if max(record['resources']['active_wall_seconds'], record['resources']['process_cpu_seconds']) > 120.:
        record['status'] = 'FAIL_REPRESENTED_H32_REFERENCE'
        record['exception'] = {'type': 'TimeoutError', 'message': 'Budget exceeded before final receipt'}
    write_json(out / 'result.json', record)
    print(json.dumps({key: record.get(key) for key in ('status', 'counts', 'failed_gates', 'exception', 'resources')}))
    return 0 if record['status'] == 'PASS_REPRESENTED_H32_REFERENCE' else 2


if __name__ == '__main__':
    raise SystemExit(main())
