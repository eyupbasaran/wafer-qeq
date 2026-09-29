"""Bounded offline control/custody tests. Never connects or imports the SDK."""
import ast
import copy
import hashlib
import json
from pathlib import Path
import tempfile
import unittest

import control as c


def encoded(value):
    return json.dumps(value, sort_keys=True).encode()


def command(passed=True):
    return dict(status='PASS_COMMAND' if passed else 'FAIL_COMMAND',
                known_terminated=True, returncode=0 if passed else 2,
                timeout=False, trace_limit_exceeded=False, simlog_limit_exceeded=False,
                hostlog_limit_exceeded=False, monitor_error=None, termination=None,
                spawn_error=None, descendants_after_leader_exit=[])


def example(stage='PASS_MICROTEST_READBACK_ONLY'):
    counts = {'FAIL_PREFLIGHT': (0, 0), 'FAIL_COMPILE': (1, 0),
              'FAIL_MEMORY': (1, 0), 'FAIL_RUNTIME': (1, 1),
              'FAIL_POSTRUN': (1, 1), 'PASS_MICROTEST_READBACK_ONLY': (1, 1)}
    count, sessions = counts[stage]
    op = dict(status=stage, compile_invocations=count, runtime_sessions_requested=sessions,
              automatic_retry=False, cleanup=False, full_solver_executed=False,
              numerical_correctness_proven=False, performance_claimed=False)
    records = {}
    if count:
        records['logs/compile.status.json'] = command(stage != 'FAIL_COMPILE')
    if sessions:
        records['logs/runtime.status.json'] = command(stage != 'FAIL_RUNTIME')
    return op, records


class Custody(unittest.TestCase):
    def test_exact_stage_paths_including_failed_science_can_be_delivered(self):
        for stage in ('FAIL_PREFLIGHT', 'FAIL_COMPILE', 'FAIL_MEMORY', 'FAIL_RUNTIME',
                      'FAIL_POSTRUN', 'PASS_MICROTEST_READBACK_ONLY'):
            with self.subTest(stage=stage):
                op, records = example(stage)
                c.validate_custody(op, records.__getitem__)

    def test_compile_and_runtime_counts_are_exact_integers(self):
        for key in ('compile_invocations', 'runtime_sessions_requested'):
            for invalid in (True, False, -1, 2, 1.0, '1', None):
                with self.subTest(key=key, value=invalid):
                    op, records = example(); op[key] = invalid
                    with self.assertRaises((ValueError, TypeError)):
                        c.validate_custody(op, records.__getitem__)

    def test_runtime_before_any_compile_rejected(self):
        op, records = example(); op['compile_invocations'] = 0
        with self.assertRaises(ValueError): c.validate_custody(op, records.__getitem__)

    def test_runtime_after_failed_compile_rejected(self):
        op, records = example('FAIL_RUNTIME')
        records['logs/compile.status.json'] = command(False)
        with self.assertRaises(ValueError): c.validate_custody(op, records.__getitem__)

    def test_stage_counter_contradictions_rejected(self):
        for stage, count, sessions in (
                ('FAIL_PREFLIGHT', 1, 0), ('FAIL_COMPILE', 1, 1),
                ('FAIL_MEMORY', 1, 1), ('FAIL_RUNTIME', 1, 0),
                ('FAIL_POSTRUN', 1, 0), ('PASS_MICROTEST_READBACK_ONLY', 1, 0)):
            with self.subTest(stage=stage, count=count, sessions=sessions):
                op, records = example(); op.update(status=stage,
                    compile_invocations=count, runtime_sessions_requested=sessions)
                with self.assertRaises(ValueError): c.validate_custody(op, records.__getitem__)

    def test_memory_gate_requires_successful_compiler(self):
        op, records = example('FAIL_MEMORY')
        records['logs/compile.status.json'] = command(False)
        with self.assertRaises(ValueError): c.validate_custody(op, records.__getitem__)

    def test_live_or_unknown_termination_rejected(self):
        for label in ('compile', 'runtime'):
            for value in (False, None, 1):
                with self.subTest(label=label, value=value):
                    op, records = example(); records['logs/'+label+'.status.json']['known_terminated'] = value
                    with self.assertRaises(ValueError): c.validate_custody(op, records.__getitem__)

    def test_command_returncode_must_be_integer(self):
        for label in ('compile', 'runtime'):
            for value in (False, None, 0.0, '0'):
                with self.subTest(label=label, value=value):
                    op, records = example(); records['logs/'+label+'.status.json']['returncode'] = value
                    with self.assertRaises(ValueError): c.validate_custody(op, records.__getitem__)

    def test_success_cannot_hide_forced_termination_or_monitor_failure(self):
        bad = {'timeout': True, 'trace_limit_exceeded': True, 'simlog_limit_exceeded': True,
               'hostlog_limit_exceeded': True, 'monitor_error': 'error',
               'spawn_error': 'error', 'termination': {'known_terminated': True},
               'descendants_after_leader_exit': [99999]}
        for label in ('compile', 'runtime'):
            for key, value in bad.items():
                with self.subTest(label=label, field=key):
                    op, records = example(); records['logs/'+label+'.status.json'][key] = value
                    with self.assertRaises(ValueError): c.validate_custody(op, records.__getitem__)

    def test_unknown_operation_status_rejected(self):
        op, records = example(); op['status'] = 'PASS_SCIENCE'
        with self.assertRaises(ValueError): c.validate_custody(op, records.__getitem__)

    def test_missing_invoked_command_record_rejected(self):
        for label in ('compile', 'runtime'):
            op, records = example(); del records['logs/'+label+'.status.json']
            with self.assertRaises(KeyError): c.validate_custody(op, records.__getitem__)


