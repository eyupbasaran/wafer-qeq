"""Source and fail-closed tests only. Never assemble even synthetic admission."""
import ast
import hashlib
from pathlib import Path
import socket
import subprocess
import unittest
from unittest.mock import patch

with patch.object(socket, 'socket', side_effect=AssertionError('NO NETWORK')), \
     patch.object(subprocess, 'Popen', side_effect=AssertionError('NO PROCESS')):
    import assemble as a


class SourceTests(unittest.TestCase):
    def setUp(self):
        self.source = a.adapted_source()
        self.tree = ast.parse(self.source)
        self.fn = {n.name: n for n in self.tree.body if isinstance(n, ast.FunctionDef)}
        self.body = ast.unparse(self.fn['assemble'])

    def test_01_exact_parent_and_inherited_readonly_helpers(self):
        raw = a._PARENT.read_bytes()
        self.assertEqual(hashlib.sha256(raw).hexdigest(), a._PARENT_SHA)
        parent = {n.name: n for n in ast.parse(raw).body if isinstance(n, ast.FunctionDef)}
        for name in ('need', 'ident', 'raw', 'inventory', 'load'):
            self.assertEqual(ast.dump(self.fn[name]), ast.dump(parent[name]), name)

    def test_02_explicit_policy_and_external_identity_arguments(self):
        self.assertEqual([x.arg for x in self.fn['assemble'].args.args],
                         ['output', 'policy', 'compile_root', 'static_path', 'static_sha', 'receipt_sha', 'ack_sha'])
        self.assertIn("type(policy) is int and policy in (0, 1)", self.body)
        self.assertIn('adapter.configure(policy)', self.body)
        self.assertIn("contract.params(policy)", self.body)
        self.assertIn('contract.check_admission(result, policy)', self.body)

    def test_03_retrieval_receipt_closedtree_and_single_compile_retained(self):
        for text in ('ack_module.verify(compile_root)', 'prepared == verified_preparation',
                     "inventory(returned) == {**receipt['files']",
                     "operation['compile_invocations'] == 1", "operation['runtime_sessions_requested'] == 0",
                     "operation['automatic_retry'] is False", "operation['cleanup'] is False",
                     "process['descendants_after_leader_exit'] == []"):
            self.assertIn(text, self.body)

    def test_04_actual_ack_stdout_remote_source_intent_retained(self):
        for text in ("ack == json.loads(raw(ack_dir / 'stdout.txt'))", "transport['ssh_known_terminated'] is True",
                     "transport['ssh_processes_requested'] == 1", 'shutdown_requested=False',
                     'all_jobs_received=True', 'remote_evidence_modified=False',
                     "raw(ack_dir / 'remote-source.py') == expected_code",
                     "intent['command'] == control.ssh('13.49.240.46')", "intent['source'] == ident(expected_code)",
                     "intent['timeout_seconds'] == 120"):
            self.assertIn(text, self.body)

    def test_05_new_static_policy_initializers_and_old_limits(self):
        for text in ("'cho105-selective-static-audit-v1'", "static['abi'] == 30",
                     "static['accumulation_policy'] == policy", "static['compiler_params'] == manifest['params']",
                     "static['stored_compute_images'] == 35", "static['stored_auxiliary_images'] == 14",
                     "static['initialized_matrix_objects'] == 315", "static['matrix_bytes_checked'] == 67410",
                     "static['arith_status_objects'] == 35", "static['arith_status_bytes_per_image'] == 32",
                     "static['all_arith_status_initializers_zero'] is True",
                     "static['runtime_admitted'] is False", "static['compiled_scalar_arithmetic_qualified'] is False"):
            self.assertIn(text, self.body)

    def test_06_actual_memory_joins_and_reserve_not_old_fixed_size(self):
        self.assertNotIn('42032', self.source)
        for text in ("operation['static_memory_end'] == static['max_low_memory_end']",
                     "operation['max_low_load_end'] == static['max_low_load_end']",
                     "0 < static['max_low_memory_end'] <= 48128", "0 < static['max_low_load_end'] <= 48128"):
            self.assertIn(text, self.body)

    def test_07_new_source_admission_complete_inventory(self):
        for text in ("source['source_manifest_sha256_by_policy']", "source['matrix_nnz'] == 4239",
                     "sources == source['common_source_inventory']", "candidate['policy_id'] == policy",
                     "build == static['build_inventory']", "sources == static['source_inventory'] == candidate['sources']",
                     "'cho105-sdk-selective-compile-admission-v1'", 'accumulation_policy=policy'):
            self.assertIn(text, self.body)

    def test_08_no_reference_loading_or_new_host_data(self):
        paths = [n.value for n in ast.walk(self.tree) if isinstance(n, ast.Constant) and isinstance(n.value, str)]
        self.assertFalse(any('reference.npz' in x or 'host-matrix.npz' in x for x in paths))
        self.assertIn("manifest['runtime_inputs_packaged'] is False", self.body)
        self.assertIn("('input_archive_sha256', 'inputs.npz')", self.body)
        self.assertIn("('matrix_archive_sha256', 'matrix-arrays.npz')", self.body)

    def test_09_publication_after_all_custody_and_contract_checks(self):
        boundary = self.body.index('output.mkdir()')
        for text in ('contract.check_admission(result, policy)', "raw(path) == blobs[name]",
                     "raw(ack_dir / 'remote-source.py') == expected_code"):
            self.assertLess(self.body.index(text), boundary)
        self.assertIn("(output / name).open('xb')", self.body)
        self.assertIn("(output / 'admission.json').open('x'", self.body)

    def test_10_no_action_capability_called(self):
        calls = {n.func.attr for n in ast.walk(self.fn['assemble']) if isinstance(n, ast.Call) and isinstance(n.func, ast.Attribute)}
        self.assertFalse(calls & {'launch', 'collect', 'acknowledge', 'run_once', 'Popen', 'run', 'prepare'})
        self.assertIn('verify', calls)
        self.assertIn('prepared', calls)

    def test_11_wrong_typed_policy_rejected_before_evidence_or_writes(self):
        with patch.object(a, 'raw', side_effect=AssertionError('NO EVIDENCE ACCESS')):
            for bad in (True, False, -1, 2, '0', None):
                with self.assertRaisesRegex(ValueError, 'Explicit typed expected policy'):
                    a.assemble(Path('unused'), bad, Path('unused'), Path('unused'), '0'*64, '1'*64, '2'*64)

    def test_12_unfrozen_producer_and_bad_external_pins_reject_early(self):
        with patch.object(a, 'raw', side_effect=AssertionError('NO EVIDENCE ACCESS')):
            with patch.dict(a.FIXED_PINS, static_producer=None):
                with self.assertRaisesRegex(ValueError, 'Frozen external evidence'):
                    a.assemble(Path('unused'), 0, Path('unused'), Path('unused'), '0'*64, '1'*64, '2'*64)
            for bad in ('x'*64, '', 'A'*64, True):
                with self.assertRaisesRegex(ValueError, 'Frozen external evidence'):
                    a.assemble(Path('unused'), 0, Path('unused'), Path('unused'), bad, '1'*64, '2'*64)


if __name__ == '__main__':
    with patch.object(socket, 'socket', side_effect=AssertionError('NO NETWORK')), \
         patch.object(subprocess, 'Popen', side_effect=AssertionError('NO PROCESS')):
        unittest.main(verbosity=2)
