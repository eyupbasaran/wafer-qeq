"""Registered rotated-order timing blocks after complete native qualification."""
import json
from pathlib import Path
import subprocess
import sys

HERE = Path(__file__).resolve().parent
for method in ['baseline','direct-zero','all-zero']:
    qualified = json.loads((HERE/('zero-work-'+method+'-qualification-v1-capture/files/summary.json')).read_text())
    assert qualified['complete_and_accepted']
inputs = [HERE/'zero_work_protocol_v1.json',HERE/'water_support.py',
          HERE.parent/'openmm_reference_repair_20261002_v1/source-pristine/tests/conp_positions.dat',
          *sorted((HERE/'water-trajectory-v1-capture/files').glob('frame-*.npz'))]
blocks = [['baseline','direct-zero','all-zero'],
          ['all-zero','baseline','direct-zero'],
          ['direct-zero','all-zero','baseline']]
for block, methods in enumerate(blocks):
    for variant in methods:
        stage = f'zero-work-b{block}-{variant}-v1'
        command = [sys.executable,'-B',str(HERE/'run_stage.py'),stage,str(HERE/'zero_work_timing.py')]
        for path in inputs:
            command += ['--file',str(path)]
        command += ['--arg',variant,'--seconds','300']
        with (HERE/(stage+'-local-run.txt')).open('x') as f:
            r = subprocess.run(command, stdout=f, stderr=subprocess.STDOUT)
        if r.returncode:
            print(json.dumps({'stage':stage,'runner_returncode':r.returncode,
                'action':'STOP, inspect outcome; no retry'}), flush=True)
            raise SystemExit(r.returncode)
        summary = json.loads((HERE/(stage+'-capture/files/summary.json')).read_text())
        print(json.dumps({'stage':stage,'complete_and_accepted':summary['complete_and_accepted'],
            'solve_sequence_seconds':summary['solve_sequence_seconds']}), flush=True)
        if not summary['complete_and_accepted']:
            raise SystemExit('Unaccepted result; preserve and stop campaign')