class DerivedControls(unittest.TestCase):
    def test_bootstrap_is_compilable_and_uses_same_custody_gate(self):
        code = c.bootstrap(); compile(code, 'offline-bootstrap', 'exec')
        self.assertIn(c.CUSTODY_SOURCE, code)
        self.assertIn("validate_custody(operation,lambda name:json.loads((root/name).read_text()))", code)
        self.assertLess(code.index('validate_custody(operation,'), code.index("subprocess.run(guard+['finish'"))
        self.assertNotIn("need(operation['compile_invocations']==0", code)

    def test_exact_predecessor_fresh_namespace_and_guard_registration(self):
        code = c.bootstrap()
        self.assertIn("root.parent==P('/home/ubuntu') and not root.exists() and not root.is_symlink()", code)
        self.assertIn("all(v['phase']=='received' for v in state['state']['jobs'].values())", code)
        self.assertIn("state['state']['jobs'].get(prior_job,{}).get('receipt_sha256')==prior_receipt", code)
        self.assertIn("digest(old)==prior_receipt", code)
        self.assertLess(code.index("guard+['begin',job]"), code.index('root.mkdir(mode=0o700)'))
        self.assertIn("'ld.lld'", code)
        self.assertIn('i-05427334d0e0bf830', code)
        self.assertIn("started['state']['requested'] is False", code)
        self.assertIn("started['state']['deadline_uptime'] is None", code)

    def test_short_nested_bounds(self):
        b = c.r.BOUNDS
        self.assertEqual(b['compile_seconds'], 120); self.assertEqual(b['runtime_seconds'], 120)
        self.assertLess(b['compile_seconds']+b['runtime_seconds'], b['runner_seconds'])
        self.assertLess(b['runner_seconds'], b['outer_seconds'])
        self.assertLess(b['outer_seconds'], b['transport_seconds'])
        self.assertLess(b['transport_seconds'], b['deadline_seconds'])
        self.assertIn('child.wait(timeout='+str(b['outer_seconds'])+')', c.bootstrap())
        self.assertEqual(c.r.PARAMS, {'ncases': 8, 'maxterms': 32})

    def test_single_ssh_no_retry_in_launch(self):
        tree = ast.parse((c.HERE/'control.py').read_text())
        launch = next(n for n in tree.body if isinstance(n, ast.FunctionDef) and n.name == 'launch')
        calls = [n for n in ast.walk(launch) if isinstance(n, ast.Call)
                 and isinstance(n.func, ast.Attribute) and isinstance(n.func.value, ast.Name)
                 and n.func.value.id == 'subprocess' and n.func.attr in ('run', 'Popen')]
        self.assertEqual(len(calls), 1)
        self.assertIsInstance(calls[0].args[0], ast.Name); self.assertEqual(calls[0].args[0].id, 'SSH')
        self.assertIn('ConnectionAttempts=1', c.SSH)
        self.assertIn('StrictHostKeyChecking=yes', c.SSH)
        text = ast.get_source_segment((c.HERE/'control.py').read_text(), launch)
        self.assertIn("need(not out.exists(),'Single fresh attempt; no retry')", text)
        self.assertIn('automatic_retry=False', text)

    def test_ack_reuses_same_custody_and_preserves_prior_job(self):
        code = c.ack_query('a'*64); compile(code, 'offline-ack', 'exec')
        self.assertIn(c.CUSTODY_SOURCE, code)
        self.assertIn('validate_custody(op,verified_record)', code)
        self.assertIn(c.r.JOB, code); self.assertIn(c.r.NAMESPACE, code)
        self.assertNotIn(c.PRIOR_JOB, code); self.assertNotIn(c.PRIOR_NAMESPACE, code)
        self.assertIn("need(after['state']['jobs']==expected_jobs", code)
        self.assertIn('final_shutdown_requested=False', code)
        self.assertIn("cmd+['cancel']", code)

    def test_remote_has_no_platform_only_or_sdk_import_at_module_level(self):
        tree = ast.parse((c.HERE/'remote.py').read_text())
        imported=[]
        for node in tree.body:
            if isinstance(node, ast.Import): imported.extend(a.name for a in node.names)
            elif isinstance(node, ast.ImportFrom): imported.append(node.module)
        self.assertNotIn('resource', imported)
        self.assertFalse(any(name and name.startswith('cerebras') for name in imported))


