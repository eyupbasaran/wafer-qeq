"""Freeze, guard, compile once, and retrieve immutable diagnostics. No runtime.

Each attempt is an exclusive directory, with one SSH process. An acknowledgement
is a separate explicit action after complete local retrieval and verification.
"""
import argparse
import base64
import gzip
import hashlib
import io
import json
from pathlib import Path, PurePosixPath
import subprocess
import tarfile
import time
import generate_source as g

HERE = Path(__file__).resolve().parent
SSH = ['C:/Windows/System32/OpenSSH/ssh.exe', '-i', 'C:/Users/eyupa/Desktop/crbrs.pem',
       '-o', 'BatchMode=yes', '-o', 'StrictHostKeyChecking=yes', '-o', 'ConnectionAttempts=1',
       '-o', 'ConnectTimeout=10', '-o', 'ServerAliveInterval=15', '-o', 'ServerAliveCountMax=2',
       'ubuntu@13.48.56.68', '/usr/bin/python3 -B -']

BOOTSTRAP = r'''
import base64,gzip,hashlib,io,json,os,pathlib,stat,subprocess,sys,tarfile,time
P=pathlib.Path
assert P('/sys/devices/virtual/dmi/id/board_asset_tag').read_text().strip()=='i-05427334d0e0bf830'
assert os.getuid()==1000
root=P(namespace)
assert root.parent==P('/home/ubuntu') and not root.exists() and not root.is_symlink()
guard=['sudo','-n','/usr/bin/python3','/opt/waferqeq-vm-guard/v1/guard.py']
state=json.loads(subprocess.check_output(guard+['status'],timeout=30))
assert state['state']['phase']!='poweroff_requested', 'OS poweroff already requested'
assert all(v['phase']=='received' for v in state['state']['jobs'].values()), 'Another guarded job pending'
for p in P('/proc').glob('[0-9]*/comm'):
    try:
        name=p.read_text().strip().lower()
        procstat=p.with_name('stat').read_text()
        procstate=procstat[procstat.rfind(')')+2:].split()[0]
    except FileNotFoundError:continue
    if procstate=='Z':continue
    assert not any(word in name for word in ('cslc','simfab','simulator','apptainer','singularity')), 'Existing compiler/container/simulator work'
raw=base64.b64decode(package64,validate=True)
assert hashlib.sha256(raw).hexdigest()==package_sha
archive=tarfile.open(fileobj=io.BytesIO(raw),mode='r:gz')
members=archive.getmembers()
assert len({m.name for m in members})==len(members)
assert sum(m.size for m in members)<4*1024*1024
for m in members:
    p=pathlib.PurePosixPath(m.name)
    assert m.isfile() and not p.is_absolute() and '..' not in p.parts and '\\' not in m.name and ':' not in m.name
# The guard is made active before the experiment creates its namespace.
subprocess.run(guard+['begin',job],check=True,timeout=30,stdout=sys.stderr)
root.mkdir(mode=0o700)
for m in members:
    p=root/m.name;p.parent.mkdir(parents=True,exist_ok=True)
    with p.open('xb') as f:f.write(archive.extractfile(m).read())
    p.chmod(0o400)
print('REGISTERED '+job,flush=True)
child=subprocess.Popen(['/usr/bin/python3','-B',str(root/'compile_remote.py')],cwd=root,start_new_session=True)
try:rc=child.wait(timeout=1440)
except subprocess.TimeoutExpired:
    # Runner has its own shorter watchdog and owns compiler descendants. If it
    # overruns, leave the durable guard active and require explicit diagnosis.
    print('RUNNER_TIMEOUT_GUARD_REMAINS_ACTIVE',flush=True)
    raise
status=root/'logs/compile.status.json'
assert status.is_file() or json.loads((root/'operation.json').read_text())['compile_invocations']==0
if status.is_file():
    assert json.loads(status.read_text())['known_terminated'], 'Compiler custody unresolved; guard remains active'
subprocess.run(guard+['finish',job,'--exit-code',str(rc)],check=True,timeout=30,stdout=sys.stderr)
files={};excluded={}
for p in sorted(root.rglob('*')):
    assert not p.is_symlink()
    if p.is_file():
        assert stat.S_ISREG(p.stat().st_mode)
        name=p.relative_to(root).as_posix()
        h=hashlib.sha256()
        with p.open('rb') as f:
            for block in iter(lambda:f.read(1024*1024),b''):h.update(block)
        entry=dict(bytes=p.stat().st_size,sha256=h.hexdigest())
        (excluded if name.startswith('tmp/') else files)[name]=entry
assert sum(v['bytes'] for v in files.values())<=512*1024*1024
with (root/'retrieval-manifest.json').open('x') as f:json.dump(dict(files=files,excluded_temporary_files=excluded,job=job,returncode=rc),f,indent=2)
paths=[root/name for name in files]+[root/'retrieval-manifest.json']
buf=io.BytesIO()
with tarfile.open(fileobj=buf,mode='w:gz') as tar:
    for p in paths:tar.add(p,arcname=p.relative_to(root).as_posix(),recursive=False)
raw=buf.getvalue()
assert len(raw)<=192*1024*1024
print('EVIDENCE '+json.dumps(dict(bytes=len(raw),sha256=hashlib.sha256(raw).hexdigest(),base64=base64.b64encode(raw).decode())),flush=True)
print('COMPLETE '+json.dumps(dict(job=job,returncode=rc,guard_phase='awaiting_results')),flush=True)
'''


