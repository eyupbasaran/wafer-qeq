"""One read-only SSH observation of the pinned research VM; no remote writes."""
import argparse
import hashlib
import ipaddress
import json
from pathlib import Path
import subprocess

REMOTE = r'''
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
'''

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--ip',required=True)
    p.add_argument('--output',type=Path,required=True)
    args=p.parse_args()
    ipaddress.IPv4Address(args.ip)
    args.output.mkdir(parents=True,exist_ok=False)
    command=['C:/Windows/System32/OpenSSH/ssh.exe','-i','C:/Users/eyupa/Desktop/crbrs.pem',
        '-o','BatchMode=yes','-o','StrictHostKeyChecking=yes','-o','HostKeyAlias=13.48.56.68',
        '-o','ConnectionAttempts=1','-o','ConnectTimeout=10','-o','ServerAliveInterval=15',
        '-o','ServerAliveCountMax=2','ubuntu@'+args.ip,'/usr/bin/python3 -B -']
    (args.output/'remote-source.py').write_text(REMOTE,encoding='utf8')
    (args.output/'intent.json').write_text(json.dumps(dict(command=command,remote_writes=0,
        remote_source_sha256=hashlib.sha256(REMOTE.encode()).hexdigest(),retry=False),indent=2))
    try:
        result=subprocess.run(command,input=REMOTE.encode(),capture_output=True,timeout=50)
    except subprocess.TimeoutExpired as exc:
        (args.output/'stdout.txt').write_bytes(exc.stdout or b'')
        (args.output/'stderr.txt').write_bytes(exc.stderr or b'')
        raise SystemExit('Observation timed out; no state change or retry')
    (args.output/'stdout.txt').write_bytes(result.stdout)
    (args.output/'stderr.txt').write_bytes(result.stderr)
    if result.returncode:
        raise SystemExit('Observation failed, exit '+str(result.returncode))
    value=json.loads(result.stdout)
    g=value['guard'];state=g['state']
    summary={k:v for k,v in value.items() if k!='guard'}
    summary.update(guard_phase=state['phase'],shutdown_requested=state['requested'],
        deadline_uptime=state['deadline_uptime'],guard_jobs=len(state['jobs']),
        outstanding_jobs={k:v for k,v in state['jobs'].items() if v['phase']!='received'},
        guard_busy=g['busy'],shutdown_setting_verified=g['shutdown_setting_verified'])
    (args.output/'result.json').write_text(json.dumps(summary,indent=2))
    print(json.dumps(summary,indent=2))

if __name__=='__main__':main()
