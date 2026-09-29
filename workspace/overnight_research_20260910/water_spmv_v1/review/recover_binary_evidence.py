"""One explicit read-only recovery; importing/testing this module never connects."""
import argparse
import datetime
import hashlib
import inspect
import io
import json
import os
from pathlib import Path, PurePosixPath
import re
import shlex
import signal
import socket
import stat
import subprocess
import sys
import tarfile
import time

HERE = Path(__file__).resolve().parent
BASE = HERE.parent
REMOTE = '/home/ubuntu/qeq-halo-water-spmv-20260910-v1'
MANIFEST_SHA = '53fd53f0e031a5c913a495166031b90d430dcc749ffce4a0c38370fdce499e10'
MANIFEST_SIZE = 143445
PRESERVED_SHA = 'a9ec952296442932f897acba81aa2ae5d66609b4160a84e84e86299bca6a974a'
FILE_LIMIT = 32 * 1024 * 1024
TOTAL_LIMIT = 128 * 1024 * 1024
CAPTURE_LIMIT = TOTAL_LIMIT + 4 * 1024 * 1024
ROOT_FILES = {'arrays.npz', 'bootstrap.stderr', 'bootstrap.stdout', 'fixture.json',
              'memory.json', 'operation.json', 'package_manifest.json',
              'preserved_inventory.json', 'remote_runner.py', 'resource-preflight.json',
              'sim.log', 'simconfig.json', 'simulator_driver.py', 'trace-state.json'}


def digest(raw):
    return hashlib.sha256(raw).hexdigest()


def safe_parts(name):
    if not isinstance(name, str) or not re.fullmatch(r'[A-Za-z0-9_./-]+', name):
        raise ValueError('Unsafe archive/path name')
    p = PurePosixPath(name)
    parts = p.parts
    if p.is_absolute() or not parts or '/'.join(parts) != name:
        raise ValueError('Noncanonical path')
    reserved = {'CON', 'PRN', 'AUX', 'NUL'} | {'COM' + str(i) for i in range(1, 10)} | {'LPT' + str(i) for i in range(1, 10)}
    if any(x in {'.', '..'} or x.endswith('.') or x.split('.')[0].upper() in reserved for x in parts):
        raise ValueError('Unsafe path component')
    return parts


def select_manifest(manifest):
    if not isinstance(manifest, dict) or len(manifest) > 4096:
        raise ValueError('Unexpected manifest size/schema')
    selected, omitted = {}, {}
    total = MANIFEST_SIZE
    for name, meta in sorted(manifest.items()):
        parts = safe_parts(name)
        if not isinstance(meta, dict) or set(meta) != {'bytes', 'sha256'}:
            raise ValueError('Unexpected member identity')
        size = meta['bytes']
        if type(size) is not int or size < 0 or not re.fullmatch('[0-9a-f]{64}', meta['sha256']):
            raise ValueError('Invalid member identity')
        if any(x == 'tmp' or x == 'simfab_traces' or x.startswith('wio_flows_tmpdir.') for x in parts):
            omitted[name] = dict(meta, reason='ephemeral_or_trace_subtree_not_opened')
            continue
        if not (len(parts) == 1 and name in ROOT_FILES or parts[0] in {'build', 'device', 'logs'}):
            raise ValueError('Member outside explicit evidence whitelist: ' + name)
        if size > FILE_LIMIT or total + size > TOTAL_LIMIT:
            raise ValueError('Recovery size budget exceeded')
        selected[name] = meta
        total += size
    if selected.get('preserved_inventory.json', {}).get('sha256') != PRESERVED_SHA:
        raise ValueError('Preserved inventory identity mismatch')
    selected['retrieval_manifest.json'] = {'bytes': MANIFEST_SIZE, 'sha256': MANIFEST_SHA}
    return dict(sorted(selected.items())), omitted, total


def stable_identity(s):
    return [s.st_dev, s.st_ino, s.st_mode, s.st_uid, s.st_gid,
            s.st_size, s.st_mtime_ns, s.st_ctime_ns]


def open_root():
    """No symlink may occur in any absolute namespace component."""
    flags = os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW
    fd = os.open('/', flags)
    try:
        for component in REMOTE.strip('/').split('/'):
            nxt = os.open(component, flags, dir_fd=fd)
            os.close(fd)
            fd = nxt
        s = os.fstat(fd)
        if s.st_uid != 1000 or stat.S_IMODE(s.st_mode) != 0o700 or not stat.S_ISDIR(s.st_mode):
            raise ValueError('Remote namespace identity changed')
        return fd
    except BaseException:
        os.close(fd)
        raise