def sha(data):
    return hashlib.sha256(data).hexdigest()


def save(path, value):
    with path.open('x', encoding='utf8') as f:
        json.dump(value, f, indent=2)


def support_source():
    old = g.read(g.ROOT / 'continuation_research_20260911/native_kahan_hq_v2/remote_runner.py')
    text = 'import hashlib,json,os,signal,subprocess,time\nfrom pathlib import Path\nROOT=Path(__file__).resolve().parent\n'
    for name in ('require', 'sha', 'write', 'process_start_ticks', 'group_state', 'terminate_group', 'trace_inventory', 'command'):
        marker = '\ndef ' + name + '('
        begin = old.index(marker) + 1
        end = old.find('\ndef ', begin)
        if end < 0:
            raise ValueError('Missing Python function boundary')
        text += '\n' + old[begin:end]
    compile(text, 'process_support.py', 'exec')
    return text.encode()


def freeze(attempt, source):
    attempt.mkdir(exist_ok=False)
    namespace = '/home/ubuntu/qeq-full3000-operator-20260912-' + attempt.name
    files = {'source/' + p.relative_to(source).as_posix(): p.read_bytes()
             for p in source.rglob('*') if p.is_file()}
    files['compile_remote.py'] = (HERE / 'compile_remote.py').read_bytes()
    files['process_support.py'] = support_source()
    files['elf_gate.py'] = (g.ROOT / 'continuation_research_20260911/native_kahan_hq_v2/elf_gate.py').read_bytes()
    manifest = dict(remote_namespace=namespace, deadline_epoch=time.time() + 2400,
                    compile_limit_seconds=1200, runtime_sessions=0,
                    files={n:dict(bytes=len(v),sha256=sha(v)) for n,v in files.items()})
    files['package-manifest.json'] = json.dumps(manifest, indent=2).encode()
    buf = io.BytesIO()
    with tarfile.open(fileobj=buf, mode='w:gz') as tar:
        for name, raw in sorted(files.items()):
            m = tarfile.TarInfo(name); m.size=len(raw); m.mode=0o400
            tar.addfile(m, io.BytesIO(raw))
    raw = buf.getvalue()
    with (attempt / 'package.tar.gz').open('xb') as f:f.write(raw)
    save(attempt / 'intent.json', dict(action='compile_only', command=SSH, package_sha256=sha(raw),
                                     job=attempt.name+'-full3000-operator', manifest=manifest))
    return raw, namespace


