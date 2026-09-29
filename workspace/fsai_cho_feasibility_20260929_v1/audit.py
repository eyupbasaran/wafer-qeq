"""Independent saved-output CHO E2 audit; never imports or runs the solver.

References are opened only after the durable candidate terminal/index and all
candidate file hashes have been checked.  Saved H products are not recomputed
bitwise and the full PCG recurrence is deliberately not certified by this file.
"""
import os
for _name in ('OPENBLAS_NUM_THREADS', 'OMP_NUM_THREADS', 'MKL_NUM_THREADS',
              'BLIS_NUM_THREADS', 'NUMEXPR_NUM_THREADS'):
    os.environ[_name] = '1'
os.environ['PYTHONDONTWRITEBYTECODE'] = '1'
import argparse
from datetime import datetime, timezone, timedelta
import sys
from collections import defaultdict
import hashlib
import json
import math
from pathlib import Path
import shutil
import time
import traceback
import numpy as np
from scipy import sparse

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
INPUTS = HERE / 'inputs'
INIT = INPUTS / 'initialization.npz'
REFERENCES = HERE / 'reference-v1'
REFERENCE_METADATA = None
ARMS = ('jacobi-cold', 'jacobi-cubic', 'fixed-cold', 'fixed-cubic', 'fresh-cold', 'fresh-cubic')
STEPS = tuple(range(16))
START = None
LIMIT = 900.0
SCIENCE_END = datetime(2026,9,29,21,19,54,tzinfo=timezone.utc)
LAST_RESOURCE = 0.0
PEAK_RSS = 0
METHOD_COMPONENTS = ('input_load', 'permutation', 'jacobi_inverse_setup',
                     'factor_conversion', 'pattern', 'factor_build',
                     'operator_setup', 'history_predict', 'solve', 'history_commit')


def guard():
    global LAST_RESOURCE, PEAK_RSS
    if START is not None and datetime.now(timezone.utc) >= SCIENCE_END:
        raise TimeoutError('Absolute authorized science boundary')
    if START is not None and time.perf_counter() - START > LIMIT:
        raise TimeoutError('Independent audit exceeded its 900-second bound')
    if START is not None and time.perf_counter() - LAST_RESOURCE > 1.0:
        import ctypes
        from ctypes import wintypes
        class MemoryCounters(ctypes.Structure):
            _fields_ = [('cb', wintypes.DWORD), ('PageFaultCount', wintypes.DWORD)] + [(n, ctypes.c_size_t) for n in
                ('PeakWorkingSetSize','WorkingSetSize','QuotaPeakPagedPoolUsage','QuotaPagedPoolUsage',
                 'QuotaPeakNonPagedPoolUsage','QuotaNonPagedPoolUsage','PagefileUsage','PeakPagefileUsage')]
        row=MemoryCounters();row.cb=ctypes.sizeof(row)
        kernel=ctypes.WinDLL('kernel32',use_last_error=True); kernel.GetCurrentProcess.restype=wintypes.HANDLE
        psapi=ctypes.WinDLL('psapi',use_last_error=True)
        psapi.GetProcessMemoryInfo.argtypes=[wintypes.HANDLE,ctypes.POINTER(MemoryCounters),wintypes.DWORD]
        if not psapi.GetProcessMemoryInfo(kernel.GetCurrentProcess(),ctypes.byref(row),row.cb):
            raise OSError(ctypes.get_last_error(),'Process memory observation failed')
        PEAK_RSS=max(PEAK_RSS,int(row.WorkingSetSize));LAST_RESOURCE=time.perf_counter()
        if PEAK_RSS>2*1024**3 or shutil.disk_usage(HERE).free<4*1024**3:
            raise RuntimeError('Audit RSS/free-space resource boundary')


def need(ok, label):
    guard()
    if not bool(ok):
        raise AssertionError(label)


def sha(path):
    guard()
    with Path(path).open('rb') as stream:
        return hashlib.file_digest(stream, 'sha256').hexdigest()


def read(path):
    return json.loads(Path(path).read_bytes())


def write_new(path, value):
    with Path(path).open('x', encoding='utf-8') as stream:
        json.dump(value, stream, indent=2, allow_nan=False)
        stream.write('\n')


def safe_path(base, name):
    path = (base / name).resolve()
    need(path.is_relative_to(base.resolve()), 'Evidence path stays in campaign: ' + str(name))
    return path


def arrays(path):
    with np.load(path, allow_pickle=False) as archive:
        return {name: archive[name].copy() for name in archive.files}


def exact(a, b, label):
    a, b = np.asarray(a), np.asarray(b)
    need(a.dtype == b.dtype and a.shape == b.shape and
         a.tobytes(order='C') == b.tobytes(order='C'), label)


def bits(a, b, label):
    need(np.asarray(a).dtype == np.asarray(b).dtype == np.float32, label + ' dtype')
    exact(a, b, label)


def p2(value):
    result = value.copy()
    for _ in range(2):
        mean = np.divide(np.sum(result, dtype=np.float32), np.float32(result.size), dtype=np.float32)
        result = np.subtract(result, mean, dtype=np.float32)
    return result


def norm32(value):
    return np.sqrt(np.sum(np.multiply(value, value, dtype=np.float32), dtype=np.float32), dtype=np.float32)


def predictor(history, n):
    """Independent cubic/bootstrap expression, newest entry gets first weight."""
    count = min(4, len(history))
    if count == 0:
        return np.zeros(n, dtype=np.float32)
    coefficients = ((1,), (2, -1), (3, -3, 1), (4, -6, 4, -1))[count - 1]
    terms = [np.multiply(np.float32(c), history[-1 - j], dtype=np.float32)
             for j, c in enumerate(coefficients)]
    value = terms[0]
    for term in terms[1:]:
        value = np.add(value, term, dtype=np.float32)
    return value


def row_products(matrix, inputs):
    """Row/column traversal independent of the candidate's offset-row groups."""
    need(inputs.dtype == np.float32 and inputs.ndim == 2 and
         inputs.shape[1] == matrix.shape[1], 'Factor inputs FP32 batch')
    out = np.zeros((len(inputs), matrix.shape[0]), dtype=np.float32)
    for row in range(matrix.shape[0]):
        if row % 128 == 0:
            guard()
        total = np.zeros(len(inputs), dtype=np.float32)
        for at in range(matrix.indptr[row], matrix.indptr[row + 1]):
            product = np.multiply(inputs[:, matrix.indices[at]], matrix.data[at], dtype=np.float32)
            total = np.add(total, product, dtype=np.float32)
        out[:, row] = total
    return out


