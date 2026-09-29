import copy
import fnmatch
import json
from pathlib import Path
import unittest
from unittest.mock import patch
import vm_control as v
from vault import crypt


class Fake:
    def __init__(self, state='stopped', arn=None, account=None, owner=None, setting='stop'):
        self.state, self.setting, self.calls = state, setting, []
        self.account = account or v.CONFIG['account_id']
        self.owner = owner or v.CONFIG['account_id']
        self.arn = arn or 'arn:aws:iam::' + self.account + ':user/' + v.CONFIG['iam_user']
    def call(self, *a):
        self.calls.append(a)
        if a[:2] == ('sts', 'get-caller-identity'):
            return dict(Account=self.account, Arn=self.arn)
        if a[:2] == ('ec2', 'describe-instances'):
            i = dict(InstanceId=v.CONFIG['instance_id'], State=dict(Name=self.state), PublicIpAddress='192.0.2.1')
            return {'Reservations': [dict(OwnerId=self.owner, Instances=[i])]}
        if a[:2] == ('ec2', 'describe-instance-attribute'):
            return {'InstanceInitiatedShutdownBehavior': {'Value': self.setting}}
        if a[1] in ('start-instances', 'stop-instances'):
            if '--dry-run' in a:
                raise v.AwsError('DryRunOperation')
            self.state = 'running' if a[1] == 'start-instances' else 'stopped'
            key = 'StartingInstances' if self.state == 'running' else 'StoppingInstances'
            return {key: [dict(InstanceId=v.CONFIG['instance_id'])]}
        raise AssertionError(a)


class ControllerTests(unittest.TestCase):
    def test_unknown_action_refused_before_any_call(self):
        f = Fake()
        with self.assertRaises(RuntimeError): v.act('terminate', f)
        self.assertEqual(f.calls, [])
    def test_status_has_no_mutation(self):
        f = Fake()
        self.assertEqual(v.act('status', f)['state'], 'stopped')
        self.assertEqual(len(f.calls), 2)
    def test_root_rejected(self):
        with self.assertRaises(RuntimeError):
            v.act('start', Fake(arn='arn:aws:iam::026090539577:root'))
    def test_wrong_account_rejected(self):
        with self.assertRaises(RuntimeError): v.act('start', Fake(account='111111111111'))
    def test_wrong_owner_rejected(self):
        with self.assertRaises(RuntimeError): v.act('start', Fake(owner='111111111111'))
    def test_start_once(self):
        f = Fake()
        self.assertEqual(v.act('start', f)['state'], 'running')
        self.assertEqual(sum(a[1] == 'start-instances' for a in f.calls), 1)
    def test_already_running_no_start(self):
        f = Fake('running')
        self.assertFalse(v.act('start', f)['request_sent'])
    def test_pending_no_start(self):
        with self.assertRaises(RuntimeError): v.act('start', Fake('pending'))
    def test_terminate_setting_rejected(self):
        with self.assertRaises(RuntimeError): v.act('start', Fake(setting='terminate'))
    def test_stop_needs_confirmation(self):
        with self.assertRaises(RuntimeError): v.act('stop', Fake('running'))
    def test_stop_once_guard_called(self):
        f, seen = Fake('running'), []
        self.assertEqual(v.act('stop', f, confirm_stop=True, guard_fn=seen.append)['state'], 'stopped')
        self.assertEqual(len(seen), 1)
        self.assertEqual(sum(a[1] == 'stop-instances' for a in f.calls), 1)
    def test_guard_error_prevents_stop(self):
        f = Fake('running')
        def fail(_): raise RuntimeError('busy')
        with self.assertRaises(RuntimeError): v.act('stop', f, confirm_stop=True, guard_fn=fail)
        self.assertFalse(any(a[1] == 'stop-instances' for a in f.calls))
    def test_verify_only_dryruns(self):
        f = Fake()
        self.assertTrue(v.act('verify', f)['start_allowed'])
        for a in f.calls:
            if a[1] in ('start-instances', 'stop-instances'): self.assertIn('--dry-run', a)
    def test_environment_clears_foreign_credentials_and_endpoints(self):
        with patch.dict('os.environ', AWS_ACCESS_KEY_ID='dummy', AWS_ENDPOINT_URL='https://invalid', AWS_PROFILE='root'):
            e = v.environment()
            self.assertNotIn('AWS_ACCESS_KEY_ID', e)
            self.assertNotIn('AWS_ENDPOINT_URL', e)
            self.assertNotIn('AWS_PROFILE', e)
            self.assertEqual(e['AWS_MAX_ATTEMPTS'], '1')
    def test_guard_blocks_pending_and_busy(self):
        good = dict(dry_run=True, busy=[], shutdown_setting_verified=True,
                    state={'jobs': {'j': {'phase': 'received'}}})
        v.check_guard_data(good)
        for phase in ['active', 'awaiting_results', 'interrupted']:
            bad = copy.deepcopy(good); bad['state']['jobs']['j']['phase'] = phase
            with self.assertRaises(RuntimeError): v.check_guard_data(bad)
        bad = copy.deepcopy(good); bad['busy'] = ['process:12:python']
        with self.assertRaises(RuntimeError): v.check_guard_data(bad)
    def test_dpapi_roundtrip_and_ciphertext(self):
        dummy = b'only-nonsecret-test-material'
        encrypted = crypt(dummy)
        self.assertNotIn(dummy, encrypted)
        self.assertEqual(crypt(encrypted, decrypt=True), dummy)


