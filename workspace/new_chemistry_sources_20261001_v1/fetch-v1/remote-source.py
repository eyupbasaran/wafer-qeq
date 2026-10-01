import signal
signal.alarm(50)
from pathlib import Path
assert Path('/proc/sys/kernel/random/boot_id').read_text().strip()=='f8e6ec29-0289-483e-b26e-de0fb325fd54'

import hashlib,json,os,pathlib,shutil,subprocess,time
P=pathlib.Path
instance=P('/sys/devices/virtual/dmi/id/board_asset_tag').read_text().strip()
assert instance=='i-05427334d0e0bf830', 'Wrong instance'
assert os.getuid()==1000, 'Wrong user'
guard=P('/opt/waferqeq-vm-guard/v1/guard.py')
assert not guard.is_symlink()
sha=hashlib.sha256(guard.read_bytes()).hexdigest()
assert sha=='bff325b489fb89b08be88da4b1449e1fc4e8952556f77cfa5fcff39e49d7dc83'
r=subprocess.run(['sudo','-n','/usr/bin/python3',str(guard),'--dry-run','status'],capture_output=True,text=True,timeout=30)
assert r.returncode==0, 'Guard observation failed'
g=json.loads(r.stdout)
processes=[]
for p in P('/proc').glob('[0-9]*/comm'):
    try:
        name=p.read_text().strip()
        stat=p.with_name('stat').read_text().split(') ',1)[1].split()
        if stat[0]!='Z' and any(s in name.lower() for s in ('cslc','ld.lld','simfab','simulator','apptainer','singularity','cs_python')):
            processes.append(dict(pid=int(p.parent.name),name=name,start_ticks=int(stat[19])))
    except FileNotFoundError:pass
sdk=P('/home/ubuntu/software/cerebras/sdk/cs_sdk/cs_python')
print(json.dumps(dict(instance_id=instance,boot_id=P('/proc/sys/kernel/random/boot_id').read_text().strip(),
    utc_epoch=time.time(),guard_sha256=sha,guard=g,scientific_processes=processes,
    cpu_count=os.cpu_count(),load_average=os.getloadavg(),disk_free=shutil.disk_usage('/home/ubuntu').free,
    cs_python_sha256=hashlib.sha256(sdk.read_bytes()).hexdigest(),remote_writes=0)))

import base64
assert g['dry_run'] is True and g['busy']==['process:'+str(os.getpid())+':python3']
assert processes==[] and g['state']['requested'] is False and g['state']['deadline_uptime'] is None
assert all(x['phase']=='received' for x in g['state']['jobs'].values())
for entry in P('/proc').glob('[0-9]*/comm'):
    try:
        comm=entry.read_text().strip().lower();s=entry.with_name('stat').read_text().split(') ',1)[1].split()
        assert s[0]=='Z' or not comm.startswith(('lmp','mpirun','mpiexec')),'Existing source computation'
    except FileNotFoundError:pass
root=P('/home/ubuntu/waferqeq-tools/lammps-export-c4fe')
r=subprocess.run(['git','-C',str(root),'rev-parse','HEAD'],capture_output=True,text=True,timeout=10)
assert r.returncode==0 and r.stdout.strip()=='c4fe7a5bcf91f6b1ee634b1f79c55d671fa0badf'
binaries={}
for name,path,pin in [('exporter',root/'src/lmp_serial','3b67d0883989aa798177fbeded777afc61863d93f4d19b343c9939bf7943e70e'),
  ('stock',P('/home/ubuntu/waferqeq-tools/lammps-c4fe7a5b/src/lmp_serial'),'b1f50c8155c4150e7b1292796ae10d9f67ce0c0269df1dbdb540c09eb244319b')]:
    assert path.is_file() and not path.is_symlink()
    with path.open('rb') as f:actual=hashlib.file_digest(f,'sha256').hexdigest()
    assert actual==pin;binaries[name]=dict(path=str(path),sha256=pin)
files={}
for case,forcefield in [('AuO','ffield.reax.AuO'),('FeOH3','ffield.reax.Fe_O_C_H'),('ZnOH2','ffield.reax.ZnOH')]:
    for name in ('README','in.'+case,'data.'+case,'lmp_control','param.qeq',forcefield):
        path=root/'examples/reaxff'/case/name
        assert path.is_file() and not path.is_symlink() and path.stat().st_size<65536
        raw=path.read_bytes();files[case+'/'+name]=dict(bytes=len(raw),sha256=hashlib.sha256(raw).hexdigest(),base64=base64.b64encode(raw).decode())
for name in ('LICENSE','COPYING'):
    path=root/name
    if path.is_file() and not path.is_symlink():
        assert path.stat().st_size<65536;raw=path.read_bytes();files['upstream-'+name]=dict(bytes=len(raw),sha256=hashlib.sha256(raw).hexdigest(),base64=base64.b64encode(raw).decode())
assert sum(f['bytes'] for f in files.values())<262144
print(json.dumps(dict(status='READ_ONLY_PRESCRIBED_SOURCE_BYTES',files=files,binaries=binaries,source_head=r.stdout.strip(),
    utc_epoch=time.time(),remote_writes=0,science_launched=False)))
