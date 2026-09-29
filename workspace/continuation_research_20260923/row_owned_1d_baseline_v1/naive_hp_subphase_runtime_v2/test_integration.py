"""Actual nested imports and generated main with an in-memory Linux host only.

Real package/provenance checks run. ELF inspection, Linux identity/resource APIs,
and the single SDK command are stubbed; subprocess entrypoints are forbidden.
No operational controls, fixture outputs, compiler, or SDK execution are created.
"""
import importlib.util,json,sys,unittest
from pathlib import Path,PurePosixPath
from unittest import mock
import prepare_outer as p

HELPER=p.BASE/'cho105_full_v1/runtime_tools/mock_remote_preflight.py'
HELPER_SHA='a77f90f1d8cb2b2e99d6a0e81cf98f2c44a6bfc8f4d2296599b9f024ffdb579b'

def exercise(scope,files,uid=1000):
    # Reuse the independently reviewed no-process host stand-ins. Only the
    # synthetic package scope changes from CHO fullsolve to this one product.
    text=p.pin(HELPER,HELPER_SHA).decode()
    text=p.once(text,'schema=f"cho105-abi{scope[\'PINS\'][\'pilot_abi\']}-full-runtime-v3"',
        'schema='+repr(p.SCHEMA))
    text=p.once(text,'H_applications_max=400','H_applications_max=1')
    ns={'__name__':'profile_mock_linux_host','__file__':str(HELPER)}
    exec(compile(text,str(HELPER),'exec'),ns)
    # The generated module was imported by Windows Python; emulate Linux path
    # construction for its two pre-existing constant paths as well as Path().
    linux={n:PurePosixPath(str(scope[n]).replace('\\','/')) for n in ('SDK','IMAGE')}
    with mock.patch.dict(scope,linux):return ns['exercise'](scope,files,uid)

def synthetic():
    parent=p.parent();candidate=(p.CANDIDATE/'manifest.json').read_bytes();cm=json.loads(candidate)
    def encode(v):return json.dumps(v,sort_keys=True).encode()
    files={f'build/mock-{i}':str(i).encode() for i in range(1001)}
    records={
        'operation.json':dict(status=p.COMPILE_STATUS,compile_invocations=1,runtime_sessions_requested=0,
            scientific_entrypoints=0,stored_compute_images=1000,input_arrays_sha256=p.c.MATRIX_ARCHIVE_SHA),
        'logs/compile.status.json':dict(known_terminated=True,returncode=0),
        'memory.json':dict(stored_compute_images=1000,max_low_memory_end=40000),
        'initialized-memory.json':dict(status='PASS_FULL3000_COMPILED_ROW_OWNED_CSR_INITIALIZERS',
            compute_images=1000,logical_elements_checked=2624000,matrix_bytes_checked=7876000)}
    original={n:encode(v) for n,v in records.items()};original['candidate-manifest.json']=candidate
    for n in ('elf_gate.py','elf_initializers.py','initializer-manifest.json'):original[n]=b'{}'
    receipt=encode(dict(job=p.COMPILE_JOB,returncode=0,files={n:p.item(raw) for n,raw in files.items()}
        |{n:p.item(raw) for n,raw in original.items()}|{'source/'+n:v for n,v in cm['sources'].items()}))
    sha=p.item(receipt)['sha256'];files['provenance/compile-receipt.json']=receipt
    for target,n in parent.RECORDS.items():files[target]=original[n]
    files.update({'simulator_driver.py':(p.HERE/'driver.py').read_bytes(),
        'contract.py':(p.HERE/'contract.py').read_bytes(),'timestamps.py':(p.HERE/'timestamps.py').read_bytes(),
        'checkpoint/native-manifest.json':b'mock-manifest','checkpoint/native-inputs.npz':b'mock-q55',
        'fixture/manifest.json':b'mock-prefix-manifest','fixture/matrix-prefixes.npz':b'mock-prefixes',
        'process_support.py':b'mock-command-boundary'})
    pins=dict(checkpoint_update=55,geometry=[40,25],compile_records=parent.RECORDS,
        nonbuild_files={n:p.item(v) for n,v in files.items() if not n.startswith('build/')},
        driver_cli=parent.driver_cli(sha),driver_contract=p.driver_contract())
    out=p.sources(sha,40000,pins);files['remote_once.py']=out['remote_once.py']
    scope={'__name__':'mock_profile_remote','__file__':str(p.OUT/'remote_once.py')}
    exec(compile(out['remote_once.py'],scope['__file__'],'exec'),scope)
    return out,scope,files

class Tests(unittest.TestCase):
    def test_actual_nested_imports_and_paths(self):
        with mock.patch('subprocess.Popen',side_effect=AssertionError('No process')),mock.patch('subprocess.run',side_effect=AssertionError('No process')):
            parent=p.parent();nested=parent.parent()
            self.assertTrue(callable(nested['sources']))
            self.assertTrue(parent.PARENT.is_file())
            # Actual source modules load in their true nested directories; a
            # valid-looking receipt must reach the absent preparation file,
            # rather than fail an import, geometry, or inherited path join.
            self.assertFalse(p.COMPILE_BASE.joinpath('preparation.json').exists())
            with self.assertRaises(FileNotFoundError) as failure:p.compile_gate('a'*64)
            self.assertEqual(Path(failure.exception.filename),p.COMPILE_BASE/'preparation.json')
            self.assertFalse(p.OUT.exists())

    def test_exact_main_reaches_only_one_sdk_stub(self):
        out,scope,files=synthetic()
        self.assertEqual(scope['validate_provenance'](files)['build_files'],1001)
        rc,result,calls=exercise(scope,files)
        self.assertEqual(rc,2);self.assertEqual(result['status'],'FAIL_RUNTIME',result)
        self.assertEqual(result['runtime_sessions_requested'],1);self.assertNotIn('error',result)
        self.assertIs(result['known_terminated'],True);self.assertEqual(result['runtime_returncode'],17)
        self.assertEqual(len(calls),1);self.assertEqual(calls[0]['label'],'runtime')
        self.assertEqual(calls[0]['limit'],2400)
        self.assertEqual(calls[0]['args'][0],'/home/ubuntu/software/cerebras/sdk/cs_sdk/cs_python')
        self.assertEqual(calls[0]['args'][2],p.NAMESPACE+'/simulator_driver.py')
        self.assertIn('--prefixes',calls[0]['args']);self.assertNotIn('cslc',str(calls))
        self.assertIn('os.getuid() == 1000',out['remote_once.py'].decode())

    def test_wrong_uid_stops_before_sdk_boundary(self):
        _,scope,files=synthetic()
        for uid in (35,999,0):
            rc,result,calls=exercise(scope,files,uid)
            self.assertEqual(rc,2);self.assertEqual(result['status'],'FAIL_PREFLIGHT')
            self.assertEqual(result['runtime_sessions_requested'],0);self.assertEqual(calls,[])
            self.assertIn('Exact authorized instance and UID',result['error'])

    def test_closed_real_provenance_tampering_fails(self):
        _,scope,files=synthetic()
        for key in ('candidate-manifest.json','provenance/compile-receipt.json','build/mock-3','contract.py'):
            bad=dict(files);bad[key]+=b' '
            with self.assertRaises(ValueError):scope['validate_provenance'](bad)
        with self.assertRaises(ValueError):scope['validate_provenance'](dict(files,unexpected=b'x'))

if __name__=='__main__':unittest.main(verbosity=2)
