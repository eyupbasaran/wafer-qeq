"""Portable SDK bridge protocol. No numerical oracle or native acceptance here."""
import hashlib
import io
import json
from pathlib import Path
import re
import numpy as np

W, H, OWNERS = 40, 25, 1000
SOURCE_SHA = 'b39b53aa8bfc5d5554ae3b8f6e8a60e800a7165513c34e8dbfb1cde993cb9c86'
FIXTURE_SHA = '91aebf9ea9e1af965279525bbfef04e0351d4ba6ac6ee3cb2ecca3b075b001c5'
INPUT_SHA = 'b5e6a2910397064eb90695bfc6c7d7b683fa05468cb451c9df95e81421e3a880'
MATRIX_SHA = '9e4e6fe842575d665a076c1224c48be7384d39d6e978bddf968ad860f76b0da1'
POLICY = 'prevalidated-immutable-static-plan-sdk-parallel-neumaier-two-h-v1'
FAULT_MODEL = 'Authenticated immutable matrix and transpose plan; arbitrary post-admission static-memory corruption excluded; all dynamic outputs and lifecycle require independent acceptance'
PROTOCOL = 'sdk_two_h_full_dynamic_nine_fixed_matrix_prefixes_v1'
STATUS = 'PASS_SDK_TWO_H_READBACK_ONLY'
MATRIX = {
    'mat_vals_buf': (16, 'u4'), 'mat_rows_buf': (16, 'u2'),
    'mat_col_idx_buf': (16, 'u2'), 'mat_col_loc_buf': (16, 'u2'),
    'mat_col_len_buf': (16, 'u2'), 'y_rows_init_buf': (16, 'u2'),
    'local_nnz': (1, 'u2'), 'local_nnz_cols': (1, 'u2'), 'local_nnz_rows': (1, 'u2')}
MATRIX_LENGTHS = (1380, 1380, 75, 75, 75, 120, 1, 1, 1)
# Float-valued exports are read as their raw memcpy32 bit patterns.
DYNAMIC = {
    'input_bits': (6, 'u4'), 'run_config': (2, 'u4'), 'epoch_config': (2, 'u4'),
    'row_input_bits': (3, 'u4'), 'x_tx_buf': (3, 'u4'), 'y_local_buf': (3, 'u4'),
    'output_bits': (3, 'u4'), 'q_column_bits': (75, 'u4'),
    'native_status': (24, 'u4'), 'body_status': (4, 'u4'), 'wrapper_status': (12, 'u4'),
    'time_words': (6, 'u4'), 'cumulative_errors': (1, 'u4'),
    'precheck_result': (3, 'u4'), 'ready_result': (3, 'u4'), 'done_result': (3, 'u4'),
    'transpose_status': (12, 'u4'), 'transpose_init_result': (3, 'u4'),
    'transpose_phase_results': (9, 'u4'), 'transpose_received': (4, 'u4'),
    'q_ready_result': (3, 'u4'), 'q_ready_time_words': (3, 'u4'), 'q_ready_clock_status': (1, 'u4'),
    'output_history_bits': (6, 'u4'), 'row_history_bits': (6, 'u4'), 'x_history_bits': (6, 'u4'),
    'bridge_status': (24, 'u4'), 'bridge_lifecycle': (4, 'u4'),
    'root_time': (6, 'u2'), 'bridge_time_words': (30, 'u2'),
    'native_status_history': (48, 'u4'), 'wrapper_status_history': (24, 'u4'),
    'body_status_history': (8, 'u4'), 'transpose_status_history': (24, 'u4'),
    'transpose_received_history': (8, 'u4'), 'transpose_phase_history': (18, 'u4'),
    'transpose_init_history': (6, 'u4'), 'ready_history': (6, 'u4'), 'done_history': (6, 'u4'),
    'time_history_words': (12, 'u4')}


def need(value, message):
    if not bool(value):
        raise ValueError(message)


def identity(raw):
    return dict(bytes=len(raw), sha256=hashlib.sha256(raw).hexdigest())


def read(path, limit=64*1024**2):
    path = Path(path)
    need(path.is_file() and not path.is_symlink(), 'Regular file ' + str(path))
    before = path.stat()
    need(before.st_size <= limit, 'Bounded file')
    raw = path.read_bytes()
    after = path.stat()
    need((before.st_size, before.st_mtime_ns) == (after.st_size, after.st_mtime_ns), 'Stable file')
    return raw


def closed_json(raw):
    def pairs(items):
        out = {}
        for key, value in items:
            need(key not in out, 'Duplicate JSON key')
            out[key] = value
        return out
    return json.loads(raw, object_pairs_hook=pairs)


