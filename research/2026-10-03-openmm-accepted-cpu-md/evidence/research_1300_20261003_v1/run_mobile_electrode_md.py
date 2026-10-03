"""One cold baseline/optimized actual moving-electrode MD pair, no retries."""
import datetime as dt
import json
from pathlib import Path
import subprocess
import sys

HERE = Path(__file__).resolve().parent
assert (dt.datetime(2026,10,3,10,tzinfo=dt.timezone.utc)-dt.datetime.now(dt.timezone.utc)).total_seconds() > 2*555+180
files = [HERE/'mobile_electrode_md_protocol_v1.json',HERE/'full_supercell_md.py',HERE/'water_support.py',
         HERE.parent/'openmm_reference_repair_20261002_v1/source-pristine/tests/conp_positions.dat',
         HERE.parent/'openmm_reference_repair_20261002_v1/source-pristine/tests/conp_bond_indices.dat']
for method in ['baseline','all-zero']:
    stage = f'mobile-md-{method}-v1'
    command = [sys.executable,'-B',str(HERE/'run_stage.py'),stage,str(HERE/'mobile_electrode_md.py')]
    for file in files:
        command += ['--file',str(file)]
    command += ['--arg',method,'--seconds','480']
    with (HERE/(stage+'-local-run.txt')).open('x') as f:
        r = subprocess.run(command,stdout=f,stderr=subprocess.STDOUT)
    if r.returncode:
        raise SystemExit(f'STOP: {stage} returncode {r.returncode}; inspect without retry')
    s = json.loads((HERE/(stage+'-capture/files/summary.json')).read_text())
    print(json.dumps({'stage':stage,'completed_48_md_steps_and_native_accepted':s['completed_48_md_steps_and_native_accepted'],
        'sum_48_step_brackets_seconds':s['sum_48_step_brackets_seconds'],
        'max_electrode_displacement_nm':max(row.get('max_electrode_displacement_nm',0) for row in s['rows'])}),flush=True)
    if not s['completed_48_md_steps_and_native_accepted']:
        raise SystemExit('Incomplete/unaccepted mobileMD retained; no speedup claim')
