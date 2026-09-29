"""Read-only four-owner linked ABI diagnostic. Never compiles or runs a grid.

The one explicit ABI correction is root-only pilot_clock storage. Every other
planned backing and all four pilot control-state objects remain required.
"""
import argparse
import hashlib
import importlib.util
import json
from pathlib import Path, PurePosixPath
import re
import sys
import types

HERE = Path(__file__).resolve().parent
PILOT = HERE.parent
LEGACY = PILOT / 'memory_review/linked_pilot_audit.py'
LEGACY_SHA = '490bdb82449ae2e0ba862b7240a8ed39a4172234c32725963f5138cc0dc0c8e8'
SELECTED = (0, 41, 519, 999)
ROOT_OWNER = 999
LIMIT, RESERVED_ENDPOINT = 49152, 48128
EXPORT_BACKINGS = ('pilot_input_bits', 'pilot_status', 'pilot_vectors',
                   'pilot_sums', 'pilot_scalars', 'pilot_h_trace', 'pilot_time')


def need(ok, message):
    if not ok:
        raise ValueError(message)


def identity(raw):
    return dict(bytes=len(raw), sha256=hashlib.sha256(raw).hexdigest())


def read(path):
    path = Path(path)
    need(path.is_file() and not path.is_symlink(), 'Regular evidence file: ' + str(path))
    return path.read_bytes()


def safe_relative(name):
    p = PurePosixPath(name)
    need(isinstance(name, str) and name and name != '.' and not p.is_absolute()
         and '..' not in p.parts and '\\' not in name and ':' not in name
         and p.as_posix() == name, 'Canonical relative evidence path')
    return p


def legacy_module():
    need(identity(read(LEGACY))['sha256'] == LEGACY_SHA, 'Preserved linked audit identity')
    spec = importlib.util.spec_from_file_location('outline_linked_legacy', LEGACY)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def derived_function(function, **bindings):
    """Fresh globals; the preserved module and its original constants stay intact."""
    namespace = dict(function.__globals__, **bindings)
    return types.FunctionType(function.__code__, namespace, function.__name__,
                              function.__defaults__, function.__closure__)


def named_for_owner(legacy, sections, symbols, owner):
    need(owner in SELECTED, 'Selected logical matrix owner')
    names = {legacy.canonical(s['name']) for s in symbols if s['type'] == 1}
    required = dict(legacy.BACKINGS)
    clock_present = 'pilot_clock' in names
    if owner != ROOT_OWNER and not clock_present:
        required.pop('pilot_clock')
    # Reuse all existing size, uniqueness, overlap, writable-section and address
    # checks. This derived function receives a private required-backing map.
    check = derived_function(legacy.named_backings, BACKINGS=required)
    result = check(sections, symbols, True)
    need(set(result['optional_state']) == set(legacy.OPTIONAL_STATE),
         'All four pilot control-state backings required')
    need(not result['unknown'], 'Unreviewed additional pilot-named object')
    need(set(EXPORT_BACKINGS).issubset(result['backings']), 'All seven export backings required')
    result.update(source_planned_backing_bytes=1740, emitted_clock=clock_present,
                  root_clock_required=owner == ROOT_OWNER,
                  control_state_required_bytes=8,
                  optimization_exception='pilot_clock may be absent only on nonroot owners')
    return result


def bind_owner(initializers, by_payload):
    tile = by_payload.get(initializers['payload_sha256'])
    need(tile is not None and tile['owner'] in SELECTED, 'Authenticated selected matrix-payload owner')
    need(set(initializers['objects']) == set(tile['arrays']), 'Complete nine-array initializer set')
    for name, obj in initializers['objects'].items():
        pin = tile['arrays'][name]
        need(obj['bytes'] == pin['bytes'] and obj['sha256'] == pin['sha256'],
             'Exact complete matrix coefficient and padding: ' + name)
    return tile


