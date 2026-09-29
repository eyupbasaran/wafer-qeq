"""Local-only ABI32 compile custody join. Never executes SSH/SDK or loads q*."""
import hashlib,importlib.util,json,sys,types
from pathlib import Path
H=Path(__file__).resolve().parent;R=H.parent
PINS=dict(manifest='844c131129c9c3aa19f7a752ecb8a4b2aca15fda7e3e06277d7deb3b5fd01344',
 receipt='d68c7c65f5d5f1e31e24bbca791c8c652a353ca674e09f6059417dc1f12f40a7',
 ack='dd76f323fd44dcbe08ee4d41b4cde608c7653d835ca72c704c256a713a130366',
 static='12247efc99df90c924441ba4116ebdf656d1918a7e4477424e51dc1198d04b30',
 source='36744a15b09c548b0b6870e3c3d65b75404d12030b6f2ae2b805d9ac5b759d50',
 static_producer='9393b52e32b9ccca30ff928dad0927204ef6e955bdc184d9459ff11ca509e659',
 contract='aeb8872f40a1ed5cdff11594469aaba6dfa11c753e6473f615a8fe27317ff50b')
def need(ok,message):
    if not ok:raise ValueError(message)
def ident(data):return dict(bytes=len(data),sha256=hashlib.sha256(data).hexdigest())
def raw(path):
    p=Path(path);need(p.is_file() and not p.is_symlink(),'Regular evidence '+str(p))
    b=p.stat();d=p.read_bytes();a=p.stat();need((b.st_size,b.st_mtime_ns)==(a.st_size,a.st_mtime_ns),'Stable evidence');return d
def inventory(path):
    out={}
    for p in path.rglob('*'):
        need(not p.is_symlink(),'No tree links')
        if p.is_file():out[p.relative_to(path).as_posix()]=ident(raw(p))
    return out
def load(path,name,pin=None):
    if pin:need(ident(raw(path))['sha256']==pin,'Pinned producer '+name)
    s=importlib.util.spec_from_file_location(name,path);m=importlib.util.module_from_spec(s);s.loader.exec_module(m);return m
def save(p,obj):
    with p.open('x',encoding='utf8') as f:json.dump(obj,f,indent=2,allow_nan=False)

