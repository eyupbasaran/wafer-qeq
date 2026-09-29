"""Additive source-only integration, requiring frozen paired component identity."""
import argparse
import difflib
import hashlib
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
PARENT = HERE.parent / 'paired_operator_v1/candidate-v1'
PARENT_SHA = 'cb0517298b9806fd74fda8a41fd2e1a902fee86f496f02f786981d299f98386c'


def identity(raw):
    return {'bytes': len(raw), 'sha256': hashlib.sha256(raw).hexdigest()}


def one(text, before, after):
    if text.count(before) != 1:
        raise ValueError('Single exact source anchor: ' + before)
    return text.replace(before, after)


def derive():
    raw = (PARENT / 'manifest.json').read_bytes()
    if identity(raw)['sha256'] != PARENT_SHA:
        raise ValueError('Frozen paired component')
    meta = json.loads(raw)
    sources = {p.relative_to(PARENT / 'source').as_posix(): p.read_bytes()
               for p in (PARENT / 'source').rglob('*') if p.is_file()}
    if {n: identity(b) for n, b in sources.items()} != meta['sources']:
        raise ValueError('Closed paired source inventory')
    original = sources['kernel.csl'].decode().replace('\r\n', '\n')
    kernel = one(original, 'fn start() void {', 'fn start_operator() void {')
    kernel = one(kernel, 'fn start_sum() void {', 'fn begin_guarded_sum() void {')
    kernel = one(kernel, 'fn error() void {',
                 'fn error() void {\n    if (aux_status[7] < 65535) { aux_status[7] += 1; }')
    kernel = one(kernel, 'fn before_root_broadcast() void {',
                 'fn before_root_broadcast() void {\n    if (aux_terminal_armed) { return; }')
    kernel = one(kernel, 'fn barrier_done() void {',
                 'fn barrier_done() void {\n    if (aux_terminal_armed) { aux_terminal_done(); return; }')
    kernel = one(kernel, 'sum_status[1] = 1; sum_active = false;\n        sys_mod.unblock_cmd_stream();',
                 'sum_status[1] = 1; sum_active = false;\n        aux_sum_done();')
    kernel = one(kernel, 'operator_lifecycle[2] != operator_lifecycle[1]) { error(); }\n        sys_mod.unblock_cmd_stream();',
                 'operator_lifecycle[2] != operator_lifecycle[1]) { error(); }\n        aux_h_done();')
    kernel = one(kernel, '    @export_symbol(start_sum);\n', '')
    fragment = (HERE / 'auxiliary.csl').read_text(encoding='utf-8')
    kernel = one(kernel, 'var values_ptr: [*]f32 = &csr_values;', fragment + '\n\nvar values_ptr: [*]f32 = &csr_values;')
    kernel = one(kernel, '// CHO105 paired operator ABI7 source preview. No auxiliary solver.',
                 '// CHO105 cold paired auxiliary solver ABI8 source preview; component ABI7 remains internal.')
    layout = sources['layout.csl'].decode().replace('\r\n', '\n')
    layout = one(layout, '    @export_name("start_sum", fn()void);\n', '')
    exports = [('aux_input_bits', 'u32'), ('aux_status', 'u32'), ('aux_vectors', 'u32'),
               ('aux_scalars', 'u32'), ('aux_phase_counts', 'u32'), ('aux_time', 'u16')]
    layout = one(layout, '    @export_name("start", fn()void);',
                 ''.join(f'    @export_name("{name}", [*]{dtype}, true);\n' for name, dtype in exports)
                 + '    @export_name("start", fn()void);')
    result = dict(sources, **{'kernel.csl': kernel.encode(), 'layout.csl': layout.encode()})
    return sources, result


def preview(output):
    old, new = derive()
    meta = {'schema': 'cho105-cold-paired-auxiliary-source-preview-v1',
            'status': 'SOURCE_ONLY_NOT_COMPILED_NOT_SOLVED', 'parent_manifest_sha256': PARENT_SHA,
            'sources': {n: identity(b) for n, b in new.items()},
            'changed_sources': ['kernel.csl', 'layout.csl'], 'unchanged_sources': 37,
            'source_only': True, 'native_execution': False, 'max_updates_per_RHS': 400,
            'max_correction_rounds': 8, 'max_H_traversals': 825, 'max_guarded_SUM_calls': 4096,
            'final_online_eta': 5e-7, 'final_neutrality': 2**-24, 'auxiliary_initial_eta': 1e-6,
            'fresh_rho_fraction': .01, 'entrypoints': ['start'], 'abi_version': 8,
            'generator_inputs': {n: identity((HERE / n).read_bytes()) for n in
                                 ('derive.py', 'auxiliary.csl', 'STATE_GRAPH.md')}}
    changes = []
    for name in meta['changed_sources']:
        changes.extend(difflib.unified_diff(old[name].decode().splitlines(True), new[name].decode().splitlines(True),
                                           fromfile='paired-component/' + name, tofile='auxiliary-preview/' + name))
    output.mkdir()
    for name in meta['changed_sources']:
        (output / name).write_bytes(new[name])
    (output / 'changes.diff').write_text(''.join(changes), encoding='utf-8', newline='\n')
    (output / 'manifest.json').write_text(json.dumps(meta, sort_keys=True, indent=2) + '\n', encoding='utf-8')
    print(json.dumps({'status': meta['status'], 'manifest': identity((output / 'manifest.json').read_bytes())}))


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--output', required=True, type=Path)
    preview(parser.parse_args().output)