def analyze_image(data, name, legacy, init, scanner, gate, by_payload):
    # Owner comes from coefficients, never the filename or runtime placement.
    tile = bind_owner(init.initialized_objects(data), by_payload)
    owner = tile['owner']
    patched_image = derived_function(legacy.image, named_backings=
        lambda sections, symbols, require_pilot: named_for_owner(legacy, sections, symbols, owner))
    record = patched_image(data, name, True, init, scanner, gate)
    record.update(owner=owner, authored_x=tile['x'], authored_y=tile['y'])
    # The legacy helper checks loading/zero initialization of planned arrays.
    # Explicitly require the four extra control-state objects to be covered too.
    loads = [p for p in legacy.loads(data) if p[0] == 1 and p[3] < LIMIT]
    for obj in record['named']['optional_state'].values():
        need(any(p[3] <= obj['address'] and obj['address'] + obj['bytes'] <= p[3] + p[6]
                 for p in loads), 'Control state fully covered by PT_LOAD memory')
    return record


def summarize(images, stored_images, stub_images):
    owners = [r['owner'] for r in images]
    need(len(owners) == 4 and len(set(owners)) == 4 and set(owners) == set(SELECTED),
         'Exactly four distinct selected owners')
    for row in images:
        need(row['reserve_pass'] == (row['static_end'] <= RESERVED_ENDPOINT),
             'Unchanged prospective reserve decision')
        need(row['static_headroom'] == LIMIT - row['static_end'], 'Consistent static headroom')
    passed = all(r['reserve_pass'] for r in images)
    return dict(status='PASS_FOUR_SELECTED_LINKED_ABI_STATIC_RESERVE_ONLY' if passed
                else 'FAIL_FOUR_SELECTED_LINKED_STATIC_RESERVE',
                selected_owners=list(SELECTED), inspected_full_images=4,
                stored_compute_images=stored_images, compile_only_stub_images=stub_images,
                images=sorted(images, key=lambda r: r['owner']),
                representative_max_static_end=max(r['static_end'] for r in images),
                representative_minimum_static_headroom=min(r['static_headroom'] for r in images),
                all_four_reserve_pass=passed, required_max_static_end=RESERVED_ENDPOINT,
                reserve_bytes=1024, full_grid_fit_proven=False,
                runtime_executed=False, compiler_invoked=False,
                numerical_correctness_proven=False, physical_placement_proven=False,
                dynamic_stack_or_runtime_fit_proven=False,
                export_runtime_binding_proven=False)


def authenticate(retrieved, receipt_sha256, build_relative, status_relative):
    root = Path(retrieved).resolve(strict=True)
    safe_relative(build_relative); safe_relative(status_relative)
    raw = read(root / 'retrieval-manifest.json')
    need(identity(raw)['sha256'] == receipt_sha256, 'Exact supplied retrieval receipt')
    receipt = json.loads(raw)
    actual = {}
    for path in root.rglob('*'):
        need(not path.is_symlink() and path.resolve().is_relative_to(root), 'Closed nonlinked evidence paths')
        if path.is_file():
            actual[path.relative_to(root).as_posix()] = identity(read(path))
    need(set(actual) == set(receipt['files']) | {'retrieval-manifest.json'}, 'Closed returned inventory')
    for name, pin in receipt['files'].items():
        safe_relative(name)
        need(actual[name] == pin, 'Authenticated returned bytes: ' + name)
    need(receipt['guard_phase'] == 'awaiting_results' and receipt['shutdown_armed'] is False,
         'Guard remains held for result review')
    status = json.loads(read(root / status_relative))
    need(status['known_terminated'] is True and status['returncode'] == 0
         and status['timeout'] is False and status['descendants_after_leader_exit'] == [],
         'One known-terminated successful compiler')
    operation = json.loads(read(root / 'operation.json'))
    need(operation['compile_invocations'] == 1 and operation['compile_labels'] == ['pilot']
         and operation['runtime_sessions_requested'] == 0 and operation['scientific_entrypoints'] == 0,
         'Single compile-only operation scope')
    package = json.loads(read(root / 'package-manifest.json'))
    need(all(actual.get(n) == pin for n, pin in package['files'].items()), 'Packaged bytes remain unchanged')
    prefix = build_relative + '/'
    inventory = {n[len(prefix):]: v for n, v in actual.items() if n.startswith(prefix)}
    need(inventory, 'Authenticated nonempty build inventory')
    return root / build_relative, dict(receipt_sha256=receipt_sha256,
        authenticated_returned_files=len(actual), build_files=inventory,
        compiler_known_terminated=True, compiler_returncode=0,
        compile_invocations=1, runtime_sessions=0, scientific_entrypoints=0)


