"""Independent local lineage + linked-static adapter for one ordinary variant.

No compiler, simulator, network, source editing, or receipt promotion. Selected
and full-grid entry points retain their distinct coverage and claim boundaries.
"""
import argparse
import hashlib
import importlib.util
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
WORKSPACE = HERE.parents[1]
RESIDENT = WORKSPACE / 'continuation_research_20260914/resident_pcg_v1'
FULL_ADAPTER = WORKSPACE / 'continuation_research_20260915/resident_memory_v1/fullgrid_ready/linked_audit.py'
FULL_SHA = 'ac97387d1df388a44d42b5b4c6c5ba95f85aa27cf857dbfb3b25e8f82e49ef37'
ABI_PATH = RESIDENT / 'memory_review/capture_audit.py'
ABI_SHA = '92464fb5ffdde85b86b86df0ccc6caf8e1710b5323dd47b4d712da361c8fcf39'
SELECTED_PARENT = RESIDENT / 'outline_inspect_v1/candidate-v1/manifest.json'
SELECTED_PARENT_SHA = '8c578ac956b6be72d1088f5026a3c5330d3b70495ecdd2ecbe234a8336203948'
FULL_PARENT = RESIDENT / 'candidate-v1/manifest.json'
FULL_PARENT_SHA = 'a07e9309fa664cc6a7206a4d20db0b1fb0d1d817b910e9171d54a03f1e142f9c'
KERNEL_PARENT_SHA = 'b15469775a2416d2b61ebaaf1c26607dd7d8cfd2af7556e4c218981a968d62fa'
NATIVE_PARENT_SHA = 'cbf2b533632adb12297bc4a4d8605739a7d58a0d01ab3df458971df4d93e717b'
KERNEL_SHA = 'b048ee0a6b15eaf7e29b1f08919945f9de84ecf60618ea6cd2194ce7bdb7f1b7'
NATIVE_SHA = '7a2eff335842d9017520eddd8d07a03af89300cbb5754f5435fe700b3b042e58'
FRAGMENT_SHA = '8491c90caad0d19140d776a5c5f15979c8431d476b5f1c22c8de7fec67e677e6'
NATIVE = 'hypersparse_spmv/pe.csl'
KERNEL_ANCHORS = ((b'        spmv_mod.begin_carry();\n',
                   b'        record_wrapper_error();\n        finish_body();\n'),)
NATIVE_ANCHORS = (
    (b'var h_mode: u32 = 0;', b'const h_mode: u32 = 0;'),
    (b'    if (mode > 1 or epoch == 0 or epoch > 65535 or\n',
     b'    if (mode != 0 or epoch == 0 or epoch > 65535 or\n'),
    (b'    h_mode = mode;\n    (native_status.*)[2] = 1;\n',
     b'    (native_status.*)[2] = 1;\n'))


def need(ok, message):
    if not ok:
        raise ValueError(message)


def ident(raw):
    return dict(bytes=len(raw), sha256=hashlib.sha256(raw).hexdigest())


def read(path):
    path = Path(path)
    need(path.is_file() and not path.is_symlink(), 'Regular local evidence file')
    return path.read_bytes()


def pinned(path, sha):
    raw = read(path)
    need(ident(raw)['sha256'] == sha, 'Pinned preserved source/helper: ' + str(path))
    return raw


def module(path, sha, name):
    pinned(path, sha)
    spec = importlib.util.spec_from_file_location(name, path)
    result = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(result)
    return result


def reverse_exact(raw, anchors, parent_sha):
    """Independent reverse proof; no generator import or relaxed native pins."""
    original = raw
    for before, after in reversed(anchors):
        need(raw.count(after) == 1, 'Unique reviewed specialization reverse anchor')
        raw = raw.replace(after, before, 1)
    need(ident(raw)['sha256'] == parent_sha, 'Reverse restores exact pinned parent')
    forward = raw
    for before, after in anchors:
        need(forward.count(before) == 1, 'Unique reviewed forward anchor')
        forward = forward.replace(before, after, 1)
    need(forward == original, 'Exact four-anchor forward/reverse equality')
    return raw


