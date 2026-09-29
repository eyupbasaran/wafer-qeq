"""Offline source binding and one-compiler scope tests; never connects."""
import ast
import copy
import importlib.util
import json
from pathlib import Path
import unittest
from unittest.mock import patch

HERE = Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location('grid_compile_under_test', HERE / 'launch_once.py')
launch = importlib.util.module_from_spec(spec)
spec.loader.exec_module(launch)
remote = launch.remote


def fixture():
    selected = [0, 49, 51, 775, 1450, 1499]
    geometry = dict(width=50, height=30, owners=1500, local_size=2, n=3000)
    source = {f'matrix/pe_{i:04d}.csl': b'fixture matrix' for i in range(1500)}
    source.update({'kernel.csl': b'kernel', 'stub.csl': b'stub',
        'layout.csl': b''.join(b'@set_tile_code("kernel.csl");\n' if i in selected
                             else b'@set_tile_code("stub.csl");\n' for i in range(1500))})
    authored = dict(schema='qeq-resident-grid-csl-v1', status='GENERATED_UNCOMPILED', geometry=geometry,
                    selected_owners=selected, stub_grid_must_never_run=True,
                    outputs={name: remote.item(raw) for name, raw in source.items()})
    source['source-manifest.json'] = json.dumps(authored).encode()
    files = {'source/' + name: raw for name, raw in source.items()}
    g = dict(schema=remote.SOURCE_SCHEMA, status=remote.SOURCE_STATUS, params=remote.PARAMS,
             geometry=geometry, selected_owners=selected, real_owner_count=len(selected),
             stub_count=1500-len(selected), stub_grid_must_never_run=True,
             sources={name: remote.item(raw) for name, raw in source.items()},
             files={name: remote.item(raw) for name, raw in files.items()},
             compiler_invocations=0, runtime_sessions=0, H_products=0, solver_runs=0)
    return files, g


class CandidateTests(unittest.TestCase):
    def setUp(self):
        self.files, self.g = fixture()

    def check(self):
        raw = json.dumps(self.g).encode()
        with patch.object(remote, 'CANDIDATE_MANIFEST_SHA', remote.item(raw)['sha256']):
            return remote.validate_candidate(self.files, raw)

    def rehash_source(self, name, raw):
        self.files['source/' + name] = raw
        self.g['files']['source/' + name] = remote.item(raw)
        self.g['sources'][name] = remote.item(raw)

    def test_exact_two_level_binding(self):
        self.check()

    def test_manifest_pin_mismatch_stops_first(self):
        with patch.object(remote, 'CANDIDATE_MANIFEST_SHA', 'f' * 64):
            with self.assertRaisesRegex(ValueError, 'reviewed new-geometry'):
                remote.validate_candidate(self.files, json.dumps(self.g).encode())

    def test_changed_actual_file_rejected(self):
        self.files['source/kernel.csl'] = b'changed'
        with self.assertRaisesRegex(ValueError, 'outer candidate'):
            self.check()

    def test_rehashed_outer_cannot_hide_inner_mismatch(self):
        self.rehash_source('kernel.csl', b'changed')
        with self.assertRaisesRegex(ValueError, 'Inner source'):
            self.check()

    def test_wrong_geometry_rejected(self):
        self.g['geometry']['local_size'] = 3
        with self.assertRaisesRegex(ValueError, '50x30 L2'):
            self.check()

    def test_changed_capacities_rejected(self):
        self.g['params'] = dict(self.g['params'], max_local_nnz=954)
        with self.assertRaises(ValueError):
            self.check()

    def test_stub_execution_claim_rejected(self):
        self.g['stub_grid_must_never_run'] = False
        with self.assertRaisesRegex(ValueError, 'stub grid'):
            self.check()

    def test_missing_owner_module_rejected(self):
        name = 'matrix/pe_1499.csl'
        del self.files['source/' + name]
        del self.g['files']['source/' + name]
        del self.g['sources'][name]
        with self.assertRaisesRegex(ValueError, '1500 matrix'):
            self.check()

    def test_duplicate_selected_owner_rejected(self):
        self.g['selected_owners'].append(0)
        with self.assertRaises(ValueError):
            self.check()

    def test_prior_science_claim_in_preparation_rejected(self):
        self.g['H_products'] = 1
        with self.assertRaisesRegex(ValueError, 'compiler-free'):
            self.check()


