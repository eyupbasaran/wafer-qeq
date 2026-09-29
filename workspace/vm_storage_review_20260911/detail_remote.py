"""Read-only second-level disk/large-file inventory. Executed through SSH stdin."""
import datetime
import json
import os
from pathlib import Path
import shutil
import socket
import stat
import subprocess
import time

start=time.monotonic()
assert os.getuid()==1000 and socket.gethostname()=='ip-172-31-47-234'
roots=['/home/ubuntu/wafer-qeq','/home/ubuntu/cerebras-lab','/home/ubuntu/actions-runner',
    '/home/ubuntu/waferqeq-tools','/home/ubuntu/software','/home/ubuntu/.cache',
    '/home/ubuntu/qeq-halo-generic-spmv-20260910-v1','/home/ubuntu/qeq-temporal-source-20260911-v1']
p=subprocess.run(['du','-x','-a','-B1',*roots],stdout=subprocess.PIPE,stderr=subprocess.PIPE,text=True,timeout=42,check=False)
directories=[];large_files=[];errors=[];scanned=0
for line in p.stdout.splitlines():
    size,sep,name=line.partition('\t')
    if not sep or not size.isdecimal():continue
    scanned+=1;size=int(size);path=Path(name)
    root=next((r for r in roots if name==r or name.startswith(r+'/')),None)
    if root is None:continue
    depth=len(path.relative_to(root).parts)
    if size<64*1024**2 and depth>2:continue
    try:
        s=path.lstat()
        if stat.S_ISDIR(s.st_mode):
            if depth<=2 or size>=1024**3:directories.append(dict(path=name,allocated_bytes=size,depth=depth))
        elif stat.S_ISREG(s.st_mode) and size>=64*1024**2:
            large_files.append(dict(path=name,allocated_bytes=size,bytes=s.st_size,links=s.st_nlink,device=s.st_dev,inode=s.st_ino,
                uid=s.st_uid,mtime_utc=datetime.datetime.fromtimestamp(s.st_mtime,datetime.timezone.utc).isoformat()))
    except OSError as exc:errors.append(dict(path=name,error=repr(exc)))
result=dict(utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),uid=os.getuid(),hostname=socket.gethostname(),
    read_only=True,du_returncode=p.returncode,du_errors=p.stderr.splitlines()[:30],metadata_errors=errors[:20],
    scanned_usage_records=scanned,disk_free_bytes=shutil.disk_usage('/home/ubuntu').free,
    directories=sorted(directories,key=lambda r:r['allocated_bytes'],reverse=True),
    large_files=sorted(large_files,key=lambda r:r['allocated_bytes'],reverse=True),wall_seconds=time.monotonic()-start)
print(json.dumps(result))
