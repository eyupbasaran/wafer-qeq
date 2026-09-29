"""Streamed by local control with exact manifest/package variables prefixed."""
import base64
import hashlib
import io
import json
import os
from pathlib import Path, PurePosixPath
import signal
import stat
import subprocess
import sys
import tarfile
import time

def need(ok,message):
    if not ok:raise ValueError(message)

def sha(path):
    h=hashlib.sha256()
    with path.open('rb') as f:
        for block in iter(lambda:f.read(1048576),b''):h.update(block)
    return h.hexdigest()

need(os.getuid()==1000,'Ordinary user')
need(Path('/sys/devices/virtual/dmi/id/board_asset_tag').read_text().strip()==manifest['instance_id'],'Pinned instance')
need(Path('/proc/sys/kernel/random/boot_id').read_text().strip()==manifest['boot_id'],'Pinned boot')
need(time.time()+1680<manifest['deadline_epoch'],'Compilation and publication fit deadline')
root=Path(manifest['namespace']);job=manifest['job']
need(root.parent==Path('/home/ubuntu') and not root.exists() and not root.is_symlink(),'Fresh namespace')
guard_path=Path('/opt/waferqeq-vm-guard/v1/guard.py')
need(not guard_path.is_symlink() and sha(guard_path)==manifest['guard_sha256'],'Pinned guard')
guard=['sudo','-n','/usr/bin/python3',str(guard_path)]
state=json.loads(subprocess.check_output(guard+['--dry-run','status'],timeout=30))['state']
need(state['phase']!='poweroff_requested' and not state['requested'] and state['deadline_uptime'] is None,'Keep-on window')
need(all(v['phase']=='received' for v in state['jobs'].values()),'No outstanding managed job')
for p in Path('/proc').glob('[0-9]*/comm'):
    try:
        name=p.read_text().strip().lower();s=p.with_name('stat').read_text()
        if s[s.rfind(')')+2:].split()[0]=='Z':continue
    except FileNotFoundError:continue
    need(not any(word in name for word in ('cslc','ld.lld','simfab','simulator','apptainer','singularity','cs_python')),'No conflicting compute process')
raw=base64.b64decode(package64,validate=True)
need(len(raw)<=192*1048576 and hashlib.sha256(raw).hexdigest()==package_sha,'Exact bounded package')
archive=tarfile.open(fileobj=io.BytesIO(raw),mode='r:gz');members=archive.getmembers()
need(len(members)<=4096 and len({m.name for m in members})==len(members),'Unique bounded inventory')
need(sum(m.size for m in members)<=256*1048576,'Unpacked byte bound')
for m in members:
    p=PurePosixPath(m.name)
    need(m.isfile() and m.name!='.' and not p.is_absolute() and '..' not in p.parts and '\\' not in m.name and ':' not in m.name and p.as_posix()==m.name,'Safe package member')
need({m.name for m in members}==set(manifest['files'])|{'package-manifest.json'},'Exact streamed inventory')
for m in members:
    data=archive.extractfile(m).read()
    if m.name=='package-manifest.json':need(json.loads(data)==manifest,'Manifest exact')
    else:need(dict(bytes=len(data),sha256=hashlib.sha256(data).hexdigest())==manifest['files'][m.name],'File exact')
started=json.loads(subprocess.check_output(guard+['begin',job],timeout=30))['state']
need(started['jobs'][job]['phase']=='active' and not started['requested'] and started['deadline_uptime'] is None,'Guard begin disarmed')
need({k:v for k,v in started['jobs'].items() if k!=job}==state['jobs'],'Other jobs unchanged')
root.mkdir(mode=0o700)
for m in members:
    p=root/m.name;p.parent.mkdir(mode=0o700,parents=True,exist_ok=True)
    with p.open('xb') as f:f.write(archive.extractfile(m).read())
    p.chmod(0o400)
transport=root/'.transport';transport.mkdir(mode=0o700)
with (transport/'launch-intent.json').open('x') as f:
    json.dump(dict(job=job,namespace=str(root),package_sha256=package_sha,package_manifest_sha256=sha(root/'package-manifest.json'),
        boot_id=manifest['boot_id'],automatic_retry=False,acknowledge_guard=False,arm_shutdown=False),f,indent=2)
(transport/'launch-intent.json').chmod(0o400)
signal.signal(signal.SIGHUP,signal.SIG_IGN)
pid=os.fork()
if pid:
    print('DETACHED '+json.dumps(dict(job=job,pid=pid,namespace=str(root),boot_id=manifest['boot_id'],
        operation_complete=False,automatic_retry=False)),flush=True)
    os._exit(0)
