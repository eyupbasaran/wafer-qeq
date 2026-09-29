"""Actual compiled-file admission and generated preflight; no SDK/process/write."""
import importlib.util,json,types,unittest
from pathlib import Path,PurePosixPath
from unittest import mock
import prepare_outer as p
import compile_metadata as md
import finalize_outer as final

def actual_package():
    receipt=md.RECEIPT;rec=p.read(p.COMPILED/'retrieval-manifest.json');memory=p.read(p.COMPILED/'memory.json');m=p.parent()
    files={n:(p.COMPILED/n).read_bytes() for n in rec['files'] if n.startswith('build/')}
    files['provenance/compile-receipt.json']=(p.COMPILED/'retrieval-manifest.json').read_bytes()
    for dest,n in m.RECORDS.items():files[dest]=(p.COMPILED/n).read_bytes()
    files.update({'simulator_driver.py':(p.HERE/'driver.py').read_bytes(),'contract.py':(p.HERE/'contract.py').read_bytes(),
        'fixture/manifest.json':(p.FIXTURE/'manifest.json').read_bytes(),'fixture/driver-inputs.npz':(p.FIXTURE/'driver-inputs.npz').read_bytes()})
    pins=dict(cold_start=True,pilot_abi=7,geometry=[7,5],compile_records=m.RECORDS,
        nonbuild_files={n:p.identity(raw) for n,raw in files.items() if not n.startswith('build/')},
        driver_cli=m.driver_cli(receipt,p.FIXTURE_SHA),driver_contract=p.driver_contract())
    made=p.sources(receipt,memory['max_low_memory_end'],pins)
    files['process_support.py']=made['process_support.py'];pins['nonbuild_files']['process_support.py']=p.identity(files['process_support.py'])
    made=p.sources(receipt,memory['max_low_memory_end'],pins);files['remote_once.py']=made['remote_once.py']
    scope=dict(__name__='actual_compiled_metadata_remote',__file__='remote_once.py');exec(compile(made['remote_once.py'],'remote_once.py','exec'),scope)
    return made,scope,files

def mock_main(scope,files,uid):
    path=p.PARENT.parent.parent/'mock_remote_preflight.py';raw=path.read_bytes()
    p.need(p.identity(raw)['sha256']=='a77f90f1d8cb2b2e99d6a0e81cf98f2c44a6bfc8f4d2296599b9f024ffdb579b','Pinned actual-main mock')
    text=raw.decode()
    for a,b in [('schema=f"cho105-abi{scope[\'PINS\'][\'pilot_abi\']}-full-runtime-v3"','schema="cho105-paired-operator-runtime-v4"'),('start_entrypoints_max=1','start_entrypoints_max=16'),('H_applications_max=400','H_applications_max=8')]:
        p.need(text.count(a)==1,'Exact mock scope');text=text.replace(a,b)
    module=types.ModuleType('metadata_remote_mock');exec(compile(text,str(path)+':v4','exec'),module.__dict__)
    scope['SDK']=PurePosixPath('/home/ubuntu/software/cerebras/sdk/cs_sdk');scope['IMAGE']=scope['SDK']/'sdk-cbcore-2.10.0-sdk-202604101435-4586d3f0d8.sif'
    return module.exercise(scope,files,uid)

