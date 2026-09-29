"""Actual lifecycle-generated manifest enters actual remote transport admission; no SSH."""
import ast,contextlib,copy,io,json,shutil,stat,tarfile,tempfile,types,unittest
from pathlib import Path,PurePosixPath
from unittest import mock
import prepare_outer as p
import derive

def exercise(scope,files,manifest,launch_intent,uid=1000):
    root=PurePosixPath(scope['NAMESPACE']);dirs={str(root),str(root/'.transport')};calls=[]
    disk={str(root/n):b for n,b in files.items()}
    disk[str(root/'package-manifest.json')]=json.dumps(manifest,indent=2,allow_nan=False).encode()
    disk[str(root/'.transport/launch-intent.json')]=json.dumps(launch_intent).encode()
    disk[str(root/'.transport/bootstrap-owner.json')]=json.dumps(dict(pid=1234,pgid=1234,sid=1234,start_ticks=5678,role='detached-bootstrap')).encode()
    disk[str(root/'.transport/bootstrap.stdout')]=b'';disk[str(root/'.transport/bootstrap.stderr')]=b''
    disk['/proc/1234/stat']=('1234 (python3) '+' '.join(['S']+['0']*18+['5678'])).encode()
    disk['/sys/devices/virtual/dmi/id/board_asset_tag']=b'i-05427334d0e0bf830\n';disk['/proc/meminfo']=b'MemAvailable: 9000000 kB\n'
    class Writer(io.StringIO):
        def __init__(self,k):super().__init__();self.k=k
        def close(self):disk[self.k]=self.getvalue().encode();super().close()
    class P:
        def __init__(self,x):self.p=PurePosixPath(str(x))
        def __str__(self):return str(self.p)
        def __fspath__(self):return str(self.p)
        def __truediv__(self,n):return P(self.p/n)
        def read_bytes(self):return disk[str(self)]
        def read_text(self):return self.read_bytes().decode()
        def relative_to(self,b):return self.p.relative_to(str(b))
        def is_symlink(self):return False
        def is_file(self):return str(self) in disk
        def is_dir(self):return str(self) in dirs
        def exists(self):return self.is_file() or self.is_dir()
        def stat(self):
            mode=(stat.S_IFDIR|0o700) if self.is_dir() else (stat.S_IFREG|(0o600 if str(self).endswith(('.stdout','.stderr')) else 0o400))
            return types.SimpleNamespace(st_mode=mode,st_uid=1000,st_size=len(disk.get(str(self),b'')))
        def rglob(self,pattern):return (P(k) for k in list(disk) if k.startswith(str(self)+'/'))
        def mkdir(self,exist_ok=False):
            if not exist_ok and self.exists():raise FileExistsError(str(self))
            dirs.add(str(self))
        def open(self,mode):
            if mode!='x' or self.exists():raise ValueError('Only exclusive mock outputs')
            return Writer(str(self))
    def write(n,v):disk[str(root/n)]=json.dumps(v).encode()
    def command(label,args,limit,cwd,gate):
        calls.append(dict(label=label,args=list(map(str,args)),limit=limit));write('logs/runtime.status.json',dict(known_terminated=True,returncode=17));return False
    support=types.SimpleNamespace(write=write,command=command,trace_inventory=lambda root:dict(files=[]),
        sha=lambda path:'62ae6c68371b453c45b0913bb68c820f8dd4662255c12d15d6d82237da5551c6' if str(path).endswith('cs_python') else '4700f1f4544e0e30b7751840394c517b18ceaf6f35847790ac0bf46f0bfa6b6a')
    full=dict(scope['PINS']['driver_proof']);before={k:v for k,v in full.items() if k not in ('inputs_manifest_sha256','inputs_archive')}
    helpers={'screen_process_support':support,'screen_elf_gate':types.SimpleNamespace(inspect_build=lambda *a,**kw:json.loads(files['provenance/memory.json'])),
        'halo_preflight_driver':types.SimpleNamespace(preflight=lambda *a,**kw:dict(before),c=types.SimpleNamespace(load_inputs=lambda *a:(None,dict(archive=full['inputs_archive']))))}
    changes=dict(ROOT=P(root),Path=P,os=types.SimpleNamespace(getuid=lambda:uid,getppid=lambda:1234,getsid=lambda pid:1234,environ=dict(PATH=''),pathsep=':'),
        signal=types.SimpleNamespace(SIGALRM=14,signal=lambda *a:None,alarm=lambda *a:None),
        shutil=types.SimpleNamespace(disk_usage=lambda *a:types.SimpleNamespace(free=9*1024**3)),module=lambda path,name:helpers[name],time=types.SimpleNamespace(time=lambda:1790180000))
    resource=types.SimpleNamespace(RLIMIT_CORE=0,setrlimit=lambda *a:None)
    # Crucially detached_initial_transport is NOT replaced: actual manifest/files/owner enter it.
    with mock.patch.dict(scope,changes),mock.patch.dict('sys.modules',{'resource':resource}),mock.patch('subprocess.run',side_effect=AssertionError('No process')),mock.patch('subprocess.Popen',side_effect=AssertionError('No process')):
        rc=scope['main']()
    return rc,json.loads(disk[str(root/'operation.json')]),calls

