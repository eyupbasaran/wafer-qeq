"""Real package/lifecycle/remote checks with only Linux/SDK process stand-ins."""
import ast,builtins,contextlib,copy,hashlib,io,json,os,stat,sys,tempfile,types,unittest
from pathlib import Path,PurePosixPath
from unittest import mock
import prepare as p
RECEIPT='d8a3f24f7bbbf67db14d68dbf0796c327bba117f88e6464dc9bd73a07e1bcaa8'
SUPPORT_RECEIPT='49ea27f986a4f4f3dc04311a98b3a85f4e655b8c8bc35261a552e444cf06ec77'

class LinuxPath(type(Path())):
    """Real local bytes; only Linux UID/mode/proc metadata is a stand-in."""
    def stat(self,*args,**kwargs):
        value=super().stat(*args,**kwargs);fields=list(value);fields[4]=1000
        if self.name=='.transport':fields[0]=stat.S_IFDIR|0o700
        elif self.parent.name=='.transport':fields[0]=stat.S_IFREG|(0o600 if self.suffix in ('.stdout','.stderr') else 0o400)
        elif stat.S_ISREG(value.st_mode):fields[0]=value.st_mode&~0o222
        return os.stat_result(fields)
    def read_text(self,*args,**kwargs):
        name=self.as_posix()
        if name=='/sys/devices/virtual/dmi/id/board_asset_tag':return 'i-05427334d0e0bf830\n'
        if name=='/proc/meminfo':return 'MemAvailable: 9000000 kB\n'
        if name=='/proc/4242/stat':return '4242 (python3) '+' '.join(['S']+['0']*18+['99'])
        return super().read_text(*args,**kwargs)

