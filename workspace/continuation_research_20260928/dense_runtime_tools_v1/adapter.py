"""Future ABI27 outer control. Authoring/importing performs no operation.

Root alone may call prepare/launch/collect/acknowledge after a separate explicit
future authorization. No calendar, runtime duration, boot or IP has a default.
"""
import ast
import base64
import hashlib
import importlib.util
import io
import ipaddress
import json
from pathlib import Path, PurePosixPath
import re
import subprocess
import sys
import tarfile
import time
import types

HERE=Path(__file__).resolve().parent
WORKSPACE=HERE.parents[1]
OLD=WORKSPACE/'continuation_research_20260926'
BASE=OLD/'runtime_control_tools_v2/adapter.py'
BASE_SHA='8de3276a22b9ccb0e294b92c626b00e0784b4ae1fab580c25c26a35ff464fb8b'
COMPILE_TOOLS=OLD/'experiment_control_v1'
PINS={
    'control':(COMPILE_TOOLS/'control.py','01ef65f544101119c9c877e20f67000a0c50d8bec3768b9c92de920ba5300dfa'),
    'bootstrap':(COMPILE_TOOLS/'bootstrap.py','2918037c9204842ce9c7b477ed5bd82117498caf3a268f0c40c75e5968264de5'),
    'ack':(COMPILE_TOOLS/'acknowledge.py','2ae0ce36aeba73a26b9c21173343b39e7c55da9a5782ebfdefff4c3f9268ffc2'),
    'collector':(WORKSPACE/'continuation_research_20260923/row_owned_1d_baseline_v1/concurrent_halo_compile_v3/collector.py','c9228565fd604ceb637b334d8ef03b130d944f57cafc05c941dad14775309d2a'),
    'reader':(HERE.parent/'dense_payload_reader_v1/reader.py','d15fc55f563180a4e4fbd7fa09ee814c9159351d8ed49f86f339d4488b3916b6'),
    'abi27_contract':(HERE.parent/'dense_runtime_contract_v1/contract.py','fc1300ae26e16fc2dafb785efa271e0c507562411d63da25a2c004b5cff83f46'),
    'window':(HERE/'window.py','289b6e9ad0c7066479a7e42c0bb5fe8225fe2434db3a5c8aef289da08eb3cb99'),
    'process_support':(HERE/'process_support.py','6fc94275189a1a6b2623d43df3e45a186ea3f0e7c0228bd18f4ff793f4d2b1ef'),
    'elf_gate':(WORKSPACE/'continuation_research_20260923/compensated_arithmetic_probe_v1/attempt-v1/retrieved/elf_gate.py','49df3b3eaf1e47b7933bd6ad32165ce3614421e932f6b7c0f27b308e6accfa21'),
}
# Filled only after local source review; absence blocks preparation/rendering.
OWN_PINS={'provenance':'de730283fb98e338f63c7d07a3ee6c3375f704bdaa07da93d407844dd9a9d2a9',
          'remote_runtime':'d5c48aabc2c7438f325dbae5ef735cf322ebf9be4d93bf6903471f1953a3e2ec'}


def need(ok,label):
    if not ok:raise ValueError(label)


def ident(raw):return dict(bytes=len(raw),sha256=hashlib.sha256(raw).hexdigest())


def pinned(path,sha):
    need(type(sha) is str and re.fullmatch('[0-9a-f]{64}',sha),'Reviewed source freeze required')
    path=Path(path)
    need(path.is_absolute(),'Absolute authenticated source')
    import os,stat
    for entry in (path,*path.parents):
        s=entry.lstat();need(not stat.S_ISLNK(s.st_mode) and not getattr(s,'st_file_attributes',0)&0x400,'No helper links/reparse ancestors')
    before=path.stat();need(before.st_nlink==1 and stat.S_ISREG(before.st_mode) and before.st_size<=2*1048576,'Bounded regular source')
    with path.open('rb') as f:
        opened=os.fstat(f.fileno());raw=f.read(2*1048576+1);after=os.fstat(f.fileno())
    ending=path.stat()
    keys=lambda s:(s.st_dev,s.st_ino,s.st_size,s.st_mtime_ns)
    need(keys(before)==keys(opened)==keys(after)==keys(ending) and len(raw)==before.st_size and ident(raw)['sha256']==sha,'Exact stable authenticated source')
    return raw


