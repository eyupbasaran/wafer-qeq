"""Read-only new-policy evidence join; exclusive local output only, no SSH/SDK."""
import argparse
import hashlib
import importlib.util
import json
from pathlib import Path
import re
import sys

HERE = Path(__file__).resolve().parent
EXPERIMENT = HERE.parent
WINDOW = EXPERIMENT.parent
FIXTURE = WINDOW / 'operator_harness_v1/fixture-v1'
POLICY = 'prevalidated-immutable-static-plan-range-validity-v1'
FAULT = ('Authenticated immutable metadata; arbitrary post-admission static-memory '
         'corruption excluded; dynamic output acceptance unchanged')
CANDIDATES = {
    'dense': 'b9a8ccd573dca43f89d588d89d67fba4858eb7baf3fe98af7da8c85b3fccfa57',
    'sparse': '5644f33dafcd8c440eda0060fc3b00236daff963e2803eb14c5b23c99633bc18'}
DIRECT_PINS = {
    'audit_matched_pair_v1.py': 'f8060dc377df874392a925b5e81c5197db1b240e293930e0da7e9b7c0ff92cf6',
    'operator_harness_v2/contract.py': '844f586364db51b1c290843f63154990b9fb307d25b3e9bbe5852f45c58676a8',
    'experiment_control_v1/control.py': '01ef65f544101119c9c877e20f67000a0c50d8bec3768b9c92de920ba5300dfa'}


def need(condition, message):
    if not condition:
        raise ValueError(message)


def identity(raw):
    return dict(bytes=len(raw), sha256=hashlib.sha256(raw).hexdigest())


def read(path):
    path = Path(path)
    need(path.is_file() and not path.is_symlink(), 'Regular local evidence ' + str(path))
    return path.read_bytes()


def load(path, name):
    spec = importlib.util.spec_from_file_location(name, path)
    value = importlib.util.module_from_spec(spec)
    sys.modules[name] = value
    spec.loader.exec_module(value)
    return value


def dependencies():
    for name, sha in DIRECT_PINS.items():
        need(identity(read(WINDOW / name))['sha256'] == sha, 'Pinned audit dependency ' + name)
    sys.path.insert(0, str(WINDOW / 'operator_harness_v2'))
    root = load(WINDOW / 'audit_matched_pair_v1.py', 'prevalidated_authenticated_outer_audit')
    pins = dict(DIRECT_PINS, **root.pinned_dependencies())
    pipeline = load(WINDOW / 'operator_harness_v2/pipeline.py', 'prevalidated_unchanged_pipeline')
    adapter = root.load(WINDOW / 'runtime_control_tools_v2/adapter.py', 'prevalidated_read_only_adapter')
    remote = root.load(WINDOW / 'runtime_control_tools_v2/remote_runtime.py', 'prevalidated_session_grammar')
    # Loading this module does not invoke its operation entrypoint.
    return root, pipeline, adapter, remote, pins


def policy_fields(candidate, arm):
    need(candidate['arm'] == arm, 'Exact new-policy arm')
    need(candidate.get('execution_policy') == POLICY, 'Exact new execution policy')
    need(candidate.get('fault_model') == FAULT, 'Exact new fault model')
    need(candidate.get('arithmetic_variant') == 'natural-csl-checked-v1', 'Unchanged checked natural arithmetic')


def policy_admission(path, sha, arm, pipeline):
    need(re.fullmatch('[0-9a-f]{64}', sha or '') is not None, 'Explicit admission SHA-256 required')
    raw = read(path)
    need(identity(raw)['sha256'] == sha, 'Explicit actual compile admission SHA')
    admission = pipeline.c.closed_json(raw)
    need(admission['arm'] == arm and admission['source_manifest_sha256'] == CANDIDATES[arm],
         'Exact new-policy candidate admission; old-natural admission forbidden')
    need(not admission.get('synthetic') and not admission.get('synthetic_only'), 'No synthetic native admission')
    candidate, candidate_path = pipeline.candidate_from_admission(admission)
    need(identity(read(candidate_path))['sha256'] == CANDIDATES[arm], 'Pinned new candidate manifest')
    policy_fields(candidate, arm)
    return admission, candidate


