"""One read-only custody observation after transport loss; never relaunch or mutate remotely."""
import hashlib
import json
from pathlib import Path
import subprocess
import time

HERE = Path(__file__).resolve().parent
PRIOR = HERE.parent / 'selective_exact_full_runtime_control_v1/runtime-v1'
NAMESPACE = '/home/ubuntu/qeq-row-owned1d-selective-exact-full-20260923-runtime-v1'
JOB = 'qeq-row-owned1d-selective-exact-full-runtime-v1-20260923'
GUARD_SHA = 'bff325b489fb89b08be88da4b1449e1fc4e8952556f77cfa5fcff39e49d7dc83'

REMOTE = r'''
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
'''

def identity(raw):
    return dict(bytes=len(raw),sha256=hashlib.sha256(raw).hexdigest())

def main():
    old=json.loads((PRIOR/'result.json').read_bytes())
    assert old['status']=='FAIL_TRANSPORT' and old['returncode']==255 and old['automatic_retry'] is False
    intended=json.loads((PRIOR/'intent.json').read_bytes())['manifest']
    package=json.dumps(intended,indent=2,allow_nan=False).encode()
    code='\n'.join(('namespace='+repr(NAMESPACE),'job='+repr(JOB),'guard_sha='+repr(GUARD_SHA),
                    'package_manifest_sha='+repr(identity(package)['sha256']),REMOTE))
    compile(code,'read-only-custody-probe','exec')
    out=HERE/'capture-v1';out.mkdir(exist_ok=False)
    ssh=['C:/Windows/System32/OpenSSH/ssh.exe','-i','C:/Users/eyupa/Desktop/crbrs.pem',
         '-o','BatchMode=yes','-o','StrictHostKeyChecking=yes','-o','HostKeyAlias=13.48.56.68',
         '-o','ConnectionAttempts=1','-o','ConnectTimeout=10','-o','ServerAliveInterval=15',
         '-o','ServerAliveCountMax=2','ubuntu@13.60.34.91','/usr/bin/python3 -B -']
    for name,value in [('intent.json',dict(read_only=True,connections_max=1,automatic_retry=False,
        source=identity(Path(__file__).read_bytes()),prior_failure=identity((PRIOR/'result.json').read_bytes()),
        namespace=NAMESPACE,remote_source=identity(code.encode()),timeout_seconds=45))]:
        with (out/name).open('x') as f:json.dump(value,f,indent=2)
    with (out/'remote-source.py').open('x') as f:f.write(code)
    result=dict(status='FAIL_READ_ONLY_DIAGNOSIS',ssh_processes_requested=1,automatic_retry=False,remote_writes=0)
    tick=time.monotonic()
    try:
        with (out/'stdout.txt').open('xb') as stdout,(out/'stderr.txt').open('xb') as stderr:
            proc=subprocess.run(ssh,input=code.encode(),stdout=stdout,stderr=stderr,timeout=45)
        result['returncode']=proc.returncode
        assert proc.returncode==0,'Sole diagnosis failed; no retry'
        observed=json.loads((out/'stdout.txt').read_bytes())
        assert observed['status']=='PASS_READ_ONLY_CUSTODY_OBSERVATION'
        result.update(status=observed['status'],observation=identity((out/'stdout.txt').read_bytes()),
                      processes=observed['processes'],guard=observed['guard'])
    except BaseException as exc:result['error']=repr(exc)
    result['wall_seconds']=time.monotonic()-tick
    with (out/'result.json').open('x') as f:json.dump(result,f,indent=2)
    print(json.dumps(result,indent=2))
    return 0 if result['status']=='PASS_READ_ONLY_CUSTODY_OBSERVATION' else 2

if __name__=='__main__':raise SystemExit(main())
