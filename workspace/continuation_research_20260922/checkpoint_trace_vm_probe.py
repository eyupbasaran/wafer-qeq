"""One read-only check of the authorized VM and preserved timeout receipt."""
import json
from pathlib import Path
import shlex
import subprocess
import time

BASE=Path(__file__).resolve().parent
REMOTE=r'''
import hashlib,json,os,shutil,subprocess
from pathlib import Path
assert os.getuid()==1000
instance=Path('/sys/devices/virtual/dmi/id/board_asset_tag').read_text().strip()
assert instance=='i-05427334d0e0bf830'
guard=Path('/opt/waferqeq-vm-guard/v1/guard.py')
assert not guard.is_symlink() and hashlib.sha256(guard.read_bytes()).hexdigest()=='bff325b489fb89b08be88da4b1449e1fc4e8952556f77cfa5fcff39e49d7dc83'
state=json.loads(subprocess.check_output(['sudo','-n','/usr/bin/python3',str(guard),'status'],timeout=15))
root=Path('/home/ubuntu/qeq-checkpoint-probe-20260922-runtime-v1')
assert root.is_dir() and not root.is_symlink() and root.stat().st_uid==1000
receipt=root/'retrieval-manifest.json'
assert receipt.is_file() and not receipt.is_symlink()
receipt_sha=hashlib.sha256(receipt.read_bytes()).hexdigest()
assert receipt_sha=='2678e4ed941e5aef3d42366b585c05b2b0187d663ae2850ed843dc2158d5239d'
busy=[];python=[]
for p in Path('/proc').glob('[0-9]*/comm'):
    try:
        name=p.read_text().strip();raw=p.with_name('stat').read_text();fields=raw[raw.rfind(')')+2:].split()
    except FileNotFoundError: continue
    if fields[0]=='Z': continue
    row=dict(pid=int(p.parent.name),name=name,ppid=int(fields[1]),start_ticks=int(fields[19]))
    if any(w in name.lower() for w in ('cslc','ld.lld','simfab','simulator','apptainer','singularity')):busy.append(row)
    if 'python' in name.lower():python.append(row)
mem=next(int(x.split()[1])*1024 for x in Path('/proc/meminfo').read_text().splitlines() if x.startswith('MemAvailable:'))
pending={k:v for k,v in state['state']['jobs'].items() if v['phase']!='received'}
print(json.dumps(dict(status='PASS_READ_ONLY_VM_INSPECTION',instance=instance,
    boot_id=Path('/proc/sys/kernel/random/boot_id').read_text().strip(),guard_phase=state['state']['phase'],
    guard_shutdown_requested=state['state']['requested'],pending_jobs=pending,
    preserved_runtime_receipt_sha256=receipt_sha,busy=busy,python_processes=python,
    memory_available_bytes=mem,disk_free_bytes=shutil.disk_usage('/home/ubuntu').free,
    remote_writes=0,compiler_invocations=0,runtime_sessions=0)))
'''


def main():
    out=BASE/'checkpoint-trace-vm-probe-v1';out.mkdir(exist_ok=False)
    ssh=['C:/Windows/System32/OpenSSH/ssh.exe','-i','C:/Users/eyupa/Desktop/crbrs.pem',
         '-o','BatchMode=yes','-o','StrictHostKeyChecking=yes','-o','HostKeyAlias=13.48.56.68',
         '-o','ConnectionAttempts=1','-o','ConnectTimeout=10','ubuntu@13.60.34.91',
         '/usr/bin/python3 -B -c '+shlex.quote(REMOTE)]
    with (out/'intent.json').open('x') as f:json.dump(dict(read_only=True,connections=1,retry=False),f)
    begin=time.monotonic()
    r=subprocess.run(ssh,capture_output=True,timeout=45)
    for name,raw in [('stdout.txt',r.stdout),('stderr.txt',r.stderr)]:
        with (out/name).open('xb') as f:f.write(raw)
    result=dict(returncode=r.returncode,wall_seconds=time.monotonic()-begin)
    if r.returncode==0:result.update(json.loads(r.stdout))
    with (out/'result.json').open('x') as f:json.dump(result,f,indent=2)
    print(json.dumps(result,indent=2))
    return r.returncode


if __name__=='__main__':raise SystemExit(main())
