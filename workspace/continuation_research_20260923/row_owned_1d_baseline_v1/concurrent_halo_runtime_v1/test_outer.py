"""Closed real saved package and detached launch stub. No processes or SDK."""
import ast,contextlib,io,json,shutil,tempfile,types,unittest
from pathlib import Path
import prepare_outer as p
import finalize_outer as f
import test_runtime as rt
class Tests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):cls.outputs,cls.paths,cls.files,cls.proof,cls.admission=p.prospective()
    def test_complete_oracle_free_actual_package_and_bounds(self):
        self.assertEqual(self.admission['original_status'],'FAIL_INITIALIZERS');self.assertFalse(self.admission['preserved_failure_relabelled'])
        self.assertFalse(any('oracle' in n or 'fixture.py' in n or 'check_session.py' in n for n in self.files))
        m=types.ModuleType('outer_remote_test');m.__file__=str(p.OUT/'remote_once.py');exec(compile(self.outputs['remote_once.py'],m.__file__,'exec'),m.__dict__)
        self.assertEqual(m.BOUNDS,p.BOUNDS);self.assertEqual(m.PARAMS,dict(pcols=4,prows=3));self.assertEqual(m.validate_provenance(self.files),self.proof)
        self.assertIn('os.getuid() == 1000',self.outputs['remote_once.py'].decode());self.assertIn('fabric_width=11',self.outputs['remote_once.py'].decode())
        for name in ('simulator_driver.py','inputs/inputs.npz','provenance/operation.json','initializer-replay.json'):
            with self.assertRaises(ValueError):m.validate_provenance(self.files|{name:self.files[name]+b'tamper'})
        with self.assertRaises(ValueError):m.validate_provenance(self.files|{'expected-output.npz':b'forbidden'})
    def test_readback_contract_failure_mutations(self):
        scope=dict(PINS={'driver_contract':p.driver_contract(),'driver_proof':{}},need=p.need);exec(p.DRIVER_CHECK,scope)
        good=p.driver_contract()|dict(primary_error=None,stop_error=None,counters=p.COUNTERS,provenance={});scope['verify_driver_result'](good)
        for n in p.COUNTERS:
            with self.assertRaises(ValueError):scope['verify_driver_result'](good|{'counters':p.COUNTERS|{n:p.COUNTERS[n]+1}})
    def test_actual_same_depth_prepare_and_launch_stub(self):
        source=Path(tempfile.mkdtemp(prefix='halo-runtime-source-test-',dir=p.BASE));control=Path(tempfile.mkdtemp(prefix='halo-runtime-control-test-',dir=p.BASE));control.rmdir()
        for path in p.HERE.iterdir():
            if path.is_file():shutil.copyfile(path,source/path.name)
        for dirname in ('inputs-v1','tests-v2','admission-tests-v1'):
            shutil.copytree(p.HERE/dirname,source/dirname)
        (source/'outer-tests-v1').mkdir();synthetic=p.read(p.HERE/'tests-v2/result.json');synthetic['synthetic_staging_admission_only']=True;p.write(source/'outer-tests-v1/result.json',synthetic)
        sp=p.load(source/'prepare_outer.py','staged_halo_preparer');sp.OUT=control
        with contextlib.redirect_stdout(io.StringIO()):prepared=sp.prepare()
        # Generated runtime imports use their actual prospective filesystem depth.
        launcher=p.load(control/'launch_once.py','staged_halo_launcher');launcher.prior();files,proof=launcher.payload()
        self.assertEqual(launcher.WORKSPACE,p.HERE.parents[2]);self.assertEqual(launcher.PRIOR_NAMESPACE,p.c.COMPILE_NAMESPACE)
        self.assertEqual(launcher.TRANSPORT_CONTRACT['outer_seconds'],840);self.assertIn('child.wait(timeout=840)',launcher.bootstrap())
        collector=p.load(control/'collector.py','collector');life=p.load(control/'lifecycle.py','halo_staged_lifecycle');calls=[]
        def stub(command,**kwargs):
            calls.append(command);self.assertEqual(kwargs['timeout'],120);self.assertEqual(command,launcher.SSH)
            tree=ast.parse(kwargs['input'].decode());bindings={}
            for node in tree.body:
                if not isinstance(node,ast.Assign):break
                if len(node.targets)==1 and isinstance(node.targets[0],ast.Name):bindings[node.targets[0].id]=ast.literal_eval(node.value)
            self.assertEqual(bindings['job'],p.JOB);self.assertEqual(bindings['namespace'],p.NAMESPACE)
            self.assertEqual(bindings['prior_receipt'],p.admission.RECEIPT_SHA);self.assertEqual(bindings['prior_job'],p.c.COMPILE_JOB)
            intended=p.read(control/'runtime-v1/intent.json')['manifest'];self.assertEqual(intended['bounds'],p.BOUNDS)
            self.assertEqual((intended['start_entrypoints_max'],intended['transport_entries'],intended['guard_collectives']),(3,3,9))
            actual=life.expected_launch_intent(launcher,intended,(control/'runtime-v1/package.tar.gz').read_bytes())
            response=dict(status='PASS_DETACHED_PROCESS_CREATED_ONLY',job=p.JOB,namespace=p.NAMESPACE,pid=1234,deadline_epoch=intended['deadline_epoch'],
                operation_complete=False,evidence_retrieved=False,automatic_retry=False,launch_intent_sha256=launcher.t.sha(json.dumps(actual,indent=2,allow_nan=False).encode()))
            kwargs['stdout'].write(('DETACHED '+json.dumps(response)+'\n').encode());return types.SimpleNamespace(returncode=0)
        original=life.subprocess.run;life.subprocess.run=stub
        try:
            with contextlib.redirect_stdout(io.StringIO()):self.assertEqual(life.launch(launcher),0)
            with self.assertRaises(ValueError):life.launch(launcher)
        finally:life.subprocess.run=original
        self.assertEqual(len(calls),1);ack=p.load(control/'acknowledge_once.py','halo_staged_ack');query=ack.remote_query('a'*64)
        self.assertIn(p.JOB,query);self.assertIn(p.NAMESPACE,query);self.assertIn(p.STATUS,query);compile(query,'no-execution-ack','exec')
        p.write(control/'SYNTHETIC_ONLY.json',dict(source_directory=str(source),subprocess_calls_executed=0,process_boundary_stubs=1))
    def test_saved_result_must_match_captured_and_closed_inventory(self):
        rt.Tests.setUpClass();mocktest=rt.Tests('test_complete_three_call_wire_audit');out,result,_=mocktest.run_mock()
        p.write(out/'result.json',result);proof=f.audit_saved(out,dict(mock=True),rt.Tests.inputs);self.assertFalse(proof['native_execution_proven'])
        (out/'result.json').write_text(json.dumps(result|{'entrypoint_calls':2}))
        with self.assertRaisesRegex(ValueError,'equals captured'):f.audit_saved(out,dict(mock=True),rt.Tests.inputs)
    def test_failed_runtime_custody_cannot_qualify(self):
        good=dict(status='PASS_COMMAND',known_terminated=True,returncode=0,termination=None,timeout=False,trace_limit_exceeded=False,simlog_limit_exceeded=False,
            hostlog_limit_exceeded=False,monitor_error=None,spawn_error=None,descendants_after_leader_exit=False);f.clean_runtime(good)
        for k,v in [('returncode',2),('known_terminated',False),('timeout',True),('monitor_error','broken pipe')]:
            with self.assertRaises(ValueError):f.clean_runtime(good|{k:v})
if __name__=='__main__':unittest.main()
