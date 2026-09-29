"""Source-only matched Neumaier/online1e-6 preview; no candidate or run."""
import argparse
import difflib
import hashlib
import json
from pathlib import Path
import sys
sys.dont_write_bytecode = True

HERE = Path(__file__).resolve().parent
PARENT = HERE.parent / 'selective_exact_full_source_v1/candidate-v1'
PARENT_SHA = '72ead088882f2602e2f4789c180e7e223da579d4639140004ad10a080d616a34'
KERNEL_SHA = '110300884b0e1361c1386eff0e32cacf69ee72f9d54f24b94bf743c660adb626'
PAIRWISE = HERE.parent / 'pairwise_exact_full_source_v1/review-v1'
PAIRWISE_SHA = '2b4315a876c61632ec2136fded588a2bd27fe4b8cf59a6d66b32d24fd1aec48b'
PAIRWISE_KERNEL_SHA = '7a89d0a2d3bab763322a1c47af3c282cb571d5abf3959e2eb44591bc6d81bd59'
COMPILE = HERE.parent / 'selective_exact_full_compile_v1'
COMPILE_RECEIPT = 'cb0fff9fce80b401f74d92648bb45ad4ed36f2422b9fbad91708b48efbbd40f1'
OLD_POLICY = 'const PILOT_ONLINE_TOL: f32 = 5.0e-7;'
NEW_POLICY = 'const PILOT_ONLINE_TOL: f32 = 1.0e-6;'
SCRATCH = '\n// Exactly 2048 new payload bytes; not exported or used by gather.\nvar pairwise_scratch = @zeros([512]f32);'


def need(ok, label):
    if not bool(ok):
        raise ValueError(label)


def identity(raw):
    return dict(bytes=len(raw), sha256=hashlib.sha256(raw).hexdigest())


def read(path):
    path = Path(path)
    need(path.is_file() and not path.is_symlink() and path.stat().st_size <= 4*1024**2, 'Bounded regular local artifact')
    return path.read_bytes()


def replace(text, old, new):
    need(text.count(old) == 1, 'Unique source anchor ' + old[:90])
    return text.replace(old, new, 1)


def function(text, name):
    start = text.index('fn '+name+'(')
    cursor = text.index('{', start)+1
    depth = 1
    while depth:
        if text[cursor] == '{': depth += 1
        elif text[cursor] == '}': depth -= 1
        cursor += 1
    return text[start:cursor]


def transform(raw):
    need(identity(raw)['sha256'] == KERNEL_SHA, 'Exact running strict parent kernel')
    text = raw.decode()
    changed = replace(text, OLD_POLICY, NEW_POLICY)
    need(replace(changed, NEW_POLICY, OLD_POLICY).encode() == raw, 'Exactly reversible tolerance-only change')
    return changed.encode()


def pairwise_comparison(matched, parent):
    record_raw = read(PAIRWISE/'manifest.json')
    need(identity(record_raw)['sha256'] == PAIRWISE_SHA, 'Exact pairwise review identity')
    record = json.loads(record_raw)
    raw = read(PAIRWISE/'kernel.csl')
    need(identity(raw) == record['files']['kernel.csl'] and identity(raw)['sha256'] == PAIRWISE_KERNEL_SHA,
         'Exact pairwise source bytes')
    need(record['parent_candidate_manifest_sha256'] == PARENT_SHA
         and record['online_relative_residual'] == 1e-6, 'Common parent and online stopping policy')
    unchanged = {name:pin for name,pin in parent['sources'].items() if name != 'kernel.csl'}
    need(record['unchanged_source_inventory'] == unchanged and record['layout_byte_identical'] is True,
         'Identical remaining source inventory')
    text = raw.decode(); expected = matched.decode()
    normalized = replace(text, function(text,'complete_rows_pairwise'), function(expected,'complete_rows_neumaier'))
    normalized = replace(normalized, SCRATCH, '')
    normalized = replace(normalized, 'else { complete_rows_pairwise(); }', 'else { complete_rows_neumaier(); }')
    normalized = replace(normalized,
        '// ABI5 source preview: naive Hp, pairwise Hq, online1e-6; at most 200 updates and 400 H products.',
        '// Selective ABI5 full P2 source preview: naive Hp and Neumaier Hq, at most 200 updates and 400 H products.')
    normalized = replace(normalized,
        '// Physical transport remains mode0; logical Hp uses naive rows and Hq uses a padded adjacent pair tree.',
        '// Physical transport remains mode0; logical Hp uses naive rows and Hq uses Neumaier rows.')
    need(normalized.encode() == matched, 'Only expected Hq function, scratch, dispatch and two descriptive comments differ')
    difference = ''.join(difflib.unified_diff(expected.splitlines(True), text.splitlines(True),
        fromfile='matched-neumaier-online1e-6/kernel.csl', tofile='pairwise-online1e-6/kernel.csl')).encode()
    return dict(status='PASS_SOURCE_ONLY_MATCHED_POLICY_COMPARISON', pairwise_review_manifest_sha256=PAIRWISE_SHA,
        pairwise_kernel=identity(raw), neumaier_kernel=identity(matched), both_online_relative_residual=1e-6,
        identical_other_source_files=1003, recurrence_and_exact_gather_byte_identical=True,
        expected_differences=['Hq row arithmetic function','pairwise512-FP32 scratch','Hq dispatch target','two descriptive comments'],
        declared_pairwise_payload_increment_bytes=2048, numerical_runs=0, native_equivalence_claimed=False,
        performance_claimed=False), difference


