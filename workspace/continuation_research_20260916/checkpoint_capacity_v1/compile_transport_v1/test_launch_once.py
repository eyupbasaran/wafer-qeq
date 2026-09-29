"""Offline capacity-source and one-compiler custody checks; never connects."""
import ast
import copy
import importlib.util
import json
from pathlib import Path
import unittest
from unittest.mock import patch

HERE = Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location('capacity_compile_under_test', HERE / 'launch_once.py')
launch = importlib.util.module_from_spec(spec)
spec.loader.exec_module(launch)
remote = launch.remote
CANDIDATE = HERE.parent / 'candidate-selected-v1'


class CandidateTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.raw = (CANDIDATE / 'manifest.json').read_bytes()
        cls.frozen = json.loads(cls.raw)
        cls.contents = {name: (CANDIDATE / name).read_bytes() for name in cls.frozen['files']}

    def setUp(self):
        self.files = dict(self.contents)
        self.g = copy.deepcopy(self.frozen)

    def check_modified(self):
        raw = json.dumps(self.g).encode()
        with patch.object(remote, 'CANDIDATE_MANIFEST_SHA', remote.item(raw)['sha256']):
            return remote.validate_candidate(self.files, raw)

    def test_actual_frozen_candidate(self):
        self.assertEqual(remote.validate_candidate(self.files, self.raw), self.g)
        self.assertEqual(len(self.g['sources']), 1510)
        self.assertEqual(len(self.g['files']), 1514)

    def test_changed_manifest_pin_rejected_first(self):
        with patch.object(remote, 'CANDIDATE_MANIFEST_SHA', 'f' * 64):
            with self.assertRaisesRegex(ValueError, 'reviewed Hq capacity'):
                remote.validate_candidate(self.files, self.raw)

    def test_changed_actual_byte_rejected(self):
        self.files['source/kernel.csl'] += b'\n'
        with self.assertRaisesRegex(ValueError, 'outer candidate'):
            self.check_modified()

    def test_rehashed_outer_does_not_bypass_inner_inventory(self):
        name = 'kernel.csl'
        self.files['source/' + name] += b'\n'
        pin = remote.item(self.files['source/' + name])
        self.g['files']['source/' + name] = self.g['sources'][name] = pin
        with self.assertRaisesRegex(ValueError, 'Inner source'):
            self.check_modified()

    def test_exact_owner_1249_is_required(self):
        self.g['selected_owners'].remove(1249)
        with self.assertRaisesRegex(ValueError, 'eight selected'):
            self.check_modified()

    def test_stub_grid_execution_rejected(self):
        self.g['stub_grid_must_never_run'] = False
        with self.assertRaisesRegex(ValueError, 'stub grid'):
            self.check_modified()

    def test_static_endpoint_cannot_be_relaxed(self):
        self.g['static_limit_bytes'] = 49152
        with self.assertRaisesRegex(ValueError, 'endpoint policy'):
            self.check_modified()

    def test_capacity_or_numerical_claim_rejected(self):
        self.g['numerical_qualification'] = True
        with self.assertRaisesRegex(ValueError, 'No prior fit'):
            self.check_modified()

    def test_changed_parent_support_inventory_rejected(self):
        self.g['parent_source_files']['matrix/pe_1249.csl']['sha256'] = 'f' * 64
        with self.assertRaisesRegex(ValueError, 'reviewed capacity transform'):
            self.check_modified()

    def test_wrong_geometry_rejected(self):
        self.g['geometry']['local_size'] = 3
        with self.assertRaisesRegex(ValueError, '50x30 L2'):
            self.check_modified()

    def test_previous_science_in_source_preparation_rejected(self):
        self.g['runtime_sessions'] = 1
        with self.assertRaisesRegex(ValueError, 'compiler-free'):
            self.check_modified()