def closed_inventory(root, receipt, receipt_raw, c):
    expected = dict(receipt['files'])
    need('retrieval-manifest.json' not in expected, 'Receipt cannot inventory itself')
    for name in expected:
        # Reuse the pinned controller's canonical path grammar at the call site;
        # this extra check makes this standalone helper fail closed as well.
        parts = Path(name).parts
        need(name and '\\' not in name and ':' not in name and not name.startswith('/')
             and '..' not in parts and name == '/'.join(parts), 'Canonical receipt member')
    expected['retrieval-manifest.json'] = identity(receipt_raw)
    actual = {}
    for path in root.rglob('*'):
        need(not path.is_symlink(), 'No retrieved link')
        if path.is_file():
            actual[path.relative_to(root).as_posix()] = identity(c.read(path))
    need(actual == expected, 'Closed complete actual runtime inventory')
    return len(actual)


def clean_sdk(status, operation):
    need(status['status'] == 'PASS_COMMAND' and type(status['returncode']) is int
         and status['returncode'] == 0 and status['known_terminated'] is True,
         'Known terminal successful SDK process')
    need(not any(status[k] for k in ('timeout', 'trace_limit_exceeded', 'simlog_limit_exceeded',
         'simulator_fatal', 'hostlog_limit_exceeded', 'monitor_error', 'termination', 'spawn_error',
         'descendants_after_leader_exit')), 'No runtime supervision failure or surviving descendants')
    need(operation['status'] == 'PASS_MATCHED3000_TWO_H_READBACK_ONLY'
         and type(operation['compile_invocations']) is int and operation['compile_invocations'] == 0
         and type(operation['runtime_sessions_requested']) is int and operation['runtime_sessions_requested'] == 1
         and operation['known_terminated'] is True and operation['runtime_returncode'] == 0
         and operation['simulator_fatal'] is None and operation['all_input_files_preserved'] is True,
         'Closed one-session operator outcome')


def clean_transport(transport):
    need(transport['automatic_retry'] is False and type(transport['ssh_processes_requested']) is int
         and transport['ssh_processes_requested'] == 1 and transport['returncode'] == 0
         and transport['ssh_known_terminated'] is True, 'Actual completed retrieval transport')


def audit_arm(arm, admission_sha, require_ack, deps):
    root, pipeline, adapter, remote, _pins = deps
    c = root.c
    folder = EXPERIMENT / (arm + '_runtime_v1')
    retrieved = folder / 'retrieval-v1/retrieved'
    admission_path = EXPERIMENT / (arm + '-compile-admission-v1.json')
    admission, candidate = policy_admission(admission_path, admission_sha, arm, pipeline)
    # This branch is explicitly local: verify_only=True never sends an ACK.
    local_review = adapter.acknowledge(folder, verify_only=True)
    prepared = adapter.prepared(folder)
    manifest = prepared['manifest']
    need(manifest['arm'] == arm, 'Prepared matching arm')
    receipt_raw = read(retrieved / 'retrieval-manifest.json')
    receipt = c.closed_json(receipt_raw)
    files = closed_inventory(retrieved, receipt, receipt_raw, c)
    need(receipt['returncode'] == 0 and receipt['job'] == manifest['job'], 'Exact successful runtime receipt')
    # Re-run full compile/build/fixture/evidence provenance from the retrieved
    # immutable package; no SDK execution occurs in this validator.
    provenance = adapter.p.validate(retrieved, manifest)
    need(c.closed_json(read(retrieved / 'admission.json')) == admission, 'Runtime package exact admission')
    packaged_candidate_raw = read(retrieved / 'candidate-manifest.json')
    need(identity(packaged_candidate_raw)['sha256'] == CANDIDATES[arm], 'Returned new-policy candidate bytes')
    need(c.closed_json(packaged_candidate_raw) == candidate, 'Same authenticated candidate in both chains')
    clean_transport(c.closed_json(read(folder / 'retrieval-v1/transport-result.json')))
    status = c.closed_json(read(retrieved / 'logs/runtime.status.json'))
    operation = c.closed_json(read(retrieved / 'operation.json'))
    clean_sdk(status, operation)
    remote.verify_session(c.closed_json(read(retrieved / 'output/result.json')), arm)
    result, values = pipeline.joined_audit(retrieved / 'output', FIXTURE, arm, admission_path, admission_sha)
    custody = dict(receipt=identity(receipt_raw), local_receipt_review=local_review,
                   job=manifest['job'], provenance=provenance, closed_retrieved_files=files,
                   actual_runtime_source=manifest['files']['remote_runtime.py'],
                   simulator_host_wall_seconds=status['wall_seconds'], host_wall_is_device_performance=False,
                   actual_ACK_joined=False)
    if require_ack:
        ack_dir = folder / 'acknowledgement-v1'
        ack_raw = read(ack_dir / 'result.json')
        root.clean_terminal(status, operation, c.closed_json(ack_raw),
                            c.closed_json(read(ack_dir / 'stdout.txt')),
                            c.closed_json(read(ack_dir / 'transport-result.json')),
                            manifest['job'], identity(receipt_raw)['sha256'])
        custody.update(acknowledgement=identity(ack_raw), actual_ACK_joined=True)
    need(identity(read(admission_path))['sha256'] == admission_sha, 'Admission unchanged after complete audit')
    return result, values, custody


