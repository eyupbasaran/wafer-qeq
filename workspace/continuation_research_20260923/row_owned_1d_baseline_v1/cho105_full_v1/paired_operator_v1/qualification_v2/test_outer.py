"""Actual generated provenance/main with fake SDK boundary; no processes."""
import ast,copy,importlib.util,json,types,unittest
from pathlib import Path,PurePosixPath
from unittest import mock
import prepare_outer as p
import finalize_outer as f
import check_session

def jsonbytes(v):return json.dumps(v,sort_keys=True).encode()
def synthetic():
    cmraw=(p.HERE.parent/'candidate-v1/manifest.json').read_bytes();cm=json.loads(cmraw)
    files={'build/test%d'%i:str(i).encode() for i in range(36)}
    records={'operation.json':dict(status=p.driver.COMPILE_STATUS,compile_invocations=1,runtime_sessions_requested=0,
        scientific_entrypoints=0,stored_compute_images=35,input_arrays_sha256='1b2b987fe9490cf89bcfc578a32d57b98937cae4eb5ee4f2a5e2e2d811e856fd'),
        'logs/compile.status.json':dict(known_terminated=True,returncode=0),
        'memory.json':dict(stored_compute_images=35,max_low_memory_end=20000),
        'initialized-memory.json':dict(status='PASS_CHO105_COMPILED_ROW_OWNED_CSR_INITIALIZERS',compute_images=35,logical_elements_checked=13860,matrix_bytes_checked=41720)}
    original={n:jsonbytes(v) for n,v in records.items()};original['candidate-manifest.json']=cmraw
    for n in ('elf_gate.py','elf_initializers.py','initializer-manifest.json'):original[n]=b'{}'
    receipt=dict(job=p.COMPILE_JOB,returncode=0,files={n:p.identity(v) for n,v in files.items()}|
        {n:p.identity(v) for n,v in original.items()}|{'source/'+n:v for n,v in cm['sources'].items()})
    raw=jsonbytes(receipt);sha=p.identity(raw)['sha256'];files['provenance/compile-receipt.json']=raw;m=p.parent()
    for target,name in m.RECORDS.items():files[target]=original[name]
    files.update({'simulator_driver.py':(p.HERE/'driver.py').read_bytes(),'contract.py':(p.HERE/'contract.py').read_bytes(),
        'fixture/manifest.json':b'input','fixture/driver-inputs.npz':b'bits'})
    pins=dict(cold_start=True,pilot_abi=7,geometry=[7,5],compile_records=m.RECORDS,
        nonbuild_files={n:p.identity(v) for n,v in files.items() if not n.startswith('build/')},
        driver_cli=m.driver_cli(sha,'b'*64),driver_contract=p.driver_contract())
    out=p.sources(sha,20000,pins);files['remote_once.py']=out['remote_once.py'];scope=dict(__name__='paired_mock_remote',__file__='remote_once.py')
    exec(out['remote_once.py'],scope);return out,scope,files
def mock_main(scope,files,uid):
    path=p.PARENT.parent.parent/'mock_remote_preflight.py';raw=path.read_bytes()
    p.need(p.identity(raw)['sha256']=='a77f90f1d8cb2b2e99d6a0e81cf98f2c44a6bfc8f4d2296599b9f024ffdb579b','Pinned actual-main mock')
    text=raw.decode()
    for a,b in [('schema=f"cho105-abi{scope[\'PINS\'][\'pilot_abi\']}-full-runtime-v3"','schema="cho105-paired-operator-runtime-v2"'),
        ('start_entrypoints_max=1','start_entrypoints_max=16'),('H_applications_max=400','H_applications_max=8')]:
        p.need(text.count(a)==1,'Narrow mock scope anchor');text=text.replace(a,b)
    module=types.ModuleType('paired_main_mock');exec(compile(text,str(path)+':paired','exec'),module.__dict__)
    scope['SDK']=PurePosixPath('/home/ubuntu/software/cerebras/sdk/cs_sdk');scope['IMAGE']=scope['SDK']/'sdk-cbcore-2.10.0-sdk-202604101435-4586d3f0d8.sif'
    return module.exercise(scope,files,uid)
