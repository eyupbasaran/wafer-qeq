"""Execute the exact generated remote main with Linux/SDK boundaries stubbed only."""
import io,json,types,unittest
from pathlib import PurePosixPath
from unittest import mock
import prepare_outer as p
def exercise(scope,files,uid):
    root=PurePosixPath(scope['NAMESPACE']);manifest=dict(schema=p.SCHEMA,remote_namespace=str(root),bounds=p.BOUNDS,params=p.PARAMS,
        compile_invocations=0,runtime_sessions=1,start_entrypoints_max=3,H_applications_max=0,transport_entries=3,guard_collectives=9,
        automatic_retry=False,deadline_epoch=1790190000,files={n:p.item(b) for n,b in files.items()},provenance=scope['validate_provenance'](files))
    disk={str(root/n):b for n,b in files.items()};disk[str(root/'package-manifest.json')]=json.dumps(manifest).encode()
    disk['/sys/devices/virtual/dmi/id/board_asset_tag']=b'i-05427334d0e0bf830\n';disk['/proc/meminfo']=b'MemAvailable: 9000000 kB\n';dirs={str(root)};calls=[]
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
        def exists(self):return str(self) in disk or str(self) in dirs
        def stat(self):return types.SimpleNamespace(st_mode=0o100400,st_uid=1000)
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
    changes=dict(ROOT=P(root),Path=P,os=types.SimpleNamespace(getuid=lambda:uid,environ=dict(PATH=''),pathsep=':'),
        signal=types.SimpleNamespace(SIGALRM=14,signal=lambda *a:None,alarm=lambda *a:None),
        shutil=types.SimpleNamespace(disk_usage=lambda *a:types.SimpleNamespace(free=9*1024**3)),module=lambda path,name:helpers[name],
        detached_initial_transport=lambda *a:set(),time=types.SimpleNamespace(time=lambda:1790180000))
    resource=types.SimpleNamespace(RLIMIT_CORE=0,setrlimit=lambda *a:None)
    with mock.patch.dict(scope,changes),mock.patch.dict('sys.modules',{'resource':resource}),mock.patch('subprocess.run',side_effect=AssertionError('No process')),mock.patch('subprocess.Popen',side_effect=AssertionError('No process')):
        rc=scope['main']()
    return rc,json.loads(disk[str(root/'operation.json')]),calls
class Tests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        out,_,cls.files,_,_=p.prospective();cls.scope=dict(__name__='halo_fake_main',__file__=str(p.OUT/'remote_once.py'));exec(compile(out['remote_once.py'],cls.scope['__file__'],'exec'),cls.scope)
    def test_exact_main_reaches_one_600_second_sdk_stub(self):
        rc,op,calls=exercise(self.scope,self.files,1000)
        self.assertEqual(rc,2);self.assertEqual(op['status'],'FAIL_RUNTIME');self.assertEqual(op['runtime_sessions_requested'],1);self.assertEqual(len(calls),1)
        self.assertEqual(calls[0]['limit'],600);self.assertIn('--compile-ack-sha256',calls[0]['args']);self.assertIn(p.admission.ACK_SHA,calls[0]['args'])
    def test_geometry_not_used_as_unix_uid(self):
        rc,op,calls=exercise(self.scope,self.files,12);self.assertEqual(rc,2);self.assertEqual(op['status'],'FAIL_PREFLIGHT');self.assertEqual(calls,[])
if __name__=='__main__':unittest.main()