def main(args):
    output = args.output.resolve()
    need(output.parent == HERE and not output.exists(), 'Fresh result inside native_audit only')
    deps = dependencies()
    result = dict(execution_policy=POLICY, fault_model=FAULT,
                  equivalent_to_old_debug_fault_detection=False,
                  physical_wafer_execution=False, full_solver_executed=False,
                  publication_claim=False, prior_SDK_speedup_claim=False,
                  complete_host_entry_latency=False, host_prevalidation_cost_in_device_clock=False,
                  observations_per_arm=1, dependencies=deps[4], audit_source=identity(read(__file__)))
    if args.mode == 'single':
        need(args.arm in CANDIDATES and args.admission_sha256 is not None, 'Single arm and explicit admission SHA')
        local, _values, custody = audit_arm(args.arm, args.admission_sha256, False, deps)
        result.update(status='PASS_PREVALIDATED_SINGLE_ARM_LOCAL_AUDIT_PENDING_ACTUAL_ACK',
                      arm=args.arm, native_simulator_execution_proven=False,
                      actual_receipts_and_ACKs_joined=False, actual_ACK_required=True,
                      all_dynamic_numerical_status_and_clock_checks_pass=True,
                      custody=custody, local_pipeline=local)
    else:
        need(args.dense_admission_sha256 and args.sparse_admission_sha256, 'Two explicit admission SHAs')
        d, dv, dc = audit_arm('dense', args.dense_admission_sha256, True, deps)
        s, sv, sc = audit_arm('sparse', args.sparse_admission_sha256, True, deps)
        paired = deps[1].pair(d, s, dv, sv)
        result.update(status='PASS_MATCHED_PREVALIDATED_NATIVE_SIMULATOR_TWO_H_PAIR',
                      native_simulator_execution_proven=True, actual_receipts_and_ACKs_joined=True,
                      all_dynamic_numerical_status_and_clock_checks_pass=True,
                      scope='One frame, 3000 rows, q55 then q48, matched prevalidated policy, root cold-plus-two-H bracket',
                      custody=dict(dense=dc, sparse=sc), local_pipeline=paired)
    dependencies()  # Recheck reviewed source identities before exclusive result.
    with output.open('x', encoding='utf8') as stream:
        json.dump(result, stream, indent=2, allow_nan=False)
    print(json.dumps(dict(status=result['status'], output=str(output), publication_claim=False,
                          native_simulator_execution_proven=result['native_simulator_execution_proven']), indent=2))


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('mode', choices=('single', 'pair'))
    parser.add_argument('--arm', choices=('dense', 'sparse'))
    parser.add_argument('--admission-sha256')
    parser.add_argument('--dense-admission-sha256')
    parser.add_argument('--sparse-admission-sha256')
    parser.add_argument('--output', type=Path, required=True)
    main(parser.parse_args())
