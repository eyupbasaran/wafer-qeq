"""In-memory synthetic negative/structural tests, with no native evidence writes."""
import ast
import copy
import json
from pathlib import Path
import types
import unittest
import audit_native as a


class AuditTests(unittest.TestCase):
    def test_final_dependencies_import_without_dispatch(self):
        from unittest.mock import patch
        with patch('subprocess.run', side_effect=AssertionError('No process')), \
             patch('subprocess.Popen', side_effect=AssertionError('No process')):
            deps = a.checked_dependencies(a.load_base())
        self.assertEqual(deps[0].SOURCE_SHA, a.SOURCE_SHA)
        self.assertEqual(deps[0].POLICY, a.POLICY)
        self.assertEqual(deps[2].bounds(3600)['outer_seconds'], 3840)
        key = 'sdk_compensated_transport_v1/provenance.py'
        with patch.dict(a.RUNTIME_PINS, {key: '0' * 64}):
            with self.assertRaises(ValueError): a.checked_dependencies(a.load_base())

    def test_only_three_base_function_bodies_adapted(self):
        old = ast.parse(a.OLD.read_bytes())
        new = ast.parse(a.adapted_source())
        functions = lambda tree: {n.name: ast.dump(n, include_attributes=False)
                                 for n in tree.body if isinstance(n, ast.FunctionDef)}
        lhs, rhs = functions(old), functions(new)
        self.assertEqual(set(lhs), set(rhs))
        self.assertEqual({name for name in lhs if lhs[name] != rhs[name]},
                         {'dependencies', 'clean_sdk', 'audit'})
        self.assertIn('PASS_SDK_COMPENSATED3000_TWO_H_READBACK_ONLY', a.adapted_source())
        self.assertNotIn('sdk_bridge_runtime_tools_v1', a.adapted_source())

    def test_read_exception_only_exact_two_paths(self):
        root = Path(a.HERE / 'SYNTHETIC_NOT_CREATED')
        calls = []
        raw = b'synthetic bootstrap, never executed'
        reader = a.reviewed_reader(lambda path, limit: calls.append((path, limit)) or raw,
                                   root, a.identity(raw))
        reader(root / 'bootstrap.py')
        reader(root / 'launch-v1/remote-source.py')
        reader(root / 'retrieval-v1/remote-source.py')
        reader(root / 'acknowledgement-v1/remote-source.py')
        reader(root / 'bootstrap.py', 17)
        self.assertEqual([limit for _, limit in calls],
                         [a.LAUNCH_LIMIT, a.LAUNCH_LIMIT, a.DEFAULT_LIMIT, a.DEFAULT_LIMIT, 17])

    def test_changed_launch_bytes_rejected(self):
        root = a.HERE / 'SYNTHETIC_NOT_CREATED'
        reader = a.reviewed_reader(lambda path, limit: b'wrong', root, a.identity(b'right'))
        with self.assertRaisesRegex(ValueError, 'preparation-pinned'):
            reader(root / 'bootstrap.py')

    def test_preparation_rejects_old_scope_wrong_sha_and_large_bound(self):
        root = a.HERE / 'SYNTHETIC_NOT_CREATED'
        good = dict(bootstrap=a.identity(b'synthetic'),
                    manifest=dict(schema='sdk-compensated3000-runtime-v1', arm='sdk'))
        def bind(value, sha=None):
            raw = json.dumps(value).encode()
            fake = types.SimpleNamespace(read=lambda path: raw, doc=json.loads)
            return a.preparation_binding(fake, root, sha or a.identity(raw)['sha256'])
        bind(good)
        with self.assertRaises(ValueError): bind(good, '0' * 64)
        for value in ('sdk-bridge3000-runtime-v1', 'other'):
            bad = copy.deepcopy(good); bad['manifest']['schema'] = value
            with self.assertRaises(ValueError): bind(bad)
        for count in (True, 0, a.LAUNCH_LIMIT + 1):
            bad = copy.deepcopy(good); bad['bootstrap']['bytes'] = count
            with self.assertRaises(ValueError): bind(bad)

    def test_ack_and_process_failures_remain_fail_closed(self):
        base = a.load_base()
        transport = dict(automatic_retry=False, ssh_processes_requested=1,
                         returncode=0, ssh_known_terminated=True)
        base.clean_transport(transport)
        for key, value in dict(automatic_retry=True, ssh_processes_requested=2,
                               returncode=1, ssh_known_terminated=False).items():
            bad = dict(transport); bad[key] = value
            with self.assertRaises(ValueError): base.clean_transport(bad)
        ack = dict(status='PASS_EXACT_RECEIPT_ACKNOWLEDGED', job='SYNTHETIC', receipt_sha256='a' * 64,
                   shutdown_requested=False, deadline_uptime=None, all_jobs_received=True,
                   remote_evidence_modified=False)
        base.clean_ack(ack, dict(ack), 'SYNTHETIC', 'a' * 64)
        with self.assertRaises(ValueError): base.clean_ack(ack, {}, 'SYNTHETIC', 'a' * 64)
        bad = dict(ack); bad['all_jobs_received'] = False
        with self.assertRaises(ValueError): base.clean_ack(bad, bad, 'SYNTHETIC', 'a' * 64)

    def test_archive_and_no_dispatch_unchanged(self):
        tree = ast.parse(a.adapted_source())
        archive = next(n for n in tree.body if isinstance(n, ast.FunctionDef) and n.name == 'archive_join')
        text = ast.unparse(archive)
        self.assertIn("read(capture / 'stdout.txt', 768 * 1024 ** 2)", text)
        self.assertIn("read(capture / 'evidence.tar.gz', 516 * 1024 ** 2)", text)
        attrs = [n.func.attr for n in ast.walk(tree) if isinstance(n, ast.Call) and isinstance(n.func, ast.Attribute)]
        self.assertFalse({'launch', 'collect', 'prepare', 'Popen', 'run_once', 'run_session'} & set(attrs))

    def test_prior_ordinary_policy_and_source_rejected(self):
        # Only in-memory metadata is substituted; no native record is created.
        expected = {'sdk_compensated_numeric_review_v1/harness/' + name: 'a' * 64
                    for name in ('driver.py', 'contract.py', 'audit.py', 'FREEZE.json')}
        from unittest.mock import patch
        for source, policy in [('4bb015f55c1dbc7337538d6498594f7b77fea10764870241130b9fc4e065b1a8', a.POLICY),
                               (a.SOURCE_SHA, 'prevalidated-immutable-static-plan-sdk-ordinary-two-h-v1')]:
            contract = types.SimpleNamespace(SOURCE_SHA=source, POLICY=policy)
            fake = types.SimpleNamespace(dependencies=lambda: (contract,))
            with patch.object(a, 'PINS', expected), self.assertRaises(ValueError):
                a.checked_dependencies(fake)


if __name__ == '__main__':
    unittest.main(verbosity=2)
