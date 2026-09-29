"""One-PE packing microkernel compiler sources. No SDK or network on generation."""
import argparse,ast,contextlib,difflib,hashlib,importlib.util,json,sys
from pathlib import Path
HERE=Path(__file__).resolve().parent;BASE=HERE.parent;ROOT=HERE.parents[2]
PARENT=BASE/'scalar_sum_40x25_compile_v2'
SOURCE=BASE/'packing_tax_falsifier_v1';CANDIDATE=SOURCE/'candidate-v1'
JOB='qeq-packing-tax1pe-compile-v1-20260923'
NAMESPACE='/home/ubuntu/qeq-packing-tax1pe-20260923-compile-v1'
SCHEMA='packing-tax1pe-compile-v1'
STATUS='PASS_COMPILED_PACKING_TAX_ONE_PE'
PRIOR=BASE/'concurrent_halo_compile_v2'
PRIOR_JOB='qeq-concurrent-halo12-compile-v2-20260923'
PRIOR_NAMESPACE='/home/ubuntu/qeq-concurrent-halo12-20260923-compile-v2'
PRIOR_RECEIPT='2290b3db41813e110f462a6283590eaf52742da17e6479e92ae0d277bd6d1110'
PRIOR_STATUS='FAIL_INITIALIZERS'
PINS={'control.py':'8f38c65623ac3fffa874beb58b0cd9e33bd42f3f214369b5c56790019d41a1ae',
      'remote.py':'00c4f9b780d0f099375ab1599c4f7e42e5befefb45c04c81268607a3796b9570',
      'lifecycle.py':'12496d05026f900508061dd152f41961ee6c5194aad0704eebcc6ea474d4559c',
      'collector.py':'c9228565fd604ceb637b334d8ef03b130d944f57cafc05c941dad14775309d2a'}
OLD_DERIVER=BASE/'scalar_sum_40x25_compile_v1/derive.py'
OLD_DERIVER_SHA='0441fa4ef05a80b30c8d1dff1dbd2fd5e9f37b3263c50e17ec6bf333b0e0102e'

def need(ok,label):
    if not bool(ok):raise ValueError(label)
def ident(raw):return dict(bytes=len(raw),sha256=hashlib.sha256(raw).hexdigest())
def read(path):return json.loads(Path(path).read_bytes())
def pin(path,sha):
    raw=Path(path).read_bytes();need(ident(raw)['sha256']==sha,'Pinned '+str(path));return raw
def load(path,name,digest=None):
    if digest:pin(path,digest)
    spec=importlib.util.spec_from_file_location(name,path);m=importlib.util.module_from_spec(spec)
    sys.modules[name]=m;spec.loader.exec_module(m);return m
@contextlib.contextmanager
def bind(name,module):
    old=sys.modules.get(name);sys.modules[name]=module
    try:yield
    finally:
        if old is None:sys.modules.pop(name,None)
        else:sys.modules[name]=old
def once(text,old,new):need(text.count(old)==1,'Unique anchor '+old[:90]);return text.replace(old,new,1)
def function(text,name):return ast.get_source_segment(text,next(n for n in ast.parse(text).body if isinstance(n,ast.FunctionDef) and n.name==name))
def replace_fn(text,name,source):return once(text,function(text,name),source.rstrip())
def assign(text,name,value):
    nodes=[n for n in ast.parse(text).body if isinstance(n,ast.Assign) and any(isinstance(t,ast.Name) and t.id==name for t in n.targets)]
    need(len(nodes)==1,'One assignment '+name);n=nodes[0];lines=text.splitlines(True)
    return ''.join(lines[:n.lineno-1])+name+'='+repr(value)+'\n'+''.join(lines[n.end_lineno:])
def candidate_sha(explicit=None):
    if explicit is None:explicit=read(HERE/'source-selection.json')['candidate_manifest_sha256']
    need(type(explicit) is str and len(explicit)==64 and all(c in '0123456789abcdef' for c in explicit),'Explicit reviewed candidate SHA')
    pin(CANDIDATE/'manifest.json',explicit);return explicit

