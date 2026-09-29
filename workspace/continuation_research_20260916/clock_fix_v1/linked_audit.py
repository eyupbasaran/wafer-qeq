"""Strict all-owner static audit for the exact one-line clock correction."""
import argparse
import hashlib
import importlib.util
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
OLD = HERE.parent / 'grid_pilot_v1'
MANIFEST_SHA = '18d432338266dfc4c3f3370770f1230b0858eea548442a53abf6b7c19dcb1ab9'
CONTRACT_SHA = 'ee8addd04777831d849c00767592e03aa136f3b29b6b46ed66b42bfe46805cc8'
LAUNCH_SHA = 'ab14a2a2a0f5f3bb8f38f8454cb85d6af9c756a8f0e47c19f1c2ba46cfd40eef'
RUNNER_SHA = 'bbcd7f0b4bf51e2a2e2d63e26896ba5fb0bf2b01130cc7d12522f6ace67d1da8'
OLD_AUDITOR_SHA = 'dc182568567a685f22426a7ded438ffa074a6f4e2701668ea2241c69933846f2'
PARENT_AUDIT_SHA = '2c2b76b2a3fb908672aeedcddc1997d7e1f3cf8ae32c880cba5dd10a4e757e65'
PACKAGE_SCHEMA = 'resident-clockfix50x30-fullgrid-compile-v1'
JOB = 'resident-clockfix50x30-compile-v1-20260916'
NAMESPACE = '/home/ubuntu/qeq-resident-pcg-clockfix50x30-20260916-compile-v1'
BOUNDS = dict(compile_seconds=1800, runner_seconds=1980, outer_seconds=2040, transport_seconds=2220)
OWNERS = list(range(1500))


def need(ok, message):
    if not ok: raise ValueError(message)


def ident(raw):
    return dict(bytes=len(raw), sha256=hashlib.sha256(raw).hexdigest())


def read(path):
    p = Path(path)
    need(p.is_file() and not p.is_symlink(), 'Regular evidence file')
    return p.read_bytes()


def module(path, sha, name):
    need(ident(read(path))['sha256'] == sha, 'Pinned auditor/helper: ' + str(path))
    s = importlib.util.spec_from_file_location(name, path)
    m = importlib.util.module_from_spec(s); s.loader.exec_module(m)
    return m


def tools():
    contract = module(HERE / 'contract.py', CONTRACT_SHA, 'clock_static_contract')
    old = module(OLD / 'fullgrid_linked_audit.py', OLD_AUDITOR_SHA, 'clock_static_oldfull')
    return contract, old, old.load_selected()


def source_contract(candidate, loaded=None):
    c, old, helper = loaded or tools()
    files = c.tree(candidate); raw = files.pop('manifest.json')
    parent = OLD / 'full-candidate-50x30-v1'
    producers = {n: read(HERE / n) for n in ('prepare.py', 'contract.py')}
    relation = c.validate(files, raw, read(parent / 'manifest.json'), read(parent / 'source/kernel.csl'),
                          read(parent / 'source/source-manifest.json'), producers, MANIFEST_SHA)
    # This original gate also binds all1500 exact matrix arrays, chi/B words,
    # inner manifests and the selected-to-full source history. No relaxation.
    pm, payloads, pmid, old_proof, _ = old.source_contract(parent, c.PARENT_MANIFEST_SHA, helper)
    m = json.loads(raw)
    need(m['params'] == helper.PARAMS and m['sources']['layout.csl'] == pm['sources']['layout.csl'],
         'Unchanged geometry and complete all-owner placement source')
    predecessor_raw = read(OLD / 'full-audit-v1/result.json')
    need(ident(predecessor_raw)['sha256'] == PARENT_AUDIT_SHA, 'Exact full parent static result')
    predecessor = json.loads(predecessor_raw)
    need(predecessor['status'] == 'PASS_FULLGRID1500_LINKED_STATIC_ONLY'
         and predecessor['all_owners_reserve_pass'] is True and predecessor['max_static_end'] == 46976
         and predecessor['required_max_static_end'] == 48128 and len(predecessor['images']) == 1500,
         'Qualified full parent static layout, without implying new fit')
    proof = dict(status='PASS_CLOCKFIX_FULLGRID_SOURCE_ONLY', relation=relation,
        original_full_source_proof=old_proof, original_full_static_audit_sha256=PARENT_AUDIT_SHA,
        exact_matrix_payload_owners=len(payloads), compiled=False, timing_qualified=False, runtime_executed=False)
    return m, payloads, ident(raw), proof, predecessor


def check_scope(package, receipt, manifest, mid):
    need(receipt['job'] == JOB and type(receipt['returncode']) is int and receipt['returncode'] == 0,
         'Exact clock-fix compile job and successful operation return')
    need(package['schema'] == PACKAGE_SCHEMA and package['remote_namespace'] == NAMESPACE
         and package['bounds'] == BOUNDS and package['params'] == manifest['params'], 'Exact compile package scope')
    need(package['compile_invocations_max'] == 1 and package['runtime_sessions'] == package['scientific_entrypoints'] == 0,
         'One compiler only, no runtime or science')
    need(package['candidate_manifest_sha256'] == mid['sha256'] == MANIFEST_SHA
         and package['selected_owners'] is None and package['clock_source_lineage'] == manifest['clock_fix'],
         'Exact all-real clock-only lineage')
    need(package['prior_receipt_sha256'] == '9916f0e98d29055631d7a188908c9f45ff493b27f2d5e8bcab3bd3d3df4d6c1f',
         'Acknowledged runtime-v2 is the direct predecessor')
    need(package['files']['remote_once.py']['sha256'] == RUNNER_SHA
         and package['files']['clock_contract.py']['sha256'] == CONTRACT_SHA, 'Exact compiled-operation producers')