def decision(policy, action, resource, region='eu-north-1'):
    # Small offline semantic test for only the operators in our authored policy.
    allowed = False
    for s in policy['Statement']:
        values = lambda k: s[k] if isinstance(s[k], list) else [s[k]]
        applies = any(fnmatch.fnmatchcase(action, x) for x in values('Action')) if 'Action' in s else not any(fnmatch.fnmatchcase(action, x) for x in values('NotAction'))
        applies &= any(fnmatch.fnmatchcase(resource, x) for x in values('Resource')) if 'Resource' in s else not any(fnmatch.fnmatchcase(resource, x) for x in values('NotResource'))
        for op, cond in s.get('Condition', {}).items():
            expected = cond['aws:RequestedRegion']
            applies &= (region == expected) if op == 'StringEquals' else (region != expected)
        if applies and s['Effect'] == 'Deny': return 'explicitDeny'
        if applies: allowed = True
    return 'allowed' if allowed else 'implicitDeny'


class PolicyTests(unittest.TestCase):
    def setUp(self):
        self.p = json.loads((Path(__file__).parent / 'iam-policy.json').read_text())
        self.arn = 'arn:aws:ec2:eu-north-1:026090539577:instance/i-05427334d0e0bf830'
    def test_start_stop_exact_instance_allowed(self):
        for a in ['ec2:StartInstances', 'ec2:StopInstances']:
            self.assertEqual(decision(self.p, a, self.arn), 'allowed')
    def test_other_instance_denied(self):
        self.assertEqual(decision(self.p, 'ec2:StartInstances', self.arn + '1'), 'explicitDeny')
    def test_wrong_region_denied(self):
        self.assertEqual(decision(self.p, 'ec2:DescribeInstances', '*', 'us-east-1'), 'explicitDeny')
    def test_every_unneeded_action_denied(self):
        for a in ['ec2:TerminateInstances', 'ec2:RunInstances', 'ec2:ModifyInstanceAttribute',
                  'iam:CreateAccessKey', 'iam:PutUserPolicy', 'sts:AssumeRole', 's3:ListAllMyBuckets']:
            self.assertEqual(decision(self.p, a, self.arn), 'explicitDeny')
    def test_readonly_scope_is_documented_region_wide(self):
        self.assertEqual(decision(self.p, 'ec2:DescribeInstances', '*'), 'allowed')


if __name__ == '__main__': unittest.main(verbosity=2)