def exercise(made,files,intent,root,bad_contract=False):
    """Never construct transport_contract from remote constants: use actual intent."""
    root=LinuxPath(root);root.mkdir();scope=dict(__name__='packing_real_remote_test',__file__=str(root/'remote_once.py'))
    exec(compile(made['remote_once.py'],scope['__file__'],'exec'),scope)
    for name,raw in files.items():
        path=root/name;path.parent.mkdir(parents=True,exist_ok=True);path.write_bytes(raw)
    manifest=copy.deepcopy(intent['manifest']);manifest['remote_namespace']=str(root)
    if bad_contract:manifest['transport_contract']['original_bootstrap_sha256']='0'*64
    raw=json.dumps(manifest,indent=2,allow_nan=False).encode();(root/'package-manifest.json').write_bytes(raw)
    transport=root/'.transport';transport.mkdir()
    launch=dict(schema='detached-launch-intent-v1',job=p.JOB,namespace=str(root),
        contract=manifest['transport_contract'],package_manifest_sha256=hashlib.sha256(raw).hexdigest(),
        package_sha256=intent['package_sha256'],automatic_retry=False,acknowledge_guard=False,arm_shutdown=False)
    (transport/'launch-intent.json').write_text(json.dumps(launch))
    (transport/'bootstrap-owner.json').write_text(json.dumps(dict(role='detached-bootstrap',pid=4242,pgid=4242,sid=4242,start_ticks=99)))
    (transport/'bootstrap.stdout').write_bytes(b'');(transport/'bootstrap.stderr').write_bytes(b'')
    calls=[];loaded=[];sdk_active=[False]
    def write(name,value):
        path=root/name;path.parent.mkdir(parents=True,exist_ok=True)
        with path.open('x') as f:json.dump(value,f,allow_nan=False)
    def command(label,args,limit,cwd,gate):
        sdk_active[0]=True
        calls.append(dict(label=label,args=list(map(str,args)),limit=limit))
        if len(calls)!=1 or limit!=600:raise AssertionError('Exactly one bounded SDK process stand-in')
        # Only these SDK-created support images are replayed; no native result is relabelled.
        prior=p.BASE/'cho105_full_v1/paired_operator_v1/runtime_control_v4/runtime-v1/retrieved'
        receipt=p.read(prior/'retrieval-manifest.json');p.pin(prior/'retrieval-manifest.json',SUPPORT_RECEIPT)
        for name in ('build/generated/coord.elf','build/generated/default.elf','build/generated/MEMCPY_XY_ROUTES.elf'):
            raw=(prior/name).read_bytes();p.need(p.item(raw)==receipt['files'][name],'Pinned synthetic SDK support '+name)
            target=root/name;target.parent.mkdir(parents=True,exist_ok=True);target.write_bytes(raw)
        c=p.load(root/'contract.py','packing_mock_contract')
        with p.bind('contract',c):
            driver=p.load(root/'simulator_driver.py','packing_mock_driver')
            audit=p.load(p.AUDITOR,'packing_mock_raw_audit')
            with p.bind('driver',driver),p.bind('audit_saved',audit):
                native=p.load(p.SOURCE/'native_preview/test_native.py','packing_existing_sdk_standin')
            native.MockSDK.stopped=0;native.MockSDK.fail_stop=False;native.MockSDK.bad_packet=False
            with contextlib.redirect_stderr(io.StringIO()):
                result=driver.run(root/'build',root/'fixture',root/'output',lambda:(native.MockSDK,native.Enum,native.Enum))
            p.need(result['completed_calls']==350 and result['completed_cases']==14 and native.MockSDK.stopped==1,'Closed synthetic driver session')
            checked=audit.audit(root/'output',p.FIXTURE,p.item((root/'output/result.json').read_bytes())['sha256'])
            p.need(checked['status']=='PASS_ALL_PACKING_TAX_RAW_WORDS_AND_LOCAL_CLOCKS' and len(checked['cases'])==14,'Every synthetic raw word')
        write('logs/runtime.status.json',dict(status='PASS_COMMAND',known_terminated=True,returncode=0))
        sdk_active[0]=False
        return True
    def sdk_hash(path):
        name=str(path)
        if name.endswith('cs_python'):return '62ae6c68371b453c45b0913bb68c820f8dd4662255c12d15d6d82237da5551c6'
        if name.endswith('.sif'):return '4700f1f4544e0e30b7751840394c517b18ceaf6f35847790ac0bf46f0bfa6b6a'
        return hashlib.sha256(Path(path).read_bytes()).hexdigest()
    support=types.SimpleNamespace(write=write,command=command,trace_inventory=lambda root:dict(files=[]),sha=sdk_hash)
    actual_module=scope['module']
    def module(path,name):
        if name=='screen_process_support':return support
        loaded.append(name);return actual_module(path,name)
    env=types.SimpleNamespace(getuid=lambda:1000,getppid=lambda:4242,getsid=lambda pid:4242,environ={'PATH':''},pathsep=':')
    resource=types.SimpleNamespace(RLIMIT_CORE=0,setrlimit=lambda *a:None)
    changes=dict(ROOT=root,NAMESPACE=str(root),Path=LinuxPath,os=env,module=module,
        SDK=PurePosixPath('/home/ubuntu/software/cerebras/sdk/cs_sdk'),
        IMAGE=PurePosixPath('/home/ubuntu/software/cerebras/sdk/cs_sdk/sdk-cbcore-2.10.0-sdk-202604101435-4586d3f0d8.sif'),
        signal=types.SimpleNamespace(SIGALRM=14,signal=lambda *a:None,alarm=lambda *a:None),
        shutil=types.SimpleNamespace(disk_usage=lambda *a:types.SimpleNamespace(free=9*1024**3)))
    original_import=builtins.__import__
    def stdlib_host(name,*args,**kwargs):
        if not sdk_active[0] and name.split('.')[0] in ('numpy','scipy','cerebras','contract','driver'):
            raise AssertionError('Non-stdlib host preflight import: '+name)
        return original_import(name,*args,**kwargs)
    with mock.patch.dict(scope,changes),mock.patch.dict(sys.modules,{'resource':resource}),mock.patch('builtins.__import__',stdlib_host),mock.patch('subprocess.Popen',side_effect=AssertionError('No SDK/SSH')),mock.patch('subprocess.run',side_effect=AssertionError('No SDK/SSH')):
        rc=scope['main']()
    return rc,p.read(root/'operation.json'),calls,loaded

