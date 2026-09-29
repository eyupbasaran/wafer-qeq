"""One explicit read-only failure-bundle connection; no ACK, retry or canonical receipt."""
import argparse
import base64
import hashlib
import importlib.util
import json
from pathlib import Path
import subprocess
import sys
import time
sys.dont_write_bytecode = True

HERE = Path(__file__).resolve().parent
ORIGINAL = HERE.parent/'selective_exact_full_runtime_control_v1'
ATTEMPT = ORIGINAL/'runtime-v1'
OBSERVATION = HERE.parent/'selective_exact_full_live_observation_v2/capture-v1'
INTENT_SHA = '56405b77f530dbb5f6c7e3b961bb76357470da7393e584955f9844a64d38dc23'
FAILURE_SHA = '54b1630bf5e45b1ce35943be4efb3ffda7f33dd809ae6e9dd787aa9e5421b330'
PREPARATION_SHA = 'a7bc69a9e0ae606d7dffe2694952e86fa5b7ccb07953c47e67a62248ffd1f852'
OBSERVATION_SHA = 'c240e12bea5452ef131cfb41180827505f7d3b7d1e1c309344c895aec737dfb6'
OBSERVATION_RESULT_SHA = 'de24db3f2d4afa1bd3aa59a238e9a3fce6a0c06d22c0752aa49c71381a0a5b01'
OBSERVATION_EPOCH = 1790141561.1274304
PACKAGE_SHA = 'abf4c2797b84d75a8e961aaa0859b6f12663d0a39ad7f3fbd9909008736276df'
TRANSPORT = HERE.parents[2]/'continuation_research_20260912/full3000_operator_v1/runtime_once.py'
TRANSPORT_SHA = 'dd1f9077b242e2073fd1b74ac3217f9b7f67e88974247f4cdb5a01fbef2d8335'
SECONDS = 180
MAX_STDOUT = 270*1024**2


def need(ok, label):
    if not bool(ok):
        raise ValueError(label)


def item(raw):
    return dict(bytes=len(raw), sha256=hashlib.sha256(raw).hexdigest())


def read(path, limit=16*1024**2):
    path = Path(path)
    need(path.is_file() and not path.is_symlink() and path.stat().st_size <= limit, 'Bounded regular local artifact')
    return path.read_bytes()


def load(path, name):
    spec = importlib.util.spec_from_file_location(name, path)
    value = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(value)
    return value


def remote():
    return load(HERE/'remote.py', 'failure_bundle_readonly_source')


def save(path, value):
    with Path(path).open('x', encoding='utf8') as stream:
        json.dump(value, stream, indent=2, allow_nan=False)


def bindings():
    r = remote()
    records = {}
    for name, path, pin in (
        ('original_intent', ATTEMPT/'intent.json', INTENT_SHA),
        ('original_failure', ATTEMPT/'result.json', FAILURE_SHA),
        ('original_preparation', ORIGINAL/'preparation.json', PREPARATION_SHA),
        ('observation', OBSERVATION/'stdout.txt', OBSERVATION_SHA),
        ('observation_capture', OBSERVATION/'result.json', OBSERVATION_RESULT_SHA)):
        raw = read(path)
        need(item(raw)['sha256'] == pin, 'Pinned original evidence: '+name)
        records[name] = (item(raw), r.loads(raw))
    intent = records['original_intent'][1]
    failure = records['original_failure'][1]
    prepared = records['original_preparation'][1]
    observed = records['observation'][1]
    captured = records['observation_capture'][1]
    need(failure['status'] == 'FAIL_TRANSPORT' and failure['returncode'] == 255
         and failure['automatic_retry'] is False and failure['ssh_processes_requested'] == 1,
         'Original transport remains failed')
    need(captured['status'] == observed['status'] == 'PASS_READ_ONLY_CUSTODY_OBSERVATION'
         and captured['returncode'] == 0 and captured['observation'] == records['observation'][0]
         and observed['timestamp_epoch'] == OBSERVATION_EPOCH and observed['processes'] == []
         and observed['namespace'] == r.NAMESPACE and observed['namespace_uid'] == 1000
         and observed['namespace_mode'] == '0o700' and observed['remote_writes'] == 0,
         'Exact latest read-only observation')
    expected_guard = dict(job=dict(phase='awaiting_results', boot_id=r.BOOT, exit_code=120, receipt_sha256=None),
        requested=False, deadline_uptime=None, phase='idle', would_request_poweroff=False, dry_run=True)
    need(observed['guard'] == captured['guard'] == expected_guard, 'Observed awaiting exit120 unchanged')
    for name in r.ABSENT:
        need(observed['records'][name] == dict(present=False), 'Observed absent canonical receipt/result')
    manifest = intent['manifest']
    need(manifest['remote_namespace'] == r.NAMESPACE and manifest['schema'] == 'row-owned1d-selective-exact-full-P2-runtime-v1'
         and manifest['files'] == {n: v['identity'] for n, v in prepared['package_sources'].items()},
         'Original package/preparation join')
    package = item(json.dumps(manifest, indent=2, allow_nan=False).encode())
    need(package['sha256'] == PACKAGE_SHA and observed['package_manifest'] == dict(present=True, **package),
         'Exact original package manifest')
    for name, pin in prepared['outputs'].items():
        need(item(read(ORIGINAL/name)) == pin, 'Preserved original helper '+name)
    failure_records = {}
    decoded = {}
    for name in ('operation.json', 'logs/runtime.status.json', 'logs/runtime.owner.json'):
        value = observed['records'][name]
        raw = value['text'].encode()
        need(value['present'] is True and item(raw) == {k: value[k] for k in ('bytes', 'sha256')}, 'Observed record bytes')
        failure_records[name] = item(raw)
        decoded[name] = r.loads(raw)
    r.validate_failure(decoded['operation.json'], decoded['logs/runtime.status.json'], decoded['logs/runtime.owner.json'])
    command = intent['command']
    need(command[0] == 'C:/Windows/System32/OpenSSH/ssh.exe' and command[-2:] == ['ubuntu@13.60.34.91', '/usr/bin/python3 -B -']
         and command.count('ConnectionAttempts=1') == 1 and 'BatchMode=yes' in command
         and 'StrictHostKeyChecking=yes' in command, 'Exact single-connection original host')
    expected = dict(original={n: pair[0] for n, pair in records.items()}, observation_epoch=OBSERVATION_EPOCH,
        package_manifest=package, package_files=manifest['files'], failure_records=failure_records,
        instance=r.INSTANCE, boot_id=r.BOOT, job=r.JOB, namespace=r.NAMESPACE)
    return command, expected


