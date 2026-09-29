"""Prepare/dispatch/observe/retrieve a fresh one-session two-H runtime.

Only prepare and local tests may be called by the adapter author. Root owns SSH.
Every launch is explicit; failures never launch another operation automatically.
"""
import argparse
import base64
import hashlib
import importlib.util
import io
import json
from pathlib import Path
import re
import sys
import tarfile
import time

HERE=Path(__file__).resolve().parent
WINDOW=HERE.parents[2]
WORKSPACE=WINDOW.parent
COMPILE_TOOLS=WINDOW/'experiment_control_v1'
TRUSTED_COMPILE_CONTROLLERS={
    'experiment_control_v1':dict(bytes=12420,sha256='01ef65f544101119c9c877e20f67000a0c50d8bec3768b9c92de920ba5300dfa'),
    'experiment_control_v2':dict(bytes=12421,sha256='0e6f1dc2579953200d6d3786215b8f554e5670d703af260aa22c0fb347fcb6c0')}
OLD=WORKSPACE/'continuation_research_20260923/row_owned_1d_baseline_v1/packing_tax_dsd_runtime_control_v1'
DEADLINE=1790449200
BOOT='f8e6ec29-0289-483e-b26e-de0fb325fd54'
def bounds(runtime_seconds):
    if type(runtime_seconds) is not int or runtime_seconds != 5400:
        raise ValueError('Frozen same-arm 5400 second runtime limit required')
    return dict(runtime_seconds=runtime_seconds,runner_seconds=runtime_seconds+180,
                outer_seconds=runtime_seconds+240,publication_margin_seconds=180,
                trace_limit_bytes=16777216,hostlog_limit_bytes=16777216,simlog_limit_bytes=1048576)


def load(path,name):
    spec=importlib.util.spec_from_file_location(name,path)
    value=importlib.util.module_from_spec(spec);sys.modules[name]=value
    spec.loader.exec_module(value);return value


c=load(COMPILE_TOOLS/'control.py','matched_compile_control_for_runtime')
p=load(HERE/'provenance.py','matched_runtime_provenance')


def compiler_version(identity):
    matches=[name for name,pin in TRUSTED_COMPILE_CONTROLLERS.items() if pin==identity]
    c.need(len(matches)==1,'Only exact trusted v1/v2 compiler controllers')
    return matches[0]


def compile_verifier(compile_control):
    prepared=json.loads(c.regular(Path(compile_control)/'preparation.json'))
    name=compiler_version(prepared['controller']);folder=WINDOW/name
    raw=c.regular(folder/'control.py')
    c.need(c.ident(raw)==TRUSTED_COMPILE_CONTROLLERS[name],'Pinned admitted compiler controller')
    controller=load(folder/'control.py','matched_admitting_'+name)
    sys.modules['control']=controller
    acknowledgement=load(folder/'acknowledge.py','matched_admitting_ack_'+name)
    return acknowledgement,dict(name=name,**TRUSTED_COMPILE_CONTROLLERS[name])


def replace_once(source,old,new):
    c.need(source.count(old)==1,'Exact reviewed bootstrap anchor '+old[:80])
    return source.replace(old,new,1)


def bootstrap_source():
    source=c.regular(COMPILE_TOOLS/'bootstrap.py').decode()
    source=replace_once(source,"time.time()+1080<manifest['deadline_epoch']",
                        "time.time()+manifest['bounds']['outer_seconds']+manifest['bounds']['publication_margin_seconds']<manifest['deadline_epoch']")
    source=replace_once(source,"root/'remote_compile.py'","root/'remote_runtime.py'")
    source=replace_once(source,'child.wait(timeout=840)',"child.wait(timeout=manifest['bounds']['outer_seconds'])")
    source=replace_once(source,"role='compile-supervisor'","role='runtime-supervisor'")
    source=replace_once(source,"operation['compile_invocations'] in (0,1) and operation['runtime_sessions_requested']==0",
                        "operation['compile_invocations']==0 and operation['runtime_sessions_requested'] in (0,1)")
    source=replace_once(source,"if operation['compile_invocations']:","if operation['runtime_sessions_requested']:")
    source=source.replace('logs/compile.owner.json','logs/runtime.owner.json').replace('logs/compile.status.json','logs/runtime.status.json')
    anchor="need(all(v['phase']=='received' for v in state['jobs'].values()),'No outstanding managed job')"
    extra=anchor+"\n"+"""prior=state['jobs'].get(manifest['compile_job'],{})
need(prior.get('phase')=='received' and prior.get('receipt_sha256')==manifest['compile_receipt_sha256'],'Exact acknowledged compile job')
old=Path(manifest['compile_namespace'])
need(old.parent==Path('/home/ubuntu') and old.is_dir() and not old.is_symlink() and old.stat().st_uid==1000,'Preserved compile namespace')
need(sha(old/'retrieval-manifest.json')==manifest['compile_receipt_sha256'],'Preserved compile receipt')"""
    source=replace_once(source,anchor,extra)
    compile(source,'runtime-bootstrap','exec')
    return source


