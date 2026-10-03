import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys

root=Path('/run/qeq-openmm-20261003-v2');here=Path.cwd();rows=[]
k=int(sys.argv[1]);assert k in [1,8]
for variant in ['original','fixed']:
    folder=here/variant;folder.mkdir()
    # Shared fixture paths are resolved relative to cwd by the support module.
    (folder/'conp_positions.dat').symlink_to(here/'conp_positions.dat')
    build=root/'cpu-trace-build-v1'
    env=dict(os.environ,OPENMM_PLUGIN_DIR=str(build/variant),QEQ_CPU_THREADS='1')
    with (folder/'stdout.txt').open('xb') as out,(folder/'stderr.txt').open('xb') as err:
        result=subprocess.run([sys.executable,'-B',str(here/'water_causal_case.py'),str(k)],cwd=folder,env=env,stdout=out,stderr=err,timeout=200)
    assert result.returncode==0,(variant,(folder/'stderr.txt').read_text())
    records=json.loads((folder/'summary.json').read_text())
    trace=[json.loads(s) for s in (folder/'stderr.txt').read_text().splitlines() if s.startswith('{"native_trace"')]
    assert len(trace)==len(records)==4
    for record,event in zip(records,trace):
        assert event['charge_words_preserved'] and abs(event['rms']-record['native_rms'])<1e-12
    row={'variant':variant,'cpu_threads':1,'plugin_sha256':hashlib.sha256((build/variant/'libOpenMMCPU.so').read_bytes()).hexdigest(),
         'records':records,'native_trace':trace}
    rows.append(row);print(json.dumps(row),flush=True)
with (here/'summary.json').open('x') as out:json.dump(rows,out,indent=2)
