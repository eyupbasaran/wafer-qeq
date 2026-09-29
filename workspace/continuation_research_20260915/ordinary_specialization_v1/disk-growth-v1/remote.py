
import hashlib,json,os,pathlib,subprocess,shutil
P=pathlib.Path
def need(ok,message):
    if not ok:raise RuntimeError(message)
def call(command,limit=60):
    p=subprocess.run(command,capture_output=True,text=True,timeout=limit)
    print(json.dumps(dict(command=command,returncode=p.returncode,stdout=p.stdout,stderr=p.stderr)),flush=True)
    need(p.returncode==0,'Command failed; no retry')
    return p.stdout
need(os.getuid()==1000,'Ubuntu identity')
need(P('/sys/devices/virtual/dmi/id/board_asset_tag').read_text().strip()=='i-05427334d0e0bf830','Exact instance')
guard=P('/opt/waferqeq-vm-guard/v1/guard.py')
need(not guard.is_symlink() and hashlib.sha256(guard.read_bytes()).hexdigest()=='bff325b489fb89b08be88da4b1449e1fc4e8952556f77cfa5fcff39e49d7dc83','Exact guard')
gc=['sudo','-n','/usr/bin/python3',str(guard)]
before=json.loads(call(gc+['--dry-run','status']))
need(all(v['phase']=='received' for v in before['state']['jobs'].values()),'All prior evidence received')
after=json.loads(call(gc+['cancel']))
need(after['state']['jobs']==before['state']['jobs'] and after['state']['requested'] is False and after['state']['deadline_uptime'] is None,'Preserve jobs; cancel shutdown')
mount=json.loads(call(['findmnt','-J','-T','/home/ubuntu','-o','SOURCE,TARGET,FSTYPE']))['filesystems']
need(mount==[dict(source='/dev/nvme0n1p1',target='/',fstype='ext4')],'Exact mounted root ext4')
disks=json.loads(call(['lsblk','-J','-b','-o','NAME,PATH,SIZE,TYPE,FSTYPE,MOUNTPOINTS,PKNAME,SERIAL']))['blockdevices']
disk=next(d for d in disks if d['path']=='/dev/nvme0n1')
need(disk['serial']=='vol0ff75d1c4015aa8fc' and disk['size']==128849018880,'Exact expanded120GiB EBS')
part=next(p for p in disk['children'] if p['path']=='/dev/nvme0n1p1')
need(part['size']==106299375104 and part['fstype']=='ext4' and part['mountpoints']==['/'],'Exact old root partition; no repeated growth')
old_others={p['path']:p for p in disk['children'] if p['path']!=part['path']}
call(['sudo','-n','growpart','-N','/dev/nvme0n1','1'])
call(['sudo','-n','growpart','/dev/nvme0n1','1'])
call(['sudo','-n','resize2fs','/dev/nvme0n1p1'],90)
newdisks=json.loads(call(['lsblk','-J','-b','-o','NAME,PATH,SIZE,TYPE,FSTYPE,MOUNTPOINTS,PKNAME,SERIAL']))['blockdevices']
newdisk=next(d for d in newdisks if d['path']=='/dev/nvme0n1')
newpart=next(p for p in newdisk['children'] if p['path']==part['path'])
need(newdisk['serial']==disk['serial'] and newdisk['size']==disk['size'],'Same EBS device')
need({p['path']:p for p in newdisk['children'] if p['path']!=part['path']}==old_others,'Boot partitions unchanged')
need(newpart['size']>part['size'] and newpart['fstype']=='ext4' and newpart['mountpoints']==['/'],'Root partition grew in place')
call(['df','-B1','-T','/home/ubuntu'])
space=shutil.disk_usage('/home/ubuntu')
need(space.free>20*1024**3,'At least20GiB usable free space')
print(json.dumps(dict(status='PASS_ROOT_EXT4_EXPANDED',free_bytes=space.free,total_bytes=space.total,partition_bytes=newpart['size'],shutdown_cancelled=True,compiler_invocations=0,runtime_sessions=0)),flush=True)
