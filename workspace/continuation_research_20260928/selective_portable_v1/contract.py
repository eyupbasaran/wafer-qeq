"""ABI30 CHO105 transport/readback contract; no numerical oracle or acceptance."""
import hashlib
import io
import json
from pathlib import Path, PurePosixPath
import re

import numpy as np

W, H, OWNERS = 5, 7, 35
SOURCE_SHAS = {0: '41a74ad6e31f2936263ad69838aec0be3c266dbb1afa3f095031bc374c3d1f33', 1: 'fbdc3a3cccf67fbbc19196d3992386eb51b8fbad73efb9591d2f80133da93d18'}
INPUT_SHA = '534657e20365a02057b3b3a18b849e06a46bde8afee3d77df2d98e1e7255f453'
MATRIX_SHA = 'b5e81a785530760bdb346fcf9e062633a77f239e423069b57a617ea2758b3e10'
PROTOCOL = 'cho105_abi30_policy_all_dynamic_full_static_initial_final_v1'
STATUS = 'PASS_CHO105_SELECTIVE_READBACK_ABI30_ONLY'
PARAMS = dict(nrows=105, ncols=105, pcols=5, prows=7, max_local_nnz=294,
              max_local_nnz_cols=21, max_local_nnz_rows=15, local_vec_sz=3,
              local_out_vec_sz=3, y_pad_start_row_idx=15)
MATRIX = {
    'mat_vals_buf': (294, 'u4'), 'mat_rows_buf': (294, 'u2'),
    'mat_col_idx_buf': (21, 'u2'), 'mat_col_loc_buf': (21, 'u2'),
    'mat_col_len_buf': (21, 'u2'), 'y_rows_init_buf': (15, 'u2'),
    'local_nnz': (1, 'u2'), 'local_nnz_cols': (1, 'u2'), 'local_nnz_rows': (1, 'u2')}
# Float-valued exports use memcpy32 and retain their exact bit patterns.
DYNAMIC = {
    'arith_status': (8, 'u4'),
    'pilot_input_bits': (6, 'u4'), 'pilot_status': (24, 'u4'),
    'pilot_vectors': (12, 'u4'), 'pilot_snapshots': (12, 'u4'),
    'pilot_scalars': (12, 'u4'), 'pilot_time': (6, 'u2'),
    'run_config': (2, 'u4'), 'epoch_config': (2, 'u4'),
    'row_input_bits': (3, 'u4'), 'x_tx_buf': (3, 'u4'), 'y_local_buf': (3, 'u4'),
    'output_bits': (3, 'u4'), 'q_column_bits': (21, 'u4'),
    'native_status': (24, 'u4'), 'body_status': (4, 'u4'), 'wrapper_status': (12, 'u4'),
    'time_words': (6, 'u4'), 'cumulative_errors': (1, 'u4'),
    'precheck_result': (3, 'u4'), 'ready_result': (3, 'u4'), 'done_result': (3, 'u4'),
    'transpose_status': (12, 'u4'), 'transpose_init_result': (3, 'u4'),
    'transpose_phase_results': (9, 'u4'), 'transpose_received': (4, 'u4'),
    'q_ready_result': (3, 'u4'), 'q_ready_time_words': (3, 'u4'), 'q_ready_clock_status': (1, 'u4'),
    'bridge_status': (24, 'u4'), 'bridge_lifecycle': (4, 'u4'),
    'root_time': (6, 'u2'), 'bridge_time_words': (30, 'u2')}


def need(value, message):
    if not bool(value):
        raise ValueError(message)


def identity(raw):
    return dict(bytes=len(raw), sha256=hashlib.sha256(raw).hexdigest())


def safe_name(name):
    need(isinstance(name, str) and name and name != '.', 'Nonempty relative path')
    p = PurePosixPath(name)
    need(not p.is_absolute() and '..' not in p.parts and '\\' not in name and ':' not in name and p.as_posix() == name,
         'Canonical safe relative path')
    return name


def read(path, limit=64*1024**2):
    path = Path(path)
    need(path.is_file() and not path.is_symlink(), 'Regular file ' + str(path))
    before = path.stat(); need(before.st_size <= limit, 'Bounded file')
    raw = path.read_bytes(); after = path.stat()
    need((before.st_size, before.st_mtime_ns) == (after.st_size, after.st_mtime_ns), 'Stable file')
    return raw


def closed_json(raw):
    def pairs(items):
        result = {}
        for key, value in items:
            need(key not in result, 'Duplicate JSON key'); result[key] = value
        return result
    def invalid(value):
        raise ValueError('Nonfinite JSON constant: ' + value)
    return json.loads(raw, object_pairs_hook=pairs, parse_constant=invalid)


