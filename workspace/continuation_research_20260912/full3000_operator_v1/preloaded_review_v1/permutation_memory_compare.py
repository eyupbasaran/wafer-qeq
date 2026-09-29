"""Compare initialized baseline and seed0 linked memory, locally and read-only.

All ELF bytes are authenticated to the supplied compiler receipt before audit.
The separate exact initializer inspectors replay complete nine-array coverage.
The original independent section/symbol/large-duplicate scanner is reused with
explicit per-build sizes; no preserved module on disk is changed.
"""
import argparse
import hashlib
import importlib.util
import json
from pathlib import Path
import statistics
import sys

HERE = Path(__file__).resolve().parent
BASE = HERE.parent
BASELINE = BASE / 'preloaded-compile-v1/retrieved'
OLD_RECEIPT = '9358106a88f4946cd136af7168a7fd61e4388f7aa11cccea48cb3b8b3b459173'
SCANNER_SHA = '86c37908cd753d3a3188205d84d3ae13d14165e4e6b0f7ae5084bc45fb254da0'
OLD_INSPECTOR_SHA = '59328057516b2aba5a8d5209075a83e5d674c469ad9bc1d3ea62cef2043a4e4c'
NEW_INSPECTOR_SHA = '6449883002fa1cc65fe4020e84e04b8c7ed9fee22a6371fd48c8ebd72c859dd4'
OLD_MANIFEST_SHA = 'a0a8cc364ea48b18397e6448c9fb2d767ad6db6da08512b7e9fc66b28f75f457'
NEW_MANIFEST_SHA = 'fcc696afa724f19dcbfde95ddbb837c80ac807be5b427212f459a016cb632f1d'
PARAMS = dict(nrows=3000, ncols=3000, pcols=40, prows=25,
              max_local_nnz_cols=75, max_local_nnz_rows=120,
              local_vec_sz=3, local_out_vec_sz=3, y_pad_start_row_idx=120)
FIELDS = ('low_memory_end', 'allocated_low_bytes', 'code_bytes', 'text_bytes',
          'readonly_noncode_bytes', 'writable_initialized_bytes', 'data_bytes',
          'uninitialized_bytes', 'matrix_declared_bytes')


def need(ok, message):
    if not ok:
        raise ValueError(message)


def ident(value):
    return dict(bytes=len(value), sha256=hashlib.sha256(value).hexdigest())


def regular(path):
    path = Path(path)
    need(path.is_file() and not path.is_symlink(), 'Regular evidence file: ' + str(path))
    return path.read_bytes()


def load(path, digest, name):
    need(ident(regular(path))['sha256'] == digest, 'Pinned review helper: ' + name)
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


def authenticate(build, receipt_sha, baseline):
    build = Path(build)
    root = build.parent
    raw = regular(root / 'retrieval-manifest.json')
    need(ident(raw)['sha256'] == receipt_sha, 'Exact compile receipt')
    receipt = json.loads(raw)
    need(receipt['returncode'] == (2 if baseline else 0)
         and receipt['guard_phase'] == 'awaiting_results'
         and receipt['shutdown_armed'] is False, 'Compile receipt terminal scope')
    expected = {n[6:]: v for n, v in receipt['files'].items() if n.startswith('build/')}
    actual = {}
    for path in build.rglob('*'):
        need(not path.is_symlink(), 'No linked build paths')
        if path.is_file():
            actual[path.relative_to(build).as_posix()] = ident(regular(path))
    need(actual == expected and len(actual) == 1018, 'Exact closed compiled build bytes')
    operation_raw = regular(root / 'operation.json')
    need(ident(operation_raw) == receipt['files']['operation.json'], 'Bound compile operation')
    operation = json.loads(operation_raw)
    expected_status = 'FAIL_EXACT_INITIALIZERS' if baseline else 'PASS_COMPILED_PERMUTED_OPERATOR'
    need(operation['status'] == expected_status and operation['compile_invocations'] == 1
         and operation['runtime_sessions_requested'] == 0 and operation['scientific_entrypoints'] == 0,
         'Compile-only operation with preserved original status')
    if baseline:
        need(operation['error'] == "ValueError('All nine matrix object symbols required')",
             'Exact preserved baseline inspector failure')
    status_raw = regular(root / 'logs/compile.status.json')
    need(ident(status_raw) == receipt['files']['logs/compile.status.json'], 'Bound compiler process status')
    status = json.loads(status_raw)
    need(status['known_terminated'] is True and status['returncode'] == 0, 'Successful known-terminated compiler')
    return dict(receipt_sha256=receipt_sha, operation_status=operation['status'],
                compiled_files=len(actual), files=actual)


