"""Fresh one-PE ABI2 descriptor compile; no runtime/SSH during derivation."""
import argparse,ast,contextlib,difflib,hashlib,importlib.util,json,sys
from pathlib import Path
HERE=Path(__file__).resolve().parent;BASE=HERE.parent;ROOT=HERE.parents[2]
PACK=BASE/'packing_tax_falsifier_v1';CANDIDATE=PACK/'candidate-descriptor-v1'
PARENT=BASE/'packing_tax_compile_v1/derive.py';PARENT_SHA='f05be4dff40524a4fca8eb93489e83ae68513d94b6d11b43aaf38eff97efa6d9'
CANDIDATE_SHA='4487047315c012434d74cd558ebb62d7866399005cfc1c29c2f4621a6f8975df'
JOB='qeq-descriptor-packing1pe-compile-v1-20260923';NAMESPACE='/home/ubuntu/qeq-descriptor-packing1pe-20260923-compile-v1'
SCHEMA='descriptor-packing1pe-compile-v1';STATUS='PASS_COMPILED_DESCRIPTOR_PACKING_ONE_PE'
PARAMS=dict(cases=14,capacity=1276,descriptor_capacity=834)
PRIOR=BASE/'packing_tax_runtime_control_v2';PRIOR_JOB='qeq-packing-tax1pe-runtime-v2-20260923'
PRIOR_NAMESPACE='/home/ubuntu/qeq-packing-tax1pe-20260923-runtime-v2'
PRIOR_RECEIPT='71cc2252cfa13a5bb92e3885c7078a10ceb28d912d3b6d27516c18d7bc3afe63'
PRIOR_STATUS='PASS_PACKING_TAX_ONE_PE_READBACK_ONLY'
def need(v,s):
    if not v:raise ValueError(s)
def ident(raw):return dict(bytes=len(raw),sha256=hashlib.sha256(raw).hexdigest())
def read(path):return json.loads(Path(path).read_bytes())
def pin(path,sha):
    raw=Path(path).read_bytes();need(ident(raw)['sha256']==sha,'Pinned '+str(path));return raw
def load(path,name,sha=None):
    if sha:pin(path,sha)
    spec=importlib.util.spec_from_file_location(name,path);m=importlib.util.module_from_spec(spec);sys.modules[name]=m;spec.loader.exec_module(m);return m
@contextlib.contextmanager
def bind(name,module):
    old=sys.modules.get(name);sys.modules[name]=module
    try:yield
    finally:
        if old is None:sys.modules.pop(name,None)
        else:sys.modules[name]=old
def contract():
    cm=read(CANDIDATE/'manifest.json')
    return '''def verify_sources_contract(candidate,initializer=None):
    need(candidate['schema']=='descriptor-dsd-packing-microkernel-source-v1' and candidate['status']=='PASS_FROZEN_SOURCE_ONLY' and candidate['abi_version']==2,'Exact reviewed descriptor ABI2')
    need(candidate['params']=='''+repr(PARAMS)+''' and candidate['geometry']==dict(width=1,height=1),'Exact three parameters')
    need(set(candidate['source_files'])=={'source/kernel.csl','source/layout.csl'} and set(candidate['host_files'])=={'driver.py','contract.py','scalar_contract.py'},'Closed CSL and host source inventories')
    need(candidate['exports']=='''+repr(cm['exports'])+''' and candidate['export_types']=='''+repr(cm['export_types'])+''','Exact u16 descriptor/u32 payload ABI')
    need(candidate['entrypoints']==['begin_case','step_band'] and candidate['SDK_calls']==350 and candidate['SDK_sessions']==1 and candidate['H2D_calls']==798 and candidate['D2H_calls']==2352,'Complete future14case envelope')
    need(candidate['maximum_RHS']==2 and candidate['storage_stride']==2 and candidate['added_PE_payload_bytes']==5112,'Exact fixed descriptor capacity')
    need(candidate['fixture']=='''+repr(cm['fixture'])+''','Exact future input fixture; no input bytes in compiler package')
    need(all(candidate[k] is False for k in ('oracle_remote','native_execution','compile_qualified','full_solver_fit','performance_qualified')),'No source-only native promotion')
'''
def parent():
    pin(CANDIDATE/'manifest.json',CANDIDATE_SHA);m=load(PARENT,'descriptor_compiler_parent',PARENT_SHA)
    for n,v in dict(HERE=HERE,CANDIDATE=CANDIDATE,SOURCE=PACK,JOB=JOB,NAMESPACE=NAMESPACE,SCHEMA=SCHEMA,STATUS=STATUS,
      PRIOR=PRIOR,PRIOR_JOB=PRIOR_JOB,PRIOR_NAMESPACE=PRIOR_NAMESPACE,PRIOR_RECEIPT=PRIOR_RECEIPT,PRIOR_STATUS=PRIOR_STATUS,CONTRACT=contract()).items():setattr(m,n,v)
    return m
def bootstrap_source(explicit=None):
    need(explicit in (None,CANDIDATE_SHA),'One exact promoted candidate');return parent().bootstrap_source(CANDIDATE_SHA)
