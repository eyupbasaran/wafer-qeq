"""Deferred runtime source for RX4 and a genuine future successful compilation."""
import ast,difflib,hashlib,json
from pathlib import Path
import adapter_parts as parts
HERE=Path(__file__).resolve().parent;OLD=HERE.parent/'concurrent_halo_runtime_v3'
PARENT_MANIFEST_SHA='9a894080cf3b37d95d70d10d1fe0d8b89cf48ed88f1e47b18ef2be44d0c68334'
CANDIDATE_SHA='d71429ed453bc56e17c8433504459ffae966402f4e747ba4eb4de86b7213f852'
KERNEL_SHA='b74c1111a9b97a068ffb7cca872882eb0c2c65a07dbbb2c9918fa4334dfaaf67'
FATAL_SHA='b40e8af2863fe3e35356f55e98d291e786228312bb3e25ae37739d11c78ac3a7'
def sha(raw):return hashlib.sha256(raw).hexdigest()
def once(s,a,b):
    if s.count(a)!=1:raise ValueError('Exact reviewed source anchor '+a[:90])
    return s.replace(a,b,1)
def function(s,n):return ast.get_source_segment(s,next(x for x in ast.parse(s).body if isinstance(x,ast.FunctionDef) and x.name==n))
def replacefn(s,n,b):return once(s,function(s,n),b.rstrip())
def assignment(s,n,v):
    node=next(x for x in ast.parse(s).body if isinstance(x,ast.Assign) and any(isinstance(t,ast.Name) and t.id==n for t in x.targets))
    return once(s,ast.get_source_segment(s,node),n+'='+repr(v))
