"""Separate 1500-real-owner static gate, with exact selected-source lineage.

Source-only preflight never reads an ELF. Full inspection never executes one.
All old auditors remain unchanged; the selected stub grid is never promoted.
"""
import argparse
import hashlib
import importlib.util
import io
import json
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
SELECTED_TOOL_SHA = 'a390eec94f2e39e248d2b81de2489a1e593981e65c4716c2134aa9a2e75384ff'
SELECTED_MANIFEST_SHA = '52e0cee7706890878e8245ad9e939bbb606da4cec974268a31bfa4b724b8e607'
SELECTED_AUDIT_SHA = '4cfc74d8f8981d733a7efcf3daf3b1537720b3907609325842c81493b3dd3e41'
SELECTED_RECEIPT_SHA = 'f9e3d5d79351aafae112d9b9a021cb465d16afdfeeee7695ea44974f60fca911'
SELECTED_OWNERS = [0,49,51,621,775,1450,1499]
OWNERS = list(range(1500))
FULL_PACKAGE_SCHEMA = 'resident-grid50x30-fullgrid-compile-v1'


def need(ok, message):
    if not ok: raise ValueError(message)


def ident(raw):
    return dict(bytes=len(raw),sha256=hashlib.sha256(raw).hexdigest())


def load_selected():
    path = HERE/'linked_audit.py'
    need(path.is_file() and not path.is_symlink() and ident(path.read_bytes())['sha256'] == SELECTED_TOOL_SHA,
         'Exact unchanged selected auditor')
    spec = importlib.util.spec_from_file_location('fullgrid1500_selected_helper',path)
    module = importlib.util.module_from_spec(spec); spec.loader.exec_module(module)
    return module


def selected_predecessor(helper):
    raw = helper.read(HERE/'selected-audit-v1/result.json')
    need(ident(raw)['sha256'] == SELECTED_AUDIT_SHA, 'Exact selected PASS artifact')
    result = json.loads(raw)
    need(result['status'] == 'PASS_SELECTED_GRID50_LINKED_STATIC_ONLY'
         and result['selected_owners'] == SELECTED_OWNERS and result['all_selected_reserve_pass'] is True
         and result['selected_max_static_end'] == 46864 and result['required_max_static_end'] == 48128,
         'Reviewed selected gate, not compiler exit alone')
    need(result['custody']['receipt_sha256'] == SELECTED_RECEIPT_SHA
         and result['custody']['candidate_manifest']['sha256'] == SELECTED_MANIFEST_SHA
         and result['producer']['sha256'] == SELECTED_TOOL_SHA, 'Selected source/receipt/auditor lineage')
    manifest, _, manifest_ident = helper.source_contract(HERE/'candidate-50x30-v1',SELECTED_MANIFEST_SHA)
    return manifest, manifest_ident, result


def check_source_relation(parent_sources, full_sources, parent_layout, full_layout):
    need('stub.csl' in parent_sources and 'stub.csl' not in full_sources, 'Stub module removed only in explicit full tree')
    need(set(full_sources) == set(parent_sources)-{'stub.csl'}, 'Exact full source inventory relative to selected')
    changed = {'layout.csl','source-manifest.json'}
    need(all(full_sources[n] == pin for n,pin in parent_sources.items() if n not in changed|{'stub.csl'}),
         'Every computational, matrix, protocol and supporting source byte unchanged')
    need(parent_layout.count(b'"stub.csl"') == 1493 and parent_layout.count(b'"kernel.csl"') == 7,
         'Exact reviewed selected layout coverage')
    need(full_layout == parent_layout.replace(b'"stub.csl"',b'"kernel.csl"'),
         'Full layout differs only at 1493 kernel-path literals')
    need(full_layout.count(b'@set_tile_code(') == 1500 and full_layout.count(b'"kernel.csl"') == 1500
         and b'"stub.csl"' not in full_layout, 'All 1500 full kernel assignments, no stub')
    return dict(unchanged_source_files=len(full_sources)-2,
                unchanged_matrix_source_modules=sum(n.startswith('matrix/') for n in full_sources),
                layout_literal_replacements=1493, full_kernel_assignments=1500, stub_assignments=0)


