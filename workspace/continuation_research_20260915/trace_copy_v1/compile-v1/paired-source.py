"""One guarded paired selected-PE compile-only diagnostic; never runs on import."""
import argparse,base64,importlib.util,io,json,re,subprocess,sys,tarfile,time
from pathlib import Path

HERE=Path(__file__).resolve().parent
PILOT=HERE.parent
WORKSPACE=PILOT.parents[1]
BASE=WORKSPACE/'continuation_research_20260912/full3000_operator_v1'
sys.path.insert(0,str(BASE))
import runtime_once as t
import io_diagnostic_once as handoff
import static_init_once as old_verify
sys.path.insert(0,str(PILOT))
from compile_once import SSH,PARAMS

PRIOR_RECEIPT='04fa585a1638d9bf9fa0306f785e5f293ff98449cac003b1447c999981e06bd1'
BASELINE_RECEIPT='f3d326eefeb0f9dd548ffcabf51b6a7b654cc9324f755e0c4b850c190c888f72'
BOUNDS=dict(compile_seconds=240,runner_seconds=660,outer_seconds=720,transport_seconds=900)
COLLECTOR=dict(poll_seconds=0.02,max_files=64,max_file_bytes=8388608,max_total_bytes=67108864)
OWNERS=[0,41,519,999]
MAX_RETURN_FILES=8192  # Two full build inventories plus source and bounded snapshots.

def module(path,name):
    spec=importlib.util.spec_from_file_location(name,path)
    value=importlib.util.module_from_spec(spec);spec.loader.exec_module(value)
    return value

def prior():
    root=PILOT/'compile-v1'
    r=json.loads(t.regular_bytes(root/'result.json'))
    intent=json.loads(t.regular_bytes(root/'intent.json'))
    t.need(r['status']=='PASS_COMPLETE_RETRIEVAL' and r['receipt_sha256']==PRIOR_RECEIPT,'Verified failed-compile retrieval')
    complete=dict(job=r['job'],returncode=r['operation_returncode'],guard_phase='awaiting_results',shutdown_armed=False)
    proof=old_verify.verify_return(root/'retrieved',intent['manifest'],r['job'],complete)
    t.need(proof['receipt_sha256']==PRIOR_RECEIPT and proof['operation']['status']=='FAIL_COMPILE'
           and proof['operation']['compile_invocations']==1 and proof['operation']['runtime_sessions_requested']==0,
           'Exact prior failed compile and no runtime')
    return dict(job=r['job'],namespace=intent['manifest']['remote_namespace'],receipt=PRIOR_RECEIPT)

def baseline_footprints():
    root=BASE/'permutation-compile-v1/retrieved'
    raw=t.regular_bytes(root/'retrieval-manifest.json')
    t.need(t.sha(raw)==BASELINE_RECEIPT,'Pinned qualified seed0 compile receipt')
    receipt=json.loads(raw)
    for name in ('elf_gate.py','elf_initializers.py'):
        t.need(t.item(t.regular_bytes(root/name))==receipt['files'][name],'Authenticated ELF helper '+name)
    gate=module(root/'elf_gate.py','probe_expected_elf_gate')
    initial=module(root/'elf_initializers.py','probe_expected_initializers')
    authored=json.loads(t.regular_bytes(root/'initializer-manifest.json'))
    by_payload=initial.verify_manifest(authored)
    output={}
    for owner in OWNERS:
        # Filenames select candidates only. Exact matrix payload establishes owner.
        name=f'build/bin/out_{owner}_0.elf'
        data=t.regular_bytes(root/name)
        t.need(t.item(data)==receipt['files'][name],'Exact baseline image bytes')
        decoded=initial.initialized_objects(data)
        t.need(by_payload[decoded['payload_sha256']]['owner']==owner,'Payload-authenticated baseline owner')
        memory=gate.inspect_elf(data,name)
        output[str(owner)]=dict(matrix_payload_sha256=decoded['payload_sha256'],
                               static_end=memory['low_memory_end'],sections=memory['allocated_low_sections'])
    return output

def bootstrap():
    code=handoff.bootstrap()
    code=handoff.replace_once(code,'len(files)<=4096','len(files)<=8192')
    code=handoff.replace_once(code,"str(root/'io_diagnostic_remote.py')","str(root/'probe_remote.py')")
    code=handoff.replace_once(code,'child.wait(timeout=300)','child.wait(timeout=720)')
    code=handoff.replace_once(code,"need(time.time()+360<deadline_epoch,'Diagnostic arrived with operation margin')",
                             "need(time.time()+780<deadline_epoch,'Paired probe arrived with margin')")
    code=handoff.replace_once(code,"need(operation['compile_invocations']==0,'Runtime-only scope')",
        "labels=operation['compile_labels']\n"
        "need(labels in ([],['baseline'],['baseline','pilot']) and operation['compile_invocations']==len(labels),'Bounded ordered compiles')\n"
        "need(operation['runtime_sessions_requested']==0 and operation['scientific_entrypoints']==0,'Never execute partial grid')\n"
        "for label in labels:\n"
        "    need(json.loads((root/('logs/'+label+'.status.json')).read_text())['known_terminated'] is True,'Compiler process custody')")
    compile(code,'paired-probe-bootstrap','exec')
    return code

