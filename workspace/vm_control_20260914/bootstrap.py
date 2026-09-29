"""One-time authorized IAM setup. Creates one user/policy/key; no VM mutation."""
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
from datetime import datetime, timezone

from vm_control import ROOT, CONFIG, PRIVATE, AWS, Aws, AwsError
from vault import crypt, credential


def new_file(path, data):
    with Path(path).open('xb') as stream:
        stream.write(data)
        stream.flush()
        os.fsync(stream.fileno())


def private_directory(path):
    path.mkdir(exist_ok=False)
    ps = 'C:/Windows/System32/WindowsPowerShell/v1.0/powershell.exe'
    result = subprocess.run([ps, '-NoProfile', '-NonInteractive', '-Command',
                             '([System.Security.Principal.WindowsIdentity]::GetCurrent()).User.Value'],
                            capture_output=True, text=True, check=True, timeout=10)
    sid = result.stdout.strip()
    if not sid.startswith('S-1-5-21-'):
        raise RuntimeError('Unexpected Windows user SID')
    subprocess.run(['C:/Windows/System32/icacls.exe', str(path), '/inheritance:r',
                    '/grant:r', '*' + sid + ':(OI)(CI)F', '*S-1-5-18:(OI)(CI)F'],
                   check=True, capture_output=True, timeout=10)


def bootstrap():
    stage = 'preflight'
    admin = Aws('qeq-bootstrap', bootstrap=True)
    journal = None
    def note(name):
        nonlocal stage
        stage = name
        item = dict(at=datetime.now(timezone.utc).isoformat(), stage=stage)
        journal.write(json.dumps(item) + '\n')
        journal.flush()
        os.fsync(journal.fileno())
        print(stage, flush=True)
    try:
        if PRIVATE.exists():
            raise RuntimeError('Private installation already exists; no overwrite or retry')
        journal = (ROOT / 'bootstrap-events.jsonl').open('x', encoding='utf8')
        who = admin.call('sts', 'get-caller-identity')
        if who.get('Account') != CONFIG['account_id']:
            raise RuntimeError('Bootstrap account mismatch')
        try:
            admin.call('iam', 'get-user', '--user-name', CONFIG['iam_user'])
        except AwsError as exc:
            if exc.code != 'NoSuchEntity':
                raise
        else:
            raise RuntimeError('IAM user already exists; no modification of existing identities')
        policy_bytes = (ROOT / 'iam-policy.json').read_bytes()
        policy = json.loads(policy_bytes)
        private_directory(PRIVATE)
        # Confirm CurrentUser encryption/decryption before creating any key.
        sample = b'QEq-DPAPI-nonsecret-preflight'
        if crypt(crypt(sample), decrypt=True) != sample:
            raise RuntimeError('DPAPI preflight failed')
        shutil.copyfile(ROOT / 'vault.py', PRIVATE / 'vault.py')
        command = '"' + sys.executable.replace('\\', '/') + '" "' + str(PRIVATE / 'vault.py').replace('\\', '/') + '" --emit'
        config_text = '[profile qeq-vm]\nregion = eu-north-1\noutput = json\ncredential_process = ' + command + '\n'
        new_file(PRIVATE / 'config', config_text.encode('utf8'))
        new_file(PRIVATE / 'empty-credentials', b'')
        note('LOCAL_PRIVATE_STORAGE_READY')
        user = admin.call('iam', 'create-user', '--user-name', CONFIG['iam_user'])
        expected = 'arn:aws:iam::' + CONFIG['account_id'] + ':user/' + CONFIG['iam_user']
        if user.get('User', {}).get('Arn') != expected:
            raise RuntimeError('Created user identity mismatch')
        note('DEDICATED_IAM_USER_CREATED')
        admin.call('iam', 'put-user-policy', '--user-name', CONFIG['iam_user'],
                   '--policy-name', 'QEqSingleVmControl', '--policy-document', json.dumps(policy))
        actual = admin.call('iam', 'get-user-policy', '--user-name', CONFIG['iam_user'],
                            '--policy-name', 'QEqSingleVmControl')
        if actual.get('PolicyDocument') != policy:
            raise RuntimeError('Installed policy differs from reviewed policy')
        if admin.call('iam', 'list-groups-for-user', '--user-name', CONFIG['iam_user'])['Groups']:
            raise RuntimeError('Unexpected group membership')
        if admin.call('iam', 'list-attached-user-policies', '--user-name', CONFIG['iam_user'])['AttachedPolicies']:
            raise RuntimeError('Unexpected managed policies')
        note('EXACT_RESTRICTED_POLICY_VERIFIED')
        response = admin.call('iam', 'create-access-key', '--user-name', CONFIG['iam_user'])
        access = response.pop('AccessKey')
        if access.get('UserName') != CONFIG['iam_user'] or access.get('Status') != 'Active':
            raise RuntimeError('Created key identity mismatch')
        value = dict(Version=1, AccessKeyId=access['AccessKeyId'], SecretAccessKey=access['SecretAccessKey'])
        ciphertext = crypt(json.dumps(value).encode('utf8'))
        new_file(PRIVATE / 'credential.dpapi', ciphertext)
        if credential(PRIVATE / 'credential.dpapi') != value:
            raise RuntimeError('Encrypted credential verification failed')
        suffix = value['AccessKeyId'][-4:]
        value.clear()
        access.clear()
        note('ACCESS_KEY_STORED_DPAPI_CURRENTUSER')
        record = dict(status='INSTALLED_LIVE_CONTROLLER_VERIFICATION_PENDING',
                      account_id=CONFIG['account_id'], iam_user_arn=expected,
                      access_key_suffix=suffix, profile='qeq-vm',
                      secret_storage='Windows CurrentUser DPAPI; private directory ACL',
                      private_directory=str(PRIVATE), vm_mutations=0,
                      policy_sha256=hashlib.sha256(policy_bytes).hexdigest(),
                      provider_sha256=hashlib.sha256((PRIVATE / 'vault.py').read_bytes()).hexdigest())
        new_file(ROOT / 'installation.json', (json.dumps(record, indent=2) + '\n').encode())
        print(json.dumps(record, indent=2), flush=True)
    except Exception as exc:
        # Do not print raw AWS response, argv, traceback or credential material.
        print('SETUP_STOPPED_AT=' + stage + '; ERROR_TYPE=' + type(exc).__name__, file=sys.stderr)
        if isinstance(exc, AwsError):
            print('AWS_ERROR_CODE=' + exc.code, file=sys.stderr)
        return 2
    finally:
        # Only the new, setup-specific browser session is cleared.
        result = subprocess.run([str(AWS), 'logout', '--profile', 'qeq-bootstrap',
                                  '--region', CONFIG['region'], '--no-cli-pager'],
                                 capture_output=True, text=True, env=admin.env, timeout=45)
        logout_record = dict(at=datetime.now(timezone.utc).isoformat(),
                             bootstrap_logout_returncode=result.returncode,
                             profile='qeq-bootstrap')
        new_file(ROOT / 'bootstrap-logout.json', json.dumps(logout_record, indent=2).encode())
        print('BOOTSTRAP_LOGOUT_RETURN_CODE=' + str(result.returncode), flush=True)
        if journal:
            journal.close()
    return 0


if __name__ == '__main__':
    if sys.argv[1:] != ['--create-dedicated-iam-user-and-key']:
        sys.exit('Explicit setup flag required')
    sys.exit(bootstrap())
