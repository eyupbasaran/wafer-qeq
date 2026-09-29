"""Synthetic filesystem/log tests only; no SDK or actual child process."""
import ast
import importlib.util
import json
import os
from pathlib import Path
import socket
import subprocess
import tempfile
import types
import unittest
from unittest.mock import patch

HERE = Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location('dense_log_support_test', HERE/'process_support.py')
s = importlib.util.module_from_spec(spec)
spec.loader.exec_module(s)


class Logs(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(prefix='abi27-synthetic-logs-')
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name).absolute()

    def put(self, name, data):
        path = self.root/name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(data)
        return path

    def test_all_three_paths_and_fatal_sources(self):
        for name in sorted(s.SIMLOG_PATHS):
            self.put(name, b'@42 FATAL: synthetic test only\n')
            result = s.scan_simulator_logs(self.root)
            self.assertEqual(result['fatal']['source'], name)
            self.assertFalse(result['limit_exceeded'])
            (self.root/name).unlink()

    def test_aggregate_limit_not_three_individual_limits(self):
        self.put('sim.log', b'x'*(600*1024))
        self.put('scientific/sim.log', b'y'*(500*1024))
        result = s.scan_simulator_logs(self.root)
        self.assertTrue(result['limit_exceeded'])
        self.assertEqual(result['total_bytes'], 1100*1024)
        self.assertIsNone(result['fatal'])

    def test_boundary_and_incomplete_fatal(self):
        self.put('scientific/build/sim.log', b'x'*s.SIMLOG_LIMIT)
        self.assertFalse(s.scan_simulator_logs(self.root)['limit_exceeded'])
        self.put('scientific/build/sim.log', b'@5 FATAL: incomplete')
        self.assertIsNone(s.scan_simulator_logs(self.root)['fatal'])
        self.put('scientific/build/sim.log', b'@5 FATAL: complete\n')
        self.assertIsNotNone(s.scan_simulator_logs(self.root)['fatal'])

    def test_unexpected_location_fails_closed(self):
        self.put('output/unexpected/sim.log', b'hello\n')
        with self.assertRaisesRegex(ValueError, 'Unexpected simulator log location'):
            s.scan_simulator_logs(self.root)

    def test_new_allowed_log_between_censuses_is_scanned(self):
        original = s.simulator_log_inventory
        calls = []
        def growing(root):
            calls.append(None)
            if len(calls) == 2:
                self.put('scientific/sim.log', b'@11 FATAL: created between censuses\n')
            return original(root)
        with patch.object(s, 'simulator_log_inventory', side_effect=growing):
            result = s.scan_simulator_logs(self.root)
        self.assertEqual(result['fatal']['source'], 'scientific/sim.log')
        self.assertEqual(len(calls), 3)

    def test_three_sequential_log_births_are_bounded(self):
        original = s.simulator_log_inventory
        calls = []
        paths = sorted(s.SIMLOG_PATHS)
        def growing(root):
            calls.append(None)
            index = len(calls)-2
            if 0 <= index < len(paths):
                self.put(paths[index], b'@12 FATAL: last birth\n' if index == 2 else b'normal\n')
            return original(root)
        with patch.object(s, 'simulator_log_inventory', side_effect=growing):
            result = s.scan_simulator_logs(self.root)
        self.assertEqual(result['fatal']['source'], paths[-1])
        self.assertEqual(len(calls), 5)

    def test_directory_log_fails_closed(self):
        (self.root/'sim.log').mkdir()
        with self.assertRaisesRegex(ValueError, 'cannot be a directory'):
            s.scan_simulator_logs(self.root)

    def test_hardlinked_log_fails_closed(self):
        source = self.put('original.txt', b'hello\n')
        os.link(source, self.root/'sim.log')
        with self.assertRaisesRegex(ValueError, 'unlinked simulator log'):
            s.scan_simulator_logs(self.root)

    def test_simulated_reparse_log_and_directory_fail_closed(self):
        self.put('sim.log', b'hello\n')
        original = Path.lstat
        def linked(path, *args, **kwargs):
            info = original(path, *args, **kwargs)
            if path.name != 'sim.log': return info
            values = {name:getattr(info,name) for name in dir(info) if name.startswith('st_')}
            values['st_file_attributes'] = 0x400
            return type('FakeStat', (), values)()
        with patch.object(Path, 'lstat', linked), self.assertRaises(ValueError):
            s.scan_simulator_logs(self.root)

    def run_fake_command(self, late_bytes, destination='scientific/build/sim.log'):
        (self.root/'logs').mkdir()
        owner = self
        class FakeProcess:
            pid = 12345
            code = None
            def poll(self): return self.code
            def wait(self, timeout):
                owner.put(destination, late_bytes)
                self.code = 0
                return 0
        fake = FakeProcess()
        with patch.object(s, 'ROOT', self.root), \
             patch.object(s.subprocess, 'Popen', return_value=fake) as spawn, \
             patch.object(s, 'group_state', return_value=(0, [])), \
             patch.object(s, 'process_start_ticks', return_value=99), \
             patch.object(s, 'terminate_group', side_effect=AssertionError('No actual termination')):
            accepted = s.command('runtime', ['SYNTHETIC-NOT-A-COMMAND'], 5, self.root,
                dict(deadline_epoch=10**12, trace_limit_bytes=16*1048576, hostlog_limit_bytes=16*1048576))
        self.assertEqual(spawn.call_count, 1)
        return accepted, json.loads((self.root/'logs/runtime.status.json').read_text())

    def test_late_nested_fatal_after_wait_is_nonacceptance(self):
        ok, result = self.run_fake_command(b'@7 FATAL: appended during fake final wait\n')
        self.assertFalse(ok)
        self.assertTrue(result['known_terminated'])
        self.assertEqual(result['simulator_fatal']['source'], 'scientific/build/sim.log')
        self.assertEqual(result['status'], 'FAIL_COMMAND')

    def test_late_oversize_after_wait_is_nonacceptance(self):
        ok, result = self.run_fake_command(b'z'*(s.SIMLOG_LIMIT+1), 'scientific/sim.log')
        self.assertFalse(ok)
        self.assertTrue(result['simlog_limit_exceeded'])
        self.assertTrue(result['known_terminated'])

    def test_late_unexpected_location_is_monitor_error(self):
        ok, result = self.run_fake_command(b'normal\n', 'output/sim.log')
        self.assertFalse(ok)
        self.assertIn('final_simlog_scan', result['monitor_error'])

    def test_clean_fake_lifecycle_preserved(self):
        ok, result = self.run_fake_command(b'normal\n')
        self.assertTrue(ok)
        self.assertEqual(result['status'], 'PASS_COMMAND')
        self.assertIsNone(result['termination'])

    def test_termination_and_census_functions_identical(self):
        old = HERE.parents[1]/'continuation_research_20260923/row_owned_1d_baseline_v1/packing_tax_dsd_runtime_control_v1/process_support.py'
        def functions(path):
            return {n.name:ast.dump(n, include_attributes=False) for n in ast.parse(path.read_text()).body
                    if isinstance(n, ast.FunctionDef)}
        original, current = functions(old), functions(HERE/'process_support.py')
        for name in original.keys()-{'command', 'explicit_simulator_fatal', 'terminate_group'}:
            self.assertEqual(original[name], current[name], name)

    def test_ordinary_termination_body_unchanged_after_exact_expiry_guards(self):
        old = HERE.parents[1]/'continuation_research_20260923/row_owned_1d_baseline_v1/packing_tax_dsd_runtime_control_v1/process_support.py'
        baseline = next(n for n in ast.parse(old.read_text()).body
                        if isinstance(n, ast.FunctionDef) and n.name == 'terminate_group')
        revised = next(n for n in ast.parse((HERE/'process_support.py').read_text()).body
                       if isinstance(n, ast.FunctionDef) and n.name == 'terminate_group')
        guards = 0
        for node in ast.walk(revised):
            if isinstance(node, ast.ExceptHandler) and isinstance(node.type, ast.Name) and node.type.id == 'BaseException':
                expected = ast.parse('if isinstance(exc, BootstrapTerminationDeadline):\n    raise').body[0]
                self.assertEqual(ast.dump(node.body[0], include_attributes=False), ast.dump(expected, include_attributes=False))
                node.body.pop(0); guards += 1
        self.assertEqual(guards, 3)
        self.assertEqual(ast.dump(baseline, include_attributes=False), ast.dump(revised, include_attributes=False))

    def test_dedicated_expiry_propagates_from_signal(self):
        with patch.object(s, 'signal', types.SimpleNamespace(SIGTERM=15, SIGKILL=9)), \
             patch.object(s.os, 'killpg', create=True, side_effect=s.BootstrapTerminationDeadline('signal expiry')):
            with self.assertRaisesRegex(s.BootstrapTerminationDeadline, 'signal expiry'):
                s.terminate_group(12345)

    def test_dedicated_expiry_propagates_from_census(self):
        with patch.object(s, 'signal', types.SimpleNamespace(SIGTERM=15, SIGKILL=9)), \
             patch.object(s.os, 'killpg', create=True, return_value=None), \
             patch.object(s, 'group_state', side_effect=s.BootstrapTerminationDeadline('census expiry')):
            with self.assertRaisesRegex(s.BootstrapTerminationDeadline, 'census expiry'):
                s.terminate_group(12345)

    def test_dedicated_expiry_propagates_from_reap(self):
        process = types.SimpleNamespace(poll=lambda:None,
            wait=lambda **kwargs: (_ for _ in ()).throw(s.BootstrapTerminationDeadline('reap expiry')))
        with patch.object(s, 'signal', types.SimpleNamespace(SIGTERM=15, SIGKILL=9)), \
             patch.object(s.os, 'killpg', create=True, return_value=None) as kills, \
             patch.object(s, 'group_state', return_value=(0, [12345])), \
             patch.object(s.time, 'monotonic', side_effect=[0, 11, 20, 31]):
            with self.assertRaisesRegex(s.BootstrapTerminationDeadline, 'reap expiry'):
                s.terminate_group(12345, process)
        self.assertEqual([call.args for call in kills.call_args_list], [(12345,15), (12345,9)])

    def test_ordinary_termination_success_and_signal_error_preserved(self):
        with patch.object(s, 'signal', types.SimpleNamespace(SIGTERM=15, SIGKILL=9)), \
             patch.object(s.os, 'killpg', create=True, side_effect=PermissionError('synthetic ordinary error')), \
             patch.object(s, 'group_state', return_value=(0, [])):
            result = s.terminate_group(12345)
        self.assertTrue(result['known_terminated'])
        self.assertEqual(result['signals'], [])
        self.assertEqual(len(result['errors']), 1)
        self.assertIn('synthetic ordinary error', result['errors'][0])

    def test_expiry_reaches_existing_bootstrap_failure_record(self):
        spec = importlib.util.spec_from_file_location('bootstrap_failure_source_test', HERE/'adapter.py')
        adapter = importlib.util.module_from_spec(spec); spec.loader.exec_module(adapter)
        tree = ast.parse(adapter.bootstrap_source())
        outer = next(n for n in tree.body if isinstance(n, ast.Try) and any(
            isinstance(h.type, ast.Name) and h.type.id == 'BaseException' for h in n.handlers))
        handler = next(h for h in outer.handlers if isinstance(h.type, ast.Name) and h.type.id == 'BaseException')
        injected = ast.parse("raise expiry('synthetic shared phase expired')").body
        test_tree = ast.fix_missing_locations(ast.Module(body=[ast.Try(body=injected, handlers=[handler], orelse=[], finalbody=[])], type_ignores=[]))
        timers = []; exits = []
        namespace = dict(expiry=s.BootstrapTerminationDeadline, transport=self.root, json=json,
            signal=types.SimpleNamespace(ITIMER_REAL=0, setitimer=lambda *args:timers.append(args)),
            os=types.SimpleNamespace(_exit=lambda code:exits.append(code)))
        exec(compile(test_tree, 'synthetic-existing-failure-handler', 'exec'), namespace)
        failure = json.loads((self.root/'bootstrap-failure.json').read_text())
        self.assertIn('BootstrapTerminationDeadline', failure['error'])
        self.assertFalse(failure['automatic_retry'])
        self.assertEqual(timers, [(0,0)])
        self.assertEqual(exits, [2])
        self.assertFalse((self.root/'retrieval-manifest.json').exists())
        self.assertFalse((self.root/'timeout-termination.json').exists())


if __name__ == '__main__':
    with patch.object(socket, 'socket', side_effect=AssertionError('No network')), \
         patch.object(subprocess, 'Popen', side_effect=AssertionError('No real process')):
        unittest.main()
