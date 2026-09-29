"""Source-only, reversible Hq reachability capacity probe. NEVER RUN its stub grid.

Generation is explicit and no-clobber. Importing/testing performs no generation,
compiler invocation, simulator work, or mathematical operation on frozen inputs.
"""
import argparse
import copy
import hashlib
import importlib.util
import json
from pathlib import Path
import re
import sys

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
WORKSPACE = HERE.parents[1]
PARENT = HERE.parent / 'grid_pilot_v1/full-candidate-50x30-v1'
PARENT_MANIFEST_SHA = '5eccb2cdba845511c10c6f45e2a5b757ab4fb622a7dc4bf6777d94a659e83b0e'
KERNEL_PARENT_SHA = 'd84b5c6adedb8d72224b0d17ed47aa0271d0497ed44cc2e42c0e65f42dcc9657'
NATIVE_PARENT_SHA = 'fa885f0298b14d43f4750db7f59a30bd7f87c72a222f185b3f30150d52a06d1d'
LAYOUT_PARENT_SHA = '68ea9f4a513db2c9e7be71028dc78b6246aa9c0aeeaa7ac404e1b1f7388096d4'
FRAGMENT_SHA = '45310bc0fbe79cffb91b7e39b8a8b7718ecce8c8bfc89538e66dfd2520786a89'
SELECTOR_PATH = WORKSPACE / 'continuation_research_20260914/resident_pcg_v1/memory_probe_v1/selection.py'
SELECTOR_SHA = '3525b4794f1d80591e206d2e0287b4959b0d7842bc9788cb072328372071ac4a'
NATIVE = 'hypersparse_spmv/pe.csl'
SELECTED_OWNERS = (0, 49, 51, 621, 775, 1249, 1450, 1499)
SCHEMA = 'qeq-resident-checkpoint-capacity-source-v1'
CHANGED = ('kernel.csl', NATIVE, 'layout.csl', 'source-manifest.json')
ADDED = ('stub.csl',)

PROBE = b'''// Separate capacity-only entry; the selected stub grid must never execute.
fn hq_probe() void {
    if (active or pilot_armed or hq_probe_active) {
        record_wrapper_error(); return;
    }
    // Stale input joins the common error barriers instead of stranding peers.
    const stale: bool = hq_probe_started or pilot_status[0] != 0 or
        last_completed_epoch != 0 or total_completions != 0 or cumulative_errors[0] != 0;
    hq_probe_started = true;
    hq_probe_active = true;
    if (stale) { record_wrapper_error(); }
    run_config[0] = 1;
    run_config[1] = 1;
    for (@range(u16, 2)) |j| { row_input_bits[j] = pilot_input_bits[j]; }
    start_operator();
}

'''
KERNEL_ANCHORS = (
    (b'var active: bool = false;\n',
     b'var active: bool = false;\nvar hq_probe_active: bool = false;\nvar hq_probe_started: bool = false;\n'),
    (b'    // Resident pilot: two internally issued ordinary-H calls only.\n    if (run_config[1] != 0) { bad += 1; }\n',
     b'    // Mode 1 is admitted only by the fresh, separate capacity probe.\n    if (hq_probe_active) {\n        if (run_config[0] != 1 or run_config[1] != 1) { bad += 1; }\n    } else {\n        if (run_config[1] != 0) { bad += 1; }\n    }\n'),
    (b'        wrapper_status[2] = wrapper_phase;\n        record_wrapper_error();\n        finish_body();\n        return;\n    }\n    if (wrapper_phase == DONE)',
     b'        wrapper_status[2] = wrapper_phase;\n        spmv_mod.begin_carry();\n        return;\n    }\n    if (wrapper_phase == DONE)'),
    (b'        active = false;\n        // Preserve this epoch before the next start_operator reset.\n',
     b'        active = false;\n        if (hq_probe_active) {\n            hq_probe_active = false;\n            sys_mod.unblock_cmd_stream();\n            return;\n        }\n        // Preserve this epoch before the next start_operator reset.\n'),
    (b"// One external entry; only the fragment's terminal path returns.\nfn start() void {\n    pilot_start();\n}\n",
     PROBE + b'// Original ordinary-pilot entry and terminal path are preserved.\nfn start() void {\n    pilot_start();\n}\n'),
    (b'    @export_symbol(start);\n', b'    @export_symbol(start);\n    @export_symbol(hq_probe);\n'),
)
NATIVE_ANCHORS = (
    (b'const h_mode: u32 = 0;', b'var h_mode: u32 = 0;'),
    (b'    if (mode != 0 or epoch == 0 or epoch > 65535 or\n',
     b'    if (mode > 1 or epoch == 0 or epoch > 65535 or\n'),
    (b'    (native_status.*)[2] = 1;\n', b'    h_mode = mode;\n    (native_status.*)[2] = 1;\n'),
)
EXPORT_BEFORE = b'    @export_name("start", fn()void);\n'
EXPORT_AFTER = EXPORT_BEFORE + b'    @export_name("hq_probe", fn()void);\n'
BLOCK = re.compile(rb'\{\n        const pcol_id: u16 = (\d+);\n        const prow_id: u16 = (\d+);\n.*?@set_tile_code\(pcol_id, prow_id, "(kernel|stub)\.csl", params\);\n    \}', re.S)


