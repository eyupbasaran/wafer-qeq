"""Synthetic package, real nested imports and mocked Linux preflight. No SDK."""
import ast,hashlib,json,sys,types,unittest
from pathlib import Path,PurePosixPath
from unittest import mock
import prepare_outer as p
import finalize_outer as f

def jb(v):return json.dumps(v,sort_keys=True).encode()
def synthetic():
    m=p.parent();candidate=(p.HERE.parent/'candidate-v2/manifest.json').read_bytes();cm=json.loads(candidate)
    files={f'build/test{i}':str(i).encode() for i in range(36)}
    records={'operation.json':dict(status=p.driver.COMPILE_STATUS,compile_invocations=1,runtime_sessions_requested=0,
        scientific_entrypoints=0,stored_compute_images=35,input_arrays_sha256=p.c.MATRIX_SHA),
        'logs/compile.status.json':dict(known_terminated=True,returncode=0),
        'memory.json':dict(stored_compute_images=35,max_low_memory_end=20000),
        'initialized-memory.json':dict(status='PASS_CHO105_COMPILED_ROW_OWNED_CSR_INITIALIZERS',compute_images=35,logical_elements_checked=13860,matrix_bytes_checked=41720)}
    original={n:jb(v) for n,v in records.items()};original['candidate-manifest.json']=candidate
    for n in ('elf_gate.py','elf_initializers.py','initializer-manifest.json'):original[n]=b'{}'
    receipt=jb(dict(job=p.COMPILE_JOB,returncode=0,files={n:p.identity(v) for n,v in files.items()}|
        {n:p.identity(v) for n,v in original.items()}|{'source/'+n:v for n,v in cm['sources'].items()}))
    sha=p.identity(receipt)['sha256'];files['provenance/compile-receipt.json']=receipt
    for target,n in m.RECORDS.items():files[target]=original[n]
    files.update({'simulator_driver.py':b'driver','contract.py':b'contract','fixture/manifest.json':b'input','fixture/driver-inputs.npz':b'bits'})
    pins=dict(cold_start=True,pilot_abi=8,geometry=[7,5],compile_records=m.RECORDS,
        nonbuild_files={n:p.identity(v) for n,v in files.items() if not n.startswith('build/')},
        driver_cli=m.driver_cli(sha,'b'*64),driver_contract=p.driver_contract())
    out=p.sources(sha,20000,pins,1200);files['remote_once.py']=out['remote_once.py']
    scope=dict(__name__='synthetic_ABI8_remote',__file__='remote_once.py');exec(out['remote_once.py'],scope)
    return out,scope,files
def exercise(scope,files,uid):
    path=p.BASE/'cho105_full_v1/runtime_tools/mock_remote_preflight.py';raw=path.read_bytes()
    p.need(hashlib.sha256(raw).hexdigest()=='a77f90f1d8cb2b2e99d6a0e81cf98f2c44a6bfc8f4d2296599b9f024ffdb579b','Pinned no-process mock helper')
    text=raw.decode();text=p.parent().replace(text,'schema=f"cho105-abi{scope[\'PINS\'][\'pilot_abi\']}-full-runtime-v3"','schema='+repr(p.SCHEMA))
    text=p.parent().replace(text,'H_applications_max=400','H_applications_max=825')
    m=types.ModuleType('ABI8_mock_main');exec(compile(text,str(path)+':ABI8','exec'),m.__dict__)
    # Windows import of remote source creates WindowsPath constants; the target
    # is Linux. Match that environment solely inside the no-process mock.
    with mock.patch.dict(scope,{k:PurePosixPath(str(scope[k]).replace('\\','/')) for k in ('SDK','IMAGE')}):return m.exercise(scope,files,uid)

