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

assert g['dry_run'] is True and g['busy']==['process:'+str(os.getpid())+':python3']
assert processes==[] and g['state']['requested'] is False and g['state']['deadline_uptime'] is None
assert all(x['phase']=='received' for x in g['state']['jobs'].values())
root=P('/home/ubuntu/waferqeq-tools/lammps-export-c4fe')
binary=root/'src/lmp_serial'
assert root.is_dir() and not root.is_symlink() and binary.is_file() and not binary.is_symlink()
binary_sha=hashlib.sha256(binary.read_bytes()).hexdigest()
assert binary_sha=='3b67d0883989aa798177fbeded777afc61863d93f4d19b343c9939bf7943e70e'
r=subprocess.run(['git','-C',str(root),'rev-parse','HEAD'],capture_output=True,text=True,timeout=10)
assert r.returncode==0 and r.stdout.strip()=='c4fe7a5bcf91f6b1ee634b1f79c55d671fa0badf'
examples=root/'examples/reaxff'
items=[]
for d in sorted(examples.iterdir()):
    assert len(items)<100
    if not d.is_dir() or d.is_symlink():continue
    files=[dict(name=f.name,bytes=f.stat().st_size) for f in sorted(d.iterdir()) if f.is_file() and not f.is_symlink()]
    assert len(files)<100
    items.append(dict(name=d.name,files=files))
print(json.dumps(dict(status='READ_ONLY_SOURCE_INVENTORY',observer_pid=os.getpid(),root=str(root),binary_sha256=binary_sha,
    lammps_head=r.stdout.strip(),examples=items,utc_epoch=time.time(),science_launched=False,remote_writes=0)))
