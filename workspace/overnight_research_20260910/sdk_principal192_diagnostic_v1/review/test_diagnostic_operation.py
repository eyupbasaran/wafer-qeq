"""Independent local adaptation of preserved tests; no real process/network calls.

Previous test sources are read-only. Their test bodies are adapted in memory
for the frozen one-call contract; every replacement is recorded below.
"""
import ast
import contextlib
import datetime
import hashlib
import importlib.util
import io
import json
from pathlib import Path
import shlex
import signal
import subprocess
import sys
import tarfile
import types
import unittest
from unittest.mock import patch
import uuid
import numpy as np

# NumPy testing lazily calls platform.machine(), which can invoke cmd /c ver
# on Windows. The test metadata is irrelevant to numeric equality; suppress
# that host probe before installing the all-process denial below.
with patch('platform.machine',return_value='AMD64'):
    import numpy.testing

HERE=Path(__file__).resolve().parent
CASE=HERE.parent
OLD=CASE.parent/'sdk_principal192_v1'
RUNS=None
ADAPTATIONS=[]

def digest(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()

def load(name,path):
    spec=importlib.util.spec_from_file_location(name,path)
    module=importlib.util.module_from_spec(spec)
    sys.modules[name]=module
    spec.loader.exec_module(module)
    return module

def adapt(text,old,new,count=1):
    actual=text.count(old)
    if actual!=count:raise AssertionError((old,actual,count))
    ADAPTATIONS.append(dict(before=old,after=new,count=count))
    return text.replace(old,new)

def definitions(path,names):
    source=path.read_text(encoding='utf-8')
    tree=ast.parse(source)
    nodes=[n for n in tree.body if isinstance(n,(ast.FunctionDef,ast.ClassDef)) and n.name in names]
    if {n.name for n in nodes}!=set(names):raise AssertionError(names)
    return '\n\n'.join(ast.get_source_segment(source,n) for n in nodes)

def namespace(name,source,**bindings):
    module=types.ModuleType(name)
    module.__dict__.update(globals())
    module.__dict__.update(bindings)
    module.__name__=name
    sys.modules[name]=module
    exec(compile(source,name,'exec'),module.__dict__)
    return module

def main():
    global RUNS,remote,launch,driver
    out=HERE/('operation-tests-'+datetime.datetime.now(datetime.timezone.utc).strftime('%Y%m%dT%H%M%S%fZ'))
    out.mkdir()
    RUNS=out/'cases';RUNS.mkdir()
    pins={name:digest(CASE/name) for name in ('simulator_driver.py','remote_runner.py','launch_tiny.py','elf_gate.py')}
    load('elf_gate',CASE/'elf_gate.py')
    driver=load('diagnostic_actual_driver',CASE/'simulator_driver.py')
    remote=load('diagnostic_actual_remote',CASE/'remote_runner.py')
    launch=load('diagnostic_actual_launcher',CASE/'launch_tiny.py')
    source=definitions(OLD/'review/test_native_driver.py',('wire','unpack','Tests'))
    for before,after,count in [
        ('e8f27666666bda5187c3fd537174b5f166177cdd57b253d45b9e3729237a80f1',driver.MANIFEST_SHA,1),
        ('PASS_NATIVE_SDK_PRINCIPAL192_S_T_S_T','PASS_NATIVE_SDK_PRINCIPAL192_DIAGNOSTIC_ONE_S',1),
        ("result['raw_record_count'],31","result['raw_record_count'],22",1),
        ("result['output_scalars'],768","result['output_scalars'],192",1),
        ("result['scalar_calls'],4","result['scalar_calls'],1",1),
        ("['f_spmv']*4","['f_spmv']",1),
        ("['x_tx_buf']*4","['x_tx_buf']",1),
        ("len(captured['operations']),50","len(captured['operations']),35",1),
        ("4 if corrupt=='matrix_final'","1 if corrupt=='matrix_final'",1),
    ]:source=adapt(source,before,after,count)
    ds=namespace('adapted_diagnostic_driver_tests',source,ROOT=CASE,OUT=RUNS,copy=__import__('copy'))
    # The definitions use the exact currently imported diagnostic driver.
    orchestration=definitions(OLD/'review/test_orchestration.py',('Review',))
    for before,after,count in [
        ('qeq-sdk-principal192-20260910-v1','qeq-sdk-principal192-diagnostic-20260910-v1',1),
        ('PASS_NATIVE_SDK_PRINCIPAL192_S_T_S_T','PASS_NATIVE_SDK_PRINCIPAL192_DIAGNOSTIC_ONE_S',2),
        ('calls=4, scalars=768','calls=1, scalars=192',1),
        ('seen[1][2], 480','seen[1][2], 180',1),
        ('timeout=750','timeout=450',1),
    ]:orchestration=adapt(orchestration,before,after,count)
    os_tests=namespace('adapted_diagnostic_orchestration_tests',orchestration)
    launcher=definitions(OLD/'review/orchestration-audit-v1/test_launcher.py',('archive_payload','Review'))
    launcher=adapt(launcher,'850','600',3)
    launcher=adapt(launcher,"k.arg=='timeout'),750","k.arg=='timeout'),450")
    launcher_dir=RUNS/'launcher';launcher_dir.mkdir()
    ls=namespace('adapted_diagnostic_launcher_tests',launcher,HERE=launcher_dir)
    watchdog_path=CASE.parent/'generic_notrace_v1/review/test_notrace_control.py'
    watchdog=definitions(watchdog_path,('FakeProcess','Review'))
    ws=namespace('adapted_diagnostic_watchdog_tests',watchdog)
    ws.Review.setUpClass=classmethod(lambda cls:None)

    class Added(unittest.TestCase):
        def setUp(self):
            self.root=RUNS/('added-'+self._testMethodName);self.root.mkdir()
            (self.root/'logs').mkdir()

        def test_frozen_pins_and_observer_only_source(self):
            self.assertEqual(pins['simulator_driver.py'],'b922b496efdf5529cd5cf692b602655fc7f0f736badef8277c9d23abe438f175')
            self.assertEqual(pins['remote_runner.py'],'478ebf6062a48573cd5560c472efaa7d5045a4b2c63ba17385a07e4ead84828f')
            self.assertEqual(pins['launch_tiny.py'],'b3ca0eaeac8dbffdf53fb1c93f25cfc279a6ef5e937a3235d17b5cb62ffd94f4')
            self.assertEqual(digest(CASE/'host/evidence-v1/manifest.json'),driver.MANIFEST_SHA)
            self.assertEqual(digest(CASE/'host/evidence-v1/arrays.npz'),'b1382067a9099e887de0725f059f4fa509569fcca6a07c3862979a49373df093')
            files={p.relative_to(CASE/'source').as_posix():p for p in (CASE/'source').rglob('*') if p.is_file()}
            self.assertEqual(len(files),11)
            changed=[name for name,p in files.items() if p.read_bytes()!=(OLD/'source'/name).read_bytes()]
            self.assertEqual(changed,['benchmarks/spmv-hypersparse/src/hypersparse_spmv/pe.csl'])

        def test_exact_stage_and_operation_ledger(self):
            # Independent stage collection, without interpreting driver capture as authority.
            t=ds.Tests('test_full_session_sequence_echoes_one_sentinel_and_stop')
            t.meta,t.arrays=driver.load_fixture(CASE/'host/evidence-v1/manifest.json',CASE/'host/evidence-v1/arrays.npz')
            t.outputs={label:t.arrays['reference64'][:,rhs].astype(np.float32).reshape(8,8,3) for rhs,label in enumerate(('s','t'))}
            loader,fake=t.loader();stages=[]
            target=self.root/'output';target.mkdir()
            with patch.object(driver,'stage',lambda name,field=None:stages.append((name,field))):
                result=driver.run_session(Path('fake-build'),t.meta,t.arrays,target,loader)
            self.assertEqual(len(stages),78)
            self.assertEqual([x for x in stages if x[0]=='entrypoint_begin'],[('entrypoint_begin','f_enable_tsc'),('entrypoint_begin','f_spmv')])
            self.assertEqual(sum(x[0]=='constructor_begin' for x in stages),1)
            self.assertEqual(sum(x[0]=='stop_end' for x in stages),1)
            self.assertEqual(result['raw_record_count'],22)
            capture=json.loads((target/'capture.json').read_text())
            self.assertEqual(len(capture['operations']),35)
            self.assertEqual([r['label'] for r in capture['records'] if r['symbol']=='y_local_buf'],['initial-y','call-00-s-y'])

        def command(self,size,steps,times):
            with (self.root/'sim.log').open('xb') as f:f.truncate(size)
            p=ws.FakeProcess(steps)
            with patch.object(remote,'ROOT',self.root),patch.object(remote,'DEADLINE',1000),\
                 patch.object(remote.time,'time',side_effect=times),\
                 patch.object(remote.subprocess,'Popen',return_value=p) as spawn,\
                 patch.object(remote.os,'killpg',create=True) as kill,\
                 patch.object(remote.signal,'SIGKILL',9,create=True):
                ok=remote.command('runtime',['fake-sdk'],10,self.root)
            return ok,p,spawn,kill,json.loads((self.root/'logs/runtime.status.json').read_text())

        def test_log_cap_exceeded_terminates_and_reaps(self):
            ok,p,spawn,kill,status=self.command(1048577,[-15],[0,1])
            self.assertFalse(ok);self.assertEqual(spawn.call_count,1)
            self.assertEqual(kill.call_args.args,(43210,signal.SIGTERM))
            self.assertEqual(len(p.waits),1)
            self.assertTrue(status['simlog_limit_exceeded']);self.assertFalse(status['timeout'])
            self.assertFalse(status['trace_limit_exceeded'])

        def test_log_cap_exact_boundary_can_complete(self):
            ok,p,spawn,kill,status=self.command(1048576,[0],[0,0,0,1])
            self.assertTrue(ok);kill.assert_not_called()
            self.assertFalse(status['simlog_limit_exceeded'])

        def test_log_cap_term_timeout_kill_reaps(self):
            ok,p,spawn,kill,status=self.command(1048577,[subprocess.TimeoutExpired('fake',10),-9],[0,1])
            self.assertFalse(ok);self.assertEqual(len(p.waits),2)
            self.assertEqual([x.args[1] for x in kill.call_args_list],[signal.SIGTERM,9])
            self.assertEqual(spawn.call_count,1)

        def test_deadline_guard_constants(self):
            text=(CASE/'launch_tiny.py').read_text()
            self.assertIn('time.time()+650<DEADLINE',text)
            self.assertIn('time.time()+600<',text)
            self.assertIn('timeout=450',text)
            self.assertIn('p.wait(timeout=600)',text)
            text=(CASE/'remote_runner.py').read_text()
            self.assertIn('time.time()+450<DEADLINE',text)
            self.assertIn('begin+limit+45>=DEADLINE',text)

    suite=unittest.TestSuite()
    suite.addTests(unittest.defaultTestLoader.loadTestsFromTestCase(ds.Tests))
    for name in unittest.defaultTestLoader.getTestCaseNames(os_tests.Review):
        if name!='test_source_and_shared_watchdog_identity':suite.addTest(os_tests.Review(name))
    suite.addTests(unittest.defaultTestLoader.loadTestsFromTestCase(ls.Review))
    for name in ('test_deadline_prevents_process_creation','test_success_zero_trace_one_spawn',
                 'test_trace_threshold_stops_owned_group','test_timeout_term_kill_reap',
                 'test_exit_during_timeout_kill_race_is_still_failure','test_trace_stat_exception_reaps_owned_process',
                 'test_postcompletion_trace_inventory_exception_fails'):
        suite.addTest(ws.Review(name))
    suite.addTests(unittest.defaultTestLoader.loadTestsFromTestCase(Added))
    log=io.StringIO()
    with (out/'mock-stage.stderr').open('x') as err,contextlib.redirect_stderr(err),\
         patch.object(subprocess,'Popen',side_effect=AssertionError('Real process forbidden')):
        result=unittest.TextTestRunner(stream=log,verbosity=2).run(suite)
    after={name:digest(CASE/name) for name in pins}
    record=dict(status='PASS_INDEPENDENT_DIAGNOSTIC_OPERATION_TESTS' if result.wasSuccessful() and pins==after else 'FAIL_INDEPENDENT_DIAGNOSTIC_OPERATION_TESTS',
                tests_run=result.testsRun,failures=len(result.failures),errors=len(result.errors),
                source_pins_before=pins,source_pins_after=after,adaptations=ADAPTATIONS,
                test_sha256=digest(__file__),scope='All SDK/process calls mocked; no SSH/compiler/simulator. Fresh review files only; frozen operation files unchanged.')
    (out/'tests.txt').open('x').write(log.getvalue())
    (out/'result.json').open('x').write(json.dumps(record,indent=2))
    print(log.getvalue());print(json.dumps(record,indent=2))
    return 0 if record['status'].startswith('PASS') else 2

if __name__=='__main__':raise SystemExit(main())