def derive():
    raw=(OLD/'derivation.json').read_bytes()
    if sha(raw)!=PARENT_MANIFEST_SHA:raise ValueError('Exact previous source inventory')
    inventory=json.loads(raw)['files'];names=('contract.py','driver.py','elf_metadata.py','prepare_inputs.py','check_session.py','test_runtime.py','prepare_outer.py','finalize_outer.py','inputs-v1/inputs.npz','inputs-v1/manifest.json')
    old={}
    for n in names:
        raw=(OLD/n).read_bytes()
        if dict(bytes=len(raw),sha256=sha(raw))!=inventory[n]:raise ValueError('Exact parent '+n)
        old[n]=raw
    out=dict(old)
    s=old['contract.py'].decode()
    s=once(s,"CANDIDATE_SHA='76f50f2891c211ad6e4d8403966518ffb7b535310d048cfb0a9ef2da457fffd0'","CANDIDATE_SHA="+repr(CANDIDATE_SHA))
    s=once(s,"KERNEL_SHA='4e60105979b2503508689559da2ddf85b624584c6ce862a9ae9036364fc0295c'","KERNEL_SHA="+repr(KERNEL_SHA))
    s=s.replace('qeq-concurrent-halo12-compile-v2-20260923','qeq-concurrent-halo12-compile-v3-20260923').replace('/home/ubuntu/qeq-concurrent-halo12-20260923-compile-v2','/home/ubuntu/qeq-concurrent-halo12-20260923-compile-v3')
    out['contract.py']=s.encode()
    s=old['driver.py'].decode()
    s=once(s,"op['status']=='FAIL_INITIALIZERS'","op['status']==c.COMPILE_STATUS")
    s=once(s,"acknowledged_operation_status='FAIL_INITIALIZERS',acknowledged_operation_returncode=2","acknowledged_operation_status=c.COMPILE_STATUS,acknowledged_operation_returncode=0")
    out['driver.py']=s.encode()
    out['prepare_inputs.py']=once(old['prepare_inputs.py'].decode(),"concurrent_halo_native_v2/review-v1","concurrent_halo_native_v3/review-v1").encode()
    manifest=json.loads(old['inputs-v1/manifest.json']);manifest['candidate_manifest_sha256']=CANDIDATE_SHA;manifest['source_kernel_sha256']=KERNEL_SHA
    out['inputs-v1/manifest.json']=(json.dumps(manifest,indent=2,allow_nan=False)+'\n').encode()
    s=old['prepare_outer.py'].decode()
    for a,b in [('concurrent_halo_runtime_control_v3','concurrent_halo_runtime_control_v4'),
        ('qeq-concurrent-halo12-runtime-v3-20260923','qeq-concurrent-halo12-runtime-v4-20260923'),
        ('/home/ubuntu/qeq-concurrent-halo12-20260923-runtime-v3','/home/ubuntu/qeq-concurrent-halo12-20260923-runtime-v4'),
        ('concurrent-halo12-three-entry-runtime-v3','concurrent-halo12-three-entry-runtime-v4'),
        ('concurrent_halo_compile_v2','concurrent_halo_compile_v3'),('concurrent_halo_native_v2/review-v1','concurrent_halo_native_v3/review-v1')]:s=s.replace(a,b)
    s=once(s,"PARAMS=dict(pcols=4,prows=3)","PARAMS=dict(pcols=4,prows=3)\nFATAL=BASE/'runtime_fatal_fastfail_v1/process_support.py'\nFATAL_SHA="+repr(FATAL_SHA))
    s=once(s,"'provenance/memory.json':'memory.json'","'provenance/initialized-memory.json':'initialized-memory.json','provenance/memory.json':'memory.json'")
    host={n:sha(out[n]) for n in ('contract.py','driver.py','elf_metadata.py','prepare_inputs.py','check_session.py')}
    host['compile_admission.py']=sha((HERE/'compile_admission.py').read_bytes())
    s=assignment(s,'HOST_PINS',host)
    s=replacefn(s,'compile_gate',parts.COMPILE_GATE);s=assignment(s,'VALIDATE',parts.VALIDATE)
    s=once(s,'out=m.sources(admission.RECEIPT_SHA,35952,pins)',"out=m.sources(admission.RECEIPT_SHA,pins['static_memory_end'],pins)\n    raw=FATAL.read_bytes();need(item(raw)['sha256']==FATAL_SHA,'Pinned scoped fatal supervisor')\n    out['process_support.py']=raw")
    s=once(s,"    s=m.once(s,\"result['operation_returncode']==0\",\"result['operation_returncode']==2 and result['operation']['status']=='FAIL_INITIALIZERS'\")\n",'')
    start=s.index("    s=m.assignment(s,'PRIOR_JOB','qeq-concurrent-halo12-runtime-v2-20260923')")
    end=s.index('    for n,raw in out.items():compile(raw,n,\'exec\')',start)
    s=s[:start]+"    out['remote_once.py']=s.encode()\n"+s[end:]
    # Remove only the resolved zero-SDK failure gate; successful new compile is now predecessor.
    start=s.index("FAILED=BASE/");end=s.index('def prepare():',start);s=s[:start]+s[end:]
    s=replacefn(s,'prepare',parts.PREPARE)
    s=once(s,'static_memory_end=35952,candidate_sha256=c.CANDIDATE_SHA',"static_memory_end=read(COMPILED/'memory.json')['max_low_memory_end'],candidate_sha256=c.CANDIDATE_SHA,fatal_supervisor_sha256=FATAL_SHA")
    s=once(s,"if __name__=='__main__':print(json.dumps(prepare(),indent=2))","if __name__=='__main__':\n    ap=argparse.ArgumentParser();ap.add_argument('--compile-receipt-sha256',required=True)\n    print(json.dumps(prepare(ap.parse_args().compile_receipt_sha256),indent=2))")
    out['prepare_outer.py']=s.encode()
    s=old['finalize_outer.py'].decode()
    s=once(s,"('timeout','trace_limit_exceeded'","('simulator_fatal','timeout','trace_limit_exceeded'")
    s=once(s,'original_compile_failure_preserved=True','previous_failed_operations_preserved=True,successful_corrected_compile_required=True')
    out['finalize_outer.py']=s.encode()
    for name,raw in out.items():
        if name.endswith('.py'):compile(raw,name,'exec')
    return old,out
def main():
    old,out=derive()
    if any((HERE/n).exists() for n in out):raise ValueError('Exclusive additive runtime source')
    for n,raw in out.items():
        path=HERE/n;path.parent.mkdir(parents=True,exist_ok=True)
        with path.open('xb') as f:f.write(raw)
    diff=''.join(''.join(difflib.unified_diff(old[n].decode().splitlines(True),raw.decode().splitlines(True),fromfile='preserved-v3/'+n,tofile='v4/'+n)) for n,raw in out.items() if n.endswith(('.py','.json')))
    with (HERE/'changes.diff').open('x') as f:f.write(diff)
    value=dict(status='PASS_DEFERRED_RUNTIME_SOURCE_ONLY',candidate_manifest_sha256=CANDIDATE_SHA,
        fatal_supervisor_sha256=FATAL_SHA,input_archive_unchanged=out['inputs-v1/inputs.npz']==old['inputs-v1/inputs.npz'],
        session_function_unchanged=function(out['driver.py'].decode(),'run_session')==function(old['driver.py'].decode(),'run_session'),
        actual_compile_receipt_required=True,network_connections=0,files={n:dict(bytes=len(raw),sha256=sha(raw)) for n,raw in out.items()})
    with (HERE/'derivation.json').open('x') as f:json.dump(value,f,indent=2)
    print(json.dumps(value,indent=2))
if __name__=='__main__':main()
