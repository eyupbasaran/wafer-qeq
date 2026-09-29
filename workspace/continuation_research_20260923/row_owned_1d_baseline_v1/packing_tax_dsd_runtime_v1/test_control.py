"""Synthetic envelope + real generated lifecycle/remote; no SSH, SDK or compilation."""
import ast,contextlib,copy,hashlib,io,json,sys,tempfile,types,unittest
from pathlib import Path
from unittest import mock
import prepare as p
INTEGRATION=p.BASE/'packing_tax_runtime_v1/test_integration.py'
INTEGRATION_SHA='c1a132eafb3c80fe2342b53dd5988fec23fe63db18898bce9d2cf8236b9cf6ca'
PARENT_BUILD=p.BASE/'packing_tax_compile_v1/attempt-v1/retrieved'
PARENT_RECEIPT='d8a3f24f7bbbf67db14d68dbf0796c327bba117f88e6464dc9bd73a07e1bcaa8'

def synthetic_package(stage):
    """Old ELF bytes exercise ELF checks, NOT a qualified ABI2 compilation."""
    p.pin(PARENT_BUILD/'retrieval-manifest.json',PARENT_RECEIPT)
    old=p.read(PARENT_BUILD/'retrieval-manifest.json');cm=p.read(p.CANDIDATE/'manifest.json')
    compiled=stage/'synthetic-build';compiled.mkdir()
    for n,w in old['files'].items():
        if n.startswith('build/'):
            raw=(PARENT_BUILD/n).read_bytes();p.need(p.item(raw)==w,'Old synthetic support bytes')
            dest=compiled/n;dest.parent.mkdir(parents=True,exist_ok=True);dest.write_bytes(raw)
    meta=p.read(compiled/'build/out.json');meta['params']=p.PARAMS
    (compiled/'build/out.json').write_text(json.dumps(meta))
    elf=p.load(PARENT_BUILD/'elf_gate.py','synthetic_DSD_ELF_helper')
    memory=elf.inspect_build(compiled/'build',p.PARAMS,fabric_width=8,offset_x=4,offset_y=1)
    op=p.read(PARENT_BUILD/'operation.json');op.update(status=p.COMPILE_STATUS,candidate_manifest_sha256=p.CANDIDATE_SHA)
    source_receipt=dict(job=p.COMPILE_JOB,returncode=0,files={n:p.item((compiled/n).read_bytes()) for n in old['files'] if n.startswith('build/')})
    source_receipt['files'].update(cm['source_files'])
    evidence={'operation.json':json.dumps(op).encode(),'logs/compile.status.json':(PARENT_BUILD/'logs/compile.status.json').read_bytes(),
        'memory.json':json.dumps(memory).encode(),'candidate-manifest.json':(p.CANDIDATE/'manifest.json').read_bytes(),
        'elf_gate.py':(PARENT_BUILD/'elf_gate.py').read_bytes()}
    source_receipt['files'].update({n:p.item(v) for n,v in evidence.items()})
    raw=json.dumps(source_receipt).encode();sha=p.item(raw)['sha256']
    files={n:(compiled/n).read_bytes() for n in source_receipt['files'] if n.startswith('build/')}
    files['provenance/compile-receipt.json']=raw
    for target,n in p.RECORDS.items():files[target]=evidence[n]
    for n in ('driver.py','contract.py','scalar_contract.py'):files['simulator_driver.py' if n=='driver.py' else n]=(p.CANDIDATE/n).read_bytes()
    for n in p.FIXTURE_FILES:files['fixture/'+n]=(p.FIXTURE/n).read_bytes()
    pins=dict(geometry=[1,1],cases=14,entries=350,static_memory_end=memory['max_low_memory_end'],candidate_sha256=p.CANDIDATE_SHA,
        compile_records=p.RECORDS,fatal_supervisor_sha256=p.FATAL_SHA,
        nonbuild_files={n:p.item(v) for n,v in files.items() if not n.startswith('build/')},driver_cli=p.driver_cli(sha),driver_contract=p.driver_contract())
    made=p.sources(sha,memory['max_low_memory_end'],pins)
    files['process_support.py']=made['process_support.py'];pins['nonbuild_files']['process_support.py']=p.item(files['process_support.py'])
    made=p.sources(sha,memory['max_low_memory_end'],pins);files['remote_once.py']=made['remote_once.py']
    return sha,made,files