def launch(attempt, source):
    raw, namespace = freeze(attempt, source)
    job = attempt.name + '-full3000-operator'
    code = 'namespace='+repr(namespace)+'\njob='+repr(job)+'\npackage_sha='+repr(sha(raw))+'\npackage64='+repr(base64.b64encode(raw).decode())+'\n'+BOOTSTRAP
    compile(code, 'remote-bootstrap', 'exec')
    with (attempt/'bootstrap.py').open('x',encoding='utf8') as f:f.write(code)
    with (attempt/'launch-source.py').open('xb') as f:f.write(Path(__file__).read_bytes())
    start = time.monotonic()
    record = dict(status='FAIL_TRANSPORT', ssh_processes=1, runtime_sessions=0)
    with (attempt / 'stdout.txt').open('xb') as out, (attempt / 'stderr.txt').open('xb') as err:
        p = subprocess.Popen(SSH, stdin=subprocess.PIPE, stdout=out, stderr=err)
        try:
            p.communicate(code.encode(), timeout=1680)
            record['returncode'] = p.returncode
        except subprocess.TimeoutExpired:
            p.kill(); p.wait(timeout=5)
            record.update(returncode=p.returncode, error='Local transport timeout; remote state unknown')
    record['wall_seconds'] = time.monotonic()-start
    try:
        if record['returncode'] != 0:
            raise ValueError('SSH failed; no retry')
        payloads = [json.loads(line[9:]) for line in (attempt/'stdout.txt').read_text().splitlines() if line.startswith('EVIDENCE ')]
        if len(payloads)!=1:
            raise ValueError('One complete evidence frame required')
        spec=payloads[0]; raw=base64.b64decode(spec['base64'],validate=True)
        if len(raw)!=spec['bytes'] or sha(raw)!=spec['sha256']:
            raise ValueError('Evidence stream identity')
        with (attempt/'evidence.tar.gz').open('xb') as f:f.write(raw)
        target=attempt/'retrieved';target.mkdir()
        with tarfile.open(fileobj=io.BytesIO(raw),mode='r:gz') as tar:
            members=tar.getmembers()
            if len({m.name for m in members})!=len(members) or sum(m.size for m in members)>512*1024*1024:
                raise ValueError('Bounded unique return inventory')
            for m in members:
                path=PurePosixPath(m.name)
                if not m.isfile() or path.is_absolute() or '..' in path.parts or '\\' in m.name or ':' in m.name:
                    raise ValueError('Unsafe returned path')
                p=target/m.name;p.parent.mkdir(parents=True,exist_ok=True)
                with p.open('xb') as f:f.write(tar.extractfile(m).read())
        manifest=json.loads((target/'retrieval-manifest.json').read_text())
        actual={p.relative_to(target).as_posix() for p in target.rglob('*') if p.is_file()}
        if actual!=set(manifest['files'])|{'retrieval-manifest.json'}:
            raise ValueError('Exact returned inventory')
        for name,item in manifest['files'].items():
            data=(target/name).read_bytes()
            if len(data)!=item['bytes'] or sha(data)!=item['sha256']:
                raise ValueError('Returned file identity: '+name)
        intended=json.loads((attempt/'intent.json').read_text())['manifest']['files']
        if any(manifest['files'].get(name)!=item for name,item in intended.items()):
            raise ValueError('Source changed during compilation')
        record.update(status='PASS_COMPLETE_RETRIEVAL', files=len(actual), receipt_sha256=sha((target/'retrieval-manifest.json').read_bytes()),
                      operation=json.loads((target/'operation.json').read_text()), job=job)
    except BaseException as exc:
        record['error']=repr(exc)
    save(attempt/'result.json',record)
    print(json.dumps(record,indent=2))
    return 0 if record['status']=='PASS_COMPLETE_RETRIEVAL' else 2


if __name__ == '__main__':
    p=argparse.ArgumentParser();p.add_argument('--attempt',required=True);p.add_argument('--source',default='source-v1');a=p.parse_args()
    if not __import__('re').fullmatch(r'compile-v[1-9][0-9]*',a.attempt):p.error('Fresh compile-vN name required')
    raise SystemExit(launch(HERE/a.attempt,HERE/a.source))
