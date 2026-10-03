import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys

root=Path('/run/qeq-openmm-20261003-v2');here=Path.cwd();rows=[]
for traced in [False,True]:
    for variant in ['original','fixed']:
        name=('trace-' if traced else 'plain-')+variant
        folder=here/name;folder.mkdir()
        build=root/('cpu-trace-build-v1' if traced else 'cpu-build-v2')
        env=dict(os.environ,OPENMM_PLUGIN_DIR=str(build/variant),QEQ_PLUGIN_PROVENANCE='matched source build '+name)
        with (folder/'stdout.txt').open('xb') as out,(folder/'stderr.txt').open('xb') as err:
            run=subprocess.run([sys.executable,'-B',str(here/'cpu_zero.py')],cwd=folder,env=env,stdout=out,stderr=err,timeout=90)
        assert run.returncode==0,(name,(folder/'stderr.txt').read_text())
        result=json.loads((folder/'result.json').read_text())
        trace=[json.loads(s) for s in (folder/'stderr.txt').read_text().splitlines() if s.startswith('{"native_trace"')]
        row={'variant':name,'plugin_sha256':hashlib.sha256((build/variant/'libOpenMMCPU.so').read_bytes()).hexdigest(),
             'all_zero':all(q==0 for q in result['charges_e']),'charge_words_sha256':result['charge_words_sha256'],
             'exact_zero_witness':result['finding'],'native_trace':trace}
        rows.append(row);print(json.dumps(row),flush=True)
with (here/'summary.json').open('x') as f:json.dump(rows,f,indent=2)
