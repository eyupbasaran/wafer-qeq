"""Read-only check for an existing executable memory-backed work area."""
import importlib.metadata
import json
import os
from pathlib import Path
import signal
import subprocess

signal.alarm(35)
P = Path
assert P('/sys/devices/virtual/dmi/id/board_asset_tag').read_text().strip() == 'i-05427334d0e0bf830'
assert P('/proc/sys/kernel/random/boot_id').read_text().strip() == 'f8e6ec29-0289-483e-b26e-de0fb325fd54'
assert os.getuid() == 1000
result = {}
for name in ['openmm', 'numpy', 'pip']:
    try:
        distribution = importlib.metadata.distribution(name)
        result[name] = {'version': distribution.version, 'path': str(distribution.locate_file(''))}
    except importlib.metadata.PackageNotFoundError:
        result[name] = None
print(json.dumps({'mounts': P('/proc/mounts').read_text(), 'packages': result,
    'guard_help': subprocess.run(['sudo','-n','python3','/opt/waferqeq-vm-guard/v1/guard.py','--help'],
                                capture_output=True,text=True,timeout=20).stdout,
    'remote_writes': 0}))
