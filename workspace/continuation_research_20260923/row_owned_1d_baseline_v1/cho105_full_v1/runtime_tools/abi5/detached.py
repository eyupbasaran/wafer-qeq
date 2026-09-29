"""Narrow pure-source adaptation using the real-disconnect-qualified helper."""
import ast,hashlib,importlib.util,json,types
from pathlib import Path
HERE=Path(__file__).resolve().parent
BASE=HERE.parents[2]
ADAPTER=BASE/'disconnect_qualification_2200_v1/adapter.py'
ADAPTER_SHA='8c5fc261312358a89ce944397843243fa0ee246ed59ba4fd4830bb5d34b9e7e6'
TRANSPORT=HERE.parents[4]/'continuation_research_20260912/full3000_operator_v1/runtime_once.py'
TRANSPORT_SHA='dd1f9077b242e2073fd1b74ac3217f9b7f67e88974247f4cdb5a01fbef2d8335'
QUALIFIED=BASE/'disconnect_qualification_2200_v1/capture-v1/result.json'
QUALIFIED_SHA='0e7302fe194f2654b965c535273e19a5e06b8581faa8c142aea2b7d00c8718e3'
def need(v,label):
    if not v:raise ValueError(label)
def readpin(path,pin):
    raw=path.read_bytes();need(hashlib.sha256(raw).hexdigest()==pin,'Pinned detached support '+str(path));return raw
def helper():
    m=types.ModuleType('qualified_detach_runtime');m.__file__=str(ADAPTER)
    exec(compile(readpin(ADAPTER,ADAPTER_SHA),str(ADAPTER),'exec'),m.__dict__)
    value=json.loads(readpin(QUALIFIED,QUALIFIED_SHA));need(value['status']=='PASS_REAL_SSH_DISCONNECT_LINUX_TOY','Actual Linux transport qualification')
    return m.module()
def function(s,name):return ast.get_source_segment(s,next(n for n in ast.parse(s).body if isinstance(n,ast.FunctionDef) and n.name==name))
def swap_function(s,name,new):
    old=function(s,name);need(s.count(old)==1,'Unique function '+name);return s.replace(old,new,1)
def bootstrap(launch):
    raw=readpin(TRANSPORT,TRANSPORT_SHA).decode()
    original=ast.literal_eval(next(n.value for n in ast.parse(raw).body if isinstance(n,ast.Assign) and any(isinstance(t,ast.Name) and t.id=='BOOTSTRAP' for t in n.targets)))
    scope={'t':types.SimpleNamespace(BOOTSTRAP=original,need=need)}
    exec(function(launch,'replace_once')+'\n'+function(launch,'bootstrap'),scope)
    return helper().derive_bootstrap(scope['bootstrap'](),'runtime',1440)
def adapt_sources(items):
    out=dict(items);source,contract=bootstrap(out['launch_once.py'].decode())
    s=out['launch_once.py'].decode()
    s=swap_function(s,'bootstrap','def bootstrap():\n    return '+repr(source))
    s=swap_function(s,'launch',"def launch():\n    import lifecycle\n    return lifecycle.launch(sys.modules[__name__])")
    s=s[:s.index("if __name__=='__main__':")]+'''TRANSPORT_CONTRACT = '''+repr(contract)+'''
if __name__=='__main__':
    import lifecycle
    parser=argparse.ArgumentParser(description=__doc__)
    mode=parser.add_mutually_exclusive_group(required=True)
    mode.add_argument('--review',action='store_true');mode.add_argument('--launch-approved',action='store_true')
    mode.add_argument('--progress-read-only',action='store_true');mode.add_argument('--collect-read-only',action='store_true')
    parser.add_argument('--wait-seconds',type=int,default=0)
    args=parser.parse_args()
    if args.review:
        predecessor=prior();files,provenance=payload();bootstrap()
        print(json.dumps(dict(status='PASS_LOCAL_DETACHED_RUNTIME_PAYLOAD_REVIEW_ONLY',package_files=len(files)+1,
            unpacked_bytes=sum(map(len,files.values())),provenance=provenance,prior=predecessor,
            network_connections=0,runtime_sessions=0,transport=TRANSPORT_CONTRACT),indent=2))
    elif args.launch_approved:raise SystemExit(launch())
    else:raise SystemExit(lifecycle.collect(sys.modules[__name__],args.wait_seconds,args.progress_read_only))
'''
    out['launch_once.py']=s.encode()
    out['remote_once.py']=helper().derive_remote(out['remote_once.py'].decode(),contract).encode()
    for name in ('lifecycle.py','collector.py'):out[name]=(HERE/name).read_bytes()
    for name,raw in out.items():compile(raw,name,'exec')
    return out
def qualification_paths():
    helper()
    return {'qualified-detach-adapter':ADAPTER,'qualified-detach-parent':BASE/'disconnect_safe_launch_v1/derive.py',
        'real-disconnect-proof':QUALIFIED,'runtime-transport-template':TRANSPORT}
