# Fresh 50x30 L2 adaptation; preserved predecessor SHA256 92464fb5ffdde85b86b86df0ccc6caf8e1710b5323dd47b4d712da361c8fcf39.
"""Pure-Python capture protocol/timing audit. Never a numerical qualification.

Input arrays are owner-major [1500][extent] integer bit words. The host adapter
must explicitly convert its authenticated (y,x,word) transfer layout; do not
guess the SDK wire order here. No SDK, network, file mutation or science runs.
"""
from collections import OrderedDict
from numbers import Integral

WIDTH, HEIGHT, OWNERS = 50, 30, 1500
ROOT = 1499
EXTENTS = OrderedDict([
    ('pilot_input_bits', 4), ('pilot_status', 16), ('pilot_vectors', 8),
    ('pilot_sums', 24), ('pilot_scalars', 46), ('pilot_h_trace', 200),
    ('pilot_time', 171),
])
H_FIELDS = OrderedDict([
    ('run_config', 2), ('row_input_bits', 2), ('x_tx_buf', 2),
    ('y_local_buf', 2), ('output_bits', 2), ('native_status', 24),
    ('body_status', 4), ('wrapper_status', 12), ('time_words', 6),
    ('cumulative_errors', 1), ('precheck_result', 3), ('ready_result', 3),
    ('done_result', 3), ('transpose_status', 12), ('transpose_init_result', 3),
    ('transpose_phase_results', 9), ('transpose_received', 3),
    ('q_ready_result', 3), ('q_ready_time_words', 3), ('q_ready_clock_status', 1),
])
H_OFFSETS = {}
_offset = 0
for _name, _size in H_FIELDS.items():
    H_OFFSETS[_name] = (_offset, _offset + _size)
    _offset += _size
assert _offset == 100

STATUS_INDEX = dict(abi=0, active=1, phase=2, epoch=3, h_count=4, updates=5,
                    reason=6, local_errors=7, sum_mask=8, scalar_mask=9,
                    h_mask=10, qr_mask=11, poison1=12, poison2=13,
                    terminal_count=14, coarse_clock_mask=15)
SUM_MASK, SCALAR_MASK = (1 << 24) - 1, (1 << 22) - 1
COARSE_MASK = (1 << 9) - 1
ALLOWED_CLOCK_GUARD_MASK = COARSE_MASK | (31 << 16)
SUCCESS_CLOCK_GUARD_MASK = COARSE_MASK | (15 << 16)
POISON = 0xDEADBEEF


def require(ok, message):
    if not ok:
        raise ValueError(message)


def float_bits(value):
    """Encode constants for protocol fields; never numeric tolerance checking."""
    import struct
    return struct.unpack('<I', struct.pack('<f', value))[0]


def finite_bits(word):
    return (word & 0x7F800000) != 0x7F800000


def regular_bits(word):
    magnitude = word & 0x7FFFFFFF
    return finite_bits(word) and (magnitude == 0 or magnitude >= 0x00800000)


def clock48(words):
    require(len(words) == 3, 'timestamp: exactly three words')
    require(all(isinstance(v, Integral) and not isinstance(v, bool) and
                0 <= int(v) <= 65535 for v in words), 'timestamp: u16 words')
    return int(words[0]) | (int(words[1]) << 16) | (int(words[2]) << 32)


def normalize_capture(raw):
    require(set(raw) == set(EXTENTS), 'closed seven-symbol capture inventory')
    result = {}
    for name, width in EXTENTS.items():
        rows = raw[name].tolist() if hasattr(raw[name], 'tolist') else raw[name]
        require(len(rows) == OWNERS, name + ': owner-major 1500 rows')
        limit = 65535 if name == 'pilot_time' else 0xFFFFFFFF
        copied = []
        for owner, row in enumerate(rows):
            require(len(row) == width, name + ': extent owner ' + str(owner))
            require(all(isinstance(v, Integral) and not isinstance(v, bool) and
                        0 <= int(v) <= limit for v in row), name + ': integer bit words')
            copied.append([int(v) for v in row])
        result[name] = copied
    return result


