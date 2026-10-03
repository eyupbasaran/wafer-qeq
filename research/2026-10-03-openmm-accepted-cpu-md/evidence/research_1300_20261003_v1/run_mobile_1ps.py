"""Once-only longer-horizon campaign; launch only after explicit idle admission."""
import datetime as dt
import json
from pathlib import Path
import subprocess
import sys

HERE = Path(__file__).resolve().parent
spec = json.loads((HERE/'mobile_1ps_protocol_v1.json').read_text())
assert (dt.datetime(2026,10,3,10,tzinfo=dt.timezone.utc)-dt.datetime.now(dt.timezone.utc)).total_seconds() > spec['bounds']['campaign_admission_seconds']
admission = json.loads((HERE/'mobile_1ps_admission_v1.json').read_text())
assert admission['idle_verified'] and admission['remaining_stored_ram_bytes'] >= spec['bounds']['maximum_additional_stored_ram_bytes']
assert dt.datetime.now(dt.timezone.utc).timestamp()-admission['utc_epoch'] < 120
files = [HERE/'mobile_1ps_protocol_v1.json',HERE/'production_md_protocol_v2.json',HERE/'production_md_worker.py',
         HERE/'production_md_worker_v2.py',HERE/'full_supercell_md.py',HERE/'water_support.py',
         HERE.parent/'openmm_reference_repair_20261002_v1/source-pristine/tests/conp_positions.dat',
         HERE.parent/'openmm_reference_repair_20261002_v1/source-pristine/tests/conp_bond_indices.dat']
for trial,order in enumerate(spec['order']):
    for method in order:
        stage = f'mobile-1ps-b{trial}-{method}-v1'
        command = [sys.executable,'-B',str(HERE/'run_stage.py'),stage,str(HERE/'mobile_1ps_worker.py')]
        for file in files:
            command += ['--file',str(file)]
        command += ['--arg',method,'--arg',str(trial),'--seconds','480']
        with (HERE/(stage+'-local-run.txt')).open('x') as f:
            r = subprocess.run(command,stdout=f,stderr=subprocess.STDOUT)
        if r.returncode:
            raise SystemExit(f'STOP: {stage} returncode{r.returncode}; inspect without retry')
        result = json.loads((HERE/(stage+'-capture/files/summary.json')).read_text())
        print(json.dumps({'stage':stage,'completed_and_endpoint_accepted':result['completed_and_endpoint_accepted'],
            'continuous_1000_step_seconds':result['continuous_1000_step_seconds']}),flush=True)
        if not result['completed_and_endpoint_accepted']:
            raise SystemExit('Incomplete/unaccepted1ps MD retained; campaign stops')