def source_contract(candidate, manifest_sha, helper=None):
    helper = helper or load_selected()
    parent, parent_ident, predecessor = selected_predecessor(helper)
    candidate = Path(candidate)
    raw = helper.read(candidate/'manifest.json')
    need(ident(raw)['sha256'] == manifest_sha and len(manifest_sha) == 64, 'Explicit reviewed full manifest identity')
    m = json.loads(raw)
    need(m['schema'] == 'qeq-resident-grid-source-v1' and m['status'] == 'PASS_SOURCE_PREPARATION_ONLY', 'Full generation schema')
    need(m['selected_owners'] is None and m['real_owner_count'] == 1500 and m['stub_count'] == 0
         and m['stub_grid_must_never_run'] is False, 'Explicit full generation coverage')
    for field in ('geometry','params','capacities','nnz','source_matrix_sha256','permutation_sha256',
                  'parent_manifest_sha256','csl_transformation','matrix_symbol_order','tiles','static_limit_bytes'):
        need(m[field] == parent[field], 'Unchanged selected source/input semantics: '+field)
    need(m['params'] == helper.PARAMS and m['static_limit_bytes'] == 48128, 'Unchanged 50x30 parameters/reserve')
    need(m['compiler_invocations'] == m['runtime_sessions'] == m['H_products'] == m['solver_runs'] == 0,
         'Local source preparation only')
    actual = helper.tree(candidate)
    need(actual == dict(m['files'],**{'manifest.json':ident(raw)}), 'Closed full candidate inventory')
    need(m['sources'] == {n[7:]:pin for n,pin in m['files'].items() if n.startswith('source/')}, 'Exact outer source binding')
    authored = json.loads(helper.read(candidate/'source/source-manifest.json'))
    need(authored['schema'] == 'qeq-resident-grid-csl-v1' and authored['status'] == 'GENERATED_UNCOMPILED'
         and authored['geometry'] == m['geometry'] and authored['selected_owners'] is None
         and authored['stub_grid_must_never_run'] is False
         and authored['outputs'] == {n:pin for n,pin in m['sources'].items() if n != 'source-manifest.json'},
         'Explicit complete inner full-grid source manifest')
    source_proof = check_source_relation(parent['sources'],m['sources'],
        helper.read(HERE/'candidate-50x30-v1/source/layout.csl'),helper.read(candidate/'source/layout.csl'))
    need(source_proof['unchanged_matrix_source_modules'] == 1500, 'All 1500 exact matrix source modules')
    for name in ('schedule.json','pilot_math.csl'):
        need(m['files'][name] == parent['files'][name], 'Unchanged schedule/math artifact')
    matrix_raw = helper.read(candidate/'input/matrix.npz')
    need(ident(matrix_raw) == m['matrix_archive'], 'Full matrix archive identity')
    with np.load(io.BytesIO(matrix_raw),allow_pickle=False) as archive:
        arrays = {n:archive[n].copy() for n in archive.files}
    by_payload = helper.bind_tiles(m,arrays)  # Includes every coefficient and inactive padding slot.
    input_raw = helper.read(candidate/'input/arrays.npz')
    need(ident(input_raw) == m['input_archive'], 'Full input archive identity')
    with np.load(io.BytesIO(input_raw),allow_pickle=False) as full, np.load(
            io.BytesIO(helper.read(HERE/'candidate-50x30-v1/input/arrays.npz')),allow_pickle=False) as old:
        need(full.files == old.files == ['pilot_input_bits'], 'Closed chi/B input archive')
        a,b = full['pilot_input_bits'],old['pilot_input_bits']
        need(a.shape == b.shape == (30,50,4) and a.dtype == b.dtype == np.dtype('u4')
             and np.array_equal(a,b), 'Every chi/B input bit and owner unchanged')
    proof = dict(status='PASS_FULLGRID1500_SOURCE_LINEAGE_ONLY_UNCOMPILED',candidate_manifest=ident(raw),
                 selected_manifest=parent_ident,selected_audit_sha256=SELECTED_AUDIT_SHA,
                 selected_compile_receipt_sha256=SELECTED_RECEIPT_SHA,source_relation=source_proof,
                 exact_matrix_payload_owners=1500,exact_input_words=6000,
                 unchanged_capture_backing_bytes=1656,required_max_static_end=48128,
                 compiled=False,full_grid_static_layout_proven=False,runtime_executed=False,numerical_correctness_proven=False)
    return m,by_payload,ident(raw),proof,predecessor


def authenticate(helper,retrieved,receipt_sha,manifest,manifest_ident):
    root=Path(retrieved); raw=helper.read(root/'retrieval-manifest.json')
    need(ident(raw)['sha256'] == receipt_sha, 'Exact full compile receipt')
    receipt=json.loads(raw); actual=helper.tree(root)
    for name in receipt['files']: helper.relative(name)
    need(actual == dict(receipt['files'],**{'retrieval-manifest.json':ident(raw)}), 'Closed full retrieved inventory')
    need(receipt['guard_phase'] == 'awaiting_results' and receipt['shutdown_armed'] is False, 'Result guard held')
    package=json.loads(helper.read(root/'package-manifest.json'))
    need(package['schema'] == FULL_PACKAGE_SCHEMA and package['params'] == helper.PARAMS, 'Full compile package schema')
    need(package['candidate_manifest_sha256'] == manifest_ident['sha256'] and package['selected_owners'] is None,
         'Exact full candidate, not selected source promotion')
    need(all(actual.get(n) == pin for n,pin in package['files'].items()), 'All full package bytes authenticated')
    need(ident(helper.read(root/'candidate-manifest.json')) == manifest_ident, 'Returned full generation identity')
    need(all(actual.get('source/'+n) == pin for n,pin in manifest['sources'].items()), 'All compiled source bytes match full candidate')
    status=json.loads(helper.read(root/'logs/compile.status.json'))
    need(status['known_terminated'] is True and type(status['returncode']) is int and status['returncode'] == 0
         and status['timeout'] is False and status['descendants_after_leader_exit'] == [], 'Successful known-terminated full compiler')
    operation=json.loads(helper.read(root/'operation.json'))
    need(operation['status'] == 'PASS_COMPILER_EXIT_ONLY_UNQUALIFIED' and operation['compile_invocations'] == 1
         and operation['compile_labels'] == ['compile'] and operation['compile_passed'] is True
         and operation['runtime_sessions_requested'] == 0 and operation['scientific_entrypoints'] == 0, 'One full compile, no runtime')
    inventory={n[6:]:pin for n,pin in actual.items() if n.startswith('build/')}
    need(inventory and not any(n.startswith(('generated/','sim')) for n in inventory), 'Preruntime full build only')
    return root/'build',inventory,dict(receipt_sha256=receipt_sha,compiler_exit_success=True,
                                     compiler_success_is_not_static_fit=True)