def authenticate(helper, old, retrieved, receipt_sha, manifest, mid):
    root = Path(retrieved)
    expected = HERE / 'compile_transport_v1/compile-v1/retrieved'
    need(root.resolve() == expected.resolve(), 'Only this fresh compile namespace is eligible')
    launch = module(HERE / 'compile_transport_v1/launch_once.py', LAUNCH_SHA, 'clock_static_launch')
    receipt = json.loads(read(root / 'retrieval-manifest.json'))
    package = json.loads(read(root / 'package-manifest.json'))
    check_scope(package, receipt, manifest, mid)
    intent = json.loads(read(root.parent / 'intent.json'))
    complete = dict(job=JOB, returncode=0, guard_phase='awaiting_results', shutdown_armed=False)
    delivered = launch.verify_return(root, intent['manifest'], complete)
    need(delivered['receipt_sha256'] == receipt_sha, 'Exact transport receipt independently reverified')
    # Fresh function globals select only the new schema; every old ABI,
    # inventory, compiler-termination and no-runtime condition is retained.
    check = helper.derived(old.authenticate, FULL_PACKAGE_SCHEMA=PACKAGE_SCHEMA)
    build, inventory, custody = check(helper, root, receipt_sha, manifest, mid)
    need(all(ident(read(root / n)) == pin for n, pin in manifest['files'].items()), 'All actual compiled candidate bytes')
    custody.update(job=JOB, namespace=NAMESPACE, candidate_manifest=mid,
                   returned_files_reverified=delivered['files'])
    return build, inventory, custody


def summarize(helper, images, parent):
    result = helper.summarize(images, OWNERS, 1500, 0)
    passed = result.pop('all_selected_reserve_pass')
    result.update(status='PASS_CLOCKFIX_FULLGRID1500_LINKED_STATIC_ONLY' if passed else 'FAIL_CLOCKFIX_FULLGRID1500_STATIC_RESERVE',
        coverage='1500 real owners; zero stubs', all_owners_reserve_pass=passed,
        full_grid_static_layout_proven=passed, max_static_end=result.pop('selected_max_static_end'))
    result.pop('selected_owners')
    prior = {r['owner']: r for r in parent['images']}
    need(set(prior) == set(OWNERS) and len(parent['images']) == 1500, 'Exact all-owner parent comparison')
    result['parent_static_endpoint_comparison'] = [dict(owner=r['owner'],
        old_static_end=prior[r['owner']]['static_end'], new_static_end=r['static_end'],
        delta_bytes=r['static_end']-prior[r['owner']]['static_end']) for r in result['images']]
    result['timing_qualified'] = False
    return result


def inspect(candidate, retrieved, receipt_sha):
    loaded = tools(); c, old, helper = loaded
    m, payloads, mid, source_proof, parent = source_contract(candidate, loaded)
    build, inventory, custody = authenticate(helper, old, retrieved, receipt_sha, m, mid)
    hs = helper.helpers(helper.matrix_spec(m['params'])); _, _, scanner, gate = hs
    gate.check_params(json.loads(read(build / 'out.json'))['params'], m['params'])
    paths = sorted((build / 'bin').glob('*.elf')); need(len(paths) == 1500, 'All1500 full compute ELFs')
    images = []
    for path in paths:
        name = path.relative_to(build).as_posix(); raw = read(path)
        need(ident(raw) == inventory[name], 'ELF unchanged during audit')
        _, symbols = scanner.parse_symbols(raw)
        need(not any(s['name'].startswith('stub_value_') for s in symbols), 'No stub compute images')
        images.append(helper.analyze_image(raw, name, hs, payloads, OWNERS))
    result = summarize(helper, images, parent)
    result.update(source_lineage=source_proof, custody=custody, producer=ident(read(__file__)),
        unchanged_elf_rules_sha256=old.SELECTED_TOOL_SHA,
        limitations=['Static matrix/ABI/storage only; no runtime, dynamic-stack or numerical qualification.',
                     'All seven exports, four controls and named private backings remain strict.',
                     'Source clock fix still requires the unchanged runtime monotonicity gate.',
                     'Removing a clock reset does not establish performance or full-solver convergence.'])
    return result


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--candidate', type=Path, default=HERE / 'candidate-full-v1')
    p.add_argument('--source-only', action='store_true'); p.add_argument('--retrieved', type=Path)
    p.add_argument('--receipt-sha256'); p.add_argument('--output', type=Path, required=True); a = p.parse_args()
    need(a.output.resolve().parent == HERE and not a.output.exists(), 'Fresh local output child')
    need((a.source_only and a.retrieved is None and a.receipt_sha256 is None)
         or (not a.source_only and a.retrieved is not None and a.receipt_sha256), 'Explicit source-only or receipt-bound audit')
    a.output.mkdir(exist_ok=False)
    try:
        result = source_contract(a.candidate)[3] if a.source_only else inspect(a.candidate, a.retrieved, a.receipt_sha256)
    except Exception as exc:
        result = dict(status='FAIL_CLOCKFIX_SOURCE_OR_STATIC_AUDIT', error=repr(exc),
                      runtime_executed=False, compiler_invoked=False, timing_qualified=False)
    with (a.output / 'result.json').open('x', encoding='utf8') as f:
        json.dump(result, f, indent=2, allow_nan=False); f.write('\n')
    print(json.dumps({k: result[k] for k in ('status', 'error', 'max_static_end') if k in result}))
    return 0 if result['status'].startswith('PASS_') else 2


if __name__ == '__main__': raise SystemExit(main())