def arrays(raw):
    with np.load(io.BytesIO(raw), allow_pickle=False) as z:
        need(len(z.files) == len(set(z.files)), 'Unique archive keys')
        return {k: z[k].copy() for k in z.files}


def regular(words):
    mag = words & np.uint32(0x7fffffff)
    need(np.all((words & np.uint32(0x7f800000)) != np.uint32(0x7f800000)) and
         np.all((mag == 0) | (mag >= np.uint32(0x00800000))), 'Finite normal-or-zero words')


def canonical(words):
    out = words.copy()
    out[(out & np.uint32(0x7fffffff)) == 0] = 0
    return out


def load_inputs(folder, matrix_path=None):
    folder = Path(folder)
    raw = read(folder/'manifest.json')
    need(identity(raw)['sha256'] == FIXTURE_SHA, 'Exact fixture manifest')
    m = closed_json(raw)
    raw = read(folder/'inputs.npz')
    need(identity(raw) == m['input_archive'] and identity(raw)['sha256'] == INPUT_SHA, 'Exact input-only archive')
    inputs = arrays(raw)
    need(set(inputs) == {'input_bits', 'run_config'}, 'Closed two-input archive')
    for name, extent in (('input_bits', 6), ('run_config', 2)):
        a = inputs[name]
        need(a.dtype == np.dtype('<u4') and a.shape == (H, W, extent), 'Input ABI ' + name)
    need(np.all(inputs['run_config'] == [1, 0]), 'Exactly one ordinary two-H start')
    regular(inputs['input_bits'])
    raw = read(matrix_path if matrix_path is not None else folder/'matrix.npz')
    need(identity(raw)['sha256'] == MATRIX_SHA and len(raw) == 5508605, 'Exact retained packed matrix archive')
    matrix = arrays(raw)
    need(set(matrix) == {'input_'+k for k in MATRIX} | {'global_rhs_bits'}, 'Closed historical matrix archive')
    for (key, (_, kind)), extent in zip(MATRIX.items(), MATRIX_LENGTHS):
        a = matrix['input_'+key]
        dtype = '<f4' if key == 'mat_vals_buf' else '<u2'
        need(a.dtype == np.dtype(dtype) and a.shape == (H, W, extent), 'Packed matrix ABI ' + key)
    return inputs, matrix, m


def static_arrays(matrix):
    return {key: (matrix['input_'+key].view('<u4') if key == 'mat_vals_buf' else matrix['input_'+key])[:, :, :extent].copy()
            for key, (extent, _) in MATRIX.items()}


def plan():
    rows = []
    def add(stage, name, extent, kind):
        rows.append(dict(key=stage+'_'+name, symbol=name, extent=extent, kind=kind, x=0, y=0, width=W, height=H))
    for name in ('bridge_status', 'bridge_lifecycle', 'cumulative_errors'):
        add('initial', name, *DYNAMIC[name])
    for name, spec in MATRIX.items():
        add('initial', name, *spec)
    for name in ('input_bits', 'run_config'):
        add('prepared', name, *DYNAMIC[name])
    for name, spec in DYNAMIC.items():
        add('final', name, *spec)
    for name, spec in MATRIX.items():
        add('final', name, *spec)
    return rows


def decode(wire, row):
    need(wire.dtype == np.dtype('<u4') and wire.shape == (OWNERS*row['extent'],), 'Raw widened memcpy wire')
    out = wire.reshape(H, W, row['extent'], order='F').copy()
    if row['kind'] == 'u2':
        out = (out & np.uint32(65535)).astype('<u2')
    return out


def check_static(capture, want, stage):
    for name, value in want.items():
        need(np.array_equal(capture[stage+'_'+name], value), 'Exact all-owner '+stage+' matrix prefix '+name)


def fbits(values):
    return np.asarray(values, dtype='<f4').view('<u4')