def module(name):
    path,sha=PINS[name] if name in PINS else (HERE/(name+'.py'),OWN_PINS[name])
    raw=pinned(path,sha)
    spec=importlib.util.spec_from_file_location('dense_future_'+name,path)
    value=importlib.util.module_from_spec(spec);sys.modules[spec.name]=value
    exec(compile(raw,str(path),'exec'),value.__dict__)
    return value


def selected_functions(raw,names):
    """No inherited assignments, imports, main block or implicit old window."""
    source=raw.decode();tree=ast.parse(source)
    found={node.name:ast.get_source_segment(source,node) for node in tree.body
           if isinstance(node,ast.FunctionDef) and node.name in names}
    need(set(found)==set(names),'Exact inherited function census')
    return '\n\n'.join(found[name] for name in names)+'\n'


def reader_module():return module('reader')


def regular(path):
    path=Path(path).absolute();reader=reader_module()
    with reader.MappedReader(path.parent,[('file',path.name)]) as files:return files.read_blob('file')


def low_control():
    names=('need','ident','safe','save','save_bytes','ssh','package','run_once','next_capture')
    raw=pinned(*PINS['control']);source=selected_functions(raw,names)
    namespace=dict(json=json,hashlib=hashlib,Path=Path,PurePosixPath=PurePosixPath,ipaddress=ipaddress,
        io=io,tarfile=tarfile,time=time,subprocess=subprocess,regular=regular)
    exec(compile(source,'authenticated-low-level-functions-only','exec'),namespace)
    namespace['regular']=regular
    namespace['collector']=lambda:module('collector')
    return types.SimpleNamespace(**{name:namespace[name] for name in names+('regular','collector')},
        GUARD_SHA='bff325b489fb89b08be88da4b1449e1fc4e8952556f77cfa5fcff39e49d7dc83')


def once(source,old,new):
    need(source.count(old)==1,'Unique inherited anchor '+old)
    return source.replace(old,new,1)