class Tests(unittest.TestCase):
    def test_actual_complete_compile_ack_archive_elf_join(self):
        with mock.patch('subprocess.run',side_effect=AssertionError('No processes')):admission=p.compile_gate(md.RECEIPT)
        proof=admission['preserved_compile_metadata_defect']
        self.assertEqual(proof['independent_compute_images'],35);self.assertEqual(proof['actual_matrix_archive_sha256'],md.ACTUAL)
        self.assertFalse(proof['recorded_field_is_valid_sha256']);self.assertFalse(proof['metadata_field_reinterpreted_as_valid_hash'])
        self.assertEqual(proof['preserved_operation_sha256'],md.OP_SHA)
    def test_actual_package_remote_provenance_and_wrong_values(self):
        made,scope,files=actual_package();proof=scope['validate_provenance'](files)
        self.assertTrue(proof['compile_operation_metadata_defect_disclosed']);self.assertFalse(proof['recorded_matrix_field_valid_sha256'])
        self.assertEqual(p.identity(files['provenance/operation.json'])['sha256'],md.OP_SHA)
        for name in ('provenance/operation.json','candidate-manifest.json','provenance/initialized-memory.json'):
            bad=dict(files);bad[name]+=b' '
            with self.assertRaises(ValueError):scope['validate_provenance'](bad)
        wrong=dict(files);op=json.loads(files['provenance/operation.json']);op['input_arrays_sha256']=md.ACTUAL
        wrong['provenance/operation.json']=json.dumps(op).encode()
        with self.assertRaises(ValueError):scope['validate_provenance'](wrong)
        self.assertEqual(sum(raw.count(md.ACTUAL.encode()) for raw in made.values()),1)
    def test_actual_generated_main_through_sdk_stub(self):
        for uid in (1000,35):
            _,scope,files=actual_package();rc,result,calls=mock_main(scope,files,uid)
            self.assertEqual(rc,2)
            if uid==1000:
                self.assertEqual(result['status'],'FAIL_RUNTIME');self.assertEqual(len(calls),1);self.assertEqual(calls[0]['limit'],1200);self.assertNotIn('error',result)
            else:self.assertEqual(result['status'],'FAIL_PREFLIGHT');self.assertEqual(calls,[])
    def test_wrong_receipt_candidate_or_field_fails_closed(self):
        op=p.read(p.COMPILED/'operation.json');self.assertTrue(md.admit_record(op,md.RECEIPT,md.CANDIDATE_SHA))
        for r,c in [('0'*64,md.CANDIDATE_SHA),(md.RECEIPT,'0'*64)]:
            with self.assertRaises(ValueError):md.admit_record(op,r,c)
        for value in (md.ACTUAL,'0'*62,md.MALFORMED+'00'):
            bad=dict(op);bad['input_arrays_sha256']=value
            with self.assertRaises(ValueError):md.admit_record(bad,md.RECEIPT,md.CANDIDATE_SHA)
    def test_actual_generated_same_depth_imports(self):
        made,_,_=actual_package();original=importlib.util.spec_from_file_location
        class Loader:
            def __init__(self,path):self.path=path
            def create_module(self,spec):return None
            def exec_module(self,m):m.__file__=str(self.path);exec(compile(made[self.path.name],m.__file__,'exec'),m.__dict__)
        def spec(name,path,*a,**k):
            path=Path(path)
            if path==p.OUT/'remote_once.py':return importlib.util.spec_from_loader(name,Loader(path))
            return original(name,path,*a,**k)
        with mock.patch('importlib.util.spec_from_file_location',side_effect=spec),mock.patch('subprocess.run',side_effect=AssertionError('No process')):
            for name in ('launch_once.py','acknowledge_once.py','collector.py'):
                m=types.ModuleType('v4_nested_'+name);m.__file__=str(p.OUT/name);exec(compile(made[name],m.__file__,'exec'),m.__dict__)
                if name=='launch_once.py':self.assertEqual(m.COMPILE,p.COMPILE_BASE);self.assertEqual(m.CANDIDATE,p.HERE.parent/'candidate-v2')
    def test_preserved_core_fixture_no_outputs(self):
        old=p.HERE.parent/'qualification_v3'
        for n in ('contract.py','driver.py','audit.py','check_session.py','fixture.py','finalize_outer.py'):self.assertEqual((p.HERE/n).read_bytes(),(old/n).read_bytes())
        self.assertEqual(p.c.H_TERMINAL_PHASE,5);p.c.load_fixture(p.FIXTURE,p.FIXTURE_SHA)
        self.assertFalse(p.OUT.exists());self.assertEqual(final.exit_code(dict(status='FAIL_PAIRED_COMPONENT_EVIDENCE_JOIN')),2)
if __name__=='__main__':unittest.main()
