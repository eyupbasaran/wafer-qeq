"""Review or explicitly launch one noinline diagnostic; no execution on import."""
import argparse
import ast
import base64
import json
from pathlib import Path
import re
import subprocess
import sys
import time

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/'memory_probe_v1'))
import probe_once as paired
import remote_once as remote
t=paired.t
handoff=paired.handoff
SSH=paired.SSH
SOURCE_PARENT=HERE.parent/'memory_probe_v1/paired-v1'
PRIOR=HERE.parent/'outline_reduce_v1/compile-v1'
PRIOR_LAUNCH=HERE.parent/'outline_reduce_v1/launch_once.py'
PRIOR_LAUNCH_SHA='9cd8e1bb090c1d47bd852aa76472481715a58cedccde981741de2ff97de4df37'
PRIOR_RECEIPT=remote.PRIOR_RECEIPT

class PayloadView:
    """Read-only in-memory view for the exact same remote source checks."""
    def __init__(self,files,name=''):self.files,self.name=files,name
    def __truediv__(self,other):return PayloadView(self.files,(self.name+'/'+str(other)).strip('/'))
    def read_bytes(self):return self.files[self.name]
    def read_text(self):return self.read_bytes().decode('utf8')

def original_verify_return():
    """Load only the unchanged pinned predecessor verifier, without imports.

    Its dependencies are json and the same qualified transport t. AST extraction
    avoids unqualified launch_once/remote_once import collisions across variants.
    """
    raw=t.regular_bytes(PRIOR_LAUNCH)
    t.need(t.sha(raw)==PRIOR_LAUNCH_SHA,'Pinned predecessor verifier source')
    tree=ast.parse(raw)
    functions=[n for n in tree.body if isinstance(n,ast.FunctionDef) and n.name=='verify_return']
    t.need(len(functions)==1,'One unchanged predecessor verify_return function')
    namespace=dict(json=json,t=t)
    exec(compile(ast.Module(body=functions,type_ignores=[]),str(PRIOR_LAUNCH),'exec'),namespace)
    return namespace['verify_return']

def prior():
    r=json.loads(t.regular_bytes(PRIOR/'result.json'))
    intended=json.loads(t.regular_bytes(PRIOR/'intent.json'))['manifest']
    t.need(r['status']=='PASS_COMPLETE_RETRIEVAL' and r['receipt_sha256']==PRIOR_RECEIPT,'Completed exact latest outline retrieval')
    t.need(r['job']=='resident-outline-reduce-compile-v1-20260914'
        and intended['remote_namespace']=='/home/ubuntu/qeq-resident-pcg-outline-reduce-20260914-compile-v1',
        'Latest prior guard identity, distinct from source lineage')
    complete=dict(job=r['job'],returncode=r['operation_returncode'],guard_phase='awaiting_results',shutdown_armed=False)
    proof=original_verify_return()(PRIOR/'retrieved',intended,r['job'],complete)
    op=proof['operation']
    t.need(proof['receipt_sha256']==PRIOR_RECEIPT and op['compile_labels']==['pilot']
        and op['status']=='PASS_OUTLINE_OBJECT_CAPTURE_ONLY' and op['compile_passed'] is False
        and op['known_terminated'] is True and op['runtime_sessions_requested']==op['scientific_entrypoints']==0,
        'Latest failed compile fully accounted; no runtime')
    return dict(job=r['job'],namespace=intended['remote_namespace'],receipt=PRIOR_RECEIPT),intended

def source_parent():
    r=json.loads(t.regular_bytes(SOURCE_PARENT/'result.json'))
    intended=json.loads(t.regular_bytes(SOURCE_PARENT/'intent.json'))['manifest']
    t.need(r['status']=='PASS_COMPLETE_RETRIEVAL' and r['receipt_sha256']==remote.SOURCE_RECEIPT,'Completed exact paired source retrieval')
    complete=dict(job=r['job'],returncode=r['operation_returncode'],guard_phase='awaiting_results',shutdown_armed=False)
    proof=paired.verify_return(SOURCE_PARENT/'retrieved',intended,r['job'],complete)
    t.need(proof['receipt_sha256']==remote.SOURCE_RECEIPT and proof['operation']['compile_labels']==['baseline','pilot']
        and proof['operation']['status']=='PASS_PAIRED_OBJECT_SNAPSHOTS_ONLY','Prior two compiles fully accounted')
    return intended