def quality(matrix, chi, q, reference):
    """Original-order H32 coefficients; FP64 products summed by math.fsum."""
    need(q.shape == chi.shape == reference.shape and np.isfinite(q).all(), 'Finite endpoint')
    product = np.empty(matrix.shape[0], dtype=np.float64)
    for row in range(matrix.shape[0]):
        if row % 128 == 0:
            guard()
        lo, hi = matrix.indptr[row:row + 2]
        terms = matrix.data[lo:hi].astype(np.float64) * q[matrix.indices[lo:hi]]
        product[row] = math.fsum(terms)
    gradient = product + chi
    residual = gradient - math.fsum(gradient) / len(gradient)
    rhs = chi - math.fsum(chi) / len(chi)
    denominator = math.fsum(rhs * rhs)
    eta = math.sqrt(math.fsum(residual * residual) / denominator) if denominator else math.sqrt(math.fsum(residual * residual))
    charge_l1 = math.fsum(np.abs(q))
    neutrality = abs(math.fsum(q)) / charge_l1 if charge_l1 else 0.0
    error = float(np.max(np.abs(q - reference)))
    return dict(eta=eta, max_charge_error=error, scaled_neutrality=neutrality,
                joint_pass=bool(eta <= 1e-6 and error <= 1e-6 and neutrality <= 2 ** -24))


def source_check(freeze):
    need(sha(INPUTS / 'solver-sequence.json') == freeze['sequence_sha256'], 'Frozen CHO sequence identity')
    need(all('/reference-v1/' not in name and not name.endswith('reference.npz') for name in freeze['files']), 'No charge references in candidate freeze')
    for name, expected in freeze['files'].items():
        need(sha(safe_path(ROOT, name)) == expected, 'Frozen source/input hash: ' + name)


def load_frame(step, manifest_hash):
    folder = INPUTS / ('frame-' + str(step))
    solver = folder / 'solver-only'
    need(sha(solver / 'manifest.json') == manifest_hash, 'Authenticated solver manifest')
    manifest = read(solver / 'manifest.json')
    need(manifest['case_id'] == 'CHO105_' + str(step) and manifest['n'] == 105, 'Frame identity')
    need(set(manifest['files']) == {'h32_csr.npz', 'solver-inputs.npz'}, 'Closed solver-only schema')
    for name, expected in manifest['files'].items():
        need(sha(solver / name) == expected, 'Solver input file hash: ' + name)
    matrix = sparse.load_npz(solver / 'h32_csr.npz')
    values = arrays(solver / 'solver-inputs.npz')
    need(matrix.dtype == np.float32 and matrix.has_sorted_indices and matrix.has_canonical_format and
         matrix.shape == (105, 105) and matrix.nnz == manifest['nnz'], 'Canonical H32')
    need(np.isfinite(matrix.data).all() and (matrix-matrix.T).nnz == 0 and np.all(matrix.diagonal()>0),
         'Finite symmetric represented matrix with positive diagonal')
    need(set(values) == {'chi', 'B', 'w'}, 'Solver vector schema')
    for value in values.values():
        need(value.dtype == np.float32 and value.shape == (105,) and np.isfinite(value).all(), 'Finite FP32 input vectors')
    bits(values['B'], values['w'], 'Original Jacobi w=B')
    need(np.all(values['B'] > 0), 'Positive original Jacobi diagonal inverse')
    bits(values['B'], np.divide(np.float32(1), matrix.diagonal(), dtype=np.float32),
         'Recomputed Jacobi reciprocal equals authenticated input')
    need(REFERENCE_METADATA is not None, 'Post-terminal reference metadata bound')
    metadata = REFERENCE_METADATA['frames'][str(step)]
    need(metadata['input_manifest_sha256'] == manifest_hash, 'Reference binds represented input manifest')
    reference_path = REFERENCES / ('frame-' + str(step)) / 'reference.npz'
    reference_hash = metadata['reference_sha256']
    need(sha(reference_path) == reference_hash, 'Authenticated post-terminal reference bytes')
    payload = arrays(reference_path)
    need(set(payload) == {'q_reference', 'multiplier'}, 'Closed independent reference schema')
    reference = payload['q_reference']; multiplier = payload['multiplier']
    need(reference.dtype == multiplier.dtype == np.float64 and reference.shape == (105,) and multiplier.shape == (1,), 'FP64 reference dimensions')
    reference_quality = quality(matrix, values['chi'].astype(np.float64), reference, reference)
    gradient = matrix.astype(np.float64) @ reference + values['chi'].astype(np.float64) + multiplier[0]
    kkt_inf = max(float(np.max(np.abs(gradient))), abs(math.fsum(reference)))
    need(reference_quality['eta'] <= 1e-11 and reference_quality['scaled_neutrality'] <= 1e-11 and kkt_inf <= 1e-10,
         'Reference independently satisfies represented equations, neutrality, and KKT')
    return matrix, values, reference, dict(step=step, reference_sha256=reference_hash,
                                         metadata_sha256=sha(REFERENCES / 'result.json'), quality=reference_quality, KKT_inf=kkt_inf)


def load_factor(path, permutation, inverse):
    factor = arrays(path)
    exact(factor['permutation'], permutation, 'Factor fixed permutation')
    exact(factor['inverse'], inverse, 'Factor inverse permutation')
    need(factor['G_data'].dtype == np.float32 and factor['G64_data'].dtype == np.float64, 'Factor construction/cast precision')
    bits(factor['G_data'], factor['G64_data'].astype(np.float32), 'Factor is exact FP32 cast')
    matrix = sparse.csr_matrix((factor['G_data'], factor['G_indices'], factor['G_indptr']), shape=(105, 105))
    transposed = matrix.T.tocsr(); transposed.sort_indices()
    need(matrix.has_canonical_format and matrix.has_sorted_indices and np.isfinite(matrix.data).all(), 'Canonical finite factor')
    need(np.all(matrix.diagonal() > 0) and sparse.triu(matrix, k=1).nnz == 0, 'Positive-diagonal lower factor')
    need(np.max(np.diff(matrix.indptr)) <= 32 and np.max(np.diff(transposed.indptr)) <= 32, 'G and GT degree bound')
    graph = sparse.csr_matrix((np.ones(len(factor['graph_indices']), dtype=np.int8), factor['graph_indices'], factor['graph_indptr']), shape=(105, 105))
    need(graph.has_sorted_indices and graph.has_canonical_format and (graph - graph.T).nnz == 0 and
         not np.any(graph.diagonal()) and np.max(np.diff(graph.indptr)) <= 31, 'Mutual graph invariants')
    for row in range(105):
        neighbors = graph.indices[graph.indptr[row]:graph.indptr[row + 1]]
        exact(matrix.indices[matrix.indptr[row]:matrix.indptr[row + 1]],
              np.r_[neighbors[neighbors < row], np.asarray([row], dtype=matrix.indices.dtype)], 'Factor lower graph support')
    need(np.asarray(factor['local_solve_error']).shape == (105,) and
         np.asarray(factor['local_normalization']).shape == (105,) and
         np.isfinite(factor['local_solve_error']).all() and np.all(factor['local_solve_error'] >= 0) and
         np.isfinite(factor['local_normalization']).all() and
         np.max(factor['local_solve_error']) <= 1e-10 and
         np.max(np.abs(factor['local_normalization'] - 1)) <= 1e-10, 'Saved local construction certificates')
    return matrix, transposed


