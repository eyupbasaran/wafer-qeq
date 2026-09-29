"""Local source preview only: true paired H and guarded two-value SUM, no PCG."""
import argparse
import difflib
import hashlib
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
PARENT = HERE.parent / 'source_tools/candidate-abi5-v1'
PARENT_SHA = '1f46c4313f36c60d36b6511b1263dc9adac4cb674f39b2c5bf644aefc61878bb'
KERNEL_SHA = '2fab6e9ca05d74251b2dd4c788b98ed44b3b4fdaf080923a363cbcc3610ffc0e'
BEGIN = '// EXACT-COPY-GATHER-PROTOTYPE-BEGIN'
END = '// EXACT-COPY-GATHER-PROTOTYPE-END'


def identity(raw):
    return {'bytes': len(raw), 'sha256': hashlib.sha256(raw).hexdigest()}


def one(text, old, new, count=1):
    if text.count(old) != count:
        raise ValueError(f'Exact anchor count: {old!r}, expected {count}, got {text.count(old)}')
    return text.replace(old, new)


def load_parent():
    raw = (PARENT / 'manifest.json').read_bytes()
    if identity(raw)['sha256'] != PARENT_SHA:
        raise ValueError('Parent manifest pin')
    meta = json.loads(raw)
    files = {p.relative_to(PARENT / 'source').as_posix(): p.read_bytes()
             for p in (PARENT / 'source').rglob('*') if p.is_file()}
    if len(files) != 39 or {n: identity(b) for n, b in files.items()} != meta['sources']:
        raise ValueError('Closed parent source inventory')
    if identity(files['kernel.csl'])['sha256'] != KERNEL_SHA:
        raise ValueError('Kernel pin')
    return files


def gather_changes():
    changes = [('or pilot_armed or', 'or sum_active or', 2),
               ('3 * (7 * py +', 'owner_stride * (7 * py +', 4),
               ('21 * (py', 'row_stride * (py', 4),
               ('Both asynchronous streams have retired before any row/pilot DSR use.',
                'Both asynchronous streams have retired before any row/SUM DSR use.', 1)]
    for name in ('send_east', 'send_west', 'recv_west', 'recv_east',
                 'send_south', 'send_north', 'recv_north', 'recv_south'):
        changes.append((f'const exchange_fab_{name} =', f'var exchange_fab_{name} =', 1))
    return changes


def transform_gather(old):
    result = old
    for before, after, count in gather_changes():
        result = one(result, before, after, count)
    restored = result
    for before, after, count in reversed(gather_changes()):
        restored = one(restored, after, before, count)
    if restored != old:
        raise ValueError('Gather reversible preservation')
    return result


def length_function():
    names = [('mem_send_owner', 'owner_stride'), ('mem_recv_owner', 'owner_stride'),
             ('mem_send_row', 'row_stride'), ('mem_recv_row', 'row_stride')]
    names += [(f'fab_{n}', 'owner_stride') for n in ('send_east', 'send_west', 'recv_west', 'recv_east')]
    names += [(f'fab_{n}', 'row_stride') for n in ('send_south', 'send_north', 'recv_north', 'recv_south')]
    lines = ['fn set_exchange_lengths() void {',
             '    // Called after scalar READY completion, before either async stream starts.',
             '    if (exchange_busy or exchange_axis != EXCHANGE_IDLE or sum_active) { error(); return; }']
    for name, length in names:
        lines.append(f'    exchange_{name} = @set_dsd_length(exchange_{name}, {length});')
    return '\n'.join(lines + ['}', ''])


