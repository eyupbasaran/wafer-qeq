"""Deterministic, no-clobber mechanical integration of preserved CSL sources.

Run only locally. Exact replacement counts and an input identity inventory make
the merge reviewable. The original source trees are never edited.
"""
import hashlib
import json
import re
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
BASE = ROOT / 'overnight_research_20260910/sdk_baseline_v1/source/benchmarks/spmv-hypersparse/src'
KAHAN = ROOT / 'continuation_research_20260911/native_kahan_hq_v2/source/benchmarks/spmv-hypersparse/src'
SCRATCH = ROOT / 'continuation_research_20260911/native_reduction_packing_v1/source/benchmarks/spmv-hypersparse/src'
GENERATED = HERE.parent / 'full3000_layout_v1/transport_codegen/generated-v1'
INPUTS = {}


def read(path):
    raw = path.read_bytes()
    INPUTS[str(path.relative_to(ROOT)).replace('\\', '/')] = dict(
        bytes=len(raw), sha256=hashlib.sha256(raw).hexdigest())
    return raw.decode('utf8').replace('\r\n', '\n')


def replace(text, old, new, count=1):
    assert text.count(old) == count, (old[:100], text.count(old), count)
    return text.replace(old, new)


def span(text, name):
    match = re.search(r'^(?:fn|task) ' + re.escape(name) + r'\b', text, re.M)
    assert match, name
    begin = text.index('{', match.start())
    # Mask comments, preserving offsets. CSL bodies used here have no string
    # braces. Assert balanced function extraction on every selected function.
    clean = re.sub(r'//[^\n]*', lambda m: ' ' * len(m[0]), text)
    depth = 1
    end = begin + 1
    while depth:
        depth += (clean[end] == '{') - (clean[end] == '}')
        end += 1
    return match.start(), begin, end


def function(text, name):
    a, _, b = span(text, name)
    return text[a:b]


def body(text, name):
    _, a, b = span(text, name)
    return text[a + 1:b - 1]


def swap_function(text, name, new):
    a, _, b = span(text, name)
    return text[:a] + new + text[b:]


def dispatch(text, kahan, name):
    a, start, end = span(text, name)
    return text[:start + 1] + '\n    if (h_mode == 1) {' + body(kahan, name) + '\n        return;\n    }' + text[start + 1:]


def block(text, start, end):
    a, b = text.index(start), text.index(end) + len(end)
    return text[a:b]


