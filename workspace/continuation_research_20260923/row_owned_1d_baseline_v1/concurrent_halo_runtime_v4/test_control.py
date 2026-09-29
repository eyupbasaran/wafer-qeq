"""Synthetic successful-envelope regressions; no new ELF, SDK, SSH, or native claim."""
import ast,builtins,contextlib,copy,io,json,shutil,stat,tempfile,types,unittest
from pathlib import Path,PurePosixPath
from unittest import mock
import derive
import prepare_outer as p
import compile_admission as a
import finalize_outer as final
OLD_TEST_SHA='f7510944998bed4c11c6a7bff26c0af786dad1638da1ac4a070aecb61c3d50bb'
ORIGINAL_IMPORT=builtins.__import__
def no_numpy(name,*args,**kwargs):
    if name.split('.')[0] in ('numpy','scipy','cerebras','contract','compile_admission','simulator_driver'):
        raise AssertionError('Non-stdlib host import '+name)
    return ORIGINAL_IMPORT(name,*args,**kwargs)
def put(path,raw):
    path.parent.mkdir(parents=True,exist_ok=True)
    with path.open('xb') as f:f.write(raw)
def js(value):return (json.dumps(value,indent=2,allow_nan=False)+'\n').encode()

class Tests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        # Old ELF bytes test only the unchanged72 metadata objects. These bytes are
        # deliberately NOT represented as a real corrected-source compilation.
        cls.stage=Path(tempfile.mkdtemp(prefix='halo-v4-SYNTHETIC-envelope-',dir=p.BASE))
        cls.source=cls.stage/'source';cls.source.mkdir();cls.compile=cls.stage/'synthetic-compile'
        cls.compiled=cls.compile/'attempt-v1/retrieved';cls.compiled.mkdir(parents=True)
        cls.control=Path(tempfile.mkdtemp(prefix='halo-v4-SYNTHETIC-control-',dir=p.BASE));cls.control.rmdir()
        old=p.BASE/'concurrent_halo_compile_v2/attempt-v1/retrieved'
        for q in p.HERE.iterdir():
            if q.is_file():shutil.copyfile(q,cls.source/q.name)
        shutil.copytree(p.INPUTS,cls.source/'inputs-v1')
        shutil.copytree(p.HERE/'tests-v1',cls.source/'tests-v1')
        put(cls.source/'control-tests-v2/result.json',js(dict(passed=True,known_terminated=True,returncode=0,failure=None,synthetic_staging_only=True)))
        shutil.copytree(old/'build',cls.compiled/'build')
        for name in ('memory.json','elf_gate.py','initializer-manifest.json','logs/compile.status.json'):
            put(cls.compiled/name,(old/name).read_bytes())
        put(cls.compiled/'candidate-manifest.json',(p.CANDIDATE/'manifest.json').read_bytes())
        for q in (p.CANDIDATE/'source').rglob('*'):
            if q.is_file():put(cls.compiled/'source'/q.relative_to(p.CANDIDATE/'source'),q.read_bytes())
        elf=p.load(p.HERE/'elf_metadata.py','halo_v4_test_real_ELF_inspector')
        initialized=elf.inspect_build(cls.compiled/'build',p.read(cls.compiled/'initializer-manifest.json'))
        put(cls.compiled/'initialized-memory.json',js(initialized))
        op=dict(status=p.c.COMPILE_STATUS,candidate_manifest_sha256=p.c.CANDIDATE_SHA,compile_invocations=1,runtime_sessions_requested=0,scientific_entrypoints=0)
        put(cls.compiled/'operation.json',js(op))
        records={q.relative_to(cls.compiled).as_posix():p.item(q.read_bytes()) for q in cls.compiled.rglob('*') if q.is_file()}
        receipt=dict(job=p.c.COMPILE_JOB,returncode=0,files=records,synthetic_test_only=True)
        put(cls.compiled/'retrieval-manifest.json',js(receipt));cls.receipt=p.item(js(receipt))['sha256']
        ack=dict(status='PASS_EXACT_RECEIPT_ACKNOWLEDGED',job=p.c.COMPILE_JOB,receipt_sha256=cls.receipt,
            acknowledged_operation_status=p.c.COMPILE_STATUS,acknowledged_operation_returncode=0,acknowledged_runtime_sessions=0,
            returncode=0,ssh_known_terminated=True,remote_completion_confirmed=True,all_jobs_received=True,exact_received_transition_only=True,
            shutdown_timer_cancelled=True,final_shutdown_requested=False,final_deadline_uptime=None,live_compiler_linker_container_simulator=[])
        put(cls.compile/'acknowledgement-v1/result.json',js(ack));cls.ack=p.item(js(ack))['sha256']
        put(cls.compile/'attempt-v1/result.json',js(dict(synthetic_test_only=True)))
        a.RECEIPT_SHA=cls.receipt;a.ACK_SHA=cls.ack;a.OPERATION_SHA=p.item(js(op))['sha256']
        wrapper=dict(status='PASS_ACTUAL_SUCCESSFUL_COMPILE_INITIALIZERS',compile_receipt_sha256=cls.receipt,compile_ack_sha256=cls.ack,initializer_proof=initialized)
        a.REPLAY_SHA=p.item(js(wrapper))['sha256']
        cls.original_gate=staticmethod(p.compile_gate)
        def gate(receipt):
            if receipt!=cls.receipt:raise ValueError('Exact synthetic receipt')
            return dict(synthetic_test_only=True,receipt_sha256=receipt,original_status=p.c.COMPILE_STATUS,original_returncode=0)
        cls.patches=[mock.patch.multiple(p,HERE=cls.source,OUT=cls.control,COMPILE_BASE=cls.compile,COMPILED=cls.compiled,INPUTS=cls.source/'inputs-v1',compile_gate=gate),mock.patch.object(a,'HERE',cls.source)]
        for patch in cls.patches:patch.start()
        with contextlib.redirect_stdout(io.StringIO()):cls.prepared=p.prepare(cls.receipt)
        cls.launcher=p.load(cls.control/'launch_once.py','halo_v4_generated_launcher')
        cls.files,cls.proof=cls.launcher.payload()
        p.load(cls.control/'collector.py','collector');cls.life=p.load(cls.control/'lifecycle.py','halo_v4_generated_lifecycle')
        calls=[]
        def stub(command,**kwargs):
            calls.append(command);tree=ast.parse(kwargs['input'].decode());bindings={}
            for n in tree.body:
                if not isinstance(n,ast.Assign):break
                if len(n.targets)==1 and isinstance(n.targets[0],ast.Name):bindings[n.targets[0].id]=ast.literal_eval(n.value)
            assert bindings['prior_receipt']==cls.receipt and bindings['prior_job']==p.c.COMPILE_JOB
            cls.manifest=p.read(cls.control/'runtime-v1/intent.json')['manifest']
            cls.launch_intent=cls.life.expected_launch_intent(cls.launcher,cls.manifest,(cls.control/'runtime-v1/package.tar.gz').read_bytes())
            response=dict(status='PASS_DETACHED_PROCESS_CREATED_ONLY',job=p.JOB,namespace=p.NAMESPACE,pid=1234,deadline_epoch=cls.manifest['deadline_epoch'],
                operation_complete=False,evidence_retrieved=False,automatic_retry=False,launch_intent_sha256=p.item(json.dumps(cls.launch_intent,indent=2,allow_nan=False).encode())['sha256'])
            kwargs['stdout'].write(('DETACHED '+json.dumps(response)+'\n').encode());return types.SimpleNamespace(returncode=0)
        with mock.patch.object(cls.launcher,'prior',return_value=cls.receipt),mock.patch.object(cls.life.subprocess,'run',side_effect=stub),contextlib.redirect_stdout(io.StringIO()):
            assert cls.life.launch(cls.launcher)==0
        assert len(calls)==1
        cls.package=cls.control/'synthetic-only-local-package';cls.package.mkdir()
        for n,b in cls.files.items():put(cls.package/n,b)
        cls.scope=cls.launcher.remote.__dict__
        raw=(p.BASE/'concurrent_halo_runtime_v2/test_correction.py').read_bytes();assert p.item(raw)['sha256']==OLD_TEST_SHA
        text=raw.decode();fn=ast.get_source_segment(text,next(n for n in ast.parse(text).body if isinstance(n,ast.FunctionDef) and n.name=='exercise'))
        fn=fn.replace('    changes=dict(',"    helpers['host_halo_initializer']=types.SimpleNamespace(inspect_build=lambda ignored,init:actual_elf.inspect_build(actual_package/'build',init))\n    changes=dict(")
        g=dict(p=p,io=io,json=json,types=types,stat=stat,mock=mock,PurePosixPath=PurePosixPath,actual_elf=elf,actual_package=cls.package)
        exec(compile(fn,'pinned-boundary-only-test-adaptation','exec'),g);cls.exercise=staticmethod(g['exercise'])
        put(cls.stage/'SYNTHETIC_ONLY.json',js(dict(compiled_source_qualified=False,native_execution=False,SDK_calls=0,network_connections=0,
            old_ELF_metadata_only=True,successful_envelope_is_synthetic=True,actual_future_compile_gate_not_bypassed=True)))
    @classmethod
    def tearDownClass(cls):
        for patch in reversed(cls.patches):patch.stop()
        a.RECEIPT_SHA=a.ACK_SHA=a.OPERATION_SHA=a.REPLAY_SHA=None
    def test_generated_manifest_enters_actual_main_stdlib_only(self):
        with mock.patch('builtins.__import__',side_effect=no_numpy):
            rc,op,calls=self.exercise(self.scope,self.files,self.manifest,self.launch_intent)
        self.assertEqual((rc,op['status'],len(calls)),(2,'FAIL_RUNTIME',1),op)
        self.assertEqual(calls[0]['limit'],600);self.assertEqual(self.manifest['transport_contract'],self.scope['DETACHED_CONTRACT'])
        self.assertEqual(self.manifest['transport_contract']['outer_seconds'],840)
    def test_regressions_reject_before_sdk(self):
        with mock.patch.dict(self.scope,{'DETACHED_CONTRACT':self.scope['DETACHED_CONTRACT']|{'outer_seconds':2040}}):
            _,op,calls=self.exercise(self.scope,self.files,self.manifest,self.launch_intent)
        self.assertEqual(calls,[]);self.assertIn('Exact source-bound detached',op['error'])
        _,op,calls=self.exercise(self.scope,self.files,self.manifest,self.launch_intent,uid=12)
        self.assertEqual(calls,[]);self.assertEqual(op['status'],'FAIL_PREFLIGHT')
        wrong=copy.deepcopy(self.launch_intent);wrong['package_manifest_sha256']='0'*64
        _,op,calls=self.exercise(self.scope,self.files,self.manifest,wrong);self.assertEqual(calls,[])
    def test_real_stdlib_preflight_and_input_tamper(self):
        scope=dict(__name__='stdlib_only_remote',__file__=str(self.package/'remote_once.py'))
        with mock.patch('builtins.__import__',side_effect=no_numpy):
            exec(compile(self.files['remote_once.py'],scope['__file__'],'exec'),scope)
            proof=scope['host_preflight'](self.package,self.files)
            self.assertEqual(proof['initializer_objects'],72);self.assertFalse(proof['host_numpy_imported'])
            for n in ('inputs/manifest.json','inputs/inputs.npz'):
                with self.assertRaises(ValueError):scope['host_preflight'](self.package,self.files|{n:self.files[n]+b'tamper'})
    def test_real_successful_initializer_and_driver_admission(self):
        proof=p.driver_proof(p.item((p.INPUTS/'manifest.json').read_bytes())['sha256'])
        self.assertFalse(proof['initializer_correction']['format_failure_exception_used']);self.assertFalse(proof['native_execution_proven'])
        with self.assertRaises(ValueError):a.verify(self.compiled,self.compiled/'build','0'*64,self.ack)
        with self.assertRaises(ValueError):a.verify(self.compiled,self.compiled/'build',self.receipt,'0'*64)
        with self.assertRaises((ValueError,FileNotFoundError)):self.original_gate(self.receipt)
    def test_compile_failure_never_admitted(self):
        bad=p.read(self.compiled/'retrieval-manifest.json');bad['returncode']=2;raw=js(bad);newsha=p.item(raw)['sha256']
        real=p.c.read
        def read(path,*args):return raw if Path(path)==self.compiled/'retrieval-manifest.json' else real(path,*args)
        with mock.patch.object(p.c,'read',side_effect=read),self.assertRaisesRegex(ValueError,'Successful exact compiler'):
            a.verify(self.compiled,self.compiled/'build',newsha,self.ack)
    def test_fatal_supervisor_and_final_custody(self):
        self.assertEqual(p.item(self.files['process_support.py'])['sha256'],p.FATAL_SHA)
        state=dict(status='PASS_COMMAND',known_terminated=True,returncode=0,termination=None)
        for n in ('simulator_fatal','timeout','trace_limit_exceeded','simlog_limit_exceeded','hostlog_limit_exceeded','monitor_error','spawn_error','descendants_after_leader_exit'):state[n]=None
        final.clean_runtime(state)
        with self.assertRaises(ValueError):final.clean_runtime(state|dict(simulator_fatal={'line':'@1 FATAL: test'}))
    def test_new_scope_three_entries_full_reads_and_unchanged_payload(self):
        self.assertEqual(self.manifest['transport_entries'],3);self.assertEqual(self.manifest['start_entrypoints_max'],3)
        self.assertEqual(p.COUNTERS['d2h_calls'],72);self.assertEqual(p.COUNTERS['h2d_calls'],6)
        self.assertIn('concurrent_halo_compile_v3',(self.control/'launch_once.py').read_text())
        self.assertNotIn('concurrent_halo_runtime_v2',(self.control/'launch_once.py').read_text())
        self.assertEqual(p.item((p.INPUTS/'inputs.npz').read_bytes())['sha256'],'fa8d80d0c4dc1cf7db468ff716ea19d058a36ef656c449e4b136f0f4526adaea')
        ack=p.load(self.control/'acknowledge_once.py','halo_v4_generated_ACK');query=ack.remote_query('a'*64)
        self.assertIn(p.JOB,query);self.assertIn(p.NAMESPACE,query);compile(query,'not executed','exec')
        self.assertFalse(any('oracle' in n or 'check_session' in n for n in self.files))
    def test_exact_reversible_source_derivation(self):
        old,out=derive.derive()
        for name,raw in out.items():self.assertEqual((derive.HERE/name).read_bytes(),raw,name)
        self.assertEqual(derive.function(out['driver.py'].decode(),'run_session'),derive.function(old['driver.py'].decode(),'run_session'))
        self.assertEqual(out['inputs-v1/inputs.npz'],old['inputs-v1/inputs.npz'])
if __name__=='__main__':unittest.main()