def assemble(output):
    need(not output.exists(),'Fresh admission output')
    compile_root=H/'compile-v1';returned=compile_root/'retrieval-v1/retrieved'
    wrapper=load(H/'compile_once.py','ordinary_compile_wrapper');adapter=wrapper.derive();control=adapter.load_control()
    ack_module=types.ModuleType('ordinary_ack_verifier')
    exec(compile(adapter.pinned('acknowledge.py'),'pinned-compile-ack-verifier','exec'),ack_module.__dict__)
    prepared=control.prepared(compile_root);verified,retrieval=ack_module.verify(compile_root)
    need(prepared==verified,'Current compile preparation and retrieval join');manifest=prepared['manifest']
    blobs={};origins={}
    def record(name,path,pin=None):
        data=raw(path)
        if pin:need(ident(data)['sha256']==pin,'Pinned '+name)
        need(name not in blobs and '/' not in name and '\\' not in name,'Unique direct evidence name')
        blobs[name]=data;origins[name]=path;return json.loads(data)
    receipt=record('compile-receipt.json',returned/'retrieval-manifest.json',PINS['receipt'])
    need(receipt['job']==manifest['job']=='qeq-cho105-ordinary-abi32-compile-v1-20260930','Actual ordinary compile job')
    need(manifest['namespace']=='/home/ubuntu/qeq-cho105-ordinary-abi32-20260930-compile-v1' and
         type(manifest['accumulation_policy']) is int and manifest['accumulation_policy']==2,'Exact ordinary namespace')
    need(receipt['returncode']==retrieval['operation_returncode']==0 and retrieval['receipt_sha256']==PINS['receipt'],'Successful receipt')
    need(inventory(returned)=={**receipt['files'],'retrieval-manifest.json':ident(blobs['compile-receipt.json'])},'Closed returned tree')
    ad=compile_root/'acknowledgement-v1';ack=record('compile-ack.json',ad/'result.json',PINS['ack'])
    need(ack==json.loads(raw(ad/'stdout.txt')),'Exact captured ACK')
    transport=record('ack-transport.json',ad/'transport-result.json')
    need(transport['returncode']==0 and transport['ssh_known_terminated'] is True and transport['ssh_processes_requested']==1 and transport['automatic_retry'] is False,'One terminal ACK transport')
    need(ack==dict(status='PASS_EXACT_RECEIPT_ACKNOWLEDGED',job=manifest['job'],receipt_sha256=PINS['receipt'],
        shutdown_requested=False,deadline_uptime=None,all_jobs_received=True,remote_evidence_modified=False),'Received transition; unarmed')
    code=('import signal\nsignal.alarm(110)\nmanifest='+repr(manifest)+'\nreceipt_sha='+repr(PINS['receipt'])+'\n'+ack_module.REMOTE).encode()
    need(raw(ad/'remote-source.py')==code,'Exact bounded actual ACK source')
    intent=record('ack-intent.json',ad/'intent.json')
    need(intent==dict(command=control.ssh('13.49.240.46'),source=ident(code),timeout_seconds=120,
        automatic_retry=False,ssh_processes_requested=1),'ACK intent bound to pinned target/source')
    static=record('static-audit.json',H/'static-audit-v1/result.json',PINS['static'])
    source=record('source-review.json',H/'source-review-v1/result.json',PINS['source'])
    need(ident(raw(H/'audit_static.py'))['sha256']==static['script_sha256']==PINS['static_producer'],'Actual static producer')
    need(static['schema']=='cho105-ordinary-static-audit-v1' and static['status']=='PASS_LOCAL_CHO105_ORDINARY_ALL35_INITIALIZED_ELF_STATIC_AUDIT' and
        type(static['abi']) is int and static['abi']==32 and type(static['accumulation_policy']) is int and static['accumulation_policy']==2 and
        static['compiler_params']==manifest['params'] and static['source_review_sha256']==PINS['source'] and static['source_manifest_sha256']==PINS['manifest'],'Exact ABI32 static proof')
    need(static['stored_compute_images']==35 and static['stored_auxiliary_images']==14 and static['initialized_matrix_objects']==315 and
        static['matrix_bytes_checked']==67410 and static['all_initializers_verified'] is True and static['all_transpose_plans_verified'] is True and
        static['arith_status_objects']==35 and static['arith_status_bytes_per_image']==32 and static['all_arith_status_initializers_zero'] is True,'Every matrix/census image initialized')
    scope='authenticated-source-replay-not-direct-ELF-plan-proof'
    need(static['transpose_plan_proof_scope']==scope and all(static[k] is False for k in
        ('runtime_admitted','runtime_placement_verified','dynamic_stack_safety_proven','compiled_scalar_arithmetic_qualified')),'Preserve static proof limits')
    need(source['schema']=='cho105-ordinary-source-review-v1' and source['status']=='PASS_SAME_AUTHOR_EXACT_EXTENSION_REVIEW' and
        source['abi']==32 and source['accumulation_policy']==2 and source['candidate_manifest_sha256']==PINS['manifest'] and source['source_only'] is True and
        source['runtime_admission'] is False and all(v is True for v in source['checks'].values()),'Same-author extension proof, not new independent review')
    candidate_raw=raw(returned/'candidate-manifest.json');candidate=json.loads(candidate_raw)
    need(ident(candidate_raw)['sha256']==manifest['candidate_manifest_sha256']==PINS['manifest'],'Exact candidate')
    build,sources=inventory(returned/'build'),inventory(returned/'source')
    need(build==static['build_inventory'] and sources==static['source_inventory']==candidate['sources']==source['source_inventory'],'Closed actual source/build proofs')
    need(len(sources)==44 and candidate['abi']==32 and candidate['policy_id']==2 and candidate['compiler_params']==manifest['params'],'Ordinary compiled image')
    need(json.loads(raw(returned/'compiled-inventory.json'))=={'build/'+n:v for n,v in build.items()} and json.loads(raw(returned/'package-manifest.json'))==manifest,'Complete compiled/package inventory')
    operation=record('compile-operation.json',returned/'operation.json')
    need(operation==retrieval['operation'] and operation['status']=='PASS_COMPILED_OPERATOR_STATIC_MEMORY_ONLY' and operation['compile_invocations']==1 and
        operation['runtime_sessions_requested']==0 and operation['automatic_retry'] is False and operation['cleanup'] is False,'One compile, zero runtime')
    need(operation['static_memory_end']==static['max_low_memory_end']==43184 and operation['max_low_load_end']==static['max_low_load_end']==43184 and
        static['static_reserve_bytes']==1024,'Actual unchanged memory reserve')
    process=record('compile-process.json',returned/'logs/compile.status.json')
    need(process['status']=='PASS_COMMAND' and process['returncode']==0 and process['known_terminated'] is True and
        all(process[k] is False for k in ('timeout','trace_limit_exceeded','simlog_limit_exceeded','hostlog_limit_exceeded')) and
        all(process[k] is None for k in ('monitor_error','termination','spawn_error')) and process['descendants_after_leader_exit']==[],'Known compiler termination')
    contract=load(H/'portable-v1/contract.py','ordinary_admission_contract',PINS['contract'])
    result=dict(schema='cho105-sdk-ordinary-compile-admission-v1',status='PASS_ACTUAL_COMPILE_ADMISSION',arm='sdk',abi=32,
        accumulation_policy=2,compiler_params=contract.params(2),source_manifest_sha256=PINS['manifest'],input_archive_sha256=contract.INPUT_SHA,matrix_archive_sha256=contract.MATRIX_SHA,
        stored_compute_images=35,stored_auxiliary_images=14,initialized_matrix_objects=315,arith_status_objects=35,arith_status_bytes_per_image=32,all_arith_status_initializers_zero=True,
        all_initializers_verified=True,all_transpose_plans_verified=True,transpose_plan_proof_scope=scope,full_runtime_matrix_persistence_verified=False,compile_ack_verified=True,
        compile_receipt_sha256=PINS['receipt'],compile_ack_sha256=PINS['ack'],static_audit_sha256=PINS['static'],source_review_sha256=PINS['source'],
        compile_job=manifest['job'],compile_namespace=manifest['namespace'],max_low_memory_end=43184,max_low_load_end=43184,build_inventory=build,source_inventory=sources,
        evidence_files={n:ident(v) for n,v in blobs.items()},assembler=ident(raw(__file__)),runtime_sessions_requested=0,runtime_placement_verified=False,
        compiled_scalar_arithmetic_qualified=False,dynamic_stack_safety_proven=False,numerical_acceptance=False,performance_claimed=False,
        source_review_scope='same-author-exact-extension-of-preserved-independently-reviewed-ABI30-parent')
    for key,name in [('input_archive_sha256','inputs.npz'),('matrix_archive_sha256','matrix-arrays.npz')]:
        need(ident(raw(H/'candidate-v1'/name))==candidate['artifacts'][name] and result[key]==candidate['artifacts'][name]['sha256'],'Exact immutable method input')
    contract.check_admission(result,2)
    for name,path in origins.items():need(raw(path)==blobs[name],'Stable originals at publication')
    output.mkdir()
    for name,data in blobs.items():
        with (output/name).open('xb') as f:f.write(data)
    save(output/'admission.json',result)
    fixture=output/'fixture';fixture.mkdir()
    for name in ('manifest.json','inputs.npz','matrix-arrays.npz'):
        with (fixture/name).open('xb') as f:f.write(raw(H/'candidate-v1'/name))
    return dict(status=result['status'],admission=ident(raw(output/'admission.json')),numerical_acceptance=False)

if __name__=='__main__':
    from unittest.mock import patch
    with patch('subprocess.Popen',side_effect=AssertionError('NO PROCESS')),patch('socket.socket',side_effect=AssertionError('NO NETWORK')):
        print(json.dumps(assemble(H/'admission-v1'),indent=2))
