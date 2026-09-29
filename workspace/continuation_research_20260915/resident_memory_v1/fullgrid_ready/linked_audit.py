"""Local full-grid static-only adapter. No compiler, network, or runtime calls.

The preserved root-aware image checks are reused with owner domain 0..999.
Source identities come from the explicitly supplied, authenticated compile
receipt, package, and generation manifests. This is not a source-semantics
review or evidence that a future simulator run will be correct.
"""
import argparse
import importlib.util
import json
from pathlib import Path
import re

HERE = Path(__file__).resolve().parent
WORKSPACE = HERE.parents[2]
SELECTED_PATH = WORKSPACE / 'continuation_research_20260914/resident_pcg_v1/outline_reduce_v1/linked_diagnostic.py'
SELECTED_SHA = '4bb373b264cf8a674712c4f4b82d56096f375b2fb8dc51f09dc0de113181f013'
OWNERS = tuple(range(1000))
PASS = 'PASS_FULL_GRID_LINKED_ABI_STATIC_RESERVE_ONLY'


def need(ok, message):
    if not ok:
        raise ValueError(message)


def helpers():
    import hashlib
    raw = SELECTED_PATH.read_bytes()
    need(not SELECTED_PATH.is_symlink() and hashlib.sha256(raw).hexdigest() == SELECTED_SHA,
         'Pinned preserved root-aware adapter')
    spec = importlib.util.spec_from_file_location('fullgrid_selected_preserved', SELECTED_PATH)
    selected = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(selected)
    legacy = selected.legacy_module()
    named = selected.derived_function(selected.named_for_owner, SELECTED=OWNERS)
    bind = selected.derived_function(selected.bind_owner, SELECTED=OWNERS)
    analyze = selected.derived_function(selected.analyze_image, bind_owner=bind, named_for_owner=named)
    return selected, legacy, named, bind, analyze


def source_identity(root, actual, package, selected, legacy):
    """Bind exact full-grid source bytes without hard-coding one candidate hash."""
    read = selected.read
    need(package['params'] == legacy.PARAMS and package['static_limit_bytes'] == 48128,
         'Unchanged full-grid geometry and prospective reserve')
    need(package['representation'] == 'symmetric-seed0-permutation' and package['permutation_seed'] == 0,
         'Frozen seed0 representation')
    sources = {n[7:]: pin for n, pin in actual.items() if n.startswith('source/')}
    initializer_raw = read(root / 'initializer-manifest.json')
    need(selected.identity(initializer_raw)['sha256'] == package['initializer_manifest_sha256'] == legacy.MANIFEST_SHA,
         'Pinned complete seed0 initializer manifest')
    initializer = json.loads(initializer_raw)
    baseline = initializer['sources']
    need(len(sources) == 1009 and set(sources) == set(baseline), 'Exact full-grid source inventory; no stubs')
    need({n for n in sources if n.startswith('matrix/')} == {f'matrix/pe_{i:04d}.csl' for i in OWNERS},
         'Exactly 1000 authored matrix modules')
    changes = {'kernel.csl', 'layout.csl', 'source-manifest.json'}
    need(all(sources[n] == pin for n, pin in baseline.items() if n not in changes),
         'Every matrix and supporting CSL source unchanged')
    need(all(package['files'].get('source/' + n) == pin for n, pin in sources.items()),
         'Complete source inventory bound by package')
    need(sources['kernel.csl']['sha256'] == package['source_kernel_sha256']
         and sources['layout.csl']['sha256'] == package['source_layout_sha256'],
         'Actual kernel/layout identity equals compiler package')
    generation_raw = read(root / 'source-generation-manifest.json')
    need(selected.identity(generation_raw)['sha256'] == package['source_generation_manifest_sha256'],
         'Exact generation manifest supplied by compile receipt')
    generation = json.loads(generation_raw)
    need(generation['schema'] == 'resident-two-update-source-input-v1'
         and generation['status'] == 'PASS_HOST_SOURCE_AND_INPUT_PREPARATION_NOT_COMPILED',
         'Full-grid resident source-generation schema')
    need(generation['source_baseline_initializer_manifest']['sha256'] == legacy.MANIFEST_SHA,
         'Generation retains pinned initializer lineage')
    need({n[7:]: pin for n, pin in generation['files'].items() if n.startswith('source/')} == sources,
         'Generation inventories exactly the actual full-grid source')
    need(all(actual.get(n) == pin for n, pin in generation['files'].items()),
         'All source-generation products remain byte-identical')
    authored = json.loads(read(root / 'source/source-manifest.json'))
    need(authored['schema'] == 'resident-two-update-source-v1'
         and authored['status'] == 'GENERATED_UNCOMPILED'
         and authored['outputs'] == {n: pin for n, pin in sources.items() if n != 'source-manifest.json'},
         'Authored source manifest inventories actual full-grid source')
    need(authored['qualified_initializer_manifest']['sha256'] == legacy.MANIFEST_SHA,
         'Authored source retains pinned initializer lineage')
    need(authored['kernel_transformation']['generated_kernel_sha256'] == package['source_kernel_sha256']
         and authored['kernel_transformation']['baseline_kernel_sha256'] == baseline['kernel.csl']['sha256'],
         'Explicit old/new kernel lineage')
    fragment = read(root / 'provenance/pilot-math.csl')
    kernel = read(root / 'source/kernel.csl')
    need(fragment.rstrip() and kernel.count(fragment.rstrip()) == 1, 'Exact full math fragment embedded once')
    preflight = json.loads(read(root / 'source-preflight.json'))
    need(preflight['status'] == 'PASS_FROZEN_RESIDENT_SOURCE_RELATIONSHIPS'
         and preflight['source_files_checked'] == 1009
         and preflight['matrix_initializers_unchanged'] == 1000
         and preflight['supporting_csl_files_unchanged'] == 6
         and preflight['kernel_sha256'] == sources['kernel.csl']['sha256']
         and preflight['layout_sha256'] == sources['layout.csl']['sha256'],
         'Compiler preflight binds exact full-grid source identities')
    return dict(kernel=sources['kernel.csl'], layout=sources['layout.csl'], fragment=selected.identity(fragment),
                source_generation_manifest=selected.identity(generation_raw),
                source_files=1009, unchanged_matrix_modules=1000,
                identity_scope='Source bytes authenticated by supplied compile receipt; semantics review remains separate')