def expected_dynamic(inputs):
    out = {name: np.zeros((H, W, extent), dtype='<'+kind) for name, (extent, kind) in DYNAMIC.items()}
    out['input_bits'][:] = inputs['input_bits']
    out['run_config'][:] = inputs['run_config']
    out['epoch_config'][:] = [2, 0]
    out['q_column_bits'][:] = 0xdeadbeef
    out['precheck_result'][:] = fbits([1000, 1000, 0])
    out['bridge_lifecycle'][:] = [1, 2, 2, 0]
    owned = canonical(inputs['input_bits']).reshape(1000, 6)
    history_working = {
        'native_status_history': 'native_status', 'wrapper_status_history': 'wrapper_status',
        'body_status_history': 'body_status', 'transpose_status_history': 'transpose_status',
        'transpose_received_history': 'transpose_received', 'transpose_phase_history': 'transpose_phase_results',
        'transpose_init_history': 'transpose_init_result', 'ready_history': 'ready_result', 'done_history': 'done_result',
        'row_history_bits': 'row_input_bits', 'x_history_bits': 'x_tx_buf'}
    for y in range(H):
        for x in range(W):
            owner, source = W*y+x, H*x+y
            d, r = int(owner == source), int((y, x) == (24, 39))
            out['bridge_status'][y, x] = [1,1,0,2,2,2,1,2,2,2,6,2,r,r,27,2,0,2,14,0,6,1,2,1]
            for e in (1, 2):
                v = np.zeros(24, dtype='<u4')
                v[[0,1,2,7,8,18,22]] = [e,1,1,1,1,1,8]
                vals = {
                    'native_status_history': v,
                    'wrapper_status_history': [1,e,2,0,r,r,1,1,1,0,e,e],
                    'body_status_history': [1,1,1,0],
                    'transpose_status_history': [e,0,1,3,1-d,1-d,d,1-d,3,2*(1-d),0,1],
                    'transpose_received_history': [0xdeadbeef]*4 if d else [(e<<16)|(3<<10)|source, *owned[source, (e-1)*3:e*3]],
                    'transpose_phase_history': fbits([496,496,0,496,496,0,4,4,0]),
                    'transpose_init_history': fbits([1000,1000*e,0]),
                    'ready_history': fbits([1000,1000*e,0]), 'done_history': fbits([1000,1000*e,0]),
                    'row_history_bits': owned[owner, (e-1)*3:e*3],
                    'x_history_bits': owned[source, (e-1)*3:e*3]}
                for name, value in vals.items():
                    n = len(value)
                    out[name][y, x, (e-1)*n:e*n] = value
                    if e == 2:
                        out[history_working[name]][y, x] = value
    return out


