"""Derive simulator-only progress instrumentation; no remote or native execution."""
import argparse
import hashlib
import importlib.util
import json
from pathlib import Path
import sys

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
PARENT = HERE.parent / 'checkpoint_probe_v1' / 'candidate-full-v1'
PARENT_SHA = '48d76d0771a58313a29192b62d8b13ae968600f0a253eca4a8062e5d1936786e'
SCHEMA = 'qeq-checkpoint-progress-trace-source-v1'
DOC_URL = 'https://sdk.cerebras.net/csl/code-examples/tutorial-topic-13-simprint.html'
SAMPLE_COLUMNS = [0, 12, 25, 37, 49]


def need(ok, message):
    if not ok:
        raise ValueError(message)


def ident(raw):
    return dict(bytes=len(raw), sha256=hashlib.sha256(raw).hexdigest())


def encoded(value):
    return (json.dumps(value, indent=2, allow_nan=False) + '\n').encode()


def tree(path):
    return {p.relative_to(path).as_posix(): p.read_bytes()
            for p in sorted(path.rglob('*')) if p.is_file()}


def replace_once(raw, old, new):
    need(raw.count(old) == 1, 'Unique edit anchor: ' + old[:100].decode())
    return raw.replace(old, new, 1)


def apply_edits(raw, pairs, ending=None):
    ending = ending or (b'\r\n' if b'\r\n' in raw else b'\n')
    need(b'\r' not in raw.replace(b'\r\n', b''), 'Supported original line endings')
    edits = [(old.encode().replace(b'\n', ending), new.encode().replace(b'\n', ending))
             for old, new in pairs]
    out = raw
    for old, new in edits:
        out = replace_once(out, old, new)
    reverse = out
    for old, new in reversed(edits):
        reverse = replace_once(reverse, new, old)
    need(reverse == raw, 'Exact reversible instrumentation')
    return out, [dict(old=old.decode(), new=new.decode()) for old, new in edits]


ROOT_HELPER = '''// QTR-BEGIN root simulator progress; no state mutation or fabric traffic.
const qtr_print = @import_module("<simprint>");
noinline fn qtr_root(event: u16, value: u16) void {
    if (IS_ROOT) {
        qtr_print.print_string("QTR R ");
        qtr_print.print_u16_decimal(event);
        qtr_print.print_string(" ");
        qtr_print.print_u16_decimal(value);
        qtr_print.print_string("\\n");
    }
}
// QTR-END root simulator progress.
'''


NATIVE_HELPER = '''// QTR-BEGIN sampled carry progress; no state mutation or fabric traffic.
const qtr_carry_print = @import_module("<simprint>");
noinline fn qtr_carry(event: u16) void {
    if (h_mode == 1 and (pcol_id == 0 or pcol_id == 12 or pcol_id == 25 or
                        pcol_id == 37 or pcol_id == 49)) {
        qtr_carry_print.print_string("QTR C ");
        qtr_carry_print.print_u16_decimal(event);
        qtr_carry_print.print_string(" ");
        qtr_carry_print.print_u16_decimal(50 * prow_id + pcol_id);
        qtr_carry_print.print_string("\\n");
    }
}
// QTR-END sampled carry progress.
'''


def transform_fragment(raw):
    return apply_edits(raw, [
        ('const pilot_math_lib = @import_module("<math>");\n',
         ROOT_HELPER + 'const pilot_math_lib = @import_module("<math>");\n'),
        ('    pilot_status[22] = mode;\n',
         '    pilot_status[22] = mode;\n    qtr_root(3, @as(u16, 2 * pilot_status[3] + mode));\n'),
        ('    const mode: u32 = pilot_status[22];\n',
         '    const mode: u32 = pilot_status[22];\n    qtr_root(4, @as(u16, 2 * epoch + mode));\n'),
        ('    const total: f32 = collective[0];\n',
         '    const total: f32 = collective[0];\n    qtr_root(2, s);\n'),
        ('        sys_mod.unblock_cmd_stream();\n',
         '        qtr_root(6, @as(u16, pilot_status[6]));\n        sys_mod.unblock_cmd_stream();\n'),
        ('fn pilot_start() void {\n',
         'fn pilot_start() void {\n    qtr_root(1, 0);\n'),
    ])


def transform_native(raw):
    return apply_edits(raw, [
        ('var h_mode: u32 = 0; // 0 ordinary SDK association, 1 canonical Kahan\n',
         'var h_mode: u32 = 0; // 0 ordinary SDK association, 1 canonical Kahan\n' + NATIVE_HELPER),
        ('    (native_status.*)[12] += 1;\n',
         '    (native_status.*)[12] += 1;\n    qtr_carry(1);\n'),
        ('    if (pcol_id == 49) { commit_and_return(); return; }\n',
         '    qtr_carry(2);\n    if (pcol_id == 49) { commit_and_return(); return; }\n'),
    ])


def source_helper():
    path = Path('C:/Users/eyupa/Documents/ChatGPT/SC Asia/experiments/resident_solver_v1/build_candidate.py')
    raw = path.read_bytes()
    need(ident(raw)['sha256'] == '820e31a019943b25dfeca3d23a709a2729ff67f0a12b8e051a2383a9b4623d74',
         'Pinned selected-layout generator')
    spec = importlib.util.spec_from_file_location('trace_source_helper', path)
    module = importlib.util.module_from_spec(spec)
    exec(compile(raw, str(path), 'exec'), module.__dict__)
    return module


