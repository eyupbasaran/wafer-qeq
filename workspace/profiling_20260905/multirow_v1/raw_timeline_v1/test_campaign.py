"""Independent controller failure tests; no subprocess, SDK or network runs.

Extract only the three controller functions under test. File operations use a
fresh temporary directory; Popen and process-group signals are always mocked.
"""
import ast
import hashlib
import json
from pathlib import Path
import subprocess
import tempfile
import time
import types
import unittest
from unittest.mock import Mock, call


SOURCE = Path(__file__).resolve().with_name('run_campaign.py')


def isolated_command(root, waits, kill_error=None):
    tree = ast.parse(SOURCE.read_text())
    names = {'sha', 'write_json', 'command'}
    functions = [node for node in tree.body
                 if isinstance(node, ast.FunctionDef) and node.name in names]
    if {node.name for node in functions} != names:
        raise AssertionError('Controller function contract changed')
    process = Mock(pid=12345)
    process.wait.side_effect = waits
    popen = Mock(return_value=process)
    kill = Mock(side_effect=kill_error)
    namespace = {
        'ROOT': root, 'hashlib': hashlib, 'json': json, 'time': time,
        'signal': types.SimpleNamespace(SIGTERM=15, SIGKILL=9),
        'os': types.SimpleNamespace(killpg=kill),
        'subprocess': types.SimpleNamespace(
            Popen=popen, TimeoutExpired=subprocess.TimeoutExpired,
            DEVNULL=subprocess.DEVNULL, STDOUT=subprocess.STDOUT),
        'print': lambda *args, **kwargs: None,
    }
    exec(compile(ast.Module(body=functions, type_ignores=[]), str(SOURCE), 'exec'), namespace)
    return namespace['command'], process, popen, kill


class CommandTests(unittest.TestCase):
    def timeout_case(self, leader_survives=False, group_missing=False):
        first = subprocess.TimeoutExpired(['fake-sdk'], 900)
        second = subprocess.TimeoutExpired(['fake-sdk'], 10) if leader_survives else 0
        with tempfile.TemporaryDirectory(prefix='qeq-timeline-controller-test-') as tmp:
            root = Path(tmp)
            (root / 'logs').mkdir()
            command, process, popen, kill = isolated_command(
                root, [first, second, -9 if leader_survives else 0],
                ProcessLookupError if group_missing else None)
            with self.assertRaises(subprocess.TimeoutExpired) as caught:
                command('capture-test', ['fake-sdk'], root)
            self.assertIs(caught.exception, first)
            self.assertEqual(popen.call_count, 1)
            self.assertTrue(popen.call_args.kwargs['start_new_session'])
            self.assertEqual(kill.call_args_list, [call(12345, 15), call(12345, 9)])
            self.assertEqual(process.wait.call_args_list,
                             [call(timeout=900), call(timeout=10), call(timeout=10)])
            record = json.loads((root / 'logs/capture-test.json').read_text())
            self.assertEqual(record['timeout_seconds'], 900)
            self.assertFalse(record['automatic_retry'])
            self.assertIn('TimeoutExpired', record['error'])
            self.assertEqual(record['log_sha256'], hashlib.sha256(b'').hexdigest())

    def test_leader_exits_while_descendant_survives(self):
        self.timeout_case()

    def test_leader_and_descendant_survive_term(self):
        self.timeout_case(leader_survives=True)

    def test_group_already_gone_preserves_original_timeout(self):
        self.timeout_case(group_missing=True)

    def test_existing_log_prevents_any_process_or_clobber(self):
        with tempfile.TemporaryDirectory(prefix='qeq-timeline-controller-test-') as tmp:
            root = Path(tmp)
            (root / 'logs').mkdir()
            log = root / 'logs/capture-test.log'
            with log.open('xb') as stream:
                stream.write(b'preserved existing evidence\x00\xff')
            original = log.read_bytes()
            command, _, popen, kill = isolated_command(root, [0])
            with self.assertRaises(FileExistsError):
                command('capture-test', ['fake-sdk'], root)
            popen.assert_not_called()
            kill.assert_not_called()
            self.assertEqual(log.read_bytes(), original)

    def test_nonzero_exit_does_not_retry(self):
        with tempfile.TemporaryDirectory(prefix='qeq-timeline-controller-test-') as tmp:
            root = Path(tmp)
            (root / 'logs').mkdir()
            command, _, popen, kill = isolated_command(root, [7])
            with self.assertRaisesRegex(RuntimeError, 'exited 7'):
                command('capture-test', ['fake-sdk'], root)
            self.assertEqual(popen.call_count, 1)
            kill.assert_not_called()
            record = json.loads((root / 'logs/capture-test.json').read_text())
            self.assertEqual(record['exit_code'], 7)
            self.assertFalse(record['automatic_retry'])


if __name__ == '__main__':
    unittest.main()