def native_module():
    ordinary = read(BASE / 'hypersparse_spmv/pe.csl')
    kahan = read(KAHAN / 'hypersparse_spmv/pe.csl')
    scratch = read(SCRATCH / 'hypersparse_spmv/pe.csl')
    p = replace(ordinary, 'param f_callback : fn ()void;', '''param f_callback : fn ()void;
param f_q_ready: fn ()void;
param q_column_bits: *[75]u32;
param output_bits: *[3]u32;
param native_status: *[24]u32;
var h_mode: u32 = 0; // 0 ordinary SDK association, 1 canonical Kahan
''')
    row_declarations = block(kahan, '// ROWSCRATCH_BEGIN declarations', '// ROWSCRATCH_END declarations')
    row_helpers = block(kahan, '// ROWSCRATCH_BEGIN helpers', '// ROWSCRATCH_END helpers')
    arithmetic = block(kahan, 'var arith_left =', '\nfn arithmetic_error() void {').rsplit('\nfn ', 1)[0]
    p += '\n' + row_declarations + '\n' + row_helpers + '\n' + arithmetic
    p += '\n' + function(kahan, 'sign_flip') + '\n'
    for name in ('tx_west_task', 'tx_east_task'):
        p = swap_function(p, name, function(scratch, name))
    # Dispatch before any original task state is touched. The ordinary bodies
    # otherwise remain byte-identical (including their association).
    kahan = replace(kahan, '(native_status.*)[3] != 255', '(native_status.*)[3] != 0x01ffffff', 2)
    kahan = replace(kahan, '@as(u32, 7 - prow_id)', '@as(u32, 24 - prow_id)')
    kahan = replace(kahan, '    for (@range(u16, 25)) |i| { (return_rx_bits.*)[i] = hq_packet[i]; }\n', '')
    kahan = replace(kahan, '    for (@range(u16, 49)) |i| { (carry_rx_bits.*)[i] = hq_packet[i]; }\n', '')
    for name in ('compute_north_fn', 'compute_south_fn', 'compute_done',
                 'compute_local_task', 'rx_east_task', 'rx_west_task',
                 'tx_west_task', 'tx_east_task', 'zero_out_flags_and_data'):
        p = dispatch(p, kahan, name)
    for direction, index in [('north', 7), ('south', 8)]:
        old = f'        is_tx_{direction}_reset_complete = true;'
        p = replace(p, old, old + f'\n        (native_status.*)[{index}] += 1;')
    p = replace(p, '        f_callback();', '''        if (h_mode != 0 or !is_tx_north_reset_complete or !is_tx_south_reset_complete or
            !is_rx_east_done or !is_rx_west_done or !is_tx_east_done or !is_tx_west_done or
            is_tx_east_active or is_tx_west_active or is_rx_east_active or is_rx_west_active) { hq_error(); }
        for (@range(u16, 3)) |i| {
            const bits: u32 = @bitcast(u32, (y_local_buf.*)[i]);
            (output_bits.*)[i] = bits;
            if (!hq_regular(bits)) { hq_error(); }
        }
        (native_status.*)[18] += 1;
        (native_status.*)[22] = HQ_DONE;
        f_callback();''')
    hq = block(kahan, '// ORDERED-HQ-BEGIN:', '// ORDERED-HQ-END')
    # Remove per-block prefix and packet histories from the resident operator.
    start = hq.index('    // Observe all24 row states,')
    end = hq.index('    if (pcol_id == 7)', start)
    hq = hq[:start] + hq[end:]
    hq = swap_function(hq, 'reset_hq', '''fn reset_hq(epoch: u32) void {
    for (@range(u16, 24)) |i| { (native_status.*)[i] = 0; }
    for (@range(u16, 75)) |i| { (q_column_bits.*)[i] = HQ_POISON; }
    for (@range(u16, 241)) |i| { hq_packet[i] = HQ_POISON; }
    for (@range(u16, 3)) |i| { (output_bits.*)[i] = HQ_POISON; }
    hq_epoch = epoch;
    hq_phase = HQ_RESET;
    hq_rx_armed = false;
    hq_tx_armed = false;
    (native_status.*)[0] = epoch;
    (native_status.*)[1] = 1;
}''')
    hq = replace(hq, '(kind << 12) | (@as(u32, prow_id) << 8) | @as(u32, sender_x)',
                 '(kind << 10) | (40 * @as(u32, prow_id) + @as(u32, sender_x))')
    for old, new in [('hq_packet49_dsd','hq_packet_east_dsd'), ('hq_packet25_dsd','hq_packet_west_dsd'),
                     ('[49]u32','[241]u32'), ('{49}','{241}'), ('.extent = 49', '.extent = 241'),
                     ('{25}','{121}'), ('.extent = 25', '.extent = 121'),
                     ('@range(u16, 48)', '@range(u16, 240)'), ('@range(u16, 25)', '@range(u16, 121)'),
                     ('hq_packet[25 + row]', 'hq_packet[121 + row]'), ('low > 21', 'low > 72'),
                     ('pcol_id == 7', 'pcol_id == 39'), ('pcol_id < 7', 'pcol_id < 39')]:
        assert old in hq, old
        hq = hq.replace(old, new)
    hq = hq.replace('tag, sum[24], correction[24]', 'tag, sum[120], correction[120]')
    hq = hq.replace('Across x=0..7', 'Across x=0..39')
    p += hq + '\n'
    p += '''
fn start_h(x: *[3]f32, y: *[3]f32, epoch: u32, mode: u32) void {
    if (mode > 1 or epoch == 0 or epoch > 65535 or
        (native_status.*)[0] != epoch or (native_status.*)[1] != 1 or
        (native_status.*)[2] != 0 or hq_phase != HQ_RESET) { hq_error(); return; }
    h_mode = mode;
    (native_status.*)[2] = 1;
    hq_phase = HQ_GATHER;
    (native_status.*)[22] = hq_phase;
    spmv(x, y);
}
'''
    assert not any(s in p for s in ('correction_north', 'directional_history', 'owner_arrivals', 'prefix_bits', 'carry_rx_bits', 'return_rx_bits'))
    return p


