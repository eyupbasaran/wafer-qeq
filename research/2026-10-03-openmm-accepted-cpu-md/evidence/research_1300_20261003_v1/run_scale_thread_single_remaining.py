"""Complete only still-unlaunched thread-1 cells after the retained parallel rejection."""
import datetime as dt
import json
from pathlib import Path
import subprocess
import sys

HERE = Path(__file__).resolve().parent
assert (dt.datetime(2026,10,3,10,tzinfo=dt.timezone.utc)-dt.datetime.now(dt.timezone.utc)).total_seconds() > 12*195+180
inputs = [HERE/'scale_thread_protocol_v1.json',HERE/'water_support.py',
          HERE.parent/'openmm_reference_repair_20261002_v1/source-pristine/tests/conp_positions.dat']
for k in [4,8]:
    for block in range(3):
        for method in (['baseline','all-zero'] if block % 2 == 0 else ['all-zero','baseline']):
            stage = f'scale-k{k}-t1-b{block}-{method}-v1'
            assert not (HERE/(stage+'-capture')).exists() and not (HERE/(stage+'-launch.py')).exists()
            command = [sys.executable,'-B',str(HERE/'run_stage.py'),stage,str(HERE/'scale_thread_worker.py')]
            for path in inputs:
                command += ['--file',str(path)]
            command += ['--arg',method,'--arg',str(k),'--arg','1','--seconds','120']
            with (HERE/(stage+'-local-run.txt')).open('x') as f:
                r = subprocess.run(command,stdout=f,stderr=subprocess.STDOUT)
            if r.returncode:
                raise SystemExit(f'STOP: {stage} returncode {r.returncode}; no retry')
            s = json.loads((HERE/(stage+'-capture/files/summary.json')).read_text())
            print(json.dumps({'stage':stage,'complete_and_accepted':s['complete_and_accepted'],
                              'sequence_seconds':s['sequence_seconds']}),flush=True)
            if not s['complete_and_accepted']:
                raise SystemExit('Native rejection preserved; stop')
