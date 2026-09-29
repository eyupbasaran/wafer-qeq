"""Local real-artifact remote.main exercise. Only environment/SDK are stand-ins."""
import hashlib,importlib.util,json,os,stat,sys,types
from pathlib import Path
from unittest import mock

def exercise(remote_raw,files,root,schema):
    root=Path(root);root.mkdir();scope=dict(__name__='ABI8_real_artifact_remote_test',__file__=str(root/'remote_once.py'))
    exec(compile(remote_raw,scope['__file__'],'exec'),scope)
    files=dict(files);files['remote_once.py']=remote_raw
    for n,b in files.items():
        path=root/n;path.parent.mkdir(parents=True,exist_ok=True)
        with path.open('xb') as f:f.write(b)
        path.chmod(stat.S_IREAD)
    manifest=dict(schema=schema,remote_namespace=str(root),bounds=scope['BOUNDS'],params=scope['PARAMS'],compile_invocations=0,runtime_sessions=1,
        start_entrypoints_max=1,H_applications_max=825,automatic_retry=False,deadline_epoch=1790190000,
        files={n:scope['item'](b) for n,b in files.items()},provenance=scope['validate_provenance'](files))
    with (root/'package-manifest.json').open('x') as f:json.dump(manifest,f)
    calls=[];loaded=[]
    def write(n,v):
        path=root/n;path.parent.mkdir(parents=True,exist_ok=True)
        with path.open('x') as f:json.dump(v,f)
    def command(label,args,limit,cwd,gate):
        calls.append(dict(label=label,args=list(map(str,args)),limit=limit))
        # SDK materialization stand-in: use only authenticated preserved support
        # ELFs; numerical/runtime output is not produced or claimed here.
        prior=Path(__file__).resolve().parents[2]/'paired_operator_v1/runtime_control_v4/runtime-v1/retrieved'
        receipt_raw=(prior/'retrieval-manifest.json').read_bytes()
        if hashlib.sha256(receipt_raw).hexdigest()!='49ea27f986a4f4f3dc04311a98b3a85f4e655b8c8bc35261a552e444cf06ec77':raise ValueError('Preserved SDK-support fixture receipt')
        receipt=json.loads(receipt_raw)
        for name in ('build/generated/coord.elf','build/generated/default.elf','build/generated/MEMCPY_XY_ROUTES.elf'):
            raw=(prior/name).read_bytes()
            if scope['item'](raw)!=receipt['files'][name]:raise ValueError('Exact preserved SDK-support fixture '+name)
            target=root/name;target.parent.mkdir(parents=True,exist_ok=True)
            with target.open('xb') as f:f.write(raw)
        write('logs/runtime.status.json',dict(status='PASS_COMMAND',known_terminated=True,returncode=0))
        write('output/result.json',dict(scope['PINS']['driver_contract'],primary_error=None,stop_error=None,
            counters=dict(runtime_constructors_requested=1,load_calls=1,run_calls=1,h2d_calls=1,start_launch_calls=1,d2h_calls=32,stop_calls=1)))
        return True
    support=types.SimpleNamespace(write=write,command=command,trace_inventory=lambda root:dict(files=[]),
        sha=lambda path:'62ae6c68371b453c45b0913bb68c820f8dd4662255c12d15d6d82237da5551c6' if str(path).endswith('cs_python') else '4700f1f4544e0e30b7751840394c517b18ceaf6f35847790ac0bf46f0bfa6b6a')
    real_module=scope['module']
    def module(path,name):
        if name=='screen_process_support':return support
        loaded.append(name);return real_module(path,name)
    class Text:
        def __init__(self,value):self.value=value
        def read_text(self):return self.value
    def path(value):
        if str(value)=='/sys/devices/virtual/dmi/id/board_asset_tag':return Text('i-05427334d0e0bf830\n')
        if str(value)=='/proc/meminfo':return Text('MemAvailable: 9000000 kB\n')
        return Path(value)
    env=types.SimpleNamespace(getuid=lambda:1000,environ={'PATH':''},pathsep=':')
    resource=types.SimpleNamespace(RLIMIT_CORE=0,setrlimit=lambda *a:None)
    changes=dict(ROOT=root,NAMESPACE=str(root),Path=path,os=env,module=module,
        signal=types.SimpleNamespace(SIGALRM=14,signal=lambda *a:None,alarm=lambda *a:None),
        shutil=types.SimpleNamespace(disk_usage=lambda *a:types.SimpleNamespace(free=9*1024**3)),
        detached_initial_transport=lambda *a:set(),time=types.SimpleNamespace(time=lambda:1790180000))
    with mock.patch.dict(scope,changes),mock.patch.dict(sys.modules,{'resource':resource}),mock.patch('subprocess.Popen',side_effect=AssertionError('No SDK process')),mock.patch('subprocess.run',side_effect=AssertionError('No SDK process')):
        rc=scope['main']()
    result=json.loads((root/'operation.json').read_bytes())
    with (root/'DO_NOT_LAUNCH.txt').open('x') as f:f.write('Synthetic execution environment; real compiled ELF checks. No SDK or numerical capture. Never launch.\n')
    return rc,result,calls,loaded
