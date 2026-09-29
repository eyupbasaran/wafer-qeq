"""Record the user's inspected Stop setting, keeping autostop disarmed."""
import hashlib
import json
from pathlib import Path
import subprocess

HERE = Path(__file__).resolve().parent
REMOTE = r'''
import hashlib,json,subprocess
from pathlib import Path
assert Path('/sys/devices/virtual/dmi/id/board_asset_tag').read_text().strip() == 'i-05427334d0e0bf830'
p=Path('/opt/waferqeq-vm-guard/v1/guard.py')
assert hashlib.sha256(p.read_bytes()).hexdigest() == 'bff325b489fb89b08be88da4b1449e1fc4e8952556f77cfa5fcff39e49d7dc83'
g=['sudo','-n','/usr/bin/python3',str(p)]
before=json.loads(subprocess.check_output(g+['status'],timeout=20))
assert before['state']['phase'] != 'poweroff_requested'
evidence='On 2026-09-12 the user explicitly reported that the AWS shutdown behavior dialog says Stop and approved that behavior. User requested continued experiments and no shutdown now. This records user attestation, not an AWS API query.'
confirmed=json.loads(subprocess.check_output(g+['confirm-stop','--instance-id','i-05427334d0e0bf830','--evidence',evidence],timeout=20))
assert confirmed['shutdown_setting_verified'] is True
assert confirmed['state']['phase']=='idle' and confirmed['state']['requested'] is False
assert confirmed['state']['deadline_uptime'] is None and confirmed['would_request_poweroff'] is False
dry=json.loads(subprocess.check_output(g+['--dry-run','tick'],timeout=20))
assert dry['state']['requested'] is False and dry['would_request_poweroff'] is False
enabled=subprocess.check_output(['systemctl','is-enabled','waferqeq-vm-guard.timer'],text=True,timeout=10).strip()
active=subprocess.check_output(['systemctl','is-active','waferqeq-vm-guard.timer'],text=True,timeout=10).strip()
assert enabled=='enabled' and active=='active'
print(json.dumps(dict(status='PASS_STOP_ATTESTATION_RECORDED_AUTOSTOP_DISARMED',before=before,confirmed=confirmed,dry_run=dry,timer_enabled=enabled,timer_active=active,immediate_shutdown_requested=False)),flush=True)
'''


def main():
    out=HERE/'stop-confirmation-v1'
    out.mkdir(exist_ok=False)
    with (out/'remote.py').open('x',encoding='utf8') as f:f.write(REMOTE)
    with (out/'intent.json').open('x',encoding='utf8') as f:
        json.dump(dict(host='ubuntu@13.48.56.68',remote_sha256=hashlib.sha256(REMOTE.encode()).hexdigest(),operation='record observed Stop; leave disarmed',ssh_attempts=1),f,indent=2)
    cmd=['C:/Windows/System32/OpenSSH/ssh.exe','-i','C:/Users/eyupa/Desktop/crbrs.pem','-o','BatchMode=yes','-o','StrictHostKeyChecking=yes','-o','ConnectionAttempts=1','-o','ConnectTimeout=10','ubuntu@13.48.56.68','/usr/bin/python3 -']
    try:
        p=subprocess.run(cmd,input=REMOTE.encode(),capture_output=True,timeout=100)
        stdout,stderr,rc=p.stdout,p.stderr,p.returncode
    except subprocess.TimeoutExpired as e:
        stdout,stderr,rc=e.stdout or b'',e.stderr or b'',124
    for name,data in [('stdout.txt',stdout),('stderr.txt',stderr)]:
        with (out/name).open('xb') as f:f.write(data)
    result=dict(returncode=rc,stdout_sha256=hashlib.sha256(stdout).hexdigest(),stderr_sha256=hashlib.sha256(stderr).hexdigest())
    if rc==0:
        payload=json.loads(stdout)
        assert payload['status']=='PASS_STOP_ATTESTATION_RECORDED_AUTOSTOP_DISARMED'
        result['status']=payload['status']
    with (out/'result.json').open('x',encoding='utf8') as f:json.dump(result,f,indent=2)
    print(json.dumps(result,indent=2))
    if rc:print(stderr.decode(errors='replace'))
    return rc


if __name__=='__main__':raise SystemExit(main())
