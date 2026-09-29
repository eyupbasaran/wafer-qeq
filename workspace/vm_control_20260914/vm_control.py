"""Pinned single-instance controller. No create, terminate, force-stop or retries."""
import argparse
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import time

ROOT = Path(__file__).resolve().parent
CONFIG = json.loads((ROOT / 'config.json').read_text())
PRIVATE = Path(os.environ.get('LOCALAPPDATA', '')) / 'QEqVmControl'
AWS = Path(os.environ.get('LOCALAPPDATA', '')) / 'Programs/Amazon/AWSCLIV2/aws.exe'
GUARD_SHA = 'bff325b489fb89b08be88da4b1449e1fc4e8952556f77cfa5fcff39e49d7dc83'


class AwsError(RuntimeError):
    def __init__(self, code):
        self.code = code
        super().__init__('AWS request failed: ' + code)


def environment(private=PRIVATE):
    env = {k: v for k, v in os.environ.items() if not k.upper().startswith('AWS_')}
    env.update(AWS_CONFIG_FILE=str(private / 'config'),
               AWS_SHARED_CREDENTIALS_FILE=str(private / 'empty-credentials'),
               AWS_EC2_METADATA_DISABLED='true', AWS_MAX_ATTEMPTS='1',
               AWS_PAGER='', AWS_CLI_AUTO_PROMPT='off')
    return env


class Aws:
    def __init__(self, profile='qeq-vm', private=PRIVATE, bootstrap=False):
        self.profile = profile
        self.env = environment(private)
        if bootstrap:
            self.env.pop('AWS_CONFIG_FILE')
            self.env.pop('AWS_SHARED_CREDENTIALS_FILE')

    def call(self, *args):
        cmd = [str(AWS), *args, '--profile', self.profile, '--region', CONFIG['region'],
               '--output', 'json', '--no-cli-pager', '--no-cli-auto-prompt',
               '--cli-connect-timeout', '10', '--cli-read-timeout', '30']
        r = subprocess.run(cmd, capture_output=True, text=True, env=self.env, timeout=50)
        if r.returncode:
            match = re.search(r'\(([A-Za-z0-9_.]+)\)', r.stderr)
            raise AwsError(match.group(1) if match else 'AuthenticationOrTransportError')
        return json.loads(r.stdout) if r.stdout.strip() else {}


def identity(aws):
    value = aws.call('sts', 'get-caller-identity')
    expected = 'arn:aws:iam::' + CONFIG['account_id'] + ':user/' + CONFIG['iam_user']
    if value.get('Account') != CONFIG['account_id'] or value.get('Arn') != expected:
        raise RuntimeError('Refusing credentials other than the dedicated pinned IAM user')
    return value


def instance(aws):
    data = aws.call('ec2', 'describe-instances', '--instance-ids', CONFIG['instance_id'])
    reservations = data.get('Reservations', [])
    found = [(r, i) for r in reservations for i in r.get('Instances', [])]
    if len(found) != 1:
        raise RuntimeError('Expected exactly one instance')
    r, value = found[0]
    if r.get('OwnerId') != CONFIG['account_id'] or value.get('InstanceId') != CONFIG['instance_id']:
        raise RuntimeError('Instance ownership or identity mismatch')
    return value


def stop_setting(aws):
    value = aws.call('ec2', 'describe-instance-attribute', '--instance-id', CONFIG['instance_id'],
                     '--attribute', 'instanceInitiatedShutdownBehavior')
    if value.get('InstanceInitiatedShutdownBehavior', {}).get('Value') != 'stop':
        raise RuntimeError('Instance-initiated shutdown behavior must be Stop')
    return 'stop'


def summary(value):
    return dict(instance_id=value['InstanceId'], region=CONFIG['region'],
                state=value['State']['Name'], public_ip=value.get('PublicIpAddress'))


def check_guard_data(value):
    if value.get('dry_run') is not True or value.get('busy') != []:
        raise RuntimeError('Guard found activity or did not return a dry-run observation')
    jobs = value.get('state', {}).get('jobs')
    if not isinstance(jobs, dict) or not jobs:
        raise RuntimeError('Guard ledger missing')
    if not all(j.get('phase') == 'received' for j in jobs.values()):
        raise RuntimeError('Active work or unacknowledged results: stop refused')
    if value.get('shutdown_setting_verified') is not True:
        raise RuntimeError('Guard Stop attestation missing')