def need(ok, message):
    if not ok:
        raise ValueError(message)


def identity(raw):
    return dict(bytes=len(raw), sha256=hashlib.sha256(raw).hexdigest())


def json_bytes(value):
    return (json.dumps(value, indent=2, allow_nan=False) + '\n').encode()


def pinned(path, sha):
    path = Path(path)
    need(path.is_file() and not path.is_symlink(), 'Regular pinned file: ' + str(path))
    raw = path.read_bytes()
    need(identity(raw)['sha256'] == sha, 'Pinned SHA mismatch: ' + str(path))
    return raw


def replacements(raw, anchors, reverse=False):
    for old, new in (reversed(anchors) if reverse else anchors):
        before, after = (new, old) if reverse else (old, new)
        need(raw.count(before) == 1, 'Exactly one explicit transformation anchor')
        raw = raw.replace(before, after, 1)
    return raw


def reverse_kernel(raw):
    result = replacements(raw, KERNEL_ANCHORS, True)
    need(identity(result)['sha256'] == KERNEL_PARENT_SHA, 'Kernel reversal restores exact parent')
    return result


def reverse_native(raw):
    result = replacements(raw, NATIVE_ANCHORS, True)
    need(identity(result)['sha256'] == NATIVE_PARENT_SHA, 'Native reversal restores exact parent')
    return result


def fragment(raw):
    start = b'// RESIDENT-PCG-MATH-FRAGMENT-BEGIN\n'
    end = b'// RESIDENT-PCG-MATH-FRAGMENT-END\n'
    need(raw.count(start) == raw.count(end) == 1, 'One complete embedded math fragment')
    return raw[raw.index(start) + len(start):raw.index(end)]


def transform_kernel(raw):
    need(identity(raw)['sha256'] == KERNEL_PARENT_SHA, 'Exact ordinary 50x30 parent kernel')
    result = replacements(raw, KERNEL_ANCHORS)
    need(reverse_kernel(result) == raw, 'Reversible kernel hooks only')
    need(fragment(result) == fragment(raw), 'Entire ordinary pilot math fragment unchanged')
    return result


def transform_native(raw):
    need(identity(raw)['sha256'] == NATIVE_PARENT_SHA, 'Exact ordinary 50x30 parent native')
    result = replacements(raw, NATIVE_ANCHORS)
    need(reverse_native(result) == raw, 'Three reversible native changes only')
    # Word 1 acknowledges reset_hq(epoch), whose interface has no mode argument.
    need(result.count(b'(native_status.*)[1] = 1;') == 1 and
         result.count(b'(native_status.*)[1] != 1 or') == 1, 'Reset acknowledgement convention preserved')
    return result


