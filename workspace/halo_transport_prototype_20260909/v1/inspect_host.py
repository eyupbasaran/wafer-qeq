"""One read-only SSH inspection; exclusive local raw capture, no retry."""
import json
from pathlib import Path
import subprocess

HERE = Path(__file__).resolve().parent
capture = HERE / 'host-inspection-v1'
capture.mkdir()
command = """set -eu
id
hostname
stat -c '%U %a %s %n' /home/ubuntu/software/cerebras/sdk/cs_sdk/cslc /home/ubuntu/software/cerebras/sdk/cs_sdk/cs_python /home/ubuntu/software/cerebras/sdk/cs_sdk/sdk-cbcore-2.10.0-sdk-202604101435-4586d3f0d8.sif
sha256sum /home/ubuntu/software/cerebras/sdk/cs_sdk/cslc /home/ubuntu/software/cerebras/sdk/cs_sdk/cs_python /home/ubuntu/software/cerebras/sdk/cs_sdk/sdk-cbcore-2.10.0-sdk-202604101435-4586d3f0d8.sif
sed -n '1,240p' /home/ubuntu/software/cerebras/sdk/cs_sdk/cslc
sed -n '1,240p' /home/ubuntu/software/cerebras/sdk/cs_sdk/cs_python
command -v apptainer
command -v singularity || true
"""
args = ['ssh', '-i', 'C:/Users/eyupa/Desktop/crbrs.pem', '-o', 'BatchMode=yes',
        '-o', 'StrictHostKeyChecking=yes', '-o', 'ConnectionAttempts=1', '-o',
        'ConnectTimeout=15', 'ubuntu@13.48.56.68', 'bash -s']
with (capture / 'intent.json').open('x') as f:
    json.dump({'command': args, 'script': command, 'retry': False}, f, indent=2)
with (capture / 'stdout.txt').open('xb') as out, (capture / 'stderr.txt').open('xb') as err:
    p = subprocess.Popen(args, stdin=subprocess.PIPE, stdout=out, stderr=err)
    try:
        p.communicate(command.encode(), timeout=120)
        status = {'returncode': p.returncode}
    except subprocess.TimeoutExpired:
        p.kill()
        p.communicate()
        status = {'returncode': p.returncode, 'local_transport_timeout': True}
with (capture / 'status.json').open('x') as f:
    json.dump(status, f, indent=2)
print(json.dumps(status))
