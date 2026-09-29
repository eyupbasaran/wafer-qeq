"""Freeze or launch one current-deadline checkpoint-scalar package; no retries/clobber.

Transport success never substitutes for the returned operation result. A failed
or partial stream, local process failure and every retrieved failure record are
preserved in their fresh local evidence directories.
"""
import argparse
import datetime
import gzip
import hashlib
import io
import json
from pathlib import Path
import shlex
import subprocess
import tarfile
import time

from remote_runner import (BOUNDS, PARAMS, REMOTE, RESULT_CONTRACT, FIXTURE_FILES, FIXTURE_MANIFEST_SHA256, LAYOUT_DIR,
                           canonical_name, validate_gate, verify_package,
                           verify_fixture_manifest, verify_input_archive)

HERE = Path(__file__).resolve().parent
MAX_PACKAGE_BYTES = 128 * 1024 * 1024
MAX_FILE_BYTES = 32 * 1024 * 1024
MAX_RETURN_BYTES = 256 * 1024 * 1024


def digest(data):
    return hashlib.sha256(data).hexdigest()


def save(path, value):
    with Path(path).open('x', encoding='utf8') as handle:
        json.dump(value, handle, indent=2, allow_nan=False)


def parse_deadline(value):
    moment = datetime.datetime.fromisoformat(value.replace('Z', '+00:00'))
    if moment.tzinfo is None or moment.utcoffset() != datetime.timedelta(0):
        raise ValueError('An explicit current UTC deadline is required')
    return moment.timestamp()


def source_paths(root):
    """Only native source, transport/driver and the two authorized fixture files.

    Local host scripts, expected-state outputs and independent audit artifacts
    are deliberately outside the package allowlist.
    """
    root = Path(root)
    sources = {p.relative_to(root).as_posix(): p for p in (root / 'source').rglob('*.csl') if p.is_file()}
    if LAYOUT_DIR + '/layout.csl' not in sources:
        raise ValueError('Missing scalar-only layout')
    for name in ('simulator_driver.py', 'remote_runner.py', 'elf_gate.py'):
        sources[name] = root / name
    # Existing qualified local files are only renamed as archive members. Their
    # bytes remain unchanged, and no original evidence file is copied/overwritten.
    sources['host/evidence-v1/manifest.json'] = root / 'host/evidence-v1/scalar-inputs-manifest.json'
    sources['host/evidence-v1/arrays.npz'] = root / 'host/evidence-v1/scalar-inputs.npz'
    return sources


