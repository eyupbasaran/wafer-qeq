"""Actual stdlib preflight + real generated manifest gate, with no SDK/process."""
import ast,builtins,contextlib,io,json,shutil,tempfile,types,unittest
from pathlib import Path
from unittest import mock
import derive,prepare_outer as p
OLD_TEST_SHA='f7510944998bed4c11c6a7bff26c0af786dad1638da1ac4a070aecb61c3d50bb'
def no_numpy(name,*args,**kwargs):
    if name.split('.')[0] in ('numpy','scipy','cerebras','contract','compile_admission','simulator_driver'):
        raise AssertionError('Non-stdlib host import '+name)
    return ORIGINAL_IMPORT(name,*args,**kwargs)
ORIGINAL_IMPORT=builtins.__import__
class Tests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        source=Path(tempfile.mkdtemp(prefix='halo-v3-source-test-',dir=p.BASE));control=Path(tempfile.mkdtemp(prefix='halo-v3-control-test-',dir=p.BASE));control.rmdir()
        for path in p.HERE.iterdir():
            if path.is_file():shutil.copyfile(path,source/path.name)
        for dirname in ('inputs-v1','tests-v2','admission-tests-v1','outer-tests-v1'):shutil.copytree(p.HERE/dirname,source/dirname)
        (source/'stdlib-tests-v1').mkdir();synthetic=p.read(p.HERE/'tests-v2/result.json');synthetic['synthetic_staging_admission_only']=True;p.write(source/'stdlib-tests-v1/result.json',synthetic)
        sp=p.load(source/'prepare_outer.py','staged_halo_v3_preparer');sp.OUT=control
        with contextlib.redirect_stdout(io.StringIO()):cls.prepared=sp.prepare()
        cls.launcher=p.load(control/'launch_once.py','halo_v3_test_launcher');cls.launcher.prior();cls.files,cls.proof=cls.launcher.payload()
        p.load(control/'collector.py','collector');cls.life=p.load(control/'lifecycle.py','halo_v3_test_lifecycle');calls=[]
        def stub(command,**kwargs):
            calls.append(command);tree=ast.parse(kwargs['input'].decode());bindings={}
            for n in tree.body:
                if not isinstance(n,ast.Assign):break
                if len(n.targets)==1 and isinstance(n.targets[0],ast.Name):bindings[n.targets[0].id]=ast.literal_eval(n.value)
            assert bindings['prior_receipt']==p.FAILED_RECEIPT and bindings['prior_job']=='qeq-concurrent-halo12-runtime-v2-20260923'
            cls.manifest=p.read(control/'runtime-v1/intent.json')['manifest'];cls.launch_intent=cls.life.expected_launch_intent(cls.launcher,cls.manifest,(control/'runtime-v1/package.tar.gz').read_bytes())
            response=dict(status='PASS_DETACHED_PROCESS_CREATED_ONLY',job=p.JOB,namespace=p.NAMESPACE,pid=1234,deadline_epoch=cls.manifest['deadline_epoch'],
                operation_complete=False,evidence_retrieved=False,automatic_retry=False,launch_intent_sha256=p.item(json.dumps(cls.launch_intent,indent=2,allow_nan=False).encode())['sha256'])
            kwargs['stdout'].write(('DETACHED '+json.dumps(response)+'\n').encode());return types.SimpleNamespace(returncode=0)
        with mock.patch.object(cls.life.subprocess,'run',side_effect=stub),contextlib.redirect_stdout(io.StringIO()):assert cls.life.launch(cls.launcher)==0
        assert len(calls)==1;cls.control=control;cls.scope=cls.launcher.remote.__dict__
        cls.package=control/'local-stdlib-only-package';cls.package.mkdir()
        for n,b in cls.files.items():
            path=cls.package/n;path.parent.mkdir(parents=True,exist_ok=True)
            with path.open('xb') as f:f.write(b)
        # Reuse only the pinned mock OS/filesystem boundary, never mock the new host proof.
        raw=(derive.OLD/'test_correction.py').read_bytes();assert p.item(raw)['sha256']==OLD_TEST_SHA
        text=raw.decode();fn=ast.get_source_segment(text,next(n for n in ast.parse(text).body if isinstance(n,ast.FunctionDef) and n.name=='exercise'))
        fn=derive.once(fn,'    changes=dict(',"    helpers['host_halo_initializer']=types.SimpleNamespace(inspect_build=lambda ignored,init:actual_elf.inspect_build(actual_package/'build',init))\n    changes=dict(")
        g=dict(p=p,io=io,json=json,types=types,stat=__import__('stat'),mock=mock,PurePosixPath=__import__('pathlib').PurePosixPath,
            actual_elf=p.load(cls.package/'elf_metadata.py','v3_actual_stdlib_inspector'),actual_package=cls.package)
        exec(compile(fn,'pinned-boundary-only-adaptation','exec'),g);cls.exercise=staticmethod(g['exercise'])
        p.write(control/'SYNTHETIC_ONLY.json',dict(process_boundary_stubs=1,subprocess_calls_executed=0,real_transport_gate=True,real_ELF_metadata_replay=True))
    def test_actual_host_import_and_preflight_with_nonstdlib_forbidden(self):
        scope=dict(__name__='stdlib_denied_remote',__file__=str(self.package/'remote_once.py'))
        with mock.patch('builtins.__import__',side_effect=no_numpy):
            exec(compile(self.files['remote_once.py'],scope['__file__'],'exec'),scope)
            proof=scope['host_preflight'](self.package,self.files)
        self.assertEqual(proof['status'],'PASS_STDLIB_HOST_ELF_AND_INPUT_IDENTITIES_ONLY');self.assertEqual(proof['initializer_objects'],72)
        self.assertFalse(proof['input_array_semantics_checked_here']);self.assertTrue(proof['full_driver_preflight_required_before_SDK'])
        for name in ('inputs/manifest.json','inputs/inputs.npz'):
            with self.assertRaises((ValueError,json.JSONDecodeError)):
                scope['host_preflight'](self.package,self.files|{name:self.files[name]+b'tamper'})
    def test_exact_manifest_and_main_reach_one_sdk_stub_without_numpy(self):
        with mock.patch('builtins.__import__',side_effect=no_numpy):
            rc,op,calls=self.exercise(self.scope,self.files,self.manifest,self.launch_intent)
        self.assertEqual(op['status'],'FAIL_RUNTIME',op);self.assertEqual(rc,2);self.assertEqual(len(calls),1);self.assertEqual(calls[0]['limit'],600)
    def test_wrong_transport_still_rejected_before_sdk(self):
        with mock.patch.dict(self.scope,{'DETACHED_CONTRACT':self.scope['DETACHED_CONTRACT']|{'outer_seconds':2040}}):
            _,op,calls=self.exercise(self.scope,self.files,self.manifest,self.launch_intent)
        self.assertEqual(calls,[]);self.assertIn('Exact source-bound detached',op['error'])
    def test_driver_remains_exact_with_full_preflight_before_runtime(self):
        for n,h in p.HOST_PINS.items():self.assertEqual(p.item((p.HERE/n).read_bytes())['sha256'],h)
        tree=ast.parse((p.HERE/'driver.py').read_text());main=ast.get_source_segment((p.HERE/'driver.py').read_text(),next(n for n in tree.body if isinstance(n,ast.FunctionDef) and n.name=='main'))
        self.assertLess(main.index('proof=preflight('),main.index('result=run_session('));self.assertLess(main.index('inputs,m=c.load_inputs('),main.index('result=run_session('))
        for n,raw in derive.derive().items():self.assertEqual((p.HERE/n).read_bytes(),raw,n)
        self.assertEqual(self.prepared['closed_prior_failure']['receipt_sha256'],p.FAILED_RECEIPT)
    def test_exact_elf_tampering_is_rejected_without_numpy(self):
        proof=json.loads(self.files['initializer-replay.json'])['initializer_proof'];self.assertEqual(proof['initialized_objects_checked'],72)
        altered=dict(self.files);r=json.loads(altered['initializer-replay.json']);r['initializer_proof']['initialized_objects_checked']=71;altered['initializer-replay.json']=json.dumps(r).encode()
        with mock.patch('builtins.__import__',side_effect=no_numpy),self.assertRaises(ValueError):self.scope['host_preflight'](self.package,altered)
if __name__=='__main__':unittest.main()
