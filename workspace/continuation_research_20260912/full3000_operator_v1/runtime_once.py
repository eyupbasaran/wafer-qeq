"""Fresh runtime-only transport: one SSH process, no compiler and no retry.

The independent numerical preflight stays local. A successful retrieval is not
a numerical pass. This launcher deliberately never acknowledges the guard job
or arms shutdown, including after complete successful retrieval.
"""
import argparse
import base64
import hashlib
import io
import json
from pathlib import Path, PurePosixPath
import re
import stat
import subprocess
import tarfile
import time

HERE = Path(__file__).resolve().parent
COMPILED = HERE / 'compile-v3/retrieved'
COMPILE_RECEIPT = '158a15f4bc031ef75dc002769e6dd0f3be9670110da38613f43eab3abb3960bf'
INPUT_SHA = '3f705d2612c87c0d4aa59f01d7e81a0dcdfdfa6746bda629434d7b3afe28d79b'
SOURCE_SHA = '762d698c587afed8fa16e09a7946b3fee3e844ec3c4d4936ba6bf52305bb7421'
GUARD_SHA = 'bff325b489fb89b08be88da4b1449e1fc4e8952556f77cfa5fcff39e49d7dc83'
BOUNDS = dict(runtime_seconds=1200, runner_seconds=1380, outer_seconds=1440,
              transport_seconds=1680, trace_limit_bytes=16 * 1024 * 1024)
SSH = ['C:/Windows/System32/OpenSSH/ssh.exe', '-i', 'C:/Users/eyupa/Desktop/crbrs.pem',
       '-o', 'BatchMode=yes', '-o', 'StrictHostKeyChecking=yes', '-o', 'ConnectionAttempts=1',
       '-o', 'ConnectTimeout=10', '-o', 'ServerAliveInterval=15', '-o', 'ServerAliveCountMax=2',
       'ubuntu@13.48.56.68', '/usr/bin/python3 -B -']
MAX_PAYLOAD = 256 * 1024 * 1024
MAX_RETURN = 512 * 1024 * 1024
MAX_COMPRESSED = 192 * 1024 * 1024