CONTRACT='''def verify_sources_contract(candidate,initializer=None):
    need(candidate['schema']=='packing-tax-microkernel-source-v1' and candidate['status']=='PASS_FROZEN_SOURCE_ONLY'
         and candidate['abi_version']==1,'Exact frozen packing microkernel')
    need(candidate['params']==dict(cases=14,capacity=1276) and candidate['geometry']==dict(width=1,height=1),'Exact one-PE geometry/parameters')
    need(set(candidate['source_files'])=={'source/kernel.csl','source/layout.csl'} and set(candidate['host_files'])=={'driver.py','contract.py'},'Closed candidate source/host inventory')
    expected={'run_config':[8],'local_masks':[100],'farther_masks':[104],'rank_prefix':[26],
      'incoming_counts':[25],'outgoing_counts':[26],'row_bits':[240],'rx_bits':[241],
      'tx0':[241],'tx1':[241],'compact_bits':[2552],'valid_bits':[40],'status':[20],'time_words':[30]}
    need(candidate['exports']==expected and candidate['entrypoints']==['begin_case','step_band'],'Exact fourteen-array/two-entry ABI')
    need(candidate['SDK_calls']==350 and candidate['SDK_sessions']==1 and candidate['maximum_RHS']==2 and candidate['storage_stride']==2,'Fixed future runtime envelope, not compiled execution')
    need(all(candidate[k] is False for k in ('oracle_remote','native_execution','compile_qualified','full_solver_fit')),'No source-only outcome promotion')
    need(candidate['fixture']==dict(manifest_sha256='254e0af3a7f6b9b2594fa76acf08972d5fef9d82cf734a786e06b0fede6b9040',
         input_archive_sha256='e6133b4bf9fa2bd1951ca14287c56caced272f910846403a814ba57cbd0d5179'),'Frozen input identities, no inputs in compiler package')
'''
VERIFY='''def verify_sources(root,manifest):
    need(identity(root/'candidate-manifest.json')['sha256']==CANDIDATE_SHA==manifest['candidate_manifest_sha256'],'Exact packing source manifest')
    candidate=json.loads((root/'candidate-manifest.json').read_text());verify_sources_contract(candidate)
    for name,pin in candidate['source_files'].items():need(identity(root/name)==pin and manifest['files'][name]==pin,'Exact source '+name)
    return None
'''
PACKAGE='''def package_paths():
    raw=t.regular_bytes(CANDIDATE/'manifest.json');need(t.sha(raw)==CANDIDATE_SHA,'Exact reviewed candidate')
    cm=json.loads(raw);verify_sources_contract(cm)
    actual={p.relative_to(CANDIDATE).as_posix() for p in (CANDIDATE/'source').rglob('*') if p.is_file()}
    need(actual==set(cm['source_files']),'Closed two-file source tree')
    paths={}
    for name,pin in cm['source_files'].items():
        t.safe_name(name);p=CANDIDATE/name;need(t.item(t.regular_bytes(p))==pin,'Exact source '+name);paths[name]=p
    paths.update({'candidate-manifest.json':CANDIDATE/'manifest.json','remote.py':HERE/'remote.py',
      'process_support.py':SUPPORT_ROOT/'attempt-v1/retrieved/process_support.py','elf_gate.py':SUPPORT_ROOT/'attempt-v1/retrieved/elf_gate.py'})
    for name,pin in {'process_support.py':'944baa8444c9720a812b8f2f4e4d5f02342df889650df2c22db27e3e2071712d',
      'elf_gate.py':'49df3b3eaf1e47b7933bd6ad32165ce3614421e932f6b7c0f27b308e6accfa21'}.items():need(t.sha(t.regular_bytes(paths[name]))==pin,'Pinned helper '+name)
    need(set(paths)=={'source/kernel.csl','source/layout.csl','candidate-manifest.json','remote.py','process_support.py','elf_gate.py'},'No oracle, fixture, driver or scientific matrix in compile package')
    return paths
'''

def bootstrap_source(explicit=None):
    sha=candidate_sha(explicit);b=load(OLD_DERIVER,'packing_frozen_detach',OLD_DERIVER_SHA)
    b.HERE=HERE;b.JOB=JOB;b.NAMESPACE=NAMESPACE;b.STATUS=STATUS;b.CANDIDATE_SHA=sha
    raw,contract=b.bootstrap_source()
    need(contract['outer_seconds']==840 and contract['deadline_utc']=='2026-09-23T19:00:00+00:00','Reviewed600-second compiler/deadline')
    compile(raw,'packing-detached-bootstrap','exec');return raw,contract