def expected_sources(kind):
    if kind == 'selected':
        return json.loads(pinned(SELECTED_PARENT, SELECTED_PARENT_SHA))['source_files']
    need(kind == 'full-grid', 'Explicit selected or full-grid source kind')
    manifest = json.loads(pinned(FULL_PARENT, FULL_PARENT_SHA))
    return {n[7:]: pin for n, pin in manifest['files'].items() if n.startswith('source/')}


def source_contract(sources, read_source, kind):
    baseline = expected_sources(kind)
    need(set(sources) == set(baseline) and len(sources) == (1010 if kind == 'selected' else 1009),
         'Exact source inventory for declared coverage; no stub promotion')
    allowed = {'kernel.csl', NATIVE} | ({'source-manifest.json'} if kind == 'full-grid' else set())
    need(all(sources[n] == pin for n, pin in baseline.items() if n not in allowed),
         'All matrix, layout and five other supporting source pins unchanged')
    matrices = {n for n in sources if n.startswith('matrix/')}
    need(matrices == {f'matrix/pe_{i:04d}.csl' for i in range(1000)}, 'Exact 1000 matrix modules')
    kernel, native = read_source('kernel.csl'), read_source(NATIVE)
    need(ident(kernel) == sources['kernel.csl'] and ident(native) == sources[NATIVE],
         'Actual specialized bytes agree with source inventory')
    need(ident(kernel)['sha256'] == KERNEL_SHA and ident(native)['sha256'] == NATIVE_SHA,
         'Exact independently reviewed specialization output identities')
    reverse_exact(kernel, KERNEL_ANCHORS, KERNEL_PARENT_SHA)
    reverse_exact(native, NATIVE_ANCHORS, NATIVE_PARENT_SHA)
    abi_module = module(ABI_PATH, ABI_SHA, 'ordinary_actual_source_abi')
    abi = abi_module.audit_source_abi(kernel.decode('utf8'), native.decode('utf8'))
    need(kernel.count(b'noinline fn ') == 1 and b'noinline fn pilot_inspect(' in kernel,
         'Inspect-only annotation retained; no additional outlined helpers')
    support = {n: pin for n, pin in baseline.items() if not n.startswith('matrix/')
               and n not in ('kernel.csl', 'layout.csl', 'source-manifest.json', 'stub.csl', NATIVE)}
    need(len(support) == 5, 'Exactly five unchanged supporting modules')
    return dict(source_kind=kind, kernel=ident(kernel), native=ident(native),
                parent_kernel_sha256=KERNEL_PARENT_SHA, parent_native_sha256=NATIVE_PARENT_SHA,
                exact_four_anchor_reversal=True, native_lineage_exception=NATIVE,
                unchanged_support_files=support, unchanged_matrix_modules=1000,
                source_files=len(sources), actual_source_abi=abi, supported_modes=[0], mode1_supported=False,
                unexpected_q_ready='record_wrapper_error_then_common_done',
                all_invalid_state_behaviors_equivalent=False, numerical_correctness_proven=False)


def read_tree(root):
    root = Path(root)
    need(root.is_dir() and not root.is_symlink(), 'Regular source tree')
    resolved = root.resolve()
    result = {}
    for path in root.rglob('*'):
        need(not path.is_symlink() and path.resolve().is_relative_to(resolved), 'Closed regular source paths')
        if path.is_file():
            result[path.relative_to(root).as_posix()] = ident(read(path))
    return result