def prepare(arm,compile_control,admission,harness,fixture,output,ip,version,runtime_seconds):
    c.need(arm in ('dense','sparse') and re.fullmatch(r'v[1-9][0-9]*',version),'Fixed arm and fresh version')
    compile_control=Path(compile_control);admission=Path(admission);harness=Path(harness);fixture=Path(fixture);output=Path(output)
    selected_bounds=bounds(runtime_seconds)
    freeze=json.loads(c.regular(harness/'FREEZE.json'))
    c.need(freeze==p.HARNESS_PINS,'Exact reviewed v2 harness freeze')
    for name,pin in freeze.items():c.need(c.ident(c.regular(harness/name))==pin,'Frozen v2 portable harness '+name)
    # Reuse the root's exact local receipt verification without performing ACK.
    ack_module,compile_controller=compile_verifier(compile_control)
    prepared,returned=ack_module.verify(compile_control)
    cm=prepared['manifest'];target=compile_control/'retrieval-v1/retrieved'
    c.need(cm['arm']==arm and returned['operation_returncode']==0 and
           returned['operation']['status']=='PASS_COMPILED_OPERATOR_STATIC_MEMORY_ONLY','Successful compile of this arm')
    a_raw=c.regular(admission);a=json.loads(a_raw)
    c.need(a['arm']==arm and a['compile_receipt_sha256']==returned['receipt_sha256'],'Actual initializer admission joins compile')
    ackpath=compile_control/'acknowledgement-v1/result.json'
    ack_raw=c.regular(ackpath);ack=json.loads(ack_raw)
    c.need(ack['status']=='PASS_EXACT_RECEIPT_ACKNOWLEDGED' and ack['receipt_sha256']==returned['receipt_sha256'] and
           ack['all_jobs_received'] is True and ack['shutdown_requested'] is False and ack['deadline_uptime'] is None,'Exact compile ACK')
    receipt_raw=c.regular(target/'retrieval-manifest.json');receipt=json.loads(receipt_raw)
    files={n:c.regular(target/n) for n in receipt['files'] if n.startswith('build/')}
    aliases={'provenance/compile-receipt.json':target/'retrieval-manifest.json',
             'provenance/compile-operation.json':target/'operation.json',
             'provenance/compile-status.json':target/'logs/compile.status.json',
             'provenance/compile-memory.json':target/'memory.json',
             'provenance/compile-load-headroom.json':target/'load-headroom.json',
             'provenance/compiled-inventory.json':target/'compiled-inventory.json',
             'provenance/compile-ack.json':ackpath,'candidate-manifest.json':target/'candidate-manifest.json',
             'elf_gate.py':target/'elf_gate.py','process_support.py':OLD/'process_support.py',
             'driver.py':harness/'driver.py','contract.py':harness/'contract.py','harness-freeze.json':harness/'FREEZE.json',
             'fixture/manifest.json':fixture/'manifest.json',
             'fixture/inputs.npz':fixture/'inputs.npz',
             'fixture/initialization.npz':fixture/'initialization.npz',
             'remote_runtime.py':HERE/'remote_runtime.py','provenance.py':HERE/'provenance.py'}
    files.update({n:c.regular(path) for n,path in aliases.items()});files['admission.json']=a_raw
    evidence={}
    for i,(name,pin) in enumerate(sorted(a['evidence_files'].items())):
        raw=c.regular(Path(name));c.need(c.ident(raw)==pin,'Independent admission evidence '+name)
        alias='provenance/evidence-%03d.dat'%i
        evidence[name]=dict(packaged_path=alias,identity=pin);files[alias]=raw
    files['provenance/evidence-index.json']=json.dumps(evidence,sort_keys=True,indent=2).encode()
    proof_matches=[row for row in evidence.values() if row['identity']['sha256']==a['initializer_replay_result_sha256']]
    c.need(len(proof_matches)==1,'One exact initializer replay proof')
    proof=json.loads(files[proof_matches[0]['packaged_path']])
    namespace=f'/home/ubuntu/qeq-operator3000-20260926-{arm}-runtime-{version}'
    job=f'qeq-operator3000-{arm}-runtime-{version}-20260926'
    manifest=dict(schema='matched-operator3000-runtime-v1',kind='runtime',arm=arm,params=dict(pcols=40,prows=25),
                  namespace=namespace,job=job,boot_id=BOOT,instance_id='i-05427334d0e0bf830',
                  deadline_epoch=DEADLINE,guard_sha256=c.GUARD_SHA,bounds=selected_bounds,
                  compile_invocations=0,runtime_sessions=1,start_entrypoints_max=1,H_applications_max=2,input_H2D_max=2,
                  automatic_retry=False,compile_job=cm['job'],compile_namespace=cm['namespace'],
                  compile_receipt_sha256=returned['receipt_sha256'],initializer_replay_status=proof['status'],
                  files={n:c.ident(raw) for n,raw in files.items()})
    # Validate using fresh local payload before it is frozen or a connection exists.
    output.mkdir(parents=True,exist_ok=False);payload=output/'payload';payload.mkdir()
    for name,raw in files.items():
        c.safe(name);path=payload/name;path.parent.mkdir(parents=True,exist_ok=True);c.save_bytes(path,raw)
    provenance=p.validate(payload,manifest)
    files['package-manifest.json']=json.dumps(manifest,indent=2,allow_nan=False).encode()
    packed=c.package(files)
    c.need(len(packed)<=192*1048576 and sum(map(len,files.values()))<=256*1048576 and len(files)<=4096,'Bounded runtime package')
    source=bootstrap_source()
    code='manifest='+repr(manifest)+'\npackage_sha='+repr(c.ident(packed)['sha256'])+'\npackage64='+repr(base64.b64encode(packed).decode())+'\n'+source
    compile(code,'frozen-runtime-bootstrap','exec')
    c.save_bytes(output/'package.tar.gz',packed);c.save_bytes(output/'bootstrap.py',code.encode())
    c.save(output/'preparation.json',dict(manifest=manifest,package=c.ident(packed),bootstrap=c.ident(code.encode()),command=c.ssh(ip),
           provenance=provenance,adapter=c.ident(c.regular(Path(__file__))),base_controller=c.ident(c.regular(COMPILE_TOOLS/'control.py')),
           admitting_compile_controller=compile_controller,
           admission_path=str(admission.resolve()),network_connections=0))
    return dict(status='PASS_LOCAL_RUNTIME_PREPARATION_ONLY',namespace=namespace,package_bytes=len(packed),files=len(files),provenance=provenance)


