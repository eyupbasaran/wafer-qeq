"""Deferred ABI2 packing runtime; no operation without actual compile PASS+ACK."""
import argparse,ast,difflib,hashlib,importlib.util,json,sys
from pathlib import Path
sys.dont_write_bytecode=True
HERE=Path(__file__).resolve().parent;BASE=HERE.parent
PARENT=BASE/'packing_tax_runtime_v1/prepare.py'
PARENT_SHA='55e24853e6e8e250a82b33f36d02769afb76af3b3ce8062c6cebea6c5ee30b27'
def load(path,name):
    s=importlib.util.spec_from_file_location(name,path);m=importlib.util.module_from_spec(s);sys.modules[name]=m;s.loader.exec_module(m);return m
def need(v,label):
    if not v:raise ValueError(label)
def item(raw):return dict(bytes=len(raw),sha256=hashlib.sha256(raw).hexdigest())
def pin(path,sha):
    raw=Path(path).read_bytes();need(item(raw)['sha256']==sha,'Pinned '+str(path));return raw
pin(PARENT,PARENT_SHA)
old=load(PARENT,'packing_dsd_parent')
read=old.read;write=old.write;bind=old.bind;sha_arg=old.sha_arg;parent=old.parent
OUT=BASE/'packing_tax_dsd_runtime_control_v1'
SOURCE=BASE/'packing_tax_falsifier_v1';CANDIDATE=SOURCE/'candidate-descriptor-v1'
FIXTURE=SOURCE/'descriptor_dsd_preview_v1/host_adapter_v1/inputs-v1'
CANDIDATE_SHA='4487047315c012434d74cd558ebb62d7866399005cfc1c29c2f4621a6f8975df'
FIXTURE_SHA='3241d346724e4ec5093660d53e3ff3289f193c0211a4ad2d115ab6f4287a4ef7'
COMPILE_BASE=BASE/'descriptor_packing_compile_v1';COMPILED=COMPILE_BASE/'attempt-v1/retrieved'
COMPILE_JOB='qeq-descriptor-packing1pe-compile-v1-20260923'
COMPILE_NAMESPACE='/home/ubuntu/qeq-descriptor-packing1pe-20260923-compile-v1'
COMPILE_STATUS='PASS_COMPILED_DESCRIPTOR_PACKING_ONE_PE'
JOB='qeq-descriptor-packing1pe-runtime-v1-20260923'
NAMESPACE='/home/ubuntu/qeq-descriptor-packing1pe-20260923-runtime-v1'
SCHEMA='descriptor-packing1pe-runtime-v1';STATUS='PASS_DESCRIPTOR_PACKING_ONE_PE_READBACK_ONLY'
PARAMS=dict(cases=14,capacity=1276,descriptor_capacity=834)
BOUNDS=dict(runtime_seconds=1800,runner_seconds=1980,outer_seconds=2040,transport_seconds=2280,
    hostlog_limit_bytes=8*1024**2,trace_limit_bytes=16*1024**2,simlog_limit_bytes=1024**2)
RECORDS=old.RECORDS
FATAL=BASE/'runtime_fatal_fastfail_v1/process_support.py'
FATAL_SHA='b40e8af2863fe3e35356f55e98d291e786228312bb3e25ae37739d11c78ac3a7'
AUDITOR=CANDIDATE/'audit_saved.py';AUDITOR_SHA='fb5771f8b9f08520c4caeb13fe2c1f7bd3774dd3560a3ae70d5f49fae9997eed'
ORACLE=SOURCE/'fixture-v1/oracle-local-only.npz'
FIXTURE_FILES=('manifest.json','descriptors.npz','scalar/manifest.json','scalar/inputs.npz')

def host():
    cm=read(CANDIDATE/'manifest.json');pin(CANDIDATE/'manifest.json',CANDIDATE_SHA)
    for n,v in cm['host_files'].items():need(item((CANDIDATE/n).read_bytes())==v,'Frozen ABI2 host '+n)
    load(CANDIDATE/'scalar_contract.py','scalar_contract')
    c=load(CANDIDATE/'contract.py','contract');d=load(CANDIDATE/'driver.py','packing_dsd_driver')
    c.load_fixture(FIXTURE,FIXTURE_SHA);return c,d

def configured_parent():
    for name in ('OUT','CANDIDATE','CANDIDATE_SHA','COMPILE_BASE','COMPILED','COMPILE_JOB','COMPILE_NAMESPACE',
                 'COMPILE_STATUS','JOB','NAMESPACE','SCHEMA','STATUS','PARAMS','BOUNDS','VALIDATE','DRIVER_CHECK'):
        setattr(old,name,globals()[name])
    old.driver_cli=driver_cli;old.driver_contract=driver_contract
    return old

def compile_gate(receipt):
    # Unchanged successful compilation/ACK/package/source/all-ELF replay function.
    return configured_parent().compile_gate(receipt)