def arrays(raw):
    with np.load(io.BytesIO(raw), allow_pickle=False) as z:
        need(len(z.files) == len(set(z.files)), 'Unique archive keys')
        return {name: z[name].copy() for name in z.files}


def regular(words):
    magnitude = words & np.uint32(0x7fffffff)
    need(np.all((words & np.uint32(0x7f800000)) != np.uint32(0x7f800000)) and
         np.all((magnitude == 0) | (magnitude >= np.uint32(0x00800000))), 'Finite normal-or-zero method inputs')


def load_inputs(folder, policy):
    source_sha(policy)
    folder = Path(folder)
    need(folder.is_dir() and not folder.is_symlink(), 'Fixture directory')
    need({p.name for p in folder.iterdir()} == {'manifest.json', 'inputs.npz', 'matrix-arrays.npz'},
         'Closed method fixture; no reference solution or extra files')
    raw = read(folder/'manifest.json'); need(identity(raw)['sha256'] == source_sha(policy), 'Exact candidate manifest')
    manifest = closed_json(raw)
    need(manifest['abi'] == 30 and manifest['compiler_params'] == params(policy), 'Exact source dimensions and ABI')
    raw = read(folder/'inputs.npz')
    need(identity(raw)['sha256'] == INPUT_SHA and identity(raw) == manifest['artifacts']['inputs.npz'], 'Exact cold chi/B archive')
    inputs = arrays(raw)
    need(set(inputs) == {'pilot_input_bits'}, 'Only immutable chi/B input')
    a = inputs['pilot_input_bits']
    need(a.dtype == np.dtype('<u4') and a.shape == (H, W, 6), 'Cold owner input ABI')
    regular(a)
    need(np.all(a[:, :, 3:].copy().view('<f4') > 0), 'Positive Jacobi diagonal inverse')
    raw = read(folder/'matrix-arrays.npz')
    need(identity(raw)['sha256'] == MATRIX_SHA and identity(raw) == manifest['artifacts']['matrix-arrays.npz'], 'Exact full matrix archive')
    matrix = arrays(raw); need(set(matrix) == set(MATRIX), 'Closed nine-family native matrix archive')
    for name, (extent, _) in MATRIX.items():
        dtype = '<f4' if name == 'mat_vals_buf' else '<u2'
        need(matrix[name].dtype == np.dtype(dtype) and matrix[name].shape == (H, W, extent), 'Full native matrix ABI ' + name)
    return inputs, matrix, manifest


def static_arrays(matrix):
    return {name: (matrix[name].view('<u4') if name == 'mat_vals_buf' else matrix[name]).copy() for name in MATRIX}


def plan():
    rows = []
    def add(stage, name, spec):
        extent, kind = spec
        rows.append(dict(key=stage+'_'+name, symbol=name, extent=extent, kind=kind, x=0, y=0, width=W, height=H))
    for name, spec in DYNAMIC.items():
        add('initial', name, spec)
    for name, spec in MATRIX.items():
        add('initial', name, spec)
    add('prepared', 'pilot_input_bits', DYNAMIC['pilot_input_bits'])
    for name, spec in DYNAMIC.items():
        add('final', name, spec)
    for name, spec in MATRIX.items():
        add('final', name, spec)
    return rows


def decode(wire, row):
    need(wire.dtype == np.dtype('<u4') and wire.shape == (OWNERS*row['extent'],), 'Raw widened memcpy wire')
    out = wire.reshape(H, W, row['extent'], order='F').copy()
    if row['kind'] == 'u2':
        out = (out & np.uint32(65535)).astype('<u2')
    return out


def check_static(capture, want, stage):
    for name, expected in want.items():
        need(np.array_equal(capture[stage+'_'+name], expected), 'Exact full all-owner ' + stage + ' matrix ' + name)


def check_cold(capture):
    for name in DYNAMIC:
        need(not np.any(capture['initial_'+name]), 'Cold zero dynamic export ' + name)


def check_capture(capture, inputs, matrix):
    rows = plan(); need(set(capture) == {row['key'] for row in rows}, 'Closed full resident readback set')
    for row in rows:
        a = capture[row['key']]
        need(a.dtype == np.dtype('<'+row['kind']) and a.shape == (H, W, row['extent']), 'Readback ABI ' + row['key'])
    check_cold(capture)
    for stage in ('initial', 'final'):
        check_static(capture, static_arrays(matrix), stage)
    for stage in ('prepared', 'final'):
        need(np.array_equal(capture[stage+'_pilot_input_bits'], inputs['pilot_input_bits']), 'Immutable method input ' + stage)
    # Cap/error/numerical outcomes remain data for the independent source-aware
    # auditor. Successful collection never asserts convergence or valid clocks.
    return dict(full_runtime_matrix_persistence_verified=True, numerical_acceptance=False,
                all_dynamic_initial_terminal_words_preserved=True)


