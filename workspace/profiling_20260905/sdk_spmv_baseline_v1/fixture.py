"""Read a frozen R1 capture and select inputs without a solver or SDK import.

This is an input/trace qualification, not new device or performance evidence.
The existing complete campaign analysis remains the scientific provenance.
"""
from __future__ import annotations

import hashlib
import json
import math
from pathlib import Path

import numpy as np

N, WIDTH, HEIGHT = 105, 15, 7
EVENT_INDICES = (0, 22, 45)
EXPECTED_STATS = [46, 45, 46, 0, 0, 0, 6, 7]
PARENT = 'profiling_20260905/multirow_v1/solve_v1'
CAPTURE = PARENT + '/evidence-v1/captures/full/0-r1'
PINS = {
    CAPTURE + '/raw.npz': '842993c726094a128ce164f3e6d08ecf154ab88af06a3a7a0aa80894c879d47c',
    CAPTURE + '/input_echo.npz': 'b963bbf588e42d7e05c547b30860618bf3e01a86610fd30e59f6f2cbfa402b6d',
    CAPTURE + '/result.json': 'd514ccac0eea6e4b788f8987297a64b4f21e803d40e8ea6a0142e61f8525a25d',
    PARENT + '/analysis-v1/analysis.json': '9ef71c08c510a19a6d7460bd40fff04e7768a0f3b450ed0cc69316214c7245ba',
}
MATRIX_FIELDS = ('diag', 'row_length', 'columns', 'values')


def require(condition, message):
    if not condition:
        raise ValueError(message)


def sha_bytes(data):
    return hashlib.sha256(data).hexdigest()


def array_hash(array):
    """Byte identity paired with explicit shape/dtype in the fixture report."""
    return sha_bytes(np.ascontiguousarray(array).tobytes())


def bits_equal(a, b):
    return a.shape == b.shape and a.dtype == b.dtype and a.tobytes() == b.tobytes()


def matrix_from_ell(diag, lengths, columns, values):
    require(diag.shape == (N,) and diag.dtype == np.float32, 'Bad diagonal schema')
    require(lengths.shape == (N,) and lengths.dtype == np.uint32, 'Bad length schema')
    require(columns.shape == (N, 66) and columns.dtype == np.uint32, 'Bad column schema')
    require(values.shape == (N, 66) and values.dtype == np.float32, 'Bad value schema')
    require(np.isfinite(diag).all() and np.isfinite(values).all(), 'Nonfinite matrix')
    require(np.all(lengths <= 66), 'ELL length overflow')
    dense = np.diag(diag).astype(np.float32)
    for row in range(N):
        cols = columns[row, :int(lengths[row])]
        require(np.all(cols < N), 'Column out of range')
        require(np.unique(cols).size == cols.size and row not in cols, 'Duplicate ELL coordinate')
        dense[row, cols] = values[row, :cols.size]
    require(bits_equal(dense, dense.T.copy()), 'Frozen operator is not bitwise symmetric')
    require(int(lengths.sum()) + N == 4253, 'Union-slot inventory changed')
    require(np.count_nonzero(dense) == 4239, 'Frame-zero nonzero inventory changed')
    return dense


def ordered_ell_product(diag, lengths, columns, values, vector):
    """Original diagonal-first, ascending ELL-slot, separate FP32 operations."""
    require(vector.shape == (N, 2) and vector.dtype == np.float32, 'Bad vector schema')
    require(np.isfinite(vector).all(), 'Nonfinite vector')
    product = np.empty_like(vector)
    for row in range(N):
        for rhs in range(2):
            value = np.float32(diag[row] * vector[row, rhs])
            for slot in range(int(lengths[row])):
                term = np.float32(values[row, slot] * vector[int(columns[row, slot]), rhs])
                value = np.float32(value + term)
            product[row, rhs] = value
    return product


def fp64_product(dense, vector):
    """Independent row dot products of exact FP32 inputs using math.fsum."""
    result = np.empty((N, 2), dtype=np.float64)
    absolute_sum = np.empty_like(result)
    for row in range(N):
        for rhs in range(2):
            terms = [float(dense[row, col]) * float(vector[col, rhs]) for col in range(N)]
            result[row, rhs] = math.fsum(terms)
            absolute_sum[row, rhs] = math.fsum(abs(term) for term in terms)
    return result, absolute_sum