def open_regular(rootfd, name, expected_size):
    parts = safe_parts(name)
    fd = os.dup(rootfd)
    try:
        for part in parts[:-1]:
            nxt = os.open(part, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW, dir_fd=fd)
            os.close(fd)
            fd = nxt
        filefd = os.open(parts[-1], os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK, dir_fd=fd)
    finally:
        os.close(fd)
    try:
        s = os.fstat(filefd)
        if not stat.S_ISREG(s.st_mode) or s.st_uid != 1000 or s.st_size != expected_size:
            raise ValueError('Expected owned regular file of exact size: ' + name)
        return os.fdopen(filefd, 'rb', buffering=0), s
    except BaseException:
        os.close(filefd)
        raise


def read_pinned(rootfd, name, size, sha):
    handle, before = open_regular(rootfd, name, size)
    with handle:
        raw = handle.read(size + 1)
        after = os.fstat(handle.fileno())
    if len(raw) != size or digest(raw) != sha or stable_identity(before) != stable_identity(after):
        raise ValueError('Pinned metadata changed: ' + name)
    return raw


class HashingReader:
    def __init__(self, handle):
        self.handle = handle
        self.hash = hashlib.sha256()
        self.count = 0

    def read(self, size=-1):
        if size < 0 or size > FILE_LIMIT:
            raise ValueError('Unbounded stream read')
        raw = self.handle.read(size)
        self.hash.update(raw)
        self.count += len(raw)
        return raw


def add_verified(archive, rootfd, name, expected):
    handle, before = open_regular(rootfd, name, expected['bytes'])
    with handle:
        reader = HashingReader(handle)
        member = tarfile.TarInfo(name)
        member.size = before.st_size
        member.mode = stat.S_IMODE(before.st_mode)
        member.uid = before.st_uid
        member.gid = before.st_gid
        member.mtime = before.st_mtime_ns // 1000000000
        member.uname = member.gname = ''  # Never invoke passwd/group/NSS lookup.
        archive.addfile(member, reader)  # The already-open descriptor is the only data source.
        after = os.fstat(handle.fileno())
        if stable_identity(before) != stable_identity(after) or reader.count != expected['bytes'] or reader.hash.hexdigest() != expected['sha256']:
            raise ValueError('File changed or hash mismatch during stream: ' + name)
    return {'bytes': reader.count, 'sha256': reader.hash.hexdigest(),
            'stat_before': stable_identity(before), 'stat_after': stable_identity(after)}


def capture_bootstrap():
    """Read only the previously identified owned bootstrap PID, never signal it."""
    result = {'pid': 17286, 'captured_utc': datetime.datetime.now(datetime.timezone.utc).isoformat()}
    try:
        dfd = os.open('/proc/17286', os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW)
    except FileNotFoundError:
        return dict(result, present=False)
    try:
        if os.fstat(dfd).st_uid != 1000:
            return dict(result, present=True, identity_matches=False, reason='PID owner changed; no contents read')
        values = {}
        for name in ['cmdline', 'stat', 'wchan']:
            fd = os.open(name, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK, dir_fd=dfd)
            with os.fdopen(fd, 'rb', buffering=0) as f:
                if not stat.S_ISREG(os.fstat(f.fileno()).st_mode):
                    raise ValueError('Unexpected proc member')
                raw = f.read(65537)
                if len(raw) > 65536:
                    raise ValueError('Unexpected proc record length')
            values[name] = raw.decode('utf-8', 'replace')
            if name == 'cmdline' and REMOTE not in values[name]:
                return dict(result, present=True, identity_matches=False, reason='PID command changed; stat/wchan not read')
        return dict(result, present=True, identity_matches=True, records=values)
    except FileNotFoundError:
        return dict(result, present=False, disappeared_during_capture=True)
    finally:
        os.close(dfd)


def alarm_expired(signum, frame):
    raise TimeoutError('Read-only recovery stream exceeded 180 seconds')


