"""Read-only, bounded delivery of existing failure evidence; never canonical recovery."""
import base64
import hashlib
import io
import json
import os
from pathlib import Path, PurePosixPath
import re
import signal
import stat
import subprocess
import tarfile
import time

JOB = 'qeq-row-owned1d-selective-exact-full-runtime-v1-20260923'
NAMESPACE = '/home/ubuntu/qeq-row-owned1d-selective-exact-full-20260923-runtime-v1'
INSTANCE = 'i-05427334d0e0bf830'
BOOT = '41b13af5-1e8d-451a-95b9-897015cb561b'
GUARD_SHA = 'bff325b489fb89b08be88da4b1449e1fc4e8952556f77cfa5fcff39e49d7dc83'
MAX_FILES = 4096
MAX_BYTES = 512 * 1024**2
MAX_COMPRESSED = 192 * 1024**2
MAX_MANIFEST = 2 * 1024**2
SCHEMA = 'read-only-original-runtime-failure-bundle-v1'
ABSENT = ('retrieval-manifest.json', 'output/result.json')


def need(ok, label):
    if not bool(ok):
        raise ValueError(label)


def item(raw):
    return dict(bytes=len(raw), sha256=hashlib.sha256(raw).hexdigest())


def loads(raw):
    def pairs(values):
        result = {}
        for key, value in values:
            need(key not in result, 'Duplicate JSON key')
            result[key] = value
        return result
    return json.loads(raw, object_pairs_hook=pairs,
        parse_constant=lambda value: (_ for _ in ()).throw(ValueError('Nonfinite JSON')))


def safe_name(name):
    need(isinstance(name, str) and name and name != '.', 'Nonempty path')
    p = PurePosixPath(name)
    need(not p.is_absolute() and '..' not in p.parts and '\\' not in name
         and ':' not in name and p.as_posix() == name, 'Canonical relative path')
    return p


def excluded(name):
    return name.startswith('tmp/') or any('simfab_traces' in p for p in safe_name(name).parts)


def metadata(info):
    return dict(bytes=info.st_size, uid=info.st_uid, mode=stat.S_IMODE(info.st_mode),
        dev=info.st_dev, ino=info.st_ino, mtime_ns=info.st_mtime_ns)


def regular(root, name, limit):
    p = root
    for part in safe_name(name).parts:
        p = p / part
        need(not p.is_symlink(), 'No path links: ' + name)
    before = p.stat()
    need(stat.S_ISREG(before.st_mode) and before.st_uid == 1000 and before.st_size <= limit,
         'Bounded Ubuntu-owned regular file: ' + name)
    raw = p.read_bytes()
    need(len(raw) == before.st_size and metadata(p.stat()) == metadata(before), 'Stable read: ' + name)
    return raw


def inventory(root):
    files, omitted, facts = {}, {}, {}
    total = 0
    entries = 0
    for path in root.rglob('*'):
        entries += 1
        need(entries <= 16384 and not path.is_symlink(), 'Bounded link-free namespace')
        info = path.stat()
        need(stat.S_ISDIR(info.st_mode) or stat.S_ISREG(info.st_mode), 'No special evidence files')
        if stat.S_ISDIR(info.st_mode):
            continue
        name = path.relative_to(root).as_posix()
        safe_name(name)
        need(info.st_uid == 1000, 'Preserved ordinary-owner evidence')
        if excluded(name):
            omitted[name] = metadata(info)
            need(len(omitted) <= MAX_FILES, 'Bounded excluded metadata inventory')
        else:
            total += info.st_size
            need(len(files) < MAX_FILES and total <= MAX_BYTES - MAX_MANIFEST,
                 'Bounded regular non-temporary evidence')
            files[name] = item(regular(root, name, MAX_BYTES))
            facts[name] = metadata(info)
    return files, omitted, facts


