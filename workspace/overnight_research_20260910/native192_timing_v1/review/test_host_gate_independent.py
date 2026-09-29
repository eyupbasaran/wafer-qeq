"""Independent local negative/call-gate tests. All runtime/process work is fake."""
import ast
import contextlib
import importlib.util
import io
import json
from pathlib import Path
import sys
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import patch
import numpy as np

ROOT=Path(__file__).resolve().parents[1]


def load(name,filename):
    spec=importlib.util.spec_from_file_location(name,ROOT/filename)
    module=importlib.util.module_from_spec(spec)
    with patch.object(sys,'path',[str(ROOT)]+sys.path):spec.loader.exec_module(module)
    return module


d=load('native_driver_independent','simulator_driver.py')
r=load('native_runner_independent','remote_runner.py')
l=load('native_launcher_independent','launch_tiny.py')


def golden(epoch,mode,arrays,label):
    result={name:np.zeros((8,8,count),dtype=kind) for name,(count,kind) in d.TIMING_SPEC.items()}
    result['y_local_buf'][:]=arrays['reference64'][:,int(label=='t')].astype('f4').reshape(8,8,3) if mode else -12345.25
    for y in range(8):
        for x in range(8):
            root=int(x==7 and y==7)
            result['wrapper_status'][y,x]=[1,epoch,2,0,root,root,1,1,1,mode,epoch,epoch]
            result['body_status'][y,x]=[1,mode,mode,mode]
            result['precheck_result'][y,x]=[epoch,mode,0]
            result['ready_result'][y,x]=result['done_result'][y,x]=[64,64*epoch,0]
    result['time_words'][7,7]=[65535,65535,1,0,0,2]
    return result


class AdditionalDriverTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.meta,cls.arrays=d.load_fixture(ROOT/'host/evidence-v1/manifest.json',ROOT/'host/evidence-v1/arrays.npz')

    def test_all_wrapper_and_body_fields_are_enforced_at_root_and_nonroot(self):
        base=golden(2,1,self.arrays,'s')
        for name,n in [('wrapper_status',12),('body_status',4)]:
            for y,x in [(0,0),(3,5),(7,7)]:
                for field in range(n):
                    with self.subTest(name=name,owner=(x,y),field=field):
                        raw={k:v.copy() for k,v in base.items()}
                        raw[name][y,x,field]^=np.uint32(1)
                        with self.assertRaises(ValueError):d.validate_epoch(raw,self.arrays,2,1,'s')

    def test_second_word_carry_wrap_and_nonfinite_outputs(self):
        raw=golden(2,1,self.arrays,'s')
        self.assertEqual(d.validate_epoch(raw,self.arrays,2,1,'s')['cycles'],1)
        for words in ([0,0,0,1,0,0],[10,0,0,9,0,0],[1,0,0,0,0,0],[1,0,0,65536,0,0]):
            bad={k:v.copy() for k,v in raw.items()};bad['time_words'][7,7]=words
            with self.assertRaises(ValueError):d.validate_epoch(bad,self.arrays,2,1,'s')
        for value in (np.nan,np.inf,np.float32(1e-45)):
            bad={k:v.copy() for k,v in raw.items()};bad['y_local_buf'][4,2,1]=value
            with self.assertRaises(ValueError):d.validate_epoch(bad,self.arrays,2,1,'s')

    def test_wrong_native_input_owner_and_extra_return_symbol_fail(self):
        altered={k:v.copy() for k,v in self.arrays.items()}
        altered['native_x_global_ids'][0,1,0]+=1
        with self.assertRaisesRegex(ValueError,'owner map'):d.contract(self.meta,altered)
        raw=golden(2,1,self.arrays,'s');raw['extra']=np.zeros(1,dtype='u4')
        with self.assertRaisesRegex(ValueError,'inventory'):d.validate_epoch(raw,self.arrays,2,1,'s')

    def test_exact_compiled_parameter_gate_before_sdk_session(self):
        for label,params,accepted in [('exact',{k:str(v) for k,v in d.PARAMS.items()},True),
                                      ('wrong',{**{k:str(v) for k,v in d.PARAMS.items()},'nrows':'193'},False),
                                      ('extra',{**{k:str(v) for k,v in d.PARAMS.items()},'surprise':'1'},False)]:
            with tempfile.TemporaryDirectory(dir=ROOT/'review') as directory:
                here=Path(directory);build=here/'build';build.mkdir()
                (build/'out.json').write_text(json.dumps({'params':params}))
                args=['driver','--build',str(build),'--fixture','mock','--arrays','mock','--output',str(here/'out')]
                with patch.object(sys,'argv',args),patch.object(d,'load_fixture',return_value=(self.meta,self.arrays)),\
                     patch.object(d,'run_session',return_value={'status':'PASS_NATIVE_LAYOUT_TIMING_SIX_EPOCHS'}) as session,\
                     contextlib.redirect_stdout(io.StringIO()):
                    rc=d.main()
                self.assertEqual(rc,0 if accepted else 2)
                self.assertEqual(session.call_count,int(accepted))