def sdk_case(root):
    import numpy as np
    folder=p.SOURCE/'descriptor_dsd_preview_v1/host_adapter_v1'
    oldpath=list(sys.path);sys.path.insert(0,str(folder))
    try:
        p.load(root/'scalar_contract.py','scalar_contract');c=p.load(root/'contract.py','contract')
        meta,items=c.load_fixture(root/'fixture',p.FIXTURE_SHA)
        hd=p.load(folder/'derive.py','descriptor_test_host_deriver');hp=p.load(folder/'prepare_inputs.py','descriptor_test_fixture_helper')
        p.pin(folder/'test_adapter.py','29955b990fe4c1c8d7edde49750e01f6c2b70969ae9680e9c44b90da52a30689')
        with p.bind('derive',hd),p.bind('prepare_inputs',hp),p.bind('contract',c):
            test=p.load(folder/'test_adapter.py','descriptor_existing_sdk_standin')
            driver=p.load(root/'simulator_driver.py','descriptor_sdk_mock_driver');audit=p.load(p.AUDITOR,'descriptor_mock_audit')
        with np.load(p.ORACLE,allow_pickle=False) as z:
            oracle={i['case']['case_id']:{n:z[i['case']['case_id']+'__'+n].copy() for n in ('forward_bits','compact_bits','valid_bits')} for i in items}
        test.SDK.instances=[];test.SDK.items=items;test.SDK.oracle=oracle;test.SDK.corrupt_descriptor_echo=False
        with contextlib.redirect_stderr(io.StringIO()):
            result=driver.run(root/'build',root/'fixture',root/'output',p.FIXTURE_SHA,lambda:(test.SDK,test.Enum,test.Enum))
        p.need(result['status']==p.driver_contract()['status'],'Complete mock descriptor session')
        s=test.SDK.instances[0];p.need(s.stopped==1 and len(test.SDK.instances)==1,'Exactly one stopped mock session')
        p.need(sum(e[0]=='h2d' for e in s.events)==798 and sum(e[0]=='d2h' for e in s.events)==2352,'All descriptor transfers')
        got=audit.audit(root/'output',p.FIXTURE,p.item((root/'output/result.json').read_bytes())['sha256'],p.FIXTURE_SHA,p.ORACLE)
        p.need(got['entries_audited']==350 and got['complete_case_denominator']==14,'All strict mock raw words')
    finally:sys.path[:]=oldpath

