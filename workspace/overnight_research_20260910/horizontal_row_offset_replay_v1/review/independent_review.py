"""Independent row-offset oracle and real follow-arm guard controls; no SDK/SSH."""
import ast
import copy
import hashlib
import importlib.util
import io
import json
from pathlib import Path
import unittest
import numpy as np

HERE=Path(__file__).resolve().parent
ROOT=HERE.parent
spec=importlib.util.spec_from_file_location('rowoffset_reviewed_driver',ROOT/'simulator_driver.py')
driver=importlib.util.module_from_spec(spec);spec.loader.exec_module(driver)


def sha(path):return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def golden(mode):
    lengths=[11,12,9,7];offsets=[0,3,1,2]
    arrays={name:np.zeros((1,2,size),dtype='u4') for name,size in
            [('status',8),('header_history',4),('rows_history',96),('value_history',96),('transition_history',64),('scratch_history',96)]}
    arrays['scratch_history'].fill(0xdeadbeef)
    for coach in range(4):
        length=lengths[coach];offset=offsets[coach]
        rows=np.arange(23,-1,-1,dtype='u4')
        values=np.array([0x3f800000+4096*(coach+1)+index for index in range(24)],dtype='u4')
        scratch=np.full(24,65535,dtype='u4');scratch[:length]=rows[offset:offset+length]
        recvrows=np.full(24,65535,dtype='u4');recvrows[:length]=rows[offset:offset+length]
        recvvals=np.full(24,0xdeadbeef,dtype='u4');recvvals[:length]=values[offset:offset+length]
        at=slice(coach*24,(coach+1)*24)
        arrays['rows_history'][0,1,at]=rows;arrays['rows_history'][0,0,at]=recvrows
        arrays['value_history'][0,1,at]=values;arrays['value_history'][0,0,at]=recvvals
        arrays['scratch_history'][0,1,at]=scratch
        arrays['header_history'][0,:,coach]=length
        for role in (0,1):
            arrays['status'][0,role]=[1,1,mode,role,4,16,0,0]
            for step in range(4):
                arrays['transition_history'][0,role,16*coach+4*step:16*coach+4*step+4]=[
                    step,1-coach%2 if role else coach%2,65535 if role==0 and step==0 else length,offset if role else 0]
    return arrays


def actual_follow_arm_guard():
    """Compile only actual runner guard statements; replace filesystem read by
    an explicit supplied trace-state argument. Never imports/executes the runner.
    """
    tree=ast.parse((ROOT/'remote_runner.py').read_text())
    main=next(node for node in tree.body if isinstance(node,ast.FunctionDef) and node.name=='main')
    loops=[node for node in ast.walk(main) if isinstance(node,ast.For) and isinstance(node.target,ast.Name) and node.target.id=='mode']
    assert len(loops)==1
    body=loops[0].body
    first=next(i for i,node in enumerate(body) if isinstance(node,ast.If) and "sdk_stop_error" in ast.unparse(node.test))
    selected=copy.deepcopy(body[first:]);removed=0
    for i,node in enumerate(selected):
        if isinstance(node,ast.Assign) and any(isinstance(t,ast.Name) and t.id=='trace_state' for t in node.targets):
            assert '.read_text()' in ast.unparse(node)
            selected[i]=ast.Pass();removed+=1
    assert removed==1
    function=ast.FunctionDef(name='guard',args=ast.arguments(posonlyargs=[],args=[ast.arg(arg=name) for name in
        ('captured','proc','passed','item','trace_state','result')],kwonlyargs=[],kw_defaults=[],defaults=[]),
        body=selected,decorator_list=[])
    module=ast.fix_missing_locations(ast.Module(body=[function],type_ignores=[]));namespace={}
    exec(compile(module,'<isolated-actual-follow-arm-guard>','exec'),namespace)
    return namespace['guard']


