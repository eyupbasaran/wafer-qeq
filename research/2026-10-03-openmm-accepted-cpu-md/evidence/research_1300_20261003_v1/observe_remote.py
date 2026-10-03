"""Read-only remote identity and resource census for the authorized machine."""
import hashlib
import json
import os
from pathlib import Path
import shutil
import signal
import subprocess
import time

signal.alarm(55)
P = Path
assert P('/sys/devices/virtual/dmi/id/board_asset_tag').read_text().strip() == 'i-05427334d0e0bf830'
assert os.getuid() == 1000
guard = P('/opt/waferqeq-vm-guard/v1/guard.py')
guard_sha = hashlib.sha256(guard.read_bytes()).hexdigest()
assert guard_sha == 'bff325b489fb89b08be88da4b1449e1fc4e8952556f77cfa5fcff39e49d7dc83'
result = subprocess.run(['sudo', '-n', '/usr/bin/python3', str(guard), '--dry-run', 'status'],
                        capture_output=True, text=True, timeout=30)
assert result.returncode == 0
state = json.loads(result.stdout)
processes = []
for proc in P('/proc').glob('[0-9]*/comm'):
    try:
        name = proc.read_text().strip()
        stat = proc.with_name('stat').read_text().split(') ', 1)[1].split()
        if stat[0] != 'Z' and int(proc.parent.name) != os.getpid() and any(x in name.lower() for x in
                ['python', 'cslc', 'ld.lld', 'simfab', 'simulator', 'apptainer', 'singularity', 'openmm', 'lmp', 'mpiexec']):
            processes.append({'pid': int(proc.parent.name), 'name': name, 'start_ticks': int(stat[19])})
    except (FileNotFoundError, ProcessLookupError):
        pass
tools = {}
for name in ['python3', 'gcc', 'g++', 'cmake', 'ninja', 'nvidia-smi']:
    tools[name] = shutil.which(name)
print(json.dumps({'instance': 'i-05427334d0e0bf830', 'utc_epoch': time.time(),
    'boot_id': P('/proc/sys/kernel/random/boot_id').read_text().strip(),
    'observer_pid': os.getpid(), 'guard_sha256': guard_sha, 'guard': state,
    'recognized_runtime_processes': processes, 'cpu_count': os.cpu_count(), 'load': os.getloadavg(),
    'memory': P('/proc/meminfo').read_text(),
    'filesystems': {p: dict(zip(['total', 'used', 'free'], shutil.disk_usage(p))) for p in ['/home/ubuntu', '/dev/shm', '/tmp']},
    'tools': tools, 'python_version': subprocess.check_output(['python3', '--version'], text=True).strip(),
    'remote_writes': 0}))
