"""Local-only SDK resident composition; does not compile or execute science."""
import argparse
import difflib
import hashlib
import json
from pathlib import Path
import re

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
BASE = ROOT / 'continuation_research_20260926/sdk_compensated_bridge_v1/candidate-v1'
SOLVER = ROOT / 'continuation_research_20260926/resident_integration_v1/candidate-v2/dense/source/kernel.csl'
BASE_SHA = 'b39b53aa8bfc5d5554ae3b8f6e8a60e800a7165513c34e8dbfb1cde993cb9c86'
SOLVER_SHA = '2122d693e49bcf56cebed6cbc757fe8780bd1b6e56587e6dd861b480bfbbcb4f'
DROP = ('input_bits', 'output_history_bits', 'row_history_bits', 'x_history_bits',
        'native_status_history', 'wrapper_status_history', 'body_status_history',
        'transpose_status_history', 'transpose_received_history', 'transpose_phase_history',
        'transpose_init_history', 'ready_history', 'done_history', 'time_history_words')
PILOT_EXPORTS = {'pilot_input_bits': ('u32', 6), 'pilot_status': ('u32', 24),
    'pilot_vectors': ('u32', 12), 'pilot_snapshots': ('u32', 12),
    'pilot_scalars': ('u32', 12), 'pilot_time': ('u16', 6)}


def need(ok, label):
    if not ok:
        raise ValueError(label)


def ident(raw):
    return {'bytes': len(raw), 'sha256': hashlib.sha256(raw).hexdigest()}


def once(code, old, new):
    need(code.count(old) == 1, 'Unique anchor: ' + old[:90])
    return code.replace(old, new, 1)


def function(code, name):
    start = code.index('fn ' + name + '(')
    stop = code.index('{', start) + 1
    depth = 1
    while depth:
        depth += (code[stop] == '{') - (code[stop] == '}')
        stop += 1
    return code[start:stop]


def replace_fn(code, name, new):
    return once(code, function(code, name), new)


def controller(solver):
    begin = solver.index('// QFP-BEGIN root simulator progress;')
    end = solver.index('\nvar input_ptr:', begin)
    code = solver[begin:end]
    # Keep checked scalar operations as explicit statements. This source change
    # requires fresh arithmetic qualification; compiler contraction is unproven.
    code = replace_fn(code, 'pilot_add', '''fn pilot_add(a: f32, b: f32) f32 {
    const value: f32 = a + b;
    return pilot_inspect(value);
}''')
    code = replace_fn(code, 'pilot_mul', '''fn pilot_mul(a: f32, b: f32) f32 {
    const value: f32 = a * b;
    return pilot_inspect(value);
}''')
    begin = code.index('const pilot_ad =')
    end = code.index('\nfn pilot_error()', begin)
    code = code[:begin] + code[end:]
    code = once(code, 'var pilot_snapshots = @zeros([12]u32); // first Hp[3], last q before checkpoint P2[3], last raw checkpoint Hq[3]',
        'var pilot_snapshots = @zeros([12]u32); // first Hp, last checkpoint q and Hq, first p')
    old = function(code, 'pilot_launch_h')
    new = once(old,
        'run_config[0] = pilot_status[3]; run_config[1] = mode; // Bind logical mode to H agreement; both modes use Neumaier.',
        'run_config[0] = pilot_status[3]; run_config[1] = 0; // Both logical purposes use verified parallel-Neumaier mode0.')
    new = new.replace('input_bits[j] =', 'row_input_bits[j] =')
    code = replace_fn(code, 'pilot_launch_h', new)
    old = function(code, 'pilot_h_done')
    tail = old[old.index('    pilot_status[4] += 1;'):]
    tail = tail.replace('if (input_bits[j] != expected)',
        'if (row_input_bits[j] != (if ((expected & 0x7fffffff) == 0) @as(u32, 0) else expected))')
    new = '''fn pilot_h_done() void {
    const current_epoch: u32 = pilot_status[3];
    const mode: u32 = pilot_status[22];
    if (active or pilot_armed or current_epoch == 0 or current_epoch > PILOT_MAX_H or
        run_config[0] != current_epoch or run_config[1] != 0 or mode > 1 or
        epoch_config[0] != current_epoch or epoch_config[1] != 0 or
        last_completed_epoch != current_epoch or total_completions != current_epoch or
        cumulative_errors[0] != 0 or bridge_lifecycle[0] != 1 or
        bridge_lifecycle[1] != current_epoch or bridge_lifecycle[2] != current_epoch or
        bridge_lifecycle[3] != 0 or bridge_status[6] != 1 or
        wrapper_phase != IDLE or wrapper_status[0] != 1 or wrapper_status[3] != 0 or
        native_status[18] != 1 or native_status[19] != 0 or native_status[22] != 8) { pilot_error(); }
''' + tail
    code = replace_fn(code, 'pilot_h_done', new)
    old = function(code, 'pilot_start')
    check_begin = old.index('    if (lifecycle[0] != 1')
    check_end = old.index('    // TSC was enabled', check_begin)
    new = old[:check_begin] + '''    if (bridge_lifecycle[0] != 1 or bridge_lifecycle[1] != 0 or
        bridge_lifecycle[2] != 0 or bridge_lifecycle[3] != 0 or
        last_completed_epoch != 0 or total_completions != 0 or cumulative_errors[0] != 0 or
        bridge_status[6] != 1 or wrapper_phase != IDLE or transpose_armed) { pilot_error(); }
''' + old[check_end:]
    new = once(new, 'pilot_status[23] = 27;', 'pilot_status[23] = 28;')
    new = once(new, 'qfp_root(1, 27);', 'qfp_root(1, 28);')
    code = replace_fn(code, 'pilot_start', new)
    changed = {'pilot_add', 'pilot_mul', 'pilot_launch_h', 'pilot_h_done', 'pilot_start'}
    unchanged = []
    for name in re.findall(r'\bfn (pilot_\w+)\(', code):
        if name not in changed:
            need(function(code, name) == function(solver, name), 'Unchanged solver math: ' + name)
            unchanged.append(name)
    return code, unchanged