class MainGateTests(unittest.TestCase):
    def simulate(self,fail=None):
        commands=[];memory_calls=[]
        with tempfile.TemporaryDirectory(dir=ROOT/'review') as directory:
            root=Path(directory)/'qeq-native192-timing-20260910-v1';root.mkdir()
            (root/'package_manifest.json').write_text(json.dumps({'files':{}}))
            (root/'fixture.json').write_text(json.dumps({'capacities':{'max_local_nnz':200,'max_local_nnz_cols':24,'max_local_nnz_rows':24},
                'geometry':{'nrows':192,'ncols':192,'width':8,'height':8,'local_vec_sz':3,'local_out_vec_sz':3,'y_pad_start_row_idx':24}}))
            def digest(path):
                if Path(path).name=='fixture.json':return d.MANIFEST_SHA
                if Path(path).name=='arrays.npz':return 'b1382067a9099e887de0725f059f4fa509569fcca6a07c3862979a49373df093'
                if path==r.IMAGE:return '4700f1f4544e0e30b7751840394c517b18ceaf6f35847790ac0bf46f0bfa6b6a'
                if Path(path).name=='cs_python':return '62ae6c68371b453c45b0913bb68c820f8dd4662255c12d15d6d82237da5551c6'
                raise AssertionError(path)
            def path(value):
                if value=='/proc/meminfo':return SimpleNamespace(read_text=lambda:'MemTotal: 16777216 kB\nMemAvailable: 8388608 kB\n')
                return Path(value)
            def command(label,args,limit,cwd):
                commands.append((label,args,limit,cwd))
                if label=='runtime':
                    (root/'trace-state.json').write_text(json.dumps({'files':[{'path':'trace'}] if fail=='trace' else []}))
                    (root/'runtime-output').mkdir()
                    result={'status':'PASS_NATIVE_LAYOUT_TIMING_SIX_EPOCHS','entrypoint_calls':6,'scalar_calls':4,'output_scalars':768}
                    if fail=='count':result['entrypoint_calls']=5
                    (root/'runtime-output/result.json').write_text(json.dumps(result))
                return label!=fail
            def memory():
                memory_calls.append(1)
                if fail=='memory':raise ValueError('injected static memory gate')
            with patch.object(r,'ROOT',root),patch.object(r,'DEADLINE',10**12),patch.object(r,'sha',side_effect=digest),\
                 patch.object(r,'Path',side_effect=path),patch.object(r.shutil,'disk_usage',return_value=SimpleNamespace(free=8*1024**3)),\
                 patch.object(r,'command',side_effect=command),patch.object(r,'memory',side_effect=memory),patch.dict(r.os.environ):
                r.main()
            result=json.loads((root/'operation.json').read_text())
        return result,commands,memory_calls

    def test_one_compile_then_memory_then_one_runtime_with_fixed_bounds(self):
        result,commands,memory=self.simulate()
        self.assertEqual(result['status'],'PASS_NATIVE_LAYOUT_TIMING_SIX_EPOCHS')
        self.assertEqual([(c[0],c[2]) for c in commands],[('compile',180),('runtime',480)])
        self.assertEqual(len(memory),1)
        args=[str(a) for a in commands[0][1]]
        self.assertIn('--fabric-dims=15,10',args);self.assertIn('--fabric-offsets=4,1',args)
        self.assertNotIn('--out-routes',args)

    def test_pre_runtime_failure_stops_and_runtime_receipts_cannot_false_pass(self):
        for fail,expectedcalls in [('compile',1),('memory',1),('runtime',2),('trace',2),('count',2)]:
            with self.subTest(fail=fail):
                result,commands,_=self.simulate(fail)
                self.assertNotEqual(result['status'],'PASS_NATIVE_LAYOUT_TIMING_SIX_EPOCHS')
                self.assertEqual(len(commands),expectedcalls)
                self.assertLessEqual(result['compile_invocations'],1)
                self.assertLessEqual(result['runtime_sessions_requested'],1)

    def test_one_transport_actual_bootstrap_ast_and_failed_capture_no_retry(self):
        calls=[]
        class Failed:
            returncode=255
            def wait(self,timeout=None):return self.returncode
        with tempfile.TemporaryDirectory(dir=ROOT/'review') as directory:
            here=Path(directory);(here/'package-v1').mkdir();raw=b'inert-offline-fixture'
            (here/'package-v1/package.tar.gz').write_bytes(raw)
            (here/'package-v1/identity.json').write_text(json.dumps({'bytes':len(raw),'sha256':l.digest(raw)}))
            with patch.object(l,'HERE',here),patch.object(l,'DEADLINE',10**12),\
                 patch.object(l.subprocess,'Popen',side_effect=lambda *a,**k:(calls.append((a,k)),Failed())[1]):
                with self.assertRaisesRegex(AssertionError,'SSH/bootstrap failed'):l.launch()
                with self.assertRaises(FileExistsError):l.launch()
            self.assertEqual(len(calls),1)
            intent=json.loads((here/'launch-v1/intent.json').read_text())
            self.assertFalse(intent['retry']);self.assertIn('ConnectionAttempts=1',intent['command'])
            import shlex
            cmd=shlex.split(intent['command'][-1]);self.assertEqual(cmd[:4],['python3','-B','-u','-c'])
            ast.parse(cmd[4])
            self.assertIn("m.isfile() and not p.is_absolute() and '..' not in p.parts",cmd[4])
            self.assertIn('signal.alarm(90)',cmd[4])


