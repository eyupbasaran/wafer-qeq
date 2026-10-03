"""Run each predeclared stronger control once; no outcome-dependent retries."""
import datetime as dt
import json
from pathlib import Path
import subprocess
import sys

HERE = Path(__file__).resolve().parent
spec = json.loads((HERE/'tight_control_protocol_v1.json').read_text())
admission = json.loads((HERE/'tight_control_admission_v1.json').read_text())
assert (dt.datetime(2026,10,3,10,tzinfo=dt.timezone.utc)-dt.datetime.now(dt.timezone.utc)).total_seconds()>spec['bounds']['total_admission_seconds']
assert admission['idle_verified'] and admission['remaining_stored_ram_bytes']>=spec['bounds']['maximum_additional_stored_ram_bytes']
assert dt.datetime.now(dt.timezone.utc).timestamp()-admission['utc_epoch']<120
for cfg in spec['controls']:
    name = 'tight-control-'+cfg['name']+'-v1'
    cmd = [sys.executable,'-B',str(HERE/'run_stage.py'),name,str(HERE/'tight_control.py'),
           '--file',str(HERE/'tight_control_protocol_v1.json'),'--arg',cfg['name'],'--seconds','180']
    with (HERE/(name+'-local-run.txt')).open('x') as f:
        r = subprocess.run(cmd,stdout=f,stderr=subprocess.STDOUT)
    capture = HERE/(name+'-capture')
    assert (capture/'retrieval.json').is_file(),'No completed retrieval; uncertain operation. Stop, do not retry.'
    terminal = json.loads((capture/'stdout.txt').read_text())
    assert terminal['reason'] in ['completed','wall_bound'],terminal['reason']
    path = capture/'files/summary.json'
    summary = json.loads(path.read_text()) if path.is_file() else None
    print(json.dumps({'stage':name,'returncode':terminal['returncode'],'reason':terminal['reason'],
        'all_returned_and_accepted':summary['all_returned_and_accepted'] if summary else False,
        'seconds':summary.get('sum_solve_plus_acceptance_seconds') if summary else None}),flush=True)