def prepared(output):
    value=json.loads(c.regular(output/'preparation.json'))
    c.need(value['adapter']==c.ident(c.regular(Path(__file__))) and
           value['base_controller']==c.ident(c.regular(COMPILE_TOOLS/'control.py')),'Frozen local runtime controllers')
    c.need(value['command']==c.ssh('13.49.240.46'),'Pinned current host command')
    c.need(c.ident(c.regular(output/'package.tar.gz'))==value['package'] and c.ident(c.regular(output/'bootstrap.py'))==value['bootstrap'],'Frozen runtime package/bootstrap')
    m=value['manifest']
    c.need(m['boot_id']==BOOT and m['deadline_epoch']==DEADLINE and m['bounds']==bounds(m['bounds']['runtime_seconds']) and m['kind']=='runtime','Current bounded runtime window')
    return value


def launch(output):
    value=prepared(output)
    b=value['manifest']['bounds']
    c.need(time.time()+b['outer_seconds']+b['publication_margin_seconds']<DEADLINE,'Whole prospective bound fits deadline')
    capture,raw=c.run_once(output,'launch-v1',value['command'],c.regular(output/'bootstrap.py').decode(),180)
    lines=raw.decode().splitlines();c.need(len(lines)==1 and lines[0].startswith('DETACHED '),'One detached acknowledgement')
    result=json.loads(lines[0][9:]);m=value['manifest']
    c.need(result['job']==m['job'] and result['namespace']==m['namespace'] and result['boot_id']==BOOT and result['operation_complete'] is False,'Detached process join')
    c.need(type(result['pid']) is int and result['pid']>1,'Actual detached PID')
    c.save(capture/'result.json',result);return result