def payload(candidate):
    old,_=prior()
    intended=source_parent()
    graw=t.regular_bytes(candidate/'manifest.json');generated=json.loads(graw)
    t.need(generated['schema']=='resident-pcg-outline-inspect-source-v1'
        and generated['status']=='PASS_SOURCE_ONLY_ONE_KEYWORD_ABLATION_NOT_COMPILED'
        and generated['lineage']['paired_receipt']['sha256']==remote.SOURCE_RECEIPT,'Source-only candidate and original lineage')
    actual={}
    for p in (candidate/'source').rglob('*'):
        t.need(not p.is_symlink(),'No source links')
        if p.is_file():actual[p.relative_to(candidate/'source').as_posix()]=t.regular_bytes(p)
    t.need({n:t.item(v) for n,v in actual.items()}==generated['source_files'],'Closed generated source inventory')
    parent={n[len('pilot/source/'):]:v for n,v in intended['files'].items() if n.startswith('pilot/source/')}
    t.need(set(actual)==set(parent) and len(actual)==1010,'Same selected source files')
    for n,raw in actual.items():
        restored=raw
        if n=='kernel.csl':
            t.need(raw.count(remote.AFTER)==1 and raw.count(b'noinline fn ')==1
                and b'noinline fn pilot_reduce(' not in raw,'One isolated pilot_inspect noinline marker')
            restored=raw.replace(remote.AFTER,remote.BEFORE,1)
        t.need(t.item(restored)==parent[n],'Exact parent source after keyword reversal '+n)
    files={'pilot/source/'+n:raw for n,raw in actual.items()}
    files['generation-manifest.json']=graw
    files['parent-source-inventory.json']=json.dumps(parent,indent=2).encode()
    remote.validate_source(dict(files={n:t.item(v) for n,v in files.items()}),PayloadView(files))
    for name in ('process_support.py','elf_initializers.py','elf_gate.py','initializer-manifest.json'):
        raw=t.regular_bytes(SOURCE_PARENT/'retrieved'/name)
        t.need(t.item(raw)==intended['files'][name],'Preserved qualified helper '+name);files[name]=raw
    raw=t.regular_bytes(SOURCE_PARENT/'retrieved/probe_remote.py')
    t.need(t.sha(raw)==remote.LIB_SHA,'Exact paired capture library');files['paired_probe.py']=raw
    files['remote_once.py']=t.regular_bytes(HERE/'remote_once.py')
    files['provenance/generation.py']=t.regular_bytes(HERE/'generation.py')
    for name,raw in files.items():
        t.safe_name(name)
        if name.endswith('.py'):compile(raw,name,'exec')
    t.need(len(files)+1<=2048,'Bounded one-case source package')
    return files,old,generated

def bootstrap():
    code=handoff.bootstrap()
    code=handoff.replace_once(code,"('cslc','simfab','simulator','apptainer','singularity')",
        "('cslc','ld.lld','simfab','simulator','apptainer','singularity')")
    code=handoff.replace_once(code,"str(root/'io_diagnostic_remote.py')","str(root/'remote_once.py')")
    code=handoff.replace_once(code,'child.wait(timeout=300)','child.wait(timeout=480)')
    code=handoff.replace_once(code,"need(time.time()+360<deadline_epoch,'Diagnostic arrived with operation margin')",
        "need(time.time()+540<deadline_epoch,'Outline diagnostic operation margin')")
    code=handoff.replace_once(code,"need(operation['compile_invocations']==0,'Runtime-only scope')",
        "labels=operation['compile_labels']\n"
        "need(labels in ([],['pilot']) and operation['compile_invocations']==len(labels),'At most one pilot compiler')\n"
        "need(operation['runtime_sessions_requested']==0 and operation['scientific_entrypoints']==0,'Compile-only stub-grid scope')\n"
        "if labels:\n"
        "    need(json.loads((root/'logs/pilot.status.json').read_text())['known_terminated'] is True,'Compiler custody')")
    compile(code,'outline-bootstrap','exec');return code

def verify_return(target,m,job,complete):
    raw=t.regular_bytes(target/'retrieval-manifest.json');r=json.loads(raw)
    t.need(r['job']==job==complete['job'] and r['returncode']==complete['returncode'],'Returned operation identity')
    t.need(complete['guard_phase']==r['guard_phase']=='awaiting_results'
        and complete['shutdown_armed'] is False and r['shutdown_armed'] is False,'New guard remains held')
    actual={}
    for p in target.rglob('*'):
        t.need(not p.is_symlink(),'No returned links')
        if p.is_file():actual[p.relative_to(target).as_posix()]=t.item(t.regular_bytes(p))
    t.need(set(actual)==set(r['files'])|{'retrieval-manifest.json'},'Closed return inventory')
    t.need(all(actual[n]==pin for n,pin in r['files'].items()),'All returned bytes')
    t.need(all(actual.get(n)==pin for n,pin in m['files'].items()),'All packaged bytes preserved')
    t.need(json.loads(t.regular_bytes(target/'package-manifest.json'))==m,'Exact launch manifest persisted')
    op=json.loads(t.regular_bytes(target/'operation.json'));labels=op['compile_labels']
    t.need(labels in ([],['pilot']) and op['compile_invocations']==len(labels),'Maximum one compiler')
    t.need(op['runtime_sessions_requested']==op['scientific_entrypoints']==0,'No runtime/science')
    if labels:
        t.need(json.loads(t.regular_bytes(target/'logs/pilot.status.json'))['known_terminated'] is True,'Known compiler termination')
    return dict(receipt_sha256=t.sha(raw),files=len(actual),job=job,operation=op,operation_returncode=r['returncode'])

