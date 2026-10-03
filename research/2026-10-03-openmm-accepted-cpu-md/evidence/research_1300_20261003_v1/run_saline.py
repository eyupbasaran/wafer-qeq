"""Single admission, shared preparation and six prospectively ordered salt MD arms."""
import datetime as dt
import json
from pathlib import Path
import subprocess
import sys

HERE = Path(__file__).resolve().parent
spec = json.loads((HERE/'saline_protocol_v1.json').read_text())
admission = json.loads((HERE/'saline_admission_v1.json').read_text())
assert (dt.datetime(2026,10,3,10,tzinfo=dt.timezone.utc)-dt.datetime.now(dt.timezone.utc)).total_seconds() > spec['bounds']['total_admission_seconds']
assert admission['idle_verified'] and admission['remaining_stored_ram_bytes'] >= spec['bounds']['maximum_additional_stored_ram_bytes']
assert dt.datetime.now(dt.timezone.utc).timestamp()-admission['utc_epoch'] < 120

def stage(name,worker,files,args=()):
    cmd = [sys.executable,'-B',str(HERE/'run_stage.py'),name,str(HERE/worker)]
    for f in files:
        cmd += ['--file',str(f)]
    for a in args:
        cmd += ['--arg',str(a)]
    cmd += ['--seconds','480']
    with (HERE/(name+'-local-run.txt')).open('x') as f:
        r = subprocess.run(cmd,stdout=f,stderr=subprocess.STDOUT)
    if r.returncode:
        raise SystemExit(f'STOP: {name} returncode{r.returncode}; preserve and inspect without blind retry')
    return json.loads((HERE/(name+'-capture/files/summary.json')).read_text())

pristine = HERE.parent/'openmm_reference_repair_20261002_v1/source-pristine'
prep_files = [HERE/'saline_protocol_v1.json',HERE/'saline_model.py',HERE/'native_endpoint.py',
    HERE/'full_supercell_md.py',HERE/'water_support.py',pristine/'tests/conp_positions.dat',
    pristine/'tests/conp_bond_indices.dat',pristine/'wrappers/python/openmm/app/data/amber14/spce.xml']
prep = stage('saline-preparation-v1','prepare_saline.py',prep_files)
assert prep['complete_and_native_accepted']
receipt = {'preparation_stage':'saline-preparation-v1','files':prep['files'],
    'system_xml_sha256':prep['system_xml_sha256'],'counts':prep['counts'],
    'prepared_native_rms':prep['after']['native_rms']}
with (HERE/'saline_preparation_receipt_v1.json').open('x') as f:
    json.dump(receipt,f,indent=2)
print(json.dumps({'phase':'shared_preparation_accepted','receipt':receipt}),flush=True)
files = [HERE/'saline_protocol_v1.json',HERE/'native_endpoint.py',HERE/'saline_preparation_receipt_v1.json']
for trial,order in enumerate(spec['order']):
    for method in order:
        name = f'saline-md-b{trial}-{method}-v1'
        result = stage(name,'saline_md.py',files,[method,trial])
        print(json.dumps({'stage':name,'completed_and_endpoint_accepted':result['completed_and_endpoint_accepted'],
            'continuous_1000_step_seconds':result['continuous_1000_step_seconds']}),flush=True)
        if not result['completed_and_endpoint_accepted']:
            raise SystemExit('Registered salt campaign stops on first incomplete/unaccepted arm; evidence retained')