def validate_and_select(raw, echo, result):
    require(result['status'] == 'validated' and result['stage'] == 'solve', 'Parent solve invalid')
    require(result['physical_endpoint'] is None, 'Unexpected physical endpoint')
    require(result['raw_sha256'] == PINS[CAPTURE + '/raw.npz'], 'Parent raw binding differs')
    require(result['input_echo_sha256'] == PINS[CAPTURE + '/input_echo.npz'], 'Echo binding differs')
    require(result['solver_settings'] == {
        'rtol': 5e-6, 'atol': 1e-7, 'max_iterations': 128,
        'diagnostic_one_update': False, 'entrypoint': 'solve_control', 'total_charge': 0.0,
    }, 'Parent settings differ')
    require(result['layout'] == {
        'height': HEIGHT, 'nrows': N, 'rows_per_pe': 1, 'width': WIDTH,
    }, 'Parent layout differs')
    require(result['science_validation']['settings'] == {
        'rtol': 5e-6, 'atol': 1e-7, 'max_iterations': 128,
        'replace_interval': 8, 'total_charge': 0.0,
    }, 'Parent scientific settings differ')
    for key in MATRIX_FIELDS + ('rhs',):
        require(bits_equal(raw[key], echo[key]), 'Input echo differs: ' + key)
    for key in ('rhs', 'initial_x'):
        require(echo[key].shape == (N, 2) and echo[key].dtype == np.float32,
                'Bad echoed vector schema: ' + key)
        require(np.isfinite(echo[key]).all(), 'Nonfinite echoed vector: ' + key)
    require(raw['stats'].shape == (N, 8) and raw['stats'].dtype == np.uint32, 'Bad stats schema')
    require(np.all(raw['stats'] == np.asarray(EXPECTED_STATS, dtype=np.uint32)), 'Update stats differ')
    require(bits_equal(raw['row_ids'], np.arange(N, dtype=np.uint32)), 'Ownership differs')
    masks = raw['active_trace']
    require(masks.shape == (N, 128) and masks.dtype == np.uint32, 'Bad mask schema')
    expected_masks = np.zeros(128, dtype=np.uint32)
    expected_masks[:45], expected_masks[45] = 3, 2
    require(np.all(masks == expected_masks), 'Active RHS masks differ')
    for key in ('p_trace', 'ap_trace'):
        require(raw[key].shape == (N, 128, 2) and raw[key].dtype == np.float32, 'Bad trace schema')
        require(np.isfinite(raw[key]).all(), 'Nonfinite trace')
    dense = matrix_from_ell(*(echo[k] for k in MATRIX_FIELDS))
    arrays = {key: echo[key].copy() for key in MATRIX_FIELDS + ('rhs', 'initial_x')}
    arrays['dense_h'] = dense
    cases = []
    for event in EVENT_INDICES:
        label = f'event_{event + 1:03d}'
        p = raw['p_trace'][:, event, :].copy()
        observed_ap = raw['ap_trace'][:, event, :].copy()
        ordered = ordered_ell_product(*(echo[k] for k in MATRIX_FIELDS), p)
        require(bits_equal(ordered, observed_ap), 'Original ordered SpMV trace mismatch')
        reference, absolute_sum = fp64_product(dense, p)
        if event == 45:
            require(not np.any(p[:, 0].view(np.uint32)), 'Inactive RHS is not positive zero')
            require(not np.any(observed_ap[:, 0].view(np.uint32)), 'Inactive result is not positive zero')
        arrays[label + '_p'] = p
        arrays[label + '_parent_ap'] = observed_ap
        arrays[label + '_fp64_ap'] = reference
        arrays[label + '_sum_abs_terms'] = absolute_sum
        cases.append({
            'label': label, 'trace_index_zero_based': event, 'iteration_one_based': event + 1,
            'active_rhs_mask': int(masks[0, event]), 'rhs_count_measured': 2,
            'ordered_fp32_matches_parent_bits': True,
            'parent_fp32_vs_fp64_max_abs_error': float(np.max(np.abs(observed_ap.astype(np.float64) - reference))),
        })
    metadata = {
        'schema': 'qeq-sdk-spmv-frozen-input-selection-v1', 'status': 'inputs-qualified-offline',
        'geometry': {'n': N, 'width': WIDTH, 'height': HEIGHT, 'rows_per_pe': 1},
        'cases': cases, 'active_union_entries_including_diagonal': 4253,
        'mathematical_nonzeros_including_diagonal': 4239, 'retained_explicit_zero_entries': 14,
        'selection_rule': 'First, midpoint rounded down (zero-based 22), and last of 46 recorded p-SpMVs; no performance-dependent selection.',
        'new_pcg_solve_executed': False, 'sdk_imported': False, 'device_executed': False,
        'performance_result': None,
        'validation_scope': 'Selected input echoes, recorded trace semantics and local products only; full parent chemistry/ELF gates are inherited from the authenticated completed analysis, not rerun here.',
        'future_device_accuracy_gate': 'Must be independently specified for SDK accumulation order before runtime; current parent error summaries are observations, not acceptance thresholds.',
        'arrays': {k: {'shape': list(v.shape), 'dtype': str(v.dtype), 'sha256': array_hash(v)}
                   for k, v in arrays.items()},
    }
    return arrays, metadata


def load_fixture(workspace=None):
    workspace = Path(workspace or Path(__file__).resolve().parents[2]).resolve(strict=True)
    sources = {}
    for relative, expected in PINS.items():
        path = workspace / relative
        require(path.is_file() and not path.is_symlink(), 'Missing or symlinked source: ' + relative)
        data = path.read_bytes()
        require(sha_bytes(data) == expected, 'Frozen file hash differs: ' + relative)
        sources[relative] = {'bytes': len(data), 'sha256': expected}
    capture = workspace / CAPTURE
    with np.load(capture / 'raw.npz', allow_pickle=False) as archive:
        raw = {k: archive[k].copy() for k in archive.files}
    with np.load(capture / 'input_echo.npz', allow_pickle=False) as archive:
        echo = {k: archive[k].copy() for k in archive.files}
    result = json.loads((capture / 'result.json').read_text(encoding='utf-8'))
    arrays, metadata = validate_and_select(raw, echo, result)
    metadata['sources'] = sources
    return arrays, metadata


if __name__ == '__main__':
    _, report = load_fixture()
    print(json.dumps(report, indent=2, sort_keys=True))