class ScopeTests(unittest.TestCase):
    def test_actual_frozen_candidate_and_helper_payload_review(self):
        with patch.object(launch.subprocess, 'run', side_effect=AssertionError('No network')):
            files, generated = launch.payload(HERE.parent / 'grid_pilot_v1/candidate-50x30-v1')
        self.assertEqual(len(generated['files']), 1514)
        self.assertEqual(len(generated['sources']), 1510)
        self.assertEqual(len(files) + 1, 1521)
        self.assertEqual(generated['selected_owners'], [0, 49, 51, 621, 775, 1450, 1499])
        self.assertLessEqual(sum(map(len, files.values())), launch.t.MAX_PAYLOAD)

    def test_one_current_ssh_no_retry_and_fresh_namespace(self):
        tree = ast.parse((HERE / 'launch_once.py').read_text())
        calls = [node for node in ast.walk(tree) if isinstance(node, ast.Call)
                 and isinstance(node.func, ast.Attribute) and isinstance(node.func.value, ast.Name)
                 and node.func.value.id == 'subprocess' and node.func.attr == 'run']
        self.assertEqual(len(calls), 1)
        self.assertEqual(launch.SSH[-2], 'ubuntu@16.171.5.14')
        for flag in ('StrictHostKeyChecking=yes', 'ConnectionAttempts=1', 'HostKeyAlias=13.48.56.68'):
            self.assertIn(flag, launch.SSH)
        self.assertEqual(remote.NAMESPACE, '/home/ubuntu/qeq-resident-pcg-grid50x30-20260916-compile-v1')

    def test_direct_prior_receipt_and_ack_only(self):
        with patch.object(launch.subprocess, 'run', side_effect=AssertionError('No network')):
            result = launch.prior()
        self.assertEqual(result['receipt_sha256'], launch.PRIOR_RECEIPT)
        self.assertEqual(result['job'], 'resident-arithmetic-engine-compile-v1-20260915')

    def test_one_compiler_and_no_runtime_or_old_geometry_gate(self):
        raw = (HERE / 'remote_once.py').read_text()
        calls = [node for node in ast.walk(ast.parse(raw)) if isinstance(node, ast.Call)
                 and isinstance(node.func, ast.Attribute) and isinstance(node.func.value, ast.Name)
                 and node.func.value.id == 'support' and node.func.attr == 'command']
        self.assertEqual(len(calls), 1)
        self.assertEqual(calls[0].args[2].value, 360)
        for token in ('SdkRuntime', 'ObjectCollector', 'elf_gate', 'selected_elf_gate'):
            self.assertNotIn(token, raw)
        self.assertIn('PASS_COMPILER_EXIT_ONLY_UNQUALIFIED', raw)

    def test_bounds_and_bootstrap_preserve_custody(self):
        self.assertEqual(remote.BOUNDS, dict(compile_seconds=360, runner_seconds=540,
                                             outer_seconds=600, transport_seconds=780))
        code = launch.bootstrap()
        self.assertIn('child.wait(timeout=600)', code)
        self.assertIn("labels in ([],['compile'])", code)
        self.assertIn("operation['runtime_sessions_requested']==0", code)
        self.assertIn("('cslc','ld.lld','simfab','simulator','apptainer','singularity')", code)
        self.assertNotIn("guard+['received'", code)
        self.assertLess(code.index("guard+['begin',job]"), code.index('root.mkdir(mode=0o700)'))
        self.assertIn('len(files)<=4096', code)

    def test_pending_or_wrong_prior_receipt_rejected(self):
        code = launch.bootstrap()
        start = code.index("need(all(v['phase']=='received'")
        end = code.index('oldroot=P(prior_namespace)')
        for phase, receipt, valid in [('received', launch.PRIOR_RECEIPT, True),
                                      ('active', launch.PRIOR_RECEIPT, False), ('received', 'f'*64, False)]:
            scope = dict(need=remote.need, state={'state': {'jobs': {launch.PRIOR_JOB:
                         dict(phase=phase, receipt_sha256=receipt)}}},
                         prior_job=launch.PRIOR_JOB, prior_receipt=launch.PRIOR_RECEIPT)
            if valid:
                exec(code[start:end], scope)
            else:
                with self.assertRaises(ValueError):
                    exec(code[start:end], scope)


if __name__ == '__main__':
    unittest.main()
