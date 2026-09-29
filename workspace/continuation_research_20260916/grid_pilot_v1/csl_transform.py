"""Pure, pinned-source CSL geometry transform. Does not compile, write, or run.

This is a new source/schema version, not qualification of any generated program.
Only the allowlisted 3000-row geometries are supported. Layout, ownership/tag
protocol, matrix packing, linked ABI and numerical replay are the caller's work.
"""
from __future__ import annotations

import hashlib
import re

KERNEL_SHA256 = 'b048ee0a6b15eaf7e29b1f08919945f9de84ecf60618ea6cd2194ce7bdb7f1b7'
NATIVE_SHA256 = '7a2eff335842d9017520eddd8d07a03af89300cbb5754f5435fe700b3b042e58'
ALLOWED = {(40, 25, 3), (50, 30, 2), (100, 30, 1)}
BEGIN = '// RESIDENT-PCG-MATH-FRAGMENT-BEGIN\n'
END = '// RESIDENT-PCG-MATH-FRAGMENT-END'


def require(ok, message):
    if not ok:
        raise ValueError(message)


def sha(data):
    return hashlib.sha256(data).hexdigest()


def h_fields(local_size):
    """Ordered (field, capture type, extent) with no removed diagnostics."""
    return [('run_config', 'u', 2), ('row_input_bits', 'u', local_size),
            ('x_tx_buf', 'f', local_size), ('y_local_buf', 'f', local_size),
            ('output_bits', 'u', local_size), ('native_status', 'u', 24),
            ('body_status', 'u', 4), ('wrapper_status', 'u', 12),
            ('time_words', 'u', 6), ('cumulative_errors', 'u', 1),
            ('precheck_result', 'f', 3), ('ready_result', 'f', 3),
            ('done_result', 'f', 3), ('transpose_status', 'u', 12),
            ('transpose_init_result', 'f', 3), ('transpose_phase_results', 'f', 9),
            ('transpose_received', 'u', local_size + 1), ('q_ready_result', 'f', 3),
            ('q_ready_time_words', 'u', 3), ('q_ready_clock_status', 'u', 1)]


def h_schema(local_size):
    offset, result = 0, {}
    for name, kind, extent in h_fields(local_size):
        result[name] = dict(offset=offset, extent=extent, capture_type=kind)
        offset += extent
    require(offset == 90 + 5 * local_size, 'H trace semantic size')
    return result, offset


def capture_block(local_size):
    schema, _ = h_schema(local_size)
    return ''.join(f'    pilot_capture_{kind}(base, {schema[name]["offset"]}, &{name}, {extent});\n'
                   for name, kind, extent in h_fields(local_size))


class Editor:
    def __init__(self, text, label):
        self.text, self.label, self.changes = text, label, []

    def replace(self, old, new, count=1, label=None):
        require(self.text.count(old) == count, f'{self.label}: anchor {label or old!r}; expected {count}')
        if old == new:
            return
        # Store occurrence positions, permitting exact reversal even when the
        # replacement text also occurs elsewhere in the resulting source.
        offsets = [m.start() for m in re.finditer(re.escape(old), self.text)]
        self.text = self.text.replace(old, new)
        self.changes.append(dict(label=label or old, old=old, new=new, offsets=offsets))

    def function(self, name, pairs):
        pattern = r'(?m)^(?:noinline )?fn ' + re.escape(name) + r'\('
        hits = list(re.finditer(pattern, self.text))
        require(len(hits) == 1, f'Unique function {name}')
        start = hits[0].start()
        after = re.search(r'(?m)^(?:(?:noinline )?fn |comptime \{)', self.text[hits[0].end():])
        stop = len(self.text) if after is None else hits[0].end() + after.start()
        old = self.text[start:stop]
        inner = Editor(old, name)
        for a, b, count in pairs:
            inner.replace(a, b, count)
        self.replace(old, inner.text, label='function ' + name)


def reverse_changes(text, changes):
    """Exact positional inverse; rejects mutated candidate or mutation ledger."""
    for change in reversed(changes):
        old, new, offsets = change['old'], change['new'], change['offsets']
        for i in reversed(range(len(offsets))):
            offset = offsets[i] + i * (len(new) - len(old))
            require(text[offset:offset + len(new)] == new, 'Reverse anchor mismatch')
            text = text[:offset] + old + text[offset + len(new):]
    return text