def audit_source_abi(source, native_source):
    """Check selected textual ABI declarations only, not compile/runtime fit."""
    import re
    expected_arrays = {
        'pilot_input_bits': (4, 'u32'), 'pilot_status': (16, 'u32'),
        'pilot_vectors': (8, 'u32'), 'pilot_sums': (24, 'u32'),
        'pilot_scalars': (46, 'u32'), 'pilot_h_trace': (200, 'u32'),
        'pilot_time': (171, 'u16'), 'pilot_q': (2, 'f32'),
        'pilot_r': (2, 'f32'), 'pilot_p': (2, 'f32'),
        'pilot_z': (2, 'f32'), 'pilot_v': (2, 'f32'),
        'pilot_live': (16, 'f32'), 'pilot_aa': (1, 'f32'),
        'pilot_ab': (1, 'f32'), 'pilot_ac': (1, 'f32'), 'pilot_clock': (3, 'u16'),
    }
    found = re.findall(r'var\s+(pilot_\w+)\s*=\s*@zeros\(\[(\d+)\](u16|u32|f32)\)', source)
    require(len(found) == len(expected_arrays), 'source: closed explicit array declaration count')
    actual = {name: (int(size), kind) for name,size,kind in found}
    check_exact(actual, expected_arrays, 'source: exact explicit array declarations')
    require(re.search(r'const\s+PILOT_POISON:\s*u32\s*=\s*0xdeadbeef\s*;',source) is not None,
            'source: pilot poison')
    require(re.search(r'const\s+HQ_POISON:\s*u32\s*=\s*0xdeadbeef\s*;',native_source) is not None,
            'source: qualified native poison')
    match = re.search(r'fn pilot_h_done\(\) void \{(.*?)\n\}\n',source,re.S)
    require(match is not None, 'source: H capture function')
    calls = re.findall(r'pilot_capture_([uf])\(base,\s*(\d+),\s*&(\w+),\s*(\d+)\)',match.group(1))
    floats = {'x_tx_buf','y_local_buf','precheck_result','ready_result','done_result',
              'transpose_init_result','transpose_phase_results','q_ready_result'}
    expected_calls = [('f' if name in floats else 'u', str(H_OFFSETS[name][0]), name, str(size))
                      for name,size in H_FIELDS.items()]
    check_exact(calls, expected_calls, 'source: exact H capture offset/type/source/extent order')
    exports = re.findall(r'@export_symbol\(\w+,\s*"(pilot_\w+)"\)',source)
    check_exact(exports,list(EXTENTS),'source: exact seven-array export order')
    backing = sum(size*(2 if kind == 'u16' else 4) for size,kind in actual.values())
    require(backing == 1656, 'source: named raw backing sum')
    return dict(status='PASS_SELECTED_SOURCE_ABI_ONLY', raw_named_backing_bytes_per_pe=backing,
                h_capture_words_per_epoch=100, exported_symbols=list(EXTENTS),
                code_size_measured=False, compiled_fit_checked=False,
                runtime_executed=False, whole_source_semantics_proven=False)


def decode_h_slot(row, epoch):
    require(epoch in (1, 2), 'H epoch must be 1 or 2')
    require(len(row) == 200, 'H trace extent')
    offset = (epoch - 1) * 100
    return {name: row[offset + lo:offset + hi] for name, (lo, hi) in H_OFFSETS.items()}


def check_exact(actual, expected, label):
    require(actual == expected, label)


def audit_h_protocol(h_rows, epoch):
    """All 1500 fixed H records. Checks routing/counters; no Hp calculation."""
    require(len(h_rows) == OWNERS, 'H: complete owner inventory')
    slots = [decode_h_slot(row, epoch) for row in h_rows]
    row_vectors = [slot['row_input_bits'] for slot in slots]
    for owner, slot in enumerate(slots):
        x, y = owner % WIDTH, owner // WIDTH
        source = HEIGHT * x + y
        local = owner == source
        native = row_vectors[source]
        label = 'H' + str(epoch) + '/owner' + str(owner) + '/'
        check_exact(slot['run_config'], [epoch, 0], label + 'ordinary epoch')
        require(all(regular_bits(v) for v in slot['row_input_bits']), label + 'regular p')
        require(all(regular_bits(v) for v in slot['output_bits']), label + 'regular Hp')
        check_exact(slot['y_local_buf'], slot['output_bits'], label + 'Hp alias')
        check_exact(slot['x_tx_buf'], native, label + 'row-to-column input')
        expected_native = [0] * 24
        for index, value in ((0, epoch), (1, 1), (2, 1), (7, 1), (8, 1), (18, 1), (22, 8)):
            expected_native[index] = value
        check_exact(slot['native_status'], expected_native, label + 'native counters')
        check_exact(slot['body_status'], [1, 1, 1, 0], label + 'body counters')
        wrapper = [1, epoch, 2, 0, 0, 0, 1, 1, 1, 0, epoch, epoch]
        if owner == ROOT:
            wrapper[4] = wrapper[5] = 1
        check_exact(slot['wrapper_status'], wrapper, label + 'wrapper counters')
        check_exact(slot['cumulative_errors'], [0], label + 'H errors')
        check_exact(slot['precheck_result'], list(map(float_bits, (epoch, 0, 0))), label + 'precheck')
        common = list(map(float_bits, (OWNERS, OWNERS * epoch, 0)))
        for field in ('ready_result', 'done_result', 'transpose_init_result'):
            check_exact(slot[field], common, label + field)
        trans = [epoch, 0, 1, 3, int(not local), int(not local), int(local),
                 int(not local), 2, 2 * int(not local), 0, 1]
        check_exact(slot['transpose_status'], trans, label + 'transpose counters')
        check_exact(slot['transpose_phase_results'],
                    list(map(float_bits, (749, 749, 0, 749, 749, 0, 0, 0, 0))),
                    label + 'transpose phase receipts')
        received = [POISON] * 3 if local else [(epoch << 16) | (3 << 11) | source] + native
        check_exact(slot['transpose_received'], received, label + 'source packet')
        for field in ('q_ready_result', 'q_ready_time_words', 'q_ready_clock_status'):
            check_exact(slot[field], [0] * H_FIELDS[field], label + 'ordinary ' + field)
        if owner != ROOT:
            check_exact(slot['time_words'], [0] * 6, label + 'nonroot clock')
    clock_words = slots[ROOT]['time_words']
    begin, end = clock48(clock_words[:3]), clock48(clock_words[3:])
    require(0 < begin < end < 2 ** 48, 'H: positive ordered root interval')
    return dict(epoch=epoch, begin=begin, end=end, instrumented_cycles=end-begin,
                protocol_checked=True, numerical_checked=False,
                q_column_raw_words_retained=False)


