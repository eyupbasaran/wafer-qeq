"""No-clobber local source preview. Never compiles, invokes SDK, or connects remotely."""
import argparse
import hashlib
import io
import json
import sys
from pathlib import Path
import numpy as np
import fixture as f
sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
PARENT = HERE.parent/'exact_gather_operator_v1/candidate-v1'
PARENT_SHA = 'efb3d9c02dd80f14e3493e4cf74a0d133786f7862bb4c715cf63fd81a5fb2580'
KERNEL_SHA = '81d164775a1293a672397ace31c13d08c3f1ed3672a2a9fd1d5220e5f6f3e76e'
EXPORTS = {
    'input_bits': ('u32', 6), 'run_config': ('u32', 2),
    'compact_bits': ('u32', 30), 'row_bits': ('u32', 24),
    'valid_bits': ('u32', 1), 'row_valid': ('u32', 1), 'status': ('u32', 40),
    'tx_headers': ('u32', 4), 'rx_headers': ('u32', 2),
    'local_masks': ('u32', 3), 'farther_masks': ('u32', 4),
    'rank_prefix': ('u16', 4), 'incoming_counts': ('u16', 2),
    'outgoing_counts': ('u16', 4), 'owner_tag': ('u32', 1),
    'precheck_result': ('f32', 4), 'ready_result': ('f32', 4), 'done_result': ('f32', 4),
}
INIT_SYMBOL = {'local_rank_prefix': 'rank_prefix'}

def ident(raw): return dict(bytes=len(raw), sha256=hashlib.sha256(raw).hexdigest())
def encoded(obj): return (json.dumps(obj, sort_keys=True, indent=2, allow_nan=False)+'\n').encode()
def archive(arrays):
    b = io.BytesIO(); np.savez_compressed(b, **arrays); return b.getvalue()
def write(path, raw):
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open('xb') as out: out.write(raw)

def parent():
    raw = (PARENT/'manifest.json').read_bytes()
    f.need(ident(raw)['sha256'] == PARENT_SHA, 'Exact asynchronous parent manifest')
    manifest = json.loads(raw)
    kernel = (PARENT/'source/kernel.csl').read_bytes()
    f.need(ident(kernel)['sha256'] == KERNEL_SHA, 'Exact asynchronous parent kernel')
    libs = {}
    for name in ('third_party/cerebras_allreduce/layout.csl', 'third_party/cerebras_allreduce/pe.csl'):
        b = (PARENT/'source'/name).read_bytes()
        f.need(ident(b) == manifest['sources'][name], 'Unchanged collective '+name)
        libs[name] = b
    return kernel.decode(), libs

def directional(name, queue, buffer, send):
    kind = 'fabout' if send else 'fabin'
    queue_field = 'output_queue' if send else 'input_queue'
    pre = f'''const fab_{name} = @get_dsd({kind}_dsd, .{{ .extent = 25, .{queue_field} = {queue} }});
const mem_{name} = @get_dsd(mem1d_dsd, .{{ .tensor_access = |i|{{25}} -> {buffer}[i] }});
fn {name}(length: u16) void {{
    if (length == 0 or length > 25) {{ error(); return; }}
    const mem = @set_dsd_length(mem_{name}, length);
    const fab = @set_dsd_length(fab_{name}, length);
'''
    if send:
        body = '''    @load_to_dsr(exchange_dest_dsr_send, fab, .{ .async = true, .activate = SEND_TASK, .ut_id = exchange_out_ut });
    @load_to_dsr(exchange_src1_dsr_send, mem);
    @mov32(exchange_dest_dsr_send, exchange_src1_dsr_send, .{ .async = true, .ut_id = exchange_out_ut });
'''
    else:
        body = '''    @load_to_dsr(exchange_dest_dsr_recv, mem);
    @load_to_dsr(exchange_src1_dsr_recv, fab, .{ .async = true, .activate = RECV_TASK });
    @mov32(exchange_dest_dsr_recv, exchange_src1_dsr_recv, .{ .async = true });
'''
    return pre+body+'}\n'