def launch(candidate,attempt):
    t.need(re.fullmatch(r'compile-v[1-9][0-9]*',attempt.name) and not attempt.exists(),'Fresh compile-vN required')
    files,old,g=payload(candidate)
    manifest=dict(schema='resident-pcg-outline-inspect-compile-v1',
        remote_namespace='/home/ubuntu/qeq-resident-pcg-outline-inspect-20260914-'+attempt.name,
        deadline_epoch=time.time()+1000,bounds=remote.BOUNDS,params=paired.PARAMS,selected_owners=paired.OWNERS,
        collector=paired.COLLECTOR,compile_invocations_max=1,runtime_sessions=0,scientific_entrypoints=0,
        prior_receipt_sha256=PRIOR_RECEIPT,source_lineage_receipt_sha256=remote.SOURCE_RECEIPT,
        files={n:t.item(v) for n,v in files.items()})
    files['package-manifest.json']=json.dumps(manifest,indent=2).encode();raw=t.pack(files)
    job='resident-outline-inspect-'+attempt.name+'-20260914'
    code='\n'.join(['namespace='+repr(manifest['remote_namespace']),'job='+repr(job),
        'prior_job='+repr(old['job']),'prior_namespace='+repr(old['namespace']),'prior_receipt='+repr(old['receipt']),
        'guard_sha='+repr(t.GUARD_SHA),'deadline_epoch='+repr(manifest['deadline_epoch']),
        'package_sha='+repr(t.sha(raw)),'package64='+repr(base64.b64encode(raw).decode()),bootstrap()])
    compile(code,'outline-launch','exec')
    attempt.mkdir(exist_ok=False)
    with (attempt/'package.tar.gz').open('xb') as f:f.write(raw)
    t.save(attempt/'intent.json',dict(action='one_noinline_compile_only',manifest=manifest,prior=old,
        package_sha256=t.sha(raw),ssh_processes_requested=1,automatic_retry=False,arm_shutdown=False))
    with (attempt/'bootstrap.py').open('x',encoding='utf8') as f:f.write(code)
    for name,path in [('launch-source.py',Path(__file__)),('transport-source.py',Path(t.__file__)),
                      ('handoff-source.py',Path(handoff.__file__)),('paired-source.py',Path(paired.__file__))]:
        with (attempt/name).open('xb') as f:f.write(t.regular_bytes(path))
    result=dict(status='FAIL_TRANSPORT',ssh_processes_requested=1,automatic_retry=False,arm_shutdown=False)
    tick=time.monotonic()
    try:
        with (attempt/'stdout.txt').open('xb') as out,(attempt/'stderr.txt').open('xb') as err:
            p=subprocess.run(SSH,input=code.encode(),stdout=out,stderr=err,timeout=660)
        result['returncode']=p.returncode;t.need(p.returncode==0,'SSH failed; no retry')
        frames=[];completes=[];registered=[]
        for line in (attempt/'stdout.txt').read_text().splitlines():
            if line.startswith('EVIDENCE '):frames.append(json.loads(line[9:]))
            elif line.startswith('COMPLETE '):completes.append(json.loads(line[9:]))
            elif line.startswith('REGISTERED '):registered.append(line[11:])
        t.need(len(frames)==len(completes)==1 and registered==[job],'Exactly one complete evidence frame')
        frame=frames[0];data=base64.b64decode(frame['base64'],validate=True)
        t.need(t.item(data)==dict(bytes=frame['bytes'],sha256=frame['sha256']),'Archive identity')
        with (attempt/'evidence.tar.gz').open('xb') as f:f.write(data)
        target=attempt/'retrieved';t.unpack_evidence(data,target)
        result.update(verify_return(target,manifest,job,completes[0]));result['status']='PASS_COMPLETE_RETRIEVAL'
    except BaseException as exc:result['error']=repr(exc)
    result['wall_seconds']=time.monotonic()-tick;t.save(attempt/'result.json',result)
    print(json.dumps({k:v for k,v in result.items() if k!='operation'},indent=2))
    if 'operation' in result:print(json.dumps({k:result['operation'][k] for k in ('status','compile_invocations','compile_passed') if k in result['operation']},indent=2))
    return 0 if result['status']=='PASS_COMPLETE_RETRIEVAL' else 2

if __name__=='__main__':
    ap=argparse.ArgumentParser();ap.add_argument('--candidate',type=Path,default=HERE/'candidate-v1')
    mode=ap.add_mutually_exclusive_group(required=True);mode.add_argument('--review',action='store_true');mode.add_argument('--launch-approved',action='store_true')
    ap.add_argument('--attempt',default='compile-v1');a=ap.parse_args()
    if not re.fullmatch(r'compile-v[1-9][0-9]*',a.attempt):ap.error('Fresh compile-vN required')
    if a.review:
        files,old,g=payload(a.candidate);bootstrap()
        print(json.dumps(dict(status='PASS_LOCAL_PAYLOAD_REVIEW_ONLY',files=len(files)+1,
            unpacked_bytes=sum(map(len,files.values())),output_kernel=g['output_kernel'],prior=old,
            bounds=remote.BOUNDS,network_connections=0,compiler_invocations=0),indent=2))
    else:raise SystemExit(launch(a.candidate,HERE/a.attempt))