BOOTSTRAP = r'''
import base64,hashlib,io,json,os,pathlib,stat,subprocess,sys,tarfile,time
P=pathlib.Path
def need(ok,message):
    if not ok:raise ValueError(message)
def digest(path):
    h=hashlib.sha256()
    with path.open('rb') as f:
        for block in iter(lambda:f.read(1024*1024),b''):h.update(block)
    return h.hexdigest()
need(P('/sys/devices/virtual/dmi/id/board_asset_tag').read_text().strip()=='i-05427334d0e0bf830','Wrong instance')
need(os.getuid()==1000,'Ordinary ubuntu UID')
root=P(namespace)
need(root.parent==P('/home/ubuntu') and not root.exists() and not root.is_symlink(),'Fresh namespace')
guard_path=P('/opt/waferqeq-vm-guard/v1/guard.py')
need(not guard_path.is_symlink() and digest(guard_path)==guard_sha,'Installed guard identity')
guard=['sudo','-n','/usr/bin/python3',str(guard_path)]
state=json.loads(subprocess.check_output(guard+['status'],timeout=30))
need(state['state']['phase']!='poweroff_requested','OS poweroff already requested')
need(all(v['phase']=='received' for v in state['state']['jobs'].values()),'Another guarded job pending')
for p in P('/proc').glob('[0-9]*/comm'):
    try:
        name=p.read_text().strip().lower()
        procstat=p.with_name('stat').read_text()
        procstate=procstat[procstat.rfind(')')+2:].split()[0]
    except FileNotFoundError:continue
    if procstate=='Z':continue
    need(not any(word in name for word in ('cslc','simfab','simulator','apptainer','singularity')),'Existing compiler/container/simulator work')
raw=base64.b64decode(package64,validate=True)
need(len(raw)<=192*1024*1024 and hashlib.sha256(raw).hexdigest()==package_sha,'Bounded exact package')
archive=tarfile.open(fileobj=io.BytesIO(raw),mode='r:gz')
members=archive.getmembers()
need(len(members)<=2048 and len({m.name for m in members})==len(members),'Unique bounded package inventory')
need(sum(m.size for m in members)<=256*1024*1024,'Bounded unpacked package')
for m in members:
    p=pathlib.PurePosixPath(m.name)
    need(m.isfile() and m.name and m.name!='.' and not p.is_absolute() and '..' not in p.parts
         and '\\' not in m.name and ':' not in m.name and p.as_posix()==m.name,'Safe canonical package path')
need(time.time()+1500<deadline_epoch,'Package arrived with operation margin')
# begin atomically disarms arming intent before any experiment namespace write.
subprocess.run(guard+['begin',job],check=True,timeout=30,stdout=sys.stderr)
root.mkdir(mode=0o700)
for m in members:
    p=root/m.name;p.parent.mkdir(mode=0o700,parents=True,exist_ok=True)
    with p.open('xb') as f:f.write(archive.extractfile(m).read())
    p.chmod(0o400)
print('REGISTERED '+job,flush=True)
child=subprocess.Popen(['/usr/bin/python3','-B',str(root/'runtime_remote.py')],cwd=root,start_new_session=True)
try:rc=child.wait(timeout=1440)
except subprocess.TimeoutExpired:
    print('RUNNER_TIMEOUT_GUARD_REMAINS_ACTIVE',flush=True)
    raise
operation=json.loads((root/'operation.json').read_text())
need(operation['compile_invocations']==0,'Runtime-only scope')
status=root/'logs/runtime.status.json'
if operation['runtime_sessions_requested']:
    need(operation['runtime_sessions_requested']==1 and status.is_file(),'Runtime custody record required')
    need(json.loads(status.read_text())['known_terminated'] is True,'Runtime custody unresolved; guard remains active')
else:need(not status.exists(),'No unexpected runtime status')
subprocess.run(guard+['finish',job,'--exit-code',str(rc)],check=True,timeout=30,stdout=sys.stderr)
files={};excluded={}
for p in sorted(root.rglob('*')):
    need(not p.is_symlink(),'No output symlink')
    if p.is_file():
        need(stat.S_ISREG(p.stat().st_mode),'Regular evidence file')
        name=p.relative_to(root).as_posix()
        entry=dict(bytes=p.stat().st_size,sha256=digest(p))
        temporary=name.startswith('tmp/') or any('simfab_traces' in part for part in pathlib.PurePosixPath(name).parts)
        (excluded if temporary else files)[name]=entry
need(len(files)<=4096 and sum(v['bytes'] for v in files.values())<=512*1024*1024,'Bounded return evidence')
with (root/'retrieval-manifest.json').open('x') as f:
    json.dump(dict(files=files,excluded_temporary_files=excluded,job=job,returncode=rc,
                   guard_phase='awaiting_results',shutdown_armed=False),f,indent=2)
paths=[root/name for name in files]+[root/'retrieval-manifest.json']
buf=io.BytesIO()
with tarfile.open(fileobj=buf,mode='w:gz') as tar:
    for p in paths:tar.add(p,arcname=p.relative_to(root).as_posix(),recursive=False)
raw=buf.getvalue()
need(len(raw)<=192*1024*1024,'Bounded compressed evidence')
print('EVIDENCE '+json.dumps(dict(bytes=len(raw),sha256=hashlib.sha256(raw).hexdigest(),base64=base64.b64encode(raw).decode())),flush=True)
print('COMPLETE '+json.dumps(dict(job=job,returncode=rc,guard_phase='awaiting_results',shutdown_armed=False)),flush=True)
'''


def need(ok, message):
    if not ok:
        raise ValueError(message)


def sha(data):
    return hashlib.sha256(data).hexdigest()


def item(data):
    return dict(bytes=len(data), sha256=sha(data))


def save(path, value):
    with path.open('x', encoding='utf8') as f:
        json.dump(value, f, indent=2, allow_nan=False)


def safe_name(name):
    need(isinstance(name, str) and name and name != '.', 'Nonempty archive name')
    p = PurePosixPath(name)
    need(not p.is_absolute() and '..' not in p.parts and '\\' not in name
         and ':' not in name and p.as_posix() == name, 'Canonical relative file path')
    return p


def regular_bytes(path):
    need(not path.is_symlink() and stat.S_ISREG(path.lstat().st_mode), 'Regular local file: ' + str(path))
    return path.read_bytes()


