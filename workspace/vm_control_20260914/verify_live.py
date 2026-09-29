"""Read-only live authorization checks. Every lifecycle probe uses --dry-run."""
import hashlib
import json
from datetime import datetime, timezone
from vm_control import ROOT, PRIVATE, Aws, AwsError, CONFIG, identity, act


def must_deny(aws, operation, instance_id, allow_missing_probe=False):
    # No caller option can remove this --dry-run. No real lifecycle mutation.
    try:
        aws.call('ec2', operation, '--dry-run', '--instance-ids', instance_id)
    except AwsError as exc:
        if exc.code == 'UnauthorizedOperation':
            return 'denied'
        if allow_missing_probe and exc.code == 'InvalidInstanceID.NotFound':
            return 'inconclusive: probe target does not exist; not an authorization verdict'
        raise RuntimeError('Unexpected permission-probe result: ' + exc.code)
    raise RuntimeError('Unexpected successful negative permission probe')


def main():
    target = ROOT / 'verification.json'
    if target.exists():
        raise RuntimeError('Verification file already exists; no overwrite')
    aws = Aws()
    who = identity(aws)
    positive = act('verify', aws)
    negative = dict(terminate_target=must_deny(aws, 'terminate-instances', CONFIG['instance_id']),
                    start_other_target=must_deny(aws, 'start-instances', 'i-05427334d0e0bf831', allow_missing_probe=True))
    installed = json.loads((ROOT / 'installation.json').read_text())
    provider_hash = hashlib.sha256((PRIVATE / 'vault.py').read_bytes()).hexdigest()
    if provider_hash != installed['provider_sha256']:
        raise RuntimeError('Installed credential provider changed')
    logout = json.loads((ROOT / 'bootstrap-logout.json').read_text())
    if logout['bootstrap_logout_returncode'] != 0:
        raise RuntimeError('Bootstrap logout did not succeed')
    result = dict(status='PASS_TARGET_AUTHORIZATION_NO_VM_MUTATION',
                  at=datetime.now(timezone.utc).isoformat(), caller_arn=who['Arn'],
                  positive=positive, negative=negative, vm_mutations=0,
                  other_target_denial_live_proven=negative['start_other_target'] == 'denied',
                  other_target_restriction_basis='Exact installed policy readback plus offline semantic tests',
                  provider_hash_matches=True, bootstrap_cli_logout_returncode=0)
    with target.open('x', encoding='utf8') as stream:
        json.dump(result, stream, indent=2)
        stream.write('\n')
    print(json.dumps(result, indent=2))


if __name__ == '__main__': main()
