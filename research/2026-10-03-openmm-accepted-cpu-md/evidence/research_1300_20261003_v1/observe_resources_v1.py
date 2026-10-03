"""Read-only identity, idleness and remaining admitted RAM-storage budget."""
import hashlib
import json
import os
from pathlib import Path
import signal
import subprocess
import time

signal.alarm(35)
P = Path
root = P('/run/qeq-openmm-20261003-v2')
guard = P('/opt/waferqeq-vm-guard/v1/guard.py')
assert P('/sys/devices/virtual/dmi/id/board_asset_tag').read_text().strip() == 'i-05427334d0e0bf830'
assert P('/proc/sys/kernel/random/boot_id').read_text().strip() == 'f8e6ec29-0289-483e-b26e-de0fb325fd54'
assert hashlib.sha256(guard.read_bytes()).hexdigest() == 'bff325b489fb89b08be88da4b1449e1fc4e8952556f77cfa5fcff39e49d7dc83'
r = subprocess.run(['sudo', '-n', 'python3', str(guard), '--dry-run', 'status'], capture_output=True, text=True, timeout=15)
assert r.returncode == 0
status = json.loads(r.stdout)
assert not status['state']['requested']
assert status['state']['jobs']['openmm-linux-20261003-v1']['phase'] == 'active'
assert all(x == f'process:{os.getpid()}:python3' for x in status['busy']), status['busy']
sizes = {p.name: sum(f.stat().st_size for f in p.rglob('*') if f.is_file()) if p.is_dir() else p.stat().st_size for p in root.iterdir()}
total = sum(p.stat().st_size for p in root.rglob('*') if p.is_file())
print(json.dumps({'utc_epoch': time.time(), 'guard': status, 'storage_counted_as_by_supervisor_bytes': total,
                  'remaining_of_512MiB': 512*1024**2-total, 'per_namespace_bytes': sizes,
                  'memory': P('/proc/meminfo').read_text(), 'remote_writes': 0}))
