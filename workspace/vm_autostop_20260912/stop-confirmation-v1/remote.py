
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