def kernel():
    k = read(KAHAN / 'kernel.csl')
    k = replace(k, 'param py: u16;', '''param py: u16;
param ownership;
const protocol = @import_module("protocol.csl", .{ .ownership = ownership });''')
    a, b = k.index('// Retained legacy buffers;'), k.index('// Ordered-Hq observations;')
    k = k[:a] + k[b:]
    for line in k.splitlines(keepends=True):
        if any(word in line for word in ('prefix_bits', 'carry_rx_bits', 'return_rx_bits',
                                         '.arithmetic_status', '.directional_history', '.owner_arrivals', '.owner_final_state')):
            k = replace(k, line, '')
    k = replace(k, 'var q_column_bits = @zeros([24]u32);', 'var q_column_bits = @zeros([75]u32);')
    k = replace(k, 'const P: u32 = 64;', 'const P: u32 = 1000;')
    k = replace(k, 'px == 7 and py == 7', 'px == 39 and py == 24')
    k = replace(k, 'var run_config = @zeros([1]u32); // consecutive epoch1..6; every call is ordered Hq',
                'var run_config = @zeros([2]u32); // epoch1..4, fixed modes 0,1,1,0')
    k = replace(k, 'const SELF_OWNER: u32 = @as(u32, px) + 8 * @as(u32, py);',
                'const SELF_OWNER: u32 = protocol.SELF_OWNER;')
    k = replace(k, 'const PEER_OWNER: u32 = @as(u32, py) + 8 * @as(u32, px);',
                'const PEER_OWNER: u32 = protocol.EXPECTED_SOURCE_OWNER;')
    k = replace(k, 'var transpose_phase_results = @zeros([6]f32);', 'var transpose_phase_results = @zeros([9]f32);')
    k = replace(k, 'run_config[0] > 6', 'run_config[0] > 4')
    k = replace(k, '    const nz: u16 = local_nnz[0];', '''    const expected_mode: u32 = if (run_config[0] == 2 or run_config[0] == 3) @as(u32, 1) else @as(u32, 0);
    if (run_config[1] != expected_mode) { bad += 1; }
    const nz: u16 = local_nnz[0];''')
    k = replace(k, 'y_rows_init_buf[r] >= 24', 'y_rows_init_buf[r] >= 120')
    k = replace(k, 'mat_col_idx_buf[k] >= 24', 'mat_col_idx_buf[k] >= 75')
    # Local errors remain latched, but only boolean contributions enter SUM.
    k = k.replace('@as(f32, cumulative_errors[0])', 'if (cumulative_errors[0] == 0) @as(f32, 0) else @as(f32, 1)')
    k = replace(k, 'native_status[3] != 255', 'native_status[3] != 0x01ffffff')
    k = replace(k, '    body_status[3] = @as(u32, 1);', '    body_status[3] = run_config[1];')
    k = replace(k, '    wrapper_status[9] = @as(u32, 1);', '    wrapper_status[9] = run_config[1];')
    k = replace(k, 'for (@range(u16, 6)) |j| { transpose_phase_results[j] = 0.0; }', 'for (@range(u16, 9)) |j| { transpose_phase_results[j] = 0.0; }')
    k = replace(k, '    transpose_status[1] = @as(u32, 1);', '    transpose_status[1] = run_config[1];')
    k = replace(k, 'if (transpose_phase == 1) {', 'if (transpose_phase == 2) {')
    k = replace(k, 'const diagonal: bool = px == py;', 'const diagonal: bool = ownership.local_copy;')
    k = replace(k, 'transpose_status[3] != 1', 'transpose_status[3] != 2')
    k = swap_function(k, 'begin_transpose_phase', '''fn begin_transpose_phase() void {
    phase_sends = 0;
    phase_receives = 0;
    transpose_role = @as(u32, protocol.role(transpose_phase));
    if (transpose_role == 0) { join_transpose_phase(); return; }
    wrapper_phase = TRANSPOSE_PAYLOAD;
    wrapper_status[2] = wrapper_phase;
    transpose_armed = true;
    if (transpose_role == 1) {
        transpose_tx[0] = protocol.local_tag(run_config[0], protocol.KIND_PERMUTATION);
        for (@range(u16, 3)) |j| { transpose_tx[j + 1] = row_input_bits[j]; }
        mp.send_message(protocol.partner_x(transpose_phase), protocol.partner_y(transpose_phase),
                        transpose_tx_ptr, 4, .{ .activate = MP_COMPLETE });
    } else {
        for (@range(u16, 4)) |j| { transpose_received[j] = RX_POISON; }
        mp.recv_message(transpose_received_ptr, .{ .activate = MP_COMPLETE });
    }
}''')
    k = replace(k, 'transpose_phase > 1', 'transpose_phase > 2')
    k = replace(k, '''    if (transpose_status[9] != @as(u32, transpose_phase) + 1) {
        record_transpose_error();
    }''', '''    var expected_callbacks: u32 = 0;
    for (@range(u16, 3)) |phase| {
        if (phase <= transpose_phase and protocol.role(phase) != 0) { expected_callbacks += 1; }
    }
    if (transpose_status[9] != expected_callbacks) { record_transpose_error(); }''')
    k = replace(k, '((run_config[0] << 16) | PEER_OWNER)', 'protocol.expected_permutation_tag(run_config[0])')
    k = replace(k, '        if (@as(u32, 1) == 0) { finish_body(); return; }\n', '')
    k = replace(k, 'if (px == py) {', 'if (ownership.local_copy) {')
    k = replace(k, '        const failed: bool = collective[0] != 28.0 or collective[1] != 28.0 or collective[2] != 0.0;',
                '        const expected: f32 = if (transpose_phase < 2) @as(f32, 496) else @as(f32, 4);\n        const failed: bool = collective[0] != expected or collective[1] != expected or collective[2] != 0.0;')
    k = replace(k, 'if (transpose_phase == 0) {', 'if (transpose_phase < 2) {')
    k = replace(k, '            transpose_phase = 1;', '            transpose_phase += 1;')
    k = replace(k, 'spmv_mod.start_gather(&x_tx_buf, &y_local_buf, run_config[0]);', 'spmv_mod.start_h(&x_tx_buf, &y_local_buf, run_config[0], run_config[1]);')
    k = replace(k, 'body_status[3] != @as(u32, 1)', 'body_status[3] != run_config[1]')
    k = replace(k, 'q_ready_clock_status[0] != 1) { record_wrapper_error(); }', 'q_ready_clock_status[0] != run_config[1]) { record_wrapper_error(); }')
    k = replace(k, 'nrows == 192 and ncols == 192 and px < 8 and py < 8', 'nrows == 3000 and ncols == 3000 and px < 40 and py < 25')
    k = replace(k, 'max_local_nnz == 200 and max_local_nnz_cols == 24 and max_local_nnz_rows == 24',
                'max_local_nnz == 2165 and max_local_nnz_cols == 75 and max_local_nnz_rows == 120')
    k = replace(k, 'y_pad_start_row_idx == 24', 'y_pad_start_row_idx == 120')
    # Fixed per-call expected mode makes a local disagreement reach common
    # PRECHECK/READY failure before MP traffic, including a lower invalid mode.
    k = k.replace('@as(f32, @as(u32, 1) + 2 * @as(u32, 0))', '@as(f32, run_config[1])')
    k = k.replace('original stationary 8x8 mapping', 'fixed 40x25 mapping')
    return k


