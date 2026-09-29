namespace='/home/ubuntu/qeq-row-owned1d-selective-exact-full-20260923-runtime-v1'
job='qeq-row-owned1d-selective-exact-full-runtime-v1-20260923'
guard_sha='bff325b489fb89b08be88da4b1449e1fc4e8952556f77cfa5fcff39e49d7dc83'
package_manifest_sha='abf4c2797b84d75a8e961aaa0859b6f12663d0a39ad7f3fbd9909008736276df'

import hashlib,json,os,stat,subprocess,time
from pathlib import Path
assert os.getuid()==1000
assert Path('/sys/devices/virtual/dmi/id/board_asset_tag').read_text().strip()=='i-05427334d0e0bf830'
root=Path(namespace)
s=root.lstat()
assert stat.S_ISDIR(s.st_mode) and s.st_uid==1000 and not root.is_symlink()
def get(relative,limit=1024*1024):
 p=root/relative
 if not p.exists():return dict(present=False)
 st=p.lstat()
 assert stat.S_ISREG(st.st_mode) and not p.is_symlink() and st.st_uid==1000 and st.st_size<=limit
 raw=p.read_bytes()
 return dict(present=True,bytes=len(raw),sha256=hashlib.sha256(raw).hexdigest(),text=raw.decode())
package=get('package-manifest.json',4*1024*1024)
assert package['sha256']==package_manifest_sha
processes=[]
for p in Path('/proc').glob('[0-9]*'):
 try:
  raw=(p/'stat').read_text(); f=raw[raw.rfind(')')+2:].split()
  comm=(p/'comm').read_text().strip()
  cmd=(p/'cmdline').read_bytes()
  cwd=os.readlink(p/'cwd')
 except (FileNotFoundError,ProcessLookupError,PermissionError):continue
 if str(p.name)==str(os.getpid()):continue
 if namespace.encode() in cmd or cwd==namespace or cwd.startswith(namespace+'/') or any(t in comm.lower() for t in ('simfab','cslc','apptainer','singularity')):
  processes.append(dict(pid=int(p.name),comm=comm,state=f[0],ppid=int(f[1]),pgid=int(f[2]),session=int(f[3]),
   start_ticks=int(f[19]),utime_ticks=int(f[11]),stime_ticks=int(f[12]),rss_pages=int(f[21]),cwd=cwd,
   current_namespace_in_argv=namespace.encode() in cmd))
records={name:get(name) for name in ('operation.json','logs/runtime.owner.json','logs/runtime.status.json',
 'output/result.json','retrieval-manifest.json')}
for name in ('logs/runtime.stdout','logs/runtime.stderr'):
 p=root/name
 if not p.exists():records[name]=dict(present=False);continue
 st=p.lstat();assert stat.S_ISREG(st.st_mode) and not p.is_symlink() and st.st_uid==1000 and st.st_size<=8*1024*1024
 with p.open('rb') as f:f.seek(max(0,st.st_size-65536));raw=f.read(65536)
 records[name]=dict(present=True,total_bytes=st.st_size,tail_bytes=len(raw),tail_text=raw.decode(errors='replace'))
guard=Path('/opt/waferqeq-vm-guard/v1/guard.py')
assert not guard.is_symlink() and hashlib.sha256(guard.read_bytes()).hexdigest()==guard_sha
state=subprocess.run(['sudo','-n','/usr/bin/python3',str(guard),'--dry-run','status'],capture_output=True,text=True,timeout=20)
assert state.returncode==0
g=json.loads(state.stdout);assert g['dry_run'] is True
print(json.dumps(dict(status='PASS_READ_ONLY_CUSTODY_OBSERVATION',timestamp_epoch=time.time(),
 namespace=namespace,namespace_uid=s.st_uid,namespace_mode=oct(stat.S_IMODE(s.st_mode)),
 package_manifest={k:v for k,v in package.items() if k!='text'},processes=processes,records=records,
 guard=dict(job=g['state']['jobs'].get(job),requested=g['state']['requested'],deadline_uptime=g['state']['deadline_uptime'],
 phase=g['state']['phase'],would_request_poweroff=g.get('would_request_poweroff'),dry_run=g['dry_run']),
 remote_writes=0,compiler_invocations=0,runtime_sessions=0,automatic_retry=False)))