def unpack_evidence(raw,target):
    # Same byte/path/no-clobber contract as the qualified transport. Only the
    # file-count bound changes to cover two diagnostic build trees.
    t.need(len(raw)<=t.MAX_COMPRESSED,'Bounded compressed return')
    with tarfile.open(fileobj=io.BytesIO(raw),mode='r:gz') as tar:
        members=tar.getmembers()
        t.need(len(members)<=MAX_RETURN_FILES+1 and len({m.name for m in members})==len(members),
               'Bounded unique evidence names')
        t.need(sum(m.size for m in members)<=t.MAX_RETURN,'Bounded unpacked return')
        for member in members:
            t.safe_name(member.name)
            t.need(member.isfile(),'Only regular returned files')
        target.mkdir(exist_ok=False)
        for member in members:
            p=target/member.name
            p.parent.mkdir(parents=True,exist_ok=True)
            with p.open('xb') as f:f.write(tar.extractfile(member).read())

def freeze(attempt,baseline,pilot):
    t.need(re.fullmatch(r'paired-v[1-9][0-9]*',attempt.name) and not attempt.exists(),'Fresh paired-vN directory')
    old=prior();files={};cases={}
    for label,root in [('baseline',baseline),('pilot',pilot)]:
        selection_raw=t.regular_bytes(root/'selection.json');selection=json.loads(selection_raw)
        t.need(selection['status']=='PASS_LOCAL_SELECTED_TILE_SOURCE_TRANSFORMATION'
               and selection['scientific_execution_forbidden'] is True,'Diagnostic source generation gate')
        actual={}
        for path in (root/'source').rglob('*'):
            t.need(not path.is_symlink(),'No linked candidate sources')
            if path.is_file():actual[path.relative_to(root/'source').as_posix()]=t.regular_bytes(path)
        t.need({n:t.item(v) for n,v in actual.items()}==selection['output_files'],'Closed selected source identity')
        files.update({label+'/source/'+n:v for n,v in actual.items()})
        name=label+'/selection.json';files[name]=selection_raw
        cases[label]=dict(selection_manifest=name,selection_sha256=t.sha(selection_raw))
    original=BASE/'permutation-compile-v1/retrieved'
    receipt_raw=t.regular_bytes(original/'retrieval-manifest.json')
    t.need(t.sha(receipt_raw)==BASELINE_RECEIPT,'Pinned supporting evidence')
    receipt=json.loads(receipt_raw)
    for name in ('process_support.py','elf_gate.py','elf_initializers.py','initializer-manifest.json'):
        raw=t.regular_bytes(original/name)
        t.need(t.item(raw)==receipt['files'][name],'Exact unchanged probe helper '+name)
        files[name]=raw
    files['probe_remote.py']=t.regular_bytes(HERE/'probe_remote.py')
    files['provenance/selection.py']=t.regular_bytes(HERE/'selection.py')
    for name,raw in files.items():
        if name.endswith('.py'):compile(raw,name,'exec')
    manifest=dict(schema='resident-pcg-paired-memory-probe-v1',
                  remote_namespace='/home/ubuntu/qeq-resident-pcg-memory-probe-20260914-'+attempt.name,
                  deadline_epoch=time.time()+1320,bounds=BOUNDS,params=PARAMS,
                  selected_owners=OWNERS,compile_invocations_max=2,runtime_sessions=0,scientific_entrypoints=0,
                  representation='symmetric-seed0-permutation',
                  initializer_manifest_sha256=t.sha(files['initializer-manifest.json']),cases=cases,
                  collector=COLLECTOR,baseline_footprints=baseline_footprints(),
                  files={n:t.item(raw) for n,raw in files.items()})
    t.need(len(files)+1<=2048,'Bounded package file count')
    files['package-manifest.json']=json.dumps(manifest,indent=2).encode();raw=t.pack(files)
    attempt.mkdir(exist_ok=False)
    with (attempt/'package.tar.gz').open('xb') as f:f.write(raw)
    t.save(attempt/'intent.json',dict(action='paired_selected_PE_compile_only',manifest=manifest,
           package_sha256=t.sha(raw),prior=old,ssh_processes_requested=1,automatic_retry=False,
           arm_shutdown=False,acknowledge_prior_after_new_guard_begin=True))
    return raw,manifest,old