def prepare(deadline_utc):
    deadline = parse_deadline(deadline_utc)
    if time.time() + BOUNDS['transport_seconds'] + 30 >= deadline:
        raise ValueError('Insufficient current deadline margin to freeze package')
    target = HERE / 'package-v1'
    target.mkdir()
    record = dict(status='FAIL_PACKAGE_PREPARATION', retry=False)
    try:
        sources = source_paths(HERE)
        gate = dict(remote_namespace=REMOTE, deadline_epoch=deadline, deadline_utc=deadline_utc,
                    bounds=BOUNDS, params=PARAMS, result_contract=RESULT_CONTRACT,
                    trace_limit_bytes=16 * 1024 * 1024, minimum_disk_free_bytes=1024**3,
                    minimum_available_memory_bytes=2 * 1024**3, primitive_only=True, retry=False)
        validate_gate(gate)
        content = {}
        for name, path in sorted(sources.items()):
            canonical_name(name)
            if path.is_symlink() or not path.is_file():
                raise ValueError('Regular source required: ' + name)
            content[name] = path.read_bytes()
        fixture = json.loads(content['host/evidence-v1/manifest.json'])
        if digest(content['host/evidence-v1/manifest.json']) != FIXTURE_MANIFEST_SHA256:
            raise ValueError('Pinned input-only fixture manifest identity')
        verify_fixture_manifest(fixture)
        verify_input_archive(content['host/evidence-v1/arrays.npz'])
        content['gate.json'] = json.dumps(gate, indent=2, allow_nan=False).encode('utf8')
        if any(len(raw) > MAX_FILE_BYTES for raw in content.values()) or sum(map(len, content.values())) > MAX_PACKAGE_BYTES:
            raise ValueError('Package byte limit')
        manifest = dict(primitive_only=True, deadline_epoch=deadline,
                        scope='Native3000 checkpoint-scalar tail only, three calls A,B,A on saved corresponding q/Hq/chi inputs; independent exact-bit saved audit required. No native H product, solver, complete checkpoint, accepted-solve latency or comparative timing claim.',
                        files={name: dict(bytes=len(raw), sha256=digest(raw)) for name, raw in sorted(content.items())})
        content['package_manifest.json'] = json.dumps(manifest, indent=2).encode('utf8')
        blob = io.BytesIO()
        with tarfile.open(fileobj=blob, mode='w', format=tarfile.USTAR_FORMAT) as archive:
            for name, raw in sorted(content.items()):
                member = tarfile.TarInfo(name)
                member.size = len(raw)
                member.mode = 0o600
                member.mtime = 0
                archive.addfile(member, io.BytesIO(raw))
        raw = gzip.compress(blob.getvalue(), mtime=0)
        identity = dict(bytes=len(raw), sha256=digest(raw))
        with (target / 'package.tar.gz').open('xb') as handle:
            handle.write(raw)
        save(target / 'manifest.json', manifest)
        save(target / 'gate.json', gate)
        save(target / 'identity.json', identity)
        record.update(status='PASS_PACKAGE_FROZEN', package_identity=identity, file_count=len(manifest['files']))
        print(json.dumps(record, indent=2))
        return 0
    except BaseException as exc:
        record['error'] = repr(exc)
        raise
    finally:
        save(target / 'preparation-status.json', record)


def bounded_wait(process, timeout, reap_seconds=5):
    """Always retain timeout/kill/reap failures; no wait or communicate is unbounded."""
    record = dict(timeout=False, known_terminated=False, returncode=None, errors=[])
    try:
        process.wait(timeout=timeout)
    except subprocess.TimeoutExpired:
        record['timeout'] = True
    except BaseException as exc:
        record['errors'].append('wait: ' + repr(exc))
    finally:
        try:
            if process.poll() is None:
                try:
                    process.kill()
                except BaseException as exc:
                    record['errors'].append('kill: ' + repr(exc))
                try:
                    process.wait(timeout=reap_seconds)
                except BaseException as exc:
                    record['errors'].append('bounded_reap: ' + repr(exc))
            record['returncode'] = process.poll()
            record['known_terminated'] = record['returncode'] is not None
        except BaseException as exc:
            record['errors'].append('poll: ' + repr(exc))
    return record


