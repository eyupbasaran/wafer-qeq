"""Once-only sequential extra-regime campaign, after fresh idle admission."""
import datetime as dt
import json
from pathlib import Path
import subprocess
import sys

HERE=Path(__file__).resolve().parent
spec=json.loads((HERE/'uniform_metal_protocol_v1.json').read_text())
admission=json.loads((HERE/'uniform_metal_admission_v1.json').read_text())
assert (dt.datetime(2026,10,3,10,tzinfo=dt.timezone.utc)-dt.datetime.now(dt.timezone.utc)).total_seconds()>spec['bounds']['total_admission_seconds']
assert admission['idle_verified'] and admission['remaining_stored_ram_bytes']>=spec['bounds']['maximum_additional_stored_ram_bytes']
assert dt.datetime.now(dt.timezone.utc).timestamp()-admission['utc_epoch']<120

def stage(name,worker,files,args=()):
    cmd=[sys.executable,'-B',str(HERE/'run_stage.py'),name,str(HERE/worker)]
    for f in files:
        cmd+=['--file',str(HERE/f)]
    for a in args:
        cmd+=['--arg',str(a)]
    cmd+=['--seconds','480']
    with (HERE/(name+'-local-run.txt')).open('x') as f:
        result=subprocess.run(cmd,stdout=f,stderr=subprocess.STDOUT)
    if result.returncode:
        raise SystemExit(f'STOP: {name} exit{result.returncode}; retain evidence, no blind retry')
    return json.loads((HERE/(name+'-capture/files/summary.json')).read_text())

prep=stage('uniform-metal-preparation-v1','prepare_uniform_metal.py',
           ['uniform_metal_protocol_v1.json','native_endpoint.py','saline_preparation_receipt_v1.json'])
assert prep['complete_and_native_accepted']
receipt={'preparation_stage':'uniform-metal-preparation-v1','files':prep['files'],
         'system_xml_sha256':prep['system_xml_sha256'],'counts':prep['counts'],'prepared_native_rms':prep['after']['native_rms']}
with (HERE/'uniform_metal_preparation_receipt_v1.json').open('x') as f:
    json.dump(receipt,f,indent=2)
print(json.dumps({'phase':'shared_uniform_preparation_accepted','receipt':receipt}),flush=True)
files=['uniform_metal_protocol_v1.json','native_endpoint.py','uniform_metal_preparation_receipt_v1.json','saline_md.py']
for trial,order in enumerate(spec['order']):
    for method in order:
        name=f'uniform-metal-md-b{trial}-{method}-v1'
        result=stage(name,'uniform_metal_md.py',files,[method,trial])
        print(json.dumps({'stage':name,'completed_and_endpoint_accepted':result['completed_and_endpoint_accepted'],
                          'continuous_1000_step_seconds':result['continuous_1000_step_seconds']}),flush=True)
        if not result['completed_and_endpoint_accepted']:
            raise SystemExit('STOP on first incomplete/unaccepted new-regime arm; do not substitute another seed')