class Tests(unittest.TestCase):
    def test_frozen_scope_and_provenance(self):
        out,s,files=synthetic();v=s['validate_provenance'](files)
        self.assertEqual(v['geometry'],[7,5]);self.assertEqual(v['pilot_abi'],8);self.assertEqual(s['BOUNDS'],p.bounds(1200))
        self.assertIn(b'os.getuid() == 1000',out['remote_once.py']);self.assertNotIn(b'os.getuid() == 35',out['remote_once.py'])
        for n in ('candidate-manifest.json','provenance/compile-receipt.json','provenance/initialized-memory.json','build/test3'):
            bad=dict(files);bad[n]+=b' '
            with self.assertRaises(ValueError):s['validate_provenance'](bad)
        r=dict(p.driver_contract(),primary_error=None,stop_error=None,counters=dict(runtime_constructors_requested=1,load_calls=1,run_calls=1,h2d_calls=1,start_launch_calls=1,d2h_calls=32,stop_calls=1))
        s['verify_driver_result'](r);r['counters']['d2h_calls']=27
        with self.assertRaises(ValueError):s['verify_driver_result'](r)
    def test_actual_main_reaches_one_stub(self):
        out,s,files=synthetic()
        rc,r,calls=exercise(s,files,1000);self.assertEqual(rc,2);self.assertEqual(r['status'],'FAIL_RUNTIME');self.assertEqual(len(calls),1);self.assertEqual(calls[0]['limit'],1200)
        for uid in (35,999,0):
            rc,r,calls=exercise(s,files,uid);self.assertEqual(r['status'],'FAIL_PREFLIGHT');self.assertEqual(calls,[])
    def test_real_nested_imports(self):
        out,s,files=synthetic();folder=p.HERE.parent/'path-smoke-runtime-v1';self.assertFalse(folder.exists());folder.mkdir()
        for n,raw in out.items():
            with (folder/n).open('xb') as f:f.write(raw)
        with (folder/'SYNTHETIC_ONLY.txt').open('x') as f:f.write('Source import test only. No actual receipt/preparation/intent. Never launch.\n')
        old=list(sys.path);saved={n:sys.modules.pop(n,None) for n in ('collector','lifecycle')};sys.path.insert(0,str(folder))
        try:
            with mock.patch('subprocess.Popen',side_effect=AssertionError('No process')),mock.patch('subprocess.run',side_effect=AssertionError('No process')):
                launch=p.load(folder/'launch_once.py','ABI8_nested_launch');ack=p.load(folder/'acknowledge_once.py','ABI8_nested_ack')
                collector=p.load(folder/'collector.py','ABI8_nested_collector');life=p.load(folder/'lifecycle.py','ABI8_nested_lifecycle')
                self.assertEqual(launch.WORKSPACE,p.ROOT);self.assertEqual(launch.TRANSPORT,ack.TRANSPORT);self.assertTrue(launch.TRANSPORT.is_file())
                self.assertEqual(launch.COMPILE,p.COMPILE_BASE);self.assertEqual(launch.CANDIDATE,p.HERE.parent/'candidate-v2')
                self.assertEqual(collector.PARENT,p.BASE/'strict_full_progress_compile_v1/collector.py')
                compile(launch.bootstrap(),'detached-bootstrap','exec');compile(collector.query(p.JOB,p.NAMESPACE,'a'*64,launch.t.GUARD_SHA,0,True),'read-only-query','exec')
                self.assertEqual(launch.remote.JOB,p.JOB);self.assertEqual(ack.JOB,p.JOB)
                self.assertIn('H_applications_max=825',out['lifecycle.py'].decode())
        finally:
            sys.path[:]=old
            for n,v in saved.items():
                sys.modules.pop(n,None)
                if v is not None:sys.modules[n]=v
    def test_no_preparation_before_actual_receipt(self):
        self.assertFalse(p.OUT.exists())
        with mock.patch.object(p,'compile_gate',side_effect=ValueError('No actual compile')):
            with self.assertRaisesRegex(ValueError,'actual compile'):p.prepare('a'*64,1200,'b'*64)
        self.assertFalse(p.OUT.exists())
        for seconds in (True,1199,1201,2400):
            with self.assertRaises(ValueError):p.bounds(seconds)
    def test_classification_requires_endpoint_and_preserves_caps(self):
        for verdict,accepted in [('PASS_SOURCE_LEVEL_ONLINE_AND_ENDPOINT',True),('FAIL_INDEPENDENT_ENDPOINT_GATES',False),('AUDITED_SCIENTIFIC_NONACCEPTANCE',False),('AUDITED_REPORTED_ERROR_OUTCOME',False)]:
            local=dict(status='PASS_LOCAL_RAW_AND_TERMINAL_AUDIT_COMPLETED',native_execution_proven=False,exact_compile_and_runtime_custody_join_pending=True,
                terminal_outcome=verdict,native_endpoint_candidate_pending_custody=accepted,numerical=dict(online_and_independent_endpoint_pass=accepted,endpoint=dict(endpoint_joint_pass=True)))
            _,got=f.classify(local);self.assertIs(got,accepted)
    def test_actual_component_receipt_still_required(self):
        src=Path(p.__file__).read_text();self.assertIn("m.predecessor(recorded['receipt_sha256'])",src);self.assertIn("proof==recorded",src)
        self.assertIn('component_gate()',src);self.assertFalse(p.OUT.exists())

if __name__=='__main__':unittest.main(verbosity=2)