def bootstrap_code(identity, deadline):
    # The bootstrap authenticates every member before writing or importing any
    # packaged code. GNU timeout bounds even a stalled stdin/bootstrap process.
    return r'''
import hashlib,io,json,os,signal,socket,stat,subprocess,sys,tarfile,time
from pathlib import Path,PurePosixPath
def require(ok,message):
 if not ok:raise ValueError(message)
def canonical(name):
 p=PurePosixPath(name)
 require(isinstance(name,str) and name and name!='.' and not p.is_absolute() and '..' not in p.parts and '\\' not in name and ':' not in name and p.as_posix()==name,'Canonical member name')
def sha_file(path):
 h=hashlib.sha256()
 with path.open('rb') as handle:
  for block in iter(lambda:handle.read(4*1024*1024),b''):h.update(block)
 return h.hexdigest()
raw=sys.stdin.buffer.read(EXPECTED_SIZE+1)
require(len(raw)==EXPECTED_SIZE and hashlib.sha256(raw).hexdigest()==EXPECTED_SHA,'Authenticated package bytes')
root=Path(REMOTE_ROOT)
require(os.getuid()==1000 and socket.gethostname()=='ip-172-31-47-234','Pinned VM identity')
require(not root.exists(),'Fresh namespace; no retry/clobber')
require(time.time()+1015<FROZEN_DEADLINE,'Current remote deadline margin')
t=tarfile.open(fileobj=io.BytesIO(raw),mode='r:gz');members=t.getmembers();seen=set();payload={};total=0
for m in members:
 canonical(m.name)
 require(m.isfile() and m.name not in seen and 0<=m.size<=32*1024*1024,'Regular unique bounded member')
 seen.add(m.name);total+=m.size;require(total<=128*1024*1024,'Package expanded byte limit')
 payload[m.name]=t.extractfile(m).read()
manifest=json.loads(payload['package_manifest.json'])
require(seen==set(manifest['files'])|{'package_manifest.json'},'Exact package member closure')
for name,entry in manifest['files'].items():
 data=payload[name]
 require(entry==dict(bytes=len(data),sha256=hashlib.sha256(data).hexdigest()),'Exact package member bytes')
require(manifest['primitive_only'] is True and manifest['deadline_epoch']==FROZEN_DEADLINE,'Frozen primitive scope/deadline')
os.umask(0o077);root.mkdir(mode=0o700)
for name,data in sorted(payload.items()):
 p=root/name;p.parent.mkdir(parents=True,exist_ok=True)
 with p.open('xb') as handle:handle.write(data)
sys.path.insert(0,str(root))
import remote_runner as helper
helper.verify_package(root)
runner=None;runner_status=dict(outer_timeout=False,returncode=None,known_terminated=False,errors=[],owned_group_cleanup=[])
print('Authenticated primitive package; one bounded runner requested.',file=sys.stderr,flush=True)
try:
 with (root/'bootstrap.stdout').open('xb') as out,(root/'bootstrap.stderr').open('xb') as err:
  runner=subprocess.Popen(['python3','-B',str(root/'remote_runner.py')],cwd=root,stdout=out,stderr=err,start_new_session=True)
  try:runner.wait(timeout=780)
  except subprocess.TimeoutExpired:runner_status['outer_timeout']=True
except BaseException as exc:runner_status['errors'].append('runner: '+repr(exc))
finally:
 if runner is not None:
  try:
   _,live=helper.group_state(runner.pid)
   if runner.poll() is None or live:
    runner_status['runner_cleanup']=helper.terminate_group(runner.pid,runner)
   runner_status['returncode']=runner.poll()
   runner_status['known_terminated']=runner.poll() is not None and not helper.group_state(runner.pid)[1]
  except BaseException as exc:runner_status['errors'].append('runner_cleanup: '+repr(exc))
 # Commands have separately owned groups. A whole-runner timeout cannot leave
 # one of those groups unchecked merely because its session leader ended.
 for label in ('compile','runtime'):
  owner_path=root/'logs'/(label+'.owner.json')
  if not owner_path.exists():continue
  try:
   owner=json.loads(owner_path.read_text());pid=owner['pid']
   require(type(pid) is int and pid>1 and owner['pgid']==pid and owner['role']==label,'Owned group registry')
   _,live=helper.group_state(pid)
   if not live:continue
   try:require(helper.process_start_ticks(pid)==owner['start_ticks'],'PID identity changed; do not signal')
   except FileNotFoundError:pass
   runner_status['owned_group_cleanup'].append(helper.terminate_group(pid))
  except BaseException as exc:runner_status['errors'].append('owned_cleanup: '+repr(exc))
 with (root/'bootstrap-runner-status.json').open('x') as handle:json.dump(runner_status,handle,indent=2)
print('Runner ended or bounded cleanup attempted; returning preserved evidence.',file=sys.stderr,flush=True)
def evidence_timeout(signum,frame):raise TimeoutError('Bounded evidence retrieval elapsed')
signal.signal(signal.SIGALRM,evidence_timeout);signal.alarm(90)
files=[];inventory={};total=0
for path in sorted(root.rglob('*')):
 if not path.is_file():continue
 rel=path.relative_to(root);name=rel.as_posix()
 require(not path.is_symlink() and stat.S_ISREG(path.lstat().st_mode),'Regular retrieval path')
 size=path.stat().st_size
 reason='temporary_preserved_remote' if 'tmp' in rel.parts else 'trace_preserved_remote' if any('simfab_traces' in part for part in rel.parts) else 'file_size_limit' if size>32*1024*1024 else 'total_size_limit' if total+size>256*1024*1024 else None
 inventory[name]=dict(bytes=size,sha256=sha_file(path),returned=reason is None,exclusion_reason=reason)
 if reason is None:files.append(path);total+=size
with (root/'preserved_inventory.json').open('x') as handle:json.dump(dict(files=inventory,returned_bytes=total,no_cleanup=True),handle,indent=2)
files.append(root/'preserved_inventory.json')
receipt={p.relative_to(root).as_posix():dict(bytes=p.stat().st_size,sha256=sha_file(p)) for p in files}
with (root/'retrieval_manifest.json').open('x') as handle:json.dump(receipt,handle,indent=2)
with tarfile.open(fileobj=sys.stdout.buffer,mode='w|gz') as archive:
 for p in sorted(files+[root/'retrieval_manifest.json']):
  m=tarfile.TarInfo(p.relative_to(root).as_posix());m.size=p.stat().st_size;m.mode=0o600
  with p.open('rb') as handle:archive.addfile(m,handle)
sys.stdout.buffer.flush();signal.alarm(0)
print('Preserved evidence stream complete.',file=sys.stderr,flush=True)
'''.replace('EXPECTED_SIZE', repr(identity['bytes'])).replace('EXPECTED_SHA', repr(identity['sha256'])).replace('REMOTE_ROOT', repr(REMOTE)).replace('FROZEN_DEADLINE', repr(deadline))


