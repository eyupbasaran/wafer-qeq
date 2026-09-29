"""Create a fresh repeat controller after local materialization reconciliation."""
from datetime import datetime,timezone
import hashlib
import json
from pathlib import Path
import shlex
import subprocess
import sys

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent))
from deploy import SSH

REMOTE=r'''
import hashlib,json,pathlib,subprocess,sys
root=pathlib.Path('/home/ubuntu/qeq-zero-fill-20260905-v1')
data=sys.stdin.buffer.read()
assert hashlib.sha256(data).hexdigest()==sys.argv[1]
payload=json.loads(data)
for run in ('3-allbuffers','4-vector210','5-baseline'):
    assert not (root/'captures'/run).exists()
    assert not (root/'logs'/('capture-'+run+'.log')).exists()
assert (root/'failure.json').is_file() and not (root/'completed.json').exists()
control=root/'repeat-control-v1';control.mkdir(mode=0o700,exist_ok=False)
for name,text in payload['files'].items():
    assert name in ('run_zero_repeats.py','materialization_reconciliation.json')
    with (control/name).open('x') as f:f.write(text)
with (control/'launcher.log').open('xb') as log:
    p=subprocess.Popen([sys.executable,'-u','-B',str(control/'run_zero_repeats.py')],cwd=root,
                       stdin=subprocess.DEVNULL,stdout=log,stderr=subprocess.STDOUT,
                       start_new_session=True,close_fds=True)
record={'status':'remaining-three-repeat-controller-started','pid':p.pid,'payload_sha256':sys.argv[1]}
with (control/'launch.json').open('x') as f:json.dump(record,f,indent=2)
print(json.dumps(record))
'''


if __name__=='__main__':
    files={'run_zero_repeats.py':(HERE/'run_zero_repeats.py').read_text(),
           'materialization_reconciliation.json':(HERE/'reconciliation-v1/materialization_reconciliation.json').read_text()}
    data=json.dumps({'files':files},sort_keys=True).encode()
    sha=hashlib.sha256(data).hexdigest()
    with (HERE/'repeat-launch-intent-v1.json').open('x') as f:
        json.dump({'created_utc':datetime.now(timezone.utc).isoformat(),'payload_sha256':sha,'automatic_retry':False},f,indent=2)
    try:
        proc=subprocess.run(SSH+['python3 -c '+shlex.quote(REMOTE)+' '+sha],input=data,capture_output=True,timeout=60)
        result={'returncode':proc.returncode,'stdout':proc.stdout.decode(),'stderr':proc.stderr.decode()}
    except Exception as error:
        result={'returncode':None,'error':repr(error),'remote_state':'unknown; inspect read-only before further action'}
    with (HERE/'repeat-launch-v1.json').open('x') as f:json.dump(result,f,indent=2)
    print(json.dumps(result,indent=2))
    raise SystemExit(result['returncode'] if result['returncode'] is not None else 1)