def transform_sources(kernel: bytes, native: bytes, *, width: int, height: int,
                      local_size: int, max_local_nnz: int,
                      phase_counts: tuple[int, int, int]):
    require(type(kernel) is bytes and type(native) is bytes, 'Exact source bytes required')
    require(sha(kernel) == KERNEL_SHA256, 'Pinned ordinary kernel')
    require(sha(native) == NATIVE_SHA256, 'Pinned ordinary native')
    require(all(type(v) is int for v in (width, height, local_size, max_local_nnz)), 'Integer geometry')
    require((width, height, local_size) in ALLOWED, 'Geometry allowlist')
    require(width * height * local_size == 3000 and height <= 32, 'Exact 3000-row geometry and mask')
    require(0 < max_local_nnz < 65536, 'Representable nonzero capacity')
    require(type(phase_counts) is tuple and len(phase_counts) == 3 and
            all(type(v) is int and 0 <= v <= width * height for v in phase_counts), 'Phase count triple')
    owners = width * height
    fixed = sum(1 for owner in range(owners) if owner == height * (owner % width) + owner // width)
    require(sum(phase_counts) == owners - fixed, 'One send per nonlocal owner')
    if (width, height, local_size) == (40, 25, 3):
        require(max_local_nnz == 1380 and phase_counts == (496, 496, 4), 'Exact base parameters')
    cols, rows, packet = 3000 // width, 3000 // height, local_size + 1
    owner_bits = (owners - 1).bit_length()
    mask = f'0x{(1 << height) - 1:08x}'
    schema, record_words = h_schema(local_size)
    k = Editor(kernel.decode('utf8'), 'kernel')
    n = Editor(native.decode('utf8'), 'native')
    L = local_size
    # Scalar state, collectives, clocks and statuses retain their own extents.
    for old, new in [
        ('fixed 40x25 mapping', f'fixed {width}x{height} mapping'),
        ('var q_column_bits = @zeros([75]u32);', f'var q_column_bits = @zeros([{cols}]u32);'),
        ('var output_bits = @zeros([3]u32);', f'var output_bits = @zeros([{L}]u32);'),
        ('const P: u32 = 1000;', f'const P: u32 = {owners};'),
        ('const IS_ROOT: bool = px == 39 and py == 24;', f'const IS_ROOT: bool = px == {width-1} and py == {height-1};'),
        ('var row_input_bits = @zeros([3]u32);', f'var row_input_bits = @zeros([{L}]u32);'),
        ('var transpose_received = @zeros([4]u32);', f'var transpose_received = @zeros([{packet}]u32);'),
        ('var transpose_tx = @zeros([4]u32);', f'var transpose_tx = @zeros([{packet}]u32);'),
        ('y_rows_init_buf[r] >= 120', f'y_rows_init_buf[r] >= {rows}'),
        ('mat_col_idx_buf[k] >= 75', f'mat_col_idx_buf[k] >= {cols}'),
        ('0x01ffffff', mask),
        ('transpose_status[8] != 3', f'transpose_status[8] != {L}'),
        ('transpose_status[8] += 3', f'transpose_status[8] += {L}'),
        ('transpose_status[8] = 3', f'transpose_status[8] = {L}'),
        ('transpose_tx_ptr, 4,', f'transpose_tx_ptr, {packet},'),
        ('for (@range(u16, 3)) |j| { x_tx_buf[j] = @bitcast(f32, row_input_bits[j]); }',
         f'for (@range(u16, {L})) |j| {{ x_tx_buf[j] = @bitcast(f32, row_input_bits[j]); }}'),
        ('var pilot_input_bits = @zeros([6]u32); // immutable chi[3], B[3]; w == B',
         f'var pilot_input_bits = @zeros([{2*L}]u32); // immutable chi[{L}], B[{L}]; w == B'),
        ('var pilot_vectors = @zeros([12]u32);', f'var pilot_vectors = @zeros([{4*L}]u32);'),
        ('var pilot_h_trace = @zeros([210]u32); // two complete 105-word H records',
         f'var pilot_h_trace = @zeros([{2*record_words}]u32); // two complete {record_words}-word H records'),
        ('const base: u16 = @as(u16, epoch - 1) * 105;', f'const base: u16 = @as(u16, epoch - 1) * {record_words};'),
        ('collective[1] != 1000.0', f'collective[1] != {owners}.0'),
        ('const base: u16 = if (s == 12) @as(u16, 0) else @as(u16, 6);',
         f'const base: u16 = if (s == 12) @as(u16, 0) else @as(u16, {2*L});'),
        ('pilot_vectors[base + 3 + j]', f'pilot_vectors[base + {L} + j]'),
        ('for (@range(u16, 12)) |j| { pilot_vectors[j] = PILOT_POISON; }',
         f'for (@range(u16, {4*L})) |j| {{ pilot_vectors[j] = PILOT_POISON; }}'),
        ('for (@range(u16, 210)) |j| { pilot_h_trace[j] = PILOT_POISON; }',
         f'for (@range(u16, {2*record_words})) |j| {{ pilot_h_trace[j] = PILOT_POISON; }}'),
        ('@comptime_assert(nrows == 3000 and ncols == 3000 and px < 40 and py < 25);',
         f'@comptime_assert(nrows == 3000 and ncols == 3000 and px < {width} and py < {height});'),
        ('@comptime_assert(local_vec_sz == 3 and local_out_vec_sz == 3);',
         f'@comptime_assert(local_vec_sz == {L} and local_out_vec_sz == {L});'),
        ('@comptime_assert(max_local_nnz == 1380 and max_local_nnz_cols == 75 and max_local_nnz_rows == 120);',
         f'@comptime_assert(max_local_nnz == {max_local_nnz} and max_local_nnz_cols == {cols} and max_local_nnz_rows == {rows});'),
        ('@comptime_assert(y_pad_start_row_idx == 120);', f'@comptime_assert(y_pad_start_row_idx == {rows});'),
    ]:
        k.replace(old, new)
    for name in ('q', 'r', 'p', 'z', 'v'):
        k.replace(f'var pilot_{name} = @zeros([3]f32);', f'var pilot_{name} = @zeros([{L}]f32);')
    k.replace('pilot_input_bits[3 + j]', f'pilot_input_bits[{L} + j]', 4)
    k.replace(capture_block(3), capture_block(L), label='all semantic H captures')
    k.replace('for (@range(u16, 75)) |j| { if (q_column_bits[j] != PILOT_POISON)',
              f'for (@range(u16, {cols})) |j| {{ if (q_column_bits[j] != PILOT_POISON)')
    phase_anchor = 'const expected: f32 = if (transpose_phase < 2) @as(f32, 496) else @as(f32, 4);'
    phase_new = (phase_anchor if phase_counts == (496, 496, 4) else
                 f'const expected: f32 = if (transpose_phase == 0) @as(f32, {phase_counts[0]}) '
                 f'else if (transpose_phase == 1) @as(f32, {phase_counts[1]}) else @as(f32, {phase_counts[2]});')
    k.replace(phase_anchor, phase_new)
    vector_functions = {'local_wrapper_errors': 1, 'begin_transpose_phase': 1,
                        'external_completion': 2, 'pilot_project': 1,
                        'pilot_b_times_r': 1, 'pilot_precondition': 1,
                        'pilot_launch_h': 1, 'pilot_h_done': 1,
                        'pilot_barrier_done': 7, 'pilot_start': 1}
    for function, count in vector_functions.items():
        k.function(function, [('for (@range(u16, 3)) |j|', f'for (@range(u16, {L})) |j|', count)])
    # This old loop combines a status triplet and a vector: split it for L!=3.
    reset_old = ('    for (@range(u16, 3)) |j| {\n'
                 '        transpose_init_result[j] = 0.0;\n'
                 '        x_tx_buf[j] = -12345.25;\n    }')
    reset_new = reset_old if L == 3 else (
        '    for (@range(u16, 3)) |j| { transpose_init_result[j] = 0.0; }\n'
        f'    for (@range(u16, {L})) |j| {{ x_tx_buf[j] = -12345.25; }}')
    k.replace(reset_old, reset_new)
    k.function('prepare_body', [('for (@range(u16, 4)) |j| {\n        transpose_received',
                                f'for (@range(u16, {packet})) |j| {{\n        transpose_received', 1)])
    k.function('begin_transpose_phase', [('for (@range(u16, 4)) |j| { transpose_received',
                                         f'for (@range(u16, {packet})) |j| {{ transpose_received', 1)])
    if L != 3:
        sum_old = 'fn pilot_sum(a: [*]f32) f32 { return pilot_add(pilot_add(a[0], a[1]), a[2]); }'
        sum_value = 'pilot_add(a[0], a[1])' if L == 2 else 'pilot_inspect(a[0])'
        k.replace(sum_old, f'fn pilot_sum(a: [*]f32) f32 {{ return {sum_value}; }}')
        dot_old = ('fn pilot_dot(a: [*]f32, b: [*]f32) f32 {\n'
                   '    const x: f32 = pilot_mul(a[0], b[0]);\n'
                   '    const y: f32 = pilot_mul(a[1], b[1]);\n'
                   '    const z: f32 = pilot_mul(a[2], b[2]);\n'
                   '    return pilot_add(pilot_add(x, y), z);\n}')
        dot_new = ('fn pilot_dot(a: [*]f32, b: [*]f32) f32 {\n'
                   '    const x: f32 = pilot_mul(a[0], b[0]);\n' +
                   ('    const y: f32 = pilot_mul(a[1], b[1]);\n    return pilot_add(x, y);\n}'
                    if L == 2 else '    return x;\n}'))
        k.replace(dot_old, dot_new)
    # Native ordinary-path completion and retained, unsupported HQ declarations.
    for old, new, count in [
        ('param q_column_bits: *[75]u32;', f'param q_column_bits: *[{cols}]u32;', 1),
        ('param output_bits: *[3]u32;', f'param output_bits: *[{L}]u32;', 1),
        ('0x01ffffff', mask, 2),
        ('@as(u32, 24 - prow_id)', f'@as(u32, {height-1} - prow_id)', 1),
        ('var hq_packet = @zeros([241]u32); // tag, sum[120], correction[120]',
         f'var hq_packet = @zeros([{2*rows+1}]u32); // tag, sum[{rows}], correction[{rows}]', 1),
        ('|i|{241} -> hq_packet[i]', f'|i|{{{2*rows+1}}} -> hq_packet[i]', 1),
        ('|i|{121} -> hq_packet[i]', f'|i|{{{rows+1}}} -> hq_packet[i]', 1),
        ('.extent = 241,', f'.extent = {2*rows+1},', 2),
        ('.extent = 121,', f'.extent = {rows+1},', 2),
        ('(kind << 10) | (40 * @as(u32, prow_id)', f'(kind << {owner_bits}) | ({width} * @as(u32, prow_id)', 1),
        ('for (@range(u16, 75)) |i| { (q_column_bits.*)[i]', f'for (@range(u16, {cols})) |i| {{ (q_column_bits.*)[i]', 1),
        ('for (@range(u16, 241)) |i| { hq_packet[i]', f'for (@range(u16, {2*rows+1})) |i| {{ hq_packet[i]', 1),
        ('low > 72 or low % 3 != 0', f'low > {cols-L} or low % {L} != 0', 1),
        ('@as(u32, low / 3)', f'@as(u32, low / {L})', 1),
        ('for (@range(u16, 240)) |i| { hq_packet[i + 1]', f'for (@range(u16, {2*rows})) |i| {{ hq_packet[i + 1]', 1),
        ('Across x=0..39', f'Across x=0..{width-1}', 1),
        ('hq_packet[121 + row]', f'hq_packet[{rows+1} + row]', 2),
        ('pcol_id == 39', f'pcol_id == {width-1}', 1),
        ('pcol_id < 39', f'pcol_id < {width-1}', 2),
        ('for (@range(u16, 121)) |i| { hq_packet[i]', f'for (@range(u16, {rows+1})) |i| {{ hq_packet[i]', 1),
        ('hq_packet[1 + 3 * pcol_id + i]', f'hq_packet[1 + {L} * pcol_id + i]', 1),
        ('(native_status.*)[16] != 3', f'(native_status.*)[16] != {L}', 1),
        ('fn start_h(x: *[3]f32, y: *[3]f32, epoch:', f'fn start_h(x: *[{L}]f32, y: *[{L}]f32, epoch:', 1),
    ]:
        n.replace(old, new, count)
    for function in ('post_processing', 'reset_hq', 'gather_chunk', 'commit_and_return'):
        n.function(function, [('for (@range(u16, 3)) |i|', f'for (@range(u16, {L})) |i|', 1)])
    require('const h_mode: u32 = 0;' in n.text and 'if (mode != 0 or epoch == 0' in n.text,
            'Ordinary-only constant and mode rejection retained')
    require('if (run_config[1] != 0)' in k.text, 'Wrapper ordinary rejection retained')
    require(reverse_changes(k.text, k.changes).encode() == kernel, 'Kernel exact reversal')
    require(reverse_changes(n.text, n.changes).encode() == native, 'Native exact reversal')
    fragment = k.text.split(BEGIN, 1)[1].split(END, 1)[0]
    result = dict(kernel=k.text.encode(), native=n.text.encode(), fragment=fragment.encode(),
                schema=dict(width=width, height=height, owners=owners, local_size=L,
                            n=3000, max_local_nnz=max_local_nnz, column_values=cols,
                            rows_per_block=rows, owner_bits=owner_bits, kind_bits=16-owner_bits,
                            gather_seen_mask=(1 << height)-1, transpose_packet_words=packet,
                            transpose_phase_counts=list(phase_counts), h_record_words=record_words,
                            h_trace_words=2*record_words, h_fields=schema,
                            pilot_input_words=2*L, pilot_vector_words=4*L),
                audit=dict(status='SOURCE_TRANSFORM_ONLY', kernel_sha256=sha(k.text.encode()),
                           native_sha256=sha(n.text.encode()), exact_reversal=True,
                           kernel_changes=k.changes, native_changes=n.changes,
                           base_kernel_sha256=KERNEL_SHA256, base_native_sha256=NATIVE_SHA256,
                           compiled=False, runtime_qualified=False, numerical_qualified=False,
                           layout_protocol_abi_replay_updates_required=True))
    result['manifest'] = dict(schema=result['schema'], audit=result['audit'])
    return result