def verify_cost(result):
    costs = result['components_seconds']
    need(set(costs) == set(METHOD_COMPONENTS), 'No omitted or extra unaccounted method component')
    need(all(isinstance(value, (int, float)) and math.isfinite(value) and value >= 0
             for value in costs.values()), 'Finite nonnegative wall-time components')
    keys = result.get('method_component_keys', METHOD_COMPONENTS)
    need(len(keys) == len(set(keys)) and all(key in costs for key in keys), 'Disjoint named method components')
    need(set(keys) == set(METHOD_COMPONENTS), 'Frozen inclusive method-cost key set')
    value = math.fsum(costs[key] for key in keys)
    need(math.isclose(value, result['method_seconds'], rel_tol=1e-12, abs_tol=1e-12), 'Method total equals disjoint components')
    need(math.isfinite(result['evidence_seconds']) and result['evidence_seconds'] >= 0,
         'Evidence cost is separately recorded')
    need(all(math.isfinite(v) and v >= 0 for v in result['nested_seconds'].values()),
         'Nested diagnostics are finite, nonnegative, and excluded from method sum')
    kind = result['arm'].split('-')[0]
    construction = ('factor_conversion', 'pattern', 'factor_build')
    if kind == 'jacobi' or (kind == 'fixed' and result['step'] > 0):
        need(all(costs[k] == 0 for k in construction), 'No unperformed construction charged')
    else:
        need(all(costs[k] > 0 for k in construction), 'Every actual factor construction charged')
    if kind != 'jacobi':
        need(result['factor_stats']['factor_source_step'] == (0 if kind == 'fixed' else result['step']),
             'Construction versus reuse source frame')
        need(result['factor_stats']['factor_reload_seconds'] == 0 and
             result['factor_stats']['actual_in_process_coefficient_reuse'] == (kind == 'fixed'),
             'Honest host in-process coefficient reuse scope')
    return value