def transform(base, solver):
    code = base.replace('// SDK bridge: two ordinary H calls in one continuous 40x25 session.',
        '// SDK parallel-Neumaier resident cold QEq, uncompiled ABI28 candidate.')
    code = once(code, '// SDK-BRIDGE-V1: immutable inputs, two ordinary epochs, explicit history.',
        '// Resident bridge: one cold setup, dynamic H epochs, final diagnostics.')
    code = once(code, 'var epoch_config = @zeros([2]u32); // internal epoch1..2, ordinary mode0 only',
        'var epoch_config = @zeros([2]u32); // internal epoch1..400, parallel-Neumaier mode0')
    for name in DROP:
        code = re.sub(r'^var ' + name + r' = .*\n', '', code, flags=re.M)
        code = re.sub(r'^var bridge_ptr_' + name + r': .*\n', '', code, flags=re.M)
        code = re.sub(r'^\s*@export_symbol\(bridge_ptr_' + name + r', "' + name + r'"\);\n', '', code, flags=re.M)
    code = replace_fn(code, 'bridge_begin_epoch', '''fn bridge_begin_epoch() void {
    bridge_stamp(3);
    for (@range(u16, 12)) |j| { wrapper_status[j] = 0; }
    for (@range(u16, 6)) |j| { time_words[j] = 0; }
    for (@range(u16, 3)) |j| {
        ready_result[j] = 0.0; done_result[j] = 0.0;
        t0[j] = 0; t1[j] = 0; tq[j] = 0;
        q_ready_result[j] = 0.0; q_ready_time_words[j] = 0;
        if ((row_input_bits[j] & 0x7fffffff) == 0) { row_input_bits[j] = 0; }
        bridge_status[20] += 1;
    }
    q_ready_clock_status[0] = 0;
    wrapper_status[1] = epoch_config[0];
    if (local_wrapper_errors() != 0) { record_wrapper_error(); }
    wrapper_phase = READY; wrapper_status[2] = wrapper_phase;
    bridge_agreement();
}''')
    code = replace_fn(code, 'bridge_capture_epoch', '')
    code = replace_fn(code, 'bridge_end_session', '')
    code = once(code, 'epoch_config[0] > 2 or', 'epoch_config[0] > 400 or')
    code = replace_fn(code, 'native_complete', '''fn native_complete() void {
    if (!active or wrapper_phase != BODY or body_status[1] != 1 or body_status[2] != 0) {
        record_wrapper_error(); return;
    }
    body_status[2] += 1; bridge_status[9] += 1; bridge_stamp(5);
    if (native_status[18] != 1 or native_status[19] != 0 or native_status[22] != 8 or
        transpose_armed or epoch_config[1] != 0) { record_wrapper_error(); }
    for (@range(u16, 3)) |j| {
        if (!bridge_regular(output_bits[j]) or output_bits[j] != @bitcast(u32, y_local_buf[j])) {
            record_wrapper_error();
        }
        bridge_status[10] += 1;
        if (q_ready_result[j] != 0.0 or q_ready_time_words[j] != 0) { record_wrapper_error(); }
    }
    if (q_ready_clock_status[0] != 0) { record_wrapper_error(); }
    for (@range(u16, 75)) |j| {
        if (q_column_bits[j] != BRIDGE_POISON) { record_wrapper_error(); }
    }
    finish_body();
}''')
    old = function(code, 'before_root_broadcast')
    new = once(old, '    if (!IS_ROOT or !active)', '''    if (pilot_armed) {
        if (!IS_ROOT) { pilot_error(); return; }
        if (pilot_phase == 101) {
            timestamp.get_timestamp(&bridge_clock);
            for (@range(u16, 3)) |j| { root_time[3 + j] = bridge_clock[j]; }
            bridge_status[13] += 1;
        }
        return;
    }
    if (!IS_ROOT or !active)''')
    start = new.index('        if (epoch_config[0] == 2) {')
    end = new.index('\n    } else { record_wrapper_error(); }', start)
    new = new[:start] + new[end:]
    code = replace_fn(code, 'before_root_broadcast', new)
    old = function(code, 'barrier_done')
    new = once(old, '    if (!active)', '    if (pilot_barrier_done()) { return; }\n    if (!active)')
    new = once(new, '        if (failed) { bridge_end_session(); return; }\n        bridge_begin_epoch(); return;',
        '        active = false; wrapper_phase = IDLE; wrapper_status[2] = IDLE;\n        pilot_start(); return;')
    new = once(new, 'bridge_stamp(4 + 3 * @as(u16, epoch_config[0] - 1));', 'bridge_stamp(4);')
    start = new.index('        bridge_capture_epoch();')
    end = new.index('\n    }\n    record_wrapper_error();', start)
    new = new[:start] + '''        bridge_lifecycle[1] = total_completions;
        bridge_lifecycle[2] = last_completed_epoch;
        bridge_status[4] = last_completed_epoch; bridge_status[5] = total_completions;
        bridge_status[15] = epoch_config[0]; bridge_status[16] = epoch_config[1];
        bridge_stamp(6); active = false;
        pilot_h_done(); return;''' + new[end:]
    code = replace_fn(code, 'barrier_done', new)
    code = replace_fn(code, 'start', '''fn start() void {
    if (active or pilot_armed or bridge_lifecycle[0] != 0 or pilot_status[0] != 0) {
        record_wrapper_error(); return;
    }
    bridge_lifecycle[0] = 1; bridge_status[0] = 1;
    bridge_status[14] = 28; bridge_status[23] = 1;
    active = true; epoch_config[0] = 1; epoch_config[1] = 0;
    run_config[0] = 1; run_config[1] = 0;
    timestamp.enable_tsc();
    wrapper_phase = BRIDGE_BOOT; wrapper_status[2] = wrapper_phase;
    bridge_agreement();
}''')
    pilot, unchanged = controller(solver)
    extra = '''
fn start_operator() void {
    if (active or pilot_armed or transpose_armed or bridge_status[6] != 1 or
        run_config[0] == 0 or run_config[0] > 400 or run_config[1] != 0 or
        run_config[0] != last_completed_epoch + 1 or total_completions != last_completed_epoch) {
        pilot_error(); pilot_finish(3); return;
    }
    epoch_config[0] = run_config[0]; epoch_config[1] = 0;
    active = true; bridge_begin_epoch();
}
'''
    pos = code.index('\nfn start() void')
    code = code[:pos] + '\n' + pilot + extra + code[pos:]
    need(code.count('sys_mod.unblock_cmd_stream()') == 1, 'One terminal host return')
    names = re.findall(r'\bfn (\w+)\(', code)
    need(len(names) == len(set(names)), 'Unique functions')
    for name in DROP:
        need(re.search(r'\b' + name + r'\b', code) is None, 'No obsolete history ' + name)
    for name in ('join_transpose_phase', 'begin_transpose_phase', 'external_completion',
                 'prepare_body', 'bridge_validate_static', 'native_q_ready'):
        need(function(code, name) == function(base, name), 'Retained live protocol ' + name)
    return code, unchanged


