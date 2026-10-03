"""Fresh registered no-trace MD campaign with corrected observer dependency."""
import datetime as dt
import json
from pathlib import Path
import subprocess
import sys

HERE = Path(__file__).resolve().parent
spec = json.loads((HERE/'production_md_protocol_v1.json').read_text())
assert (dt.datetime(2026,10,3,10,tzinfo=dt.timezone.utc)-dt.datetime.now(dt.timezone.utc)).total_seconds() > 6*555+180
files = [HERE/'production_md_protocol_v1.json',HERE/'production_md_protocol_v2.json',HERE/'production_md_worker.py',
         HERE/'full_supercell_md.py',HERE/'water_support.py',
         HERE.parent/'openmm_reference_repair_20261002_v1/source-pristine/tests/conp_positions.dat',
         HERE.parent/'openmm_reference_repair_20261002_v1/source-pristine/tests/conp_bond_indices.dat']
for trial,order in enumerate(spec['order']):
    for method in order:
        stage = f'production-md-b{trial}-{method}-v2'
        command = [sys.executable,'-B',str(HERE/'run_stage.py'),stage,str(HERE/'production_md_worker_v2.py')]
        for file in files:
            command += ['--file',str(file)]
        command += ['--arg',method,'--arg',str(trial),'--seconds','480']
        with (HERE/(stage+'-local-run.txt')).open('x') as f:
            r = subprocess.run(command,stdout=f,stderr=subprocess.STDOUT)
        if r.returncode:
            raise SystemExit(f'STOP: {stage} returncode{r.returncode}; inspect without retry')
        s = json.loads((HERE/(stage+'-capture/files/summary.json')).read_text())
        print(json.dumps({'stage':stage,'completed_and_endpoint_accepted':s['completed_and_endpoint_accepted'],
            'continuous_48_step_seconds':s['continuous_48_step_seconds']}),flush=True)
        if not s['completed_and_endpoint_accepted']:
            raise SystemExit('Incomplete/unaccepted continuousMD retained; campaign stops')