def verify_return(target,m,job,complete):
    raw=t.regular_bytes(target/'retrieval-manifest.json');r=json.loads(raw)
    t.need(r['job']==job==complete['job'] and r['returncode']==complete['returncode'],'Returned operation identity')
    t.need(complete['guard_phase']=='awaiting_results' and complete['shutdown_armed'] is False,'New job remains held')
    actual={}
    for p in target.rglob('*'):
        t.need(not p.is_symlink(),'No returned links')
        if p.is_file():actual[p.relative_to(target).as_posix()]=t.item(t.regular_bytes(p))
    t.need(set(actual)==set(r['files'])|{'retrieval-manifest.json'},'Closed returned evidence')
    t.need(all(actual[n]==entry for n,entry in r['files'].items()),'Returned evidence hashes')
    t.need(json.loads(t.regular_bytes(target/'package-manifest.json'))==m,'Frozen package persisted')
    t.need(all(actual.get(n)==entry for n,entry in m['files'].items()),'All packaged files preserved')
    op=json.loads(t.regular_bytes(target/'operation.json'))
    labels=op['compile_labels']
    t.need(labels in ([],['baseline'],['baseline','pilot']) and op['compile_invocations']==len(labels), 'Bounded compiles')
    t.need(op['runtime_sessions_requested']==op['scientific_entrypoints']==0,'No partial-grid execution')
    for label in labels:
        p=json.loads(t.regular_bytes(target/('logs/'+label+'.status.json')))
        t.need(p['known_terminated'] is True,'Known compiler termination')
    return dict(receipt_sha256=t.sha(raw),files=len(actual),job=job,operation=op,operation_returncode=r['returncode'])

def launch(attempt,baseline,pilot):
    raw,m,old=freeze(attempt,baseline,pilot);job='resident-memory-probe-'+attempt.name+'-20260914'
    code='\n'.join(['namespace='+repr(m['remote_namespace']),'job='+repr(job),
         'prior_job='+repr(old['job']),'prior_namespace='+repr(old['namespace']),'prior_receipt='+repr(old['receipt']),
         'guard_sha='+repr(t.GUARD_SHA),'deadline_epoch='+repr(m['deadline_epoch']),
         'package_sha='+repr(t.sha(raw)),'package64='+repr(base64.b64encode(raw).decode()),bootstrap()])
    compile(code,'paired-probe-launch','exec')
    with (attempt/'bootstrap.py').open('x',encoding='utf8') as f:f.write(code)
    for name,path in [('launch-source.py',Path(__file__)),('transport-source.py',Path(t.__file__)),('handoff-source.py',Path(handoff.__file__))]:
        with (attempt/name).open('xb') as f:f.write(t.regular_bytes(path))
    tick=time.monotonic();result=dict(status='FAIL_TRANSPORT',ssh_processes_requested=1,automatic_retry=False,arm_shutdown=False)
    try:
        with (attempt/'stdout.txt').open('xb') as out,(attempt/'stderr.txt').open('xb') as err:
            p=subprocess.run(SSH,input=code.encode(),stdout=out,stderr=err,timeout=900)
        result['returncode']=p.returncode;t.need(p.returncode==0,'SSH failed; no retry')
        lines=(attempt/'stdout.txt').read_text().splitlines()
        frames=[json.loads(x[9:]) for x in lines if x.startswith('EVIDENCE ')]
        complete=[json.loads(x[9:]) for x in lines if x.startswith('COMPLETE ')]
        t.need(len(frames)==len(complete)==1 and [x[11:] for x in lines if x.startswith('REGISTERED ')]==[job],'One registered return frame')
        frame=frames[0];data=base64.b64decode(frame['base64'],validate=True)
        t.need(t.item(data)==dict(bytes=frame['bytes'],sha256=frame['sha256']),'Returned archive identity')
        with (attempt/'evidence.tar.gz').open('xb') as f:f.write(data)
        target=attempt/'retrieved';unpack_evidence(data,target)
        result.update(verify_return(target,m,job,complete[0]));result['status']='PASS_COMPLETE_RETRIEVAL'
    except BaseException as exc:result['error']=repr(exc)
    result['wall_seconds']=time.monotonic()-tick;t.save(attempt/'result.json',result)
    print(json.dumps(result,indent=2))
    return 0 if result['status']=='PASS_COMPLETE_RETRIEVAL' else 2

if __name__=='__main__':
    ap=argparse.ArgumentParser();ap.add_argument('--baseline',type=Path,required=True);ap.add_argument('--pilot',type=Path,required=True)
    ap.add_argument('--attempt',required=True);a=ap.parse_args()
    if not re.fullmatch(r'paired-v[1-9][0-9]*',a.attempt):ap.error('Fresh paired-vN required')
    raise SystemExit(launch(HERE/a.attempt,a.baseline,a.pilot))
