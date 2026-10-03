"""Execute each registered independent-cell method once, serially, fail closed."""
import json
from pathlib import Path
import subprocess
import sys

HERE = Path(__file__).resolve().parent
frames = HERE/'independent-cell-frames-v1-capture/files'
inputs = [HERE/'independent_cell_protocol_v1.json', HERE/'water_support.py',
          HERE.parent/'openmm_reference_repair_20261002_v1/source-pristine/tests/conp_positions.dat',
          frames/'frame-source.json', *sorted(frames.glob('independent-frame-*.npz'))]
assert len(list(frames.glob('independent-frame-*.npz'))) == 6
for short, variant in [('pcg','official-pcg'),('cg','official-cg'),
                       ('rescaled','rescaled-projected'),('homogeneous','projected-homogeneous')]:
    stage = 'independent-cell-'+short+'-v1'
    command = [sys.executable,'-B',str(HERE/'run_stage.py'),stage,str(HERE/'replay_independent_cell.py')]
    for path in inputs:
        command += ['--file',str(path)]
    command += ['--arg',variant,'--seconds','420']
    with (HERE/(stage+'-local-run.txt')).open('x') as f:
        result = subprocess.run(command, stdout=f, stderr=subprocess.STDOUT)
    if result.returncode:
        print(json.dumps({'stage':stage,'runner_returncode':result.returncode,
              'action':'STOP; inspect certainty and terminal evidence, never automatically retry'}), flush=True)
        raise SystemExit(result.returncode)
    summary = json.loads((HERE/(stage+'-capture/files/summary.json')).read_text())
    rows = summary['rows']
    print(json.dumps({'stage':stage,'native_accepted':summary['native_accepted_count'],
        'complete':summary['complete_sequence'],
        'ratios':[r.get('native_rms_over_tau') for r in rows],
        'solve_seconds':sum(r['solve_seconds'] for r in rows)}), flush=True)
