"""Local-only source rejection, received-guard and one-compile regressions."""
import ast
import copy
import importlib.util
import json
from pathlib import Path
import unittest
from unittest.mock import patch

HERE = Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location('vector_outline_launch_under_test', HERE / 'launch_once.py')
launch = importlib.util.module_from_spec(spec)
spec.loader.exec_module(launch)
remote = launch.remote


def source_fixture():
    old = (launch.SOURCE_PARENT / 'retrieved/pilot/source/kernel.csl').read_bytes()
    current = old
    for before in remote.BEFORE:
        current = current.replace(before, b'noinline ' + before, 1)
    originals = {'kernel.csl': old, **{f'matrix-{i}.csl': b'unchanged' for i in range(1009)}}
    parent = {n: remote.item(v) for n, v in originals.items()}
    values = dict(originals, **{'kernel.csl': current})
    source = {n: remote.item(v) for n, v in values.items()}
    assertions = {n: True for n in ('only_kernel_changed', 'reverse_keyword_restores_parent',
        'kernel_restored_byte_identical', 'layout_and_stubs_unchanged', 'all_1000_matrix_modules_unchanged',
        'selected_owners_unchanged', 'abi_unchanged', 'protocol_hooks_unchanged')}
    generated = dict(schema='resident-pcg-vector-outline-source-v1',
        status='PASS_SOURCE_ONLY_THREE_KEYWORD_ABLATION_NOT_COMPILED', assertions=assertions,
        source_files=source, parent_source_files=parent, output_kernel=source['kernel.csl'],
        lineage=dict(paired_receipt=dict(sha256=remote.SOURCE_RECEIPT)),
        change=dict(functions=list(remote.FUNCTIONS), inserted_bytes=27),
        compiler_invocations=0, runtime_sessions=0, network_connections=0,
        selected_owners=[0, 41, 519, 999], width=40, height=25, assignments=1000,
        stub_assignments=996, stub_grid_must_never_run=True)
    files = {'pilot/source/' + n: v for n, v in values.items()}
    files['parent-source-inventory.json'] = json.dumps(parent).encode()
    files['generation-manifest.json'] = json.dumps(generated).encode()
    return dict(files={'pilot/source/' + n: pin for n, pin in source.items()}), files, generated


class SourceTests(unittest.TestCase):
    def setUp(self):
        self.m, self.files, self.generated = source_fixture()

    def check(self):
        return remote.validate_source(self.m, launch.PayloadView(self.files))

    def manifest(self):
        self.files['generation-manifest.json'] = json.dumps(self.generated).encode()

    def change_kernel(self, raw):
        self.files['pilot/source/kernel.csl'] = raw
        pin = remote.item(raw)
        self.m['files']['pilot/source/kernel.csl'] = pin
        self.generated['source_files']['kernel.csl'] = pin
        self.generated['output_kernel'] = pin
        self.manifest()

    def test_exact_three_prefixes_pass(self):
        self.check()

    def test_changed_matrix_rejected(self):
        self.files['pilot/source/matrix-1.csl'] = b'changed'
        with self.assertRaises(ValueError):
            self.check()

    def test_extra_kernel_edit_rejected_despite_rehashed_candidate(self):
        self.change_kernel(self.files['pilot/source/kernel.csl'] + b'\n// extra edit\n')
        with self.assertRaisesRegex(ValueError, 'original kernel'):
            self.check()

    def test_missing_prefix_rejected(self):
        raw = self.files['pilot/source/kernel.csl'].replace(b'noinline ' + remote.BEFORE[1], remote.BEFORE[1], 1)
        self.change_kernel(raw)
        with self.assertRaisesRegex(ValueError, 'Exactly three'):
            self.check()

    def test_accumulated_reduce_prefix_rejected(self):
        raw = self.files['pilot/source/kernel.csl'].replace(b'fn pilot_reduce(', b'noinline fn pilot_reduce(', 1)
        self.change_kernel(raw)
        with self.assertRaisesRegex(ValueError, 'Exactly three'):
            self.check()

    def test_wrong_third_function_rejected(self):
        raw = self.files['pilot/source/kernel.csl'].replace(b'noinline ' + remote.BEFORE[2], remote.BEFORE[2], 1)
        raw = raw.replace(b'fn pilot_reduce(', b'noinline fn pilot_reduce(', 1)
        self.change_kernel(raw)
        with self.assertRaisesRegex(ValueError, 'outlined definition'):
            self.check()

    def test_function_list_rejected(self):
        self.generated['change']['functions'] = ['pilot_inspect', 'pilot_add', 'pilot_sub']
        self.manifest()
        with self.assertRaises(ValueError):
            self.check()

    def test_insertion_count_rejected(self):
        self.generated['change']['inserted_bytes'] = 18
        self.manifest()
        with self.assertRaises(ValueError):
            self.check()

    def test_missing_source_rejected(self):
        del self.m['files']['pilot/source/matrix-1.csl']
        with self.assertRaises(ValueError):
            self.check()

    def test_false_assertion_rejected(self):
        self.generated['assertions']['abi_unchanged'] = False
        self.manifest()
        with self.assertRaises(ValueError):
            self.check()

    def test_guard_receipt_not_source_parent(self):
        self.generated['lineage']['paired_receipt']['sha256'] = remote.PRIOR_RECEIPT
        self.manifest()
        with self.assertRaisesRegex(ValueError, 'paired source'):
            self.check()

    def test_changed_parent_inventory_rejected(self):
        self.generated['parent_source_files']['matrix-1.csl'] = remote.item(b'changed')
        self.manifest()
        with self.assertRaises(ValueError):
            self.check()

    def test_nonlocal_generation_rejected(self):
        self.generated['network_connections'] = 1
        self.manifest()
        with self.assertRaises(ValueError):
            self.check()

    def test_grid_execution_claim_rejected(self):
        self.generated['stub_grid_must_never_run'] = False
        self.manifest()
        with self.assertRaisesRegex(ValueError, 'non-executable'):
            self.check()

    def test_changed_selected_owner_rejected(self):
        self.generated['selected_owners'][-1] = 998
        self.manifest()
        with self.assertRaisesRegex(ValueError, 'non-executable'):
            self.check()