def verify_trace(result, trace, matrix, values, permutation, factor, replay):
    n = matrix.shape[0]  # Main loader fixes 105; smaller sizes are synthetic only.
    steps, checkpoints, preconditioners = result['steps'], result['checkpoints'], result['preconditioners']
    count = result['counts']
    for name, value in trace.items():
        need(value.dtype.kind != 'O', 'No object/pickled trace arrays')
        if value.dtype.kind in 'fiu':
            need(np.isfinite(value).all(), 'Finite trace array: ' + name)
            if value.dtype.kind == 'f': need(value.dtype == np.float32, 'All arithmetic trace arrays FP32: ' + name)
        else:
            need(name == 'factor_purpose' and value.dtype.kind in 'US', 'Only factor purposes are nonnumeric traces')
    updates = int(result['updates'])
    status = result['stop']['status'] if 'stop' in result else result['status']
    terminal_success = status == 'ONLINE_CANDIDATE_RETURNED'
    need(result.get('reference_reads', 0) == 0, 'Candidate declared reference withholding')
    need(0 <= updates <= 200 and result['total_H'] <= 400, 'Frozen update/H caps')
    need(len(steps) == updates and all(s['step'] == j + 1 and s['completed'] for j, s in enumerate(steps)), 'Completed step census')
    need(count.get('completed_updates', 0) == updates and count.get('H32_krylov', 0) == updates and
         count['H32_checkpoint'] == len(checkpoints) and result['total_H'] == updates + len(checkpoints), 'Actual H/update counters')
    need(count.get('coefficient_multiplications_krylov', 0) == updates * matrix.nnz and
         count['coefficient_multiplications_checkpoint'] == len(checkpoints) * matrix.nnz, 'Actual H arithmetic accounting')
    need(count.get('base_inverse_actions', 0) == count.get('constrained_inverse_actions', 0) == len(preconditioners), 'Preconditioner count census')
    need(count.get('restarts', 0) == sum(c['restart'] for c in checkpoints) == count.get('residual_replacements', 0), 'Restart/replacement census')
    need(count['global_scalar_reductions_fp32'] == 4 + 7 * len(checkpoints) + 8 * updates + 2 * len(preconditioners), 'All logical SUM reductions accounted')
    need(count.get('kahan_products_checkpoint', 0) == len(checkpoints), 'All true checks use frozen Kahan mode')
    need(trace['initial_q_input'].shape == (1, n), 'One initial vector')
    bits(trace['q_initial'], trace['initial_q_input'][0], 'Declared predictor binds actual initial input')
    bits(trace['initial_projected_rhs'][0], np.negative(p2(values['chi'][permutation]), dtype=np.float32), 'Initial RHS in fixed CHO original order')
    bits(trace['denominator'], np.asarray(norm32(trace['initial_projected_rhs'][0])), 'FP32 recursive denominator')
    need(len(checkpoints) >= 1 and checkpoints[0]['step'] == 0 and
         checkpoints[0]['reasons'] == ['INITIAL_PAID_CHECKPOINT'], 'Paid startup checkpoint')
    need(count['initial_paid_checkpoints'] == 1, 'Startup check charged once')
    expected_checkpoints = [0]
    for j in range(updates):
        step = j + 1
        eta = trace['step_recursive_eta'][j]
        bits(np.asarray(eta), np.asarray(np.divide(norm32(trace['step_r_after'][j]), trace['denominator'], dtype=np.float32)), 'Recursive trigger scalar from saved residual')
        reasons = []
        if step % 16 == 0: reasons.append('PERIOD16')
        if eta <= np.float32(5e-7): reasons.append('RECURSIVE_CANDIDATE')
        if step == 200: reasons.append('CAP')
        if reasons:
            expected_checkpoints.append(step)
            cp = next((c for c in checkpoints if c['step'] == step), None)
            need(cp is not None and cp['reasons'] == reasons and cp['recursive_eta'] == float(eta), 'Prospective checkpoint trigger sequence')
    need([c['step'] for c in checkpoints] == expected_checkpoints, 'No missed or extra checkpoint')
    for j, checkpoint in enumerate(checkpoints):
        bits(p2(trace['checkpoint_q_before'][j]), trace['checkpoint_q_after'][j], 'Checkpoint charge projection')
        raw = np.add(trace['checkpoint_Hq32'][j], values['chi'][permutation], dtype=np.float32)
        fresh = np.negative(p2(raw), dtype=np.float32)
        bits(raw, trace['checkpoint_g32'][j], 'Saved Hq-to-gradient binding')
        bits(fresh, trace['checkpoint_r_fresh32'][j], 'Saved gradient-to-residual binding')
        eta = np.divide(norm32(fresh), trace['denominator'], dtype=np.float32)
        charge = np.sum(trace['checkpoint_q_after'][j], dtype=np.float32)
        l1 = np.sum(np.abs(trace['checkpoint_q_after'][j]), dtype=np.float32)
        xi = np.divide(np.abs(charge), l1, dtype=np.float32) if l1 != 0 else np.float32(0)
        for key, value in [('checkpoint_eta32', eta), ('checkpoint_charge_sum32', charge),
                           ('checkpoint_charge_l1_32', l1), ('checkpoint_xi32', xi)]:
            bits(np.asarray(value), trace[key][j], 'Online scalar binding ' + key)
        online = bool(eta <= np.float32(5e-7) and xi <= np.float32(2 ** -24))
        need(checkpoint['online_candidate'] == online and
             online == (terminal_success and j == len(checkpoints) - 1), 'First passing online checkpoint')
        need(checkpoint['eta_online'] == float(eta) and checkpoint['xi_online'] == float(xi), 'Online JSON scalar binding')
        need(checkpoint['restart'] == (not online and checkpoint['step'] not in (0, 200)), 'Frozen restart schedule')
    if terminal_success or status == 'ITERATION_CAP':
        bits(trace['final_q'], trace['checkpoint_q_after'][-1], 'Final charge is terminal checkpoint charge')
    pcount = len(preconditioners)
    need(pcount == updates if updates else pcount == 0, 'Preconditioner count matches terminal update count')
    if pcount:
        expected_meta = [('INITIAL', 0)]
        residuals = [trace['checkpoint_r_fresh32'][0]]
        for j, step_record in enumerate(steps):
            step = j + 1
            if step_record['transition'] == 'RESTART':
                cp_index = next(i for i, cp in enumerate(checkpoints) if cp['step'] == step)
                expected_meta.append(('RESTART', step))
                residuals.append(trace['checkpoint_r_fresh32'][cp_index])
            elif step_record['transition'] == 'BETA':
                expected_meta.append(('RECURRENCE', step))
                residuals.append(trace['step_r_after'][j])
            else:
                need(step == updates and step_record['transition'] in ('RETURN_ONLINE_CANDIDATE', 'RETURN_CAP'),
                     'Only last update may have terminal transition')
        need([(p['origin'], p['step']) for p in preconditioners] == expected_meta and
             [p['trace_index'] for p in preconditioners] == list(range(pcount)), 'Preconditioner origin and ordered index')
        bits(trace['prec_r'], np.stack(residuals), 'Each inverse action binds exact saved recurrence/replacement input')
    if factor is not None:
        g, gt = factor
        need(trace['factor_input'].shape == (pcount + 1, n) and
             list(trace['factor_purpose']) == ['SETUP_W'] + ['PRECONDITION'] * pcount, 'Setup plus all factor actions saved')
        bits(trace['factor_input'][0], np.ones(n, dtype=np.float32), 'Actual w input is ones')
        if pcount:
            bits(trace['factor_input'][1:], trace['prec_r'], 'Factor actions bind recurrence residuals')
        need(count['factor_products'] == 2 * pcount + 2 and count['factor_setup_products'] == 2 and
             count.get('factor_iteration_products', 0) == 2 * pcount, 'Exact 2P+2 factor products')
        need(count['factor_coefficient_multiplications'] == count['factor_scalar_additions'] ==
             (pcount + 1) * (g.nnz + gt.nnz), 'All factor arithmetic charged')
        if replay:
            middle = row_products(g, trace['factor_input'])
            output = row_products(gt, middle)
            bits(middle, trace['factor_middle'], 'Every G action independently bitwise replayed')
            bits(output, trace['factor_output'], 'Every GT action independently bitwise replayed')
        bits(trace['actual_w'], trace['factor_output'][0], 'Actual setup w binding')
        if pcount:
            bits(trace['prec_y'], trace['factor_output'][1:], 'Factor output binds inverse action')
        w = trace['actual_w']
    else:
        w = values['B'][permutation]
        need(count.get('factor_products', 0) == 0, 'Jacobi has no hidden factor products')
        if pcount:
            bits(trace['prec_y'], np.multiply(trace['prec_r'], w, dtype=np.float32), 'Every Jacobi action')
    bits(trace['d'], np.asarray(np.sum(w, dtype=np.float32)), 'Actual w supplies constrained denominator')
    need(float(trace['d']) > 0, 'Positive constrained denominator')
    if replay:
        for j in range(pcount):
            ratio = np.divide(np.sum(trace['prec_y'][j], dtype=np.float32), trace['d'], dtype=np.float32)
            z = np.subtract(trace['prec_y'][j], np.multiply(w, ratio, dtype=np.float32), dtype=np.float32)
            bits(z, trace['prec_z'][j], 'Every constrained z independently replayed')
            rho = np.sum(np.multiply(trace['prec_r'][j], z, dtype=np.float32), dtype=np.float32)
            bits(np.asarray(rho), trace['prec_rho'][j], 'Every constrained rho independently replayed')
            need(rho > 0, 'Positive observed constrained curvature')
    return dict(online_candidate=terminal_success, updates=updates, total_H=result['total_H'],
                factor_products=count.get('factor_products', 0), constrained_actions=pcount,
                factor_actions_bitwise_replayed=bool(replay and factor is not None),
                constrained_actions_bitwise_replayed=bool(replay))