def validate_failure(operation, runtime, owner):
    need(operation['status'] == 'FAIL_RUNTIME' and operation['compile_invocations'] == 0
         and type(operation['compile_invocations']) is int
         and operation['runtime_sessions_requested'] == 1
         and type(operation['runtime_sessions_requested']) is int
         and operation['automatic_retry'] is False and operation['cleanup'] is False
         and operation['known_terminated'] is True and operation['runtime_returncode'] == -9
         and operation['full_solver_terminal_readback_complete'] is False
         and operation['numerical_correctness_proven'] is False, 'Exact preserved failed runtime')
    need(runtime['status'] == 'FAIL_COMMAND' and runtime['returncode'] == -9
         and runtime['known_terminated'] is True
         and runtime['monitor_error'] == "BrokenPipeError(32, 'Broken pipe')"
         and all(runtime[k] is False for k in ('timeout', 'trace_limit_exceeded',
             'simlog_limit_exceeded', 'hostlog_limit_exceeded'))
         and runtime['spawn_error'] is None and runtime['descendants_after_leader_exit'] == [],
         'Observed monitor failure, not a time limit or successful command')
    need(owner == dict(pid=18251, pgid=18251, start_ticks=5183964, role='runtime')
         and runtime['termination'] == dict(pgid=18251, known_terminated=True, errors=[], signals=[15, 9]),
         'Exact resolved original SDK group')


def validate_guard(value):
    need(value['dry_run'] is True and value['would_request_poweroff'] is False, 'Read-only guard query')
    state = value['state']
    need(state['boot_id'] == BOOT and state['requested'] is False
         and state['deadline_uptime'] is None and state['phase'] == 'idle', 'Same unarmed boot')
    pending = {k: v for k, v in state['jobs'].items() if v['phase'] != 'received'}
    need(pending == {JOB: dict(phase='awaiting_results', boot_id=BOOT,
         exit_code=120, receipt_sha256=None)}, 'Only exact exit120 job awaits evidence')
    return state


def guard_status():
    path = Path('/opt/waferqeq-vm-guard/v1/guard.py')
    need(path.is_file() and not path.is_symlink() and path.stat().st_uid == 0
         and item(path.read_bytes())['sha256'] == GUARD_SHA, 'Pinned installed guard')
    # State is root-only. The pinned earlier successful dry-run used this same lock;
    # do not add an inaccessible Ubuntu-side stat or another privileged command.
    reply = subprocess.run(['sudo', '-n', '/usr/bin/python3', str(path), '--dry-run', 'status'],
        capture_output=True, timeout=20)
    need(reply.returncode == 0 and len(reply.stdout) <= MAX_MANIFEST and len(reply.stderr) <= 65536,
         'Bounded read-only guard status')
    return validate_guard(loads(reply.stdout))


def census():
    busy = []
    for p in Path('/proc').glob('[0-9]*'):
        if int(p.name) == os.getpid():
            continue
        try:
            raw = (p/'stat').read_text()
            fields = raw[raw.rfind(')')+2:].split()
            comm = (p/'comm').read_text().strip()
            with (p/'cmdline').open('rb') as stream:
                cmd = stream.read(65537)
            need(len(cmd) <= 65536, 'Bounded process command')
            try:
                cwd = os.readlink(p/'cwd')
            except PermissionError:
                cwd = None
        except (FileNotFoundError, ProcessLookupError):
            continue
        if fields[0] == 'Z':
            continue
        # Conservative: other Python helpers also block; no implicit admission exception.
        compute = re.match(r'(?i)(python|cs_python|cslc|ld\.lld|simfab|simulator|apptainer|singularity|Runner\.Worker)', comm)
        if compute or NAMESPACE.encode() in cmd or cwd == NAMESPACE or (cwd and cwd.startswith(NAMESPACE+'/')):
            busy.append(dict(pid=int(p.name), comm=comm, state=fields[0],
                pgid=int(fields[2]), start_ticks=int(fields[19])))
    need(not busy, 'Live original or foreign compute/helper prevents failure retrieval: ' + repr(busy))
    return busy


def check_root(root):
    need(root == Path(NAMESPACE) and root.is_dir() and not root.is_symlink(), 'Exact existing namespace')
    info = root.stat()
    need(info.st_uid == 1000 and stat.S_IMODE(info.st_mode) == 0o700, 'Namespace owner/mode')
    need(Path('/proc/sys/kernel/random/boot_id').read_text().strip() == BOOT, 'Same original boot')
    for name in ABSENT:
        need(not os.path.lexists(root/name), 'Canonical receipt/terminal result must remain absent')
    return dict(dev=info.st_dev, ino=info.st_ino, uid=info.st_uid, mode=stat.S_IMODE(info.st_mode))


