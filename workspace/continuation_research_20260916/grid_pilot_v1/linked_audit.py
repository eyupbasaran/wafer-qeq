"""Read-only selected 50x30 linked static/initializer audit; never execute ELFs.

Strict full named backings are required. Split private arrays, including pilot_v,
fail for source review rather than receiving an automatic ABI exception.
"""
import argparse
import hashlib
import importlib.util
import io
import json
from pathlib import Path, PurePosixPath
import re
import sys
import types

import numpy as np

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
LEGACY_PATH = ROOT / 'continuation_research_20260914/resident_pcg_v1/memory_review/linked_pilot_audit.py'
LEGACY_SHA = '490bdb82449ae2e0ba862b7240a8ed39a4172234c32725963f5138cc0dc0c8e8'
LIMIT, RESERVE_END = 49152, 48128
PARAMS = dict(nrows=3000, ncols=3000, pcols=50, prows=30, max_local_nnz=953,
              max_local_nnz_cols=60, max_local_nnz_rows=100, local_vec_sz=2,
              local_out_vec_sz=2, y_pad_start_row_idx=100)
MATRIX_NAMES = ('mat_vals_buf', 'mat_rows_buf', 'mat_col_idx_buf', 'mat_col_loc_buf',
                'mat_col_len_buf', 'y_rows_init_buf', 'local_nnz', 'local_nnz_cols', 'local_nnz_rows')
BACKINGS = {'pilot_input_bits':16, 'pilot_status':64, 'pilot_vectors':32,
            'pilot_sums':96, 'pilot_scalars':184, 'pilot_h_trace':800,
            'pilot_time':342, 'pilot_q':8, 'pilot_r':8, 'pilot_p':8,
            'pilot_z':8, 'pilot_v':8, 'pilot_live':64,
            'pilot_aa':4, 'pilot_ab':4, 'pilot_ac':4, 'pilot_clock':6}
EXPORTS = set(list(BACKINGS)[:7])


def need(ok, message):
    if not ok:
        raise ValueError(message)


def ident(raw):
    return dict(bytes=len(raw), sha256=hashlib.sha256(raw).hexdigest())


def read(path):
    path = Path(path)
    need(path.is_file() and not path.is_symlink(), 'Regular evidence file: ' + str(path))
    return path.read_bytes()


def relative(name):
    need(isinstance(name, str) and name and '\\' not in name and ':' not in name, 'Relative evidence name')
    p = PurePosixPath(name)
    need(not p.is_absolute() and '..' not in p.parts and p.as_posix() == name and name != '.', 'Canonical relative path')
    return p


def tree(root):
    root = Path(root)
    need(root.is_dir() and not root.is_symlink(), 'Regular evidence directory')
    result = {}
    for path in root.rglob('*'):
        need(not path.is_symlink() and path.resolve().is_relative_to(root.resolve()), 'Closed regular tree')
        if path.is_file():
            result[path.relative_to(root).as_posix()] = ident(read(path))
    return result


def derived(function, **bindings):
    return types.FunctionType(function.__code__, dict(function.__globals__, **bindings),
                              function.__name__, function.__defaults__, function.__closure__)


def helpers(matrix_spec):
    need(ident(read(LEGACY_PATH))['sha256'] == LEGACY_SHA, 'Pinned preserved linked reader')
    spec = importlib.util.spec_from_file_location('grid50_linked_legacy', LEGACY_PATH)
    legacy = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(legacy)
    init, scanner, gate = legacy.helpers()
    # These are fresh imported instances; no old source or preserved evidence changes.
    init.MATRIX = dict(matrix_spec)
    scanner.MATRIX = {name: extent * (4 if kind == 'f4' else 2) for name, (extent, kind) in matrix_spec.items()}
    return legacy, init, scanner, gate


def matrix_spec(params):
    z, c, r = (params[k] for k in ('max_local_nnz', 'max_local_nnz_cols', 'max_local_nnz_rows'))
    return dict(zip(MATRIX_NAMES, ((z,'f4'), (z,'u2'), (c,'u2'), (c,'u2'), (c,'u2'),
                                   (r,'u2'), (1,'u2'), (1,'u2'), (1,'u2'))))


