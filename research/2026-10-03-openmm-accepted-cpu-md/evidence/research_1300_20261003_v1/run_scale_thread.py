"""Once-only serial admitted campaign; uncertain transport stops all launches."""
import datetime as dt
import json
from pathlib import Path
import subprocess
import sys

HERE = Path(__file__).resolve().parent
spec = json.loads((HERE/'scale_thread_protocol_v1.json').read_text())
deadline = dt.datetime.fromisoformat(spec['bounds']['deadline_utc'].replace('Z','+00:00'))
assert (deadline-dt.datetime.now(dt.timezone.utc)).total_seconds() > spec['bounds']['all_stages_worst_bound_seconds']+180
inputs = [HERE/'scale_thread_protocol_v1.json',HERE/'water_support.py',
          HERE.parent/'openmm_reference_repair_20261002_v1/source-pristine/tests/conp_positions.dat']
for k in [2,4,8]:
    for threads in [1,4]:
        for block in range(3):
            methods = ['baseline','all-zero'] if block % 2 == 0 else ['all-zero','baseline']
            for method in methods:
                stage = f'scale-k{k}-t{threads}-b{block}-{method}-v1'
                command = [sys.executable,'-B',str(HERE/'run_stage.py'),stage,str(HERE/'scale_thread_worker.py')]
                for file in inputs:
                    command += ['--file',str(file)]
                command += ['--arg',method,'--arg',str(k),'--arg',str(threads),'--seconds','120']
                with (HERE/(stage+'-local-run.txt')).open('x') as f:
                    r = subprocess.run(command,stdout=f,stderr=subprocess.STDOUT)
                if r.returncode:
                    print(json.dumps({'stage':stage,'runner_returncode':r.returncode,'action':'STOP; no retry'}),flush=True)
                    raise SystemExit(r.returncode)
                summary = json.loads((HERE/(stage+'-capture/files/summary.json')).read_text())
                print(json.dumps({'stage':stage,'complete_and_accepted':summary['complete_and_accepted'],
                                  'sequence_seconds':summary['sequence_seconds']}),flush=True)
                if not summary['complete_and_accepted']:
                    raise SystemExit('Unaccepted outcome preserved; inspect before further science')
