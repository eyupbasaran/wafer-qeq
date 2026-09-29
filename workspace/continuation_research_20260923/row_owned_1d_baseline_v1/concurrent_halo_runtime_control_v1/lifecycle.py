"""One detached runtime dispatch; independent read-only snapshots and sealed collection."""
import base64,json,subprocess,time
from pathlib import Path
import collector

def expected_launch_intent(l,manifest,packed):
    return dict(schema='detached-launch-intent-v1',job=l.remote.JOB,namespace=l.remote.NAMESPACE,
        package_sha256=l.t.sha(packed),package_manifest_sha256=l.t.sha(json.dumps(manifest,indent=2,allow_nan=False).encode()),
        contract=manifest['transport_contract'],automatic_retry=False,acknowledge_guard=False,arm_shutdown=False)

def launch(l):
    t=l.t;out=l.HERE/'runtime-v1';t.need(not out.exists(),'One fresh detached runtime; no retry')
    predecessor=l.prior();files,provenance=l.payload();transport=l.TRANSPORT_CONTRACT
    t.need(l.remote.BOUNDS['runtime_seconds']==600 and l.remote.BOUNDS['runner_seconds']==780
        and l.remote.BOUNDS['outer_seconds']==transport['outer_seconds']==840,'Fixed nested runtime watchdogs')
    t.need(time.time()+840+180<transport['deadline_epoch'],'Entire runtime and publication fit19UTC')
    manifest=dict(schema='concurrent-halo12-three-entry-runtime-v1',remote_namespace=l.remote.NAMESPACE,
        deadline_epoch=transport['deadline_epoch'],bounds=l.remote.BOUNDS,params=l.remote.PARAMS,
        compile_invocations=0,runtime_sessions=1,start_entrypoints_max=3,H_applications_max=0,transport_entries=3,guard_collectives=9,
        automatic_retry=False,provenance=provenance,transport_contract=transport,
        files={n:t.item(raw) for n,raw in files.items()})
    files['package-manifest.json']=json.dumps(manifest,indent=2,allow_nan=False).encode();packed=t.pack(files)
    code='\n'.join(k+'='+repr(v) for k,v in dict(namespace=l.remote.NAMESPACE,job=l.remote.JOB,
        prior_job=l.remote.PRIOR_JOB,prior_namespace=l.PRIOR_NAMESPACE,prior_receipt=l.PRIOR_RECEIPT_SHA,
        guard_sha=t.GUARD_SHA,deadline_epoch=manifest['deadline_epoch'],package_sha=t.sha(packed),
        package64=base64.b64encode(packed).decode()).items())+'\n'+l.bootstrap()
    compile(code,'detached-runtime-bootstrap','exec')
    out.mkdir();t.save(out/'intent.json',dict(action='one_small_halo_three_entry_transport',command=l.SSH,
        manifest=manifest,predecessor=predecessor,package_sha256=t.sha(packed),ssh_processes_requested=1,
        automatic_retry=False,acknowledge_guard=False,arm_shutdown=False))
    for name,raw in [('package.tar.gz',packed),('bootstrap.py',code.encode()),
        ('launch-source.py',t.regular_bytes(l.HERE/'launch_once.py')),('transport-source.py',t.regular_bytes(l.TRANSPORT))]:
        with (out/name).open('xb') as f:f.write(raw)
    result=dict(status='FAIL_DETACHED_DISPATCH',automatic_retry=False,ssh_processes_requested=1,
        operation_complete=False,evidence_retrieved=False,native_execution_qualified=False)
    start=time.monotonic()
    try:
        with (out/'stdout.txt').open('xb') as stdout,(out/'stderr.txt').open('xb') as stderr:
            process=subprocess.run(l.SSH,input=code.encode(),stdout=stdout,stderr=stderr,timeout=120)
        result.update(returncode=process.returncode,ssh_known_terminated=True)
        t.need(process.returncode==0,'Dispatch uncertain or failed: no relaunch')
        lines=t.regular_bytes(out/'stdout.txt').decode().splitlines()
        t.need(len(lines)==1 and lines[0].startswith('DETACHED '),'Single process-created acknowledgement')
        ack=json.loads(lines[0][9:]);intent=expected_launch_intent(l,manifest,packed)
        expected=dict(status='PASS_DETACHED_PROCESS_CREATED_ONLY',job=l.remote.JOB,namespace=l.remote.NAMESPACE,
            deadline_epoch=transport['deadline_epoch'],operation_complete=False,evidence_retrieved=False,
            automatic_retry=False,launch_intent_sha256=t.sha(json.dumps(intent,indent=2,allow_nan=False).encode()))
        for key,value in expected.items():t.need(type(ack.get(key)) is type(value) and ack[key]==value,'Exact detached acknowledgement '+key)
        t.need(type(ack['pid']) is int and ack['pid']>1,'Created PID, not completion');result.update(ack)
    except BaseException as exc:result['error']=repr(exc)
    result['wall_seconds']=time.monotonic()-start;t.save(out/'launch-result.json',result)
    print(json.dumps(result,indent=2));return 0 if result['status']=='PASS_DETACHED_PROCESS_CREATED_ONLY' else 2