def bind_tiles(manifest, arrays):
    """Verify all authored tiles against full local matrix archive bytes."""
    g, spec = manifest['geometry'], matrix_spec(manifest['params'])
    need(set(arrays) == set(spec) and manifest['matrix_symbol_order'] == list(spec), 'Exact nine-array order/set')
    for name, (extent, kind) in spec.items():
        a = arrays[name]
        need(a.shape == (g['height'], g['width'], extent) and a.dtype == np.dtype('<' + kind), 'Matrix archive ABI: ' + name)
    tiles = manifest['tiles']
    need(len(tiles) == g['owners'], 'Complete tile inventory')
    by_payload = {}
    for owner, tile in enumerate(tiles):
        y, x = divmod(owner, g['width'])
        need((tile['owner'], tile['x'], tile['y']) == (owner, x, y), 'Authored owner coordinates')
        need(tile['module'] == f'matrix/pe_{owner:04d}.csl' and set(tile['arrays']) == set(spec), 'Exact module/array set')
        combined = hashlib.sha256()
        for name, (extent, kind) in spec.items():
            raw = arrays[name][y, x].tobytes()
            pin = tile['arrays'][name]
            need(pin == dict(extent=extent, dtype=kind, **ident(raw), all_zero=not any(raw)), 'Exact archive array/padding: ' + name)
            combined.update(raw)
        payload = combined.hexdigest()
        need(tile['payload_sha256'] == payload and payload not in by_payload, 'Exact unique whole-owner payload')
        by_payload[payload] = tile
    return by_payload


def source_contract(candidate, manifest_sha):
    need(re.fullmatch('[0-9a-f]{64}', manifest_sha) is not None, 'Explicit candidate manifest SHA256')
    raw = read(Path(candidate) / 'manifest.json')
    need(ident(raw)['sha256'] == manifest_sha, 'Exact reviewed candidate manifest')
    m = json.loads(raw)
    need(m['schema'] == 'qeq-resident-grid-source-v1' and m['status'] == 'PASS_SOURCE_PREPARATION_ONLY', 'Selected source schema')
    need(m['params'] == PARAMS and m['static_limit_bytes'] == RESERVE_END, 'Exact 50x30 geometry/capacities/reserve')
    g = m['geometry']
    need((g['width'],g['height'],g['owners'],g['local_size'],g['n']) == (50,30,1500,2,3000), 'Explicit geometry')
    selected = m['selected_owners']
    need(isinstance(selected,list) and selected == sorted(set(selected)) and len(selected) > 1
         and all(type(v) is int and 0 <= v < 1500 for v in selected) and 0 in selected and 1499 in selected,
         'Unique bounded selected owners including root')
    need(m['real_owner_count'] == len(selected) and m['stub_count'] == 1500-len(selected)
         and m['stub_grid_must_never_run'] is True, 'Selected-only stub grid')
    need(m['source_matrix_sha256'] == '762d698c587afed8fa16e09a7946b3fee3e844ec3c4d4936ba6bf52305bb7421'
         and m['permutation_sha256'] == '0589af575fe66a19fe30980607c9f0657cf54e952f8699d7b6a38f4e3a11c182', 'Frozen scientific input lineage')
    actual = tree(candidate)
    need(actual == dict(m['files'], **{'manifest.json':ident(raw)}), 'Closed candidate file inventory')
    need(m['sources'] == {n[7:]:pin for n,pin in m['files'].items() if n.startswith('source/')}, 'Closed source inventory')
    authored = json.loads(read(Path(candidate)/'source/source-manifest.json'))
    need(authored['outputs'] == {n:pin for n,pin in m['sources'].items() if n != 'source-manifest.json'}, 'Inner exact source inventory')
    s = m['csl_transformation']['schema']
    need((s['local_size'],s['pilot_input_words'],s['pilot_vector_words'],s['h_record_words'],s['h_trace_words']) == (2,4,8,100,200), 'Revised semantic capture ABI')
    fields = s['h_fields']
    expected = [('run_config','u',2),('row_input_bits','u',2),('x_tx_buf','f',2),('y_local_buf','f',2),
                ('output_bits','u',2),('native_status','u',24),('body_status','u',4),('wrapper_status','u',12),
                ('time_words','u',6),('cumulative_errors','u',1),('precheck_result','f',3),('ready_result','f',3),
                ('done_result','f',3),('transpose_status','u',12),('transpose_init_result','f',3),
                ('transpose_phase_results','f',9),('transpose_received','u',3),('q_ready_result','f',3),
                ('q_ready_time_words','u',3),('q_ready_clock_status','u',1)]
    offset, check = 0, {}
    for name, kind, extent in expected:
        check[name] = dict(offset=offset,extent=extent,capture_type=kind); offset += extent
    need(fields == check and offset == 100, 'Every H diagnostic field retained with exact revised offsets')
    matrix_raw = read(Path(candidate)/'input/matrix.npz')
    need(ident(matrix_raw) == m['matrix_archive'], 'Exact full matrix archive')
    with np.load(io.BytesIO(matrix_raw), allow_pickle=False) as archive:
        arrays = {name:archive[name].copy() for name in archive.files}
    return m, bind_tiles(m, arrays), ident(raw)