def bootstrap_source():
    """Pure generation from one authenticated baseline, no remote execution."""
    source=pinned(*PINS['bootstrap']).decode()
    source=once(source,"time.time()+1080<manifest['deadline_epoch']",
        "time.time()+manifest['bounds']['whole_operation_seconds']<manifest['deadline_epoch']")
    source=once(source,"root/'remote_compile.py'","root/'remote_runtime.py'")
    source=once(source,'child.wait(timeout=840)',"child.wait(timeout=manifest['bounds']['outer_seconds'])")
    source=once(source,"role='compile-supervisor'","role='runtime-supervisor'")
    source=once(source,"operation['compile_invocations'] in (0,1) and operation['runtime_sessions_requested']==0",
        "operation['compile_invocations']==0 and operation['runtime_sessions_requested'] in (0,1)")
    source=once(source,"if operation['compile_invocations']:","if operation['runtime_sessions_requested']:")
    source=source.replace('logs/compile.owner.json','logs/runtime.owner.json').replace('logs/compile.status.json','logs/runtime.status.json')
    source=once(source,"need(all(v['phase']=='received' for v in state['jobs'].values()),'No outstanding managed job')", """need(all(v['phase']=='received' for v in state['jobs'].values()),'No outstanding managed job')
prior=state['jobs'].get(manifest['compile_job'],{})
need(prior.get('phase')=='received' and prior.get('receipt_sha256')==manifest['compile_receipt_sha256'],'Exact acknowledged compile job')
old=Path(manifest['compile_namespace'])
need(old.parent==Path('/home/ubuntu') and old.is_dir() and not old.is_symlink() and old.stat().st_uid==1000,'Preserved compile namespace')
need(sha(old/'retrieval-manifest.json')==manifest['compile_receipt_sha256'],'Preserved compile receipt')""")
    source=once(source,"need(os.getuid()==1000,'Ordinary user')", """def phase_timeout(signum,frame):raise TimeoutError('Bounded bootstrap phase expired')
signal.signal(signal.SIGALRM,phase_timeout)
signal.setitimer(signal.ITIMER_REAL,manifest['bounds']['bootstrap_preflight_seconds'])
need(os.getuid()==1000,'Ordinary user')""")
    source=once(source,"signal.signal(signal.SIGHUP,signal.SIG_IGN)",
        "signal.setitimer(signal.ITIMER_REAL,0)\nsignal.signal(signal.SIGHUP,signal.SIG_IGN)")
    source=once(source,'except subprocess.TimeoutExpired:\n        import importlib.util',
        """except subprocess.TimeoutExpired:
        cleanup_deadline=time.monotonic()+manifest['bounds']['bootstrap_termination_seconds']
        cleanup_exception=TimeoutError
        def cleanup_timeout(signum,frame):
            raise cleanup_exception('Shared bootstrap termination deadline expired; custody unresolved')
        signal.signal(signal.SIGALRM,cleanup_timeout)
        cleanup_remaining=cleanup_deadline-time.monotonic()
        need(cleanup_remaining>0,'Shared fallback budget remains before helper import')
        signal.setitimer(signal.ITIMER_REAL,cleanup_remaining)
        import importlib.util""")
    source=once(source,"spec=importlib.util.spec_from_file_location('owned_cleanup',root/'process_support.py')",
        "need(sha(root/'process_support.py')=="+repr(PINS['process_support'][1])+",'Authenticated fallback termination helper')\n        spec=importlib.util.spec_from_file_location('owned_cleanup',root/'process_support.py')")
    source=once(source,'termination=dict(supervisor=support.terminate_group(child.pid,child))',
        """cleanup_exception=support.BootstrapTerminationDeadline
        need(time.monotonic()<cleanup_deadline,'Shared fallback budget remains after helper import')
        termination=dict(supervisor=support.terminate_group(child.pid,child))""")
    source=once(source,"termination['compiler']=support.terminate_group(co['pgid'])",
        "need(time.monotonic()<cleanup_deadline,'Shared fallback budget remains before second group')\n                    termination['compiler']=support.terminate_group(co['pgid'])")
    source=once(source,'signal.setitimer(signal.ITIMER_REAL,remaining)',
        "signal.setitimer(signal.ITIMER_REAL,min(manifest['bounds']['publication_margin_seconds'],remaining))")
    source=once(source,"except BaseException as exc:\n    try:\n        with (transport/'bootstrap-failure.json')",
        "except BaseException as exc:\n    signal.setitimer(signal.ITIMER_REAL,0)\n    try:\n        with (transport/'bootstrap-failure.json')")
    ast.parse(source)
    return source


def remote_source():
    generator=module('remote_runtime')
    helpers={name:PINS[name][1] for name in ('window','reader','abi27_contract','process_support','elf_gate')}
    helpers['provenance']=OWN_PINS['provenance']
    return generator.render(helpers)


def bootstrap_code(manifest,packed):
    code='manifest='+repr(manifest)+'\npackage_sha='+repr(ident(packed)['sha256'])+'\npackage64='+repr(base64.b64encode(packed).decode())+'\n'+bootstrap_source()
    need(len(code.encode())<=256*1048576,'Bounded streamed bootstrap source')
    ast.parse(code)
    return code.encode()