def layout_blocks(raw):
    blocks = list(BLOCK.finditer(raw))
    need(len(blocks) == raw.count(b'@set_tile_code(') == 1500, 'All 1500 complete owner blocks')
    for owner, block in enumerate(blocks):
        x, y = int(block[1]), int(block[2])
        need(x == owner % 50 and y == owner // 50, 'Unique ordered 50x30 owner coordinates')
        need(block[0].count(('"matrix/pe_%04d.csl"' % owner).encode()) == 1,
             'Exact owner-specific matrix import')
    return blocks


def reverse_layout(raw):
    blocks = layout_blocks(raw)
    need({i for i, b in enumerate(blocks) if b[3] == b'kernel'} == set(SELECTED_OWNERS),
         'Exactly eight real selected owners including full-grid worst owner 1249')
    for block in reversed(blocks):
        if block[3] == b'stub':
            start, end = block.span(3)
            raw = raw[:start] + b'kernel' + raw[end:]
    result = replacements(raw, ((EXPORT_BEFORE, EXPORT_AFTER),), True)
    need(identity(result)['sha256'] == LAYOUT_PARENT_SHA, 'Layout reversal restores full parent')
    return result


def transform_layout(raw):
    need(identity(raw)['sha256'] == LAYOUT_PARENT_SHA, 'Exact full 50x30 parent layout')
    result = raw
    for owner, block in reversed(list(enumerate(layout_blocks(raw)))):
        if owner not in SELECTED_OWNERS:
            start, end = block.span(3)
            result = result[:start] + b'stub' + result[end:]
    result = replacements(result, ((EXPORT_BEFORE, EXPORT_AFTER),))
    need(reverse_layout(result) == raw, 'Layout changes only export and 1492 kernel literals')
    return result


def selector_helper():
    raw = pinned(SELECTOR_PATH, SELECTOR_SHA)
    spec = importlib.util.spec_from_file_location('checkpoint_capacity_pinned_selector', SELECTOR_PATH)
    module = importlib.util.module_from_spec(spec)
    exec(compile(raw, str(SELECTOR_PATH), 'exec'), module.__dict__)
    return module


def reachability_assertions(kernel, native, layout, stub):
    """Structural reachability checks only; no claim about compiler or execution."""
    reverse_kernel(kernel); reverse_native(native); reverse_layout(layout)
    need(kernel.count(PROBE) == 1, 'One exact single-launch probe outside the math fragment')
    need(b'hq_probe' not in fragment(kernel), 'No probe hook inside original math implementation')
    need(b'fn start() void {\n    pilot_start();\n}' in kernel, 'Ordinary external start unchanged')
    need(kernel.count(b'spmv_mod.begin_carry();') == 1, 'Q_READY reaches native carry')
    need(kernel.count(b'spmv_mod.start_h(&x_tx_buf, &y_local_buf, run_config[0], run_config[1]);') == 1,
         'Existing transpose reaches native start_h with probe mode')
    need(native.count(b'if (h_mode == 1)') == 9 and native.count(b'    h_mode = mode;') == 1,
         'Existing nine mode-1 bodies are reachable via restored mutable mode')
    dispatch = KERNEL_ANCHORS[3][1]
    need(dispatch in kernel and b'pilot_h_done();' not in dispatch,
         'Probe DONE returns to command stream without ordinary pilot callback')
    need(b'fn hq_probe() void { stub_memcpy.unblock_cmd_stream(); }' in stub,
         'Compile-only stub exports separate entry')
    return dict(source_only=True, ordinary_fragment_unchanged=True, ordinary_start_unchanged=True,
                native_reset_ack_unchanged=True, hq_entry_exported=True, hq_mode_assignment_reachable=True,
                hq_carry_after_q_ready_reachable=True, probe_done_bypasses_pilot_h_done=True,
                compiler_reachability_proven=False, numerical_correctness_proven=False,
                runtime_liveness_proven=False, complete_checkpoint_implemented=False)


def source_edits():
    """Pure in-memory source transformation; emits no candidate directory."""
    kernel = transform_kernel(pinned(PARENT / 'source/kernel.csl', KERNEL_PARENT_SHA))
    native = transform_native(pinned(PARENT / 'source' / NATIVE, NATIVE_PARENT_SHA))
    layout = transform_layout(pinned(PARENT / 'source/layout.csl', LAYOUT_PARENT_SHA))
    stub, proof = selector_helper().make_stub(layout, kernel)
    fragment_raw = pinned(PARENT / 'pilot_math.csl', FRAGMENT_SHA)
    need(fragment(kernel) == fragment_raw, 'Exact separate fragment file preserved')
    return {'kernel.csl': kernel, NATIVE: native, 'layout.csl': layout, 'stub.csl': stub}, proof, reachability_assertions(kernel, native, layout, stub)


def load_parent():
    manifest = json.loads(pinned(PARENT / 'manifest.json', PARENT_MANIFEST_SHA))
    need(manifest['schema'] == 'qeq-resident-grid-source-v1' and manifest['selected_owners'] is None,
         'Exact full-grid source parent')
    actual = set()
    for path in PARENT.rglob('*'):
        need(not path.is_symlink() and path.resolve().is_relative_to(PARENT.resolve()), 'No linked/escaping parent paths')
        if path.is_file(): actual.add(path.relative_to(PARENT).as_posix())
    need(actual == set(manifest['files']) | {'manifest.json'}, 'Closed immutable parent inventory')
    records = {}
    for name, expected in manifest['files'].items():
        need(not Path(name).is_absolute() and '..' not in Path(name).parts and '\\' not in name,
             'Safe relative parent path')
        raw = pinned(PARENT / name, expected['sha256'])
        need(identity(raw) == expected, 'Exact parent bytes and digest')
        records[name] = raw
    need({n for n in manifest['sources'] if n.startswith('matrix/')} ==
         {'matrix/pe_%04d.csl' % i for i in range(1500)}, 'Every exact frozen matrix module')
    need({n: identity(records['source/' + n]) for n in manifest['sources']} == manifest['sources'],
         'Parent sources bind actual file bytes')
    return manifest, records


def transformation_manifest():
    return dict(kernel=[dict(old=old.decode(), new=new.decode()) for old, new in KERNEL_ANCHORS],
                native=[dict(old=old.decode(), new=new.decode()) for old, new in NATIVE_ANCHORS],
                layout=dict(export_old=EXPORT_BEFORE.decode(), export_new=EXPORT_AFTER.decode(),
                            real_owners=list(SELECTED_OWNERS), stub_literals_replaced=1492),
                changed_source_files=list(CHANGED), added_source_files=list(ADDED))


def generate(output):
    """Explicit future generation, after review; never invoked by tests or import."""
    output = Path(output).resolve()
    need(output.parent == HERE and not output.exists(), 'Fresh exclusive candidate under checkpoint_capacity_v1')
    parent, writes = load_parent()
    edits, stub_proof, reachability = source_edits()
    for name, raw in edits.items(): writes['source/' + name] = raw
    inner = dict(schema='qeq-resident-checkpoint-capacity-csl-v1', status='GENERATED_UNCOMPILED_CAPACITY_ONLY',
                 geometry=parent['geometry'], selected_owners=list(SELECTED_OWNERS), stub_grid_must_never_run=True,
                 parent_manifest_sha256=PARENT_MANIFEST_SHA,
                 outputs={name[7:]: identity(raw) for name, raw in writes.items()
                          if name.startswith('source/') and name != 'source/source-manifest.json'})
    writes['source/source-manifest.json'] = json_bytes(inner)
    preserved = ('geometry', 'capacities', 'params', 'nnz', 'source_matrix_sha256', 'permutation_sha256',
                 'original_coordinate_check', 'packing_roundtrip', 'input_archive', 'matrix_archive',
                 'matrix_symbol_order', 'tiles')
    manifest = {name: copy.deepcopy(parent[name]) for name in preserved}
    manifest.update(schema=SCHEMA, status='PASS_SOURCE_PREPARATION_ONLY_CAPACITY_PROBE',
        parent_manifest_sha256=PARENT_MANIFEST_SHA, parent_source_files=parent['sources'],
        selected_owners=list(SELECTED_OWNERS), real_owner_count=8, stub_count=1492,
        stub_grid_must_never_run=True, capacity_only=True, probe_entry='hq_probe',
        supported_operator_modes=[0, 1], ordinary_pilot_mode=0, probe_mode=1, probe_epoch=1,
        fragment_sha256=FRAGMENT_SHA, csl_transformation=transformation_manifest(),
        stub_proof=stub_proof, reachability=reachability,
        sources={name[7:]: identity(raw) for name, raw in writes.items() if name.startswith('source/')},
        files={name: identity(raw) for name, raw in writes.items()},
        compiler_invocations=0, runtime_sessions=0, H_products=0, solver_runs=0,
        full_grid_fit_proven=False, selected_linked_fit_proven=False, static_limit_bytes=48128,
        complete_checkpoint_implemented=False, numerical_qualification=False, performance_claimed=False,
        generator=identity(Path(__file__).read_bytes()), pinned_selector_sha256=SELECTOR_SHA,
        warning='NON-RUNNABLE partial grid. Reachability capacity probe only; no accepted checkpoint or solver result.')
    need({n for n in parent['sources'] if manifest['sources'][n] != parent['sources'][n]} == set(CHANGED),
         'Only exact declared source files changed')
    need(set(manifest['sources']) - set(parent['sources']) == set(ADDED), 'Only declared stub added')
    for name, old in parent['files'].items():
        if name not in {'source/' + n for n in CHANGED}:
            need(manifest['files'][name] == old, 'All other parent bytes preserved: ' + name)
    writes['manifest.json'] = json_bytes(manifest)
    output.mkdir(exist_ok=False)
    for name, raw in writes.items():
        path = output / name
        path.parent.mkdir(parents=True, exist_ok=True)
        with path.open('xb') as stream: stream.write(raw)
        need(path.read_bytes() == raw, 'Exact written candidate readback')
    return manifest


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', required=True, type=Path)
    args = parser.parse_args()
    result = generate(args.output)
    print(json.dumps({k: result[k] for k in ('status', 'selected_owners', 'stub_count', 'capacity_only')}, indent=2))
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
