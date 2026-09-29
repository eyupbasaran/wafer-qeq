"""Deferred complete-source freezer; no scientific execution or remote operations."""
import argparse
import copy
import hashlib
import json
from pathlib import Path
import sys
sys.dont_write_bytecode = True
import derive

HERE = Path(__file__).resolve().parent
PARENT = derive.PARENT
PARENT_SHA = 'efb3d9c02dd80f14e3493e4cf74a0d133786f7862bb4c715cf63fd81a5fb2580'
REVIEW = HERE / 'review-v1'
REVIEW_SHA = '486b3c44bcff6008271be75f3e7e03d0ebfc169c69ec00fb2bf399442495c59a'
DERIVER_SHA = '0d6288f804e991b07fe387e66da5b1c62aec91defed6451982ad6bad6e792546'
TEST_SHA = '8056618a3b0447f732570c861d14105a2162c3f538a155949d66df327725499d'
SOURCE_CAPTURE_SHA = 'c3bf23862473d66ee0fd3858cccac4da2c9561080b8e7c341edc91d33503b9c6'
PREVIEW_CAPTURE_SHA = '6a3fd72962730cd0248eb0dc46a0d5439db122c8fddf9a74763e2986f96f7330'
KERNEL_SHA = '991a11d43d456c1dbb999ff7c54fb1d9ee4992625a43b9534d9c3abe73dc8a45'
BASELINE_RECEIPT = '89403aecb10791d1b0d8e588d8a66d1a7e0ed2181ddd3c15bb23ac97361b6549'
BASELINE_FINAL = '74e46fd10f4ace5b29191c555aed61be9fc086122d2df736470b626e69428f19'
SCHEMA = 'row-owned1d-exact-gather-chunked-product-operator-source-v1'
CLAIMS = ('fit_proven', 'native_execution', 'numerical_product_qualified', 'full_solver_qualified',
          'performance_claimed', 'novel_algorithm_claimed', 'compiled_transport_qualified',
          'complete_replica_native_proof', 'sdk_resource_reservations_qualified',
          'native_arithmetic_equivalence_proven', 'compiled_fit_proven', 'numerical_qualification')


def need(ok, label):
    if not bool(ok):
        raise ValueError(label)


def ident(raw):
    return dict(bytes=len(raw), sha256=hashlib.sha256(raw).hexdigest())


def read(path):
    path = Path(path)
    need(path.is_file() and not path.is_symlink() and path.stat().st_size < 16 * 1024**2,
         'Bounded regular preserved artifact ' + str(path))
    return path.read_bytes()


def successful(raw, label):
    result = json.loads(raw)
    need(result['passed'] is True and result['known_terminated'] is True
         and type(result['returncode']) is int and result['returncode'] == 0
         and result['failure'] is None, label)


def source_tree(root, pins):
    paths = list(root.rglob('*'))
    need(root.is_dir() and not root.is_symlink() and not any(p.is_symlink() for p in paths), 'No source links')
    need({p.relative_to(root).as_posix() for p in paths if p.is_file()} == set(pins), 'Closed source inventory')
    result = {n: read(root / n) for n in pins}
    for name, pin in pins.items():
        need(ident(result[name]) == pin, 'Pinned source ' + name)
    return result