def check_generated_source(candidate):
    """Source-only selected candidate check, not compile or fit acceptance."""
    candidate = Path(candidate)
    source = candidate / 'source'
    records = read_tree(source)
    proof = source_contract(records, lambda n: read(source / n), 'selected')
    generation = json.loads(read(candidate / 'manifest.json'))
    check_selected_manifest(generation, records, proof)
    need(ident(read(candidate / 'pilot_math.csl'))['sha256'] == FRAGMENT_SHA, 'Unchanged inspect math fragment')
    return proof


def check_selected_manifest(generation, records, proof):
    need(generation['schema'] == 'resident-pcg-ordinary-only-specialization-source-v1'
         and generation['status'] == 'PASS_SOURCE_ONLY_ORDINARY_SPECIALIZATION_NOT_COMPILED',
         'Explicit ordinary-specialization source manifest')
    need(generation['source_files'] == records and generation['parent_source_files'] == expected_sources('selected'),
         'Selected manifest binds exact actual and inspect-only parent source inventories')
    need(generation['changed_files'] == [NATIVE, 'kernel.csl']
         and generation['supported_modes'] == [0] and generation['mode1_supported'] is False,
         'Exactly two changed files and explicit capability narrowing')
    need(generation['output_kernel'] == proof['kernel'] and generation['output_native'] == proof['native']
         and generation['stub_grid_must_never_run'] is True
         and generation['selected_owners'] == [0, 41, 519, 999], 'Exact selected-only lineage')


def inspect_selected(retrieved, receipt_sha256):
    full = module(FULL_ADAPTER, FULL_SHA, 'ordinary_fullgrid_parent')
    selected, legacy, _, _, _ = full.helpers()
    # The preserved inspector owns complete custody and linked selected/stub checks.
    selected.authenticate(retrieved, receipt_sha256, 'pilot/build', 'logs/pilot.status.json')
    root = Path(retrieved)
    source = root / 'pilot/source'
    records = read_tree(source)
    proof = source_contract(records, lambda n: read(source / n), 'selected')
    generation = json.loads(read(root / 'generation-manifest.json'))
    check_selected_manifest(generation, records, proof)
    result = selected.inspect_retrieval(retrieved, receipt_sha256)
    result.update(ordinary_source_lineage=proof, source_manifest=ident(read(root / 'generation-manifest.json')),
                  producer=ident(read(Path(__file__))))
    return result