def guard(value):
    ip = value.get('PublicIpAddress')
    if not ip or not re.fullmatch(r'[0-9.]+', ip):
        raise RuntimeError('No public IPv4 for a safe SSH guard check')
    # This alias reuses the already verified host key from the last successful
    # SSH session. It does not accept a new or changed host key automatically.
    remote = ('sha256sum /opt/waferqeq-vm-guard/v1/guard.py && '
              'sudo -n /usr/bin/python3 /opt/waferqeq-vm-guard/v1/guard.py --dry-run status')
    cmd = ['C:/Windows/System32/OpenSSH/ssh.exe', '-o', 'BatchMode=yes',
           '-o', 'ConnectionAttempts=1', '-o', 'ConnectTimeout=10',
           '-o', 'StrictHostKeyChecking=yes', '-o', 'HostKeyAlias=13.48.56.68',
           '-i', CONFIG['ssh_key'], CONFIG['ssh_user'] + '@' + ip, remote]
    r = subprocess.run(cmd, capture_output=True, text=True, timeout=35)
    if r.returncode:
        raise RuntimeError('SSH guard check failed; stop refused, no force fallback')
    line, body = r.stdout.split('\n', 1)
    if line.split()[0] != GUARD_SHA:
        raise RuntimeError('Guard code changed; stop refused')
    check_guard_data(json.loads(body))


def dry_permission(aws, operation):
    try:
        aws.call('ec2', operation, '--instance-ids', CONFIG['instance_id'], '--dry-run')
    except AwsError as exc:
        if exc.code == 'DryRunOperation':
            return True
        raise
    raise RuntimeError('Unexpected AWS dry-run response')


def act(action, aws, *, confirm_stop=False, wait_seconds=0, guard_fn=guard):
    if action not in ('status', 'verify', 'start', 'stop'):
        raise RuntimeError('Unsupported controller action')
    identity(aws)
    value = instance(aws)
    if action == 'status':
        return summary(value)
    stop_setting(aws)
    if action == 'verify':
        return dict(status=summary(value), start_allowed=dry_permission(aws, 'start-instances'),
                    stop_allowed=dry_permission(aws, 'stop-instances'),
                    verification='AWS authorization dry-runs only; no lifecycle changes')
    state = value['State']['Name']
    desired = 'running' if action == 'start' else 'stopped'
    if state == desired:
        return dict(summary(value), request_sent=False)
    if action == 'stop' and not confirm_stop:
        raise RuntimeError('Stop requires --confirm-stop for explicit user authorization')
    if action == 'start' and state != 'stopped':
        raise RuntimeError('Start requires stopped state; no retry or implicit transition')
    if action == 'stop':
        if state != 'running':
            raise RuntimeError('Stop requires running state')
        guard_fn(value)
    response = aws.call('ec2', action + '-instances', '--instance-ids', CONFIG['instance_id'])
    key = 'StartingInstances' if action == 'start' else 'StoppingInstances'
    items = response.get(key, [])
    if len(items) != 1 or items[0].get('InstanceId') != CONFIG['instance_id']:
        raise RuntimeError('Request outcome uncertain; inspect status, do not retry')
    deadline = time.monotonic() + wait_seconds
    value = instance(aws)
    while value['State']['Name'] != desired and time.monotonic() < deadline:
        time.sleep(5)
        value = instance(aws)  # Observations only; never resend start/stop.
    return dict(summary(value), request_sent=True, desired_state_reached=value['State']['Name'] == desired)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('action', choices=['status', 'verify', 'start', 'stop'])
    p.add_argument('--confirm-stop', action='store_true')
    p.add_argument('--wait-seconds', type=int, default=0, choices=range(0, 301), metavar='0..300')
    args = p.parse_args()
    print(json.dumps(act(args.action, Aws(), confirm_stop=args.confirm_stop,
                         wait_seconds=args.wait_seconds), indent=2))


if __name__ == '__main__':
    try:
        main()
    except (RuntimeError, subprocess.TimeoutExpired, OSError, ValueError) as exc:
        print('FAIL_CLOSED: ' + str(exc), file=sys.stderr)
        sys.exit(2)