def prepare(*,workspace_root,scientific_pairs,producer_pairs,window_raw,window_sha256,
            trust_raw,trust_sha256,output):
    """Future root-only preparation; absent explicit new authority no writes occur."""
    policy=module('window');w,b=policy.validate(window_raw,window_sha256,time.time(),True)
    need(trust_sha256==w['provenance_binding_sha256'],'Window binds externally reviewed provenance')
    contract=module('abi27_contract');reader=reader_module();c=low_control()
    output=Path(output)
    need(output.is_absolute() and '..' not in output.parts and output.is_relative_to(WORKSPACE)
         and output.name==w['job'] and not output.exists(),'Fresh explicit workspace-local job namespace')
    with reader.MappedReader(output.parent,[]):pass
    with reader.MappedReader(Path(workspace_root),scientific_pairs) as science:
        with reader.MappedReader(Path(workspace_root),producer_pairs) as producers:
            verified_bytes={}
            def cached_read(name):
                if name not in verified_bytes:verified_bytes[name]=science.read_blob(name)
                return verified_bytes[name]
            proof=contract.verify_package(science.names,cached_read,trust_raw,trust_sha256,producers.names,producers.read_blob)
            need(set(verified_bytes)==set(science.names),'Every exact consumed scientific byte string verified')
            files={'scientific/'+name:verified_bytes[name] for name in science.names}
    need(proof['admission']['sha256']==policy.ADMISSION_SHA,'Exact published dense admission')
    for name in ('abi27_contract','window','reader','process_support','elf_gate'):
        files[name+'.py']=pinned(*PINS[name])
    files['provenance.py']=pinned(HERE/'provenance.py',OWN_PINS['provenance'])
    files['remote_runtime.py']=remote_source()
    files['authorization.json']=window_raw;files['provenance-binding.json']=trust_raw
    a=contract.admission(files['scientific/admission/admission.json'],contract.trust_document(trust_raw,trust_sha256))
    manifest=dict(schema='dense-abi27-future-runtime-v1',kind='runtime',arm='dense',params=dict(pcols=40,prows=25),
        namespace=w['namespace'],job=w['job'],boot_id=w['boot_id'],instance_id=w['instance_id'],deadline_epoch=w['deadline_epoch'],
        guard_sha256=w['guard_sha256'],bounds=b,compile_invocations=0,runtime_sessions=1,start_entrypoints_max=1,
        H_applications_max=400,input_H2D_max=1,automatic_retry=False,compile_job=a['compile_job'],
        compile_namespace=a['compile_namespace'],compile_receipt_sha256=a['compile_receipt_sha256'],
        window_sha256=window_sha256,provenance_binding_sha256=trust_sha256,local_package_verification=proof,
        files={name:ident(raw) for name,raw in files.items()})
    need(len(files)==2056 and sum(len(raw) for raw in files.values())<=256*1048576,'Closed bounded future input size')
    packed_files=dict(files);packed_files['package-manifest.json']=json.dumps(manifest,indent=2,allow_nan=False).encode()
    packed=c.package(packed_files);need(len(packed)<=192*1048576,'Bounded future compressed package')
    code=bootstrap_code(manifest,packed)
    policy.validate(window_raw,window_sha256,time.time(),True)
    # All scientific and code identities have been checked before the first write.
    output.mkdir(exist_ok=False);payload=output/'payload';payload.mkdir()
    for name,raw in files.items():
        c.safe(name);path=payload/name;path.parent.mkdir(parents=True,exist_ok=True);c.save_bytes(path,raw)
    c.save_bytes(output/'package.tar.gz',packed);c.save_bytes(output/'bootstrap.py',code)
    c.save(output/'preparation.json',dict(manifest=manifest,package=ident(packed),bootstrap=ident(code),
        command=c.ssh(w['ip']),adapter=ident(regular(Path(__file__))),window_sha256=window_sha256,
        provenance_binding_sha256=trust_sha256,network_connections=0))
    return dict(status='PASS_LOCAL_ABI27_PREPARATION_ONLY',job=w['job'],namespace=w['namespace'],
        package_bytes=len(packed),scientific_files=2047,files=len(files),runtime_launched=False)


def prepared(output,expected_window_sha256):
    output=Path(output).absolute();reader=reader_module();policy=module('window');c=low_control()
    with reader.MappedReader(output,[('preparation','preparation.json'),('package','package.tar.gz'),
        ('bootstrap','bootstrap.py'),('window','payload/authorization.json')]) as stored:
        value=policy.closed_json(stored.read_blob('preparation'));w,b=policy.validate(stored.read_blob('window'),expected_window_sha256,time.time(),False)
        need(value['window_sha256']==expected_window_sha256==value['manifest']['window_sha256'] and
             value['command']==c.ssh(w['ip']),'Externally authenticated prepared operation identity')
        packed=stored.read_blob('package');bootstrap=stored.read_blob('bootstrap')
        need(value['adapter']==ident(regular(Path(__file__))) and value['package']==ident(packed)
             and value['bootstrap']==ident(bootstrap),'Exact preserved preparation bytes')
        m=value['manifest'];need(m['bounds']==b and m['boot_id']==w['boot_id'] and m['deadline_epoch']==w['deadline_epoch'], 'Future operation policy')
        need(bootstrap==bootstrap_code(m,packed),'Exact regenerated reviewed bootstrap, not self-reported hash alone')
        need(len(packed)<=192*1048576,'Compressed package cap')
        with tarfile.open(fileobj=io.BytesIO(packed),mode='r:gz') as archive:
            members=archive.getmembers()
            need(len(members)<=4096 and len({entry.name for entry in members})==len(members) and
                 sum(entry.size for entry in members)<=256*1048576,'Bounded unique prepared archive')
            need({entry.name for entry in members}==set(m['files'])|{'package-manifest.json'},'Exact prepared archive closure')
            for entry in members:
                c.safe(entry.name);need(entry.isfile(),'Regular archive member')
                data=archive.extractfile(entry).read()
                if entry.name=='package-manifest.json':need(data==json.dumps(m,indent=2,allow_nan=False).encode(),'Exact archived manifest')
                else:need(ident(data)==m['files'][entry.name],'Actual archived bytes '+entry.name)
    proof=module('provenance');proof.validate(output/'payload',value['manifest'])
    need(value['manifest']['files']['remote_runtime.py']==ident(remote_source()),'Current frozen supervisor source')
    return value


