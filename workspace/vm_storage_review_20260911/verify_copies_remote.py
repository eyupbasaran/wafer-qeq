"""Read-only verification of two specifically identified, locally archived traces."""
import datetime
import hashlib
import json
import os
from pathlib import Path
import socket
import stat
import time

start=time.monotonic()
assert os.getuid()==1000 and socket.gethostname()=='ip-172-31-47-234'
root=Path('/home/ubuntu/qeq-halo-generic-spmv-20260910-v1')
spec=[('simfab_traces/stream0',2523801936,'29efd0740a9a98a91e945dea634c43cc9ba75d2a87105f2e27cfef707cc9e4de'),
      ('simfab_traces/stream1',2691022568,'aa2022af1e09b32136fec25e23fe6f265b7bde79a300eb09591c8b70b47761eb')]
out=dict(utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),uid=os.getuid(),hostname=socket.gethostname(),
    read_only=True,files=[],active_user_references=[],process_scan_errors=[],other_uid_processes_not_inspected=0)
try:
    for name,size,pin in spec:
        p=root/name;s=p.lstat()
        assert p.resolve()==p and stat.S_ISREG(s.st_mode) and s.st_uid==1000 and s.st_size==size
        h=hashlib.sha256()
        with p.open('rb') as f:
            while block:=f.read(8*1024*1024):
                if time.monotonic()-start>44:raise TimeoutError('Read-only hashing time bound')
                h.update(block)
        after=p.lstat()
        stable=(s.st_dev,s.st_ino,s.st_size,s.st_mtime_ns,s.st_ctime_ns)==(after.st_dev,after.st_ino,after.st_size,after.st_mtime_ns,after.st_ctime_ns)
        out['files'].append(dict(path=str(p),bytes=size,allocated_bytes=512*s.st_blocks,sha256=h.hexdigest(),
            matches_preserved_local_manifest=h.hexdigest()==pin,stable_during_hash=stable,links=s.st_nlink,inode=s.st_ino,device=s.st_dev))
        assert stable and h.hexdigest()==pin
    for proc in Path('/proc').iterdir():
        if not proc.name.isdecimal():continue
        try:
            if proc.stat().st_uid!=os.getuid():out['other_uid_processes_not_inspected']+=1;continue
            targets=[proc/'cwd',proc/'exe']
            targets.extend((proc/'fd').iterdir())
            for link in targets:
                try:value=os.readlink(link)
                except FileNotFoundError:continue
                if value==str(root) or value.startswith(str(root)+'/'):
                    out['active_user_references'].append(dict(pid=int(proc.name),reference=link.name,path=value))
        except FileNotFoundError:pass
        except PermissionError:out['process_scan_errors'].append(dict(pid=int(proc.name),error='permission denied'))
    out['all_trace_copies_match']=len(out['files'])==2 and all(f['matches_preserved_local_manifest'] and f['stable_during_hash'] for f in out['files'])
except BaseException as exc:out['error']=repr(exc);out['all_trace_copies_match']=False
out['wall_seconds']=time.monotonic()-start
print(json.dumps(out))