def main(expected):
    signal.alarm(165)  # The sole local SSH process has an independent180-second bound.
    need(os.getuid() == 1000 and Path('/sys/devices/virtual/dmi/id/board_asset_tag').read_text().strip() == INSTANCE,
         'Exact original VM and ordinary user')
    root = Path(NAMESPACE)
    root_before = check_root(root)
    census()
    guard_before = guard_status()
    package_raw = regular(root, 'package-manifest.json', MAX_MANIFEST)
    need(item(package_raw) == expected['package_manifest'], 'Frozen original package')
    package = loads(package_raw)
    need(package['remote_namespace'] == NAMESPACE and package['files'] == expected['package_files'],
         'Original authored package inventory')
    records = {}
    for name, pin in expected['failure_records'].items():
        raw = regular(root, name, MAX_MANIFEST)
        need(item(raw) == pin, 'Exact latest observed failure record: ' + name)
        records[name] = loads(raw)
    validate_failure(records['operation.json'], records['logs/runtime.status.json'], records['logs/runtime.owner.json'])
    files, omitted, facts = inventory(root)
    need(set(expected['package_files']) <= set(files), 'Every frozen package file remains present')
    for name, pin in expected['package_files'].items():
        need(files[name] == pin and facts[name]['mode'] & 0o222 == 0, 'Preserved read-only package file: ' + name)
    need(files['package-manifest.json'] == expected['package_manifest'], 'Package manifest included')
    buffer = io.BytesIO()
    with tarfile.open(fileobj=buffer, mode='w:gz') as archive:
        for name, pin in sorted(files.items()):
            raw = regular(root, name, MAX_BYTES)
            need(item(raw) == pin, 'Stable archived original bytes: ' + name)
            entry = tarfile.TarInfo('preserved/'+name)
            entry.size = len(raw)
            entry.mode = 0o400
            archive.addfile(entry, io.BytesIO(raw))
        need(inventory(root) == (files, omitted, facts), 'Post-archive inventory, metadata and hashes unchanged')
        need(check_root(root) == root_before, 'Original root and absence observations unchanged')
        census()
        guard_after = guard_status()
        need(guard_after == guard_before, 'No guard state or job changed during read-only delivery')
        diagnostic = dict(schema=SCHEMA, status='FAILURE_EVIDENCE_DELIVERY_ONLY', job=JOB,
            namespace=NAMESPACE, instance=INSTANCE, boot_id=BOOT, expected=expected,
            original_operation_status='FAIL_RUNTIME', original_runtime_returncode=-9,
            original_guard_exit_code=120, canonical_receipt_present=False, terminal_result_present=False,
            original_transport_status='FAIL_TRANSPORT', numerical_acceptance_claimed=False,
            native_execution_qualified=False, remote_writes=0, compiler_invocations=0,
            runtime_sessions=0, automatic_retry=False, guard_transition_performed=False,
            files=files, excluded_temporary_metadata=omitted, file_metadata=facts,
            exclusion_policy='tmp/ and any simfab_traces path component; metadata only, no excluded payload',
            root_identity=root_before, guard_before=guard_before, guard_after=guard_after,
            live_compute_before=[], live_compute_after=[], observation_epoch=time.time())
        raw = json.dumps(diagnostic, indent=2, allow_nan=False).encode()
        need(len(raw) <= MAX_MANIFEST, 'Bounded separate diagnostic manifest')
        diagnostic_identity = item(raw)
        entry = tarfile.TarInfo('diagnostic-manifest.json')
        entry.size = len(raw)
        entry.mode = 0o400
        archive.addfile(entry, io.BytesIO(raw))
    raw = buffer.getvalue()
    need(len(raw) <= MAX_COMPRESSED, 'Bounded in-memory archive')
    print('FAILURE_BUNDLE_EVIDENCE '+json.dumps(dict(**item(raw), base64=base64.b64encode(raw).decode())), flush=True)
    print('FAILURE_BUNDLE_COMPLETE '+json.dumps(dict(schema=SCHEMA, job=JOB,
        diagnostic_manifest=diagnostic_identity, original_guard_exit_code=120,
        remote_writes=0, runtime_sessions=0, acknowledged=False, numerical_acceptance_claimed=False)), flush=True)


if __name__ == '__main__':
    main(_EXPECTED)
