"""Independent local tests: fake subprocesses only; never SSH/SDK/compiler.
Fixtures are newly created under review/local-runs and intentionally preserved.
"""
import ast
import hashlib
import importlib.util
import io
import json
import os
from pathlib import Path
import shlex
import signal
import subprocess
import sys
import tarfile
import types
import unittest
from unittest.mock import patch

import numpy as np

REVIEW=Path(__file__).resolve().parent
CASE=REVIEW.parent
OLD=CASE.parent/'generic_spmv_v1'
RUNS=REVIEW/'local-runs'
RUNS.mkdir(exist_ok=True)

def load(name,path):
    spec=importlib.util.spec_from_file_location(name,path)
    module=importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module

remote=load('notrace_remote_review',CASE/'remote_runner.py')
launch=load('notrace_launch_review',CASE/'launch_tiny.py')
driver=load('notrace_driver_review',CASE/'simulator_driver.py')

class FakeProcess:
    pid=43210
    def __init__(self,steps):
        self.steps=list(steps)
        self.waits=[]
    def wait(self,timeout=None):
        self.waits.append(timeout)
        if not self.steps:raise AssertionError('Unexpected extra wait')
        result=self.steps.pop(0)
        if isinstance(result,BaseException):raise result
        if callable(result):return result()
        return result

