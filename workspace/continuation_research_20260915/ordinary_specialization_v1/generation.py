"""Fresh, reversible ordinary-only specialization; selected stub grid must never run."""
import argparse
import hashlib
import importlib.util
import json
from pathlib import Path
import sys

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
WORKSPACE = HERE.parents[1]
RESIDENT = WORKSPACE / 'continuation_research_20260914/resident_pcg_v1'
PARENT = RESIDENT / 'outline_inspect_v1/candidate-v1'
OLD_GENERATOR = RESIDENT / 'outline_inspect_v1/generation.py'
OLD_GENERATOR_SHA = '380c0a9830776566300cac9e854e7643cf26d7ae9ac89efedd4e7f0c19aa4170'
KERNEL_PARENT_SHA = 'b15469775a2416d2b61ebaaf1c26607dd7d8cfd2af7556e4c218981a968d62fa'
NATIVE_PARENT_SHA = 'cbf2b533632adb12297bc4a4d8605739a7d58a0d01ab3df458971df4d93e717b'
FRAGMENT_SHA = '8491c90caad0d19140d776a5c5f15979c8431d476b5f1c22c8de7fec67e677e6'
PARENT_MANIFEST_SHA = '8c578ac956b6be72d1088f5026a3c5330d3b70495ecdd2ecbe234a8336203948'
INSPECT_RECEIPT = RESIDENT / 'outline_inspect_v1/compile-v1/retrieved/retrieval-manifest.json'
INSPECT_RECEIPT_SHA = '0bf05dc5b13b72827cdbf921483dc2e6a112324137982ef818d97d2e2a91644d'
NATIVE = 'hypersparse_spmv/pe.csl'
CHANGED = [NATIVE, 'kernel.csl']
KERNEL_ANCHORS = ((b'        spmv_mod.begin_carry();\n',
                   b'        record_wrapper_error();\n        finish_body();\n'),)
NATIVE_ANCHORS = (
    (b'var h_mode: u32 = 0;', b'const h_mode: u32 = 0;'),
    (b'    if (mode > 1 or epoch == 0 or epoch > 65535 or\n',
     b'    if (mode != 0 or epoch == 0 or epoch > 65535 or\n'),
    (b'    h_mode = mode;\n    (native_status.*)[2] = 1;\n',
     b'    (native_status.*)[2] = 1;\n'),
)


def need(ok, message):
    if not ok:
        raise ValueError(message)


def identity(raw):
    return dict(bytes=len(raw), sha256=hashlib.sha256(raw).hexdigest())


def pinned(path, sha):
    path = Path(path)
    need(path.is_file() and not path.is_symlink(), 'Regular pinned file: ' + str(path))
    raw = path.read_bytes()
    need(identity(raw)['sha256'] == sha, 'Pinned SHA mismatch: ' + str(path))
    return raw


def replacements(raw, anchors, reverse=False):
    for old, new in (reversed(anchors) if reverse else anchors):
        before, after = (new, old) if reverse else (old, new)
        need(raw.count(before) == 1, 'Exactly one transformation anchor')
        raw = raw.replace(before, after, 1)
    return raw


def specialize_kernel(raw):
    need(identity(raw)['sha256'] == KERNEL_PARENT_SHA, 'Exact inspect-only parent kernel')
    new = replacements(raw, KERNEL_ANCHORS)
    need(reverse_kernel(new) == raw, 'Kernel reversible')
    return new


def specialize_native(raw):
    need(identity(raw)['sha256'] == NATIVE_PARENT_SHA, 'Exact dual-mode parent native')
    new = replacements(raw, NATIVE_ANCHORS)
    need(reverse_native(new) == raw, 'Native reversible')
    return new


def reverse_kernel(raw):
    restored = replacements(raw, KERNEL_ANCHORS, reverse=True)
    need(identity(restored)['sha256'] == KERNEL_PARENT_SHA, 'Kernel reversal restores pinned parent')
    return restored


def reverse_native(raw):
    restored = replacements(raw, NATIVE_ANCHORS, reverse=True)
    need(identity(restored)['sha256'] == NATIVE_PARENT_SHA, 'Native reversal restores pinned parent')
    return restored


