"""Install only new named guard paths. Exactly one SSH invocation, no retry."""
import base64
import hashlib
import json
from pathlib import Path
import subprocess
import time

HERE = Path(__file__).resolve().parent
NAMES = ['guard.py', 'run_job.py', 'waferqeq-vm-guard.service', 'waferqeq-vm-guard.timer']

REMOTE = r'''
import base64, hashlib, json, os, pathlib, subprocess, sys
P=pathlib.Path
assert os.geteuid()==0
instance=P('/sys/devices/virtual/dmi/id/board_asset_tag').read_text().strip()
assert instance=='i-05427334d0e0bf830', 'Wrong instance'
root=P('/opt/waferqeq-vm-guard')
state=P('/var/lib/waferqeq-vm-guard')
links={P('/usr/local/bin/qeq-vm-guard'):'guard.py',P('/usr/local/bin/qeq-guard-run'):'run_job.py'}
units=[P('/etc/systemd/system')/name for name in ('waferqeq-vm-guard.service','waferqeq-vm-guard.timer')]
for path in [root,state,*links,*units]:
    assert not path.exists() and not path.is_symlink(), 'No overwrite: '+str(path)
data={name:base64.b64decode(spec['base64'],validate=True) for name,spec in payload.items()}
assert set(data)=={'guard.py','run_job.py','waferqeq-vm-guard.service','waferqeq-vm-guard.timer'}
for name,blob in data.items():
    assert hashlib.sha256(blob).hexdigest()==payload[name]['sha256']
    if name.endswith('.py'): compile(blob,name,'exec')
def write(path,blob,mode):
    fd=os.open(path,os.O_WRONLY|os.O_CREAT|os.O_EXCL,mode)
    with os.fdopen(fd,'wb') as f: f.write(blob);f.flush();os.fsync(f.fileno())
root.mkdir(mode=0o755); (root/'v1').mkdir(mode=0o755); state.mkdir(mode=0o700)
for name,blob in data.items():
    target=root/'v1'/name if name.endswith('.py') else P('/etc/systemd/system')/name
    write(target,blob,0o755 if name.endswith('.py') else 0o644)
config=dict(schema=1,instance_id=instance,shutdown_behavior='unverified',verified_evidence=None,
            delay_seconds=1800,note='No automatic poweroff until real Stop behavior is confirmed.')
write(state/'config.json',(json.dumps(config,indent=2)+'\n').encode(),0o600)
for path,name in links.items(): path.symlink_to(root/'v1'/name)
def run(args):
    value=subprocess.run(args,check=True,capture_output=True,text=True,timeout=30)
    if value.stdout: print(value.stdout,flush=True)
    if value.stderr: print(value.stderr,file=sys.stderr,flush=True)
run(['/usr/bin/systemd-analyze','verify',*[str(p) for p in units]])
run(['/usr/bin/systemctl','daemon-reload'])
# Initial state is unarmed; safety policy is explicitly unverified.
run(['/usr/bin/python3',str(root/'v1/guard.py'),'status'])
run(['/usr/bin/python3',str(root/'v1/guard.py'),'--dry-run','tick'])
run(['/usr/bin/systemctl','enable','--now','waferqeq-vm-guard.timer'])
run(['/usr/bin/systemctl','start','waferqeq-vm-guard.service'])
run(['/usr/bin/systemctl','is-enabled','waferqeq-vm-guard.timer'])
run(['/usr/bin/systemctl','is-active','waferqeq-vm-guard.timer'])
run(['/usr/bin/systemctl','show','waferqeq-vm-guard.service','--property=Result','--property=ExecMainStatus'])
run(['/usr/bin/python3',str(root/'v1/guard.py'),'status'])
print(json.dumps(dict(status='INSTALLED_TIMER_ACTIVE_POWEROFF_BLOCKED_UNVERIFIED',
  instance_id=instance,files={name:hashlib.sha256(blob).hexdigest() for name,blob in data.items()},
  poweroff_requested=False,config=config)),flush=True)
'''


def main():
    capture = HERE / 'install-v1'
    capture.mkdir(exist_ok=False)
    payload = {}
    for name in NAMES:
        raw = (HERE/name).read_bytes()
        payload[name] = dict(bytes=len(raw), sha256=hashlib.sha256(raw).hexdigest(),
                             base64=base64.b64encode(raw).decode('ascii'))
    code = 'payload=' + repr(payload) + '\n' + REMOTE
    command = ['C:/Windows/System32/OpenSSH/ssh.exe','-i','C:/Users/eyupa/Desktop/crbrs.pem',
               '-o','BatchMode=yes','-o','StrictHostKeyChecking=yes','-o','ConnectionAttempts=1',
               '-o','ConnectTimeout=10','-o','ServerAliveInterval=15','-o','ServerAliveCountMax=2',
               'ubuntu@13.48.56.68','sudo -n /usr/bin/python3 -']
    intent = dict(action='Install inactive-by-policy VM autostop guard',command=command,
                  files={name:{k:v for k,v in spec.items() if k!='base64'} for name,spec in payload.items()},
                  automatic_retry=False,poweroff_authorized_by_this_installer=False)
    (capture/'intent.json').write_text(json.dumps(intent,indent=2),encoding='utf8')
    start = time.monotonic()
    result = dict(processes=1,known_terminated=False)
    with (capture/'stdout.txt').open('xb') as out,(capture/'stderr.txt').open('xb') as err:
        child=subprocess.Popen(command,stdin=subprocess.PIPE,stdout=out,stderr=err)
        try:
            child.communicate(code.encode('utf8'),timeout=90)
            result.update(returncode=child.returncode,known_terminated=True)
        except subprocess.TimeoutExpired:
            child.kill();child.wait(timeout=5)
            result.update(returncode=child.returncode,known_terminated=True,error='SSH timed out; remote state unknown; no retry')
    result['wall_seconds']=time.monotonic()-start
    result['passed']=result.get('returncode')==0 and 'error' not in result
    with (capture/'result.json').open('x') as f:json.dump(result,f,indent=2)
    print(json.dumps(result,indent=2))
    return 0 if result['passed'] else 2


if __name__=='__main__':raise SystemExit(main())
