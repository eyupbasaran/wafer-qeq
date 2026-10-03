import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys

root=Path('/run/qeq-openmm-20261003-v2');here=Path.cwd();build=root/'cpu-action-probe-build-v1/probe'
env=dict(os.environ,OPENMM_PLUGIN_DIR=str(build),QEQ_CPU_THREADS='1',OPENMM_CPU_THREADS='1')
with Path('child-stdout.txt').open('xb') as out,Path('child-stderr.txt').open('xb') as err:
    result=subprocess.run([sys.executable,'-B','timed_case.py',sys.argv[1],sys.argv[2]],env=env,stdout=out,stderr=err,timeout=240)
assert result.returncode==0,Path('child-stderr.txt').read_text()
events=[json.loads(s) for s in Path('child-stderr.txt').read_text().splitlines() if s.startswith('{')]
with Path('events.json').open('x') as f:json.dump({'events':events,'plugin_sha256':hashlib.sha256((build/'libOpenMMCPU.so').read_bytes()).hexdigest()},f,indent=2)
print(json.dumps(events),flush=True)