def render_kernel(original):
    resources = original.split('const c_recv_west =', 1)[1].split('var exchange_mem_send_owner', 1)[0]
    resources = 'const c_recv_west ='+resources
    routes = original.split('// Static alternating routes', 1)[1].split('// EXACT-COPY-GATHER-PROTOTYPE-END', 1)[0]
    routes = 'comptime {'+routes.split('comptime {', 1)[1]
    f.need(routes.count('px == 39') == 2 and routes.count('py == 24') == 2, 'Exact boundary anchors')
    routes = routes.replace('px == 39', 'px == 3').replace('py == 24', 'py == 2')
    dirs = (
        ('send_east', 'oq_send_east', 'tx0', True), ('send_west', 'oq_send_west', 'tx1', True),
        ('send_south', 'oq_send_south', 'tx0', True), ('send_north', 'oq_send_north', 'tx1', True),
        ('recv_west', 'iq_recv_west', 'rx0', False), ('recv_east', 'iq_recv_east', 'rx1', False),
        ('recv_north', 'iq_recv_north', 'rx0', False), ('recv_south', 'iq_recv_south', 'rx1', False),
    )
    exports = '\n'.join(f'var {name}_ptr: [*]{kind} = &{name};' for name, (kind, count) in EXPORTS.items())
    exports += '\ncomptime {\n    @comptime_assert(@is_arch("wse3"));\n    @comptime_assert(px < 4 and py < 3);\n'
    exports += '\n'.join(f'    @export_symbol({name}_ptr, "{name}");' for name in EXPORTS)
    exports += '\n    @export_symbol(start);\n}\n'
    raw = (HERE/'kernel.csl.in').read_text(encoding='utf8')
    for marker, value in (('// RESOURCE_DECLARATIONS', resources), ('// DIRECTIONAL_DSD_FUNCTIONS', ''.join(directional(*d) for d in dirs)),
                          ('// STATIC_ROUTES', routes), ('// EXPORTS', exports)):
        f.need(raw.count(marker) == 1, 'Unique '+marker)
        raw = raw.replace(marker, value)
    return raw.encode()

def layout():
    text = '''// Fixed transport-only 4x3, 3 owned words, MAX_RHS2.
param pcols: u16;
param prows: u16;
const memcpy = @import_module("<memcpy/get_params>", .{ .width = pcols, .height = prows });
const reduce = @import_module("third_party/cerebras_allreduce/layout.csl", .{
    .colors = [1]color{@get_color(7)},
    .entrypoints = [4]local_task_id{@get_local_task_id(8), @get_local_task_id(9), @get_local_task_id(22), @get_local_task_id(23)},
    .width = @as(i16, pcols), .height = @as(i16, prows),
});
layout {
    @comptime_assert(pcols == 4 and prows == 3);
    @set_rectangle(pcols, prows);
'''
    for owner in range(12):
        y, x = divmod(owner, 4)
        text += f'    @set_tile_code({x}, {y}, "kernel.csl", .{{ .memcpyParams = memcpy.get_params({x}), .reduceParams = reduce.get_params({x}, {y}), .px = @as(u16, {x}), .py = @as(u16, {y}), .initialization_module = "metadata/pe_{owner:02d}.csl" }});\n'
    for name, (kind, count) in EXPORTS.items(): text += f'    @export_name("{name}", [*]{kind}, true);\n'
    return (text+'    @export_name("start", fn()void);\n}\n').encode()