def selftests():
    history = [np.asarray([j, j + 1, -j], dtype=np.float32) for j in range(4)]
    for size in range(5):
        h = history[:size]
        got = predictor(h, 3)
        if size:
            coeff = ((1,), (2, -1), (3, -3, 1), (4, -6, 4, -1))[size - 1]
            expected = np.empty(3, dtype=np.float32)
            for j in range(3):
                acc = np.float32(np.float32(coeff[0]) * h[-1][j])
                for k in range(1, size):
                    acc = np.float32(acc + np.float32(np.float32(coeff[k]) * h[-1 - k][j]))
                expected[j] = acc
        else: expected = np.zeros(3, dtype=np.float32)
        bits(got, expected, 'Synthetic cubic/bootstrap scalar expression')
    matrix = sparse.csr_matrix(np.asarray([[1, 0, 0], [1e8, 1, -1e8], [-.5, .25, 2]], dtype=np.float32))
    x = np.asarray([[1, 1, 1], [-1, 3, .5]], dtype=np.float32)
    got = row_products(matrix, x)
    expected = np.empty_like(got)
    for j in range(len(x)):
        for row in range(3):
            total = np.float32(0)
            for at in range(matrix.indptr[row], matrix.indptr[row + 1]):
                total = np.float32(total + np.float32(matrix.data[at] * x[j, matrix.indices[at]]))
            expected[j, row] = total
    bits(got, expected, 'Synthetic independent factor rounding')
    rejected = False
    try: bits(np.asarray([0.], dtype=np.float32), np.asarray([-0.], dtype=np.float32), 'Signed-zero mismatch')
    except AssertionError: rejected = True
    need(rejected, 'Exact trace comparison rejects different signed zero')
    rejected = False
    try: safe_path(HERE, '../outside.json')
    except AssertionError: rejected = True
    need(rejected, 'Path traversal is rejected')
    diagonal = sparse.csr_matrix(np.eye(3, dtype=np.float32))
    chi = np.asarray([1., -2., 1.]); q = -chi
    need(quality(diagonal, chi, q, q)['joint_pass'], 'Original-equation endpoint gate')
    need(not quality(diagonal, chi, q + .01, q)['joint_pass'], 'Biased endpoint rejected')
    # A paid startup checkpoint with an exact synthetic solution exercises the
    # saved-trace contract without running/importing the candidate recurrence.
    chi32 = chi.astype(np.float32); q32 = q.astype(np.float32)
    rhs = np.negative(p2(chi32), dtype=np.float32); den = norm32(rhs)
    qafter = p2(q32); raw = np.add(qafter, chi32, dtype=np.float32)
    fresh = np.negative(p2(raw), dtype=np.float32)
    trace = dict(initial_q_input=q32[None, :], q_initial=q32, initial_projected_rhs=rhs[None, :],
                 denominator=np.asarray(den), d=np.asarray(np.float32(3)), final_q=qafter,
                 checkpoint_q_before=q32[None, :], checkpoint_q_after=qafter[None, :],
                 checkpoint_Hq32=qafter[None, :], checkpoint_g32=raw[None, :],
                 checkpoint_r_fresh32=fresh[None, :], checkpoint_eta32=np.asarray([0], dtype=np.float32),
                 checkpoint_charge_sum32=np.asarray([0], dtype=np.float32),
                 checkpoint_charge_l1_32=np.asarray([4], dtype=np.float32),
                 checkpoint_xi32=np.asarray([0], dtype=np.float32))
    result = dict(steps=[], preconditioners=[], updates=0, total_H=1,
                  stop=dict(status='ONLINE_CANDIDATE_RETURNED'),
                  checkpoints=[dict(step=0, reasons=['INITIAL_PAID_CHECKPOINT'],
                                    eta_online=0., xi_online=0., restart=False, online_candidate=True)],
                  counts=dict(H32_checkpoint=1, coefficient_multiplications_checkpoint=3,
                              global_scalar_reductions_fp32=11, kahan_products_checkpoint=1,
                              initial_paid_checkpoints=1))
    values = dict(chi=chi32, B=np.ones(3, dtype=np.float32))
    need(verify_trace(result, trace, diagonal, values, np.arange(3), None, True)['online_candidate'],
         'Synthetic startup return trace verified')
    result['counts']['global_scalar_reductions_fp32'] = 12
    rejected = False
    try: verify_trace(result, trace, diagonal, values, np.arange(3), None, True)
    except AssertionError: rejected = True
    need(rejected, 'Tampered operation count rejected')
    result['counts']['global_scalar_reductions_fp32'] = 11
    trace.update(factor_input=np.ones((1, 3), dtype=np.float32),
                 factor_middle=np.ones((1, 3), dtype=np.float32), factor_output=np.ones((1, 3), dtype=np.float32),
                 factor_purpose=np.asarray(['SETUP_W']), actual_w=np.ones(3, dtype=np.float32))
    result['counts'].update(factor_products=2, factor_setup_products=2,
                            factor_coefficient_multiplications=6, factor_scalar_additions=6)
    need(verify_trace(result, trace, diagonal, values, np.arange(3), (diagonal, diagonal), True)['factor_products'] == 2,
         'Synthetic paid setup-w factor trace verified')
    return dict(status='PASS_AUDITOR_SYNTHETIC_TESTS', solver_run=False, real_candidate_run=False)


def capture_binding(path, script_name, expected, limit, clean=False):
    """Authenticate adjacent receipts/logs and exact scoped Python argv."""
    path = Path(path).resolve(); base = path.parent
    intent = read(base/'intent.json'); process = read(base/'process.json'); result = read(path)
    need(path.name == 'result.json', 'Expected supervisor receipt name')
    need(intent.get('no_retry') is True and intent.get('known_terminated') is False, 'Single-launch supervisor intent')
    need(intent.get('scope') == 'single non-spawning child, no shell', 'Owned scoped child contract')
    need(float(intent['limit_seconds']) == limit, 'Exact active-child time limit')
    cwd = Path(intent['cwd']).resolve()
    need(cwd == ROOT.resolve(), 'Captured launch working directory is project root')
    command = intent['command']
    need(len(command) >= 3 and command[1] == '-B', 'Explicit no-bytecode Python child')
    need(Path(command[0]).resolve() == Path(sys.executable).resolve(), 'Same authenticated Python interpreter')
    def resolved(value):
        p = Path(value)
        return (cwd/p).resolve() if not p.is_absolute() else p.resolve()
    script = HERE/script_name
    need(resolved(command[2]) == script.resolve() and intent['script_sha256'] == sha(script), 'Actual launched reviewed script')
    arguments = command[3:]
    need(len(arguments) % 2 == 0, 'Explicit flag/value argument pairs')
    pairs = list(zip(arguments[::2],arguments[1::2]))
    need(len(pairs) == len(dict(pairs)) and set(dict(pairs)) == set(expected), 'Exact unique expected child arguments')
    actual = dict(pairs)
    for flag, value in expected.items():
        if isinstance(value, Path):
            need(resolved(actual[flag]) == value.resolve(), 'Bound launch path '+flag)
        else:
            need(actual[flag] == value, 'Bound launch scalar '+flag)
    need(isinstance(process['pid'],int) and process['pid']>0 and result['pid']==process['pid'], 'Owned process identity binds receipt')
    need(result.get('known_terminated') is True and result.get('returncode') is not None, 'Actual child known terminated')
    if clean:
        need(result['returncode']==0 and result.get('failure') is None and not result.get('timed_out'), 'Clean completed child required')
    need(0 <= float(result['wall_seconds']) <= limit+30, 'Whole supervisor envelope')
    times=[datetime.fromisoformat(d['started_utc'] if 'started_utc' in d else d['finished_utc']) for d in (intent,process,result)]
    need(all(t.tzinfo is not None for t in times) and times[0]<=times[1]<=times[2], 'Chronological launch/process/termination receipts')
    need(sha(base/'stdout.txt')==result['stdout_sha256'] and sha(base/'stderr.txt')==result['stderr_sha256'], 'Captured stdout/stderr identities')
    return result, {name:sha(base/name) for name in ('intent.json','process.json','result.json','stdout.txt','stderr.txt')}