def derive():
    files = load_parent()
    original = files['kernel.csl'].decode('utf-8').replace('\r\n', '\n')
    prefix = original[:original.index('fn validate_input_matrix() void {')]
    prefix = one(prefix, prefix[:prefix.index('param memcpyParams;')],
                 '// CHO105 paired operator ABI7 source preview. No auxiliary solver.\n'
                 '// One or two active vectors share gather and CSR traversal; arithmetic remains per lane.\n')
    declarations = {
        'var input_bits = @zeros([3]u32);': 'var input_bits = @zeros([6]u32);',
        'var output_bits = @zeros([3]u32);': 'var output_bits = @zeros([6]u32);',
        'var global_q = @zeros([N]f32);': 'var global_q = @zeros([2 * N]f32);',
        'var run_config = @zeros([2]u32); // monotone epochs1..400, physicalmode0 only':
            'var run_config = @zeros([3]u32); // epoch1..825, arithmetic0/1, mask1/2/3',
        'var status = @zeros([16]u32);': 'var status = @zeros([18]u32); // fields16/17: mask/width',
        'var collective = @zeros([3]f32);': 'var collective = @zeros([4]f32);',
        'var precheck_result = @zeros([3]f32);': 'var precheck_result = @zeros([4]f32);',
        'var ready_result = @zeros([3]f32);': 'var ready_result = @zeros([4]f32);',
        'var done_result = @zeros([3]f32);': 'var done_result = @zeros([4]f32);',
        '// Unexported logical purpose captured once per H; physical run_config mode stays zero.\nvar operator_logical_mode: u32 = 2;':
            '// Configuration snapshots are fixed from precheck through DONE.\n'
            'var operator_epoch: u32 = 0;\nvar operator_mode: u32 = 2;\nvar operator_mask: u32 = 0;\n'
            'var active_width: u16 = 1;\nvar owner_stride: u16 = 3;\nvar row_stride: u16 = 21;\n'
            'var row_sum = @zeros([2]f32);\nvar row_correction = @zeros([2]f32);\n'
            'var sum_input_bits = @zeros([2]u32);\nvar sum_result_bits = @zeros([4]u32);\n'
            'var sum_status = @zeros([8]u32);\nvar sum_active: bool = false;\nvar sum_calls: u32 = 0;'
    }
    for before, after in declarations.items():
        prefix = one(prefix, before, after)
    gather_old = original[original.index(BEGIN):original.index(END) + len(END)]
    gather = transform_gather(gather_old)
    tail = original[original.index('var values_ptr: [*]f32 = &csr_values;'):]
    tail = one(tail, 'comptime {',
               'var sum_input_ptr: [*]u32 = &sum_input_bits;\n'
               'var sum_result_ptr: [*]u32 = &sum_result_bits;\n'
               'var sum_status_ptr: [*]u32 = &sum_status;\ncomptime {')
    tail = one(tail, '    @export_symbol(start);',
               '    @export_symbol(sum_input_ptr, "sum_input_bits");\n'
               '    @export_symbol(sum_result_ptr, "sum_result_bits");\n'
               '    @export_symbol(sum_status_ptr, "sum_status");\n'
               '    @export_symbol(start);\n    @export_symbol(start_sum);')
    kernel = '\n'.join([prefix, (HERE / 'paired_math.csl').read_text(encoding='utf-8'),
                         gather, length_function(), (HERE / 'control.csl').read_text(encoding='utf-8'), tail])
    layout_old = files['layout.csl'].decode('utf-8').replace('\r\n', '\n')
    layout = layout_old
    for name, dtype in [('pilot_input_bits', 'u32'), ('pilot_scalars', 'u32'), ('pilot_snapshots', 'u32'),
                        ('pilot_status', 'u32'), ('pilot_time', 'u16'), ('pilot_vectors', 'u32')]:
        layout = one(layout, f'    @export_name("{name}", [*]{dtype}, true);\n', '')
    layout = one(layout, '    @export_name("start", fn()void);',
                 '    @export_name("sum_input_bits", [*]u32, true);\n'
                 '    @export_name("sum_result_bits", [*]u32, true);\n'
                 '    @export_name("sum_status", [*]u32, true);\n'
                 '    @export_name("start", fn()void);\n    @export_name("start_sum", fn()void);')
    if 'pilot_' in kernel or 'RESIDENT-PCG' in kernel:
        raise ValueError('Resident solver must be absent from component milestone')
    result = dict(files, **{'kernel.csl': kernel.encode(), 'layout.csl': layout.encode()})
    if set(n for n in files if files[n] != result[n]) != {'kernel.csl', 'layout.csl'}:
        raise ValueError('Two-file change whitelist')
    return files, result


def preview(output):
    old, new = derive()
    meta = {'schema': 'cho105-paired-H-guarded-SUM-source-preview-v1',
            'status': 'SOURCE_ONLY_NOT_COMPILED', 'parent_manifest_sha256': PARENT_SHA,
            'changed_sources': ['kernel.csl', 'layout.csl'], 'unchanged_sources': 37,
            'geometry': [7, 5], 'rows': 105, 'owners': 35, 'capacity': 196,
            'abi': 7, 'solver_implemented': False, 'native_qualified': False,
            'sources': {n: identity(b) for n, b in new.items()},
            'preview_contains_only_changed_sources': True,
            'generator_inputs': {n: identity((HERE / n).read_bytes()) for n in
                                 ('derive.py', 'paired_math.csl', 'control.csl', 'PROTOCOL.md')},
            'extra_replica_payload_bytes': 420, 'compiled_memory_fit_proven': False}
    changes = []
    for name in meta['changed_sources']:
        changes.extend(difflib.unified_diff(old[name].decode().splitlines(True), new[name].decode().splitlines(True),
                                           fromfile='parent/' + name, tofile='preview/' + name))
    output.mkdir()
    for name in meta['changed_sources']:
        (output / name).write_bytes(new[name])
    (output / 'changes.diff').write_text(''.join(changes), encoding='utf-8', newline='\n')
    (output / 'manifest.json').write_text(json.dumps(meta, indent=2, sort_keys=True) + '\n', encoding='utf-8')
    print(json.dumps({'status': meta['status'], 'manifest': identity((output / 'manifest.json').read_bytes())}))


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--output', type=Path, required=True)
    preview(parser.parse_args().output)
