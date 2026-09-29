"""Create an exclusive detached repeat controller; never rerun a started capture."""
import hashlib
import json
from pathlib import Path
import shlex
import subprocess

from deploy import SSH

HERE=Path(__file__).resolve().parent
REMOTE=r'''
import hashlib,json,pathlib,subprocess,sys
root=pathlib.Path('/home/ubuntu/qeq-profile-20260905-v1')
data=sys.stdin.buffer.read()
assert hashlib.sha256(data).hexdigest()==sys.argv[1]
for run in ('3-on','4-off','5-original'):
    assert not (root/'captures'/run).exists()
    assert not (root/'logs'/('capture-'+run+'.log')).exists()
for run in ('0-original','1-off','2-on'):
    r=json.loads((root/'captures'/run/'result.json').read_text())
    assert r['status']=='validated'
    assert hashlib.sha256((root/'captures'/run/'raw.npz').read_bytes()).hexdigest()==r['raw_sha256']
control=root/'repeat-control-v1';control.mkdir(mode=0o700,exist_ok=False)
script=control/'run_repeats.py'
with script.open('xb') as f:f.write(data)
with (control/'launcher.log').open('xb') as log:
    p=subprocess.Popen([sys.executable,'-u','-B',str(script)],cwd=root,stdin=subprocess.DEVNULL,
                       stdout=log,stderr=subprocess.STDOUT,start_new_session=True,close_fds=True)
record={'status':'detached-repeat-controller-started','pid':p.pid,'script_sha256':sys.argv[1],
        'runs':['3-on','4-off','5-original'],'control':str(control)}
with (control/'launch.json').open('x') as f:json.dump(record,f,indent=2)
print(json.dumps(record))
'''


if __name__=='__main__':
    source=(HERE/'run_repeats.py').read_bytes()
    command='python3 -c '+shlex.quote(REMOTE)+' '+hashlib.sha256(source).hexdigest()
    p=subprocess.run(SSH+[command],input=source,capture_output=True,timeout=45)
    record={'returncode':p.returncode,'stdout':p.stdout.decode(),'stderr':p.stderr.decode()}
    with (HERE/'repeat-launch-v1.json').open('x') as f:json.dump(record,f,indent=2)
    print(json.dumps(record,indent=2))
    raise SystemExit(p.returncode)