def outputs(explicit=None):
    sha=candidate_sha(explicit);made={n:pin(PARENT/n,p).decode() for n,p in PINS.items()}
    for name in ('control.py','remote.py','lifecycle.py'):
        s=made[name].replace('qeq-scalar-sum40x25-compile-v2-20260923',JOB)
        s=s.replace('/home/ubuntu/qeq-scalar-sum40x25-20260923-compile-v2',NAMESPACE)
        s=s.replace('scalar-sum40x25-compile-v2',SCHEMA).replace('PASS_COMPILED_40X25_SCALAR_SUM_MICROBENCHMARK',STATUS)
        s=s.replace('5b26e9ede402833e7be498579cb81a3d38cca5afe7f293da0f47d6dbfdabed59',sha)
        if name in ('control.py','remote.py'):s=replace_fn(s,'verify_sources_contract',CONTRACT)
        made[name]=s
    c=made['control.py']
    c=once(c,"CANDIDATE=ROOT/'continuation_research_20260923/row_owned_1d_baseline_v1/scalar_sum_40x25_v1'",
      "CANDIDATE=ROOT/'continuation_research_20260923/row_owned_1d_baseline_v1/packing_tax_falsifier_v1/candidate-v1'")
    c=once(c,"PRIOR=ROOT/'continuation_research_20260923/row_owned_1d_baseline_v1/exact_gather_runtime_control_v1'",'PRIOR=Path('+repr(str(PRIOR))+')')
    for n,v in (('PRIOR_JOB',PRIOR_JOB),('PRIOR_NAMESPACE',PRIOR_NAMESPACE),('PRIOR_EXPECTED_RECEIPT',PRIOR_RECEIPT)):c=assign(c,n,v)
    c=replace_fn(c,'package_paths',PACKAGE)
    c=once(c,"('tests-v1/result.json','candidate-source-tests','candidate-image-sharing-tests')",
        "('tests-v1/result.json','integration-tests-v1/result.json','candidate-source-tests','candidate-input-tests')")
    c=c.replace('Guarded complete-row 1D source compile control.','Guarded one-PE packing source compile control.')
    c=c.replace('this operation only compiles ABI5.','this operation only compiles the packing microkernel.')
    made['control.py']=c
    r=assign(made['remote.py'],'PARAMS',dict(cases=14,capacity=1276))
    r=assign(r,'DETACHED_CONTRACT',bootstrap_source(sha)[1]);r=replace_fn(r,'verify_sources',VERIFY)
    r=once(r,"'--fabric-dims=47,27'","'--fabric-dims=8,3'")
    r=once(r,'fabric_width=47,offset_x=4,offset_y=1','fabric_width=8,offset_x=4,offset_y=1')
    r=once(r,"1<=memory['stored_compute_images']<=1000","memory['stored_compute_images']==1")
    r=r.replace('Every stored compute image, exact40x25 params,1024-byte reserve; logical coverage pending runtime',
        'One compute image, exact one-PE parameters, all-image1024-byte static reserve; runtime remains unqualified')
    r=r.replace('operator_static_fit_proven=True','microkernel_static_fit_proven=True')
    r=r.replace('One bounded ABI5 full-P2 source compile; no solver runtime.','One bounded one-PE packing compile; no runtime.')
    made['remote.py']=r
    for n,text in made.items():compile(text,n,'exec')
    return {n:text.encode() for n,text in made.items()}