def query(expected):
    text = '_EXPECTED='+repr(expected)+'\n'+read(HERE/'remote.py').decode()
    compile(text, 'read-only-failure-bundle', 'exec')
    return text


def verify(target, expected, complete):
    r = remote()
    raw = read(target/'diagnostic-manifest.json', r.MAX_MANIFEST)
    report = r.loads(raw)
    need(complete == dict(schema=r.SCHEMA, job=r.JOB, diagnostic_manifest=item(raw), original_guard_exit_code=120,
         remote_writes=0, runtime_sessions=0, acknowledged=False, numerical_acceptance_claimed=False), 'Typed diagnostic completion')
    for key, value in dict(schema=r.SCHEMA, status='FAILURE_EVIDENCE_DELIVERY_ONLY', job=r.JOB,
        namespace=r.NAMESPACE, instance=r.INSTANCE, boot_id=r.BOOT, expected=expected,
        original_operation_status='FAIL_RUNTIME', original_runtime_returncode=-9, original_guard_exit_code=120,
        canonical_receipt_present=False, terminal_result_present=False, original_transport_status='FAIL_TRANSPORT',
        numerical_acceptance_claimed=False, native_execution_qualified=False, remote_writes=0, compiler_invocations=0,
        runtime_sessions=0, automatic_retry=False, guard_transition_performed=False,
        live_compute_before=[], live_compute_after=[]).items():
        need(report[key] == value and type(report[key]) is type(value), 'Exact diagnostic scope: '+key)
    need(report['guard_before'] == report['guard_after'], 'Read-only guard state unchanged')
    r.validate_guard(dict(state=report['guard_before'], dry_run=True, would_request_poweroff=False))
    files = report['files']
    need(isinstance(files, dict) and len(files) <= r.MAX_FILES, 'Bounded closed original inventory')
    need(not set(r.ABSENT) & set(files), 'No invented canonical receipt or terminal output')
    need(set(expected['package_files']) <= set(files) and files['package-manifest.json'] == expected['package_manifest'],
         'Complete frozen package preserved')
    for name, pin in expected['package_files'].items():
        need(files[name] == pin, 'Exact package entry '+name)
    omitted = report['excluded_temporary_metadata']
    need(isinstance(omitted, dict) and len(omitted) <= r.MAX_FILES and not set(files) & set(omitted), 'Disjoint exclusions')
    for name in omitted:
        need(r.excluded(name), 'Only explicit original temporary exclusions')
    need(set(report['file_metadata']) == set(files), 'All included metadata retained')
    all_paths = list(target.rglob('*'))
    need(not target.is_symlink() and not any(p.is_symlink() for p in all_paths), 'No local evidence links')
    actual = {p.relative_to(target).as_posix() for p in all_paths if p.is_file()}
    need(actual == {'diagnostic-manifest.json'} | {'preserved/'+name for name in files}, 'Closed local bundle inventory')
    total = 0
    for name, pin in files.items():
        r.safe_name(name)
        need(not r.excluded(name) and type(pin['bytes']) is int and pin['bytes'] >= 0, 'Non-temporary original entry')
        total += pin['bytes']
        need(total <= r.MAX_BYTES-r.MAX_MANIFEST, 'Bounded original bundle')
        need(item(read(target/'preserved'/name, r.MAX_BYTES)) == pin, 'Preserved file hash '+name)
    for name, pin in expected['failure_records'].items():
        need(files[name] == pin, 'Original observation/failure join '+name)
    original = target/'preserved'
    r.validate_failure(*(r.loads(read(original/name)) for name in
        ('operation.json', 'logs/runtime.status.json', 'logs/runtime.owner.json')))
    need(r.loads(read(original/'package-manifest.json'))['files'] == expected['package_files'], 'Preserved package contents')
    return dict(diagnostic_manifest=item(raw), preserved_files=len(files), preserved_bytes=total,
        original_operation_status='FAIL_RUNTIME', original_runtime_returncode=-9, original_guard_exit_code=120,
        canonical_receipt_present=False, numerical_acceptance_claimed=False)