def check_preflight(path):
    raw = regular_bytes(path)
    value = json.loads(raw)
    need(value['status'] == 'PASS_PRELAUNCH_NUMERICAL_ORACLE_ONLY', 'Independent numerical preflight must pass')
    need(value['input_archive'] == dict(bytes=5405060, sha256=INPUT_SHA), 'Exact preflight input archive')
    need(value['source_inputs']['h32_csr.npz'] == dict(bytes=5605107, sha256=SOURCE_SHA),
         'Exact preflight represented matrix')
    need(value['ordinary_rule'] == dict(depth=117, numerator=117, denominator=16777099),
         'Fixed prospective ordinary rounding bound')
    need(value['simulator_executed'] is False and value['full_solver_executed'] is False,
         'Local-only preflight')
    need(value['minimum_input_quantum_exponent'] >= -126
         and value['minimum_product_quantum_exponent'] >= -126
         and value['strict_enlarged_absolute_sum_below_max_finite'] is True,
         'Prospective normal-arithmetic assumptions')
    need(value['independent_exact_superaccumulator_checks'] == 6000
         and value['canonical_kahan_coefficients_per_vector'] == 1259670,
         'Both full vectors qualified')
    need(value['native_coordinate_check'] == dict(coefficients=1259670, unique_coordinates=True,
              exact_coefficient_bits=True, zero_padding=True), 'All native coefficients decoded exactly')
    need(item(regular_bytes(path.parent / 'arrays.npz')) == value['oracle_archive'],
         'Retained local-only oracle bytes')
    need(item(regular_bytes(HERE / 'numerical_oracle.py')) == value['producer'],
         'Exact reviewed oracle producer')
    return dict(path=str(path.resolve()), bytes=len(raw), sha256=sha(raw),
                status=value['status'], input_arrays_sha256=INPUT_SHA,
                source_matrix_sha256=SOURCE_SHA, acceptance_bound_depth=117,
                oracle_archive=value['oracle_archive'], producer=value['producer'])


def payload_files():
    raw = regular_bytes(COMPILED / 'retrieval-manifest.json')
    need(sha(raw) == COMPILE_RECEIPT, 'Preserved compile-v3 receipt')
    record = json.loads(raw)
    need(record['returncode'] == 0 and record['job'] == 'compile-v3-full3000-operator',
         'Successful original compile operation')
    expected = {n: e for n, e in record['files'].items() if n.startswith('build/')}
    actual = set()
    for p in (COMPILED / 'build').rglob('*'):
        need(not p.is_symlink(), 'No preserved build symlink')
        if p.is_file():
            actual.add(p.relative_to(COMPILED).as_posix())
    need(set(expected) == actual and len(actual) == 1018, 'Complete exact preserved build')
    files = {}
    for name, entry in expected.items():
        safe_name(name)
        data = regular_bytes(COMPILED / name)
        need(item(data) == entry, 'Preserved compiled bytes: ' + name)
        files[name] = data
    files['provenance/compile-retrieval-manifest.json'] = raw
    for destination, source in (('provenance/compile-memory.json', 'memory.json'),
                                ('process_support.py', 'process_support.py'),
                                ('elf_gate.py', 'elf_gate.py')):
        data = regular_bytes(COMPILED / source)
        need(item(data) == record['files'][source], 'Preserved support identity: ' + source)
        files[destination] = data
    for name in ('runtime_remote.py', 'simulator_driver.py', 'protocol_validation.py'):
        files[name] = regular_bytes(HERE / name)
        compile(files[name], name, 'exec')
    for name in ('manifest.json', 'arrays.npz'):
        files['fixture/' + name] = regular_bytes(HERE / 'input-v1' / name)
    need(item(files['fixture/arrays.npz']) == dict(bytes=5405060, sha256=INPUT_SHA), 'Exact input-only archive')
    fixture = json.loads(files['fixture/manifest.json'])
    need(fixture['status'] == 'PASS_INPUT_ONLY_COORDINATE_AND_WIRE_ROUNDTRIP'
         and fixture['numerical_outputs_generated'] is False, 'Qualified input-only fixture')
    need(sum(len(v) for v in files.values()) <= MAX_PAYLOAD, 'Bounded package payload')
    return files


