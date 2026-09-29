"""Local-only exact-two-file mutation and guarded compile-scope regressions."""
import ast
import copy
import importlib.util
import json
from pathlib import Path
import unittest
from unittest.mock import patch

HERE = Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location('ordinary_launch_under_test', HERE / 'launch_once.py')
launch = importlib.util.module_from_spec(spec)
spec.loader.exec_module(launch)
remote = launch.remote


class SourceTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        with patch.object(launch.subprocess, 'run', side_effect=AssertionError('Network forbidden')):
            cls.base_files, cls.prior, cls.base_generated = launch.payload(HERE / 'candidate-v1')

    def setUp(self):
        self.files = dict(self.base_files)
        self.generated = copy.deepcopy(self.base_generated)
        self.m = dict(files={n: remote.item(raw) for n, raw in self.files.items()})

    def manifest(self):
        self.files['generation-manifest.json'] = json.dumps(self.generated).encode()

    def check(self):
        return remote.validate_source(self.m, launch.PayloadView(self.files))

    def change_file(self, name, raw):
        self.files['pilot/source/' + name] = raw
        pin = remote.item(raw)
        self.m['files']['pilot/source/' + name] = pin
        self.generated['source_files'][name] = pin
        if name == 'kernel.csl':
            self.generated['output_kernel'] = pin
        elif name == remote.NATIVE:
            self.generated['output_native'] = pin
        self.manifest()

    def test_exact_two_file_specialization(self):
        self.check()
        self.assertEqual(self.generated['changed_files'], remote.CHANGED)

    def test_each_native_anchor_is_mandatory(self):
        original = self.files['pilot/source/' + remote.NATIVE]
        for before, after in remote.NATIVE_EDITS:
            with self.subTest(anchor=before):
                self.change_file(remote.NATIVE, original.replace(after, before, 1))
                with self.assertRaises(ValueError):
                    self.check()

    def test_q_ready_root_must_be_replaced(self):
        raw = self.files['pilot/source/kernel.csl'].replace(remote.KERNEL_AFTER, remote.KERNEL_BEFORE, 1)
        self.change_file('kernel.csl', raw)
        with self.assertRaises(ValueError):
            self.check()

    def test_q_ready_error_record_must_remain(self):
        raw = self.files['pilot/source/kernel.csl'].replace(remote.KERNEL_AFTER, b'        finish_body();\n', 1)
        self.change_file('kernel.csl', raw)
        with self.assertRaises(ValueError):
            self.check()

    def test_no_extra_native_edit_even_rehashed(self):
        self.change_file(remote.NATIVE, self.files['pilot/source/' + remote.NATIVE] + b'\n// extra native edit\n')
        with self.assertRaisesRegex(ValueError, 'Exact native source'):
            self.check()

    def test_no_extra_kernel_edit_even_rehashed(self):
        self.change_file('kernel.csl', self.files['pilot/source/kernel.csl'] + b'\n// extra kernel edit\n')
        with self.assertRaisesRegex(ValueError, 'Exact inspect kernel'):
            self.check()

    def test_reset_hq_preservation_enforced_by_byte_reversal(self):
        raw = self.files['pilot/source/' + remote.NATIVE]
        self.assertIn(b'fn reset_hq(', raw)
        self.change_file(remote.NATIVE, raw.replace(b'fn reset_hq(', b'fn changed_reset_hq(', 1))
        with self.assertRaisesRegex(ValueError, 'Exact native source'):
            self.check()

    def test_no_accumulated_scalar_or_vector_flags(self):
        original = self.files['pilot/source/kernel.csl']
        for function in ('pilot_add', 'pilot_mul', 'pilot_sum', 'pilot_dot'):
            with self.subTest(function=function):
                old = ('fn ' + function + '(').encode()
                self.change_file('kernel.csl', original.replace(old, b'noinline ' + old, 1))
                with self.assertRaisesRegex(ValueError, 'only inspect noinline'):
                    self.check()

    def test_any_third_source_change_rejected(self):
        name = next(n for n in self.generated['source_files'] if n not in remote.CHANGED and n.endswith('.csl'))
        self.change_file(name, self.files['pilot/source/' + name] + b'\n')
        with self.assertRaisesRegex(ValueError, 'other 1008'):
            self.check()

    def test_parent_inventory_cannot_be_redefined_to_hide_change(self):
        parent = json.loads(self.files['parent-source-inventory.json'])
        name = next(n for n in parent if n not in remote.CHANGED)
        parent[name] = remote.item(b'changed parent')
        self.files['parent-source-inventory.json'] = json.dumps(parent).encode()
        self.generated['parent_source_files'] = parent
        self.manifest()
        with self.assertRaisesRegex(ValueError, 'complete inspect-parent inventory'):
            self.check()

    def test_generic_native_exception_rejected(self):
        self.generated['changed_files'] = ['kernel.csl']
        self.manifest()
        with self.assertRaises(ValueError):
            self.check()

    def test_mode1_capability_claim_rejected(self):
        self.generated['supported_modes'] = [0, 1]
        self.generated['mode1_supported'] = True
        self.manifest()
        with self.assertRaisesRegex(ValueError, 'capability narrowing'):
            self.check()

    def test_wrong_q_ready_contract_rejected(self):
        self.generated['unsupported_q_ready'] = 'begin_carry'
        self.manifest()
        with self.assertRaises(ValueError):
            self.check()

    def test_wrong_source_receipt_rejected(self):
        self.generated['lineage']['inspect_compile_receipt']['sha256'] = remote.PRIOR_RECEIPT
        self.manifest()
        with self.assertRaisesRegex(ValueError, 'inspect parent'):
            self.check()

    def test_missing_preservation_assertion_rejected(self):
        self.generated['assertions']['reset_poison_and_exports_preserved'] = False
        self.manifest()
        with self.assertRaises(ValueError):
            self.check()

    def test_stub_grid_execution_claim_rejected(self):
        self.generated['stub_grid_must_never_run'] = False
        self.manifest()
        with self.assertRaisesRegex(ValueError, 'non-executable'):
            self.check()


