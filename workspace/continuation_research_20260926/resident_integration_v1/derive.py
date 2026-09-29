"""Uncompiled resident source composition; no SSH, compiler, SDK or solver run."""
import argparse
import difflib
import hashlib
import json
from pathlib import Path
import re

HERE = Path(__file__).resolve().parent
WINDOW = HERE.parent
ROOT = WINDOW.parent
PARENT = WINDOW / 'operator_source_v1/natural_arithmetic_preview_v1/candidate-v1'
SOLVER = ROOT / 'continuation_research_20260923/row_owned_1d_baseline_v1/strict_full_progress_source_v1/candidate-v1/source/kernel.csl'
SOLVER_SHA = 'e9cf7f2e6b7104b3036c8a712f63cd06435ab08c698c9cc9f41b4d97756ae63f'
PINS = {'dense': '4a88750646916e07756b5fc5cee586e79716b808fb0f21a849ff20730504abc1',
        'sparse': 'a79d5b76cf7522c59eb7943e49d2c600e97a00a7a06aa4fdf87c8af85d222ba0'}
PILOT_EXPORTS = {'pilot_input_bits': ['u32', 6], 'pilot_status': ['u32', 24],
    'pilot_vectors': ['u32', 12], 'pilot_snapshots': ['u32', 12],
    'pilot_scalars': ['u32', 12], 'pilot_time': ['u16', 6]}


def need(ok, label):
    if not bool(ok):
        raise ValueError(label)


def ident(raw):
    return dict(bytes=len(raw), sha256=hashlib.sha256(raw).hexdigest())


def function(source, name):
    start = source.index('fn ' + name + '(')
    cursor = source.index('{', start) + 1
    depth = 1
    while depth:
        depth += (source[cursor] == '{') - (source[cursor] == '}')
        cursor += 1
    return source[start:cursor]


def replace_fn(source, name, replacement):
    old = function(source, name)
    need(source.count(old) == 1, 'Unique function ' + name)
    return source.replace(old, replacement, 1)


def once(source, old, new):
    need(source.count(old) == 1, 'One exact anchor ' + old[:80])
    return source.replace(old, new, 1)


