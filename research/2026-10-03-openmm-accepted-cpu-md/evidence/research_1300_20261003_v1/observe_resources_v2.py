"""Read-only idle admission plus the host descriptors needed for the paper."""
import hashlib
import json
import os
from pathlib import Path
import platform
import signal
import subprocess
import time

signal.alarm(40)
P=Path
root=P('/run/qeq-openmm-20261003-v2')
guard=P('/opt/waferqeq-vm-guard/v1/guard.py')
instance=P('/sys/devices/virtual/dmi/id/board_asset_tag').read_text().strip()
boot=P('/proc/sys/kernel/random/boot_id').read_text().strip()
assert instance=='i-05427334d0e0bf830'
assert boot=='f8e6ec29-0289-483e-b26e-de0fb325fd54'
assert hashlib.sha256(guard.read_bytes()).hexdigest()=='bff325b489fb89b08be88da4b1449e1fc4e8952556f77cfa5fcff39e49d7dc83'
r=subprocess.run(['sudo','-n','python3',str(guard),'--dry-run','status'],capture_output=True,text=True,timeout=15)
assert r.returncode==0
status=json.loads(r.stdout)
assert not status['state']['requested'] and status['state']['deadline_uptime'] is None
assert status['state']['jobs']['openmm-linux-20261003-v1']['phase']=='active'
assert all(x==f'process:{os.getpid()}:python3' for x in status['busy']),status['busy']
total=sum(p.stat().st_size for p in root.rglob('*') if p.is_file())
models=sorted({s.split(':',1)[1].strip() for s in P('/proc/cpuinfo').read_text().splitlines() if s.startswith('model name')})
compiler=subprocess.run(['g++','--version'],capture_output=True,text=True,timeout=5)
assert compiler.returncode==0
print(json.dumps({'utc_epoch':time.time(),'instance':instance,'boot':boot,'guard':status,
 'storage_counted_as_by_supervisor_bytes':total,'remaining_of_512MiB':512*1024**2-total,
 'cpu_models':models,'logical_cpu_count':os.cpu_count(),'uname':list(os.uname()),
 'python':platform.python_version(),'libc':platform.libc_ver(),'gpp_version':compiler.stdout.splitlines()[0],
 'memory':P('/proc/meminfo').read_text(),'remote_writes':0}))