class ScopeTests(unittest.TestCase):
    def test_actual_payload_review_is_network_free(self):
        with patch.object(launch.subprocess, 'run', side_effect=AssertionError('No network')):
            files, generated = launch.payload(CANDIDATE)
        self.assertEqual(len(files) + 1, 1521)
        self.assertLess(sum(map(len, files.values())), launch.t.MAX_PAYLOAD)
        self.assertEqual(generated['selected_owners'], remote.SELECTED_OWNERS)
        self.assertEqual(remote.item(files['provenance/source-lineage.json'])['sha256'], remote.LINEAGE_SHA)
        self.assertNotIn('SdkRuntime', files['remote_once.py'].decode())

    def test_unbound_current_runtime_pins_prevent_all_launch_writes_and_network(self):
        with patch.object(launch, 'PRIOR_RECEIPT', ''), patch.object(launch, 'ACK_SHA', ''), \
             patch.object(launch.t, 'regular_bytes', side_effect=AssertionError('No reads before pins')), \
             patch.object(launch.Path, 'mkdir', side_effect=AssertionError('No local writes')), \
             patch.object(launch.subprocess, 'run', side_effect=AssertionError('No network')):
            with self.assertRaisesRegex(ValueError, 'pins are not bound'):
                launch.launch(CANDIDATE)

    def test_one_ssh_and_exact_fresh_namespace(self):
        tree = ast.parse((HERE / 'launch_once.py').read_text())
        calls = [n for n in ast.walk(tree) if isinstance(n, ast.Call)
                 and isinstance(n.func, ast.Attribute) and isinstance(n.func.value, ast.Name)
                 and n.func.value.id == 'subprocess' and n.func.attr == 'run']
        self.assertEqual(len(calls), 1)
        for flag in ('StrictHostKeyChecking=yes', 'ConnectionAttempts=1', 'HostKeyAlias=13.48.56.68'):
            self.assertIn(flag, launch.SSH)
        self.assertEqual(launch.SSH[-2], 'ubuntu@16.171.5.14')
        self.assertEqual(remote.NAMESPACE, '/home/ubuntu/qeq-resident-hq-capacity-selected-20260916-compile-v1')
        self.assertEqual(launch.PRIOR_JOB, 'resident-grid50x30-runtime-v2-20260916')

    def test_single_compiler_240_seconds_and_no_runtime(self):
        raw = (HERE / 'remote_once.py').read_text()
        calls = [n for n in ast.walk(ast.parse(raw)) if isinstance(n, ast.Call)
                 and isinstance(n.func, ast.Attribute) and isinstance(n.func.value, ast.Name)
                 and n.func.value.id == 'support' and n.func.attr == 'command']
        self.assertEqual(len(calls), 1)
        self.assertEqual(calls[0].args[2].value, 240)
        for token in ('SdkRuntime', 'ObjectCollector', 'elf_gate', 'STT_FUNC'):
            self.assertNotIn(token, raw)
        self.assertIn('PASS_COMPILER_EXIT_ONLY_UNQUALIFIED', raw)
        self.assertEqual(remote.BOUNDS, dict(compile_seconds=240, runner_seconds=540,
                                            outer_seconds=600, transport_seconds=780))

    def test_all_received_guard_precedes_first_write_and_keeps_no_ack(self):
        code = launch.bootstrap()
        self.assertLess(code.index("need(all(v['phase']=='received'"), code.index("guard+['begin',job]"))
        self.assertLess(code.index("guard+['begin',job]"), code.index('root.mkdir(mode=0o700)'))
        self.assertIn("('cslc','ld.lld','simfab','simulator','apptainer','singularity')", code)
        self.assertIn('child.wait(timeout=600)', code)
        self.assertIn('len(files)<=4096', code)
        self.assertNotIn("guard+['received'", code)
        self.assertNotIn("guard+['cancel'", code)

    def test_current_active_or_other_pending_job_is_refused(self):
        code = launch.bootstrap()
        start = code.index("need(all(v['phase']=='received'")
        end = code.index('oldroot=P(prior_namespace)')
        for phase, receipt, extra, valid in [('received', 'a'*64, False, True),
                                            ('active', 'a'*64, False, False),
                                            ('awaiting_results', 'a'*64, False, False),
                                            ('received', 'f'*64, False, False),
                                            ('received', 'a'*64, True, False)]:
            jobs = {launch.PRIOR_JOB: dict(phase=phase, receipt_sha256=receipt)}
            if extra:
                jobs['other-active-job'] = dict(phase='active', receipt_sha256=None)
            scope = dict(need=remote.need, state={'state': {'jobs': jobs}},
                         prior_job=launch.PRIOR_JOB, prior_receipt='a'*64)
            if valid:
                exec(code[start:end], scope)
            else:
                with self.assertRaises(ValueError):
                    exec(code[start:end], scope)


class PredecessorTests(unittest.TestCase):
    def setUp(self):
        self.receipt = json.dumps(dict(job=launch.PRIOR_JOB)).encode()
        self.pin = launch.t.sha(self.receipt)
        self.ack = dict(status='PASS_EXACT_RECEIPT_ACKNOWLEDGED', job=launch.PRIOR_JOB,
            receipt_sha256=self.pin, all_jobs_received=True, remote_completion_confirmed=True,
            exact_received_transition_only=True, other_jobs_unchanged=True,
            shutdown_timer_cancelled=True, final_shutdown_requested=False, final_deadline_uptime=None)
        self.status = dict(known_terminated=True, returncode=-9)
        self.proof = dict(receipt_sha256=self.pin,
            operation=dict(compile_invocations=0, runtime_sessions_requested=1, status='FAIL_RUNTIME'))

    def check(self):
        attempt = launch.PRIOR / 'runtime-v2'
        ack_raw = json.dumps(self.ack).encode()
        records = {
            attempt / 'retrieved/retrieval-manifest.json': self.receipt,
            attempt / 'result.json': json.dumps(dict(job=launch.PRIOR_JOB, status='PASS_COMPLETE_RETRIEVAL',
                receipt_sha256=self.pin, operation_returncode=2)).encode(),
            attempt / 'intent.json': b'{"manifest":{}}',
            attempt / 'retrieved/logs/runtime.status.json': json.dumps(self.status).encode(),
            launch.PRIOR / 'acknowledgement-v1/result.json': ack_raw}
        with patch.object(launch, 'PRIOR_RECEIPT', self.pin), \
             patch.object(launch, 'ACK_SHA', launch.t.sha(ack_raw)), \
             patch.object(launch.t, 'regular_bytes', side_effect=lambda p: records[p]), \
             patch.object(launch.t, 'verify_return', return_value=self.proof) as verify, \
             patch.object(launch.subprocess, 'run', side_effect=AssertionError('No network')):
            result = launch.prior()
            verify.assert_called_once()
            return result

    def test_completed_custody_accepts_recorded_runtime_failure(self):
        self.assertEqual(self.check()['receipt_sha256'], self.pin)

    def test_unknown_runtime_termination_rejected(self):
        self.status['known_terminated'] = False
        with self.assertRaisesRegex(ValueError, 'known terminated'):
            self.check()

    def test_unconfirmed_acknowledgment_rejected(self):
        self.ack['remote_completion_confirmed'] = False
        with self.assertRaisesRegex(ValueError, 'custody closed'):
            self.check()

    def test_acknowledgment_cannot_hide_active_shutdown(self):
        self.ack['final_shutdown_requested'] = True
        with self.assertRaisesRegex(ValueError, 'custody closed'):
            self.check()


if __name__ == '__main__':
    unittest.main()
