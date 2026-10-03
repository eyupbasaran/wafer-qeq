import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys

root=Path('/run/qeq-openmm-20261003-v2');here=Path.cwd();rows=[]
k=int(sys.argv[1]);points=int(sys.argv[2]);variants=sys.argv[3:]
assert k in [1,2,4,8] and 1<=points<=4
for variant in variants:
    assert variant in ['original','fixed','reliable','homogeneous','combined','projected-affine','projected-homogeneous']
    folder=here/variant;folder.mkdir()
    (folder/'conp_positions.dat').symlink_to(here/'conp_positions.dat')
    build=root/('cpu-trace-build-v1' if variant in ['original','fixed'] else 'cpu-projected-build-v1' if variant.startswith('projected-') else 'cpu-reliable-build-v1')
    env=dict(os.environ,OPENMM_PLUGIN_DIR=str(build/variant),QEQ_CPU_THREADS='1',OPENMM_CPU_THREADS='1')
    with (folder/'stdout.txt').open('xb') as out,(folder/'stderr.txt').open('xb') as err:
        result=subprocess.run([sys.executable,'-B',str(here/'timed_case.py'),str(k),str(points)],cwd=folder,env=env,stdout=out,stderr=err,timeout=210)
    traces=[json.loads(s) for s in (folder/'stderr.txt').read_text().splitlines() if s.startswith('{')]
    row={'variant':variant,'cpu_threads':1,'pme_threads':1,'plugin_sha256':hashlib.sha256((build/variant/'libOpenMMCPU.so').read_bytes()).hexdigest(),
         'returncode':result.returncode,'records':json.loads((folder/'summary.json').read_text()) if (folder/'summary.json').exists() else [],'trace':traces}
    rows.append(row);print(json.dumps(row),flush=True)
with (here/'summary.json').open('x') as out:json.dump(rows,out,indent=2)