class GuardTests(unittest.TestCase):
    def check_state(self, jobs):
        code = launch.bootstrap()
        start = code.index("need(all(v['phase']=='received'")
        end = code.index('oldroot=P(prior_namespace)')
        exec(code[start:end], dict(need=remote.need, state={'state': {'jobs': jobs}},
                                  prior_job=launch.PRIOR_JOB, prior_receipt=remote.PRIOR_RECEIPT))

    def jobs(self):
        return {launch.PRIOR_JOB: dict(phase='received', receipt_sha256=remote.PRIOR_RECEIPT),
                'older': dict(phase='received', receipt_sha256='a' * 64)}

    def test_received_prior_passes(self):
        self.check_state(self.jobs())

    def test_awaiting_prior_rejected(self):
        jobs = self.jobs()
        jobs[launch.PRIOR_JOB]['phase'] = 'awaiting_results'
        with self.assertRaises(ValueError):
            self.check_state(jobs)

    def test_other_pending_rejected(self):
        jobs = self.jobs()
        jobs['other'] = dict(phase='active')
        with self.assertRaises(ValueError):
            self.check_state(jobs)

    def test_wrong_remote_receipt_rejected(self):
        jobs = self.jobs()
        jobs[launch.PRIOR_JOB]['receipt_sha256'] = 'f' * 64
        with self.assertRaises(ValueError):
            self.check_state(jobs)

    def test_missing_prior_rejected(self):
        with self.assertRaises(ValueError):
            self.check_state({})

    def test_begin_before_write_no_received_mutation(self):
        code = launch.bootstrap()
        self.assertLess(code.index("guard+['begin',job]"), code.index('root.mkdir(mode=0o700)'))
        self.assertNotIn("guard+['received'", code)
        self.assertIn("started['state']['requested'] is False", code)
        self.assertIn('All preserved jobs unchanged', code)
        self.assertIn('digest(oldreceipt)==prior_receipt', code)