def extract_returned(archive_path, destination):
    """Validate all bytes first; canonical names forbid Windows traversal too."""
    with tarfile.open(archive_path, mode='r:gz') as archive:
        members = archive.getmembers()
        seen = set()
        payload = {}
        total = 0
        for member in members:
            canonical_name(member.name)
            if not member.isfile() or member.name in seen or not 0 <= member.size <= MAX_FILE_BYTES:
                raise ValueError('Invalid retrieval member')
            seen.add(member.name)
            total += member.size
            if total > MAX_RETURN_BYTES + 2 * MAX_FILE_BYTES:
                raise ValueError('Retrieval byte limit')
            payload[member.name] = archive.extractfile(member).read()
        manifest = json.loads(payload['retrieval_manifest.json'])
        if seen != set(manifest) | {'retrieval_manifest.json'}:
            raise ValueError('Exact retrieval closure')
        for name, entry in manifest.items():
            raw = payload[name]
            if entry != dict(bytes=len(raw), sha256=digest(raw)):
                raise ValueError('Retrieved hash mismatch: ' + name)
    destination = Path(destination)
    destination.mkdir()
    for name, raw in sorted(payload.items()):
        target = destination / name
        target.parent.mkdir(parents=True, exist_ok=True)
        with target.open('xb') as handle:
            handle.write(raw)
    return manifest


def qualify_returned(destination, frozen_manifest, transport):
    destination = Path(destination)
    operation = json.loads((destination / 'operation.json').read_text(encoding='utf8'))
    bootstrap = json.loads((destination / 'bootstrap-runner-status.json').read_text(encoding='utf8'))
    returned_manifest = json.loads((destination / 'package_manifest.json').read_text(encoding='utf8'))
    if returned_manifest != frozen_manifest:
        raise ValueError('Returned package differs from frozen manifest')
    verify_package(destination)
    valid_transport = (transport['returncode'] == 0 and transport['known_terminated']
                       and not transport['timeout'] and not transport['errors'])
    valid_bootstrap = (bootstrap['returncode'] == 0 and bootstrap['known_terminated']
                       and not bootstrap['outer_timeout'] and not bootstrap['errors']
                       and not bootstrap['owned_group_cleanup'] and 'runner_cleanup' not in bootstrap)
    passed = valid_transport and valid_bootstrap and operation['status'] == RESULT_CONTRACT['status']
    return dict(status='PASS_NATIVE_OPERATION_RETURNED_REPLAY_PENDING' if passed else 'FAIL_NATIVE_OPERATION_OR_TRANSPORT',
                transport_pass=valid_transport, bootstrap_pass=valid_bootstrap,
                actual_operation_status=operation['status'], operation=operation,
                independent_saved_replay_required=True, primitive_only=True)