def collect(l,wait_seconds,progress_only=False):
    t=l.t;out=l.HERE/'runtime-v1';intent=json.loads(t.regular_bytes(out/'intent.json'));manifest=intent['manifest']
    predecessor=l.prior();files,provenance=l.payload()
    t.need(intent['predecessor']==predecessor and manifest['files']=={n:t.item(raw) for n,raw in files.items()}
        and manifest['provenance']==provenance and manifest['transport_contract']==l.TRANSPORT_CONTRACT,'Exact frozen dispatch')
    code=collector.query(l.remote.JOB,l.remote.NAMESPACE,t.sha(json.dumps(manifest,indent=2,allow_nan=False).encode()),
        t.GUARD_SHA,wait_seconds,progress_only)
    if progress_only:
        index=1
        while (l.HERE/('progress-v'+str(index))).exists():index+=1
        capture=l.HERE/('progress-v'+str(index))
    else:capture=l.HERE/'retrieval-v1'
    capture.mkdir();t.save(capture/'intent.json',dict(command=l.SSH,remote_source=t.item(code.encode()),
        read_only=True,progress_only=progress_only,wait_seconds=wait_seconds,automatic_retry=False,ssh_processes_requested=1))
    with (capture/'remote-source.py').open('x') as f:f.write(code)
    result=dict(status='FAIL_READ_ONLY_COLLECTION',ssh_processes_requested=1,automatic_retry=False,remote_writes=0)
    start=time.monotonic()
    try:
        with (capture/'stdout.txt').open('xb') as stdout,(capture/'stderr.txt').open('xb') as stderr:
            process=subprocess.run(l.SSH,input=code.encode(),stdout=stdout,stderr=stderr,timeout=wait_seconds+180)
        result.update(returncode=process.returncode,ssh_known_terminated=True)
        t.need(process.returncode==0,'Read-only collection failed; no automatic retry')
        if progress_only:
            value=json.loads(t.regular_bytes(capture/'stdout.txt'))
            t.need(value['status']=='PASS_READ_ONLY_PROGRESS' and value['job']==l.remote.JOB
                and value['remote_writes']==0 and value['scientific_success_claimed'] is False,'Exact provisional progress')
            result.update(status='PASS_READ_ONLY_PROGRESS',progress=value)
        else:
            frame,done=collector.parse(t.regular_bytes(capture/'stdout.txt'));evidence=base64.b64decode(frame['base64'],validate=True)
            t.need(t.item(evidence)=={k:frame[k] for k in ('bytes','sha256')},'Returned exact archive')
            with (out/'evidence.tar.gz').open('xb') as f:f.write(evidence)
            t.unpack_evidence(evidence,out/'retrieved');proof=l.verify_return(out/'retrieved',manifest,done)
            retained=json.loads(t.regular_bytes(out/'retrieved/.transport/launch-intent.json'))
            t.need(retained==expected_launch_intent(l,manifest,t.regular_bytes(out/'package.tar.gz')),'Exact detached launch-to-receipt join')
            result.update(proof);result.update(status='PASS_COMPLETE_RETRIEVAL',detached_launch_receipt_join_verified=True)
            result['wall_seconds']=time.monotonic()-start;t.save(out/'result.json',result)
    except BaseException as exc:result['error']=repr(exc)
    result['wall_seconds']=time.monotonic()-start;t.save(capture/'result.json',result)
    # Avoid printing the large evidence frame or all simulator lines.
    view={k:v for k,v in result.items() if k!='progress'}
    if 'progress' in result:view['progress_capture']=str(capture/'result.json')
    print(json.dumps(view,indent=2));return 0 if result['status'].startswith('PASS_') else 2