class Tests(unittest.TestCase):
    def test_actual_source_fixture_and_no_fake_compile(self):
        c,_=p.host();meta,items=c.load_fixture(p.FIXTURE,p.FIXTURE_SHA)
        self.assertEqual(len(items),14);self.assertEqual(meta['descriptor_capacity'],834)
        self.assertEqual(p.PARAMS,dict(cases=14,capacity=1276,descriptor_capacity=834))
        self.assertEqual(p.BOUNDS['runtime_seconds'],1800);self.assertEqual(p.BOUNDS['outer_seconds'],2040)
        with self.assertRaises((ValueError,FileNotFoundError)):p.compile_gate('not-an-actual-receipt')
    def test_fatal_exact_none_and_schema(self):
        import finalize as f
        value=dict(status='PASS_COMMAND',known_terminated=True,returncode=0,termination=None,
            timeout=False,trace_limit_exceeded=False,simlog_limit_exceeded=False,hostlog_limit_exceeded=False,
            monitor_error=None,spawn_error=None,descendants_after_leader_exit=[],simulator_fatal=None)
        f.clean_runtime(value)
        for fatal in (False,{},dict(line='@1 FATAL: test')):
            with self.subTest(fatal=fatal),self.assertRaises(ValueError):f.clean_runtime(dict(value,simulator_fatal=fatal))
    def test_real_lifecycle_bootstrap_stdlib_remote_and_raw_mock(self):
        stage=Path(tempfile.mkdtemp(prefix='dsd-source-mock-',dir=p.BASE));control=stage.with_name(stage.name+'-controls');control.mkdir()
        sha,made,files=synthetic_package(stage)
        for n,raw in made.items():(control/n).write_bytes(raw)
        collector=p.load(control/'collector.py','DSD_test_collector')
        with p.bind('collector',collector):
            launch=p.load(control/'launch_once.py','DSD_test_launcher');life=p.load(control/'lifecycle.py','DSD_test_lifecycle')
            self.assertTrue(launch.TRANSPORT.is_file());self.assertEqual(launch.WORKSPACE,p.HERE.parents[2])
            proof=launch.remote.validate_provenance(files)
            prior=dict(job=p.COMPILE_JOB,namespace=p.COMPILE_NAMESPACE,receipt_sha256=sha)
            calls=[]
            def dispatch(cmd,**kw):
                calls.append(cmd);self.assertEqual(cmd,launch.SSH)
                m=p.read(control/'runtime-v1/intent.json')['manifest']
                self.assertEqual(m['transport_contract'],launch.remote.DETACHED_CONTRACT)
                self.assertEqual(m['transport_contract'],launch.TRANSPORT_CONTRACT)
                self.assertEqual(m['bounds'],p.BOUNDS);self.assertEqual(m['params'],p.PARAMS)
                tree=ast.parse(kw['input'].decode())
                constants={n.targets[0].id:ast.literal_eval(n.value) for n in tree.body if isinstance(n,ast.Assign) and len(n.targets)==1
                    and isinstance(n.targets[0],ast.Name) and n.targets[0].id in ('DETACHED_CONTRACT','prior_job','prior_receipt')}
                self.assertEqual(constants['DETACHED_CONTRACT'],m['transport_contract']);self.assertEqual(constants['prior_job'],p.COMPILE_JOB)
                self.assertEqual(constants['prior_receipt'],sha);self.assertEqual(m['transport_contract']['outer_seconds'],2040)
                expected=life.expected_launch_intent(launch,m,(control/'runtime-v1/package.tar.gz').read_bytes())
                ack=dict(status='PASS_DETACHED_PROCESS_CREATED_ONLY',job=p.JOB,namespace=p.NAMESPACE,pid=4242,
                    deadline_epoch=m['deadline_epoch'],operation_complete=False,evidence_retrieved=False,automatic_retry=False,
                    launch_intent_sha256=launch.t.sha(json.dumps(expected,indent=2,allow_nan=False).encode()))
                kw['stdout'].write(('DETACHED '+json.dumps(ack)+'\n').encode());return types.SimpleNamespace(returncode=0)
            with mock.patch.object(launch,'prior',lambda:prior),mock.patch.object(launch,'payload',lambda:(files,proof)),\
                 mock.patch.object(life.subprocess,'run',dispatch),contextlib.redirect_stdout(io.StringIO()):
                self.assertEqual(life.launch(launch),0)
            self.assertEqual(len(calls),1);intent=p.read(control/'runtime-v1/intent.json')
        p.pin(INTEGRATION,INTEGRATION_SHA)
        with p.bind('prepare',p):h=p.load(INTEGRATION,'DSD_existing_remote_harness')
        fn=p.parent().function(INTEGRATION.read_text(),'exercise')
        fn=p.parent().once(fn,'if len(calls)!=1 or limit!=600:','if len(calls)!=1 or limit!=1800:')
        start=fn.index("        c=p.load(root/'contract.py'")
        end=fn.index("        write('logs/runtime.status.json'",start)
        fn=fn[:start]+'        sdk_case(root)\n'+fn[end:]
        fn=p.parent().once(fn,"dict(status='PASS_COMMAND',known_terminated=True,returncode=0)","dict(status='PASS_COMMAND',known_terminated=True,returncode=0,simulator_fatal=None)")
        h.sdk_case=sdk_case;exec(compile(fn,str(INTEGRATION)+'#ABI2-mock-only','exec'),h.__dict__)
        rc,result,sdk,loaded=h.exercise(made,files,intent,stage/'remote')
        self.assertEqual(rc,0,result);self.assertEqual(result['status'],p.STATUS);self.assertEqual(len(sdk),1)
        self.assertEqual(loaded,['screen_elf_gate'])
        rc,result,sdk,_=h.exercise(made,files,intent,stage/'bad-contract',True)
        self.assertEqual(rc,2);self.assertEqual(result['status'],'FAIL_PREFLIGHT');self.assertEqual(sdk,[])
        (stage/'SYNTHETIC_ONLY.json').write_text(json.dumps(dict(native_execution=False,scientific_operator_calls=0,
            subprocesses=0,actual_descriptor_fixture_checked=True,old_ELF_bytes_do_not_qualify_ABI2=True,
            real_generated_lifecycle_bootstrap_and_remote=True,entrypoints_in_SDK_standin=350)))
if __name__=='__main__':unittest.main()