def named_for_owner(legacy, sections, symbols, owner, selected):
    need(owner in selected, 'Selected actual matrix owner')
    names = {legacy.canonical(s['name']) for s in symbols if s['type'] == 1}
    required = dict(BACKINGS)
    clock = 'pilot_clock' in names
    if owner != 1499 and not clock:
        required.pop('pilot_clock')
    check = derived(legacy.named_backings, BACKINGS=required)
    result = check(sections, symbols, True)
    need(set(result['optional_state']) == set(legacy.OPTIONAL_STATE), 'All four control state backings required')
    need(not result['unknown'], 'Unreviewed additional or split pilot backing; source review required')
    need(EXPORTS <= set(result['backings']), 'Seven complete exported backing arrays')
    result.update(source_planned_backing_bytes=sum(BACKINGS.values()), root_clock_required=owner == 1499,
                  emitted_clock=clock, split_backing_exception=False)
    return result


def bind_owner(initializers, by_payload, selected):
    tile = by_payload.get(initializers['payload_sha256'])
    need(tile is not None and tile['owner'] in selected, 'Exact selected payload identity, not filename')
    need(set(initializers['objects']) == set(tile['arrays']), 'Complete nine initializer objects')
    for name, obj in initializers['objects'].items():
        need(obj['bytes'] == tile['arrays'][name]['bytes'] and obj['sha256'] == tile['arrays'][name]['sha256'], 'Full initializer bits: '+name)
    return tile


def analyze_image(data, name, helper_set, by_payload, selected):
    legacy, init, scanner, gate = helper_set
    tile = bind_owner(init.initialized_objects(data), by_payload, selected)
    owner = tile['owner']
    image = derived(legacy.image, named_backings=lambda sec,sym,required: named_for_owner(legacy,sec,sym,owner,selected))
    result = image(data, name, True, init, scanner, gate)
    low_loads = [p for p in legacy.loads(data) if p[0] == 1 and p[3] < LIMIT]
    for obj in result['named']['optional_state'].values():
        need(any(p[3] <= obj['address'] and obj['address']+obj['bytes'] <= p[3]+p[6] for p in low_loads), 'Control state PT_LOAD coverage')
    result.update(owner=owner, authored_x=tile['x'], authored_y=tile['y'])
    return result


def summarize(images, selected, stored, stubs):
    owners = [r['owner'] for r in images]
    need(len(owners) == len(selected) and len(set(owners)) == len(owners) and set(owners) == set(selected), 'Exactly all distinct selected payload owners')
    need(stored == 1500 and stubs == stored-len(selected), 'All stored selected/stub compute images accounted')
    for row in images:
        need(row['reserve_pass'] == (row['static_end'] <= RESERVE_END)
             and row['static_headroom'] == LIMIT-row['static_end'], 'Unchanged endpoint/reserve arithmetic')
    passed = all(row['reserve_pass'] for row in images)
    return dict(status='PASS_SELECTED_GRID50_LINKED_STATIC_ONLY' if passed else 'FAIL_SELECTED_GRID50_STATIC_RESERVE',
                selected_owners=selected, images=sorted(images,key=lambda r:r['owner']),
                stored_compute_images=stored, compile_only_stub_images=stubs,
                selected_max_static_end=max(r['static_end'] for r in images), all_selected_reserve_pass=passed,
                required_max_static_end=RESERVE_END,reserve_bytes=1024,
                source_planned_backing_bytes=sum(BACKINGS.values()), full_grid_fit_proven=False,
                numerical_correctness_proven=False, runtime_fit_proven=False, dynamic_stack_proven=False,
                runtime_executed=False, compiler_invoked=False, export_runtime_binding_proven=False)


def authenticate(retrieved, receipt_sha, manifest, manifest_ident):
    root = Path(retrieved)
    receipt_raw = read(root/'retrieval-manifest.json')
    need(ident(receipt_raw)['sha256'] == receipt_sha, 'Exact supplied retrieval receipt')
    receipt = json.loads(receipt_raw); actual = tree(root)
    for name in receipt['files']: relative(name)
    need(actual == dict(receipt['files'], **{'retrieval-manifest.json':ident(receipt_raw)}), 'Closed authenticated returned inventory')
    need(receipt['guard_phase'] == 'awaiting_results' and receipt['shutdown_armed'] is False, 'Returned result guard held')
    package = json.loads(read(root/'package-manifest.json'))
    need(package['schema'] == 'resident-grid50x30-compile-v1' and package['params'] == PARAMS, 'Exact compile package schema/params')
    need(package['candidate_manifest_sha256'] == manifest_ident['sha256'] and package['selected_owners'] == manifest['selected_owners'], 'Reviewed candidate bound to compile package')
    need(all(actual.get(n) == pin for n,pin in package['files'].items()), 'All packaged bytes receipt-bound')
    need(ident(read(root/'candidate-manifest.json')) == manifest_ident, 'Exact returned candidate manifest')
    need(all(actual.get('source/'+n) == pin for n,pin in manifest['sources'].items()), 'Every compiled source equals reviewed source')
    status = json.loads(read(root/'logs/compile.status.json'))
    need(status['known_terminated'] is True and type(status['returncode']) is int and status['returncode'] == 0
         and status['timeout'] is False and status['descendants_after_leader_exit'] == [], 'Successful known-terminated compiler required separately')
    operation = json.loads(read(root/'operation.json'))
    need(operation['status'] == 'PASS_COMPILER_EXIT_ONLY_UNQUALIFIED' and operation['compile_invocations'] == 1
         and operation['compile_labels'] == ['compile'] and operation['compile_passed'] is True
         and operation['runtime_sessions_requested'] == 0 and operation['scientific_entrypoints'] == 0, 'Single compiler-only operation')
    inventory = {n[6:]:pin for n,pin in actual.items() if n.startswith('build/')}
    need(inventory and not any(n.startswith(('generated/','sim')) for n in inventory), 'Pre-runtime build inventory')
    return root/'build', inventory, dict(receipt_sha256=receipt_sha, candidate_manifest=manifest_ident,
                                        compiler_exit_success=True,compiler_success_is_not_static_fit=True)


