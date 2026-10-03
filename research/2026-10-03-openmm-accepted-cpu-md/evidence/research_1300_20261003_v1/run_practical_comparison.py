"""Once-only balanced accepted-solution timing, no parameter search."""
import datetime as dt
import json
from pathlib import Path
import subprocess
import sys

HERE=Path(__file__).resolve().parent
spec=json.loads((HERE/'practical_comparison_protocol_v1.json').read_text())
admission=json.loads((HERE/'practical_comparison_admission_v1.json').read_text())
assert (dt.datetime(2026,10,3,10,tzinfo=dt.timezone.utc)-dt.datetime.now(dt.timezone.utc)).total_seconds()>spec['bounds']['total_admission_seconds']
assert admission['idle_verified'] and admission['remaining_stored_ram_bytes']>=spec['bounds']['maximum_additional_stored_ram_bytes']
assert dt.datetime.now(dt.timezone.utc).timestamp()-admission['utc_epoch']<120
for block,order in enumerate(spec['order']):
    for config in order:
        name=f'practical-comparison-b{block}-{config}-v1'
        cmd=[sys.executable,'-B',str(HERE/'run_stage.py'),name,str(HERE/'practical_comparison_worker.py'),
             '--file',str(HERE/'tight_control.py'),'--file',str(HERE/'practical_comparison_protocol_v1.json'),
             '--arg',config,'--arg',str(block),'--seconds','180']
        with (HERE/(name+'-local-run.txt')).open('x') as f:
            result=subprocess.run(cmd,stdout=f,stderr=subprocess.STDOUT)
        if result.returncode:
            raise SystemExit(f'STOP: {name} exit{result.returncode}; preserve terminal/partial evidence, no blind retry')
        summary=json.loads((HERE/(name+'-capture/files/summary.json')).read_text())
        print(json.dumps({'stage':name,'accepted':summary['all_returned_and_accepted'],
                          'solve_seconds':summary.get('sum_solve_seconds'),
                          'solve_plus_acceptance_seconds':summary.get('sum_solve_plus_acceptance_seconds')}),flush=True)
        if not summary['all_returned_and_accepted']:
            raise SystemExit('STOP on first failed external acceptance; do not report a complete paired comparison')