def launch(output,expected_window_sha256):
    output=Path(output).absolute();value=prepared(output,expected_window_sha256);c=low_control();policy=module('window')
    w,b=policy.validate(regular(output/'payload/authorization.json'),expected_window_sha256,time.time(),True)
    source=regular(output/'bootstrap.py')
    need(ident(source)==value['bootstrap'],'Final consumed exact bootstrap')
    capture,raw=c.run_once(output,'launch-v1',value['command'],source.decode(),b['launch_transport_seconds'])
    lines=raw.decode().splitlines();need(len(lines)==1 and lines[0].startswith('DETACHED '),'One detached acknowledgement; otherwise observe, never retry launch')
    result=policy.closed_json(lines[0][9:].encode())
    need(result['job']==w['job'] and result['namespace']==w['namespace'] and result['boot_id']==w['boot_id']
         and result['operation_complete'] is False and type(result['pid']) is int and result['pid']>1,'Actual detached process join')
    c.save(capture/'result.json',result);return result


def custody_functions():
    """Select only inspected v2 observation/ACK functions, with explicit rebinding."""
    raw=pinned(BASE,BASE_SHA)
    names=('collector_source','collect','acknowledgement_source','acknowledge')
    source=selected_functions(raw,names)
    source=once(source,'repr(BOOT)',"repr(m['boot_id'])")
    source=once(source,'def collect(output,progress):','def collect(output,progress,expected_window_sha256):')
    source=once(source,'def acknowledge(output,verify_only=False):','def acknowledge(output,expected_window_sha256,verify_only=False):')
    need(source.count('value=prepared(output)')==2,'Both future-bound observation entrypoints')
    source=source.replace('value=prepared(output)','value=prepared(output,expected_window_sha256)')
    source=once(source,"operation['status']=='PASS_MATCHED3000_TWO_H_READBACK_ONLY'","operation['status']=='PASS_ABI27_RESIDENT_READBACK_ONLY'")
    source=once(source,"runtime=load(HERE/'remote_runtime.py','runtime_session_check')\n        runtime.verify_session(json.loads(c.regular(target/'output/result.json')),m['arm'])",
        "proof=module('provenance')\n        proof.verify_session(target,m)")
    source=once(source,"sys.modules['control']=c;ack=load(COMPILE_TOOLS/'acknowledge.py','runtime_ack_template')\n    code=ack.REMOTE",
        "tree=ast.parse(pinned(*PINS['ack']).decode())\n    code=ast.literal_eval(next(n.value for n in tree.body if isinstance(n,ast.Assign) and any(isinstance(t,ast.Name) and t.id=='REMOTE' for t in n.targets)))")
    namespace=dict(c=low_control(),prepared=prepared,replace_once=once,json=json,Path=Path,base64=base64,
        io=io,tarfile=tarfile,module=module,ast=ast,pinned=pinned,PINS=PINS)
    exec(compile(source,'authenticated-runtime-observation-functions-only','exec'),namespace)
    return namespace


def collect(output,expected_window_sha256,progress=False):
    need(type(progress) is bool,'Explicit observation mode')
    return custody_functions()['collect'](Path(output).absolute(),progress,expected_window_sha256)


def acknowledge(output,expected_window_sha256,verify_only=False):
    need(type(verify_only) is bool,'Explicit ACK mode')
    return custody_functions()['acknowledge'](Path(output).absolute(),expected_window_sha256,verify_only)