def launch():
    capture = HERE / 'launch-v1'
    capture.mkdir()
    started = time.monotonic()
    record = dict(status='FAIL_LAUNCH_PREFLIGHT', retry=False, remote_namespace=REMOTE)
    try:
        package = HERE / 'package-v1/package.tar.gz'
        raw = package.read_bytes()
        identity = json.loads((HERE / 'package-v1/identity.json').read_text(encoding='utf8'))
        if identity != dict(bytes=len(raw), sha256=digest(raw)):
            raise ValueError('Frozen archive identity mismatch')
        gate = json.loads((HERE / 'package-v1/gate.json').read_text(encoding='utf8'))
        validate_gate(gate)
        if time.time() + BOUNDS['transport_seconds'] + 15 >= gate['deadline_epoch']:
            raise ValueError('Insufficient current deadline; no SSH launched')
        frozen_manifest = json.loads((HERE / 'package-v1/manifest.json').read_text(encoding='utf8'))
        key = Path('C:/Users/eyupa/Desktop/crbrs.pem')
        if not key.is_file():
            raise ValueError('SSH key missing; no SSH launched')
        code = bootstrap_code(identity, gate['deadline_epoch'])
        args = ['ssh', '-i', str(key), '-o', 'BatchMode=yes', '-o', 'StrictHostKeyChecking=yes',
                '-o', 'ConnectionAttempts=1', '-o', 'ConnectTimeout=15', '-o', 'ServerAliveInterval=10',
                '-o', 'ServerAliveCountMax=2', 'ubuntu@13.48.56.68',
                'timeout -k 5s 1010s python3 -B -u -c ' + shlex.quote(code)]
        save(capture / 'intent.json', dict(command=args, package_identity=identity, retry=False,
                                          deadline_epoch=gate['deadline_epoch'], bounds=BOUNDS))
        record['status'] = 'FAIL_TRANSPORT'
        transport = dict(timeout=False, returncode=None, known_terminated=False, errors=[])
        try:
            with (capture / 'returned.tar.gz').open('xb') as out, (capture / 'stderr.txt').open('xb') as err, package.open('rb') as inp:
                process = subprocess.Popen(args, stdin=inp, stdout=out, stderr=err)
                transport = bounded_wait(process, BOUNDS['transport_seconds'], BOUNDS['reap_seconds'])
        except BaseException as exc:
            transport['errors'].append('transport: ' + repr(exc))
        save(capture / 'transport-status.json', transport)
        # Attempt bounded-size parsing even when transport failed: a complete
        # authenticated failure archive is useful evidence, never success.
        record['transport'] = transport
        destination = HERE / 'device-evidence-v1'
        extract_returned(capture / 'returned.tar.gz', destination)
        record.update(qualify_returned(destination, frozen_manifest, transport))
        print(json.dumps(record, indent=2))
        return 0 if record['status'] == 'PASS_NATIVE_OPERATION_RETURNED_REPLAY_PENDING' else 2
    except BaseException as exc:
        record['error'] = repr(exc)
        print(json.dumps(record, indent=2))
        return 2
    finally:
        record['wall_seconds'] = time.monotonic() - started
        save(capture / 'status.json', record)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('mode', choices=('prepare', 'launch'))
    parser.add_argument('--deadline-utc', help='Required explicit current UTC ISO8601 deadline for prepare')
    args = parser.parse_args()
    if args.mode == 'prepare' and args.deadline_utc is None:
        parser.error('prepare requires --deadline-utc; stale built-in deadlines are forbidden')
    if args.mode == 'launch' and args.deadline_utc is not None:
        parser.error('launch uses only the previously frozen package deadline')
    raise SystemExit(prepare(args.deadline_utc) if args.mode == 'prepare' else launch())