def collector_source(m,progress):
    collector=c.collector()
    raw_manifest=json.dumps(m,indent=2,allow_nan=False).encode()
    code=collector.query(m['job'],m['namespace'],c.ident(raw_manifest)['sha256'],c.GUARD_SHA,0,progress)
    code="from pathlib import Path\nassert Path('/proc/sys/kernel/random/boot_id').read_text().strip()=="+repr(BOOT)+"\n"+code
    if progress:
        code=replace_once(code,"'.transport/bootstrap-owner.json','operation.json','logs/compile.status.json','.transport/bootstrap-failure.json'",
                          "'.transport/bootstrap-owner.json','.transport/supervisor-owner.json','operation.json','logs/runtime.owner.json','logs/runtime.status.json','.transport/bootstrap-failure.json'")
        code=replace_once(code,"receipt_present=(root/'retrieval-manifest.json').is_file(),guard=guard()",
            "live_handles={k:live(v) for k,v in records.items() if k.endswith('owner.json')},receipt_present=(root/'retrieval-manifest.json').is_file(),guard=guard()")
    compile(code,'read-only-runtime-collector','exec')
    return code


def collect(output,progress):
    value=prepared(output);m=value['manifest'];collector=c.collector()
    raw_manifest=json.dumps(m,indent=2,allow_nan=False).encode()
    code=collector_source(m,progress)
    name=c.next_capture(output,'progress-v') if progress else 'retrieval-v1'
    capture,stdout=c.run_once(output,name,value['command'],code,240)
    if progress:
        result=json.loads(stdout);c.save(capture/'result.json',result)
        return {k:v for k,v in result.items() if k!='guard'}
    frame,done=collector.parse(stdout);archive=base64.b64decode(frame['base64'],validate=True)
    c.need(c.ident(archive)=={k:frame[k] for k in ('bytes','sha256')},'Exact returned archive')
    c.save_bytes(capture/'evidence.tar.gz',archive)
    with tarfile.open(fileobj=io.BytesIO(archive),mode='r:gz') as tar:
        members=tar.getmembers()
        c.need(len(members)<=4097 and len({e.name for e in members})==len(members) and sum(e.size for e in members)<=516*1048576,'Bounded unique evidence')
        for member in members:c.safe(member.name);c.need(member.isfile(),'Regular evidence')
        names={e.name:e for e in members};c.need('retrieval-manifest.json' in names,'Returned receipt')
        receipt_raw=tar.extractfile(names['retrieval-manifest.json']).read();receipt=json.loads(receipt_raw)
        c.need(set(names)==set(receipt['files'])|{'retrieval-manifest.json'},'Closed evidence inventory')
        c.need(receipt['job']==m['job']==done['job'] and receipt['returncode']==done['returncode'],'Exact operation receipt')
        target=capture/'retrieved';target.mkdir()
        for member in members:
            raw=tar.extractfile(member).read()
            if member.name!='retrieval-manifest.json':c.need(c.ident(raw)==receipt['files'][member.name],'Exact receipt file '+member.name)
            path=target/member.name;path.parent.mkdir(parents=True,exist_ok=True);c.save_bytes(path,raw)
    c.need(c.regular(target/'package-manifest.json')==raw_manifest,'Preserved package manifest')
    for name,pin in m['files'].items():c.need(c.ident(c.regular(target/name))==pin,'Original runtime input preserved '+name)
    operation=json.loads(c.regular(target/'operation.json'))
    c.need(operation['compile_invocations']==0 and type(operation['runtime_sessions_requested']) is int and operation['runtime_sessions_requested'] in (0,1),'Runtime-only process census')
    if operation['runtime_sessions_requested']:
        status=json.loads(c.regular(target/'logs/runtime.status.json'))
        c.need(status['known_terminated'] is True,'Owned runtime terminal')
    if receipt['returncode']==0:
        c.need(operation['status']=='PASS_MATCHED3000_TWO_H_READBACK_ONLY' and operation['runtime_sessions_requested']==1 and
               status['status']=='PASS_COMMAND' and status['returncode']==0 and status['simulator_fatal'] is None,'Normal runtime completion')
        runtime=load(HERE/'remote_runtime.py','runtime_session_check')
        runtime.verify_session(json.loads(c.regular(target/'output/result.json')),m['arm'])
    else:c.need(receipt['returncode']==2 and operation['status'].startswith('FAIL_'),'Explicit failure preserved')
    result=dict(status='PASS_COMPLETE_RUNTIME_RETRIEVAL',job=m['job'],receipt_sha256=c.ident(receipt_raw)['sha256'],
                operation_returncode=receipt['returncode'],operation=operation,file_count=len(receipt['files']),
                numerical_clock_audit_required=True,native_correctness_proven=False,performance_claimed=False)
    c.save(capture/'result.json',result);return result