def remote_main():
    signal.signal(signal.SIGALRM, alarm_expired)
    signal.alarm(180)
    if os.getuid() != 1000 or socket.gethostname() != 'ip-172-31-47-234':
        raise ValueError('Unexpected host identity')
    rootfd = open_root()
    try:
        root_before = stable_identity(os.fstat(rootfd))
        raw = read_pinned(rootfd, 'retrieval_manifest.json', MANIFEST_SIZE, MANIFEST_SHA)
        manifest = json.loads(raw)
        selected, omitted, total = select_manifest(manifest)
        pid = capture_bootstrap()
        recovered = {}
        # Uncompressed tar avoids compression CPU/buffering and has a small fixed upper bound.
        with tarfile.open(fileobj=sys.stdout.buffer, mode='w|', format=tarfile.USTAR_FORMAT) as archive:
            for name, meta in selected.items():
                recovered[name] = add_verified(archive, rootfd, name, meta)
            if stable_identity(os.fstat(rootfd)) != root_before:
                raise ValueError('Root directory metadata changed during recovery')
            # Reopen the absolute namespace to detect a renamed/replaced namespace path.
            checkfd = open_root()
            try:
                if stable_identity(os.fstat(checkfd)) != root_before:
                    raise ValueError('Namespace path changed during recovery')
            finally:
                os.close(checkfd)
            report = {'status': 'PASS_READ_ONLY_RECOVERY', 'remote_root': REMOTE,
                      'remote_writes': False, 'signals_sent': False, 'retries': 0,
                      'original_retrieval_manifest_sha256': MANIFEST_SHA,
                      'original_preserved_inventory_sha256': PRESERVED_SHA,
                      'files': recovered, 'omitted_manifest_members': omitted,
                      'selected_payload_bytes': total, 'root_identity': root_before,
                      'bootstrap_before_stream': pid,
                      'scope': 'Explicit subset of an existing authenticated manifest; tmp/ephemeral/trace subtrees not opened; no science or runtime invoked.'}
            data = json.dumps(report, indent=2).encode()
            if len(data) > 2 * 1024 * 1024:
                raise ValueError('Recovery report limit')
            m = tarfile.TarInfo('recovery_manifest.json')
            m.size, m.mode = len(data), 0o600
            archive.addfile(m, io.BytesIO(data))
        sys.stdout.buffer.flush()
        signal.alarm(0)
    finally:
        os.close(rootfd)


def remote_source():
    imports = 'import datetime,hashlib,io,json,os,re,signal,socket,stat,sys,tarfile\nfrom pathlib import PurePosixPath\n'
    constants = ''.join(f'{name} = {globals()[name]!r}\n' for name in ['REMOTE', 'MANIFEST_SHA', 'MANIFEST_SIZE', 'PRESERVED_SHA', 'FILE_LIMIT', 'TOTAL_LIMIT', 'ROOT_FILES'])
    functions = [digest, safe_parts, select_manifest, stable_identity, open_root,
                 open_regular, read_pinned, HashingReader, add_verified,
                 capture_bootstrap, alarm_expired, remote_main]
    return imports + constants + '\n'.join(inspect.getsource(f) for f in functions) + '\nremote_main()\n'


def extract_verified(archive_path, destination, expected_selected, expected_omitted):
    """Validate every member before creating fresh local files; never extractall."""
    if archive_path.stat().st_size > CAPTURE_LIMIT:
        raise ValueError('Capture limit exceeded')
    expected_names = set(expected_selected) | {'recovery_manifest.json'}
    with tarfile.open(archive_path, 'r:') as archive:
        members = archive.getmembers()
        if len(members) != len(expected_names):
            raise ValueError('Wrong archive member count')
        seen = set()
        hashes = {}
        total = 0
        for member in members:
            safe_parts(member.name)
            if not member.isfile() or member.name in seen or member.name not in expected_names or member.size < 0 or member.size > FILE_LIMIT:
                raise ValueError('Unsafe/duplicate/oversized/unexpected member')
            seen.add(member.name)
            total += member.size
            if total > TOTAL_LIMIT + 2 * 1024 * 1024:
                raise ValueError('Aggregate payload limit exceeded')
            with archive.extractfile(member) as stream:
                h = hashlib.sha256()
                count = 0
                for block in iter(lambda: stream.read(1024 * 1024), b''):
                    count += len(block)
                    h.update(block)
            hashes[member.name] = {'bytes': count, 'sha256': h.hexdigest()}
            if count != member.size or member.name in expected_selected and hashes[member.name] != expected_selected[member.name]:
                raise ValueError('Captured file identity mismatch')
        report_member = archive.getmember('recovery_manifest.json')
        if report_member.size > 2 * 1024 * 1024:
            raise ValueError('Oversized report')
        report = json.load(archive.extractfile(report_member))
        if report.get('status') != 'PASS_READ_ONLY_RECOVERY' or report.get('remote_writes') is not False or report.get('signals_sent') is not False or report.get('retries') != 0:
            raise ValueError('Recovery did not complete under the agreed contract')
        if report.get('remote_root') != REMOTE or report.get('original_retrieval_manifest_sha256') != MANIFEST_SHA or report.get('original_preserved_inventory_sha256') != PRESERVED_SHA:
            raise ValueError('Recovery identity mismatch')
        if report.get('omitted_manifest_members') != expected_omitted or set(report.get('files', {})) != set(expected_selected):
            raise ValueError('Recovery scope mismatch')
        for name, meta in expected_selected.items():
            entry = report['files'][name]
            if {k: entry[k] for k in ['bytes', 'sha256']} != meta or entry['stat_before'] != entry['stat_after']:
                raise ValueError('Recovery metadata mismatch')
        destination.mkdir()  # Exclusive; a failed previous extraction is never overwritten.
        for member in members:
            target = destination.joinpath(*safe_parts(member.name))
            target.parent.mkdir(parents=True, exist_ok=True)
            with target.open('xb') as output, archive.extractfile(member) as source:
                for block in iter(lambda: source.read(1024 * 1024), b''):
                    output.write(block)
        return {'status': 'PASS_LOCAL_RECOVERY_VERIFICATION', 'files': hashes,
                'original_manifest_sha256': MANIFEST_SHA, 'omitted': expected_omitted}


