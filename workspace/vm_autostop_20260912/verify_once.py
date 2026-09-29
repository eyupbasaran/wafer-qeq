"""Harmless installed-guard lifecycle smoke test; never confirms Stop or powers off."""
import hashlib
import json
from pathlib import Path
import subprocess

HERE=Path(__file__).resolve().parent
SSH=['C:/Windows/System32/OpenSSH/ssh.exe','-i','C:/Users/eyupa/Desktop/crbrs.pem',
     '-o','BatchMode=yes','-o','StrictHostKeyChecking=yes','-o','ConnectionAttempts=1',
     '-o','ConnectTimeout=10','ubuntu@13.48.56.68','/usr/bin/python3 -']
START=r'''
import json,subprocess
g=['sudo','-n','/usr/bin/python3','/opt/waferqeq-vm-guard/v1/guard.py']
s=json.loads(subprocess.check_output(g+['status']))
assert s['shutdown_setting_verified'] is False and not s['state']['requested']
subprocess.run(['/usr/local/bin/qeq-guard-run','--job','guard-install-smoke-20260912','--','/usr/bin/true'],check=True)
s=json.loads(subprocess.check_output(g+['status']))
assert s['state']['jobs']['guard-install-smoke-20260912']['phase']=='awaiting_results'
assert s['state']['requested'] is False
print(json.dumps(dict(status='PASS_FOREGROUND_JOB_REQUIRES_RESULT_RECEIPT',state=s)),flush=True)
'''
END=r'''
import json,subprocess
g=['sudo','-n','/usr/bin/python3','/opt/waferqeq-vm-guard/v1/guard.py']
s=json.loads(subprocess.check_output(g+['status']))
assert s['shutdown_setting_verified'] is False
s=json.loads(subprocess.check_output(g+['received','guard-install-smoke-20260912','--receipt',receipt]))
assert s['state']['phase']=='blocked' and 'STOP_SETTING_UNVERIFIED' in s['state']['reason']
assert s['state']['deadline_uptime'] is None and s['would_request_poweroff'] is False
dry=json.loads(subprocess.check_output(g+['--dry-run','tick']))
assert dry['would_request_poweroff'] is False
cancel=json.loads(subprocess.check_output(g+['cancel']))
assert not cancel['state']['requested'] and cancel['state']['deadline_uptime'] is None
status=json.loads(subprocess.check_output(g+['status']))
assert status['state']['phase']=='idle' and status['state']['reason']=='cancelled'
assert status['state']['jobs']['guard-install-smoke-20260912']['receipt_sha256']==receipt
enabled=subprocess.check_output(['systemctl','is-enabled','waferqeq-vm-guard.timer'],text=True).strip()
active=subprocess.check_output(['systemctl','is-active','waferqeq-vm-guard.timer'],text=True).strip()
assert enabled=='enabled' and active=='active'
print(json.dumps(dict(status='PASS_INSTALLED_GUARD_SAFE_LIFECYCLE',guard=status,
  timer_enabled=enabled,timer_active=active,receipt_sha256=receipt,poweroff_requests=0)),flush=True)
'''


def main():
    capture=HERE/'verification-v1';capture.mkdir(exist_ok=False)
    outputs=[]
    for stage in ['job','acknowledgement']:
        code=START if stage=='job' else 'receipt='+repr(receipt)+'\n'+END
        run=subprocess.run(SSH,input=code.encode(),capture_output=True,timeout=45)
        for suffix,raw in [('stdout',run.stdout),('stderr',run.stderr)]:
            with (capture/(stage+'.'+suffix+'.txt')).open('xb') as f:f.write(raw)
        outputs.append(dict(stage=stage,returncode=run.returncode))
        if run.returncode:
            with (capture/'result.json').open('x') as f:json.dump(dict(passed=False,stages=outputs),f,indent=2)
            print(run.stderr.decode(errors='replace'));return 2
        if stage=='job':receipt=hashlib.sha256(run.stdout).hexdigest()
    result=dict(passed=True,stages=outputs,retrieved_job_capture_sha256=receipt,poweroff_requests=0,
                final_state='timer active; cancelled; Stop behavior still unverified')
    with (capture/'result.json').open('x') as f:json.dump(result,f,indent=2)
    print(json.dumps(result,indent=2));return 0


if __name__=='__main__':raise SystemExit(main())