class WatchdogTests(unittest.TestCase):
    def simulate(self,fault=None):
        kills=[];popens=[]
        class Process:
            pid=787;rc=None
            def poll(self):return self.rc
            def wait(self,timeout=None):
                if fault=='term':r.request_termination(15,None)
                self.rc=0
                return self.rc
        proc=Process();live={'pids':[787]}
        def census(pgid):
            self.assertEqual(pgid,787)
            if fault=='census':raise RuntimeError('injected census error')
            return (0,live['pids'] if fault=='descendant' or proc.rc is None else [])
        def kill(pgid,sig):
            self.assertEqual(pgid,787);kills.append(int(sig));live['pids']=[]
            proc.rc=-int(sig)
        with tempfile.TemporaryDirectory(dir=ROOT/'review') as directory:
            root=Path(directory);(root/'logs').mkdir()
            if fault=='trace':
                (root/'simfab_traces').mkdir()
                with (root/'simfab_traces/trace').open('xb') as f:f.truncate(16*1024*1024+1)
            if fault=='log':
                with (root/'sim.log').open('xb') as f:f.truncate(1024*1024+1)
            counter=iter([100,221,222,223,224])
            with patch.object(r,'ROOT',root),patch.object(r,'DEADLINE',10**12),\
                 patch.object(r.subprocess,'Popen',side_effect=lambda *a,**k:(popens.append((a,k)),proc)[1]),\
                 patch.object(r,'group_rss',side_effect=census),patch.object(r.os,'killpg',side_effect=kill,create=True),\
                 patch.object(r.signal,'SIGKILL',9,create=True):
                if fault=='timeout':
                    with patch.object(r.time,'time',side_effect=lambda:next(counter)):
                        passed=r.command('runtime',['mock'],120,root)
                else:passed=r.command('runtime',['mock'],120,root)
            status=json.loads((root/'logs/runtime.status.json').read_text())
            trace=json.loads((root/'trace-state.json').read_text())
        return passed,status,trace,kills,popens

    def test_normal_command_has_one_owned_process_and_trace_receipt(self):
        passed,status,trace,kills,popens=self.simulate()
        self.assertTrue(passed);self.assertFalse(kills);self.assertEqual(len(popens),1)
        self.assertTrue(popens[0][1]['start_new_session']);self.assertEqual(trace['files'],[])

    def test_trace_log_timeout_and_outer_term_cannot_pass_and_terminate(self):
        for fault in ('trace','log','timeout','term'):
            with self.subTest(fault=fault):
                passed,status,trace,kills,popens=self.simulate(fault)
                self.assertFalse(passed);self.assertTrue(kills);self.assertEqual(len(popens),1)
                self.assertEqual(status['returncode'],-15)

    def test_leader_exit_descendant_is_failure_and_killed(self):
        passed,status,_,kills,_=self.simulate('descendant')
        self.assertFalse(passed);self.assertTrue(kills)
        self.assertEqual(status['owned_descendants_after_exit'],[787])

    def test_census_error_still_escalates_kill_and_fails_closed(self):
        passed,status,_,kills,_=self.simulate('census')
        self.assertFalse(passed);self.assertEqual(kills,[15,9])
        self.assertIsNotNone(status['monitor_error']);self.assertIsNotNone(status['termination_error'])

    def test_final_bootstrap_outer_guard_paths(self):
        import subprocess
        tree=ast.parse((ROOT/'launch_tiny.py').read_text())
        joined=next(n.value for n in ast.walk(tree) if isinstance(n,ast.Assign) and
                    any(isinstance(t,ast.Name) and t.id=='code' for t in n.targets))
        code=eval(compile(ast.Expression(joined),'<actual native bootstrap>','eval'),
                  {'raw':b'fake','digest':lambda b:'0'*64,'REMOTE':'/unused','DEADLINE':10**12})
        nodes=ast.parse(code).body
        begin=next(i for i,n in enumerate(nodes) if isinstance(n,ast.Assign) and
                   any(isinstance(t,ast.Name) and t.id=='runner_status' for t in n.targets))
        end=next(i for i,n in enumerate(nodes[begin:],begin) if isinstance(n,ast.Expr) and
                 isinstance(n.value,ast.Call) and isinstance(n.value.func,ast.Name) and n.value.func.id=='print')
        segment=compile(ast.Module(body=nodes[begin:end],type_ignores=[]),'<actual native outer guard>','exec')
        for outcomes,signals,timeouts,forced in [([2],[],[750],False),(['timeout',2],[15],[750,30],False),
                                                (['timeout','timeout',-9],[15,9],[750,30,10],True)]:
            waits=[];kills=[];spawn=[];sequence=iter(outcomes)
            class Child:
                pid=788;returncode=None
                def wait(self,timeout=None):
                    waits.append(timeout);value=next(sequence)
                    if value=='timeout':raise subprocess.TimeoutExpired('mock',timeout)
                    self.returncode=value;return value
            child=Child()
            with tempfile.TemporaryDirectory(dir=ROOT/'review') as directory:
                root=Path(directory)
                env={'root':root,'json':json,'signal':SimpleNamespace(SIGTERM=15,SIGKILL=9),
                     'os':SimpleNamespace(killpg=lambda pid,sig:kills.append(sig)),
                     'subprocess':SimpleNamespace(TimeoutExpired=subprocess.TimeoutExpired,
                         Popen=lambda *a,**k:(spawn.append((a,k)),child)[1])}
                exec(segment,env)
                receipt=json.loads((root/'bootstrap-runner-status.json').read_text())
            self.assertEqual(waits,timeouts);self.assertEqual(kills,signals);self.assertEqual(len(spawn),1)
            self.assertTrue(spawn[0][1]['start_new_session'])
            self.assertEqual(receipt['forced_kill'],forced)
            self.assertEqual(receipt['outer_timeout'],bool(signals))


if __name__=='__main__':unittest.main()