def inspect_retrieval(retrieved_root, receipt_sha256, build_relative='pilot/build',
                      compile_status_relative='logs/pilot.status.json'):
    build, custody = authenticate(retrieved_root, receipt_sha256, build_relative, compile_status_relative)
    legacy = legacy_module()
    init, scanner, gate = legacy.helpers()
    scanner.MATRIX = dict(scanner.MATRIX, mat_vals_buf=5520, mat_rows_buf=2760)
    manifest_raw = read(legacy.BASE / 'partition_candidate_v1/initializer-manifest.json')
    need(identity(manifest_raw)['sha256'] == legacy.MANIFEST_SHA, 'Pinned full seed0 initializer manifest')
    by_payload = init.verify_manifest(json.loads(manifest_raw))
    gate.check_params(json.loads(read(build / 'out.json'))['params'], legacy.PARAMS)
    legacy.require_preruntime_inventory(custody['build_files'])
    paths = sorted((build / 'bin').glob('*.elf'))
    need(len(paths) == 1000, 'All 1000 stored compute images accounted for')
    images, stubs = [], []
    for path in paths:
        name = path.relative_to(build).as_posix()
        data = read(path)
        need(identity(data) == custody['build_files'][name], 'ELF unchanged during analysis')
        # Inspect all stored images enough to exclude an unreviewed full kernel;
        # perform complete matrix/ABI/memory analysis on exactly four real images.
        sections, symbols = scanner.parse_symbols(data)
        matrix = [s for s in symbols if init.canonical_matrix_symbol(s['name']) is not None]
        full = {init.canonical_matrix_symbol(s['name']) for s in matrix
                if s['bytes'] == init.MATRIX[init.canonical_matrix_symbol(s['name'])][0]
                    * (4 if init.MATRIX[init.canonical_matrix_symbol(s['name'])][1] == 'f4' else 2)}
        if full == set(init.MATRIX):
            images.append(analyze_image(data, name, legacy, init, scanner, gate, by_payload))
        else:
            stub_symbols = [s for s in symbols if re.fullmatch(r'stub_value_[0-9]+', legacy.canonical(s['name']))]
            need(stub_symbols and all(s['type'] == 1 and s['bytes'] in (2, 4) for s in stub_symbols),
                 'Explicit one-word stub backing inventory')
            need(all(s['bytes'] == (4 if init.MATRIX[init.canonical_matrix_symbol(s['name'])][1] == 'f4' else 2)
                     for s in matrix), 'No partial large matrix payload in a stub')
            stubs.append(dict(file=name, sha256=identity(data)['sha256']))
    result = summarize(images, len(paths), len(stubs))
    custody.pop('build_files')
    result.update(custody=custody, producer=identity(read(Path(__file__))),
                  preserved_audit_sha256=LEGACY_SHA,
                  limitations=[
        'The other 996 images are compile-only stubs and must never run.',
        'The maximum is representative of four owners; it is not a full-grid maximum.',
        'The 1024-byte reserve is an unchanged prospective threshold, not measured stack safety.',
        'Missing private arrays other than the explicitly optional nonroot clock fail this gate; no automatic relaxation.',
        'Named and complete-large-payload checks do not exclude anonymous or encoded compiler copies.',
        'Static exported backings are checked; actual SDK export binding and runtime behavior remain untested.'])
    return result


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--retrieved', type=Path, required=True)
    parser.add_argument('--receipt-sha256', required=True)
    parser.add_argument('--build-relative', default='pilot/build')
    parser.add_argument('--compile-status-relative', default='logs/pilot.status.json')
    args = parser.parse_args()
    try:
        result = inspect_retrieval(args.retrieved, args.receipt_sha256,
                                  args.build_relative, args.compile_status_relative)
    except Exception as exc:
        result = dict(status='FAIL_SELECTED_LINKED_DIAGNOSTIC', error=repr(exc),
                      compiler_invoked=False, runtime_executed=False,
                      full_grid_fit_proven=False, numerical_correctness_proven=False)
    print(json.dumps(result, indent=2, allow_nan=False))
    return 0 if result['status'].startswith('PASS_') else 2


if __name__ == '__main__':
    raise SystemExit(main())