def math_phase(slot):
    """Containing pair of coarse marker indices for each frozen SUM slot."""
    require(0 <= slot < 24, 'SUM slot range')
    if slot < 6: return 0, 1
    if slot < 8: return 1, 2
    if slot < 16: return 3, 4
    if slot < 18: return 4, 5
    return 6, 7


def audit_timing(time_rows, h_intervals):
    require(len(time_rows) == OWNERS, 'time: complete owner inventory')
    for owner, row in enumerate(time_rows):
        require(len(row) == 171, 'time: exact extent')
        if owner != ROOT:
            require(not any(row), 'time: all nonroot clock words zero')
    words = time_rows[ROOT]
    sums = [(clock48(words[6*k:6*k+3]), clock48(words[6*k+3:6*k+6])) for k in range(24)]
    coarse = [clock48(words[144+3*k:147+3*k]) for k in range(9)]
    require(0 < coarse[0] and all(a < b for a, b in zip(coarse, coarse[1:])),
            'time: nine strictly ordered nonzero coarse markers')
    previous_end = coarse[0]
    groups = [0] * 8
    for slot, (start, end) in enumerate(sums):
        lo, hi = math_phase(slot)
        require(coarse[lo] <= start < end <= coarse[hi], 'time: SUM containment slot ' + str(slot))
        require(previous_end <= start, 'time: SUM intervals must not overlap')
        previous_end = end
        groups[lo] += end-start
    require(len(h_intervals) == 2, 'time: two checked H intervals')
    for k, interval in enumerate(h_intervals):
        lo = 2 if k == 0 else 5
        require(interval['epoch'] == k + 1, 'time: H epoch order')
        require(coarse[lo] < interval['begin'] < interval['end'] < coarse[lo+1],
                'time: legacy H interval strictly nested in full H phase')
    parts = [b-a for a,b in zip(coarse, coarse[1:])]
    remainder = [part-used for part,used in zip(parts,groups)]
    require(all(v >= 0 for v in remainder), 'time: nonnegative non-SUM remainder')
    total = coarse[-1]-coarse[0]
    require(sum(parts) == total, 'time: adjacent additivity')
    return dict(status='PASS_ROOT_TIMING_ACCOUNTING_ONLY', total_cycles=total,
                setup_cycles=coarse[1]-coarse[0], update1_cycles=coarse[4]-coarse[1],
                update2_cycles=coarse[7]-coarse[4], terminal_cycles=coarse[8]-coarse[7],
                coarse_markers=coarse, adjacent_phase_cycles=parts,
                math_sum_cycles=sum(groups), math_sum_cycles_by_phase=groups,
                non_sum_remainder_by_phase=remainder,
                full_h_wrapper_cycles=[parts[2], parts[5]],
                legacy_h_cycles=[item['instrumented_cycles'] for item in h_intervals],
                pure_spmv_timing=False, pure_vector_timing=False,
                identical_iteration_samples=False)