def outputs():
    layout = read(KAHAN / 'layout.csl')
    layout = replace(layout, 'layout {', 'const owners = @import_module("ownership_layout.csl");\n\nlayout {')
    layout = replace(layout, 'prows == 8 and pcols == 8', 'prows == 25 and pcols == 40')
    layout = replace(layout, '                .py = prow_id,', '                .py = prow_id,\n                .ownership = owners.get_params(pcol_id, prow_id),')
    for line in layout.splitlines(keepends=True):
        if any(s in line for s in ('"prefix_bits"', '"carry_rx_bits"', '"return_rx_bits"')):
            layout = replace(layout, line, '')
    files = {'kernel.csl': kernel(), 'layout.csl': layout,
             'hypersparse_spmv/pe.csl': native_module()}
    for relative in ('hypersparse_spmv/layout.csl', 'third_party/cerebras_allreduce/layout.csl', 'third_party/cerebras_allreduce/pe.csl'):
        files[relative] = read(KAHAN / relative)
    for relative in ('ownership_layout.csl', 'protocol.csl'):
        files[relative] = read(GENERATED / relative)
    return files


def main():
    files = outputs()
    # All transformations finish before the first output is created.
    target = HERE / 'source-v1'
    target.mkdir(exist_ok=False)
    records = {}
    for name, text in files.items():
        path = target / name
        path.parent.mkdir(parents=True, exist_ok=True)
        data = text.encode('utf8')
        with path.open('xb') as f:
            f.write(data)
        records[name] = dict(bytes=len(data), sha256=hashlib.sha256(data).hexdigest())
    with (target / 'source-manifest.json').open('x') as f:
        json.dump(dict(status='GENERATED_UNCOMPILED', inputs=INPUTS, outputs=records), f, indent=2)
    print(json.dumps(records, indent=2))


if __name__ == '__main__':
    main()