def inspect(candidate, manifest_sha, retrieved, receipt_sha):
    manifest, by_payload, manifest_ident = source_contract(candidate, manifest_sha)
    build, inventory, custody = authenticate(retrieved, receipt_sha, manifest, manifest_ident)
    hs = helpers(matrix_spec(manifest['params'])); legacy, init, scanner, gate = hs
    gate.check_params(json.loads(read(build/'out.json'))['params'], manifest['params'])
    paths = sorted((build/'bin').glob('*.elf'))
    need(len(paths) == 1500, 'Exactly 1500 stored compute images')
    images, stubs = [], []
    for path in paths:
        name = path.relative_to(build).as_posix(); data = read(path)
        need(ident(data) == inventory[name], 'ELF unchanged during inspection')
        _, symbols = scanner.parse_symbols(data)
        matrix = [s for s in symbols if init.canonical_matrix_symbol(s['name']) is not None]
        full = {init.canonical_matrix_symbol(s['name']) for s in matrix
                if s['bytes'] == scanner.MATRIX[init.canonical_matrix_symbol(s['name'])]}
        if full == set(init.MATRIX):
            images.append(analyze_image(data,name,hs,by_payload,manifest['selected_owners']))
        else:
            stub = [s for s in symbols if re.fullmatch(r'stub_value_[0-9]+',legacy.canonical(s['name']))]
            need(stub and all(s['type'] == 1 and s['bytes'] in (2,4) for s in stub), 'Explicit compile-only stub backings')
            need(not any(legacy.canonical(s['name']).startswith('pilot_') for s in symbols if s['type'] == 1), 'No hidden partial pilot in stub')
            need(all(s['bytes'] == (4 if init.MATRIX[init.canonical_matrix_symbol(s['name'])][1] == 'f4' else 2)
                     for s in matrix), 'No partial full matrix payload in stub')
            gate.inspect_elf(data,name,True)
            stubs.append(name)
    result = summarize(images,manifest['selected_owners'],len(paths),len(stubs))
    result.update(custody=custody,producer=ident(read(__file__)),preserved_legacy_sha256=LEGACY_SHA,
                  limitations=['Selected images only; the stub grid must never run.',
                    'No automatic allowance for split or missing private backings.',
                    'Physical placement, SDK export binding, numerical behavior and stack usage remain unproven.',
                    'Complete matrix-copy scanning does not exclude encoded or fragmented compiler copies.'])
    return result


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--candidate',type=Path,required=True); p.add_argument('--candidate-manifest-sha256',required=True)
    p.add_argument('--retrieved',type=Path,required=True); p.add_argument('--receipt-sha256',required=True)
    p.add_argument('--output',type=Path,required=True); a = p.parse_args()
    need(a.output.resolve().parent == HERE and not a.output.exists(), 'Fresh local output child, no overwrite')
    a.output.mkdir(exist_ok=False)
    try: result = inspect(a.candidate,a.candidate_manifest_sha256,a.retrieved,a.receipt_sha256)
    except Exception as exc:
        result = dict(status='FAIL_SELECTED_GRID50_LINKED_AUDIT',error=repr(exc),
                      compiler_invoked=False,runtime_executed=False,full_grid_fit_proven=False,numerical_correctness_proven=False)
    with (a.output/'result.json').open('x',encoding='utf8') as f:
        json.dump(result,f,indent=2,allow_nan=False); f.write('\n')
    print(json.dumps({k:result[k] for k in ('status','error','selected_max_static_end') if k in result}))
    return 0 if result['status'].startswith('PASS_') else 2


if __name__ == '__main__': raise SystemExit(main())