class Tests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        source=Path(tempfile.mkdtemp(prefix='halo-v2-source-test-',dir=p.BASE));control=Path(tempfile.mkdtemp(prefix='halo-v2-control-test-',dir=p.BASE));control.rmdir()
        for path in p.HERE.iterdir():
            if path.is_file():shutil.copyfile(path,source/path.name)
        for dirname in ('inputs-v1','tests-v2','admission-tests-v1','outer-tests-v1'):shutil.copytree(p.HERE/dirname,source/dirname)
        (source/'correction-tests-v1').mkdir();synthetic=p.read(p.HERE/'tests-v2/result.json');synthetic['synthetic_staging_admission_only']=True;p.write(source/'correction-tests-v1/result.json',synthetic)
        sp=p.load(source/'prepare_outer.py','staged_halo_v2_preparer');sp.OUT=control
        with contextlib.redirect_stdout(io.StringIO()):cls.prepared=sp.prepare()
        cls.launcher=p.load(control/'launch_once.py','halo_v2_test_launcher');cls.launcher.prior();cls.files,cls.proof=cls.launcher.payload()
        p.load(control/'collector.py','collector');cls.life=p.load(control/'lifecycle.py','halo_v2_test_lifecycle');calls=[]
        def stub(command,**kwargs):
            calls.append(command);tree=ast.parse(kwargs['input'].decode());bindings={}
            for n in tree.body:
                if not isinstance(n,ast.Assign):break
                if len(n.targets)==1 and isinstance(n.targets[0],ast.Name):bindings[n.targets[0].id]=ast.literal_eval(n.value)
            if bindings['prior_receipt']!=p.FAILED_RECEIPT or bindings['prior_job']!='qeq-concurrent-halo12-runtime-v1-20260923':raise ValueError('Wrong actual closed predecessor')
            manifest=p.read(control/'runtime-v1/intent.json')['manifest'];packed=(control/'runtime-v1/package.tar.gz').read_bytes()
            cls.manifest=manifest;cls.launch_intent=cls.life.expected_launch_intent(cls.launcher,manifest,packed)
            with tarfile.open(fileobj=io.BytesIO(packed),mode='r:gz') as t:
                stored=t.extractfile('package-manifest.json').read();assert json.loads(stored)==manifest
            response=dict(status='PASS_DETACHED_PROCESS_CREATED_ONLY',job=p.JOB,namespace=p.NAMESPACE,pid=1234,deadline_epoch=manifest['deadline_epoch'],
                operation_complete=False,evidence_retrieved=False,automatic_retry=False,launch_intent_sha256=p.item(json.dumps(cls.launch_intent,indent=2,allow_nan=False).encode())['sha256'])
            kwargs['stdout'].write(('DETACHED '+json.dumps(response)+'\n').encode());return types.SimpleNamespace(returncode=0)
        with mock.patch.object(cls.life.subprocess,'run',side_effect=stub),contextlib.redirect_stdout(io.StringIO()):assert cls.life.launch(cls.launcher)==0
        assert len(calls)==1
        cls.scope=cls.launcher.remote.__dict__;cls.control=control
        p.write(control/'SYNTHETIC_ONLY.json',dict(process_boundary_stubs=1,subprocess_calls_executed=0,actual_manifest_used=True))
    def test_actual_manifest_enters_real_transport_gate_and_sdk_stub(self):
        rc,op,calls=exercise(self.scope,self.files,self.manifest,self.launch_intent)
        self.assertEqual(op['status'],'FAIL_RUNTIME',op);self.assertEqual(rc,2);self.assertEqual(op['runtime_sessions_requested'],1);self.assertEqual(len(calls),1);self.assertEqual(calls[0]['limit'],600)
        self.assertEqual(self.scope['DETACHED_CONTRACT'],self.manifest['transport_contract']);self.assertEqual(self.manifest['transport_contract']['outer_seconds'],840)
    def test_original_2040_mismatch_fails_before_sdk(self):
        with mock.patch.dict(self.scope,{'DETACHED_CONTRACT':self.scope['DETACHED_CONTRACT']|{'outer_seconds':2040}}):
            _,op,calls=exercise(self.scope,self.files,self.manifest,self.launch_intent)
        self.assertEqual(op['error'],"ValueError('Exact source-bound detached transport contract')");self.assertEqual(calls,[])
    def test_owner_and_manifest_tampering_rejected(self):
        bad=copy.deepcopy(self.launch_intent);bad['package_manifest_sha256']='0'*64
        _,op,calls=exercise(self.scope,self.files,self.manifest,bad);self.assertEqual(calls,[]);self.assertIn('Detached launch intent',op['error'])
        _,op,calls=exercise(self.scope,self.files,self.manifest,self.launch_intent,12);self.assertEqual(calls,[]);self.assertEqual(op['status'],'FAIL_PREFLIGHT')
    def test_core_and_inputs_exact_unchanged_derivation(self):
        files=derive.derive()
        for n,raw in files.items():self.assertEqual((p.HERE/n).read_bytes(),raw,n)
        for n in p.HOST_PINS:self.assertEqual((p.HERE/n).read_bytes(),(derive.OLD/n).read_bytes(),n)
        self.assertEqual(self.prepared['closed_prior_failure']['receipt_sha256'],p.FAILED_RECEIPT)
        self.assertEqual(self.prepared['closed_prior_failure']['runtime_sessions'],0)
    def test_fresh_controls_and_ack_identity(self):
        with self.assertRaises(ValueError):self.life.launch(self.launcher)
        ack=p.load(self.control/'acknowledge_once.py','halo_v2_test_ack');q=ack.remote_query('a'*64)
        self.assertIn(p.JOB,q);self.assertIn(p.NAMESPACE,q);compile(q,'not-executed','exec')
if __name__=='__main__':unittest.main()