class Integration(unittest.TestCase):
    def test_actual_prepare_lifecycle_intent_and_remote_main(self):
        stage=Path(tempfile.mkdtemp(prefix='packing-runtime-integration-',dir=p.BASE))
        old_out=p.OUT
        try:
            p.OUT=stage
            # mkdtemp reserves a unique same-depth parent, then one exclusive child
            # at the SAME control depth is selected without touching operational OUT.
            p.OUT=stage.with_name(stage.name+'-controls')
            original_q=p.qualification_paths
            def staging_qualification():
                q=original_q()
                # The self-capture exists only after this test completes; the
                # prior passed capture substitutes in synthetic staging only.
                q['integration-tests-v2/result.json']=p.HERE/'integration-tests-v1/result.json'
                return q
            with mock.patch.object(p,'qualification_paths',staging_qualification):p.prepare(RECEIPT)
            control=p.OUT;collector=p.load(control/'collector.py','packing_integration_collector')
            with p.bind('collector',collector):
                launch=p.load(control/'launch_once.py','packing_integration_launch')
                life=p.load(control/'lifecycle.py','packing_integration_lifecycle')
                self.assertTrue(launch.TRANSPORT.is_file());self.assertEqual(launch.WORKSPACE,p.HERE.parents[2])
                files,proof=launch.payload();made={n:(control/n).read_bytes() for n in p.read(control/'preparation.json')['outputs']}
                calls=[]
                def dispatch(command,**kw):
                    calls.append(command);self.assertEqual(command,launch.SSH);self.assertEqual(kw['timeout'],120)
                    intended=p.read(control/'runtime-v1/intent.json');m=intended['manifest']
                    self.assertEqual(m['transport_contract'],launch.TRANSPORT_CONTRACT)
                    self.assertEqual(m['transport_contract'],launch.remote.DETACHED_CONTRACT)
                    self.assertEqual(m['transport_contract']['outer_seconds'],840)
                    self.assertEqual((m['start_entrypoints_max'],m['H_applications_max'],m['cases']),(350,0,14))
                    self.assertEqual(m['params'],p.PARAMS);self.assertEqual(m['files'],{n:p.item(v) for n,v in files.items()})
                    bootstrap=kw['input'].decode();tree=ast.parse(bootstrap)
                    contracts=[ast.literal_eval(n.value) for n in tree.body if isinstance(n,ast.Assign) and any(isinstance(t,ast.Name) and t.id=='DETACHED_CONTRACT' for t in n.targets)]
                    self.assertEqual(contracts,[m['transport_contract']])
                    packed=(control/'runtime-v1/package.tar.gz').read_bytes();expected=life.expected_launch_intent(launch,m,packed)
                    ack=dict(status='PASS_DETACHED_PROCESS_CREATED_ONLY',job=p.JOB,namespace=p.NAMESPACE,
                        deadline_epoch=m['deadline_epoch'],operation_complete=False,evidence_retrieved=False,automatic_retry=False,pid=4242,
                        launch_intent_sha256=launch.t.sha(json.dumps(expected,indent=2,allow_nan=False).encode()))
                    kw['stdout'].write(('DETACHED '+json.dumps(ack)+'\n').encode());return types.SimpleNamespace(returncode=0)
                with mock.patch.object(life.subprocess,'run',dispatch),contextlib.redirect_stdout(io.StringIO()):self.assertEqual(life.launch(launch),0)
                self.assertEqual(len(calls),1);intent=p.read(control/'runtime-v1/intent.json')
                rc,result,sdk,loaded=exercise(made,files,intent,stage/'real-main')
                self.assertEqual(rc,0,result);self.assertEqual(result['status'],p.STATUS)
                self.assertEqual((result['compile_invocations'],result['runtime_sessions_requested']),(0,1))
                self.assertEqual(len(sdk),1);self.assertEqual(loaded,['screen_elf_gate'])
                self.assertEqual(p.read(stage/'real-main/postruntime-memory.json')['status'],'PASS_UNCHANGED_PRERUNTIME_ELFS_AND_GENERATED_INVENTORY')
                rc,result,sdk,_=exercise(made,files,intent,stage/'bad-contract',True)
                self.assertEqual(rc,2);self.assertEqual(result['status'],'FAIL_PREFLIGHT');self.assertEqual(sdk,[])
                self.assertIn('Exact source-bound detached transport contract',result['error'])
                (stage/'SYNTHETIC_ONLY.json').write_text(json.dumps(dict(status='PASS_REAL_ARTIFACTS_SYNTHETIC_LINUX_AND_SDK',
                    subprocesses=0,compile_receipt=RECEIPT,real_lifecycle_intent=True,real_pre_post_ELF_checks=True,
                    synthetic_entrypoints=350,synthetic_raw_captures=378,negative_contract_rejected_before_SDK=True)))
        finally:p.OUT=old_out

if __name__=='__main__':unittest.main()