def derive(before, selected=False):
    need(ident(before['manifest.json'])['sha256'] == PARENT_SHA, 'Exact checkpoint parent')
    pm = json.loads(before['manifest.json'])
    need({k: ident(v) for k, v in before.items() if k != 'manifest.json'} == pm['files'],
         'Authenticate every parent byte')
    files = {k: v for k, v in before.items() if k not in ('manifest.json', 'source/source-manifest.json')}
    fragment, fragment_edits = transform_fragment(before['solver_math.csl'])
    files['solver_math.csl'] = fragment
    kernel = replace_once(before['source/kernel.csl'], before['solver_math.csl'], fragment)
    kernel, wrapper_edits = apply_edits(kernel, [
        ('        spmv_mod.begin_carry();\n',
         '        qtr_root(5, @as(u16, run_config[0]));\n        spmv_mod.begin_carry();\n'),
    ], ending=b'\n')
    files['source/kernel.csl'] = kernel
    native, native_edits = transform_native(before['source/hypersparse_spmv/pe.csl'])
    files['source/hypersparse_spmv/pe.csl'] = native
    h = source_helper()
    abi = h.source_abi(fragment)
    need(abi == pm['abi'], 'Exact unchanged numerical/terminal ABI')
    if selected:
        files['source/layout.csl'] = h.selected_layout(files['source/layout.csl'])
        files['source/stub.csl'] = h.make_stub(files['source/layout.csl'], kernel)
    expected = {'solver_math.csl', 'source/kernel.csl', 'source/hypersparse_spmv/pe.csl'}
    if selected:
        expected |= {'source/layout.csl', 'source/stub.csl'}
    changed = sorted(k for k in files if files[k] != before.get(k))
    need(set(changed) == expected, 'Closed trace-only changed-file set')
    trace = dict(marker_prefix='QTR', root_grammar='QTR R <event> <value>',
                 carry_grammar='QTR C <event> <owner>', owner_encoding='50*y+x',
                 root_events={'1': 'start; value=0', '2': 'SUM or terminal callback; value=phase',
                              '3': 'H launch; value=2*epoch+mode', '4': 'H completion; value=2*epoch+mode',
                              '5': 'Q_READY barrier before carry; value=epoch',
                              '6': 'terminal before unblock; value=reason'},
                 carry_events={'1': 'compute_block enter after invariant guard',
                               '2': 'compute_block exit before east send or commit'},
                 sampled_columns=SAMPLE_COLUMNS, sampled_rows=list(range(30)),
                 expected_success_lines=340, expected_success_carry_lines=300,
                 marker_budget_lines=400, writes_existing_scientific_state=False,
                 modifies_scientific_control_flow=False, fabric_messages_added=0,
                 trace_timings_are_not_performance_evidence=True, documentation=DOC_URL)
    source_meta = dict(schema=SCHEMA, status='GENERATED_UNCOMPILED',
                       parent_manifest_sha256=PARENT_SHA, solver_math=ident(fragment),
                       outputs={k[7:]: ident(v) for k, v in files.items() if k.startswith('source/')},
                       selected_owners=h.SELECTED if selected else None,
                       stub_grid_must_never_run=selected, abi=abi, trace=trace)
    files['source/source-manifest.json'] = encoded(source_meta)
    manifest = {k: pm[k] for k in ('geometry', 'capacities', 'params', 'nnz', 'source_matrix_sha256',
                                   'permutation_sha256', 'tiles', 'matrix_symbol_order', 'matrix_archive')}
    manifest.update(schema=SCHEMA, status='GENERATED_UNCOMPILED', abi=abi, trace=trace,
        parent_manifest_sha256=PARENT_SHA, parent_path=str(PARENT),
        parent_files={k: ident(v) for k, v in before.items()},
        producer=ident(Path(__file__).read_bytes()), solver_math=ident(fragment),
        edits={'solver_math.csl': fragment_edits, 'source/kernel.csl': wrapper_edits,
               'source/hypersparse_spmv/pe.csl': native_edits},
        fragment_embedded_exactly_once=True, changed_payload_files=changed,
        selected_owners=h.SELECTED if selected else None, real_owner_count=8 if selected else 1500,
        stub_count=1492 if selected else 0, stub_grid_must_never_run=selected,
        static_limit_bytes=48128, reserve_bytes=1024, max_h_epochs=3, operator_modes=[0, 1],
        source_only_candidate=True, compiler_invocations=0, runtime_sessions=0,
        full_solver_qualified=False, numerical_qualification=False, performance_claimed=False,
        checkpoint_policy=pm['checkpoint_policy'], complete_reason=5, not_exercised_reason=1, probe_abi=2,
        native_arithmetic_and_protocol_unchanged=True, matrix_unchanged=True, input_unchanged=True,
        sources={k[7:]: ident(v) for k, v in files.items() if k.startswith('source/')},
        files={k: ident(v) for k, v in files.items()})
    files['manifest.json'] = encoded(manifest)
    return files


def prepare(selected=False):
    out = HERE / ('candidate-selected-v1' if selected else 'candidate-full-v1')
    need(not out.exists(), 'No-clobber fresh trace candidate')
    before = tree(PARENT)
    files = derive(before, selected)
    out.mkdir()
    for name, raw in files.items():
        path = out / name
        path.parent.mkdir(parents=True, exist_ok=True)
        with path.open('xb') as stream:
            stream.write(raw)
    need(tree(out) == files and tree(PARENT) == before, 'Exact generated bytes and untouched parent')
    return dict(status='PASS_TRACE_SOURCE_DERIVATION_ONLY', candidate=str(out),
                manifest=ident(files['manifest.json']), selected=selected,
                compiler_invocations=0, runtime_sessions=0)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--selected', action='store_true')
    args = parser.parse_args()
    print(json.dumps(prepare(args.selected), indent=2))