class Review(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.fixture=json.loads((OLD/'host/evidence-v1/fixture.json').read_text())
        with np.load(OLD/'device-evidence-v1/runtime-output/raw.npz',allow_pickle=False) as z:
            cls.raw={k:z[k].copy() for k in z.files}
    def setUp(self):
        import uuid
        self.root=(RUNS/(self._testMethodName+'-'+uuid.uuid4().hex[:8])).resolve()
        self.assertTrue(self.root.is_relative_to(RUNS.resolve()))
        self.root.mkdir()
        (self.root/'logs').mkdir()
    def call_command(self,p,times,kill=None):
        with patch.object(remote,'ROOT',self.root),patch.object(remote,'DEADLINE',1000),\
             patch.object(remote.time,'time',side_effect=times),\
             patch.object(remote.subprocess,'Popen',return_value=p) as spawn,\
             patch.object(remote.os,'killpg',side_effect=kill,create=True) as terminate,\
             patch.object(remote.signal,'SIGKILL',9,create=True):
            result=remote.command('runtime',['fake-sdk'],10,self.root)
        return result,spawn,terminate
    def test_driver_only_constructor_delta(self):
        before=(OLD/'simulator_driver.py').read_bytes()
        after=(CASE/'simulator_driver.py').read_bytes()
        old=b'runner=SdkRuntime(str(build))'
        new=b'runner=SdkRuntime(str(build),suppress_simfab_trace=True)'
        self.assertEqual(before.count(old),1)
        self.assertEqual(after,before.replace(old,new))
        b_ast=ast.parse(before);a_ast=ast.parse(after)
        for name in ('contract','validate','uploads','to_wire','from_wire','main'):
            b=next(x for x in b_ast.body if isinstance(x,ast.FunctionDef) and x.name==name)
            a=next(x for x in a_ast.body if isinstance(x,ast.FunctionDef) and x.name==name)
            self.assertEqual(ast.dump(a),ast.dump(b))
    def test_actual_baseline_passes_identical_validator(self):
        result=driver.validate(self.fixture,self.raw)
        self.assertEqual(result['status'],'PASS_GENERIC_PAIRED_SPMV')
        bad={k:v.copy() for k,v in self.raw.items()}
        bad['staged_bits'][0,6]^=np.uint32(1)
        self.assertEqual(driver.validate(self.fixture,bad)['status'],'FAIL_OUTPUT_CHECKS')
    def test_mock_constructor_flag_one_session_exact_raw(self):
        events=[];outer=self
        class Runtime:
            def __init__(self,*args,**kwargs):
                events.append(('constructor',args,kwargs))
            def load(self):events.append(('load',))
            def run(self):events.append(('run',))
            def stop(self):events.append(('stop',))
            def get_id(self,name):return name
            def memcpy_h2d(self,name,data,*args,**kwargs):
                outer.assertEqual(kwargs,dict(streaming=False,data_type='u32',order='col',nonblock=False))
                events.append(('h2d',name))
            def launch(self,*args,**kwargs):events.append(('launch',args,kwargs))
            def memcpy_d2h(self,data,name,*args,**kwargs):
                data[:]=driver.to_wire(outer.raw[name],8,8)
        output=self.root/'output';output.mkdir()
        actual=driver.run_session(Path('fake-build'),self.fixture,output,
             sdk_loader=lambda:(Runtime,types.SimpleNamespace(MEMCPY_32BIT='u32'),types.SimpleNamespace(COL_MAJOR='col')))
        self.assertEqual(events[0],('constructor',('fake-build',),{'suppress_simfab_trace':True}))
        self.assertEqual(sum(e[0]=='constructor' for e in events),1)
        self.assertEqual(sum(e[0]=='launch' for e in events),1)
        self.assertEqual(events[-1],('stop',))
        for key in self.raw:self.assertTrue(np.array_equal(actual[key],self.raw[key]),key)
        self.assertEqual(driver.validate(self.fixture,actual)['status'],'PASS_GENERIC_PAIRED_SPMV')
    def test_deadline_prevents_process_creation(self):
        p=FakeProcess([])
        result,spawn,terminate=self.call_command(p,[990])
        self.assertFalse(result);spawn.assert_not_called();terminate.assert_not_called()
        status=json.loads((self.root/'logs/runtime.status.json').read_text())
        self.assertEqual(status['status'],'NOT_STARTED_DEADLINE')
    def test_success_zero_trace_one_spawn(self):
        result,spawn,terminate=self.call_command(FakeProcess([0]),[0,0,0,1])
        self.assertTrue(result);self.assertEqual(spawn.call_count,1)
        self.assertTrue(spawn.call_args.kwargs['start_new_session'])
        terminate.assert_not_called()
    def test_trace_threshold_stops_owned_group(self):
        traces=self.root/'simfab_traces';traces.mkdir()
        with (traces/'stream0').open('xb') as f:f.truncate(16*1024*1024+1)
        result,spawn,terminate=self.call_command(FakeProcess([-15]),[0,1])
        self.assertFalse(result);self.assertEqual(terminate.call_count,1)
        self.assertEqual(terminate.call_args.args,(43210,signal.SIGTERM))
        status=json.loads((self.root/'logs/runtime.status.json').read_text())
        self.assertTrue(status['trace_limit_exceeded']);self.assertFalse(status['timeout'])
    def test_timeout_term_kill_reap(self):
        p=FakeProcess([subprocess.TimeoutExpired('fake',2),subprocess.TimeoutExpired('fake',10),-9])
        result,spawn,terminate=self.call_command(p,[0,0,0,11,12])
        self.assertFalse(result)
        self.assertEqual([c.args[1] for c in terminate.call_args_list],[signal.SIGTERM,9])
        self.assertEqual(len(p.waits),3)
    def test_exit_during_timeout_kill_race_is_still_failure(self):
        p=FakeProcess([0])
        result,spawn,terminate=self.call_command(p,[0,11,12],kill=ProcessLookupError)
        self.assertFalse(result);self.assertEqual(terminate.call_count,1)
        status=json.loads((self.root/'logs/runtime.status.json').read_text())
        self.assertTrue(status['timeout'])
    def test_trace_stat_exception_reaps_owned_process(self):
        traces=self.root/'simfab_traces';traces.mkdir()
        target=traces/'stream0';target.write_bytes(b'x')
        original=Path.stat;seen=0
        def race(path,*args,**kwargs):
            nonlocal seen
            if path==target:
                seen+=1
                if seen==2:raise FileNotFoundError('modeled rename during stat')
            return original(path,*args,**kwargs)
        p=FakeProcess([-15])
        with patch.object(remote,'ROOT',self.root),patch.object(remote,'DEADLINE',1000),\
             patch.object(remote.time,'time',return_value=0),\
             patch.object(remote.subprocess,'Popen',return_value=p),\
             patch.object(remote.os,'killpg',create=True) as terminate,\
             patch.object(remote.signal,'SIGKILL',9,create=True),\
             patch.object(Path,'stat',race):
            try:result=remote.command('runtime',['fake-sdk'],10,self.root)
            except BaseException:result=False
        self.assertFalse(result)
        self.assertGreaterEqual(terminate.call_count,1,'monitor exception leaked the owned process')
        self.assertGreaterEqual(len(p.waits),1,'monitor exception did not reap child')
        self.assertTrue((self.root/'trace-state.json').is_file())
    def test_postcompletion_trace_inventory_exception_fails(self):
        traces=self.root/'simfab_traces';traces.mkdir()
        target=traces/'stream0';target.write_bytes(b'x')
        original=Path.stat;seen=0
        def race(path,*args,**kwargs):
            nonlocal seen
            if path==target:
                seen+=1
                if seen==4:raise FileNotFoundError('postcompletion inventory race')
            return original(path,*args,**kwargs)
        with patch.object(Path,'stat',race):
            result,spawn,terminate=self.call_command(FakeProcess([0]),[0,0,0,1])
        self.assertFalse(result);terminate.assert_not_called()
        status=json.loads((self.root/'logs/runtime.status.json').read_text())
        self.assertIn('postcompletion inventory race',status['trace_inventory_error'])
        self.assertEqual(json.loads((self.root/'trace-state.json').read_text())['status'],'FAIL_TRACE_INVENTORY')
    def test_main_rejects_trace_presence_despite_numeric_pass(self):
        root=self.root/'qeq-halo-generic-notrace-20260910-v1';root.mkdir()
        (root/'build').mkdir()
        (root/'package_manifest.json').write_text(json.dumps({'files':{}}))
        (root/'fixture.json').write_text(json.dumps(self.fixture))
        def hash_mock(path):
            if path==remote.IMAGE:return '4700f1f4544e0e30b7751840394c517b18ceaf6f35847790ac0bf46f0bfa6b6a'
            if path==remote.SDK/'cs_python':return '62ae6c68371b453c45b0913bb68c820f8dd4662255c12d15d6d82237da5551c6'
            raise AssertionError('Unexpected source hash request')
        def command_mock(*args):
            (root/'trace-state.json').write_text(json.dumps({'directory_exists':True,'files':[{'path':'simfab_traces/stream0','bytes':1}],'total_bytes':1}))
            (root/'runtime-output').mkdir()
            (root/'runtime-output/result.json').write_text(json.dumps({'status':'PASS_GENERIC_PAIRED_SPMV'}))
            return True
        with patch.object(remote,'ROOT',root),patch.object(remote.time,'time',return_value=0),\
             patch.object(remote,'memory'),patch.object(remote,'sha',side_effect=hash_mock),\
             patch.object(remote,'command',side_effect=command_mock),patch.dict(remote.os.environ):
            remote.main()
        result=json.loads((root/'operation.json').read_text())
        self.assertEqual(result['status'],'FAIL_RUNTIME')
        self.assertEqual(result['compile_invocations'],0)
        self.assertEqual(result['runtime_sessions_requested'],1)
        self.assertIn('Trace suppression',result['error'])
    def bootstrap_code(self):
        package=self.root/'package-v1';package.mkdir()
        raw=b'fake-package'
        (package/'package.tar.gz').write_bytes(raw)
        (package/'identity.json').write_text(json.dumps(dict(bytes=len(raw),sha256=hashlib.sha256(raw).hexdigest())))
        args=[]
        def no_network(command,**kwargs):
            args.extend(command)
            raise RuntimeError('capture-only; no process created')
        with patch.object(launch,'HERE',self.root),patch.object(launch.time,'time',return_value=0),\
             patch.object(launch.subprocess,'Popen',side_effect=no_network) as spawn:
            with self.assertRaisesRegex(RuntimeError,'capture-only'):launch.launch()
        self.assertEqual(spawn.call_count,1)
        self.assertEqual(args[0],'ssh')
        self.assertIn('ConnectionAttempts=1',args)
        return shlex.split(args[-1])[-1]
    def test_bootstrap_never_compiles_and_streams_archive(self):
        code=self.bootstrap_code()
        compile(code,'captured-bootstrap','exec')
        self.assertNotIn('cslc',code)
        self.assertIn("mode='w|gz'",code)
        self.assertIn("handle.read(4*1024*1024)",code)
        self.assertIn("size>32*1024*1024",code)
        self.assertIn("total+size>256*1024*1024",code)
        tree=ast.parse(code)
        subprocess_calls=[n for n in ast.walk(tree) if isinstance(n,ast.Call) and
             isinstance(n.func,ast.Attribute) and isinstance(n.func.value,ast.Name) and n.func.value.id=='subprocess']
        self.assertEqual(len(subprocess_calls),1)
    def test_inventory_excludes_trace_large_and_over_total(self):
        code=self.bootstrap_code()
        # Execute ONLY the retrieval segment locally with byte-sized test limits.
        segment=code[code.index('def sha_file(path):'):].replace('32*1024*1024','8').replace('256*1024*1024','10')
        data=self.root/'retrieval-fixture';data.mkdir()
        for name,value in [('a.bin',b'aaaa'),('b.bin',b'bbbb'),('c.bin',b'cccc'),('d.bin',b'd'*9)]:
            (data/name).write_bytes(value)
        (data/'simfab_traces').mkdir();(data/'simfab_traces/stream0').write_bytes(b'trace')
        stream=io.BytesIO()
        env=dict(root=data,hashlib=hashlib,json=json,tarfile=tarfile,
                 sys=types.SimpleNamespace(stdout=types.SimpleNamespace(buffer=stream)))
        with patch.object(Path,'read_bytes',side_effect=AssertionError('whole-file read prohibited')):
            exec(compile(segment,'retrieval-only','exec'),env)
        inv=json.loads((data/'preserved_inventory.json').read_text())
        inv['files']={name.replace('\\','/'):value for name,value in inv['files'].items()}
        self.assertEqual(inv['returned_bytes'],8)
        self.assertEqual(inv['files']['c.bin']['exclusion_reason'],'total_size_limit')
        self.assertEqual(inv['files']['d.bin']['exclusion_reason'],'file_size_limit')
        self.assertEqual(inv['files']['simfab_traces/stream0']['exclusion_reason'],'trace_preserved_remote')
        for name in ('c.bin','d.bin','simfab_traces/stream0'):
            self.assertFalse(inv['files'][name]['returned'])
            self.assertEqual(len(inv['files'][name]['sha256']),64)
            self.assertTrue((data/name).is_file())
        with tarfile.open(fileobj=io.BytesIO(stream.getvalue()),mode='r:gz') as t:
            self.assertEqual(set(t.getnames()),{'a.bin','b.bin','preserved_inventory.json','retrieval_manifest.json'})
            manifest=json.load(t.extractfile('retrieval_manifest.json'))
            for name,entry in manifest.items():
                raw=t.extractfile(name).read()
                self.assertEqual(entry,dict(bytes=len(raw),sha256=hashlib.sha256(raw).hexdigest()))
    def test_captured_build_authenticates_to_preserved_manifest(self):
        baseline=OLD/'device-evidence-v1'
        manifest=json.loads((baseline/'retrieval_manifest.json').read_text())
        count=0
        for directory in ('device','build'):
            for p in (baseline/directory).rglob('*'):
                if p.is_file():
                    name=p.relative_to(baseline).as_posix()
                    blob=p.read_bytes()
                    self.assertEqual(manifest[name],dict(bytes=len(blob),sha256=hashlib.sha256(blob).hexdigest()),name)
                    count+=1
        self.assertGreater(count,64)

if __name__=='__main__':
    suite=unittest.defaultTestLoader.loadTestsFromTestCase(Review)
    output=io.StringIO()
    result=unittest.TextTestRunner(stream=output,verbosity=2).run(suite)
    text=output.getvalue()
    print(text,end='')
    # Preserve each audit run, including failures, without overwriting.
    import datetime
    stamp=datetime.datetime.now(datetime.timezone.utc).strftime('%Y%m%dT%H%M%S%fZ')
    target=REVIEW/('test-results-'+stamp)
    target.mkdir()
    with (target/'tests.txt').open('x') as f:f.write(text)
    with (target/'result.json').open('x') as f:
        json.dump(dict(testsRun=result.testsRun,failures=len(result.failures),errors=len(result.errors),
                       success=result.wasSuccessful(),scope='local fakes; no SSH/SDK/compiler'),f,indent=2)
    raise SystemExit(0 if result.wasSuccessful() else 1)