def summarize(helper,images,predecessor):
    result=helper.summarize(images,OWNERS,1500,0)
    passed=result['all_selected_reserve_pass']
    result.update(status='PASS_FULLGRID1500_LINKED_STATIC_ONLY' if passed else 'FAIL_FULLGRID1500_STATIC_RESERVE',
                  coverage='1500 real owners; zero stubs',full_grid_static_layout_proven=passed,
                  max_static_end=result.pop('selected_max_static_end'),
                  all_owners_reserve_pass=result.pop('all_selected_reserve_pass'))
    result.pop('selected_owners')
    old={r['owner']:r for r in predecessor['images']}; current={r['owner']:r for r in images}
    result['selected_counterpart_deltas']=[dict(owner=owner,
        selected_static_end=old[owner]['static_end'],full_static_end=current[owner]['static_end'],
        full_minus_selected_bytes=current[owner]['static_end']-old[owner]['static_end'],
        binary_identity_required=False,interpretation='Same computational source; different complete layout context.')
        for owner in sorted(old)]
    result['full_grid_fit_proven']=False  # Runtime and dynamic-stack fit remain unproven.
    return result


def inspect(candidate,manifest_sha,retrieved,receipt_sha):
    helper=load_selected()
    m,payloads,mid,source_proof,predecessor=source_contract(candidate,manifest_sha,helper)
    build,inventory,custody=authenticate(helper,retrieved,receipt_sha,m,mid)
    hs=helper.helpers(helper.matrix_spec(m['params'])); _,init,scanner,gate=hs
    gate.check_params(json.loads(helper.read(build/'out.json'))['params'],m['params'])
    paths=sorted((build/'bin').glob('*.elf')); need(len(paths)==1500,'Exactly 1500 full compute images')
    images=[]
    for path in paths:
        name=path.relative_to(build).as_posix(); data=helper.read(path)
        need(ident(data)==inventory[name],'Full ELF unchanged during analysis')
        _,symbols=scanner.parse_symbols(data)
        need(not any(s['name'].startswith('stub_value_') for s in symbols),'No explicit stub in full build')
        # Unlike selected mode, there is no stub branch. Every image must carry
        # one complete exact owner payload and the complete strict pilot ABI.
        images.append(helper.analyze_image(data,name,hs,payloads,OWNERS))
    result=summarize(helper,images,predecessor)
    result.update(source_lineage=source_proof,custody=custody,producer=ident(helper.read(__file__)),
                  limitations=['Full-grid static layout only; no runtime/numerical/stack qualification.',
                    'All seven full exports and four controls remain strict; no scalarization exception.',
                    'Compiled selected counterparts may differ in byte layout; identical source is the lineage requirement.',
                    'Physical placement and SDK export binding remain runtime gates.'])
    return result


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--candidate',type=Path,required=True);p.add_argument('--candidate-manifest-sha256',required=True)
    p.add_argument('--source-only',action='store_true');p.add_argument('--retrieved',type=Path)
    p.add_argument('--receipt-sha256');p.add_argument('--output',type=Path,required=True);a=p.parse_args()
    need(a.output.resolve().parent==HERE and not a.output.exists(),'Fresh owned output child')
    need(a.source_only or (a.retrieved is not None and a.receipt_sha256),'Full audit requires compile receipt')
    need(not a.source_only or (a.retrieved is None and a.receipt_sha256 is None),'Source-only cannot read compile evidence')
    a.output.mkdir(exist_ok=False)
    try:
        result=(source_contract(a.candidate,a.candidate_manifest_sha256)[3] if a.source_only else
                inspect(a.candidate,a.candidate_manifest_sha256,a.retrieved,a.receipt_sha256))
    except Exception as exc:
        result=dict(status='FAIL_FULLGRID1500_PREFLIGHT_OR_STATIC_AUDIT',error=repr(exc),
                    runtime_executed=False,compiler_invoked=False,full_grid_static_layout_proven=False)
    with (a.output/'result.json').open('x',encoding='utf8') as f:
        json.dump(result,f,indent=2,allow_nan=False);f.write('\n')
    print(json.dumps({k:result[k] for k in ('status','error','max_static_end') if k in result}))
    return 0 if result['status'].startswith('PASS_') else 2


if __name__=='__main__':raise SystemExit(main())