class ScopeTests(unittest.TestCase):
    def test_received_local_prior_reverified_without_network(self):
        with patch.object(launch.subprocess, 'run', side_effect=AssertionError('No network')):
            prior = launch.prior()
        self.assertEqual(prior['receipt'], remote.PRIOR_RECEIPT)
        self.assertEqual(prior['job'], launch.PRIOR_JOB)

    def test_original_source_reverified_without_network(self):
        with patch.object(launch.subprocess, 'run', side_effect=AssertionError('No network')):
            parent = launch.source_parent()
        self.assertEqual(parent['remote_namespace'], '/home/ubuntu/qeq-resident-pcg-memory-probe-20260914-paired-v1')

    def test_exact_original_verifier_reused(self):
        self.assertEqual(launch.original_verify_return().__name__, 'verify_return')
        self.assertEqual(launch.t.sha(launch.PRIOR_LAUNCH.read_bytes()), launch.PRIOR_LAUNCH_SHA)

    def test_actual_candidate_review_only(self):
        with patch.object(launch.subprocess, 'run', side_effect=AssertionError('No network')):
            files, prior, generated = launch.payload(HERE / 'candidate-v1')
        self.assertEqual(generated['change']['functions'], remote.FUNCTIONS)
        self.assertEqual(len([n for n in files if n.startswith('pilot/source/')]), 1010)
        self.assertEqual(files['pilot/source/kernel.csl'].count(b'noinline fn '), 3)
        self.assertEqual(prior['receipt'], remote.PRIOR_RECEIPT)

    def test_one_compiler_no_runtime_call(self):
        raw = (HERE / 'remote_once.py').read_text()
        calls = [n for n in ast.walk(ast.parse(raw)) if isinstance(n, ast.Call)
                 and isinstance(n.func, ast.Attribute) and isinstance(n.func.value, ast.Name)
                 and n.func.value.id == 'support' and n.func.attr == 'command']
        self.assertEqual(len(calls), 1)
        self.assertEqual(calls[0].args[2].value, 240)
        self.assertNotIn('SdkRuntime', raw)
        self.assertNotIn('subprocess.', raw)

    def test_one_ssh_and_pinned_fresh_ip(self):
        raw = (HERE / 'launch_once.py').read_text()
        calls = [n for n in ast.walk(ast.parse(raw)) if isinstance(n, ast.Call)
                 and isinstance(n.func, ast.Attribute) and isinstance(n.func.value, ast.Name)
                 and n.func.value.id == 'subprocess' and n.func.attr == 'run']
        self.assertEqual(len(calls), 1)
        self.assertEqual(launch.SSH[-2], 'ubuntu@13.60.240.29')
        self.assertEqual(launch.paired.SSH[-2], 'ubuntu@13.60.206.150')
        for value in ('ConnectionAttempts=1', 'StrictHostKeyChecking=yes', 'HostKeyAlias=13.48.56.68'):
            self.assertIn(value, launch.SSH)

    def test_exact_compile_only_bootstrap(self):
        code = launch.bootstrap()
        self.assertIn("labels in ([],['pilot'])", code)
        self.assertIn("operation['runtime_sessions_requested']==0", code)
        self.assertIn('child.wait(timeout=480)', code)
        self.assertIn('time.time()+540<deadline_epoch', code)
        self.assertIn('len(files)<=4096', code)
        self.assertIn("('cslc','ld.lld','simfab','simulator','apptainer','singularity')", code)

    def test_exact_bounds_and_session_deadline(self):
        self.assertEqual(remote.BOUNDS, dict(compile_seconds=240, runner_seconds=420,
                                            outer_seconds=480, transport_seconds=660))
        self.assertEqual(launch.SESSION_DEADLINE_EPOCH, 1789478100)
        self.assertEqual(launch.SESSION_DEADLINE_UTC, '2026-09-15T13:15:00Z')

    def test_expired_session_stops_before_payload_and_network(self):
        with patch.object(launch.time, 'time', return_value=launch.SESSION_DEADLINE_EPOCH + 1), \
             patch.object(launch, 'payload', side_effect=AssertionError('No preparation after deadline')), \
             patch.object(launch.subprocess, 'run', side_effect=AssertionError('No network')):
            with self.assertRaisesRegex(ValueError, 'session time'):
                launch.launch(HERE / 'candidate-v1', HERE / 'compile-v1')

    def test_second_trial_not_authorized_by_this_launcher(self):
        with self.assertRaisesRegex(ValueError, 'Only fresh compile-v1'):
            launch.launch(HERE / 'candidate-v1', HERE / 'compile-v2')


if __name__ == '__main__':
    unittest.main()