def controller(source):
    begin = source.index('// QFP-BEGIN root simulator progress;')
    end = source.index('// RESIDENT-PCG-MATH-FRAGMENT-END', begin)
    code = source[begin:end]
    code = once(code, 'var pilot_snapshots = @zeros([9]u32);', 'var pilot_snapshots = @zeros([12]u32);')
    old = function(code, 'pilot_launch_h')
    new = once(old,
        'run_config[0] = pilot_status[3]; run_config[1] = 0; // Physical transport remains mode0; logical Hp uses naive rows and Hq uses Neumaier rows.',
        'run_config[0] = pilot_status[3]; run_config[1] = mode; // Bind logical mode to H agreement; both modes use Neumaier.')
    new = once(new, '    qfp_root(2,',
        '    if (mode == 0 and pilot_status[3] == 1) {\n        for (@range(u16, 3)) |j| { pilot_snapshots[9 + j] = @bitcast(u32, pilot_p[j]); }\n    }\n    qfp_root(2,')
    code = replace_fn(code, 'pilot_launch_h', new)
    old = function(code, 'pilot_h_done')
    tail = old[old.index('    pilot_status[4] += 1;'):]
    new = '''fn pilot_h_done() void {
    const current_epoch: u32 = pilot_status[3];
    const mode: u32 = pilot_status[22];
    if (active or pilot_armed or current_epoch == 0 or current_epoch > PILOT_MAX_H or
        run_config[0] != current_epoch or run_config[1] != mode or mode > 1 or
        lifecycle[0] != 1 or lifecycle[1] != current_epoch or
        lifecycle[2] != current_epoch or lifecycle[3] != 0 or
        status[0] != 1 or status[1] != 1 or status[2] != 0 or status[3] != IDLE or
        status[4] != current_epoch or status[5] != mode or status[6] != 1 or status[7] != 1 or
        status[8] != 1 or status[9] != 3 or status[10] != csr_rowptr[3] or
        status[11] != 1 or status[14] != 3 or status[15] != 27 or status[38] != 1 or
        status[39] != 2 + 2 * current_epoch) { pilot_error(); }
''' + re.sub(r'\bepoch\b', 'current_epoch', tail)
    code = replace_fn(code, 'pilot_h_done', new)
    old = function(code, 'pilot_start')
    new = once(old,
        'for (@range(u16, 4)) |j| { if (operator_lifecycle[j] != 0) { pilot_error(); } }\n    for (@range(u16, 16)) |j| { if (status[j] != 0) { pilot_error(); } }',
        'if (lifecycle[0] != 1 or lifecycle[1] != 0 or lifecycle[2] != 0 or lifecycle[3] != 0 or\n        status[0] != 1 or status[2] != 0 or status[3] != IDLE or status[6] != 1 or\n        status[15] != 27 or status[39] != 2 or !transport_idle()) { pilot_error(); }')
    new = once(new, 'pilot_status[23] = 5;', 'pilot_status[23] = 27;')
    new = once(new, 'qfp_root(1, 5);', 'qfp_root(1, 27);')
    new = once(new, 'timestamp.enable_tsc();', '// TSC was enabled before the one cold setup.')
    new = once(new, 'for (@range(u16, 9)) |j| { pilot_snapshots[j] = PILOT_POISON; }',
        'for (@range(u16, 12)) |j| { pilot_snapshots[j] = PILOT_POISON; }')
    code = replace_fn(code, 'pilot_start', new)
    need('operator_lifecycle' not in code, 'No inherited obsolete lifecycle')
    changed = {'pilot_launch_h', 'pilot_h_done', 'pilot_start'}
    names = re.findall(r'\bfn (pilot_\w+)\(', code)
    for name in names:
        if name not in changed:
            need(function(code, name) == function(source, name), 'Unchanged recurrence/math ' + name)
    return code, sorted(set(names) - changed)


def transform(kernel, solver, bridge):
    prefix_end = kernel.index('fn before_root_broadcast()')
    reduce_begin = kernel.index('const reduce_mod = @import_module(', prefix_end)
    reduce_end = kernel.index('fn start() void', reduce_begin)
    exports = kernel[kernel.index('var input_ptr:', reduce_end):]
    core = kernel[:prefix_end]
    core = once(core, '// One cold setup and exactly two complete H applications. No solver claim.',
        '// Unqualified resident cold QEq: setup once, bounded dynamic H epochs, all-Neumaier.')
    core = once(core, 'var input_bits = @zeros([6]u32);', 'var input_bits = @zeros([3]u32);')
    core = once(core, 'var output_bits = @zeros([6]u32);', 'var output_bits = @zeros([3]u32);')
    for old, new in (('input_bits[3 * epoch + j]', 'input_bits[j]'),
        ('input_bits[3 * epoch + j - 3 * px]', 'input_bits[j - 3 * px]'),
        ('output_bits[3 * epoch + r]', 'output_bits[r]'),
        ('stamp(4 + 3 * epoch)', 'stamp(4)'), ('stamp(5 + 3 * epoch)', 'stamp(5)')):
        core = core.replace(old, new)
    need('3 * epoch' not in core, 'No fixed-two-vector indexing in dynamic operator')
    pilot, unchanged = controller(solver)
    new = core + '\n' + bridge + '\n' + kernel[reduce_begin:reduce_end] + '\n' + pilot + '\n' + exports
    names = re.findall(r'\bfn (\w+)\(', new)
    need(len(names) == len(set(names)), 'Unique functions across bridge/controller/transports')
    need(new.count('sys_mod.unblock_cmd_stream()') == 1, 'Only terminal solver consensus returns to host')
    need(new.count('validate_matrix(); transport_setup();') == 1, 'One cold setup site')
    need(function(new, 'complete_rows').replace('output_bits[r]', 'output_bits[3 * epoch + r]') ==
         function(kernel, 'complete_rows'), 'Unchanged Neumaier row arithmetic/counters')
    return new, unchanged