def stamps(words):
    need(np.all(words <= 65535) and words.shape[-1] % 3 == 0, 'Timestamp word ABI')
    a = words.reshape(*words.shape[:-1], words.shape[-1]//3, 3).astype('u8')
    return a[..., 0] | (a[..., 1] << np.uint64(16)) | (a[..., 2] << np.uint64(32))


def difference(end, begin):
    return (end-begin) & np.uint64((1<<48)-1)


def check_clocks(capture):
    local = stamps(capture['final_bridge_time_words'])
    delta = difference(local[:, :, 1:], local[:, :, :-1])
    need(np.all(delta > 0) and np.all(delta < (1<<40)), 'Ordered bounded all-owner local clock stages')
    rt = capture['final_root_time']
    hist = capture['final_time_history_words']
    for a in (rt, hist):
        rest = a.copy(); rest[24, 39] = 0
        need(not np.any(rest), 'Root clocks only written at root')
    r = stamps(rt)[24, 39]
    h = stamps(hist)[24, 39]
    need(r[1] == h[3], 'Final root bracket closes at same second-DONE stamp')
    sequence = np.array([r[0], h[0], h[1], h[2], h[3]], dtype='u8')
    gaps = difference(sequence[1:], sequence[:-1])
    need(np.all(gaps > 0) and np.all(gaps < (1<<40)), 'Root BOOT, READY1, DONE1, READY2, DONE2 order')
    duration = int(difference(r[1:2], r[:1])[0])
    need(0 < duration < (1<<40) and int(gaps.sum()) == duration, 'Single bounded common root interval')
    need(np.array_equal(capture['final_time_words'], hist[:, :, 6:]), 'Working timestamp equals second history')
    return dict(root_common_bracket_cycles=duration,
                root_ready_done_cycles=[int(gaps[1]), int(gaps[3])],
                all1000_local_clock_stages_ordered=True, no_cross_PE_absolute_timestamp_subtraction=True,
                primary_scope='BOOT root-before-broadcast through second DONE root-before-broadcast; excludes initial BOOT reduction, final DONE broadcast and final historical retention, host transfers and compilation',
                first_history_copy_inside_primary=True, final_history_copy_inside_primary=False,
                native_local_interval_includes_communication_and_arithmetic=True)


def check_capture(capture, inputs, matrix):
    rows = plan()
    need(set(capture) == {r['key'] for r in rows}, 'Closed readback set')
    for row in rows:
        a = capture[row['key']]
        need(a.dtype == np.dtype('<'+row['kind']) and a.shape == (H, W, row['extent']), 'Readback ABI '+row['key'])
    for name in ('bridge_status', 'bridge_lifecycle', 'cumulative_errors'):
        need(not np.any(capture['initial_'+name]), 'Cold initial '+name)
    want = static_arrays(matrix)
    for stage in ('initial', 'final'):
        check_static(capture, want, stage)
    for name in ('input_bits', 'run_config'):
        need(np.array_equal(capture['prepared_'+name], inputs[name]), 'Prepared exact '+name)
    dynamic = expected_dynamic(inputs)
    special = {'output_history_bits', 'output_bits', 'y_local_buf', 'root_time', 'bridge_time_words', 'time_history_words', 'time_words'}
    for name, value in dynamic.items():
        if name not in special:
            need(np.array_equal(capture['final_'+name], value), 'Exact all-owner dynamic '+name)
    output = capture['final_output_history_bits']
    regular(output)
    need(not np.any(output == 0xdeadbeef), 'Both outputs completely replaced')
    for name in ('output_bits', 'y_local_buf'):
        need(np.array_equal(capture['final_'+name], output[:, :, 3:]), 'Working output equals second preserved epoch '+name)
    return dict(readback_protocol=PROTOCOL, all6000_inputs_echoed=True, all6000_outputs_finite=True,
                all1000_two_epoch_statuses_exact=True, all1000_fourteen_collectives_exact=True,
                all1000_two_native_calls_exact=True, all1000_transpose_histories_exact=True,
                all1000_nine_matrix_prefixes_initial_final_exact=True,
                full_runtime_matrix_persistence_verified=False, unread_static_tail_bytes_observed=False,
                numerical_output_requires_local_oracle=True, **check_clocks(capture))


def check_admission(a):
    fixed = dict(schema='sdk-parallel-neumaier-two-h-compile-admission-v1', status='PASS_ACTUAL_COMPILE_ADMISSION',
                 arm='sdk', source_manifest_sha256=SOURCE_SHA, fixture_manifest_sha256=FIXTURE_SHA,
                 input_archive_sha256=INPUT_SHA, execution_policy=POLICY, fault_model=FAULT_MODEL,
                 stored_compute_images=1000, initialized_matrix_objects=9000,
                 all_initializers_verified=True, all_transpose_plans_verified=True,
                 transpose_plan_proof_scope='authenticated-source-replay-not-direct-ELF-plan-proof',
                 full_runtime_matrix_persistence_verified=False, compile_ack_verified=True)
    for key, value in fixed.items():
        need(key in a and type(a[key]) is type(value) and a[key] == value, 'Exact admission '+key)
    for key in ('max_low_memory_end', 'max_low_load_end'):
        need(type(a[key]) is int and 0 < a[key] <= 48128, 'Actual compiled fit '+key)
    for key in ('compile_receipt_sha256', 'compile_ack_sha256'):
        need(isinstance(a[key], str) and re.fullmatch('[0-9a-f]{64}', a[key]), 'Byte-bound custody '+key)
    for key in ('build_inventory', 'source_inventory', 'evidence_files'):
        need(isinstance(a[key], dict) and a[key], 'Closed evidence inventory '+key)
        for path, pin in a[key].items():
            need(isinstance(path, str) and isinstance(pin, dict) and type(pin['bytes']) is int and pin['bytes'] > 0 and
                 re.fullmatch('[0-9a-f]{64}', pin['sha256']), 'Evidence identity '+key)
    hashes = {p['sha256'] for p in a['evidence_files'].values()}
    need(a['compile_receipt_sha256'] in hashes and a['compile_ack_sha256'] in hashes, 'Receipt/ACK identities are in provenance inventory')
    return a


def verify_session(value):
    need(value['status'] == STATUS and value['arm'] == 'sdk', 'SDK host session status')
    need(value['error'] is None and value['stop_error'] is None and value['sdk_stop_returned'] is True and
         value['readback_complete'] is True, 'Clean returned SDK lifecycle')
    expected = dict(constructors=1, loads=1, runs=1, h2d=2, launches=1, d2h=len(plan()), stops=1)
    need(value['counters'] == expected and all(type(x) is int for x in value['counters'].values()), 'Exact closed session counts')
    for key in ('compiler_invocations', 'expected_output_h2d', 'matrix_h2d'):
        need(type(value[key]) is int and value[key] == 0, 'Forbidden operation '+key)
    for key in ('automatic_retry', 'native_execution_proven', 'performance_claimed',
                'full_runtime_matrix_persistence_verified', 'unread_static_tail_bytes_observed'):
        need(value[key] is False, 'Explicit evidence limit '+key)
    for key in ('input_h2d_only', 'external_native_custody_required', 'independent_terminal_numerical_clock_audit_required'):
        need(value[key] is True, 'Required session property '+key)
    need(value['readback_protocol'] == PROTOCOL, 'Exact readback protocol')
    check_admission(value['provenance'])
    return expected