class ScopeTests(unittest.TestCase):
    def test_prior_and_source_receipts_independently_reverified(self):
        with patch.object(launch.subprocess, 'run', side_effect=AssertionError('Network forbidden')):
            old = launch.prior()
            parent = launch.source_parent()
        self.assertEqual(old['receipt'], remote.PRIOR_RECEIPT)
        self.assertEqual(old['job'], 'resident-vector-outline-compile-v1-20260915')
        self.assertEqual(parent['remote_namespace'], '/home/ubuntu/qeq-resident-pcg-outline-inspect-20260914-compile-v1')
        self.assertNotEqual(remote.SOURCE_RECEIPT, remote.PRIOR_RECEIPT)

    def test_original_verifier_remains_exact(self):
        self.assertEqual(launch.original_verify_return().__name__, 'verify_return')
        self.assertEqual(launch.t.sha(launch.PRIOR_LAUNCH.read_bytes()), launch.PRIOR_LAUNCH_SHA)

    def test_one_compiler_with_no_runtime_call(self):
        raw = (HERE / 'remote_once.py').read_text()
        calls = [n for n in ast.walk(ast.parse(raw)) if isinstance(n, ast.Call)
                 and isinstance(n.func, ast.Attribute) and isinstance(n.func.value, ast.Name)
                 and n.func.value.id == 'support' and n.func.attr == 'command']
        self.assertEqual(len(calls), 1)
        self.assertEqual(calls[0].args[2].value, 240)
        self.assertNotIn('SdkRuntime', raw)
        self.assertNotIn('subprocess.', raw)
        self.assertIn('/home/ubuntu/qeq-resident-pcg-ordinary-specialized-20260915-compile-v1', raw)

    def test_one_ssh_current_ip_and_preserved_old_configuration(self):
        raw = (HERE / 'launch_once.py').read_text()
        calls = [n for n in ast.walk(ast.parse(raw)) if isinstance(n, ast.Call)
                 and isinstance(n.func, ast.Attribute) and isinstance(n.func.value, ast.Name)
                 and n.func.value.id == 'subprocess' and n.func.attr == 'run']
        self.assertEqual(len(calls), 1)
        self.assertEqual(launch.SSH[-2], 'ubuntu@13.60.240.29')
        self.assertEqual(launch.paired.SSH[-2], 'ubuntu@13.60.206.150')
        for flag in ('ConnectionAttempts=1', 'StrictHostKeyChecking=yes', 'HostKeyAlias=13.48.56.68'):
            self.assertIn(flag, launch.SSH)

    def test_compile_only_received_guard_and_durable_begin(self):
        code = launch.bootstrap()
        self.assertIn("labels in ([],['pilot'])", code)
        self.assertIn("operation['runtime_sessions_requested']==0", code)
        self.assertIn('child.wait(timeout=480)', code)
        self.assertIn("('cslc','ld.lld','simfab','simulator','apptainer','singularity')", code)
        self.assertNotIn("guard+['received'", code)
        self.assertLess(code.index("guard+['begin',job]"), code.index('root.mkdir(mode=0o700)'))
        self.assertIn("started['state']['requested'] is False", code)
        self.assertIn('All preserved jobs unchanged', code)

    def test_received_state_only_and_exact_receipt(self):
        code = launch.bootstrap()
        start = code.index("need(all(v['phase']=='received'")
        end = code.index('oldroot=P(prior_namespace)')
        for phase, receipt, should_pass in [('received', remote.PRIOR_RECEIPT, True),
                                          ('awaiting_results', remote.PRIOR_RECEIPT, False),
                                          ('received', 'f' * 64, False)]:
            with self.subTest(phase=phase, receipt=receipt):
                ns = dict(need=remote.need, state={'state': {'jobs': {launch.PRIOR_JOB:
                          dict(phase=phase, receipt_sha256=receipt)}}},
                          prior_job=launch.PRIOR_JOB, prior_receipt=remote.PRIOR_RECEIPT)
                if should_pass:
                    exec(code[start:end], ns)
                else:
                    with self.assertRaises(ValueError):
                        exec(code[start:end], ns)

    def test_session_expired_stops_before_payload_or_network(self):
        with patch.object(launch.time, 'time', return_value=launch.SESSION_DEADLINE_EPOCH + 1), \
             patch.object(launch, 'payload', side_effect=AssertionError('No late preparation')), \
             patch.object(launch.subprocess, 'run', side_effect=AssertionError('No network')):
            with self.assertRaisesRegex(ValueError, 'session time'):
                launch.launch(HERE / 'candidate-v1', HERE / 'compile-v1')

    def test_first_trial_only_and_exact_bounds(self):
        with self.assertRaisesRegex(ValueError, 'Only fresh compile-v1'):
            launch.launch(HERE / 'candidate-v1', HERE / 'compile-v2')
        self.assertEqual(remote.BOUNDS, dict(compile_seconds=240, runner_seconds=420,
                                            outer_seconds=480, transport_seconds=660))
        self.assertEqual(launch.SESSION_DEADLINE_EPOCH, 1789478100)


if __name__ == '__main__':
    unittest.main()