def _status(raw):
    states = raw['pilot_status']
    root = states[ROOT]
    reason = root[6]
    require(reason in (0, 1, 2, 3, 4), 'status: known terminal reason')
    # A common terminal error may preserve different local masks or poison flags.
    # The success path separately requires all exact masks on every owner.
    common_fields = [0, 1, 2, 6, 14] if reason != 1 else [i for i in range(16) if i != 7]
    for owner, state in enumerate(states):
        require(state[0] == 1, 'status: ABI version 1')
        require(state[1] in (0, 1), 'status: active bit')
        for i in common_fields:
            require(state[i] == root[i], 'status: common state index ' + str(i))
        require(state[8] <= SUM_MASK and state[9] <= SCALAR_MASK, 'status: closed math masks')
        require((state[15] & ~ALLOWED_CLOCK_GUARD_MASK) == 0, 'status: closed clock/guard mask')
        require(state[10] <= 3 and state[11] <= 3, 'status: closed snapshot masks')
        require(state[10] in (0, 1, 3) and state[11] in (0, 1, 3), 'status: no skipped first commit')
        require(state[4] == state[10].bit_count(), 'status: H count matches committed slots')
        require(state[5] == state[11].bit_count(), 'status: update count matches committed slots')
        require(state[5] <= state[4], 'status: update cannot precede H')
        require(state[3] <= 2 and state[4] <= state[3], 'status: H epoch range')
        if owner != ROOT:
            require(not any(raw['pilot_time'][owner]), 'status: nonroot timing words zero')
    root_words = raw['pilot_time'][ROOT]
    marks = [clock48(root_words[144+3*k:147+3*k]) for k in range(9)]
    observed_mask = sum((1 << k) for k,v in enumerate(marks) if v != 0)
    require((root[15] & COARSE_MASK) == observed_mask, 'status: coarse clock mask matches actual nonzero markers')
    if reason != 0:
        require(root[1] == 0 and root[2] == 101 and root[14] == 1,
                'status: one drained inactive terminal disposition')
    return root, reason


def audit_capture(raw, expected_input_bits=None):
    """Return explicit qualified scope; early, malformed and complete differ.

    PASS here means protocol/timing only. It deliberately never certifies
    H arithmetic, reductions, div/sqrt, recurrence, binary identity or custody.
    """
    result = dict(status='FAIL_CAPTURE_PROTOCOL_OR_TIMING', complete_capture=False,
                  numerical_qualified=False, source_or_binary_authenticated=False,
                  full_solver_qualified=False, input_identity_checked=False)
    try:
        raw = normalize_capture(raw)
        root, reason = _status(raw)
        result['terminal_reason'] = reason
        result['completed_updates'] = root[5]
        if expected_input_bits is not None:
            expected = expected_input_bits.tolist() if hasattr(expected_input_bits, 'tolist') else expected_input_bits
            check_exact(raw['pilot_input_bits'], expected, 'input: pinned chi/B exact bits')
            result['input_identity_checked'] = True
        if reason != 1:
            result.update(status='UNQUALIFIED_EARLY_OR_PARTIAL_CAPTURE',
                          note='No complete-path inference from partial masks or an early/checkpoint/error reason.')
            return result
        require(root[3:6] == [2, 2, 2], 'complete: exactly two H epochs/calls/updates')
        require(root[8:14] == [SUM_MASK, SCALAR_MASK, 3, 3, 1, 1],
                'complete: exact commit masks and both poison checks')
        require(root[15] == SUCCESS_CLOCK_GUARD_MASK, 'complete: nine clocks and 3 ADD/1 MAX controls')
        require(not any(row[7] for row in raw['pilot_status']), 'complete: no local errors')
        for owner in range(OWNERS):
            require(all(regular_bits(v) for v in raw['pilot_input_bits'][owner]), 'complete: regular chi/B')
            require(all(v != 0 and not (v & 0x80000000) for v in raw['pilot_input_bits'][owner][2:]),
                    'complete: positive B')
            require(all(regular_bits(v) for v in raw['pilot_vectors'][owner]), 'complete: regular q/r')
            require(all(regular_bits(v) for v in raw['pilot_sums'][owner]), 'complete: regular local sums')
            require(all(regular_bits(v) for v in raw['pilot_scalars'][owner]), 'complete: regular scalar results')
            check_exact(raw['pilot_scalars'][owner], raw['pilot_scalars'][ROOT],
                        'complete: scalar result agreement owner ' + str(owner))
        h = [audit_h_protocol(raw['pilot_h_trace'], epoch) for epoch in (1, 2)]
        timing = audit_timing(raw['pilot_time'], h)
        result.update(status='PASS_COMPLETE_CAPTURE_PROTOCOL_TIMING_ONLY',
                      complete_capture=True, h_protocol=h, timing=timing,
                      scalar_accuracy_certified=False, global_reduction_checked=False,
                      recurrence_checked=False, hp_numerical_checked=False)
    except (ValueError, TypeError, KeyError, IndexError) as exc:
        result['error'] = str(exc)
    return result