def sources():
    old, libs = parent()
    built = f.build()
    result = dict(libs, **{'kernel.csl': render_kernel(old), 'layout.csl': layout()})
    entries = []
    for owner in range(12):
        text = '// Frozen demand metadata only; no expected payload values.\n'
        for name, array in built['metadata'].items():
            values = np.ascontiguousarray(array[owner])
            kind = 'u32' if values.dtype.itemsize == 4 else 'u16'
            text += f'pub const {name}: [{values.size}]{kind} = [{values.size}]{kind}'+'{'+', '.join(str(int(v)) for v in values.flat)+'};\n'
            entries.append(dict(owner=owner, x=owner%4, y=owner//4, symbol=INIT_SYMBOL.get(name, name),
                initializer_name=name, dtype=values.dtype.str, shape=list(values.shape),
                bytes=values.nbytes, sha256=f.sha(values.tobytes())))
        result[f'metadata/pe_{owner:02d}.csl'] = text.encode()
    f.need(len(result) == 16, '12 initializers + kernel/layout + two collective modules')
    return result, built, entries

def main():
    p = argparse.ArgumentParser(); p.add_argument('--output', default='review-v1'); args = p.parse_args()
    out = HERE/args.output
    f.need(out.parent == HERE and not out.exists(), 'Exclusive direct-child preview')
    source, built, entries = sources()
    tests_path = HERE/'tests-v2/result.json'
    tests = json.loads(tests_path.read_text())
    f.need(tests.get('returncode') == 0 and tests.get('known_terminated') is True and not tests.get('timed_out'), 'Closed bounded source/protocol tests')
    out.mkdir()
    for name, raw in source.items(): write(out/'source'/name, raw)
    metadata = archive(built['metadata']); write(out/'metadata.npz', metadata)
    oracle = {}
    calls = []
    for case in built['calls']:
        for key, array in case['arrays'].items(): oracle[f'e{case["epoch"]}_{key}'] = array
        calls.append({k: v for k, v in case.items() if k != 'arrays'})
    write(out/'local-only-oracle.npz', archive(oracle))
    init = dict(schema='concurrent-halo-initializers-v1', owner_count=12, entries=entries,
                expected_total_bytes=sum(e['bytes'] for e in entries), exact_ELF_initializers_verified=False)
    init_raw = encoded(init); write(out/'initializer-manifest.json', init_raw)
    manifest = dict(schema='concurrent-bitset-halo-native-preview-v1', status='PASS_LOCAL_SOURCE_PREVIEW_ONLY',
        geometry=dict(width=4, height=3, owned=3, n=36, max_rhs=2, compact_capacity=15),
        parameters=dict(pcols=4, prows=3), sequence=[dict(epoch=e, rhs=r) for e, r in f.SEQUENCE],
        sources={name: ident(raw) for name, raw in source.items()}, source_file_count=len(source),
        producer={name: ident((HERE/name).read_bytes()) for name in ('prepare.py', 'fixture.py', 'kernel.csl.in', 'test_source.py', 'buffer_model.py')},
        pinned_inputs={name: dict(path=str(path), **ident(path.read_bytes())) for name, (path, _) in f.PINS.items()},
        parent_manifest_sha256=PARENT_SHA, parent_kernel_sha256=KERNEL_SHA,
        metadata_archive=ident(metadata), initializer_manifest=ident(init_raw),
        exports={name: dict(dtype=kind, local_words=count) for name, (kind, count) in EXPORTS.items()},
        calls=calls, dependency_dag=built['dependency_dag'], bitset_proof=built['bitset_proof'],
        source_tests=ident(tests_path.read_bytes()), compiled_fit=False, SDK_execution=False,
        matrix_present=False, solver_acceptance=False, performance_claimed=False,
        prospective_bounds=dict(compiler_seconds=600, SDK_seconds=600, retry=False))
    write(out/'manifest.json', encoded(manifest))
    print(json.dumps(dict(status=manifest['status'], manifest=ident((out/'manifest.json').read_bytes()),
                         source_files=len(source), kernel_bytes=len(source['kernel.csl']), path=str(out))))

if __name__ == '__main__': main()