def predecessor(receipt):
    need(receipt==PRIOR_RECEIPT,'Exact actual closed predecessor receipt; no fabricated success')
    pd=load(PRIOR/'derive.py','packing_prior_derive','0fa8f5eae258f63a3c587e961c8ffbbd919a8c1974e04dd1bd46d5690e4a9ba7')
    pc=load(PRIOR/'control.py','packing_prior_control','4160545fd27de7eaeb1550775fa8c65f1091cac66dde06fdb45aa925921bf8d0')
    with bind('derive',pd):files,_=pc.payload()
    intent=read(PRIOR/'attempt-v1/intent.json')['manifest'];result=read(PRIOR/'attempt-v1/result.json')
    need(intent['files']=={n:ident(v) for n,v in files.items()} and intent['remote_namespace']==PRIOR_NAMESPACE,'Exact predecessor source/package')
    need(result['status']=='PASS_COMPLETE_RETRIEVAL' and result['receipt_sha256']==receipt,'Complete preserved predecessor retrieval')
    proof=pc.t.verify_return(PRIOR/'attempt-v1/retrieved',intent,PRIOR_JOB,
        dict(job=PRIOR_JOB,returncode=2,guard_phase='awaiting_results',shutdown_armed=False))
    need(proof['receipt_sha256']==receipt and proof['operation_returncode']==2 and proof['operation']['status']==PRIOR_STATUS,'Original initializer failure retained, not relabelled')
    ack=read(PRIOR/'acknowledgement-v1/result.json')
    expected=dict(status='PASS_EXACT_RECEIPT_ACKNOWLEDGED',job=PRIOR_JOB,receipt_sha256=receipt,returncode=0,
        ssh_known_terminated=True,remote_completion_confirmed=True,all_jobs_received=True,exact_received_transition_only=True,
        acknowledged_operation_status=PRIOR_STATUS,acknowledged_operation_returncode=2,acknowledged_runtime_sessions=0,
        shutdown_timer_cancelled=True,final_shutdown_requested=False,final_deadline_uptime=None,live_compiler_linker_container_simulator=[])
    for name,value in expected.items():need(type(ack.get(name)) is type(value) and ack[name]==value,'Exact predecessor ACK '+name)
    names=('preparation.json','attempt-v1/intent.json','attempt-v1/result.json','attempt-v1/retrieved/retrieval-manifest.json','acknowledgement-v1/result.json')
    return dict(receipt_sha256=receipt,job=PRIOR_JOB,namespace=PRIOR_NAMESPACE,operation_status=PRIOR_STATUS,
        operation_returncode=2,known_terminated=True,exact_ACK_verified=True,scientific_success_required=False,
        files={n:ident((PRIOR/n).read_bytes()) for n in names})

def qualification_paths():
    sha=candidate_sha();cm=read(CANDIDATE/'manifest.json')
    paths={n:HERE/n for n in ('derive.py','test_control.py','test_integration.py','READINESS.md','source-selection.json',
        'lifecycle.py','collector.py','tests-v1/result.json','integration-tests-v1/result.json')}
    paths.update({'candidate-source-tests':SOURCE/'native-tests-v2/result.json','candidate-input-tests':SOURCE/'tests-v1/result.json',
        'candidate-manifest':CANDIDATE/'manifest.json','parent-detach-deriver':OLD_DERIVER,
        'qualified-detach-adapter':BASE/'disconnect_qualification_2200_v1/adapter.py',
        'real-disconnect-test':BASE/'disconnect_qualification_2200_v1/capture-v1/result.json'})
    for name,value in cm['qualification'].items():
        p=SOURCE/name;need(ident(p.read_bytes())==value,'Frozen candidate qualification '+name);paths['source-'+name]=p
    for name,value in cm['host_files'].items():
        p=CANDIDATE/name;need(ident(p.read_bytes())==value,'Frozen local-only host source '+name);paths['host-'+name]=p
    return paths

def generate(explicit):
    sha=candidate_sha(explicit);made=outputs(sha)
    need(not any((HERE/n).exists() for n in (*made,'derivation.json','source-selection.json','preparation.json')),'Fresh compiler sources only')
    for n,raw in made.items():
        with (HERE/n).open('xb') as f:f.write(raw)
    with (HERE/'source-selection.json').open('x') as f:json.dump(dict(candidate_manifest_sha256=sha),f,indent=2)
    diff=''.join(''.join(difflib.unified_diff((PARENT/n).read_text().splitlines(True),raw.decode().splitlines(True),fromfile='scalar-parent/'+n,tofile='packing/'+n)) for n,raw in made.items())
    with (HERE/'changes.diff').open('x') as f:f.write(diff)
    with (HERE/'derivation.json').open('x') as f:json.dump(dict(status='PASS_COMPILER_SOURCE_GENERATION_ONLY',candidate_manifest_sha256=sha,
        outputs={n:ident(raw) for n,raw in made.items()},compiler_calls=0,network_connections=0),f,indent=2)

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--candidate-sha256',required=True);a=p.parse_args();generate(a.candidate_sha256)