try:
    os.setsid()
    fd=os.open(os.devnull,os.O_RDONLY);os.dup2(fd,0);os.close(fd)
    for fd,name in ((1,'bootstrap.stdout'),(2,'bootstrap.stderr')):
        opened=os.open(str(transport/name),os.O_WRONLY|os.O_CREAT|os.O_EXCL,0o600)
        os.dup2(opened,fd);os.close(opened)
    s=Path('/proc/self/stat').read_text()
    owner=dict(pid=os.getpid(),pgid=os.getpgrp(),sid=os.getsid(0),start_ticks=int(s[s.rfind(')')+2:].split()[19]),role='detached-bootstrap')
    need(owner['pid']==owner['pgid']==owner['sid'],'Detached session')
    with (transport/'bootstrap-owner.json').open('x') as f:json.dump(owner,f,indent=2)
    (transport/'bootstrap-owner.json').chmod(0o400)
    child=subprocess.Popen(['/usr/bin/python3','-B',str(root/'remote_compile.py')],cwd=root,start_new_session=True)
    s=(Path('/proc')/str(child.pid)/'stat').read_text()
    child_owner=dict(pid=child.pid,pgid=child.pid,sid=child.pid,start_ticks=int(s[s.rfind(')')+2:].split()[19]),role='compile-supervisor')
    temporary=transport/'supervisor-owner.pending'
    with temporary.open('x') as f:json.dump(child_owner,f,indent=2)
    temporary.chmod(0o400);temporary.rename(transport/'supervisor-owner.json')
    try:rc=child.wait(timeout=1440)
    except subprocess.TimeoutExpired:
        import importlib.util
        spec=importlib.util.spec_from_file_location('owned_cleanup',root/'process_support.py')
        support=importlib.util.module_from_spec(spec);spec.loader.exec_module(support)
        termination=dict(supervisor=support.terminate_group(child.pid,child))
        command_owner=root/'logs/compile.owner.json'
        if command_owner.is_file():
            co=json.loads(command_owner.read_bytes());sp=Path('/proc')/str(co['pid'])/'stat'
            try:
                raw=sp.read_text();fields=raw[raw.rfind(')')+2:].split()
                if int(fields[19])==co['start_ticks'] and int(fields[2])==co['pgid']:
                    termination['compiler']=support.terminate_group(co['pgid'])
            except FileNotFoundError:pass
        with (transport/'timeout-termination.json').open('x') as f:json.dump(termination,f,indent=2)
        raise RuntimeError('Supervisor timeout; owned groups observed/terminated; guard remains active')
    operation=json.loads((root/'operation.json').read_bytes())
    need(operation['compile_invocations'] in (0,1) and operation['runtime_sessions_requested']==0,'Compile-only bounded counts')
    if operation['compile_invocations']:
        status=json.loads((root/'logs/compile.status.json').read_bytes())
        need(status['known_terminated'] is True,'Compiler custody unresolved')
    need(rc in (0,2),'Documented result exit')
    subprocess.run(guard+['finish',job,'--exit-code',str(rc)],check=True,timeout=30,stdout=sys.stderr)
    def deadline(signum,frame):raise TimeoutError('Publication deadline')
    signal.signal(signal.SIGALRM,deadline);remaining=manifest['deadline_epoch']-time.time()
    need(remaining>0,'Publication before absolute deadline');signal.setitimer(signal.ITIMER_REAL,remaining)
    sys.stdout.flush();sys.stderr.flush()
    fd=os.open(os.devnull,os.O_WRONLY);os.dup2(fd,1);os.dup2(fd,2);os.close(fd)
    for name in ('bootstrap.stdout','bootstrap.stderr'):
        p=transport/name;need(p.stat().st_size<=8388608,'Bounded transport log');p.chmod(0o400)
    files={};excluded={}
    for p in sorted(root.rglob('*')):
        need(not p.is_symlink(),'No evidence symlinks')
        if p.is_file():
            need(stat.S_ISREG(p.stat().st_mode),'Regular evidence')
            name=p.relative_to(root).as_posix();item=dict(bytes=p.stat().st_size,sha256=sha(p))
            temporary=name.startswith('tmp/') or any('simfab_traces' in v for v in PurePosixPath(name).parts)
            (excluded if temporary else files)[name]=item
    need(len(files)<=4096 and sum(v['bytes'] for v in files.values())<=512*1048576,'Evidence bound')
    with (root/'retrieval-manifest.json').open('x') as f:
        json.dump(dict(files=files,excluded_temporary_files=excluded,job=job,returncode=rc,guard_phase='awaiting_results',shutdown_armed=False),f,indent=2)
except BaseException as exc:
    try:
        with (transport/'bootstrap-failure.json').open('x') as f:json.dump(dict(error=repr(exc),automatic_retry=False),f,indent=2)
    except BaseException:pass
    os._exit(2)
signal.setitimer(signal.ITIMER_REAL,0)
os._exit(0)