def acknowledgement_source(m,receipt_sha):
    sys.modules['control']=c;ack=load(COMPILE_TOOLS/'acknowledge.py','runtime_ack_template')
    code=ack.REMOTE
    code=replace_once(code,"operation['runtime_sessions_requested']==0 and operation['compile_invocations'] in (0,1)",
                      "operation['compile_invocations']==0 and operation['runtime_sessions_requested'] in (0,1)")
    code=replace_once(code,"if operation['compile_invocations']:","if operation['runtime_sessions_requested']:")
    code=replace_once(code,'logs/compile.status.json','logs/runtime.status.json')
    code='manifest='+repr(m)+'\nreceipt_sha='+repr(receipt_sha)+'\n'+code
    compile(code,'runtime-acknowledgement','exec')
    return code


def acknowledge(output,verify_only=False):
    value=prepared(output);m=value['manifest'];target=output/'retrieval-v1/retrieved'
    result=json.loads(c.regular(output/'retrieval-v1/result.json'))
    receipt_raw=c.regular(target/'retrieval-manifest.json');receipt=json.loads(receipt_raw)
    c.need(result['status']=='PASS_COMPLETE_RUNTIME_RETRIEVAL' and result['job']==m['job']==receipt['job'] and
           result['receipt_sha256']==c.ident(receipt_raw)['sha256'],'Exact complete runtime retrieval')
    for name,pin in receipt['files'].items():c.safe(name);c.need(c.ident(c.regular(target/name))==pin,'Every preserved local file')
    for name,pin in m['files'].items():c.need(c.ident(c.regular(target/name))==pin,'Original runtime input preserved before ACK '+name)
    operation=json.loads(c.regular(target/'operation.json'))
    c.need(operation==result['operation'] and receipt['returncode']==result['operation_returncode'],'Operation outcome preserved')
    if verify_only:return dict(status='PASS_LOCAL_RUNTIME_ACK_REVIEW_ONLY',receipt_sha256=result['receipt_sha256'])
    code=acknowledgement_source(m,result['receipt_sha256'])
    capture,stdout=c.run_once(output,'acknowledgement-v1',value['command'],code,120)
    response=json.loads(stdout)
    c.need(response['status']=='PASS_EXACT_RECEIPT_ACKNOWLEDGED' and response['receipt_sha256']==result['receipt_sha256'],'Exact runtime ACK')
    c.save(capture/'result.json',response);return response


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('action',choices=('prepare','launch','progress','collect','acknowledge','verify-ack'))
    parser.add_argument('--output',type=Path,required=True)
    parser.add_argument('--arm',choices=('dense','sparse'));parser.add_argument('--compile-control',type=Path)
    parser.add_argument('--admission',type=Path);parser.add_argument('--harness',type=Path);parser.add_argument('--fixture',type=Path)
    parser.add_argument('--runtime-seconds',type=int,choices=(5400,))
    parser.add_argument('--ip',default='13.49.240.46');parser.add_argument('--version',default='v1')
    a=parser.parse_args()
    if a.action=='prepare':result=prepare(a.arm,a.compile_control,a.admission,a.harness,a.fixture,a.output,a.ip,a.version,a.runtime_seconds)
    elif a.action=='launch':result=launch(a.output)
    elif a.action in ('collect','progress'):result=collect(a.output,a.action=='progress')
    else:result=acknowledge(a.output,a.action=='verify-ack')
    print(json.dumps(result,indent=2,allow_nan=False))


if __name__=='__main__':
    try:main()
    except Exception as exc:print('FAIL_CLOSED: '+repr(exc),file=sys.stderr);sys.exit(2)
