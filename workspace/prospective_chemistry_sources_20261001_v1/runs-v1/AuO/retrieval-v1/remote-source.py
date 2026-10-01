manifest={'schema': 'source-case-v1', 'case': 'AuO', 'job': 'qeq-prospective-neutrality-auo-20261001-v1', 'namespace': '/home/ubuntu/qeq-prospective-neutrality-auo-20261001-v1', 'instance_id': 'i-05427334d0e0bf830', 'boot_id': 'f8e6ec29-0289-483e-b26e-de0fb325fd54', 'deadline_epoch': 1790845200.0, 'guard_sha256': 'bff325b489fb89b08be88da4b1449e1fc4e8952556f77cfa5fcff39e49d7dc83', 'binaries': {'exporter': {'path': '/home/ubuntu/waferqeq-tools/lammps-export-c4fe/src/lmp_serial', 'sha256': '3b67d0883989aa798177fbeded777afc61863d93f4d19b343c9939bf7943e70e'}, 'stock': {'path': '/home/ubuntu/waferqeq-tools/lammps-c4fe7a5b/src/lmp_serial', 'sha256': 'b1f50c8155c4150e7b1292796ae10d9f67ce0c0269df1dbdb540c09eb244319b'}}, 'preparation_sha256': '53564a786e2281ba903ab10821938dec8ade862217e13e60193e13ba860db73e', 'protocol_sha256': '8a6dfcada496c0fc9e1c43f7f01541bcd156deefb972b227eac3cd336c90f5c3', 'remote_run_sha256': '588e658b94feacf099b16fdef648461a267e244803595a0de8c62ac37f52e6b1', 'files': {'data.AuO': {'bytes': 38534, 'sha256': 'b5303b3d528a45c3c78dbfd295718cf1754434de283daa820ff3ec61923cf4e1'}, 'ffield.reax.AuO': {'bytes': 8690, 'sha256': 'c3551e43e59aede3406a4134c541735609dac82f39500742e029d75078443f72'}, 'in.AuO': {'bytes': 490, 'sha256': 'd9000b96c1d8fa721db731eec1133e64e95dabd6a3569f9540f2ca23b5ee42b5'}, 'lmp_control': {'bytes': 405, 'sha256': '1079da65110bacba32177f9dedd81cf40b6688d852198046d7a043fb4c9371a1'}, 'param.qeq': {'bytes': 48, 'sha256': 'a3c3cb444d359fba43156491ea4a8908845a3984072ea52e7607ab8da939d379'}, 'README': {'bytes': 743, 'sha256': '50d24aebb8ff6303d5a0d687cdb226364e6585585674e09adcff104a1f4aa4f7'}, 'exporter.in': {'bytes': 926, 'sha256': '248a3234f040d9fefd126e66fad364466597cdf32defd7d4b9fad1cbd04a4058'}, 'stock.in': {'bytes': 919, 'sha256': '2cbfe207bf21154d487bbd34a8980b5d8171fbc59d5075d313da9766e808cd8a'}}}
receipt_sha='fd86538ea90b60f28b96e4be395be2b04c465a2c83dff72e1a6fd80143966a8f'
action='collect'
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