def authenticate(retrieved, receipt_sha256, selected, legacy):
    need(re.fullmatch('[0-9a-f]{64}', receipt_sha256) is not None, 'Explicit lowercase SHA256 receipt')
    root = Path(retrieved)
    need(root.is_dir() and not root.is_symlink(), 'Regular retrieved root')
    root = root.resolve(strict=True)
    raw = selected.read(root / 'retrieval-manifest.json')
    need(selected.identity(raw)['sha256'] == receipt_sha256, 'Exact supplied retrieval receipt')
    receipt = json.loads(raw)
    actual = {}
    for path in root.rglob('*'):
        need(not path.is_symlink() and path.resolve().is_relative_to(root), 'Closed nonlinked evidence paths')
        if path.is_file():
            actual[path.relative_to(root).as_posix()] = selected.identity(selected.read(path))
    need(set(actual) == set(receipt['files']) | {'retrieval-manifest.json'}, 'Closed returned inventory')
    for name, pin in receipt['files'].items():
        selected.safe_relative(name)
        need(actual[name] == pin, 'Authenticated returned bytes: ' + name)
    need(receipt['guard_phase'] == 'awaiting_results' and receipt['shutdown_armed'] is False,
         'Compile receipt captured with result guard held')
    status = json.loads(selected.read(root / 'logs/compile.status.json'))
    need(status['known_terminated'] is True and type(status['returncode']) is int and status['returncode'] == 0
         and status['timeout'] is False and status['descendants_after_leader_exit'] == [],
         'One known-terminated successful compiler')
    operation = json.loads(selected.read(root / 'operation.json'))
    need(type(operation['compile_invocations']) is int and operation['compile_invocations'] == 1
         and type(operation['runtime_sessions_requested']) is int and operation['runtime_sessions_requested'] == 0
         and type(operation['scientific_entrypoints']) is int and operation['scientific_entrypoints'] == 0,
         'Single full-grid compile-only operation scope')
    package = json.loads(selected.read(root / 'package-manifest.json'))
    need(package['compile_invocations'] == 1 and package['runtime_sessions'] == 0
         and package['scientific_entrypoints'] == 0, 'Package compile-only scope')
    need(all(actual.get(n) == pin for n, pin in package['files'].items()), 'All packaged bytes unchanged')
    expected_args = [
        '/home/ubuntu/software/cerebras/sdk/cs_sdk/cs_python', '-B',
        '/cb/toolchains/cslang/rel-sdk-2.10.0/202604012315-1813-1394a6ea/bin/cslc',
        '--arch=wse3', './layout.csl',
        '--params=' + ','.join(f'{k}:{v}' for k, v in legacy.PARAMS.items()),
        '--fabric-dims=47,27', '--fabric-offsets=4,1', '-o', package['remote_namespace'] + '/build',
        '--memcpy', '--channels', '1', '--width-west-buf=0', '--width-east-buf=0']
    need(status['args'] == expected_args, 'Exact compiler invocation against declared full-grid layout/build')
    source = source_identity(root, actual, package, selected, legacy)
    inventory = {n[6:]: pin for n, pin in actual.items() if n.startswith('build/')}
    need(inventory, 'Authenticated nonempty build inventory')
    legacy.require_preruntime_inventory(inventory)
    need(not any(n.startswith(('generated/', 'sim')) for n in inventory), 'No runtime materialization in build')
    return root, inventory, dict(receipt_sha256=receipt_sha256, authenticated_returned_files=len(actual),
                                compiler_known_terminated=True, compiler_returncode=0, source=source)


