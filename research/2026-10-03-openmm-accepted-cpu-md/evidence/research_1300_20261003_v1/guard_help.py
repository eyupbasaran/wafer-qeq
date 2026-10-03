import hashlib
import json
import os
from pathlib import Path
import signal
import subprocess

signal.alarm(45)
P = Path
assert P('/sys/devices/virtual/dmi/id/board_asset_tag').read_text().strip() == 'i-05427334d0e0bf830'
assert P('/proc/sys/kernel/random/boot_id').read_text().strip() == 'f8e6ec29-0289-483e-b26e-de0fb325fd54'
guard = P('/opt/waferqeq-vm-guard/v1/guard.py')
assert hashlib.sha256(guard.read_bytes()).hexdigest() == 'bff325b489fb89b08be88da4b1449e1fc4e8952556f77cfa5fcff39e49d7dc83'
print(json.dumps({name: subprocess.run(['sudo', '-n', 'python3', str(guard), name, '--help'], capture_output=True, text=True, timeout=10).stdout for name in ['begin', 'finish', 'received']}))