def outputs(explicit=None):
    need(explicit in (None,CANDIDATE_SHA),'One exact promoted candidate');m=parent();files=m.outputs(CANDIDATE_SHA)
    c=files['control.py'].decode();c=m.once(c,"packing_tax_falsifier_v1/candidate-v1'","packing_tax_falsifier_v1/candidate-descriptor-v1'")
    c=m.once(c,"('tests-v1/result.json','integration-tests-v1/result.json','candidate-source-tests','candidate-input-tests')","('tests-v2/result.json','integration-tests-v1/result.json','candidate-source-tests','candidate-input-tests')")
    files['control.py']=c.encode();r=m.assign(files['remote.py'].decode(),'PARAMS',PARAMS);files['remote.py']=r.encode()
    for n,raw in files.items():compile(raw,n,'exec')
    return files
def predecessor(receipt):
    need(receipt==PRIOR_RECEIPT,'Exact complete scalar predecessor')
    ackmodule=load(PRIOR/'acknowledge_once.py','descriptor_prior_ack','f52f8c65cd8ded8bda2c5d29065ab290cb2ce2ecd3722b2110dda74288088f09')
    proof=ackmodule.verify_local(receipt);need(proof['receipt_sha256']==receipt and proof['operation_returncode']==0
      and proof['operation']['status']==PRIOR_STATUS,'Preserved successful scalar operation')
    op=proof['operation'];need(op['compile_invocations']==0 and op['runtime_sessions_requested']==1,'One scalar SDK session')
    ack=read(PRIOR/'acknowledgement-v1/result.json')
    expected=dict(status='PASS_EXACT_RECEIPT_ACKNOWLEDGED',job=PRIOR_JOB,receipt_sha256=receipt,returncode=0,
      ssh_known_terminated=True,remote_completion_confirmed=True,all_jobs_received=True,exact_received_transition_only=True,
      acknowledged_operation_status=PRIOR_STATUS,acknowledged_operation_returncode=0,acknowledged_runtime_sessions=1,
      shutdown_timer_cancelled=True,final_shutdown_requested=False,final_deadline_uptime=None,live_compiler_linker_container_simulator=[])
    for n,v in expected.items():need(type(ack.get(n)) is type(v) and ack[n]==v,'Exact predecessor ACK '+n)
    q=load(PACK/'descriptor_dsd_candidate_tools_v1/prepare.py','descriptor_scalar_gate');gate=q.scalar_gate()
    need(gate['runtime_receipt_sha256']==receipt,'Complete scalar scientific gate, not partial7case run')
    names=('preparation.json','runtime-v1/intent.json','runtime-v1/result.json','runtime-v1/retrieved/retrieval-manifest.json','acknowledgement-v1/result.json')
    return dict(receipt_sha256=receipt,job=PRIOR_JOB,namespace=PRIOR_NAMESPACE,operation_status=PRIOR_STATUS,operation_returncode=0,
      known_terminated=True,exact_ACK_verified=True,scientific_success_required=True,complete_scalar_cases=14,
      files={n:ident((PRIOR/n).read_bytes()) for n in names})
def qualification_paths():
    cm=read(CANDIDATE/'manifest.json');pin(CANDIDATE/'manifest.json',CANDIDATE_SHA)
    paths={n:HERE/n for n in ('derive.py','test_control.py','test_integration.py','READINESS.md','source-selection.json',
      'lifecycle.py','collector.py','tests-v2/result.json','integration-tests-v1/result.json')}
    paths.update({'candidate-source-tests':PACK/'descriptor_dsd_preview_v1/tests-v2/result.json',
      'candidate-input-tests':PACK/'descriptor_dsd_preview_v1/host_adapter_v1/tests-v2/result.json',
      'candidate-manifest':CANDIDATE/'manifest.json','parent-compiler-deriver':PARENT,
      'complete-scalar-final':BASE/'packing-tax-final-audit-v2/result.json',
      'complete-scalar-ACK':PRIOR/'acknowledgement-v1/result.json'})
    for path,value in cm['qualification'].items():
        need(ident(Path(path).read_bytes())==value,'Frozen reviewed qualification '+path);paths['source-'+path]=Path(path)
    for n,value in cm['host_files'].items():
        need(ident((CANDIDATE/n).read_bytes())==value,'Frozen ABI2 host '+n);paths['host-'+n]=CANDIDATE/n
    return paths
def generate(explicit=CANDIDATE_SHA):
    need(explicit==CANDIDATE_SHA,'Exact promoted source');made=outputs(explicit)
    need(not any((HERE/n).exists() for n in (*made,'source-selection.json','preparation.json','derivation.json')),'Fresh compiler controls')
    for n,raw in made.items():
        with (HERE/n).open('xb') as f:f.write(raw)
    with (HERE/'source-selection.json').open('x') as f:json.dump(dict(candidate_manifest_sha256=explicit),f,indent=2)
    original=load(PARENT,'descriptor_diff_parent',PARENT_SHA).outputs('883656d3a91b9a0f2b40d37cb25135deb69e918a0a18b47fe9d1852ea509183b')
    diff=''.join(''.join(difflib.unified_diff(original[n].decode().splitlines(True),raw.decode().splitlines(True),fromfile='scalar/'+n,tofile='descriptor/'+n)) for n,raw in made.items())
    with (HERE/'changes.diff').open('x') as f:f.write(diff)
    with (HERE/'derivation.json').open('x') as f:json.dump(dict(status='PASS_DESCRIPTOR_COMPILER_SOURCE_ONLY',candidate_manifest_sha256=explicit,
      outputs={n:ident(raw) for n,raw in made.items()},network_connections=0,compiler_calls=0),f,indent=2)
if __name__=='__main__':
    ap=argparse.ArgumentParser();ap.add_argument('--candidate-sha256',required=True);generate(ap.parse_args().candidate_sha256)