def audit(campaign, freeze_path, references, candidate_capture, reference_capture):
    global REFERENCES, REFERENCE_METADATA
    REFERENCES = references
    need(datetime.now(timezone.utc)+timedelta(seconds=960) <= SCIENCE_END, 'Full independent audit envelope fits authorized science boundary')
    cc, candidate_binding = capture_binding(candidate_capture,'candidate.py',
        {'--freeze':freeze_path,'--freeze-sha256':sha(freeze_path),'--output':campaign},1170)
    rc, reference_binding = capture_binding(reference_capture,'reference.py',
        {'--campaign':campaign,'--freeze':freeze_path,'--candidate-capture':candidate_capture,
         '--terminal-sha256':sha(campaign/'candidates-terminal.json'),'--output':references},210,clean=True)
    terminal_path = campaign / 'candidates-terminal.json'
    need(terminal_path.is_file(), 'Durable candidates-terminal.json required before any reference read')
    terminal_hash = sha(terminal_path)
    terminal = read(terminal_path)
    freeze = read(freeze_path)
    source_check(freeze)
    need(terminal['freeze_sha256'] == sha(freeze_path), 'Terminal binds exact prelaunch freeze')
    ci=read(campaign/'intent.json')
    need(ci['pid']==cc['pid'] and ci['freeze_sha256']==sha(freeze_path), 'Candidate self-intent binds launched process and freeze')
    need(datetime.fromisoformat(terminal['finished_utc'])<=datetime.fromisoformat(cc['finished_utc']), 'Terminal preceded process closure')
    need(datetime.fromisoformat(cc['finished_utc'])<=datetime.fromisoformat(read(reference_capture.parent/'intent.json')['started_utc']), 'Reference launched only after candidate closure')
    need(INIT.relative_to(ROOT).as_posix() in freeze['files'], 'Fixed permutation input is covered by source freeze')
    need(terminal['reference_reads'] == 0 and terminal['planned'] == 288, 'Closed six-arm three-repeat candidate plan')
    need(terminal['status'] in ('COMPLETE_ONLINE_CAMPAIGN','PARTIAL_OR_FAILED') and terminal['record_count']==len(terminal['frames']),
         'Terminal status and record census')
    need(terminal['peak_sampled_rss_bytes']<=2*1024**3 and terminal['evidence_bytes']<=4*1024**3, 'Recorded candidate resource limits')
    need(math.isfinite(terminal['wall_seconds']) and 0 <= terminal['wall_seconds'] <= 1200, 'Bounded whole candidate campaign')
    need(sha(INPUTS / 'solver-sequence.json') == freeze['sequence_sha256'], 'Authenticated sequence file')
    sequence = read(INPUTS / 'solver-sequence.json')['frames']
    need([f['step'] for f in sequence] == list(STEPS), 'Frozen 16-frame chronology')
    pins = {f['step']: f['manifest_sha256'] for f in sequence}
    init = arrays(INIT)
    permutation, inverse = init['permutation_new_to_old'], init['permutation_old_to_new']
    need(np.array_equal(permutation, np.arange(105)) and np.array_equal(inverse, np.arange(105)), 'Frozen CHO original identity ordering')
    indexed = {}; summaries = []; errors = []; reference_checks = []
    # Precheck *all* candidate hashes before opening a single reference array.
    for item in terminal['frames']:
        key = (int(item['repeat']), item['arm'], int(item['step']))
        need(key not in indexed and key[0] in range(3) and key[1] in ARMS and key[2] in STEPS, 'Unique planned frame identity')
        path = safe_path(campaign, item['result_path'])
        need(sha(path) == item['result_sha256'], 'Durable candidate result hash')
        result = read(path)
        need((result['repeat'], result['arm'], result['step']) == key, 'Candidate result identity')
        need(result.get('input_manifest_sha256', pins[key[2]]) == pins[key[2]], 'Candidate input identity')
        need(sha(safe_path(campaign, result['trace_path'])) == result['trace_sha256'], 'Durable candidate trace hash')
        if result['factor_path'] is not None:
            need(sha(safe_path(campaign, result['factor_path'])) == result['factor_sha256'], 'Durable candidate factor hash')
        indexed[key] = result
    need(len(indexed) <= 288 and len(indexed) + len(terminal['uncompleted']) == 288, 'Every planned frame represented or explicitly uncompleted')
    remaining = {(r, a, s) for r in range(3) for a in ARMS for s in STEPS} - set(indexed)
    declared_missing = {(int(v['repeat']), v['arm'], int(v['step'])) for v in terminal['uncompleted']}
    need(declared_missing == remaining and len(declared_missing) == len(terminal['uncompleted']),
         'Explicit uncompleted identities exactly cover remaining plan')
    for repeat in range(3):
        for arm in ARMS:
            observed = sorted(s for r, a, s in indexed if r == repeat and a == arm)
            if observed:
                need(observed == list(range(0, observed[-1] + 1)), 'Each arm retains a complete chronological prefix')
                need(all(indexed[(repeat, arm, s)]['status'] == 'ONLINE_CANDIDATE_RETURNED' for s in observed[:-1]),
                     'A failed/capped sequence is not resumed')
    # Online outputs may provisionally enter history; posthoc failures taint the
    # entire dependent prefix, including after those outputs leave the last four.
    histories = defaultdict(list); history_steps = defaultdict(list); tainted = defaultdict(bool)
    endpoint_checks = []
    fixed_factors = {}; factor_cache = {}; baseline_paths = {}
    first_factor = None
    REFERENCE_METADATA = read(REFERENCES / 'result.json')
    reference_metadata_hash = sha(REFERENCES / 'result.json')
    need(REFERENCE_METADATA['status'] == 'PASS_POST_TERMINAL_CHO105_REFERENCES', 'Independent reference generation succeeded')
    need(REFERENCE_METADATA['terminal_sha256'] == terminal_hash and REFERENCE_METADATA['freeze_sha256'] == sha(freeze_path), 'References bind terminal campaign and frozen inputs')
    need(set(REFERENCE_METADATA['frames']) == {str(s) for s in STEPS}, 'Every reference frame present')
    need(REFERENCE_METADATA.get('candidate_capture_sha256') == sha(candidate_capture), 'References bind exact known-terminated candidate capture')
    need(REFERENCE_METADATA['candidate_capture_bindings']==candidate_binding, 'Reference generator validated the same complete candidate capture')
    for step in STEPS:
        keys = sorted([key for key in indexed if key[2] == step])
        if not keys: continue
        matrix, values, reference, reference_check = load_frame(step, pins[step])
        reference_checks.append(reference_check)
        for key in keys:
            repeat, arm, _ = key; result = indexed[key]; seqkey = (repeat, arm)
            trace_path = safe_path(campaign, result['trace_path'])
            try:
                trace = arrays(trace_path)
                endpoint = quality(matrix, values['chi'].astype(np.float64), trace['final_q'][inverse].astype(np.float64), reference)
                endpoint_checks.append(dict(repeat=repeat, arm=arm, step=step, endpoint=endpoint))
                method_seconds = verify_cost(result)
                warm = arm.endswith('-cubic')
                incoming = histories[seqkey][-4:] if warm else []
                expected_steps = history_steps[seqkey][-4:] if warm else []
                need(result['history_steps'] == expected_steps, 'Candidate-owned chronological history steps')
                expected_history = np.stack(incoming) if incoming else np.empty((0, 105), dtype=np.float32)
                bits(trace['history_incoming'], expected_history, 'History values come from this arm/repetition only')
                bits(trace['q_initial'], predictor(incoming, 105) if warm else np.zeros(105, dtype=np.float32), 'Actual cold/cubic initial q')
                factor = None
                if not arm.startswith('jacobi-'):
                    need(result['factor_path'] is not None, 'FSAI factor present')
                    fp = safe_path(campaign, result['factor_path'])
                    if str(fp) not in factor_cache:
                        factor_cache[str(fp)] = load_factor(fp, permutation, inverse)
                    factor = factor_cache[str(fp)]
                    stats = result['factor_stats']
                    need(stats['G_nnz'] == factor[0].nnz and stats['GT_nnz'] == factor[1].nnz and
                         stats['G_max_row_nnz'] == int(np.diff(factor[0].indptr).max()) and
                         stats['GT_max_row_nnz'] == int(np.diff(factor[1].indptr).max()), 'Factor size/degree metadata binds saved factor')
                    if step == 0:
                        if first_factor is None: first_factor = factor[0]
                        bits(factor[0].data, first_factor.data, 'All first-frame fixed/fresh/cold/cubic factors match')
                        exact(factor[0].indices, first_factor.indices, 'First-frame factor column identity')
                        exact(factor[0].indptr, first_factor.indptr, 'First-frame factor row identity')
                    if arm.startswith('fixed-'):
                        if seqkey not in fixed_factors:
                            need(step == 0, 'Fixed factor begins at frame0')
                            fixed_factors[seqkey] = (result['factor_path'], result['factor_sha256'])
                        need(fixed_factors[seqkey] == (result['factor_path'], result['factor_sha256']), 'Fixed factor bytes/path unchanged for sequence')
                    elif step > 0:
                        need(all(indexed.get((repeat, arm, prev), {}).get('factor_path') != result['factor_path'] for prev in STEPS if prev < step), 'Fresh construction has unique frame evidence')
                else: need(result['factor_path'] is None, 'Jacobi has no factor')
                if repeat == 0:
                    baseline_paths[(arm, step)] = trace_path
                else:
                    need((arm, step) in baseline_paths, 'Repetition0 exists for exact trace comparison')
                    baseline = arrays(baseline_paths[(arm, step)])
                    need(set(trace) == set(baseline), 'Repeat trace arrays have identical keys')
                    for name in trace: exact(trace[name], baseline[name], 'Repeat array-by-array exact equivalence: ' + name)
                    if factor is not None:
                        baseline_result = indexed[(0, arm, step)]
                        baseline_factor = factor_cache[str(safe_path(campaign, baseline_result['factor_path']))]
                        for mat, base_mat in zip(factor, baseline_factor):
                            exact(mat.data, base_mat.data, 'Repeat factor coefficients')
                            exact(mat.indices, base_mat.indices, 'Repeat factor columns')
                            exact(mat.indptr, base_mat.indptr, 'Repeat factor row pointers')
                    del baseline
                result_check = verify_trace(result, trace, matrix, values, permutation, factor, repeat == 0)
                accepted = result_check['online_candidate'] and endpoint['joint_pass']
                incoming_tainted = tainted[seqkey] if warm else False
                if warm and not accepted: tainted[seqkey] = True
                committed = result.get('history_committed', result_check['online_candidate'] and warm)
                need(committed == (result_check['online_candidate'] and warm), 'Only own online candidates provisionally commit to cubic history')
                if committed:
                    histories[seqkey].append(trace['final_q'].copy())
                    history_steps[seqkey].append(step)
                summary = dict(repeat=repeat, arm=arm, step=step, endpoint=endpoint,
                               numerical_accepted=accepted, incoming_prefix_tainted=incoming_tainted,
                               accepted_sequence_eligible=bool(accepted and not incoming_tainted),
                               method_seconds=method_seconds, components_seconds=result['components_seconds'],
                               repeat_exact_to_rep0=bool(repeat > 0), **result_check)
                summaries.append(summary)
            except TimeoutError:
                raise
            except Exception as exc:
                errors.append(dict(repeat=repeat, arm=arm, step=step, error=repr(exc), traceback=traceback.format_exc()))
                tainted[seqkey] = True
    source_check(freeze)
    need(sha(terminal_path) == terminal_hash, 'Candidate terminal unchanged during posthoc audit')
    aggregation = []
    for repeat in range(3):
        for arm in ARMS:
            rows = [row for row in summaries if row['repeat'] == repeat and row['arm'] == arm]
            evaluation = [row for row in rows if row['step'] >= 4]
            aggregation.append(dict(repeat=repeat, arm=arm, audited_frames=len(rows),
                all16_accepted=bool(len(rows) == 16 and all(row['accepted_sequence_eligible'] for row in rows)),
                evaluation12_accepted=bool(len(evaluation) == 12 and all(row['accepted_sequence_eligible'] for row in evaluation)),
                all16_method_seconds=math.fsum(row['method_seconds'] for row in rows),
                bootstrap4_method_seconds=math.fsum(row['method_seconds'] for row in rows if row['step'] <= 3),
                evaluation12_method_seconds=math.fsum(row['method_seconds'] for row in evaluation),
                all16_H=sum(row['total_H'] for row in rows), evaluation12_H=sum(row['total_H'] for row in evaluation),
                all16_factor_products=sum(row['factor_products'] for row in rows)))
    comparisons = []
    for candidate_arm in ('fixed-cold', 'fixed-cubic', 'fresh-cold', 'fresh-cubic'):
        for baseline_arm in ('jacobi-cold', 'jacobi-cubic'):
            candidate = [next(v for v in aggregation if v['repeat'] == r and v['arm'] == candidate_arm) for r in range(3)]
            baseline = [next(v for v in aggregation if v['repeat'] == r and v['arm'] == baseline_arm) for r in range(3)]
            eligible = all(v['all16_accepted'] for v in candidate + baseline)
            ct = [v['all16_method_seconds'] for v in candidate]
            bt = [v['all16_method_seconds'] for v in baseline]
            reduction = 1 - float(np.median(ct)) / float(np.median(bt)) if min(bt) > 0 else None
            paired = all(c < b for c, b in zip(ct, bt))
            separated = max(ct) < min(bt)
            magnitude = reduction is not None and reduction >= .10
            cumulative = []
            for repeat in range(3):
                cr = {v['step']: v for v in summaries if v['repeat'] == repeat and v['arm'] == candidate_arm}
                br = {v['step']: v for v in summaries if v['repeat'] == repeat and v['arm'] == baseline_arm}
                running = 0.; curve = []
                for step in STEPS:
                    if step not in cr or step not in br: break
                    running += cr[step]['method_seconds'] - br[step]['method_seconds']
                    curve.append(dict(step=step, candidate_minus_jacobi_seconds=running))
                crosses = [row['step'] for row in curve if row['candidate_minus_jacobi_seconds'] < 0]
                sustained = next((row['step'] for j, row in enumerate(curve)
                                  if len(curve) == 16 and all(t['candidate_minus_jacobi_seconds'] < 0 for t in curve[j:])), None)
                cumulative.append(dict(repeat=repeat, curve=curve, first_observed_faster_prefix=crosses[0] if crosses else None,
                                       sustained_to_frame15_crossover=sustained))
            comparisons.append(dict(candidate_arm=candidate_arm, baseline_arm=baseline_arm,
                all_matched_endpoints_accepted=eligible, candidate_total16_seconds=ct, baseline_total16_seconds=bt,
                candidate_min_median_max_seconds=[min(ct), float(np.median(ct)), max(ct)],
                baseline_min_median_max_seconds=[min(bt), float(np.median(bt)), max(bt)],
                all_three_paired_faster=paired, slowest_candidate_below_fastest_baseline=separated,
                median_reduction_fraction=reduction, median_reduction_at_least_10percent=magnitude,
                stable_instrumented_host_benefit=bool(eligible and paired and separated and magnitude), cumulative=cumulative))
    need(sha(REFERENCES / 'result.json') == reference_metadata_hash, 'Reference index unchanged throughout audit')
    practical_gates = {a: all(c['stable_instrumented_host_benefit'] for c in comparisons if c['candidate_arm'] == a)
                       for a in ('fixed-cold', 'fixed-cubic', 'fresh-cold', 'fresh-cubic')}
    complete = bool(not remaining and len(summaries) == 288 and not errors and
                    terminal['status']=='COMPLETE_ONLINE_CAMPAIGN' and terminal.get('fatal') is None and
                    not terminal.get('online_failures') and cc['returncode']==0 and
                    cc.get('failure') is None and not cc.get('timed_out'))
    accepted_all = complete and all(row['accepted_sequence_eligible'] for row in summaries)
    status = ('FAIL_INDEPENDENT_EVIDENCE_AUDIT' if errors else
              'PASS_INDEPENDENT_SAVED_ACTION_ENDPOINT_AUDIT' if accepted_all else
              'VALIDATED_NUMERICAL_FAILURES_OR_PARTIAL_CAMPAIGN')
    return dict(status=status, complete_288_record_audit=complete, all288_accepted=accepted_all,
        records=summaries, aggregates=aggregation, host_comparisons=comparisons, practical_host_gates_against_both_jacobi=practical_gates,
        errors=errors, uncompleted_count=len(remaining), reference_metadata_sha256=reference_metadata_hash,
        reference_checks=reference_checks, endpoint_checks=endpoint_checks,
        source_freeze_sha256=sha(freeze_path), terminal_sha256=terminal_hash,
        candidate_capture_bindings=candidate_binding, reference_capture_bindings=reference_binding,
        audit_script_sha256=sha(Path(__file__)), total_factor_products_independently_replayed=sum(row['factor_products'] for row in summaries if row['repeat'] == 0),
        total_constrained_actions_independently_replayed=sum(row['constrained_actions'] for row in summaries if row['repeat'] == 0),
        endpoints_independently_recomputed=len(endpoint_checks), independent_reference_reads_after_candidate_terminal=True,
        full_PCG_recurrence_replayed=False, H_products_bitwise_replayed=False,
        factor_construction_independently_replayed=False, saved_construction_certificates_only=True,
        source_reference_order_reviewed=True, OS_reference_access_trace=False,
        complete_global_SPD_certificate=False, native_admission=False, native_speedup=False,
        timing_scope='Instrumented host method components, not optimized CPU benchmark or native simulator cycles',
        timing_measurements_independently_remeasured=False, peak_sampled_rss_bytes=PEAK_RSS,
        wall_seconds=time.perf_counter() - START)