def launch(capture):
    # This is the sole network entrypoint, never called by import or offline tests.
    original = BASE / 'record-recovery-v1/records/retrieval_manifest.json'
    data = original.read_bytes()
    if len(data) != MANIFEST_SIZE or digest(data) != MANIFEST_SHA:
        raise ValueError('Local preserved manifest does not match reviewed pin')
    selected, omitted, _ = select_manifest(json.loads(data))
    capture = Path(capture)
    capture.mkdir()
    source = remote_source()
    command = ['ssh', '-i', 'C:/Users/eyupa/Desktop/crbrs.pem',
               '-o', 'BatchMode=yes', '-o', 'StrictHostKeyChecking=yes',
               '-o', 'ConnectionAttempts=1', '-o', 'ConnectTimeout=15',
               '-o', 'ServerAliveInterval=10', '-o', 'ServerAliveCountMax=2',
               'ubuntu@13.48.56.68', 'python3 -u -c ' + shlex.quote(source)]
    intent = {'command': command, 'retry': False, 'remote_writes': False,
              'source_sha256': digest(source.encode()), 'local_script_sha256': digest(Path(__file__).read_bytes()),
              'original_manifest_sha256': MANIFEST_SHA, 'selected': selected,
              'omitted': omitted, 'remote_alarm_seconds': 180, 'ssh_timeout_seconds': 240}
    with (capture / 'intent.json').open('x') as out:
        json.dump(intent, out, indent=2)
    status = {'status': 'STARTED', 'timeout': False, 'ssh_processes_requested': 1, 'retry': False}
    started = time.monotonic()
    try:
        with (capture / 'returned.tar').open('xb') as out, (capture / 'stderr.txt').open('xb') as err:
            process = subprocess.Popen(command, stdin=subprocess.DEVNULL, stdout=out, stderr=err)
            try:
                process.wait(timeout=240)
            except subprocess.TimeoutExpired:
                status['timeout'] = True
                process.kill()  # Only this local SSH process; never sends a remote signal.
                process.wait(timeout=5)
                raise
            finally:
                status['returncode'] = process.returncode
        if process.returncode != 0:
            raise RuntimeError('SSH recovery failed; no retry authorized by this launcher')
        report = extract_verified(capture / 'returned.tar', capture / 'records', selected, omitted)
        with (capture / 'verification.json').open('x') as out:
            json.dump(report, out, indent=2)
        status['status'] = 'PASS_READ_ONLY_BINARY_RECOVERY'
    except BaseException as exc:
        status['status'] = 'FAIL_READ_ONLY_BINARY_RECOVERY'
        status['error'] = repr(exc)
        raise
    finally:
        status['elapsed_seconds'] = time.monotonic() - started
        with (capture / 'status.json').open('x') as out:
            json.dump(status, out, indent=2)
    return status


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('mode', choices=['launch'])
    parser.add_argument('--capture', type=Path, required=True)
    args = parser.parse_args()
    print(json.dumps(launch(args.capture)))
