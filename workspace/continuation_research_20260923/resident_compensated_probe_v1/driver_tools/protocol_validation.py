"""Protocol specialization for the terminal ordinary call of the resident diagnostic.

Protocol only: a pass does not certify the numerical H output. Every requested
PE must return its expected source words, mode, physical completion counts, and
global control receipts. Numerical auditing is a separate mandatory gate.
"""
import numpy as np

W, H, N = 40, 25, 3000
POISON = np.uint32(0xdeadbeef)
SEQUENCE = ((0, 'Hp_initial'), (0, 'Hq_checkpoint'), (0, 'Hp_restart'))
MATRIX = {'mat_vals_buf': (1380, 'f4'), 'mat_rows_buf': (1380, 'u2'),
          'mat_col_idx_buf': (75, 'u2'), 'mat_col_loc_buf': (75, 'u2'),
          'mat_col_len_buf': (75, 'u2'), 'y_rows_init_buf': (120, 'u2'),
          'local_nnz': (1, 'u2'), 'local_nnz_cols': (1, 'u2'), 'local_nnz_rows': (1, 'u2')}
SPEC = {'run_config': (2, 'u4'), 'row_input_bits': (3, 'u4'), 'x_tx_buf': (3, 'f4'),
        'y_local_buf': (3, 'f4'), 'q_column_bits': (75, 'u4'), 'output_bits': (3, 'u4'),
        'native_status': (24, 'u4'), 'body_status': (4, 'u4'), 'wrapper_status': (12, 'u4'),
        'time_words': (6, 'u4'), 'cumulative_errors': (1, 'u4'), 'precheck_result': (3, 'f4'),
        'ready_result': (3, 'f4'), 'done_result': (3, 'f4'), 'transpose_status': (12, 'u4'),
        'transpose_init_result': (3, 'f4'), 'transpose_phase_results': (9, 'f4'),
        'transpose_received': (4, 'u4'), 'q_ready_result': (3, 'f4'),
        'q_ready_time_words': (3, 'u4'), 'q_ready_clock_status': (1, 'u4')}


def need(ok, message):
    if not bool(ok):
        raise ValueError(message)


def broadcast(values, kind):
    return np.broadcast_to(np.asarray(values, dtype=kind), (H, W, len(values))).copy()


def expected_fields(vectors, nnz, epoch):
    need(type(epoch) is int and 1 <= epoch <= 3, 'Repeat candidate epochs1..3 only')
    mode, label = SEQUENCE[epoch - 1]
    need(vectors.dtype == np.dtype('u4') and vectors.shape == (N,), 'Input vector bits')
    need(nnz.shape == (H, W, 1) and nnz.dtype == np.dtype('u2'), 'Local nnz ABI')
    v = vectors
    row = v.reshape(H, W, 3).copy()
    native = np.empty((H, W, 3), dtype='u4')
    column = np.full((H, W, 75), POISON, dtype='u4')
    trans = np.empty((H, W, 12), dtype='u4')
    recv = np.full((H, W, 4), POISON, dtype='u4')
    status = np.zeros((H, W, 24), dtype='u4')
    for y in range(H):
        for x in range(W):
            owner = W * y + x
            source = H * x + y
            local = owner == source
            native[y, x] = v[3 * source:3 * source + 3]
            if mode:
                column[y, x] = v[75 * x:75 * x + 75]
            trans[y, x] = [epoch, mode, 1, 3, not local, not local, local,
                           not local, 3, 2 * (not local), 0, 1]
            if not local:
                recv[y, x, 0] = (epoch << 16) | (3 << 10) | source
                recv[y, x, 1:] = native[y, x]
            status[y, x, [0, 1, 2, 7, 8, 18, 22]] = [epoch, 1, 1, 1, 1, 1, 8]
            if mode:
                z = int(nnz[y, x, 0])
                status[y, x] = [epoch, 1, 1, 0x01ffffff, 1, y, 24-y, 1, 1, 1, 1,
                                x > 0, 1, z, x < 39, x < 39, 3, x > 0, 1, 0,
                                x > 0, x < 39, 8, 4*z]
    wrapper = broadcast([1, epoch, 2, 0, 0, 0, 1, 1, 1, mode, epoch, epoch], 'u4')
    wrapper[24, 39, 4:6] = 1
    clock = np.zeros((H, W, 1), dtype='u4'); clock[24, 39, 0] = mode
    result = dict(run_config=broadcast([epoch, mode], 'u4'), row_input_bits=row,
                  x_tx_buf=native.view('f4'), q_column_bits=column, transpose_status=trans,
                  transpose_received=recv, native_status=status, wrapper_status=wrapper,
                  body_status=broadcast([1, 1, 1, mode], 'u4'),
                  cumulative_errors=np.zeros((H, W, 1), dtype='u4'),
                  precheck_result=broadcast([epoch, mode, 0], 'f4'),
                  transpose_phase_results=broadcast([496, 496, 0, 496, 496, 0, 4, 4, 0], 'f4'),
                  q_ready_result=broadcast([1000, 1000*epoch, 0] if mode else [0, 0, 0], 'f4'),
                  q_ready_clock_status=clock)
    for name in ('ready_result', 'done_result', 'transpose_init_result'):
        result[name] = broadcast([1000, 1000*epoch, 0], 'f4')
    return result


def validate(raw, vectors, nnz, epoch):
    need(set(raw) == set(SPEC), 'Complete snapshot symbol inventory')
    for name, (extent, kind) in SPEC.items():
        a = raw[name]
        need(a.shape == (H, W, extent) and a.dtype == np.dtype(kind), 'Snapshot ABI: ' + name)
    for name, expected in expected_fields(vectors, nnz, epoch).items():
        need(raw[name].tobytes() == expected.tobytes(), 'Protocol/input mismatch: ' + name)
    need(raw['output_bits'].tobytes() == raw['y_local_buf'].view('u4').tobytes(), 'Output alias bits')
    bits = raw['output_bits']
    magnitude = bits & np.uint32(0x7fffffff)
    need(np.all((bits & np.uint32(0x7f800000)) != np.uint32(0x7f800000)), 'Finite outputs')
    need(np.all((magnitude == 0) | (magnitude >= np.uint32(0x00800000))), 'Regular outputs')
    need(not np.any(bits == POISON), 'Outputs overwritten')
    t = raw['time_words']; tq = raw['q_ready_time_words']
    others = np.ones((H, W), dtype=bool); others[24, 39] = False
    need(not np.any(t[others]) and not np.any(tq[others]), 'Same-root clocks only')
    need(np.all(t <= 65535) and np.all(tq <= 65535), '48-bit clock words')
    stamp = lambda words: int(words[0]) | (int(words[1]) << 16) | (int(words[2]) << 32)
    start, end = stamp(t[24, 39, :3]), stamp(t[24, 39, 3:])
    need(0 < start < end < 2**48, 'Same-root ordered interval')
    mode, label = SEQUENCE[epoch - 1]
    middle = stamp(tq[24, 39])
    need(start < middle < end if mode else middle == 0, 'Mode-specific Q_READY clock')
    return dict(status='PASS_PROTOCOL_ONLY', epoch=epoch, mode=mode, input=label,
                instrumented_cycles=end-start, numerical_audit_required=True)