def source_tree(root):
    root = Path(root)
    need(root.is_dir() and not root.is_symlink(), 'Regular source root')
    files = {}
    for path in root.rglob('*'):
        need(not path.is_symlink(), 'No source links')
        if path.is_file():
            files[path.relative_to(root).as_posix()] = path.read_bytes()
    return files


def parent_module():
    pinned(OLD_GENERATOR, OLD_GENERATOR_SHA)
    spec = importlib.util.spec_from_file_location('ordinary_preserved_inspect_generator', OLD_GENERATOR)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def plan():
    g = parent_module()
    original, selection, paired_receipt, selection_raw = g.lineage()
    parent_manifest_raw = pinned(PARENT / 'manifest.json', PARENT_MANIFEST_SHA)
    parent_manifest = json.loads(parent_manifest_raw)
    inspect_receipt_raw = pinned(INSPECT_RECEIPT, INSPECT_RECEIPT_SHA)
    inspect_receipt = json.loads(inspect_receipt_raw)
    fragment = pinned(PARENT / 'pilot_math.csl', FRAGMENT_SHA)
    expected = dict(original)
    expected['kernel.csl'] = g.outline(original['kernel.csl'], g.KERNEL_SHA)
    parent = source_tree(PARENT / 'source')
    need(parent == expected and len(parent) == 1010, 'Closed exact inspect-only parent tree')
    parent_files = {name: identity(raw) for name, raw in parent.items()}
    need(parent_files == parent_manifest['source_files'], 'Pinned parent source manifest')
    for name, item in parent_files.items():
        need(inspect_receipt['files']['pilot/source/' + name] == item, 'Inspect receipt binds source: ' + name)
    need(fragment == g.outline(g.pinned(g.FRAGMENT, g.FRAGMENT_SHA), g.FRAGMENT_SHA), 'Exact inspect fragment lineage')
    checks = g.helpers()
    parent_audits = g.validate_variant(original, parent['kernel.csl'],
        g.pinned(g.FRAGMENT, g.FRAGMENT_SHA), fragment, checks)
    new = dict(parent)
    new['kernel.csl'] = specialize_kernel(parent['kernel.csl'])
    new[NATIVE] = specialize_native(parent[NATIVE])
    need(sorted(n for n in new if new[n] != parent[n]) == CHANGED, 'Exactly kernel and native change')
    actual_abi = checks['capture_audit'].audit_source_abi(new['kernel.csl'].decode(), new[NATIVE].decode())
    need(actual_abi == parent_audits['abi'], 'Actual specialized source ABI unchanged')
    need(new['kernel.csl'].count(b'noinline fn ') == 1 and
         b'noinline fn pilot_inspect(' in new['kernel.csl'], 'Only accepted inspect annotation retained')
    need(new[NATIVE].count(b'if (h_mode == 1)') == 9, 'Retain all nine original branch bodies')
    # The exact reverse proofs preserve every ordinary expression, reset loop,
    # export, task/queue/DSR declaration, and callback other than the four anchors.
    assertions = {name: True for name in (
        'exact_four_anchor_specialization', 'reverse_restores_inspect_parent',
        'only_kernel_and_native_changed', 'all_1000_matrix_modules_unchanged',
        'other_1008_source_files_unchanged', 'layout_and_stubs_unchanged',
        'fragment_unchanged', 'actual_source_abi_unchanged',
        'ordinary_arithmetic_unchanged', 'reset_poison_and_exports_preserved')}
    support = [n for n in parent if not n.startswith('matrix/') and n not in
               ('kernel.csl', 'layout.csl', 'stub.csl', 'source-manifest.json')]
    need(len(support) == 6 and NATIVE in support, 'Six supporting source modules')
    result = dict(schema='resident-pcg-ordinary-only-specialization-source-v1',
        status='PASS_SOURCE_ONLY_ORDINARY_SPECIALIZATION_NOT_COMPILED',
        source_files={n: identity(v) for n, v in new.items()}, parent_source_files=parent_files,
        original_source_files={n: identity(v) for n, v in original.items()},
        changed_files=CHANGED, assertions=assertions,
        parent_kernel=identity(parent['kernel.csl']), output_kernel=identity(new['kernel.csl']),
        parent_native=identity(parent[NATIVE]), output_native=identity(new[NATIVE]),
        parent_fragment=identity(fragment), output_fragment=identity(fragment),
        lineage=dict(paired_receipt=identity(paired_receipt), selection_manifest=identity(selection_raw),
                     inspect_compile_receipt=identity(inspect_receipt_raw),
                     inspect_source_manifest=identity(parent_manifest_raw)),
        selected_owners=[0, 41, 519, 999], width=40, height=25, assignments=1000, stub_assignments=996,
        supported_modes=[0], mode1_supported=False,
        unsupported_q_ready='record_wrapper_error_then_common_done',
        admitted_behavior_scope='resident mode-0 executions only; unsupported mode-1 and unexpected Q_READY intentionally rejected',
        change=dict(anchor_count=4, changed_files=CHANGED, retained_noinline=['pilot_inspect']),
        source_audits=dict(parent_inspect_audits=parent_audits, actual_source_abi=actual_abi,
                          actual_kernel_and_native_reversal_verified=True,
                          native_lineage_exception=NATIVE,
                          unchanged_support_files={n: identity(new[n]) for n in support if n != NATIVE}),
        source_manifest_scope='source/source-manifest.json is preserved parent lineage; outer manifest describes this two-file specialization',
        compiler_invocations=0, runtime_sessions=0, network_connections=0,
        compiled_fit_proven=False, full_grid_fit_proven=False, numerical_correctness_proven=False,
        dynamic_stack_proven=False, all_invalid_state_behaviors_equivalent=False,
        stub_grid_must_never_run=True)
    provenance = {
        'paired-retrieval-manifest.json': paired_receipt, 'parent-selection.json': selection_raw,
        'inspect-retrieval-manifest.json': inspect_receipt_raw,
        'inspect-source-manifest.json': parent_manifest_raw,
        'parent-kernel.csl': parent['kernel.csl'], 'parent-native.csl': parent[NATIVE],
        'parent-pilot_math.csl': fragment,
    }
    return result, new, fragment, provenance


