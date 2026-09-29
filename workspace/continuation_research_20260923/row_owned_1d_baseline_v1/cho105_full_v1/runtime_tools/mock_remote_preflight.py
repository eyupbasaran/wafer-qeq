"""In-memory Linux/environment stand-ins; never invokes SDK or subprocess."""
import contextlib,io,json,os,types
from pathlib import PurePosixPath
from unittest import mock

def exercise(scope,files,uid=1000):
    namespace=scope['NAMESPACE'];root=PurePosixPath(namespace)
    manifest=dict(schema=f"cho105-abi{scope['PINS']['pilot_abi']}-full-runtime-v3",remote_namespace=namespace,
        bounds=scope['BOUNDS'],params=scope['PARAMS'],compile_invocations=0,runtime_sessions=1,start_entrypoints_max=1,
        H_applications_max=400,automatic_retry=False,deadline_epoch=1790190000,
        files={n:scope['item'](raw) for n,raw in files.items()},provenance=scope['validate_provenance'](files))
    disk={str(root/n):raw for n,raw in files.items()};disk[str(root/'package-manifest.json')]=json.dumps(manifest).encode()
    disk['/sys/devices/virtual/dmi/id/board_asset_tag']=b'i-05427334d0e0bf830\n'
    disk['/proc/meminfo']=b'MemAvailable: 9000000 kB\n';directories={str(root)};calls=[]
    class Writer(io.StringIO):
        def __init__(self,key):super().__init__();self.key=key
        def close(self):disk[self.key]=self.getvalue().encode();super().close()
    class P:
        def __init__(self,value):self.p=PurePosixPath(str(value))
        def __str__(self):return str(self.p)
        def __fspath__(self):return str(self.p)
        def __truediv__(self,name):return P(self.p/name)
        def read_bytes(self):return disk[str(self)]
        def read_text(self):return self.read_bytes().decode()
        def relative_to(self,base):return self.p.relative_to(str(base))
        def is_symlink(self):return False
        def is_file(self):return str(self) in disk
        def exists(self):return str(self) in disk or str(self) in directories
        def stat(self):return types.SimpleNamespace(st_mode=0o100400,st_uid=1000)
        def rglob(self,pattern):return (P(k) for k in list(disk) if k.startswith(str(self)+'/'))
        def mkdir(self,exist_ok=False):
            if not exist_ok and self.exists():raise FileExistsError(str(self))
            directories.add(str(self))
        def open(self,mode):
            if mode!='x' or self.exists():raise ValueError('Exclusive simulated output')
            return Writer(str(self))
    def write(name,value):disk[str(root/name)]=json.dumps(value).encode()
    def command(label,args,limit,cwd,gate):
        calls.append(dict(label=label,args=list(map(str,args)),limit=limit))
        write('logs/runtime.status.json',dict(known_terminated=True,returncode=17))
        return False  # Deliberate stub outcome; never a successful science result.
    support=types.SimpleNamespace(write=write,command=command,trace_inventory=lambda root:dict(files=[]),
        sha=lambda p:'62ae6c68371b453c45b0913bb68c820f8dd4662255c12d15d6d82237da5551c6' if str(p).endswith('cs_python') else '4700f1f4544e0e30b7751840394c517b18ceaf6f35847790ac0bf46f0bfa6b6a')
    memory=json.loads(files['provenance/memory.json']);initialized=json.loads(files['provenance/initialized-memory.json'])
    helpers={'screen_process_support':support,'screen_elf_gate':types.SimpleNamespace(inspect_build=lambda *a,**k:memory),
        'screen_elf_initializers':types.SimpleNamespace(inspect_build=lambda *a,**k:initialized)}
    env=types.SimpleNamespace(getuid=lambda:uid,environ=dict(PATH=''),pathsep=':')
    fake_resource=types.SimpleNamespace(RLIMIT_CORE=0,setrlimit=lambda *a:None)
    changes=dict(ROOT=P(namespace),Path=P,os=env,signal=types.SimpleNamespace(SIGALRM=14,signal=lambda *a:None,alarm=lambda *a:None),
        shutil=types.SimpleNamespace(disk_usage=lambda *a:types.SimpleNamespace(free=9*1024**3)),
        module=lambda p,n:helpers[n],detached_initial_transport=lambda *a:set(),time=types.SimpleNamespace(time=lambda:1790180000))
    with mock.patch.dict(scope,changes),mock.patch.dict('sys.modules',{'resource':fake_resource}),mock.patch('subprocess.Popen',side_effect=AssertionError('No process')),mock.patch('subprocess.run',side_effect=AssertionError('No process')):
        rc=scope['main']()
    return rc,json.loads(disk[str(root/'operation.json')]),calls