VALIDATE=old.VALIDATE.replace('PASS_COMPILED_PACKING_TAX_ONE_PE',COMPILE_STATUS).replace(
    'packing-tax-microkernel-source-v1','descriptor-dsd-packing-microkernel-source-v1').replace(
    "[('driver.py','simulator_driver.py'),('contract.py','contract.py')]",
    "[('driver.py','simulator_driver.py'),('contract.py','contract.py'),('scalar_contract.py','scalar_contract.py')]")
_a="""        and item(files['fixture/inputs.npz'])['sha256']==candidate['fixture']['input_archive_sha256']
        and item(files['fixture/inputs.npz'])==fixture['input_archive'],'Exact input-only archive')"""
_b="""        and item(files['fixture/descriptors.npz'])['sha256']==candidate['fixture']['descriptor_archive_sha256']
        and item(files['fixture/descriptors.npz'])==fixture['descriptor_archive']
        and item(files['fixture/scalar/manifest.json'])['sha256']==candidate['fixture']['scalar_manifest_sha256']
        and item(files['fixture/scalar/inputs.npz'])['sha256']==candidate['fixture']['scalar_input_sha256'], 'Exact input-only descriptor and scalar archives')
    need(candidate['abi_version']==2 and candidate['SDK_calls']==350 and candidate['H2D_calls']==798
        and candidate['D2H_calls']==2352 and candidate['params']==PARAMS,'Exact ABI2 call and parameter census')
    need(item(files['process_support.py'])['sha256']==PINS['fatal_supervisor_sha256'],'Pinned fatal supervisor')"""
need(VALIDATE.count(_a)==1,'Exact ABI2 archive validator anchor');VALIDATE=VALIDATE.replace(_a,_b)
DRIVER_CHECK=old.DRIVER_CHECK
def driver_contract():
    return dict(status='PASS_DESCRIPTOR_PACKING_TAX_SESSION_PROTOCOL_ONLY',completed_calls=350,completed_cases=14,
        sdk_stop_returned=True,fixture_sha256=FIXTURE_SHA,abi=2,
        descriptor_archive_sha256='296ce0a0e68b726540de8db63fa7eb0885a7c8ad143f58fe2c922568f2db515d',
        input_sha256='e6133b4bf9fa2bd1951ca14287c56caced272f910846403a814ba57cbd0d5179',
        complete_expected_word_audit=False,NoC_measured=False,performance_qualified=False)
def driver_cli(receipt):
    return ['--build','{ROOT}/build','--fixture','{ROOT}/fixture','--output','{ROOT}/output','--fixture-manifest-sha256',FIXTURE_SHA]

def sources(receipt,memory_end,pins):
    b=parent();m=configured_parent()
    fn=b.function(PARENT.read_text(),'sources')
    # Restore the already-qualified 1800/1980/2040 scalar-v2 bounds, not broad digit edits.
    for line in (
        '    fn=b.once(fn,"\'time.time()+2100<deadline_epoch\'","\'time.time()+1020<deadline_epoch\'")\n',
        '    fn=b.once(fn,"\'child.wait(timeout=2040)\'","\'child.wait(timeout=840)\'")\n',
        '    fn=b.once(fn,".decode().replace(\'6840\',\'2040\')",".decode().replace(\'6840\',\'840\')")\n',
        '    fn=b.once(fn,"[(\'6600\',\'1800\'),(\'6780\',\'1980\'),(\'6840\',\'2040\')","[(\'6600\',\'600\'),(\'6780\',\'780\'),(\'6840\',\'840\')")\n'):
        fn=b.once(fn,line,'')
    exec(compile(fn,str(PARENT)+'#ABI2-1800-bounds','exec'),m.__dict__)
    made=m.sources(receipt,memory_end,pins)
    s=made['launch_once.py'].decode();s=b.once(s,"old=WORKSPACE/'continuation_research_20260923/row_owned_1d_baseline_v1/packing_tax_compile_v1'",
        "old=WORKSPACE/'continuation_research_20260923/row_owned_1d_baseline_v1/descriptor_packing_compile_v1'")
    made['launch_once.py']=s.encode();made['process_support.py']=pin(FATAL,FATAL_SHA)
    contract=ast.literal_eval(next(n.value for n in ast.parse(s).body if isinstance(n,ast.Assign)
        and any(isinstance(t,ast.Name) and t.id=='TRANSPORT_CONTRACT' for t in n.targets)))
    need(contract['outer_seconds']==2040 and contract['deadline_utc']=='2026-09-23T19:00:00+00:00','Fixed bound/deadline')
    made['remote_once.py']=b.assignment(made['remote_once.py'].decode(),'DETACHED_CONTRACT',contract).encode()
    for n,raw in made.items():compile(raw,n,'exec')
    return made