def validate_candidate(candidate):
    candidate = Path(candidate)
    expected, files, fragment, provenance = plan()
    need(candidate.is_dir() and not candidate.is_symlink(), 'Regular candidate directory')
    actual = source_tree(candidate / 'source')
    need(actual == files, 'Closed exact specialized source inventory')
    need((candidate / 'pilot_math.csl').read_bytes() == fragment, 'Unchanged candidate fragment')
    actual_provenance = source_tree(candidate / 'provenance')
    need(actual_provenance == provenance, 'Closed candidate provenance')
    manifest = json.loads((candidate / 'manifest.json').read_text())
    need(manifest == expected, 'Exact generated specialization manifest')
    expected_paths = {'source/' + n for n in files} | {'provenance/' + n for n in provenance} | {'manifest.json', 'pilot_math.csl'}
    all_files = source_tree(candidate)
    need(set(all_files) == expected_paths, 'Closed candidate file inventory')
    return manifest


def generate(output):
    output = Path(output)
    need(not output.exists() and not output.is_symlink(), 'Fresh output required; never overwrite')
    result, files, fragment, provenance = plan()
    output.mkdir(parents=True, exist_ok=False)
    all_files = {'source/' + n: v for n, v in files.items()}
    all_files.update({'provenance/' + n: v for n, v in provenance.items()})
    all_files.update({'pilot_math.csl': fragment, 'manifest.json': json.dumps(result, indent=2).encode()})
    for name, raw in all_files.items():
        path = output / name
        path.parent.mkdir(parents=True, exist_ok=True)
        with path.open('xb') as handle:
            handle.write(raw)
    need(validate_candidate(output) == result, 'Fresh candidate independently re-read')
    return result


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, default=HERE/'candidate-v1')
    parser.add_argument('--validate-only', type=Path)
    args = parser.parse_args()
    result = validate_candidate(args.validate_only) if args.validate_only else generate(args.output)
    print(json.dumps({k: result[k] for k in ('status', 'output_kernel', 'output_native',
        'output_fragment', 'changed_files', 'supported_modes', 'assertions')}, indent=2))