def compiled_parent_memory():
    root = COMPILE/'attempt-v1/retrieved'
    receipt_raw = read(root/'retrieval-manifest.json')
    need(identity(receipt_raw)['sha256'] == COMPILE_RECEIPT, 'Actual compiled-parent receipt')
    receipt = json.loads(receipt_raw)
    operation_raw = read(root/'operation.json')
    need(identity(operation_raw) == receipt['files']['operation.json'], 'Receipt-bound parent memory summary')
    operation = json.loads(operation_raw)
    ack = json.loads(read(COMPILE/'acknowledgement-v1/result.json'))
    need(operation['status'] == 'PASS_COMPILED_ROW_OWNED1D_SELECTIVE_EXACT_FULL_P2_SOLVER'
         and operation['candidate_manifest_sha256'] == PARENT_SHA and operation['stored_compute_images'] == 1000
         and operation['static_memory_end'] == 45360 and operation['static_reserve_bytes'] == 1024,
         'Actual current strict-parent fit summary')
    need(ack['status'] == 'PASS_EXACT_RECEIPT_ACKNOWLEDGED' and ack['receipt_sha256'] == COMPILE_RECEIPT
         and ack['remote_completion_confirmed'] is True, 'Actual parent compile acknowledged')
    return dict(scope='Historical compiled strict parent only; neither new preview compiled',
        compile_receipt_sha256=COMPILE_RECEIPT, strict_parent_max_low_memory_end=45360,
        low_memory_ceiling_with_reserve=48128, existing_reserve_bytes=1024, strict_parent_headroom_bytes=2768,
        neumaier_declared_payload_increment_bytes=0, pairwise_declared_payload_increment_bytes=2048,
        pairwise_headroom_if_code_alignment_stack_unchanged_bytes=720,
        equal_emitted_layout_or_actual_preview_fit_proven=False)


def derive():
    parent_raw = read(PARENT/'manifest.json')
    need(identity(parent_raw)['sha256'] == PARENT_SHA, 'Frozen selective full source manifest')
    parent = json.loads(parent_raw)
    raw = read(PARENT/'source/kernel.csl')
    need(identity(raw) == parent['sources']['kernel.csl'] and parent['online_relative_residual'] == 5e-7,
         'Exact strict-parent policy and kernel')
    layout = read(PARENT/'source/layout.csl')
    need(identity(layout) == parent['sources']['layout.csl'] and len(parent['sources']) == 1004, 'Unchanged layout/source inventory')
    kernel = transform(raw)
    comparison, pairwise_diff = pairwise_comparison(kernel, parent)
    diff = ''.join(difflib.unified_diff(raw.decode().splitlines(True),kernel.decode().splitlines(True),
        fromfile='strict72ead/kernel.csl',tofile='matched-neumaier-online1e-6/kernel.csl')).encode()
    return parent, raw, kernel, layout, diff, comparison, pairwise_diff


def preview(output):
    output = Path(output).resolve()
    need(output.parent == HERE and output.name == 'review-v1' and not output.exists(), 'Exclusive source-only preview')
    parent, old, kernel, layout, diff, comparison, pairwise_diff = derive()
    test_raw = read(HERE/'tests-v1/result.json'); test = json.loads(test_raw)
    need(test['passed'] is True and test['known_terminated'] is True and type(test['returncode']) is int
         and test['returncode'] == 0 and test['failure'] is None, 'Bounded source tests passed')
    files = {'kernel.csl':kernel,'layout.csl':layout,'changes.diff':diff,'pairwise-comparison.diff':pairwise_diff,
             'pairwise-comparison.json':(json.dumps(comparison,indent=2)+'\n').encode()}
    record = dict(status='PASS_LOCAL_MATCHED_NEUMAIER_POLICY_SOURCE_PREVIEW_ONLY',
        parent_candidate_manifest_sha256=PARENT_SHA, parent_kernel=identity(old),files={n:identity(raw) for n,raw in files.items()},
        changed_source_files=['kernel.csl'],changed_source_statement=NEW_POLICY,
        source_change_count=1,source_change_is_only_online_tolerance=True,
        unchanged_source_inventory={n:pin for n,pin in parent['sources'].items() if n!='kernel.csl'},
        parent_online_relative_residual=5e-7,online_relative_residual=1e-6,
        offline_relative_residual=1e-6,offline_charge_max=1e-6,neutrality=2**-24,
        logical_Hp_arithmetic='Unchanged forward naive separately rounded FP32',
        logical_Hq_arithmetic='Unchanged forward Neumaier separately rounded FP32',
        full_P2_policy_unchanged=True,period=16,maximum_completed_updates=200,maximum_H_calls=400,
        declared_new_arrays=0,declared_payload_increment_bytes=0,compiled_parent_memory=compiled_parent_memory(),
        generator=identity(read(Path(__file__))),source_tests=identity(test_raw),
        complete_candidate_frozen=False,controls_generated=False,compiler_invocations=0,runtime_sessions=0,
        numerical_runs=0,network_connections=0,compiled_fit_proven=False,native_execution=False,
        full_solver_qualified=False,original_online_policy_qualified=False,performance_claimed=False)
    output.mkdir()
    for name, raw in files.items():
        with (output/name).open('xb') as stream: stream.write(raw)
    with (output/'manifest.json').open('x',encoding='utf8') as stream: json.dump(record,stream,indent=2)
    need(read(PARENT/'source/kernel.csl') == old,'Strict parent preserved')
    print(json.dumps(dict(status=record['status'],manifest=identity(read(output/'manifest.json')),
        kernel=identity(kernel),source_change_count=1,compiler_invocations=0,runtime_sessions=0),indent=2))


if __name__ == '__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output',required=True,type=Path)
    preview(parser.parse_args().output)
