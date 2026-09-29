"""One read-only state check after the preserved predecessor-check failure."""
import hashlib
import json
import subprocess
from pathlib import Path

HERE = Path(__file__).resolve().parent
OUT = HERE / 'dispatch-diagnostic-v1'
SSH = ['C:/Windows/System32/OpenSSH/ssh.exe', '-i', 'C:/Users/eyupa/Desktop/crbrs.pem',
       '-o', 'BatchMode=yes', '-o', 'StrictHostKeyChecking=yes', '-o', 'HostKeyAlias=13.48.56.68',
       '-o', 'ConnectionAttempts=1', '-o', 'ConnectTimeout=10',
       'ubuntu@13.60.34.91', '/usr/bin/python3 -B -']
REMOTE = r'''
import hashlib,json,os,pathlib,subprocess
P=pathlib.Path
def need(v,s):
    if not v:raise ValueError(s)
need(os.getuid()==1000,'Ubuntu identity')
need(P('/sys/devices/virtual/dmi/id/board_asset_tag').read_text().strip()=='i-05427334d0e0bf830','Instance')
need(P('/proc/sys/kernel/random/boot_id').read_text().strip()=='41b13af5-1e8d-451a-95b9-897015cb561b','Boot')
guard=P('/opt/waferqeq-vm-guard/v1/guard.py')
need(not guard.is_symlink() and hashlib.sha256(guard.read_bytes()).hexdigest()=='bff325b489fb89b08be88da4b1449e1fc4e8952556f77cfa5fcff39e49d7dc83','Guard identity')
r=json.loads(subprocess.check_output(['sudo','-n','/usr/bin/python3',str(guard),'status'],timeout=20))
state=r['state'];job='qeq-vector-fill-profile-compile-v1-20260923'
root=P('/home/ubuntu/qeq-vector-fill-profile-20260923-compile-v1')
live=[]
for p in P('/proc').glob('[0-9]*/comm'):
    try:
        name=p.read_text().strip().lower();s=p.with_name('stat').read_text();z=s[s.rfind(')')+2:].split()[0]
    except FileNotFoundError:continue
    if z!='Z' and any(w in name for w in ('cslc','ld.lld','simfab','simulator','apptainer','singularity')):
        live.append(dict(pid=int(p.parent.name),name=name))
v=dict(status='READ_ONLY_DISPATCH_DIAGNOSTIC',namespace_exists=root.exists(),namespace_symlink=root.is_symlink(),
       failed_job_present=job in state['jobs'],all_jobs_received=all(x['phase']=='received' for x in state['jobs'].values()),
       shutdown_requested=state['requested'],deadline_uptime=state['deadline_uptime'],live_compute=live,
       paired_component=state['jobs'].get('qeq-cho105-paired-operator-runtime-v4-20260923'),
       auxiliary_compile=state['jobs'].get('qeq-cho105-paired-auxiliary-compile-v1-20260923'),remote_writes=0)
print(json.dumps(v,indent=2),flush=True)
need(not v['namespace_exists'] and not v['namespace_symlink'] and not v['failed_job_present'],'Failed dispatch has no namespace/job')
need(v['all_jobs_received'] and not v['shutdown_requested'] and v['deadline_uptime'] is None and not live,'Idle unarmed state')
'''

def save(p, v):
    with p.open('x', encoding='utf-8') as f:
        json.dump(v, f, indent=2)

def main():
    failure=json.loads((HERE/'attempt-v1/launch-result.json').read_bytes())
    stderr=(HERE/'attempt-v1/stderr.txt').read_bytes()
    if failure['status']!='FAIL_DETACHED_DISPATCH' or b'ValueError: Exact predecessor' not in stderr:
        raise ValueError('Exact preserved failure')
    OUT.mkdir()
    save(OUT/'intent.json',dict(command=SSH,remote_source_sha256=hashlib.sha256(REMOTE.encode()).hexdigest(),
        read_only=True,automatic_retry=False,ssh_processes=1,preserved_failure_sha256=hashlib.sha256((HERE/'attempt-v1/launch-result.json').read_bytes()).hexdigest()))
    result=dict(status='FAIL_DIAGNOSTIC',automatic_retry=False,remote_writes=0)
    try:
        with (OUT/'stdout.txt').open('xb') as out,(OUT/'stderr.txt').open('xb') as err:
            p=subprocess.run(SSH,input=REMOTE.encode(),stdout=out,stderr=err,timeout=45)
        result.update(returncode=p.returncode,ssh_known_terminated=True)
        result['observation']=json.loads((OUT/'stdout.txt').read_bytes())
        if p.returncode==0:result['status']='PASS_IDLE_UNARMED_NO_FAILED_NAMESPACE'
    except Exception as exc:result['error']=repr(exc)
    save(OUT/'result.json',result)
    print(json.dumps(result,indent=2))
    return 0 if result['status'].startswith('PASS_') else 2

if __name__=='__main__':raise SystemExit(main())
