"""One read-only SSH inventory, no workload, retry, or remote file writes."""
import json
from pathlib import Path
import subprocess
import time

HERE = Path(__file__).resolve().parent
SSH = ['C:/Windows/System32/OpenSSH/ssh.exe', '-i', 'C:/Users/eyupa/Desktop/crbrs.pem',
       '-o', 'BatchMode=yes', '-o', 'StrictHostKeyChecking=yes', '-o', 'HostKeyAlias=13.48.56.68',
       '-o', 'ConnectionAttempts=1', '-o', 'ConnectTimeout=10', '-o', 'ServerAliveInterval=15',
       '-o', 'ServerAliveCountMax=2', 'ubuntu@16.171.5.14', '/usr/bin/python3 -B -']
REMOTE = r'''
import hashlib,json,os,pathlib,subprocess
P=pathlib.Path
assert os.getuid()==1000
assert P('/sys/devices/virtual/dmi/id/board_asset_tag').read_text().strip()=='i-05427334d0e0bf830'
def read(name):
    p=P(name)
    return p.read_text()[:16000] if p.is_file() else None
info={name:read(name) for name in ['/proc/meminfo','/proc/loadavg','/proc/self/cgroup',
    '/sys/fs/cgroup/cpu.max','/sys/fs/cgroup/cpu.stat','/sys/fs/cgroup/cpuset.cpus.effective',
    '/sys/fs/cgroup/memory.max','/sys/fs/cgroup/memory.events']}
topology=json.loads(subprocess.check_output(['/usr/bin/lscpu','--json'],timeout=10))
busy=[]
for p in P('/proc').glob('[0-9]*/comm'):
    try:
        name=p.read_text().strip(); raw=p.with_name('stat').read_text()
        fields=raw[raw.rfind(')')+2:].split()
    except FileNotFoundError: continue
    if fields[0]!='Z' and any(w in name.lower() for w in ['cslc','ld.lld','simfab','simulator','apptainer','singularity']):
        busy.append({'pid':int(p.parent.name),'name':name})
print(json.dumps(dict(status='PASS_READ_ONLY_HOST_INVENTORY',cpu_count=os.cpu_count(),
    affinity=sorted(os.sched_getaffinity(0)),topology=topology,system=info,busy=busy,
    remote_writes=0,compiler_invocations=0,simulator_invocations=0),indent=2))
'''

def main():
    compile(REMOTE, 'read-only-inventory', 'exec')
    out=HERE/'host-inventory-v1'
    out.mkdir(exist_ok=False)
    tick=time.monotonic()
    with (out/'intent.json').open('x') as f:
        json.dump(dict(command=SSH,remote_script=REMOTE,retries=0,timeout_seconds=40),f,indent=2)
    result=dict(status='FAIL_READ_ONLY_INVENTORY',ssh_processes_requested=1,retries=0)
    try:
        with (out/'stdout.json').open('xb') as stdout,(out/'stderr.txt').open('xb') as stderr:
            p=subprocess.run(SSH,input=REMOTE.encode(),stdout=stdout,stderr=stderr,timeout=40)
        result['returncode']=p.returncode
        assert p.returncode==0
        data=json.loads((out/'stdout.json').read_text())
        assert data['status']=='PASS_READ_ONLY_HOST_INVENTORY'
        result.update(status='PASS_READ_ONLY_INVENTORY',inventory=data)
    except BaseException as exc:
        result['error']=repr(exc)
    result['wall_seconds']=time.monotonic()-tick
    with (out/'result.json').open('x') as f:json.dump(result,f,indent=2)
    print(json.dumps(result,indent=2))
    return 0 if result['status']=='PASS_READ_ONLY_INVENTORY' else 2

if __name__=='__main__':raise SystemExit(main())
