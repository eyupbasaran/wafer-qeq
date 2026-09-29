"""In-memory transport derivation and mock saved-wire audits only."""
import ast,contextlib,copy,io,json,tempfile,types,unittest
from pathlib import Path
import numpy as np
import prepare as p
import finalize as f

class Tests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.c,cls.driver=p.host()
        cls.sources=p.sources('a'*64,20000,dict(mock=True))
        old=p.BASE/'scalar_sum_40x25_v1/test_control.py'
        p.pin(old,'96aefed820045bf2896d5956af1392ed0d6a37fc68df42cf45f868a1fdae3e9c')
        nodes=[n for n in ast.parse(old.read_text()).body if isinstance(n,(ast.FunctionDef,ast.ClassDef)) and n.name in ('captured','FakeTypes','FakeSdk')]
        scope=dict(c=cls.c,np=np,p=types.SimpleNamespace(ORACLE=p.CANDIDATE/'native_reduce_model.py'))
        exec(compile(ast.Module(nodes,[]),str(old)+':fake-only','exec'),scope)
        cls.sdk=scope['FakeSdk'];cls.types=scope['FakeTypes']
    def setUp(self):self.sdk.instances=[];self.sdk.error_at=None
    def fixture(self,path):
        with contextlib.redirect_stdout(io.StringIO()):r=self.driver.run_session('fake',path,dict(mock=True),lambda:(self.sdk,self.types,self.types))
        p.write(path/'result.json',r);return r
    def test_source_bounds_and_detached_schema(self):
        s=self.sources['remote_once.py'].decode();scope={'__name__':'mock_remote','__file__':str(p.OUT/'remote_once.py')}
        exec(compile(s,'mock_remote','exec'),scope)
        self.assertEqual(scope['BOUNDS'],p.BOUNDS);self.assertEqual(scope['PARAMS'],dict(pcols=40,prows=25))
        main=p.function(s,'main');self.assertEqual(main.count('support.command('),1)
        self.assertNotIn('initializer',main);self.assertIn("manifest['H_applications_max']==0",main)
        launch=self.sources['launch_once.py'].decode();tree=ast.parse(launch)
        bootstrap=next(n for n in tree.body if isinstance(n,ast.FunctionDef) and n.name=='bootstrap')
        code=ast.literal_eval(bootstrap.body[0].value)
        self.assertIn('child.wait(timeout=2040)',code);self.assertIn('os.setsid()',code)
        self.assertIn("'deadline_epoch': 1790190000",launch)
        life=self.sources['lifecycle.py'].decode();self.assertIn('runtime_seconds\']==1800',life)
        self.assertIn('H_applications_max=0,body_collectives=12,total_collectives=37',life)
        self.assertNotIn('6600',life);self.assertNotIn('6840',life)
    def test_driver_contract_rejects_extra_session(self):
        scope=dict(PINS={'driver_contract':p.driver_contract()},need=p.need);exec(p.DRIVER_CHECK,scope)
        value=p.driver_contract()|dict(primary_error=None,stop_error=None,counters=p.COUNTERS)
        scope['verify_driver_result'](value)
        for n in p.COUNTERS:
            with self.assertRaises(ValueError):scope['verify_driver_result'](value|{'counters':p.COUNTERS|{n:2 if n!='d2h' else 14}})
        for key in ('primary_error','stop_error'):
            with self.assertRaises(ValueError):scope['verify_driver_result'](value|{key:'error'})
    def test_saved_wire_join_all_PEs(self):
        with tempfile.TemporaryDirectory() as td:
            path=Path(td);self.fixture(path);out=f.audit_saved(path,dict(mock=True))
            self.assertEqual(out['status'],'PASS_SAVED_SUM_WIRE_AND_SOURCE_ORDER_ONLY')
            self.assertTrue(out['arrays']['all_1000_pes_verified']);self.assertFalse(out['native_execution_proven'])
    def test_capture_and_raw_alias_mutations_rejected(self):
        with tempfile.TemporaryDirectory() as td:
            path=Path(td);self.fixture(path)
            a=f.archive(path/'capture.npz');a['output_bits'][2,3,0]^=np.uint32(1)
            with (path/'capture.npz').open('wb') as stream:np.savez_compressed(stream,**a)
            with self.assertRaises(ValueError):f.audit_saved(path,dict(mock=True))
        with tempfile.TemporaryDirectory() as td:
            path=Path(td);self.fixture(path);r=p.read(path/'session.json');r['records'][3]['complete']=False
            (path/'session.json').write_text(json.dumps(r))
            with self.assertRaises(ValueError):f.audit_saved(path,dict(mock=True))
    def test_no_hidden_calls_input_or_build_change(self):
        with tempfile.TemporaryDirectory() as td:
            path=Path(td);self.fixture(path)
            with self.assertRaises(ValueError):f.audit_saved(path,dict(mock=False))
            s=p.read(path/'session.json');s['operations'].append(copy.deepcopy(s['operations'][-1]));(path/'session.json').write_text(json.dumps(s))
            with self.assertRaises(ValueError):f.audit_saved(path,dict(mock=True))
    def test_failed_sdk_never_qualifies(self):
        with tempfile.TemporaryDirectory() as td:
            path=Path(td);self.sdk.error_at='launch';self.fixture(path)
            with self.assertRaises(ValueError):f.audit_saved(path,dict(mock=True))
    def test_actual_receipt_and_memory_required(self):
        for value in (None,'', 'placeholder'):
            with self.assertRaises(ValueError):p.compile_gate(value)
        with self.assertRaises(ValueError):p.sources('a'*64,48129,{})
        self.assertEqual(p.driver_cli('a'*64)[-1],'a'*64)
        self.assertIn('--candidate-sha256',p.driver_cli('a'*64))
    def test_shared_image_provenance_closed_and_exact(self):
        candidate=p.read(p.CANDIDATE/'manifest.json')
        encode=lambda v:json.dumps(v,sort_keys=True).encode()
        clean=dict(status='PASS_COMMAND',known_terminated=True,returncode=0,termination=None,timeout=False,
            trace_limit_exceeded=False,simlog_limit_exceeded=False,hostlog_limit_exceeded=False,
            monitor_error=None,spawn_error=None,descendants_after_leader_exit=False)
        op=dict(status=p.COMPILE_STATUS,compile_invocations=1,runtime_sessions_requested=0,scientific_entrypoints=0,
            matrix_operations=0,stored_compute_images=8,candidate_manifest_sha256=p.CANDIDATE_SHA)
        files={'build/out.json':encode(dict(params=p.PARAMS)),'build/bin/shared.elf':b'fake shared identity only',
            'provenance/operation.json':encode(op),'provenance/compile-status.json':encode(clean),
            'provenance/memory.json':encode(dict(stored_compute_images=8,max_low_memory_end=20000)),
            'elf_gate.py':b'fake gate identity only','candidate-manifest.json':(p.CANDIDATE/'manifest.json').read_bytes()}
        records={source:p.item(files[name]) for name,source in p.RECORDS.items()}
        records.update({n:p.item(v) for n,v in files.items() if n.startswith('build/')})
        records.update({'source/'+n:w for n,w in candidate['sources'].items()})
        files['provenance/compile-receipt.json']=encode(dict(job=p.COMPILE_JOB,returncode=0,files=records))
        receipt=p.item(files['provenance/compile-receipt.json'])['sha256']
        for original,target in [('driver.py','simulator_driver.py'),('contract.py','contract.py'),('native_reduce_model.py','native_reduce_model.py'),('inputs.npz','inputs.npz')]:files[target]=(p.CANDIDATE/original).read_bytes()
        pins=dict(geometry=[40,25],body_collectives=12,total_collectives=37,static_memory_end=20000,candidate_sha256=p.CANDIDATE_SHA,
            compile_records=p.RECORDS,nonbuild_files={n:p.item(v) for n,v in files.items() if not n.startswith('build/')})
        files['remote_once.py']=b'synthetic remote'
        scope=dict(PINS=pins,COMPILE_RECEIPT_SHA=receipt,COMPILE_JOB=p.COMPILE_JOB,PARAMS=p.PARAMS,item=p.item,need=p.need,json=json)
        exec(p.VALIDATE,scope);check=scope['validate_provenance']
        self.assertEqual(check(files)['build_files'],2)
        for name in ('build/bin/shared.elf','simulator_driver.py','provenance/memory.json'):
            with self.assertRaises(ValueError):check(files|{name:files[name]+b'changed'})
        with self.assertRaises(ValueError):check(files|{'hidden-input':b'extra'})
        scope['COMPILE_RECEIPT_SHA']='0'*64
        with self.assertRaises(ValueError):check(files)
    def test_clean_runtime_gate(self):
        s=dict(status='PASS_COMMAND',known_terminated=True,returncode=0,termination=None,timeout=False,
            trace_limit_exceeded=False,simlog_limit_exceeded=False,hostlog_limit_exceeded=False,
            monitor_error=None,spawn_error=None,descendants_after_leader_exit=False)
        f.clean_runtime(s)
        for name,value in [('known_terminated',False),('returncode',1),('timeout',True),('monitor_error','BrokenPipeError')]:
            with self.assertRaises(ValueError):f.clean_runtime(s|{name:value})
    def test_all_sources_parse_without_operational_preparation(self):
        for raw in self.sources.values():ast.parse(raw)
        self.assertFalse(p.OUT.exists())
        for name in ('finalize.py','PROTOCOL.md','test_control.py'):self.assertTrue((p.HERE/name).is_file())

if __name__=='__main__':unittest.main(verbosity=2)