class Tests(unittest.TestCase):
    def test_nested_import_and_no_unclosed_prepare(self):
        for seconds in (True,1199,1201,1200.0):
            with self.assertRaises(ValueError):p.bounds(seconds)
        with self.assertRaises((ValueError,FileNotFoundError)):p.compile_gate('a'*64)
        with mock.patch.object(p,'compile_gate',side_effect=ValueError('Actual compile absent')):
            with self.assertRaisesRegex(ValueError,'Actual compile absent'):p.prepare('a'*64,p.FIXTURE_SHA)
        self.assertFalse(p.OUT.exists())
    def test_closed_provenance_and_exact_counts(self):
        out,scope,files=synthetic();proof=scope['validate_provenance'](files);self.assertEqual(proof['pilot_abi'],7);self.assertIs(proof['full_solver_requested'],False)
        for n in ('candidate-manifest.json','provenance/compile-receipt.json','build/test3'):
            bad=dict(files);bad[n]+=b' '
            with self.assertRaises(ValueError):scope['validate_provenance'](bad)
        value=dict(p.driver_contract(),primary_error=None,stop_error=None,counters=check_session.EXPECTED_COUNTS.copy())
        scope['verify_driver_result'](value);value['counters']['sum_launch_calls']=7
        with self.assertRaises(ValueError):scope['verify_driver_result'](value)
    def test_actual_main_through_one_sdk_stub(self):
        for uid in (1000,35):
            out,scope,files=synthetic();rc,result,calls=mock_main(scope,files,uid)
            self.assertEqual(rc,2)
            if uid==1000:
                self.assertEqual(result['status'],'FAIL_RUNTIME');self.assertEqual(len(calls),1);self.assertEqual(calls[0]['limit'],1200);self.assertNotIn('error',result)
            else:self.assertEqual(result['status'],'FAIL_PREFLIGHT');self.assertEqual(calls,[])
    def test_detached_fixed_scope_and_deadline(self):
        out,scope,files=synthetic();tree=ast.parse(out['launch_once.py'])
        contract=ast.literal_eval(next(n.value for n in tree.body if isinstance(n,ast.Assign) and isinstance(n.targets[0],ast.Name) and n.targets[0].id=='TRANSPORT_CONTRACT'))
        self.assertEqual((contract['outer_seconds'],contract['deadline_epoch'],contract['publication_margin_seconds']),(1440,1790190000,180))
        self.assertIn(b'start_entrypoints_max=16,H_applications_max=8',out['lifecycle.py'])
        self.assertIn(b"paired_operator_v1/compile_control_v2'",out['launch_once.py']);self.assertIn(b"CANDIDATE=HERE.parent/'candidate-v1'",out['launch_once.py'])
        self.assertIn(b'os.getuid() == 1000',out['remote_once.py']);self.assertNotIn(b'os.getuid() == 35',out['remote_once.py'])
        self.assertIn(("schema='"+p.SCHEMA+"'").encode(),out['lifecycle.py']);self.assertNotIn(b'cho105-abi6-full-runtime',out['lifecycle.py'])
    def test_actual_nested_generated_imports(self):
        out,scope,files=synthetic();original=importlib.util.spec_from_file_location
        class MemoryLoader:
            def __init__(self,name,path):self.name=name;self.path=path
            def create_module(self,spec):return None
            def exec_module(self,module):
                module.__file__=str(self.path);exec(compile(out[self.path.name],str(self.path),'exec'),module.__dict__)
        def spec(name,path,*a,**k):
            path=Path(path)
            if path==p.OUT/'remote_once.py':return importlib.util.spec_from_loader(name,MemoryLoader(name,path))
            return original(name,path,*a,**k)
        with mock.patch('importlib.util.spec_from_file_location',side_effect=spec),mock.patch('subprocess.run',side_effect=AssertionError('No process')):
            modules={}
            for name in ('launch_once.py','acknowledge_once.py','collector.py'):
                module=types.ModuleType('test_'+name);module.__file__=str(p.OUT/name);exec(compile(out[name],module.__file__,'exec'),module.__dict__);modules[name]=module
            self.assertEqual(modules['launch_once.py'].WORKSPACE,p.WORKSPACE)
            self.assertEqual(modules['acknowledge_once.py'].TRANSPORT,p.WORKSPACE/'continuation_research_20260912/full3000_operator_v1/runtime_once.py')
            self.assertEqual(modules['collector.py'].PARENT,p.ROW/'strict_full_progress_compile_v1/collector.py')
            with mock.patch.dict('sys.modules',{'collector':modules['collector.py']}):
                life=types.ModuleType('test_lifecycle');life.__file__=str(p.OUT/'lifecycle.py');exec(compile(out['lifecycle.py'],life.__file__,'exec'),life.__dict__)
            with self.assertRaises(FileNotFoundError):modules['launch_once.py'].prior()
    def test_ack_fail_closed(self):
        good=dict(status='PASS_EXACT_RECEIPT_ACKNOWLEDGED',receipt_sha256='a'*64,job=p.JOB,returncode=0,ssh_known_terminated=True,
            remote_completion_confirmed=True,acknowledged_operation_status=p.RUNTIME_STATUS,acknowledged_operation_returncode=0,
            acknowledged_runtime_sessions=1,all_jobs_received=True,exact_received_transition_only=True,shutdown_timer_cancelled=True,
            final_shutdown_requested=False,final_deadline_uptime=None,scientific_success_required=False,live_compiler_linker_container_simulator=[])
        f.verify_ack(good,'a'*64)
        for n,v in [('receipt_sha256','b'*64),('acknowledged_runtime_sessions',2),('final_shutdown_requested',True),('live_compiler_linker_container_simulator',[1])]:
            bad=dict(good);bad[n]=v
            with self.assertRaises(ValueError):f.verify_ack(bad,'a'*64)
    def test_corrected_core_and_preserved_fixture(self):
        self.assertEqual(p.c.H_TERMINAL_PHASE,5)
        self.assertIs(p.driver.c,p.c)
        self.assertIs(f.c,p.c)
        self.assertEqual(p.COMPILE_BASE,p.HERE.parent/'compile_control_v2')
        self.assertEqual(p.OUT,p.HERE.parent/'runtime_control_v2')
        self.assertEqual(p.FIXTURE,p.HERE.parent/'qualification/fixture-v1')
        self.assertEqual(p.identity((p.FIXTURE/'manifest.json').read_bytes())['sha256'],p.FIXTURE_SHA)
        fixture,meta=p.c.load_fixture(p.FIXTURE,p.FIXTURE_SHA)
        self.assertEqual(meta['archive']['sha256'],'803f7f9da710d1b7a9d6ea2b1a50084598f6f3894dd12a8753aed1bd19ae31a0')
        self.assertFalse((p.HERE/'fixture-v1').exists())
        out,scope,files=synthetic()
        self.assertEqual(files['contract.py'],(p.HERE/'contract.py').read_bytes())
        self.assertIn(b'H_TERMINAL_PHASE=5',files['contract.py'])
        scope['validate_provenance'](files)
    def test_finalizer_failure_exit_status(self):
        self.assertEqual(f.exit_code(dict(status='FAIL_PAIRED_COMPONENT_EVIDENCE_JOIN')),2)
        self.assertEqual(f.exit_code(dict(status='PASS_LOCAL_COMPONENT_RAW_AND_ARITHMETIC')),2)
        self.assertEqual(f.exit_code(dict(status='PASS_NATIVE_CHO105_PAIRED_COMPONENT')),0)
if __name__=='__main__':unittest.main()
