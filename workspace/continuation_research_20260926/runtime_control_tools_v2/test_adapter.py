"""Offline protocol tests only: no VM, SDK, compiler, or scientific run."""
import copy
from pathlib import Path
import unittest
import adapter as a
import provenance as p
import remote_runtime as r


def session(arm='dense'):
    return dict(status='PASS_TWO_H_READBACK_V2_ONLY',arm=arm,error=None,stop_error=None,
                sdk_stop_returned=True,readback_complete=True,
                counters=dict(constructors=1,loads=1,runs=1,h2d=2,launches=1,
                              d2h=22 if arm=='dense' else 36,stops=1),
                compiler_invocations=0,expected_output_h2d=0,matrix_h2d=0,
                automatic_retry=False,input_h2d_only=True,readback_protocol='v2_fixed_static_prefixes_full_dynamic',
                full_runtime_CSR_persistence_verified=False,full_runtime_metadata_persistence_verified=False,
                unread_static_tail_bytes_observed=False,native_execution_proven=False,performance_claimed=False,
                external_native_custody_required=True,independent_terminal_numerical_clock_audit_required=True)


class Tests(unittest.TestCase):
    def test_syntax_all_owned_python(self):
        for path in Path(__file__).resolve().parent.glob('*.py'):
            compile(path.read_bytes(),str(path),'exec')

    def test_runtime_scope_closed(self):
        for arm in ('dense','sparse'):
            r.verify_session(session(arm),arm)
        for key,value in (('constructors',2),('runs',2),('h2d',3),('launches',2),('d2h',21),('stops',0)):
            bad=session();bad['counters'][key]=value
            with self.assertRaises(ValueError):r.verify_session(bad,'dense')

    def test_bool_is_not_invocation_count(self):
        bad=session();bad['counters']['constructors']=True
        with self.assertRaises(ValueError):r.verify_session(bad,'dense')

    def test_incomplete_or_failed_session_rejected(self):
        for key,value in (('error','failed'),('stop_error','failed'),('sdk_stop_returned',False),
                          ('readback_complete',False),('expected_output_h2d',1),('compiler_invocations',1),
                          ('automatic_retry',True),('matrix_h2d',1),('input_h2d_only',False),
                          ('full_runtime_CSR_persistence_verified',True),('full_runtime_metadata_persistence_verified',True),
                          ('unread_static_tail_bytes_observed',True),('native_execution_proven',True),('performance_claimed',True)):
            bad=session();bad[key]=value
            with self.assertRaises(ValueError):r.verify_session(bad,'dense')

    def test_arm_specific_census(self):
        bad=session();bad['arm']='sparse'
        with self.assertRaises(ValueError):r.verify_session(bad,'sparse')

    def test_same_prospective_bounds_local_remote(self):
        self.assertEqual(a.bounds(5400),r.bounds(5400))
        self.assertEqual(a.bounds(5400)['runner_seconds'],5580)
        self.assertEqual(a.bounds(5400)['outer_seconds'],5640)
        for bad in (True,0,3600,5400.0,8000):
            with self.assertRaises(ValueError):a.bounds(bad)
            with self.assertRaises(ValueError):r.bounds(bad)

    def test_bootstrap_is_runtime_only_and_ack_is_manual(self):
        code=a.bootstrap_source()
        compile(code,'bootstrap-test','exec')
        self.assertIn("root/'remote_runtime.py'",code)
        self.assertNotIn("root/'remote_compile.py'",code)
        self.assertIn("child.wait(timeout=manifest['bounds']['outer_seconds'])",code)
        self.assertIn("logs/runtime.status.json",code)
        self.assertIn("operation['compile_invocations']==0",code)
        self.assertIn("manifest['compile_receipt_sha256']",code)
        self.assertNotIn("guard+['received'",code)
        self.assertNotIn("guard+['cancel'",code)

    def test_source_anchor_drift_fails_closed(self):
        with self.assertRaises(ValueError):a.replace_once('xx','a','b')
        with self.assertRaises(ValueError):a.replace_once('aa','a','b')

    def test_generated_progress_has_live_runtime_handles_without_mutation(self):
        m=dict(job='test',namespace='/home/ubuntu/test')
        code=a.collector_source(m,True)
        self.assertIn('live_handles=',code)
        self.assertIn('logs/runtime.owner.json',code)
        self.assertIn('logs/runtime.status.json',code)
        self.assertNotIn("guard+['begin'",code)
        self.assertNotIn("guard+['received'",code)

    def test_generated_ack_never_launches_or_shutdowns(self):
        code=a.acknowledgement_source({},'0'*64)
        self.assertIn("operation['compile_invocations']==0",code)
        self.assertIn('logs/runtime.status.json',code)
        self.assertNotIn('logs/compile.status.json',code)
        self.assertIn("guard+['cancel']",code)
        self.assertNotIn("guard+['begin'",code)
        self.assertNotIn('remote_runtime.py',code)

    def test_exact_portable_harness_freeze(self):
        folder=a.WINDOW/'operator_harness_v2'
        for name,pin in p.HARNESS_PINS.items():self.assertEqual(a.c.ident(a.c.regular(folder/name)),pin)

    def test_only_exact_compile_controllers_accepted(self):
        for name,pin in a.TRUSTED_COMPILE_CONTROLLERS.items():
            self.assertEqual(a.compiler_version(pin),name)
            self.assertEqual(a.c.ident(a.c.regular(a.WINDOW/name/'control.py')),pin)
        for bad in ({},dict(bytes=12420,sha256='0'*64),dict(bytes=12421,sha256=a.TRUSTED_COMPILE_CONTROLLERS['experiment_control_v1']['sha256'])):
            with self.assertRaises(ValueError):a.compiler_version(bad)

    def test_runtime_semantics_unchanged(self):
        for name in ('remote_runtime.py','provenance.py'):
            self.assertEqual((a.HERE/name).read_bytes(),(a.WINDOW/'runtime_control_tools_v1'/name).read_bytes())
        old=a.load(a.WINDOW/'runtime_control_tools_v1/adapter.py','old_runtime_adapter_test')
        self.assertEqual(a.bootstrap_source(),old.bootstrap_source())
        self.assertEqual(a.acknowledgement_source({},'0'*64),old.acknowledgement_source({},'0'*64))
        for progress in (False,True):
            m=dict(job='test',namespace='/home/ubuntu/test')
            self.assertEqual(a.collector_source(m,progress),old.collector_source(m,progress))

    def test_canonical_paths(self):
        for name in ('build/bin/pe.elf','provenance/evidence-001.dat'):p.safe(name)
        for name in ('../escape','/absolute','a\\b','a/../b','a//b','C:/secret','.'):
            with self.assertRaises(ValueError):p.safe(name)


if __name__=='__main__':unittest.main()