def pack(files):
    need(len(files) <= 2048 and sum(len(v) for v in files.values()) <= MAX_PAYLOAD,
         'Bounded input package')
    buf = io.BytesIO()
    with tarfile.open(fileobj=buf, mode='w:gz') as tar:
        for name, raw in sorted(files.items()):
            safe_name(name)
            member = tarfile.TarInfo(name)
            member.size = len(raw)
            member.mode = 0o400
            tar.addfile(member, io.BytesIO(raw))
    raw = buf.getvalue()
    need(len(raw) <= MAX_COMPRESSED, 'Bounded compressed package')
    return raw


def freeze(attempt, preflight_path):
    need(re.fullmatch(r'runtime-v[1-9][0-9]*', attempt.name), 'Fresh runtime-vN name')
    preflight = check_preflight(preflight_path)
    files = payload_files()
    namespace = '/home/ubuntu/qeq-full3000-operator-20260912-' + attempt.name
    manifest = dict(remote_namespace=namespace, deadline_epoch=time.time() + 2400,
                    bounds=BOUNDS, compile_invocations=0, runtime_sessions=1,
                    full_solver=False, automatic_retry=False,
                    compile_receipt_sha256=COMPILE_RECEIPT, input_arrays_sha256=INPUT_SHA,
                    local_preflight_sha256=preflight['sha256'],
                    files={n: item(v) for n, v in files.items()})
    files['package-manifest.json'] = json.dumps(manifest, indent=2, allow_nan=False).encode()
    raw = pack(files)
    # First persistent local attempt write occurs after source/fixture/preflight checks.
    attempt.mkdir(exist_ok=False)
    with (attempt / 'package.tar.gz').open('xb') as f:
        f.write(raw)
    save(attempt / 'intent.json', dict(action='runtime_only', command=SSH,
         package_sha256=sha(raw), job=attempt.name + '-full3000-operator',
         local_numerical_preflight=preflight, manifest=manifest,
         acknowledge_guard=False, arm_shutdown=False))
    return raw, manifest


def unpack_evidence(raw, target):
    need(len(raw) <= MAX_COMPRESSED, 'Bounded compressed return')
    with tarfile.open(fileobj=io.BytesIO(raw), mode='r:gz') as tar:
        members = tar.getmembers()
        need(len(members) <= 4097 and len({m.name for m in members}) == len(members),
             'Bounded unique evidence names')
        need(sum(m.size for m in members) <= MAX_RETURN, 'Bounded unpacked return')
        for member in members:
            safe_name(member.name)
            need(member.isfile(), 'Only regular returned files')
        target.mkdir(exist_ok=False)
        for member in members:
            p = target / member.name
            p.parent.mkdir(parents=True, exist_ok=True)
            with p.open('xb') as f:
                f.write(tar.extractfile(member).read())


def verify_return(target, intended, job, completion):
    manifest = json.loads((target / 'retrieval-manifest.json').read_text())
    need(manifest['job'] == job and manifest['returncode'] == completion['returncode'],
         'Return job and exit status')
    need(completion['job'] == job and completion['guard_phase'] == 'awaiting_results'
         and completion['shutdown_armed'] is False, 'Completed operation leaves unacknowledged guard')
    need(manifest['guard_phase'] == 'awaiting_results' and manifest['shutdown_armed'] is False,
         'Returned guard state contract')
    actual = {p.relative_to(target).as_posix() for p in target.rglob('*') if p.is_file()}
    need(actual == set(manifest['files']) | {'retrieval-manifest.json'}, 'Exact returned inventory')
    for name, entry in manifest['files'].items():
        safe_name(name)
        need(item(regular_bytes(target / name)) == entry, 'Returned bytes: ' + name)
    need(all(manifest['files'].get(name) == entry for name, entry in intended['files'].items()),
         'Packaged source/build/fixture bytes preserved')
    need(json.loads((target / 'package-manifest.json').read_text()) == intended, 'Frozen package manifest preserved')
    need(not set(manifest['files']) & set(manifest['excluded_temporary_files']), 'Excluded inventory disjoint')
    for name, entry in manifest['excluded_temporary_files'].items():
        path = safe_name(name)
        need(name.startswith('tmp/') or any('simfab_traces' in part for part in path.parts),
             'Only declared temporary paths excluded')
        need(type(entry['bytes']) is int and entry['bytes'] >= 0
             and re.fullmatch('[0-9a-f]{64}', entry['sha256']), 'Temporary custody identity')
    operation = json.loads((target / 'operation.json').read_text())
    need(operation['compile_invocations'] == 0, 'No compiler invocation')
    if operation['runtime_sessions_requested']:
        need(operation['runtime_sessions_requested'] == 1, 'One requested runtime session')
        status = json.loads((target / 'logs/runtime.status.json').read_text())
        need(status['known_terminated'] is True, 'Returned runtime termination proof')
    return dict(files=len(actual), receipt_sha256=sha((target / 'retrieval-manifest.json').read_bytes()),
                operation=operation, job=job, operation_returncode=manifest['returncode'])