def check_admission(a, policy):
    source_sha(policy)
    fixed = dict(schema='cho105-sdk-selective-compile-admission-v1', status='PASS_ACTUAL_COMPILE_ADMISSION',
                 arm='sdk', abi=30, accumulation_policy=policy, compiler_params=params(policy),
                 source_manifest_sha256=source_sha(policy), input_archive_sha256=INPUT_SHA,
                 matrix_archive_sha256=MATRIX_SHA, stored_compute_images=35, initialized_matrix_objects=315,
                 all_initializers_verified=True, all_transpose_plans_verified=True,
                 transpose_plan_proof_scope='authenticated-source-replay-not-direct-ELF-plan-proof',
                 full_runtime_matrix_persistence_verified=False, compile_ack_verified=True)
    for key, expected in fixed.items():
        need(key in a and type(a[key]) is type(expected) and a[key] == expected, 'Exact admission ' + key)
    need(all(type(v) is int for v in a['compiler_params'].values()), 'Integer compiled parameters')
    for key in ('max_low_memory_end', 'max_low_load_end'):
        need(type(a[key]) is int and 0 < a[key] <= 48128, 'Actual linked fit ' + key)
    hashes = ('compile_receipt_sha256', 'compile_ack_sha256', 'static_audit_sha256', 'source_review_sha256')
    for key in hashes:
        need(isinstance(a[key], str) and re.fullmatch('[0-9a-f]{64}', a[key]), 'Byte-bound proof ' + key)
    for key in ('build_inventory', 'source_inventory', 'evidence_files'):
        need(isinstance(a[key], dict) and a[key], 'Closed evidence inventory ' + key)
        for path, pin in a[key].items():
            safe_name(path)
            need(isinstance(pin, dict) and set(pin) == {'bytes','sha256'} and type(pin['bytes']) is int and pin['bytes'] > 0 and
                 isinstance(pin['sha256'], str) and re.fullmatch('[0-9a-f]{64}', pin['sha256']), 'Exact evidence identity ' + key)
    need(len(a['source_inventory']) == 44 and {'matrix/pe_%04d.csl'%o for o in range(35)} <= set(a['source_inventory']),
         'All source owners in admission')
    need(sum(p.endswith('.elf') and PurePosixPath(p).parent.as_posix() == 'bin' for p in a['build_inventory']) == 35,
         'All actual compute ELF files in closed build inventory')
    evidence_hashes = {p['sha256'] for p in a['evidence_files'].values()}
    need(all(a[key] in evidence_hashes for key in hashes), 'All required proof hashes are present in evidence inventory')
    return a


def verify_session(value, policy):
    source_sha(policy)
    need(type(value['accumulation_policy']) is int and value['accumulation_policy'] == policy, 'Expected session policy')
    need(value['status'] == STATUS and value['arm'] == 'sdk', 'CHO105 host readback status')
    need(value['error'] is None and value['stop_error'] is None and value['sdk_stop_returned'] is True and
         value['readback_complete'] is True, 'Clean returned SDK lifecycle')
    counts = dict(constructors=1, loads=1, runs=1, h2d=1, launches=1, d2h=len(plan()), stops=1)
    need(value['counters'] == counts and all(type(v) is int for v in value['counters'].values()), 'Exact one-cold-session census')
    need(type(value['runtime_sessions_requested']) is int and value['runtime_sessions_requested'] == 1, 'Exactly one runtime session')
    need(type(value['H_applications_cap']) is int and value['H_applications_cap'] == 400, 'Preserved native H cap')
    for key in ('compiler_invocations', 'expected_output_h2d', 'matrix_h2d'):
        need(type(value[key]) is int and value[key] == 0, 'Forbidden operation ' + key)
    for key in ('automatic_retry', 'native_execution_proven', 'performance_claimed', 'full_solver_qualified', 'numerical_acceptance', 'unread_static_tail_bytes_observed'):
        need(value[key] is False, 'Explicit evidence limit ' + key)
    for key in ('input_h2d_only', 'external_native_custody_required', 'independent_terminal_numerical_clock_audit_required',
                'full_runtime_matrix_persistence_verified', 'all_dynamic_initial_terminal_words_preserved'):
        need(value[key] is True, 'Required session property ' + key)
    need(value['readback_protocol'] == PROTOCOL, 'Exact readback protocol')
    check_admission(value['provenance'], policy)
    return counts


def source_sha(policy):
    need(type(policy) is int and policy in (0, 1), 'Explicit compile-time accumulation policy')
    return SOURCE_SHAS[policy]


def params(policy):
    source_sha(policy)
    return dict(PARAMS, accumulation_policy=policy)