def package_paths():
    record=read(COMPILED/'retrieval-manifest.json')
    paths={n:COMPILED/n for n in record['files'] if n.startswith('build/')}
    paths['provenance/compile-receipt.json']=COMPILED/'retrieval-manifest.json'
    for target,n in RECORDS.items():
        need(item((COMPILED/n).read_bytes())==record['files'][n],'Exact compile record '+n);paths[target]=COMPILED/n
    for n in ('driver.py','contract.py','scalar_contract.py'):paths['simulator_driver.py' if n=='driver.py' else n]=CANDIDATE/n
    for n in FIXTURE_FILES:paths['fixture/'+n]=FIXTURE/n
    need(not any('oracle' in n or 'audit' in n for n in paths),'No local oracle remote')
    return paths

def prospective(receipt):
    admission=compile_gate(receipt);host();paths=package_paths();files={n:p.read_bytes() for n,p in paths.items()}
    memory=read(COMPILED/'memory.json')
    pins=dict(geometry=[1,1],cases=14,entries=350,static_memory_end=memory['max_low_memory_end'],candidate_sha256=CANDIDATE_SHA,
        fatal_supervisor_sha256=FATAL_SHA,compile_records=RECORDS,nonbuild_files={n:item(v) for n,v in files.items() if not n.startswith('build/')},
        driver_cli=driver_cli(receipt),driver_contract=driver_contract())
    made=sources(receipt,memory['max_low_memory_end'],pins)
    files['process_support.py']=made['process_support.py'];pins['nonbuild_files']['process_support.py']=item(files['process_support.py'])
    made=sources(receipt,memory['max_low_memory_end'],pins);files['remote_once.py']=made['remote_once.py']
    scope=dict(__name__='dsd_prospective',__file__=str(OUT/'remote_once.py'));exec(compile(made['remote_once.py'],scope['__file__'],'exec'),scope)
    proof=scope['validate_provenance'](files)
    return made,paths,files,proof,admission

def qualification_paths():
    b=parent();cm=read(CANDIDATE/'manifest.json')
    qp={n:HERE/n for n in ('prepare.py','finalize.py','test_control.py','PROTOCOL.md','tests-v1/result.json')}
    qp.update({'parent-packing-prepare':PARENT,'parent-detached-generator':old.PARENT,'candidate-manifest':CANDIDATE/'manifest.json',
        'local-raw-auditor':AUDITOR,'local-oracle':ORACLE,'fixture-manifest':FIXTURE/'manifest.json','fatal-helper':FATAL,
        'fatal-tests':FATAL.parent/'tests-v2/result.json','compile-result':COMPILE_BASE/'attempt-v1/result.json',
        'compile-ACK':COMPILE_BASE/'acknowledgement-v1/result.json'})
    for n,h in cm['qualification'].items():
        p=Path(n);need(item(p.read_bytes())==h,'Candidate qualification '+n);qp['candidate-'+n]=p
    for n in b.TEMPLATE_PINS:qp['template-'+n]=b.TEMPLATE/n
    for n in b.DETACHED_PINS:qp['detached-'+n]=b.DETACHED/n
    qp.update({'qualified-detach-adapter':BASE/'disconnect_qualification_2200_v1/adapter.py',
        'qualified-detach-parent':BASE/'disconnect_safe_launch_v1/derive.py','real-disconnect-proof':BASE/'disconnect_qualification_2200_v1/capture-v1/result.json'})
    pin(AUDITOR,AUDITOR_SHA);return qp

def prepare(receipt):
    need(not OUT.exists(),'Fresh DSD controls only');made,paths,files,proof,admission=prospective(receipt)
    qp=qualification_paths()
    for n in ('tests-v1/result.json','fatal-tests'):
        v=read(qp[n]);need(v['passed'] is True and v['known_terminated'] is True and v['returncode']==0 and v['failure'] is None,'Passed tests '+n)
    qualifications={n:dict(path=str(p.resolve()),identity=item(p.read_bytes())) for n,p in qp.items()}
    OUT.mkdir()
    for n,raw in made.items():
        with (OUT/n).open('xb') as f:f.write(raw)
    for n in ('remote_once.py','process_support.py'):paths[n]=OUT/n
    result=dict(status='PASS_LOCAL_DESCRIPTOR_PACKING_RUNTIME_PREPARATION_ONLY',compile_receipt_sha256=receipt,compile_admission=admission,
        outputs={n:item(v) for n,v in made.items()},local_qualification=qualifications,provenance=proof,bounds=BOUNDS,
        package_sources={n:dict(path=str(p.resolve()),identity=item(files[n])) for n,p in paths.items()},
        network_connections=0,runtime_sessions=0,automatic_retry=False,word_audit_pending=True,NoC_measured=False,
        expected_H2D_calls=798,expected_D2H_calls=2352,expected_entrypoints=350)
    write(OUT/'preparation.json',result);return result
if __name__=='__main__':
    ap=argparse.ArgumentParser();ap.add_argument('--compile-receipt-sha256',required=True)
    print(json.dumps(prepare(ap.parse_args().compile_receipt_sha256),indent=2))