def main():
    global START
    parser = argparse.ArgumentParser()
    parser.add_argument('--campaign', type=Path, default=HERE / 'evidence-v1')
    parser.add_argument('--freeze', type=Path, default=HERE / 'FREEZE.json')
    parser.add_argument('--output', type=Path, default=HERE / 'audit-v1')
    parser.add_argument('--references', type=Path, default=HERE / 'reference-v1')
    parser.add_argument('--candidate-capture', type=Path, default=HERE / 'campaign-capture-v1/result.json')
    parser.add_argument('--reference-capture', type=Path, default=HERE / 'reference-capture-v1/result.json')
    parser.add_argument('--self-test', action='store_true')
    args = parser.parse_args(); START = time.perf_counter()
    if args.self_test:
        print(json.dumps(selftests(), allow_nan=False)); return 0
    need(not args.output.exists(), 'Fresh append-only audit namespace')
    args.output.mkdir(parents=True, exist_ok=False)
    try:
        answer = audit(args.campaign.resolve(), args.freeze.resolve(), args.references.resolve(), args.candidate_capture.resolve(), args.reference_capture.resolve())
    except Exception as exc:
        answer = dict(status='FAIL_INDEPENDENT_EVIDENCE_AUDIT', error=repr(exc), traceback=traceback.format_exc(),
                      audit_script_sha256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
                      wall_seconds=time.perf_counter() - START, native_admission=False,
                      full_PCG_recurrence_replayed=False, H_products_bitwise_replayed=False)
    write_new(args.output / 'audit.json', answer)
    print(json.dumps({key: value for key, value in answer.items() if key not in ('records', 'aggregates', 'host_comparisons', 'reference_checks', 'endpoint_checks', 'errors')}, allow_nan=False))
    return 2 if answer['status'].startswith('FAIL_') else 0


if __name__ == '__main__':
    raise SystemExit(main())