class Tests(unittest.TestCase):
    def test_independent_full_golden_both_modes(self):
        for mode in (0,1):
            expected=golden(mode);actual=driver.expected(mode)
            self.assertEqual(set(expected),set(actual))
            for name in expected:np.testing.assert_array_equal(actual[name],expected[name])
            self.assertEqual(sum(a.size for a in expected.values()),728)
            self.assertEqual(driver.validate(expected,mode)['status'],'PASS_FRAMING_REPLAY')
        for name in golden(0):
            if name!='status':np.testing.assert_array_equal(golden(0)[name],golden(1)[name])

    def test_every_scratch_active_tail_and_sink_word_is_checked(self):
        for role,index in ((1,0),(1,11),(1,24),(1,95),(0,0),(0,95)):
            raw=golden(0);raw['scratch_history'][0,role,index]^=1
            result=driver.validate(raw,0)
            self.assertEqual(result['status'],'FAIL_FRAMING_CONTENT')
            self.assertEqual(result['differences'][0]['symbol'],'scratch_history')

    def test_original_full_source_unused_tails_preserved(self):
        for name in ('rows_history','value_history'):
            raw=golden(1);raw[name][0,1,23]^=1
            self.assertEqual(driver.validate(raw,1)['status'],'FAIL_FRAMING_CONTENT')

    def test_scratch_preparation_and_lifetime_source(self):
        text=(ROOT/'device/pe_replay.csl').read_text()
        helper=text.split('fn prepare_row_scratch() void {',1)[1].split('fn capture_row_scratch()',1)[0]
        self.assertNotIn('mode',helper)
        self.assertIn('rows0[offset + i]',helper);self.assertIn('rows1[offset + i]',helper)
        for length,offset in zip((11,12,9,7),(0,3,1,2)):
            self.assertTrue(0<=offset<offset+length<=24)
        tx=text.split('task tx_step() void {',1)[1].split('task rx_step()',1)[0]
        self.assertLess(tx.index('capture_row_scratch();'),tx.index('@mov16('))
        self.assertLess(tx.index('capture_values();'),tx.index('finish_coach();'))
        self.assertEqual(tx.count('finish_coach();'),1)
        self.assertNotIn('prepare_buffer();',tx)
        send=text.split('fn send_rows(',1)[1].split('fn receive_rows',1)[0]
        self.assertIn('@set_dsd_length(row_scratch_dsd, length)',send)
        self.assertNotIn('@increment_dsd_offset(row_scratch',send)
        self.assertEqual(text.count('prepare_row_scratch();'),1)
        self.assertEqual(text.count('capture_row_scratch();'),1)

    def run_guard(self,captured='complete',status='PASS_FRAMING_REPLAY',passed=True,timeout=False,rc=0,
                  proc_update=None,stop_error=None,trace_files=None):
        cap=dict(error=None,stop_error=stop_error,records=[dict(complete=True)]*8)
        if captured is None:cap=None
        elif captured=='partial':cap['records'][-1]=dict(complete=False)
        elif captured=='short':cap['records']=cap['records'][:-1]
        elif captured=='error':cap['error']='injected SDK load/H2D/D2H error'
        proc=dict(returncode=rc,timeout=timeout,monitor_error=None,termination_error=None,trace_inventory_error=None,
                  trace_limit_exceeded=False,simlog_limit_exceeded=False)
        if proc_update:proc.update(proc_update)
        result={'status':'CONTINUE'}
        actual_follow_arm_guard()(cap,proc,passed,dict(driver_status=status,sdk_stop_error=stop_error),dict(files=trace_files or []),result)
        return result['status']

    def test_guard_allows_only_complete_pass_and_complete_content_failure(self):
        self.assertEqual(self.run_guard(),'CONTINUE')
        self.assertEqual(self.run_guard(status='FAIL_FRAMING_CONTENT',passed=False,rc=2),'CONTINUE')
        self.assertEqual(self.run_guard(status='FAIL_FRAMING_CONTENT',passed=False,rc=1),'STOPPED_UNCLASSIFIED_DRIVER_OR_INFRASTRUCTURE_FAILURE')

    def test_guard_rejects_constructor_load_io_partial_or_unclassified_failure(self):
        for capture in (None,'partial','short','error'):
            self.assertEqual(self.run_guard(captured=capture,status='FAIL_FRAMING_REPLAY',passed=False,rc=2),
                             'STOPPED_UNCLASSIFIED_DRIVER_OR_INFRASTRUCTURE_FAILURE')
        self.assertEqual(self.run_guard(status=None,passed=False,rc=1),'STOPPED_UNCLASSIFIED_DRIVER_OR_INFRASTRUCTURE_FAILURE')

    def test_guard_explicit_clean_timeout_and_all_prior_stops(self):
        self.assertEqual(self.run_guard(captured=None,status=None,passed=False,timeout=True,rc=-9),'CONTINUE')
        self.assertEqual(self.run_guard(captured=None,status=None,passed=False,timeout=True,rc=None),
                         'STOPPED_UNCLASSIFIED_DRIVER_OR_INFRASTRUCTURE_FAILURE')
        self.assertEqual(self.run_guard(timeout=True,rc=-9,stop_error='stop failure'),'STOPPED_SDK_STOP_FAILURE')
        for field,value in [('monitor_error','error'),('termination_error','error'),('trace_inventory_error','error'),
                            ('trace_limit_exceeded',True),('simlog_limit_exceeded',True)]:
            self.assertEqual(self.run_guard(timeout=True,rc=-9,proc_update={field:value}),'STOPPED_ORCHESTRATION_GUARD')
        self.assertEqual(self.run_guard(trace_files=[{'path':'stream0'}]),'STOPPED_TRACE_SUPPRESSION_FAILURE')
        self.assertEqual(self.run_guard(proc_update={'status':'NOT_STARTED_DEADLINE'}),'INCOMPLETE_DEADLINE')

    def test_no_retries_or_undeclared_mode_and_frozen_bounds(self):
        runner=(ROOT/'remote_runner.py').read_text();launch=(ROOT/'launch_tiny.py').read_text()
        self.assertIn('for mode in (0,1):',runner)
        self.assertIn("command('compile',compile_args,120",runner)
        self.assertIn('command(label,runtime_args,90,cwd)',runner)
        self.assertEqual(launch.count('subprocess.Popen('),1)
        self.assertIn('ConnectionAttempts=1',launch)
        self.assertIn('timeout=420',launch);self.assertIn('p.wait(timeout=570)',launch)


def main():
    out=HERE/'independent-tests-v1';out.mkdir(exist_ok=False)
    log=io.StringIO();result=unittest.TextTestRunner(stream=log,verbosity=2).run(unittest.defaultTestLoader.loadTestsFromTestCase(Tests))
    record=dict(status='PASS_INDEPENDENT_ROW_OFFSET_SOURCE_ORACLE_GUARDS' if result.wasSuccessful() else 'FAIL_INDEPENDENT_ROW_OFFSET_SOURCE_ORACLE_GUARDS',
                tests=result.testsRun,failures=len(result.failures),errors=len(result.errors),
                files={name:sha(ROOT/name) for name in ['device/pe_replay.csl','device/layout_halo.csl','simulator_driver.py','remote_runner.py','launch_tiny.py']},
                audit_sha256=sha(Path(__file__)),scope='Source reading, independent ideal payload construction, and isolated real runner guard AST only. No SDK/SSH/process launch.')
    with (out/'tests.txt').open('x') as f:f.write(log.getvalue())
    with (out/'result.json').open('x') as f:json.dump(record,f,indent=2)
    print(log.getvalue());print(json.dumps(record,indent=2))
    return 0 if result.wasSuccessful() else 2


if __name__=='__main__':raise SystemExit(main())