def write(path, raw):
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open('xb') as f:
        f.write(raw)


def build(output):
    output = Path(output).resolve()
    need(output.parent == HERE and not output.exists(), 'Fresh direct source output')
    solver_raw = SOLVER.read_bytes()
    need(ident(solver_raw)['sha256'] == SOLVER_SHA, 'Pinned strict P2 controller')
    bridge_raw = (HERE / 'bridge.csl').read_bytes()
    results = []
    for arm in ('dense', 'sparse'):
        base = PARENT / arm
        raw = (base / 'manifest.json').read_bytes()
        need(ident(raw)['sha256'] == PINS[arm], 'Pinned operator parent ' + arm)
        manifest = json.loads(raw)
        for name, pin in manifest['sources'].items():
            original = (base / 'source' / name).read_bytes()
            need(ident(original) == pin, 'Exact original source ' + name)
            candidate = original
            if name == 'kernel.csl':
                code, unchanged = transform(original.decode(), solver_raw.decode(), bridge_raw.decode())
                candidate = code.encode()
                diff = ''.join(difflib.unified_diff(original.decode().splitlines(True), code.splitlines(True),
                    fromfile='two_H/' + arm, tofile='resident/' + arm))
                write(output / arm / 'kernel.diff', diff.encode())
            elif name == 'layout.csl':
                extra = ''.join(' @export_name("%s", [*]%s, true);\n' % (n, v[0]) for n, v in PILOT_EXPORTS.items())
                candidate = once(original.decode(), ' @export_name("start", fn()void);', extra + ' @export_name("start", fn()void);').encode()
            write(output / arm / 'source' / name, candidate)
            manifest['sources'][name] = ident(candidate)
        manifest.update(schema='geometric-resident-qeq-source-v1', parent_manifest=ident(raw),
            controller_source=ident(solver_raw), bridge_source=ident(bridge_raw),
            arithmetic='Checked natural CSL Neumaier for all Hp and Hq; unchanged explicit-DSR P2 recurrence',
            operator_entries='dynamic, at most 400', cold_start=True, max_updates=200, checkpoint_period=16,
            online_tolerance=5e-7, neutrality_tolerance=2**-24,
            native_qualified=False, compiled_fit=False, runtime_contract_ready=False,
            unchanged_controller_functions=unchanged,
            clock_scope='root-before-initial-BOOT-broadcast through root-before-terminal-solver-consensus-broadcast',
            local_clocks='setup and last H only; not an all-H history')
        manifest['exports']['input_bits'] = ['u32', 3]
        manifest['exports']['output_bits'] = ['u32', 3]
        manifest['exports'].update(PILOT_EXPORTS)
        write(output / arm / 'manifest.json', (json.dumps(manifest, indent=2, sort_keys=True) + '\n').encode())
        results.append(dict(arm=arm, manifest=ident((output / arm / 'manifest.json').read_bytes())))
    result = dict(status='SOURCE_ONLY_RESIDENT_COMPOSITION_UNQUALIFIED', arms=results,
        native_execution=False, compiled=False, speedup_claimed=False,
        requires=['bridge protocol review/tests', 'fresh cold-input provenance', 'new runtime and endpoint audit',
                  'new complete-grid compile/initializer admission', 'actual runtime qualification'])
    write(output / 'result.json', (json.dumps(result, indent=2) + '\n').encode())
    print(json.dumps(result, indent=2))


if __name__ == '__main__':
    p = argparse.ArgumentParser()
    p.add_argument('--output', type=Path, required=True)
    build(p.parse_args().output)