def write(path, raw):
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open('xb') as f:
        f.write(raw)


def build(output):
    output = Path(output).resolve()
    need(output.parent == HERE and not output.exists(), 'Fresh direct child namespace')
    base_raw = (BASE / 'manifest.json').read_bytes()
    solver_raw = SOLVER.read_bytes()
    need(ident(base_raw)['sha256'] == BASE_SHA, 'Pinned verified SDK source parent')
    need(ident(solver_raw)['sha256'] == SOLVER_SHA, 'Pinned complete strict controller')
    manifest = json.loads(base_raw)
    sources = {}
    for name, pin in manifest['sources'].items():
        raw = (BASE / 'source' / name).read_bytes()
        need(ident(raw) == pin, 'Parent source ' + name)
        sources[name] = raw
    kernel, unchanged = transform(sources['kernel.csl'].decode(), solver_raw.decode())
    layout = sources['layout.csl'].decode()
    for name in DROP:
        layout = re.sub(r'^\s*@export_name\("' + name + r'",.*\n', '', layout, flags=re.M)
    extra = ''.join('    @export_name("%s", [*]%s, true);\n' % (n, t[0]) for n, t in PILOT_EXPORTS.items())
    layout = once(layout, '    @export_name("start", fn()void);', extra + '    @export_name("start", fn()void);')
    out = dict(sources, **{'kernel.csl': kernel.encode(), 'layout.csl': layout.encode()})
    need([n for n in sources if sources[n] != out[n]] == ['kernel.csl', 'layout.csl'], 'Two file source delta')
    for name, raw in out.items():
        write(output / 'source' / name, raw)
    diff = ''.join(difflib.unified_diff(sources['kernel.csl'].decode().splitlines(True), kernel.splitlines(True),
        fromfile='verified-two-H/kernel.csl', tofile='resident-ABI28/kernel.csl'))
    write(output / 'kernel.diff', diff.encode())
    result = {'schema': 'sdk-resident-cold-qeq-compile-only-source-v1', 'arm': 'sdk',
        'status': 'UNCOMPILED_UNQUALIFIED_RESIDENT_SOURCE_ONLY',
        'parent_manifest': ident(base_raw), 'controller_source': ident(solver_raw),
        'sources': {n: ident(r) for n, r in out.items()},
        'compiler_params': manifest['compiler_params'],
        'native_module_identical_to_qualified_operator': True,
        'matrix_initializers_identical': True, 'recurrence_mathematics_unchanged': True,
        'arithmetic_implementation_changed': ['pilot_add', 'pilot_mul'],
        'unchanged_controller_functions': unchanged, 'abi': 28,
        'max_updates': 200, 'max_h': 400, 'checkpoint_period': 16,
        'online_tolerance': 5e-7, 'neutrality_tolerance': 2**-24,
        'initial_q': 'zero', 'host_inputs': 'chi and inverse diagonal only; no supplied solution',
        'operator': 'unchanged SDK parallel-Neumaier mode0 for both Hp and Hq',
        'clock': 'cold BOOT root hook through terminal solver consensus root hook',
        'per_h_diagnostics': 'live checks and cumulative counts; final epoch readback only',
        'requires': ['source review', 'complete all-PE link and initializer attribution',
            'changed scalar arithmetic qualification', 'fresh dynamic runtime and independent endpoint audit'],
        'compiled_fit': False, 'runtime_qualified': False, 'publication_claim': False}
    write(output / 'manifest.json', (json.dumps(result, indent=2, sort_keys=True) + '\n').encode())
    print(json.dumps({'status': result['status'], 'files': len(out), 'output': str(output),
        'manifest': ident((output / 'manifest.json').read_bytes())}, indent=2))


if __name__ == '__main__':
    p = argparse.ArgumentParser()
    p.add_argument('--output', required=True, type=Path)
    build(p.parse_args().output)