class ReturnedEvidence(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory(prefix='offline-control-', dir=c.HERE)
        self.addCleanup(self.tmp.cleanup); self.root = Path(self.tmp.name)

    def make(self, stage='PASS_MICROTEST_READBACK_ONLY', mutate=None):
        op, records = example(stage)
        if mutate: mutate(op, records)
        intended = dict(schema='compensated-arithmetic-probe-v1', remote_namespace=c.r.NAMESPACE,
                        files={'candidate/source/kernel.csl': c.t.item(b'fixed-test-source')})
        files = {'candidate/source/kernel.csl': b'fixed-test-source',
                 'package-manifest.json': encoded(intended), 'operation.json': encoded(op),
                 **{n:encoded(v) for n,v in records.items()}}
        for name, raw in files.items():
            p=self.root/name;p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(raw)
        rc = 0 if stage=='PASS_MICROTEST_READBACK_ONLY' else 2
        manifest=dict(job=c.r.JOB, returncode=rc, guard_phase='awaiting_results',shutdown_armed=False,
                      files={n:c.t.item(v) for n,v in files.items()},excluded_temporary_files={})
        (self.root/'retrieval-manifest.json').write_bytes(encoded(manifest))
        completion=dict(job=c.r.JOB,returncode=rc,guard_phase='awaiting_results',shutdown_armed=False)
        return intended, completion

    def test_exact_closed_successful_custody(self):
        intended, complete=self.make()
        proof=c.t.verify_return(self.root,intended,c.r.JOB,complete)
        self.assertEqual(proof['operation']['status'],'PASS_MICROTEST_READBACK_ONLY')
        self.assertEqual(proof['receipt_sha256'],hashlib.sha256((self.root/'retrieval-manifest.json').read_bytes()).hexdigest())

    def test_signed_inconsistent_counts_rejected_by_return_verifier(self):
        intended, complete=self.make(mutate=lambda op,records:op.update(compile_invocations=2))
        with self.assertRaises(ValueError):c.t.verify_return(self.root,intended,c.r.JOB,complete)

    def test_signed_runtime_before_successful_compile_rejected(self):
        intended, complete=self.make(mutate=lambda op,records:records['logs/compile.status.json'].update(status='FAIL_COMMAND',returncode=2))
        with self.assertRaises(ValueError):c.t.verify_return(self.root,intended,c.r.JOB,complete)

    def test_returned_file_tamper_rejected(self):
        intended, complete=self.make();(self.root/'logs/runtime.status.json').write_bytes(b'{}')
        with self.assertRaises(ValueError):c.t.verify_return(self.root,intended,c.r.JOB,complete)

    def test_extra_returned_file_rejected(self):
        intended, complete=self.make();(self.root/'extra.txt').write_bytes(b'extra')
        with self.assertRaises(ValueError):c.t.verify_return(self.root,intended,c.r.JOB,complete)

    def test_wrong_job_or_shutdown_state_rejected(self):
        intended, complete=self.make()
        for key,value in (('job','another-job'),('shutdown_armed',True),('guard_phase','received')):
            altered=copy.deepcopy(complete);altered[key]=value
            with self.assertRaises(ValueError):c.t.verify_return(self.root,intended,c.r.JOB,altered)


if __name__ == '__main__':
    unittest.main(verbosity=2)