def baseline_reference():
    # This is a historical accepted parent reference, not permission to follow
    # whatever job is currently running. Future controls must resolve custody.
    final = read(HERE.parent / 'exact-gather-final-audit-v1/result.json')
    receipt = read(HERE.parent / 'exact_gather_runtime_control_v1/runtime-v1/retrieved/retrieval-manifest.json')
    need(ident(final)['sha256'] == BASELINE_FINAL and ident(receipt)['sha256'] == BASELINE_RECEIPT,
         'Exact historical accepted parent evidence')
    record = json.loads(final)
    need(record['status'] == 'PASS_NATIVE_EXACT_GATHER_Q55_MATCHED_SCREEN'
         and record['runtime_receipt_sha256'] == BASELINE_RECEIPT
         and record['all_results_acknowledged'] is True and record['native_execution_proven'] is True
         and record['bitwise']['all_3000_output_words_bitwise_equal'] is True
         and record['numerical']['all_cases_pass_screen'] is True
         and record['numerical']['numerical_thresholds_changed'] is False, 'Accepted parent only')
    return dict(runtime_receipt_sha256=BASELINE_RECEIPT, final_audit_sha256=BASELINE_FINAL,
                scope='Historical parent only; not new-candidate qualification or current-job admission',
                raw_evidence_copied_to_candidate=False, expected_output_copied_to_source=False)


def reviewed():
    need(ident(read(HERE / 'derive.py'))['sha256'] == DERIVER_SHA, 'Pinned source deriver')
    need(ident(read(HERE / 'test_source.py'))['sha256'] == TEST_SHA, 'Pinned source tests')
    source_test = read(HERE / 'tests-v1/result.json')
    preview_capture = read(HERE / 'preview-capture-v1/result.json')
    need(ident(source_test)['sha256'] == SOURCE_CAPTURE_SHA, 'Actual passing source test capture')
    need(ident(preview_capture)['sha256'] == PREVIEW_CAPTURE_SHA, 'Actual preview-only generation capture')
    successful(source_test, 'Source tests passed'); successful(preview_capture, 'Preview generation passed')
    review_raw = read(REVIEW / 'manifest.json')
    need(ident(review_raw)['sha256'] == REVIEW_SHA, 'Explicit reviewed chunked preview')
    review = json.loads(review_raw)
    need(review['generator'] == ident(read(HERE / 'derive.py')) and review['parent_manifest_sha256'] == PARENT_SHA,
         'Exact preview producer and parent')
    parent_raw = read(PARENT / 'manifest.json')
    need(ident(parent_raw)['sha256'] == PARENT_SHA, 'Exact standalone parent manifest')
    parent = json.loads(parent_raw)
    need(parent['schema'] == 'row-owned1d-exact-gather-operator-source-v1' and parent['epoch'] == 1
         and parent['ordinary_mode'] == 0 and parent['full_solver_implemented'] is False, 'Standalone one-H parent')
    source = source_tree(PARENT / 'source', parent['sources'])
    need(len(source) == 1004 and sum(n.startswith('matrix/') for n in source) == 1000, 'Complete parent source set')
    kernel = read(REVIEW / 'kernel.csl'); diff = read(REVIEW / 'changes.diff')
    need(ident(kernel) == review['kernel'] and ident(kernel)['sha256'] == KERNEL_SHA
         and ident(diff) == review['source_diff'], 'Reviewed source bytes')
    need(derive.transform(source['kernel.csl']) == kernel and derive.reverse(kernel) == source['kernel.csl'],
         'Exact reversible product-only change')
    source['kernel.csl'] = kernel
    need({n for n in source if ident(source[n]) != parent['sources'][n]} == {'kernel.csl'}, 'Only kernel changes')
    for name, key in [('initializer-manifest.json', 'initializer_manifest'), ('matrix-arrays.npz', 'matrix_array_archive')]:
        need(ident(read(PARENT / name)) == parent[key], 'Frozen matrix artifact ' + name)
    reference = baseline_reference()
    # Neither native expected products nor the old runtime output are packaged.
    need(b'8545a2e1082f9ab8a90f1ccefc04c35736e9a0a111d167f2b528e4d7fa406b60' not in kernel,
         'No expected-output hash in device source')
    extras = {'initializer-manifest.json': read(PARENT / 'initializer-manifest.json'),
              'matrix-arrays.npz': read(PARENT / 'matrix-arrays.npz'),
              'changes.diff': diff, 'parent-manifest.json': parent_raw,
              'source-review-manifest.json': review_raw}
    return parent, source, review, extras, reference


