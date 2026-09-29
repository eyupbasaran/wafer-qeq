"""Pure source/policy tests. Never prepare an actual payload/trust/intent."""
import ast
import copy
import hashlib
import importlib.util
import json
from pathlib import Path
import socket
import subprocess
import unittest
from unittest.mock import patch

HERE=Path(__file__).resolve().parent
spec=importlib.util.spec_from_file_location('future_dense_adapter_test',HERE/'adapter.py')
a=importlib.util.module_from_spec(spec);spec.loader.exec_module(a)
w=a.module('window')


def encoded(value):return json.dumps(value,allow_nan=False).encode()


def synthetic_window():
    # Documentation-only IPv4, ancient epochs and clearly synthetic reference.
    # This cannot authorize an operation at the actual current wall clock.
    return dict(schema='dense-abi27-explicit-future-window-v1',status='EXPLICIT_USER_AUTHORIZATION_RECORDED',
        authorization_reference='SYNTHETIC UNIT TEST; NO USER AUTHORITY',not_before_epoch=100000,
        deadline_epoch=200000,runtime_seconds=3600,instance_id=w.INSTANCE,
        boot_id='00000000-0000-0000-0000-000000000000',ip='192.0.2.1',job='qeq-denseabi27-synthetic-v1',
        namespace='/home/ubuntu/qeq-denseabi27-synthetic-v1',guard_sha256=w.GUARD_SHA,
        admission_sha256=w.ADMISSION_SHA,provenance_binding_sha256='a'*64,automatic_retry=False,
        shutdown_requested=False,physical_hardware_allowed=False)


def checked_window(value,now=100000,fit=True):
    raw=encoded(value);return w.validate(raw,hashlib.sha256(raw).hexdigest(),now,fit)