def fullgrid_source_identity(root, actual, package, selected, legacy):
    """Exact prospective full-grid contract; never synthesize old PASS records."""
    need(package['params'] == legacy.PARAMS and package['static_limit_bytes'] == 48128
         and package['representation'] == 'symmetric-seed0-permutation' and package['permutation_seed'] == 0,
         'Frozen geometry, seed0 and reserve')
    records = {n[7:]: pin for n, pin in actual.items() if n.startswith('source/')}
    proof = source_contract(records, lambda n: read(root / 'source' / n), 'full-grid')
    need(all(package['files'].get('source/' + n) == pin for n, pin in records.items()), 'All source bytes package-bound')
    need(package['source_kernel_sha256'] == proof['kernel']['sha256']
         and package['source_layout_sha256'] == records['layout.csl']['sha256']
         and package['source_native_sha256'] == proof['native']['sha256'], 'Exact declared kernel/layout/native pins')
    initializer = read(root / 'initializer-manifest.json')
    need(ident(initializer)['sha256'] == package['initializer_manifest_sha256'] == legacy.MANIFEST_SHA,
         'Unchanged frozen matrix initializer proof')
    raw = read(root / 'source-generation-manifest.json')
    need(ident(raw)['sha256'] == package['source_generation_manifest_sha256'], 'Exact full-grid generation receipt')
    generation = json.loads(raw)
    need(generation['schema'] == 'resident-two-update-source-input-v1'
         and generation['status'] == 'PASS_HOST_SOURCE_AND_INPUT_PREPARATION_NOT_COMPILED'
         and generation['supported_modes'] == [0] and generation['mode1_supported'] is False
         and generation['source_native_sha256'] == proof['native']['sha256'], 'Explicit full-grid specialization schema')
    need(generation['source_baseline_initializer_manifest']['sha256'] == legacy.MANIFEST_SHA,
         'Generation preserves initializer lineage')
    need({n[7:]: pin for n, pin in generation['files'].items() if n.startswith('source/')} == records
         and all(actual.get(n) == pin for n, pin in generation['files'].items()), 'Exact full generation products')
    authored = json.loads(read(root / 'source/source-manifest.json'))
    need(authored['schema'] == 'resident-two-update-source-v1' and authored['status'] == 'GENERATED_UNCOMPILED'
         and authored['outputs'] == {n: pin for n, pin in records.items() if n != 'source-manifest.json'}
         and authored['qualified_initializer_manifest']['sha256'] == legacy.MANIFEST_SHA,
         'Authored source manifest inventories actual specialized full-grid bytes')
    fragment = read(root / 'provenance/pilot-math.csl')
    need(ident(fragment)['sha256'] == FRAGMENT_SHA and read(root / 'source/kernel.csl').count(fragment.rstrip()) == 1,
         'Exact unchanged inspect fragment embedded once')
    preflight = json.loads(read(root / 'source-preflight.json'))
    need(preflight['status'] == 'PASS_FROZEN_ORDINARY_SPECIALIZATION_SOURCE_RELATIONSHIPS'
         and preflight['source_files_checked'] == 1009 and preflight['matrix_initializers_unchanged'] == 1000
         and preflight['supporting_csl_files_unchanged'] == 5
         and preflight['modified_csl_files'] == ['kernel.csl', 'layout.csl', NATIVE]
         and preflight['kernel_sha256'] == proof['kernel']['sha256']
         and preflight['layout_sha256'] == records['layout.csl']['sha256']
         and preflight['native_sha256'] == proof['native']['sha256']
         and preflight['native_parent_sha256'] == NATIVE_PARENT_SHA,
         'Explicit compiler preflight for one reviewed native exception')
    proof.update(layout=records['layout.csl'], fragment=ident(fragment), source_generation_manifest=ident(raw))
    return proof


def inspect_fullgrid(retrieved, receipt_sha256):
    full = module(FULL_ADAPTER, FULL_SHA, 'ordinary_fullgrid_parent')
    selected, _, _, _, _ = full.helpers()
    authenticate = selected.derived_function(full.authenticate, source_identity=fullgrid_source_identity)
    inspect = selected.derived_function(full.inspect_retrieval, authenticate=authenticate)
    result = inspect(retrieved, receipt_sha256)
    result.update(producer=ident(read(Path(__file__))), ordinary_only_variant=True,
                  supported_modes=[0], mode1_supported=False, all_invalid_state_behaviors_equivalent=False)
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--coverage', choices=['selected', 'full-grid'], required=True)
    parser.add_argument('--retrieved', type=Path, required=True)
    parser.add_argument('--receipt-sha256', required=True)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    need(not args.output.exists() and args.output.resolve().parent == HERE, 'Fresh ordinary-specialization output child')
    args.output.mkdir(exist_ok=False)
    try:
        result = (inspect_selected if args.coverage == 'selected' else inspect_fullgrid)(args.retrieved, args.receipt_sha256)
    except Exception as exc:
        result = dict(status='FAIL_ORDINARY_SPECIALIZATION_LINKED_AUDIT', error=repr(exc), compiler_invoked=False,
                      runtime_executed=False, numerical_correctness_proven=False, full_grid_static_layout_proven=False)
    with (args.output / 'result.json').open('x', encoding='utf8') as stream:
        json.dump(result, stream, indent=2, allow_nan=False)
        stream.write('\n')
    print(json.dumps({k: result[k] for k in ('status', 'error', 'max_static_end', 'representative_max_static_end') if k in result}))
    return 0 if result['status'].startswith('PASS_') else 2


if __name__ == '__main__':
    raise SystemExit(main())
