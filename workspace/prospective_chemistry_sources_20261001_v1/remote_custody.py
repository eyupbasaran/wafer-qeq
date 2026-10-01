"""Read-only complete collection, or explicit exact receipt ACK + disarm."""
import hashlib,io,json,os,signal,subprocess,sys,tarfile
from pathlib import Path,PurePosixPath
signal.alarm(150 if action=='collect' else 85)
def need(ok,msg):
    if not ok:raise ValueError(msg)
def ident(raw):return dict(bytes=len(raw),sha256=hashlib.sha256(raw).hexdigest())
def regular(p):
    need(p.is_file() and not p.is_symlink(),'Regular evidence');return p.read_bytes()
def safe(name):
    p=PurePosixPath(name)
    need(name and not p.is_absolute() and '..' not in p.parts and ':' not in name and '\\' not in name and p.as_posix()==name,'Safe path')
def terminal(o):
    try:
        s=(Path('/proc')/str(o['pid'])/'stat').read_text().split(') ',1)[1].split()
        need(s[0]=='Z' or int(s[19])!=o['start_ticks'],'Recorded process terminal')
    except FileNotFoundError:pass
need(os.getuid()==1000,'Ordinary user')
need(Path('/sys/devices/virtual/dmi/id/board_asset_tag').read_text().strip()==manifest['instance_id'],'Instance')
need(Path('/proc/sys/kernel/random/boot_id').read_text().strip()==manifest['boot_id'],'Boot')
root=Path(manifest['namespace'])
need(root.parent==Path('/home/ubuntu') and root.is_dir() and not root.is_symlink() and root.stat().st_uid==1000,'Owned namespace')
need(json.loads(regular(root/'manifest.json'))==manifest,'Frozen manifest')
receipt_raw=regular(root/'retrieval-manifest.json');receipt=json.loads(receipt_raw)
need(ident(receipt_raw)['sha256']==receipt_sha and receipt['job']==manifest['job'],'Exact receipt')
need(len(receipt['files'])<512 and sum(p['bytes'] for p in receipt['files'].values())<=512*1024**2,'Bounded evidence')
for name,pin in receipt['files'].items():
    safe(name);p=root/name
    need(not any(a.is_symlink() for a in p.parents if a!=root.parent),'No linked parent')
    need(ident(regular(p))==pin,'Exact evidence '+name)
need({p.relative_to(root).as_posix() for p in root.rglob('*') if p.is_file()}==set(receipt['files'])|{'retrieval-manifest.json'},'Closed evidence tree')
terminal(json.loads(regular(root/'supervisor-owner.json')))
operation=json.loads(regular(root/'operation.json'))
need(operation['all_groups_terminal'] and operation['compile_invocations']==0 and operation['cerebras_runtime_sessions']==0,'Source only, terminal')
for p in root.glob('*/owner.json'):terminal(json.loads(regular(p)))
for p in Path('/proc').glob('[0-9]*/comm'):
    try:
        name=p.read_text().strip().lower();s=p.with_name('stat').read_text().split(') ',1)[1].split()
        need(s[0]=='Z' or not name.startswith(('lmp','mpirun','mpiexec','cslc','simfab','simulator','apptainer','singularity','cs_python')),'No conflicting source/science')
    except FileNotFoundError:pass
g=Path('/opt/waferqeq-vm-guard/v1/guard.py')
need(not g.is_symlink() and ident(regular(g))['sha256']==manifest['guard_sha256'],'Guard identity')
def guard(*args):
    r=subprocess.run(['sudo','-n','/usr/bin/python3',str(g),*args],capture_output=True,text=True,timeout=20)
    need(r.returncode==0,'Guard command');return json.loads(r.stdout)
before=guard('--dry-run','status')
need(before['busy']==['process:'+str(os.getpid())+':python3'],'Only this custody observer')
state=before['state'];job=manifest['job']
need(not state['requested'] and state['deadline_uptime'] is None,'Keep-on state')
need(state['jobs'][job]['phase']=='awaiting_results' and state['jobs'][job]['exit_code']==receipt['returncode'],'Awaiting exact outcome')
need(all(x['phase']=='received' for k,x in state['jobs'].items() if k!=job),'All other jobs closed')
if action=='collect':
    class Limited(io.BytesIO):
        def write(self,data):
            need(self.tell()+len(data)<=256*1024**2,'Archive cap');return super().write(data)
    archive=Limited()
    with tarfile.open(fileobj=archive,mode='w:gz') as t:
        for name in sorted(set(receipt['files'])|{'retrieval-manifest.json'}):
            raw=regular(root/name);info=tarfile.TarInfo(name);info.size=len(raw);info.mode=0o400
            t.addfile(info,io.BytesIO(raw))
    sys.stdout.buffer.write(archive.getvalue());sys.stdout.buffer.flush()
elif action=='ack':
    try:guard('received',job,'--receipt',receipt_sha)
    finally:final=guard('cancel')['state']
    need(not final['requested'] and final['deadline_uptime'] is None,'Disarmed after ACK')
    need(final['jobs'][job]['phase']=='received' and final['jobs'][job]['receipt_sha256']==receipt_sha,'Exact ACK')
    need({k:v for k,v in final['jobs'].items() if k!=job}=={k:v for k,v in state['jobs'].items() if k!=job},'Other jobs unchanged')
    print(json.dumps(dict(status='PASS_EXACT_RECEIPT_ACKNOWLEDGED_UNARMED',job=job,receipt_sha256=receipt_sha,shutdown_requested=False,all_jobs_received=True)))
else:raise ValueError('Unknown custody action')