class Adapter(unittest.TestCase):
    def test_no_top_level_execution_or_calendar_defaults(self):
        source=(HERE/'adapter.py').read_text();tree=ast.parse(source)
        self.assertFalse(any(isinstance(n,ast.Expr) and isinstance(n.value,ast.Call) for n in tree.body))
        for token in ('DEADLINE=','BOOT=','1790449200','1790629200','13.49.240.46'):
            self.assertNotIn(token,source)
        for name in ('prepare','launch','collect','acknowledge'):
            self.assertTrue(callable(getattr(a,name)))

    def test_no_window_no_preparation_write(self):
        with patch.object(Path,'mkdir',side_effect=AssertionError('No write before authority')):
            with self.assertRaises(ValueError):
                a.prepare(workspace_root=HERE,scientific_pairs=[],producer_pairs=[],window_raw=None,
                    window_sha256=None,trust_raw=None,trust_sha256=None,output=HERE/'must-not-exist')
        self.assertFalse((HERE/'must-not-exist').exists())

    def test_typed_budget_and_full_reservation(self):
        for duration in (1,3600,24*3600,7*86400):
            b=w.bounds(duration)
            self.assertEqual(b['whole_operation_seconds'],duration+1635)
            self.assertEqual(b['runner_seconds'],duration+300)
            self.assertEqual(b['outer_seconds'],duration+360)
            self.assertEqual(b['bootstrap_termination_seconds'],45)
            self.assertEqual(b['simlog_limit_bytes'],1048576)
        for duration in (True,0,-1,3600.0,7*86400+1,None):
            with self.assertRaises(ValueError):w.bounds(duration)

    def test_explicit_window_boundaries_and_expiry(self):
        value=synthetic_window();_,b=checked_window(value)
        with self.assertRaises(ValueError):checked_window(value,99999)
        with self.assertRaises(ValueError):checked_window(value,value['deadline_epoch']-b['whole_operation_seconds'])
        with self.assertRaises(ValueError):checked_window(value,300000)
        # Post-deadline observation is identification only, never launch authority.
        checked_window(value,300000,False)

    def test_window_rejects_stale_kind_scope_and_bad_scalars(self):
        changes={'schema':'old','status':'ACTIVE','not_before_epoch':True,'deadline_epoch':False,
            'runtime_seconds':True,'instance_id':'i-wrong','boot_id':'not-a-boot','ip':'localhost',
            'namespace':'/tmp/new','guard_sha256':'0'*64,'admission_sha256':'0'*64,
            'provenance_binding_sha256':'bad','automatic_retry':True,'shutdown_requested':True,
            'physical_hardware_allowed':True,'authorization_reference':''}
        for key,value in changes.items():
            trial=synthetic_window();trial[key]=value
            with self.subTest(key=key),self.assertRaises(ValueError):checked_window(trial)
        value=synthetic_window();value['extra']='bad'
        with self.assertRaises(ValueError):checked_window(value)

    def test_external_hash_is_mandatory(self):
        raw=encoded(synthetic_window())
        for digest in (None,'0'*64,'bad'):
            with self.assertRaises(ValueError):w.validate(raw,digest,100000,True)
        with self.assertRaises(ValueError):w.closed_json(b'{"x":1,"x":2}')
        with self.assertRaises(ValueError):w.closed_json(b'{"x":NaN}')

    def test_authenticated_dependency_imports_only(self):
        for name in ('abi27_contract','window','reader','provenance','remote_runtime'):
            m=a.module(name);self.assertTrue(m.__file__)
        with patch.dict(a.PINS,{'reader':(a.PINS['reader'][0],'0'*64)}):
            with self.assertRaises(ValueError):a.reader_module()

    def test_selected_low_level_functions_have_no_old_scope(self):
        c=a.low_control()
        self.assertFalse(hasattr(c,'prepare'));self.assertFalse(hasattr(c,'launch'))
        for name in ('ssh','run_once','package'):
            self.assertNotIn('DEADLINE',getattr(c,name).__globals__)
            self.assertNotIn('BOOT',getattr(c,name).__globals__)
        ssh=c.ssh('192.0.2.1')
        self.assertIn('ConnectionAttempts=1',ssh);self.assertIn('StrictHostKeyChecking=yes',ssh)
        self.assertEqual(ssh[-2],'ubuntu@192.0.2.1')

    def test_bootstrap_timers_and_no_source_execution(self):
        source=a.bootstrap_source();ast.parse(source)
        for token in ("manifest['bounds']['whole_operation_seconds']", "manifest['bounds']['bootstrap_preflight_seconds']",
                      "manifest['bounds']['outer_seconds']", "manifest['bounds']['bootstrap_termination_seconds']",
                      "min(manifest['bounds']['publication_margin_seconds'],remaining)",
                      "Authenticated fallback termination helper", "No outstanding managed job"):
            self.assertIn(token,source)
        self.assertIn("guard+['finish',job,'--exit-code',str(rc)],check=True,timeout=30",source)
        self.assertNotIn('child.wait(timeout=840)',source)
        self.assertNotIn('time.time()+1080',source)
        self.assertIn("raise RuntimeError('Supervisor timeout; owned groups observed/terminated; guard remains active')",source)

    def test_exact_abi27_remote_paths_and_census(self):
        source=a.remote_source().decode();ast.parse(source)
        for token in ("ROOT/'scientific/portable/driver.py'", "ROOT/'scientific/admission/admission.json'",
                      "ROOT/'scientific/fixture'", "ROOT/'scientific/build'", "dict(pcols=40,prows=25)",
                      'fabric_width=47,offset_x=4,offset_y=1','H_applications_max=400, input_H2D_max=1',
                      "proof.verify_session(ROOT,manifest)","PASS_ABI27_RESIDENT_READBACK_ONLY"):
            self.assertIn(token,source)
        for token in ('accumulation_policy','d2h=85','d2h=83','fabric_width=12','signal.alarm(5580)',
                      'signal.alarm(3780)','runtime_seconds != 5400','runtime_seconds != 3600'):
            self.assertNotIn(token,source)
        self.assertIn('signal.alarm(180)',source)
        self.assertIn("signal.alarm(BOUNDS['runner_seconds'])",source)

    def test_final_bootstrap_identity_precedes_single_transport(self):
        source=(HERE/'adapter.py').read_text();tree=ast.parse(source)
        node=next(n for n in tree.body if isinstance(n,ast.FunctionDef) and n.name=='launch')
        body=ast.get_source_segment(source,node)
        self.assertLess(body.index('Final consumed exact bootstrap'),body.index('c.run_once('))
        self.assertEqual(body.count('c.run_once('),1)
        self.assertIn("source.decode(),b['launch_transport_seconds']",body)

    def test_shared_fallback_alarm_uses_authenticated_exception_without_reset(self):
        source=a.bootstrap_source();tree=ast.parse(source)
        outer=next(n for n in tree.body if isinstance(n,ast.Try))
        inner=next(n for n in outer.body if isinstance(n,ast.Try))
        handler=next(h for h in inner.handlers if isinstance(h.type,ast.Attribute) and h.type.attr=='TimeoutExpired')
        body=ast.get_source_segment(source,handler)
        self.assertEqual(body.count('signal.setitimer('),1)
        self.assertEqual(body.count("cleanup_deadline=time.monotonic()+manifest['bounds']['bootstrap_termination_seconds']"),1)
        self.assertIn('cleanup_remaining=cleanup_deadline-time.monotonic()',body)
        self.assertIn('signal.setitimer(signal.ITIMER_REAL,cleanup_remaining)',body)
        self.assertIn('raise cleanup_exception(',body)
        self.assertLess(body.index('spec.loader.exec_module(support)'),body.index('cleanup_exception=support.BootstrapTerminationDeadline'))
        self.assertLess(body.index('cleanup_exception=support.BootstrapTerminationDeadline'),body.index('termination=dict(supervisor='))
        self.assertEqual(body.count('need(time.monotonic()<cleanup_deadline'),2)
        self.assertNotIn('os._exit',body)

    def test_remote_authenticates_helpers_before_exec(self):
        source=a.remote_source().decode();tree=ast.parse(source)
        function=next(n for n in tree.body if isinstance(n,ast.FunctionDef) and n.name=='module')
        body=ast.get_source_segment(source,function)
        self.assertLess(body.index('Authenticated helper before execution'),body.index('exec(compile'))
        pins=ast.literal_eval(tree.body[0].value)
        self.assertEqual(pins['abi27_contract'],a.PINS['abi27_contract'][1])
        self.assertEqual(pins['reader'],a.PINS['reader'][1])
        self.assertEqual(set(pins),{'window','provenance','reader','abi27_contract','process_support','elf_gate'})

    def test_collect_and_ack_selected_without_old_date(self):
        funcs=a.custody_functions()
        for name in ('collect','acknowledge','collector_source','acknowledgement_source'):
            self.assertTrue(callable(funcs[name]));self.assertNotIn('BOOT',funcs[name].__globals__)
            self.assertNotIn('DEADLINE',funcs[name].__globals__)
        m=dict(job='qeq-denseabi27-synthetic-v1',namespace='/home/ubuntu/qeq-denseabi27-synthetic-v1',
               boot_id='00000000-0000-0000-0000-000000000000')
        source=funcs['collector_source'](m,True);ast.parse(source)
        self.assertIn(repr(m['boot_id']),source);self.assertIn('logs/runtime.status.json',source)
        ack=funcs['acknowledgement_source'](m,'a'*64);ast.parse(ack)
        self.assertIn('logs/runtime.status.json',ack);self.assertNotIn('logs/compile.status.json',ack)

    def test_input_cache_not_reopened_after_verification(self):
        source=(HERE/'adapter.py').read_text();tree=ast.parse(source)
        function=next(n for n in tree.body if isinstance(n,ast.FunctionDef) and n.name=='prepare')
        body=ast.get_source_segment(source,function)
        self.assertIn('contract.verify_package(science.names,cached_read',body)
        self.assertIn("files={'scientific/'+name:verified_bytes[name]",body)
        self.assertLess(body.index('contract.verify_package('),body.index('output.mkdir('))
        self.assertLess(body.index('packed=c.package('),body.index('output.mkdir('))

    def test_postruntime_only_reads_output_tree(self):
        source=(HERE/'provenance.py').read_text();tree=ast.parse(source)
        function=next(n for n in tree.body if isinstance(n,ast.FunctionDef) and n.name=='verify_session')
        body=ast.get_source_segment(source,function)
        self.assertIn("TreeReader(root/'output')",body)
        self.assertNotIn("TreeReader(root/'scientific')",body)
        remote=a.remote_source().decode()
        self.assertLess(remote.index("need(status['known_terminated'] is True"),remote.index('verify_session(driver,manifest)'))
        self.assertIn("elf.recheck(ROOT/'scientific/build',memory,manifest['params'])",remote)

    def test_provenance_envelope_excludes_numerical_code(self):
        p=a.module('provenance')
        self.assertEqual(len(p.ENVELOPE),9)
        self.assertFalse(any(any(token in name for token in ('oracle','endpoint','raw_audit','reference','solution')) for name in p.ENVELOPE))
        self.assertEqual(p.PINS['reader'],a.PINS['reader'][1])
        self.assertEqual(p.PINS['abi27_contract'],a.PINS['abi27_contract'][1])


if __name__=='__main__':
    with patch.object(socket,'socket',side_effect=AssertionError('No network')), \
         patch.object(subprocess,'Popen',side_effect=AssertionError('No process')):
        unittest.main()
