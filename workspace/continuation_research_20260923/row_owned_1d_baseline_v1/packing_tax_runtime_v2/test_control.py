"""Bounded source/actual-package checks; all SSH/SDK processes are stand-ins."""
import ast,contextlib,copy,io,json,sys,tempfile,types,unittest
from pathlib import Path
from unittest import mock
import derive,prepare as p,predecessor as old
RECEIPT='d8a3f24f7bbbf67db14d68dbf0796c327bba117f88e6464dc9bd73a07e1bcaa8'
INTEGRATION_SHA='c1a132eafb3c80fe2342b53dd5988fec23fe63db18898bce9d2cf8236b9cf6ca'

class Tests(unittest.TestCase):
    def test_exact_derivation_and_unchanged_science(self):
        _,made=derive.generated()
        for name,raw in made.items():self.assertEqual((p.HERE/name).read_bytes(),raw)
        self.assertEqual(p.BOUNDS['runtime_seconds'],1800)
        self.assertEqual(p.BOUNDS['runner_seconds'],1980)
        self.assertEqual(p.BOUNDS['outer_seconds'],2040)
        self.assertEqual(p.BOUNDS['transport_seconds'],2280)
        parent=p.load(p.BASE/'packing_tax_runtime_v1/prepare.py','packing_v1_source_only')
        self.assertEqual(p.driver_contract(),parent.driver_contract())
        self.assertEqual(p.driver_cli(RECEIPT),parent.driver_cli(RECEIPT))
        self.assertEqual((p.CANDIDATE_SHA,p.CANDIDATE,p.FIXTURE,p.AUDITOR_SHA),
                         (parent.CANDIDATE_SHA,parent.CANDIDATE,parent.FIXTURE,parent.AUDITOR_SHA))
        self.assertEqual(p.VALIDATE,parent.VALIDATE);self.assertEqual(p.DRIVER_CHECK,parent.DRIVER_CHECK)

    def test_actual_closed_timeout_and_adversarial_flags(self):
        with mock.patch('subprocess.run',side_effect=AssertionError('No SSH')):
            self.assertEqual(old.verify(),dict(job=old.JOB,namespace=old.NAMESPACE,receipt_sha256=old.RECEIPT))
        proof={'operation_returncode':2,'operation':p.read(old.OLD/'runtime-v1/retrieved/operation.json')}
        ack=p.read(old.OLD/'acknowledgement-v1/result.json')
        status=p.read(old.OLD/'runtime-v1/retrieved/logs/runtime.status.json')
        mutations=[('ack','receipt_sha256','0'*64),('ack','shutdown_timer_cancelled',False),
                   ('ack','acknowledged_operation_status','PASS_PACKING_TAX_ONE_PE_READBACK_ONLY'),
                   ('status','known_terminated',False),('status','timeout',False),('status','monitor_error','BrokenPipe')]
        for where,key,value in mutations:
            a=copy.deepcopy(ack);s=copy.deepcopy(status);(a if where=='ack' else s)[key]=value
            with self.subTest(where=where,key=key),self.assertRaises(ValueError):old.check(proof,a,s)

    def test_actual_generated_launch_manifest_remote_and_stdlib_preflight(self):
        integration=p.BASE/'packing_tax_runtime_v1/test_integration.py';p.pin(integration,INTEGRATION_SHA)
        with p.bind('prepare',p):m=p.load(integration,'packing_v2_parent_mock_integration')
        fn=p.parent().function(integration.read_text(),'exercise')
        fn=derive.once(fn,'if len(calls)!=1 or limit!=600:','if len(calls)!=1 or limit!=1800:')
        exec(compile(fn,str(integration)+'#1800-second-stub','exec'),m.__dict__)
        stage=Path(tempfile.mkdtemp(prefix='packing-v2-synthetic-',dir=p.BASE))
        out=stage.with_name(stage.name+'-controls');original_out=p.OUT
        try:
            p.OUT=out;original_q=p.qualification_paths
            def qualifiers():
                q=original_q()
                # Current test cannot pin its own future result. Synthetic stage
                # alone substitutes the prior closed integration-test capture.
                q['tests-v1/result.json']=p.BASE/'packing_tax_runtime_v1/integration-tests-v2/result.json'
                return q
            with mock.patch.object(p,'qualification_paths',qualifiers):p.prepare(RECEIPT)
            collector=p.load(out/'collector.py','packing_v2_test_collector')
            with p.bind('collector',collector):
                launch=p.load(out/'launch_once.py','packing_v2_test_launch')
                life=p.load(out/'lifecycle.py','packing_v2_test_lifecycle')
                self.assertTrue(launch.TRANSPORT.is_file())
                self.assertEqual(launch.WORKSPACE,p.HERE.parents[2])
                self.assertEqual(launch.prior(),old.verify())
                files,_=launch.payload();made={n:(out/n).read_bytes() for n in p.read(out/'preparation.json')['outputs']}
                calls=[]
                def dispatch(command,**kw):
                    calls.append(command);self.assertEqual(command,launch.SSH);self.assertEqual(kw['timeout'],120)
                    intended=p.read(out/'runtime-v1/intent.json');manifest=intended['manifest']
                    self.assertEqual(manifest['transport_contract'],launch.TRANSPORT_CONTRACT)
                    self.assertEqual(manifest['transport_contract'],launch.remote.DETACHED_CONTRACT)
                    self.assertEqual(manifest['transport_contract']['outer_seconds'],2040)
                    self.assertEqual(manifest['bounds'],p.BOUNDS)
                    self.assertEqual((manifest['start_entrypoints_max'],manifest['H_applications_max'],manifest['cases']),(350,0,14))
                    tree=ast.parse(kw['input'].decode())
                    values={n.targets[0].id:ast.literal_eval(n.value) for n in tree.body if isinstance(n,ast.Assign)
                            and len(n.targets)==1 and isinstance(n.targets[0],ast.Name) and n.targets[0].id in
                            ('namespace','job','prior_job','prior_namespace','prior_receipt','DETACHED_CONTRACT')}
                    self.assertEqual(values['namespace'],p.NAMESPACE);self.assertEqual(values['job'],p.JOB)
                    self.assertEqual(values['prior_job'],old.JOB);self.assertEqual(values['prior_namespace'],old.NAMESPACE)
                    self.assertEqual(values['prior_receipt'],old.RECEIPT)
                    self.assertEqual(values['DETACHED_CONTRACT'],manifest['transport_contract'])
                    expected=life.expected_launch_intent(launch,manifest,(out/'runtime-v1/package.tar.gz').read_bytes())
                    ack=dict(status='PASS_DETACHED_PROCESS_CREATED_ONLY',job=p.JOB,namespace=p.NAMESPACE,
                        deadline_epoch=manifest['deadline_epoch'],operation_complete=False,evidence_retrieved=False,
                        automatic_retry=False,pid=4242,launch_intent_sha256=launch.t.sha(json.dumps(expected,indent=2,allow_nan=False).encode()))
                    kw['stdout'].write(('DETACHED '+json.dumps(ack)+'\n').encode())
                    return types.SimpleNamespace(returncode=0)
                with mock.patch.object(life.subprocess,'run',dispatch),contextlib.redirect_stdout(io.StringIO()):
                    self.assertEqual(life.launch(launch),0)
                self.assertEqual(len(calls),1)
                intent=p.read(out/'runtime-v1/intent.json')
                rc,result,sdk,loaded=m.exercise(made,files,intent,stage/'remote')
                self.assertEqual(rc,0,result);self.assertEqual(result['status'],p.STATUS)
                self.assertEqual(len(sdk),1);self.assertEqual(sdk[0]['limit'],1800)
                self.assertEqual(loaded,['screen_elf_gate'])
                rc,result,sdk,_=m.exercise(made,files,intent,stage/'bad-contract',True)
                self.assertEqual(rc,2);self.assertEqual(result['status'],'FAIL_PREFLIGHT');self.assertEqual(sdk,[])
                self.assertIn('Exact source-bound detached transport contract',result['error'])
            (stage/'SYNTHETIC_ONLY.json').write_text(json.dumps(dict(status='PASS_GENERATED_LAUNCH_AND_REMOTE_STANDINS',
                subprocesses=0,native_execution=False,all14cases_in_fake_SDK=True,manual_timeout_predecessor=old.RECEIPT)))
        finally:p.OUT=original_out

if __name__=='__main__':unittest.main()
