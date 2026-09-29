"""Offline mocked transport and read-only scope checks; never connects."""
import ast
import contextlib
import copy
import importlib.util
import io
import json
from pathlib import Path
import subprocess
import tempfile
import unittest
from unittest.mock import patch

HERE = Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location('readonly_probe_under_test', HERE / 'probe_once.py')
probe = importlib.util.module_from_spec(spec)
spec.loader.exec_module(probe)


def observation():
    return dict(schema='qeq-vm-read-only-inventory-v1', status='PASS_VM_READ_ONLY_PROBE',
        remote_probe_complete=True, instance_id=probe.INSTANCE, uid=1000,
        guard_identity=dict(sha256=probe.GUARD_SHA), sdk_helper=dict(sha256=probe.HELPER_SHA),
        sdk_image=dict(sha256=probe.IMAGE_SHA), guard=dict(dry_run=True,would_request_poweroff=False),
        compiler_invocations=0,runtime_sessions=0,remote_file_writes=0,guard_mutations=0,container_invocations=0,
        frontend=dict(fresh_in_container_existence_check=False,frontend_executed=False))


class Child:
    def __init__(self, stdout, value=None, timeout=False, failure=False):
        self.stdout, self.value, self.timeout, self.failure = stdout, value, timeout, failure
        self.returncode = None
        self.killed = False

    def communicate(self, data, timeout):
        if self.timeout:
            raise subprocess.TimeoutExpired('mock SSH', timeout)
        self.returncode = 2 if self.failure else 0
        if self.value is not None:
            self.stdout.write(json.dumps(self.value).encode())

    def kill(self):
        self.killed = True
        self.returncode = -9

    def wait(self, timeout):
        return self.returncode

    def poll(self):
        return self.returncode


class ProbeTests(unittest.TestCase):
    def run_mock(self, *, value=None, timeout=False, failure=False):
        with tempfile.TemporaryDirectory(prefix='qeq-readonly-probe-test-') as tmp:
            capture = Path(tmp) / 'capture'
            children = []
            def popen(args, **kwargs):
                self.assertEqual(args, probe.SSH)
                child = Child(kwargs['stdout'], value=value, timeout=timeout, failure=failure)
                children.append(child)
                return child
            with patch.object(probe.subprocess, 'Popen', side_effect=popen) as mocked, \
                 contextlib.redirect_stdout(io.StringIO()):
                code = probe.run_probe(capture)
            result = json.loads((capture / 'result.json').read_text())
            self.assertEqual(mocked.call_count, 1)
            self.assertTrue((capture / 'intent.json').is_file())
            return code, result, children

    def test_mock_success_has_complete_remote_and_ssh_custody(self):
        code, result, _ = self.run_mock(value=observation())
        self.assertEqual(code, 0)
        self.assertTrue(result['ssh_known_terminated'])
        self.assertTrue(result['remote_probe_complete'])

    def test_timeout_terminates_sole_local_ssh_and_never_claims_remote_completion(self):
        code, result, children = self.run_mock(timeout=True)
        self.assertEqual(code, 2)
        self.assertTrue(children[0].killed)
        self.assertTrue(result['ssh_known_terminated'])
        self.assertFalse(result['remote_probe_complete'])

    def test_ssh_failure_has_no_retry(self):
        code, result, _ = self.run_mock(failure=True)
        self.assertEqual(code, 2)
        self.assertTrue(result['ssh_known_terminated'])
        self.assertFalse(result['remote_probe_complete'])

    def test_wrong_image_and_execution_claims_rejected(self):
        for key in ('sdk_image', 'compiler_invocations', 'container_invocations'):
            with self.subTest(key=key):
                value = observation()
                if key == 'sdk_image':
                    value[key]['sha256'] = '0' * 64
                else:
                    value[key] = 1
                with self.assertRaises(ValueError):
                    probe.validate_observation(value)

    def test_existing_capture_refuses_before_process(self):
        with tempfile.TemporaryDirectory(prefix='qeq-readonly-probe-test-') as tmp, \
             patch.object(probe.subprocess, 'Popen', side_effect=AssertionError('No process')):
            with self.assertRaises(FileExistsError):
                probe.run_probe(Path(tmp))

    def test_remote_scope_is_only_installed_guard_dry_run(self):
        tree = ast.parse(probe.REMOTE)
        calls = [n for n in ast.walk(tree) if isinstance(n, ast.Call)
                 and isinstance(n.func, ast.Attribute) and isinstance(n.func.value, ast.Name)
                 and n.func.value.id == 'subprocess']
        self.assertEqual(len(calls), 2)
        self.assertEqual(sorted(n.func.attr for n in calls), ['check_output', 'run'])
        self.assertIn("['sudo','-n','/usr/bin/test','-f','/var/lib/waferqeq-vm-guard/state.lock']", probe.REMOTE)
        self.assertIn("'--dry-run','status'", probe.REMOTE)
        self.assertIn("path.open('rb')", probe.REMOTE)
        for text in (".open('w", '.mkdir(', '.unlink(', '.rename(', 'SdkRuntime', 'cs_python(', 'systemctl', "['begin'", "['received'"):
            self.assertNotIn(text, probe.REMOTE)

    def test_transport_identity_and_no_unchecked_host_key(self):
        self.assertEqual(probe.SSH[-2], 'ubuntu@16.171.5.14')
        for flag in ('ConnectionAttempts=1', 'StrictHostKeyChecking=yes', 'HostKeyAlias=13.48.56.68'):
            self.assertIn(flag, probe.SSH)
        self.assertEqual(probe.TRANSPORT_SECONDS, 150)


if __name__ == '__main__':
    unittest.main()