def retrieve():
    command, expected = bindings()
    code = query(expected)
    need(item(read(TRANSPORT))['sha256'] == TRANSPORT_SHA, 'Pinned safe archive unpacker')
    t = load(TRANSPORT, 'failure_bundle_safe_unpacker')
    test_raw = read(HERE/'tests-v2/result.json')
    tests = remote().loads(test_raw)
    need(tests['passed'] is True and tests['known_terminated'] is True and tests['returncode'] == 0
         and tests['failure'] is None, 'Bounded synthetic tests passed')
    out = HERE/'capture-v1'
    need(not out.exists(), 'One fresh local failure bundle; no retry or overwrite')
    out.mkdir()
    save(out/'intent.json', dict(action='read_only_original_failure_bundle', command=command, expected=expected,
        source=item(read(Path(__file__))), remote_source=item(code.encode()), tests=item(test_raw),
        transport_unpacker_sha256=TRANSPORT_SHA, timeout_seconds=SECONDS, ssh_processes_requested=1,
        automatic_retry=False, remote_writes=0, acknowledge_guard=False))
    with (out/'remote-source.py').open('xb') as stream:
        stream.write(code.encode())
    result = dict(status='FAIL_READ_ONLY_FAILURE_BUNDLE', ssh_processes_requested=1, automatic_retry=False,
        remote_writes=0, runtime_sessions=0, acknowledge_guard=False, arm_shutdown=False,
        original_transport_status='FAIL_TRANSPORT', original_guard_exit_code=120, numerical_acceptance_claimed=False)
    started = time.monotonic()
    try:
        with (out/'stdout.txt').open('xb') as stdout, (out/'stderr.txt').open('xb') as stderr:
            child = subprocess.run(command, input=code.encode(), stdout=stdout, stderr=stderr, timeout=SECONDS)
        result.update(returncode=child.returncode, ssh_known_terminated=True)
        need(child.returncode == 0, 'Sole read-only connection failed; no retry')
        lines = read(out/'stdout.txt', MAX_STDOUT).decode().splitlines()
        need(len(lines) == 2 and lines[0].startswith('FAILURE_BUNDLE_EVIDENCE ')
             and lines[1].startswith('FAILURE_BUNDLE_COMPLETE '), 'Exactly one diagnostic delivery')
        frame = remote().loads(lines[0].split(' ', 1)[1])
        complete = remote().loads(lines[1].split(' ', 1)[1])
        raw = base64.b64decode(frame['base64'], validate=True)
        need(item(raw) == {k: frame[k] for k in ('bytes', 'sha256')}, 'Returned archive bytes')
        with (out/'evidence.tar.gz').open('xb') as stream:
            stream.write(raw)
        t.unpack_evidence(raw, out/'retrieved')
        result.update(verify(out/'retrieved', expected, complete))
        need(bindings() == (command, expected), 'Original evidence preserved after retrieval')
        result['status'] = 'PASS_READ_ONLY_FAILURE_BUNDLE_RETRIEVED'
    except BaseException as exc:
        result['error'] = repr(exc)
    result['wall_seconds'] = time.monotonic()-started
    save(out/'result.json', result)
    print(json.dumps(result, indent=2))
    return 0 if result['status'] == 'PASS_READ_ONLY_FAILURE_BUNDLE_RETRIEVED' else 2


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--retrieve-approved', required=True, action='store_true')
    parser.parse_args()
    raise SystemExit(retrieve())