def manifest(parent, source, review, extras, reference, tests):
    record = copy.deepcopy(parent)
    record.update(schema=SCHEMA, status='PASS_LOCAL_SOURCE_GENERATION_ONLY',
        sources={n: ident(raw) for n, raw in source.items()}, source_parent_sources=parent['sources'],
        source_parent_manifest_sha256=PARENT_SHA, source_review_manifest_sha256=REVIEW_SHA,
        changed_source_files=['kernel.csl'], unchanged_source_file_count=1003,
        kernel_template=ident(source['kernel.csl']), generator=ident(read(Path(__file__))),
        deriver=ident(read(HERE / 'derive.py')), source_tests=ident(read(HERE / 'tests-v1/result.json')),
        pre_generation_tests=ident(tests), freeze_test_source=ident(read(HERE / 'test_prepare.py')),
        source_diff=ident(extras['changes.diff']), historical_baseline_reference=reference,
        arithmetic='Chunked64 separately rounded FP32 products, then unchanged forward scalar Neumaier per complete CSR row',
        product_chunk_words=64, declared_added_product_payload_bytes=256,
        parent_source_payload_floor_bytes=parent['source_payload_floor_bytes'],
        source_payload_floor_bytes=parent['source_payload_floor_bytes'] + 256,
        descriptor_code_alignment_and_stack_increment='unknown until independent compile/memory gate',
        exact_gather_engine_unchanged=True, accumulation_association_unchanged=True,
        every_product_checked_in_original_order=True, compiled_memory_requires_independent_measurement=True,
        future_compile_receipt_required=True, future_runtime_receipt_and_ack_required=True,
        future_native_output_and_numerical_audit_required=True,
        numerical_thresholds_changed=False, automatic_retry=False, previous_versions_preserved=True)
    record.update({name: False for name in CLAIMS})
    return record


def packet(tests):
    successful(tests, 'Bounded freezer tests passed')
    parent, source, review, extras, reference = reviewed()
    record = manifest(parent, source, review, extras, reference, tests)
    files = {'source/' + n: raw for n, raw in source.items()} | extras
    files['manifest.json'] = (json.dumps(record, indent=2, sort_keys=True, allow_nan=False) + '\n').encode()
    return record, files


def candidate_check(output):
    output = Path(output)
    record, files = packet(read(HERE / 'prepare-tests-v1/result.json'))
    paths = list(output.rglob('*'))
    need(output.is_dir() and not output.is_symlink() and not any(p.is_symlink() for p in paths), 'No candidate links')
    need({p.relative_to(output).as_posix() for p in paths if p.is_file()} == set(files), 'Closed complete candidate inventory')
    for name, raw in files.items():
        need(read(output / name) == raw, 'Exact frozen artifact ' + name)
    return dict(status='PASS_FROZEN_CHUNKED_PRODUCT_SOURCE_ONLY', manifest=ident(files['manifest.json']),
                source_files=1004, changed_source_files=['kernel.csl'], compiler_invocations=0,
                runtime_sessions=0, native_arithmetic_equivalence_proven=False)


def generate(output, review_sha256):
    output = Path(output).resolve()
    need(review_sha256 == REVIEW_SHA, 'Explicit reviewed preview SHA required')
    need(output.parent == HERE and output.name == 'candidate-v1' and not output.exists(), 'Fresh direct candidate-v1 only')
    _, files = packet(read(HERE / 'prepare-tests-v1/result.json'))
    output.mkdir()
    for name, raw in files.items():
        path = output / name; path.parent.mkdir(parents=True, exist_ok=True)
        with path.open('xb') as stream:
            stream.write(raw)
    result = candidate_check(output)
    print(json.dumps(result, indent=2))
    return result


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--review-sha256', required=True)
    args = parser.parse_args()
    generate(args.output, args.review_sha256)