def summarize(images):
    need(len(images) == 1000, 'Full linked image summary')
    return {field: dict(min=min(i[field] for i in images), max=max(i[field] for i in images),
                        median=statistics.median(i[field] for i in images),
                        total=sum(i[field] for i in images)) for field in FIELDS}


def inspect(build, receipt_sha, baseline):
    custody = authenticate(build, receipt_sha, baseline)
    label = 'baseline' if baseline else 'seed0'
    scanner = load(HERE / 'memory_audit.py', SCANNER_SHA, 'permutation_memory_scanner_' + label)
    extent = 2165 if baseline else 1380
    # Only this freshly imported module instance receives per-build extents.
    scanner.MATRIX = dict(scanner.MATRIX, mat_vals_buf=extent*4, mat_rows_buf=extent*2)
    inspector_path = BASE / ('preloaded_storage_v2' if baseline else 'permutation_storage_v1') / 'elf_initializers.py'
    inspector = load(inspector_path, OLD_INSPECTOR_SHA if baseline else NEW_INSPECTOR_SHA,
                     'permutation_memory_initializers_' + label)
    manifest_path = BASE / ('preloaded_v1' if baseline else 'partition_candidate_v1') / 'initializer-manifest.json'
    raw = regular(manifest_path)
    need(ident(raw)['sha256'] == (OLD_MANIFEST_SHA if baseline else NEW_MANIFEST_SHA), 'Pinned initializer manifest')
    manifest = json.loads(raw)
    gate = scanner.gate()
    memory = gate.inspect_build(build, dict(PARAMS, max_local_nnz=extent),
                                fabric_width=47, offset_x=4, offset_y=1)
    need(memory['stored_compute_images'] == 1000, 'All 1000 ELF memory bounds')
    initializers = inspector.inspect_build(build, manifest)
    by_name = {i['file']: i for i in initializers['images']}
    images = []
    for name in sorted(by_name):
        value = regular(Path(build) / name)
        need(ident(value) == custody['files'][name], 'ELF unchanged across full audit')
        image = scanner.image_detail(value, name)
        bound = by_name[name]
        need(image['sha256'] == bound['sha256'], 'Same independently scanned and initializer-checked ELF')
        need(image['all_matrix_objects_writable_initialized'], 'Every matrix object is initialized writable storage')
        need(not image['full_large_array_duplicate_candidates'], 'Complete large-array duplicate pattern needs review')
        image['text_bytes'] = sum(s['bytes'] for s in image['sections'] if s['name'] == '.text')
        image['data_bytes'] = sum(s['bytes'] for s in image['sections'] if s['name'] in ('.data', '.data.lo'))
        # All recorded owners come from unique full payloads, not ELF filenames.
        image.update(owner=bound['owner'], authored_x=bound['authored_x'], authored_y=bound['authored_y'])
        images.append(image)
    need({i['owner'] for i in images} == set(range(1000)), 'All unique authored owners')
    need(max(i['low_memory_end'] for i in images) == memory['max_low_memory_end'], 'Independent section end agrees with gate')
    if baseline:
        need(memory['max_low_memory_end'] == 48320, 'Measured initialized reference endpoint')
    expected_bytes = (13686 if baseline else 8976) * 1000
    need(sum(i['matrix_declared_bytes'] for i in images) == initializers['matrix_bytes_checked'] == expected_bytes,
         'All 9000 exact-sized initialized matrix objects')
    custody.pop('files')
    return dict(custody=custody, params=dict(PARAMS, max_local_nnz=extent),
                initializer_manifest=ident(raw), initializer_status=initializers['status'],
                exact_initialized_words=initializers['logical_elements_checked'],
                exact_initialized_bytes=initializers['matrix_bytes_checked'],
                compute_images=len(images), summary=summarize(images),
                minimum_static_headroom=49152-memory['max_low_memory_end'],
                complete_large_array_duplicate_patterns=0,
                initializer_inspector_sha256=OLD_INSPECTOR_SHA if baseline else NEW_INSPECTOR_SHA,
                images=images)


