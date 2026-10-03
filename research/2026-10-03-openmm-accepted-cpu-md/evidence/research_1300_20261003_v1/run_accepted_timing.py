"""Root-owned bounded sequential campaign; stops on uncertain collection."""
import datetime as dt
import json
from pathlib import Path
import subprocess
import sys

HERE = Path(__file__).resolve().parent
protocol = json.loads((HERE/'accepted_timing_protocol_v1.json').read_text())
deadline = dt.datetime(2026,10,3,10,tzinfo=dt.timezone.utc)
started = dt.datetime.now(dt.timezone.utc)
remaining_bound = 9*(300+75)+180
assert (deadline-started).total_seconds() > remaining_bound
label = {'projected-affine':'affine','projected-homogeneous':'homogeneous','rescaled-projected':'rescaled'}
for block, order in enumerate(protocol['blocks']):
    for variant in order:
        stage = f'accepted-timing-b{block}-{label[variant]}-v1'
        cmd = [sys.executable, '-B', str(HERE/'run_stage.py'), stage, str(HERE/'accepted_timing.py'),
            '--file', str(HERE/'accepted_timing_protocol_v1.json'), '--file', str(HERE/'water_support.py'),
            '--file', str(HERE.parent/'openmm_reference_repair_20261002_v1/source-pristine/tests/conp_positions.dat')]
        for step in [0,100,250,500,750,1000]:
            cmd += ['--file', str(HERE/f'water-trajectory-v1-capture/files/frame-{step:04d}.npz')]
        cmd += ['--arg', variant, '--seconds', '300']
        print(json.dumps({'launching':stage,'utc':dt.datetime.now(dt.timezone.utc).isoformat()}), flush=True)
        log = HERE/(stage+'-local-run.txt')
        with log.open('xb') as f:
            r = subprocess.run(cmd, stdout=f, stderr=subprocess.STDOUT, timeout=400)
        assert r.returncode == 0, f'{stage} failed or uncertain; inspect {log}; do not automatically retry'
        result = json.loads((HERE/(stage+'-capture')/'files/summary.json').read_text())
        print(json.dumps({'stage':stage,'complete_and_accepted':result['complete_and_accepted'],
                         'solve_sequence_seconds':result['solve_sequence_seconds']}), flush=True)
        # Unaccepted solutions are retained; the registered remaining controls still run.
print(json.dumps({'completed':True,'utc':dt.datetime.now(dt.timezone.utc).isoformat()}), flush=True)