def summarize(images):
    owners = [row['owner'] for row in images]
    need(len(owners) == 1000 and all(type(owner) is int for owner in owners)
         and len(set(owners)) == 1000 and set(owners) == set(OWNERS),
         'Exactly 1000 distinct complete matrix-payload owners')
    for row in images:
        need(type(row['static_end']) is int and 0 <= row['static_end'] <= 49152, 'Valid static endpoint')
        need(row['reserve_pass'] is (row['static_end'] <= 48128), 'Unchanged 48128-byte reserve gate')
        need(row['static_headroom'] == 49152 - row['static_end'], 'Consistent static headroom')
    passed = all(row['reserve_pass'] for row in images)
    return dict(status=PASS if passed else 'FAIL_FULL_GRID_STATIC_RESERVE',
                stored_compute_images=1000, inspected_full_images=1000, compile_only_stub_images=0,
                complete_owner_coverage=True, max_static_end=max(row['static_end'] for row in images),
                minimum_static_headroom=min(row['static_headroom'] for row in images),
                all_reserve_pass=passed, required_max_static_end=48128, reserve_bytes=1024,
                full_grid_static_layout_proven=passed, images=sorted(images, key=lambda row: row['owner']),
                compiler_invoked=False, runtime_executed=False, numerical_correctness_proven=False,
                dynamic_stack_or_runtime_fit_proven=False, export_runtime_binding_proven=False,
                physical_placement_proven=False, full_solver_qualified=False)


def inspect_retrieval(retrieved, receipt_sha256):
    selected, legacy, named, bind, analyze = helpers()
    root, inventory, custody = authenticate(retrieved, receipt_sha256, selected, legacy)
    init, scanner, gate = legacy.helpers()
    scanner.MATRIX = dict(scanner.MATRIX, mat_vals_buf=5520, mat_rows_buf=2760)
    raw = selected.read(legacy.BASE / 'partition_candidate_v1/initializer-manifest.json')
    need(selected.identity(raw)['sha256'] == legacy.MANIFEST_SHA, 'Pinned local initializer identity')
    by_payload = init.verify_manifest(json.loads(raw))
    build = root / 'build'
    gate.check_params(json.loads(selected.read(build / 'out.json'))['params'], legacy.PARAMS)
    paths = sorted((build / 'bin').glob('*.elf'))
    need(len(paths) == 1000, 'Exactly 1000 stored compute ELF files')
    need({p.relative_to(build).as_posix() for p in paths} == {n for n in inventory if n.endswith('.elf')},
         'Only the complete compute ELF inventory; no auxiliary images')
    images = []
    for path in paths:
        name = path.relative_to(build).as_posix()
        data = selected.read(path)
        need(selected.identity(data) == inventory[name], 'ELF unchanged during inspection')
        images.append(analyze(data, name, legacy, init, scanner, gate, by_payload))
    result = summarize(images)
    result.update(custody=custody, producer=selected.identity(selected.read(Path(__file__))),
                  reused_root_aware_adapter_sha256=SELECTED_SHA, preserved_legacy_audit_sha256=selected.LEGACY_SHA,
                  limitations=[
        'Static-only full-grid inspection; no simulator execution or numerical acceptance.',
        'The 1024-byte reserve is prospective slack, not a dynamic stack/spill bound.',
        'Exact source bytes are receipt-bound; source semantics and compiler correctness are separate reviews.',
        'Matrix payload identifies logical ownership, not physical placement.',
        'Named backing and complete matrix-copy checks do not exclude anonymous or encoded compiler copies.',
        'All seven exported backings and four control-state objects are mandatory; only nonroot pilot_clock may be absent.'])
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--retrieved', type=Path, required=True)
    parser.add_argument('--receipt-sha256', required=True)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    need(args.output.resolve().parent == HERE and not args.output.exists(), 'Fresh output child of fullgrid_ready')
    args.output.mkdir(exist_ok=False)
    try:
        result = inspect_retrieval(args.retrieved, args.receipt_sha256)
    except Exception as exc:
        result = dict(status='FAIL_FULL_GRID_LINKED_AUDIT', error=repr(exc), compiler_invoked=False,
                      runtime_executed=False, numerical_correctness_proven=False,
                      full_grid_static_layout_proven=False, dynamic_stack_or_runtime_fit_proven=False)
    with (args.output / 'result.json').open('x', encoding='utf8') as stream:
        json.dump(result, stream, indent=2, allow_nan=False)
        stream.write('\n')
    print(json.dumps({k: result[k] for k in ('status', 'error', 'max_static_end', 'minimum_static_headroom') if k in result}))
    return 0 if result['status'] == PASS else 2


if __name__ == '__main__':
    raise SystemExit(main())