def launch(attempt, preflight_path):
    raw, manifest = freeze(attempt, preflight_path)
    job = attempt.name + '-full3000-operator'
    code = '\n'.join((
        'namespace=' + repr(manifest['remote_namespace']), 'job=' + repr(job),
        'guard_sha=' + repr(GUARD_SHA), 'deadline_epoch=' + repr(manifest['deadline_epoch']),
        'package_sha=' + repr(sha(raw)), 'package64=' + repr(base64.b64encode(raw).decode()), BOOTSTRAP))
    compile(code, 'runtime-bootstrap', 'exec')
    with (attempt / 'bootstrap.py').open('x', encoding='utf8') as f:
        f.write(code)
    with (attempt / 'launch-source.py').open('xb') as f:
        f.write(Path(__file__).read_bytes())
    started = time.monotonic()
    record = dict(status='FAIL_TRANSPORT', ssh_processes_requested=1, returncode=None,
                  compile_invocations=0, acknowledge_guard=False, arm_shutdown=False)
    process = None
    try:
        with (attempt / 'stdout.txt').open('xb') as out, (attempt / 'stderr.txt').open('xb') as err:
            process = subprocess.Popen(SSH, stdin=subprocess.PIPE, stdout=out, stderr=err)
            try:
                process.communicate(code.encode(), timeout=BOUNDS['transport_seconds'])
            except subprocess.TimeoutExpired:
                process.kill()
                process.wait(timeout=5)
                raise RuntimeError('Transport timeout; remote state unknown, no retry')
        record['returncode'] = process.returncode
        need(process.returncode == 0, 'SSH failed; no retry')
        lines = (attempt / 'stdout.txt').read_text().splitlines()
        payloads = [json.loads(line[9:]) for line in lines if line.startswith('EVIDENCE ')]
        complete = [json.loads(line[9:]) for line in lines if line.startswith('COMPLETE ')]
        registered = [line[11:] for line in lines if line.startswith('REGISTERED ')]
        need(len(payloads) == len(complete) == 1 and registered == [job], 'One complete registered evidence frame')
        spec = payloads[0]
        raw = base64.b64decode(spec['base64'], validate=True)
        need(item(raw) == dict(bytes=spec['bytes'], sha256=spec['sha256']), 'Exact returned archive bytes')
        with (attempt / 'evidence.tar.gz').open('xb') as f:
            f.write(raw)
        target = attempt / 'retrieved'
        unpack_evidence(raw, target)
        record.update(verify_return(target, manifest, job, complete[0]))
        record['status'] = 'PASS_COMPLETE_RETRIEVAL'
    except BaseException as exc:
        record['error'] = repr(exc)
        if process is not None:
            record['returncode'] = process.poll()
    record['wall_seconds'] = time.monotonic() - started
    save(attempt / 'result.json', record)
    print(json.dumps(record, indent=2))
    return 0 if record['status'] == 'PASS_COMPLETE_RETRIEVAL' else 2


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--attempt', required=True)
    parser.add_argument('--numerical-preflight', type=Path, required=True)
    args = parser.parse_args()
    if not re.fullmatch(r'runtime-v[1-9][0-9]*', args.attempt):
        parser.error('Fresh runtime-vN name required')
    raise SystemExit(launch(HERE / args.attempt, args.numerical_preflight))