def compare(old, new):
    by_old = {i['owner']: i for i in old['images']}
    by_new = {i['owner']: i for i in new['images']}
    need(set(by_old) == set(by_new) == set(range(1000)), 'Complete same-authored-coordinate comparison')
    paired = [dict(owner=o, authored_x=o % 40, authored_y=o // 40,
                   **{key: by_new[o][key]-by_old[o][key] for key in FIELDS}) for o in range(1000)]
    worst = lambda report: report['summary']['low_memory_end']['max']
    return dict(measured_max_static_end_change_bytes=worst(new)-worst(old),
                measured_minimum_headroom_gain_bytes=old['summary']['low_memory_end']['max']-worst(new),
                declared_matrix_saving_per_image=4710,
                measured_total_matrix_storage_reduction_bytes=old['exact_initialized_bytes']-new['exact_initialized_bytes'],
                maxima_change={key: new['summary'][key]['max']-old['summary'][key]['max'] for key in FIELDS},
                authored_coordinate_paired_delta_summary=summarize(paired),
                paired_authored_coordinate_deltas=paired,
                baseline_limiting_owners=sorted(i['owner'] for i in old['images'] if i['low_memory_end'] == worst(old)),
                candidate_limiting_owners=sorted(i['owner'] for i in new['images'] if i['low_memory_end'] == worst(new)))


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--build', type=Path)
    parser.add_argument('--receipt-sha256')
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--baseline-self-check', action='store_true')
    args = parser.parse_args()
    need(args.output.resolve().parent == HERE, 'Exclusive output child in review directory')
    need(args.baseline_self_check or (args.build is not None and args.receipt_sha256 is not None),
         'Candidate build and actual returned receipt SHA are required')
    args.output.mkdir(exist_ok=False)
    result = dict(status='FAIL_INDEPENDENT_LINKED_MEMORY_COMPARISON',
                  producer=ident(regular(Path(__file__))), compiler_invoked=False, runtime_executed=False,
                  dynamic_stack_or_physical_placement_verified=False, numerical_correctness_proven=False,
                  limitations=['Large-array scans exclude only complete raw byte-pattern copies, not fragmented or encoded copies.',
                               'Owner pairing is by authored payload identity and does not prove runtime placement.',
                               'Headroom measures static ELF sections and PT_LOAD coverage; resident solver code and dynamic use are additional.'])
    try:
        old = inspect(BASELINE / 'build', OLD_RECEIPT, True)
        result['baseline'] = old
        if args.baseline_self_check:
            result['status'] = 'PASS_INITIALIZED_REFERENCE_MEMORY_SELF_CHECK'
        else:
            new = inspect(args.build, args.receipt_sha256, False)
            result['candidate'] = new
            result['comparison'] = compare(old, new)
            result['status'] = 'PASS_INDEPENDENT_PERMUTATION_LINKED_MEMORY_COMPARISON'
    except Exception as error:
        result['error'] = repr(error)
    with (args.output / 'result.json').open('x', encoding='utf8') as f:
        json.dump(result, f, indent=2, allow_nan=False)
    compact = {k: result[k] for k in ('status', 'error') if k in result}
    for label in ('baseline', 'candidate'):
        if label in result:
            compact[label] = {k: result[label][k] for k in ('summary', 'minimum_static_headroom', 'exact_initialized_bytes')}
    if 'comparison' in result:
        compact['comparison'] = {k: v for k, v in result['comparison'].items() if k != 'paired_authored_coordinate_deltas'}
    print(json.dumps(compact, indent=2))
    return 0 if result['status'].startswith('PASS_') else 2


if __name__ == '__main__':
    raise SystemExit(main())
