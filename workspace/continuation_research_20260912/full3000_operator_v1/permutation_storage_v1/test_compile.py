"""Bounded local candidate/transport regressions. All process calls are mocked."""
import ast
import copy
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

HERE = Path(__file__).resolve().parent
BASE = HERE.parent
sys.path.insert(0, str(BASE))
import permutation_compile_once as launcher
import runtime_once as transport
from permutation_storage_v1 import elf_initializers as inspector
from permutation_storage_v1 import input_gate as gate


class CandidateCompileTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.semantic = gate.qualify_candidate(launcher.PROJECT)
        cls.prior = launcher.verify_prior()
        cls.initializer = json.loads((launcher.PROJECT / 'initializer-manifest.json').read_text())
        with (HERE / 'semantic-check-v1.json').open('x', encoding='utf8') as f:
            json.dump(cls.semantic, f, indent=2)
        print(json.dumps(dict(status=cls.semantic['status'], input_archive=cls.semantic['input_archive'],
              coefficient_bits_checked=cls.semantic['coefficient_bits_checked'],
              vector_bits_checked=cls.semantic['vector_bits_checked'],
              source_files=len(cls.semantic['source_files']), prior=cls.prior), indent=2), flush=True)

    def test_actual_coefficient_permutation_and_source_gate(self):
        self.assertEqual(self.semantic['status'], 'PASS_INDEPENDENT_PERMUTATION_COMPILE_INPUT_GATE')
        self.assertEqual(self.semantic['coefficient_bits_checked'], 1259670)
        self.assertEqual(self.semantic['vector_bits_checked'], 6000)
        self.assertEqual(self.semantic['unique_tile_payloads'], 1000)
        self.assertEqual(self.semantic['logical_elements_checked'], 3108000)
        self.assertEqual(self.semantic['matrix_bytes_checked'], 8976000)
        self.assertNotEqual(inspector.INPUT_SHA, transport.INPUT_SHA)
        self.assertEqual(len(inspector.verify_manifest(self.initializer)), 1000)

    def test_exact_specialization_rejects_other_input_capacity_and_aliases(self):
        for field, value in (('seed', 1), ('schema', 'full3000-public-csl-preloaded-matrix-v1'),
                             ('logical_elements_checked', 4678000), ('matrix_bytes_checked', 13686000),
                             ('capacities', dict(max_local_nnz=2165, max_local_nnz_cols=75, max_local_nnz_rows=120)),
                             ('input_archive', dict(bytes=5405060, sha256=transport.INPUT_SHA))):
            with self.subTest(field=field):
                altered = copy.deepcopy(self.initializer); altered[field] = value
                with self.assertRaises(ValueError): inspector.verify_manifest(altered)
        self.assertEqual(inspector.canonical_matrix_symbol('$$csl_base_address$$32$$y_rows_init_buf'), 'y_rows_init_buf')
        self.assertIsNone(inspector.canonical_matrix_symbol('$$csl_base_address$$32$$y_rows_init_bufX'))

    def test_freeze_no_clobber_and_complete_semantic_bindings(self):
        with tempfile.TemporaryDirectory() as td:
            attempt = Path(td) / 'permutation-compile-v999'
            with patch.object(launcher, 'verify_prior', return_value=self.prior), \
                 patch.object(launcher, 'check_candidate', return_value=self.semantic), \
                 patch.object(transport, 'pack', return_value=b'no-execution synthetic archive'):
                _, manifest, _ = launcher.freeze(attempt)
                self.assertEqual(manifest['input_arrays_sha256'], inspector.INPUT_SHA)
                self.assertEqual(manifest['input_archive'], self.initializer['input_archive'])
                self.assertEqual(manifest['params']['max_local_nnz'], 1380)
                self.assertEqual(manifest['runtime_sessions'], 0)
                self.assertEqual(manifest['compile_invocations'], 1)
                self.assertIn('provenance/candidate-semantic-gate.json', manifest['files'])
                self.assertFalse(json.loads((attempt / 'intent.json').read_text())['arm_shutdown'])
                with self.assertRaises(FileExistsError): launcher.freeze(attempt)

    def test_stale_semantic_source_or_permutation_binding_rejects_before_write(self):
        for key in ('source_files', 'permutation_archive', 'initializer_manifest', 'input_archive'):
            with self.subTest(key=key), tempfile.TemporaryDirectory() as td:
                altered = copy.deepcopy(self.semantic)
                altered[key] = {'bytes': 1, 'sha256': 'f' * 64}
                attempt = Path(td) / 'permutation-compile-v999'
                with patch.object(launcher, 'verify_prior', return_value=self.prior), \
                     patch.object(launcher, 'check_candidate', return_value=altered), \
                     patch.object(launcher.subprocess, 'run') as process:
                    with self.assertRaises(ValueError): launcher.freeze(attempt)
                    self.assertFalse(attempt.exists()); process.assert_not_called()

    def test_single_failed_or_timed_out_transport_never_retries(self):
        for outcome in ('failure', 'timeout'):
            with self.subTest(outcome=outcome), tempfile.TemporaryDirectory() as td:
                attempt = Path(td) / 'permutation-compile-v999'
                manifest = dict(remote_namespace='/unused/synthetic', deadline_epoch=1, files={})

                def freeze(*args):
                    attempt.mkdir()
                    return b'synthetic', manifest, self.prior

                fake = (subprocess.CompletedProcess(args=[], returncode=255) if outcome == 'failure'
                        else subprocess.TimeoutExpired(cmd='MOCK SSH', timeout=1800))
                kw = dict(return_value=fake) if outcome == 'failure' else dict(side_effect=fake)
                with patch.object(launcher, 'freeze', side_effect=freeze), \
                     patch.object(launcher.subprocess, 'run', **kw) as calls, patch('builtins.print'):
                    self.assertEqual(launcher.launch(attempt), 2)
                    self.assertEqual(calls.call_count, 1)
                    self.assertEqual(calls.call_args.kwargs['timeout'], 1800)
                record = json.loads((attempt / 'result.json').read_text())
                self.assertFalse(record['arm_shutdown'])
                self.assertFalse(record['acknowledge_current_guard'])
                self.assertFalse(record['automatic_retry'])

    def test_compile_only_runner_and_guard_handoff_contract(self):
        code = launcher.bootstrap(); compile(code, 'candidate-bootstrap', 'exec')
        self.assertLess(code.index("guard+['begin',job]"), code.index("guard+['received',prior_job"))
        self.assertNotIn("guard+['received',job", code)
        self.assertIn("operation['runtime_sessions_requested']==0", code)
        self.assertIn("operation['scientific_entrypoints']==0", code)
        self.assertIn("['known_terminated'] is True,'Compiler custody'", code)
        source = (BASE / 'permutation_compile_remote.py').read_text()
        compile(source, 'candidate-remote', 'exec')
        self.assertEqual(source.count("support.command('compile'"), 1)
        self.assertNotIn("support.command('runtime'", source)
        self.assertNotIn('SdkRuntime', source)
        self.assertIn("memory['stored_compute_images'] == 1000", source)
        self.assertIn('inspect_initializers(ROOT', source)
        self.assertIn('static_memory_end_change_bytes', source)
        tree = ast.parse(source)
        params = next(n.value for n in tree.body if isinstance(n, ast.Assign)
                      and isinstance(n.targets[0], ast.Name) and n.targets[0].id == 'PARAMS')
        self.assertEqual({k.arg: ast.literal_eval(k.value) for k in params.keywords}, launcher.PARAMS)


if __name__ == '__main__':
    print(json.dumps(dict(test_sources={str(p.relative_to(BASE)): gate.identity(p.read_bytes()) for p in (
          Path(__file__), BASE / 'permutation_compile_once.py', BASE / 'permutation_compile_remote.py',
          HERE / 'elf_initializers.py', HERE / 'input_gate.py')}), indent=2), flush=True)
    unittest.main(verbosity=2)
