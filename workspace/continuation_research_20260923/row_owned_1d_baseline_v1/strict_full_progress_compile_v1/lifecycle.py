"""One detached compile dispatch, separate read-only collection, unchanged ACK."""
import base64,json,subprocess,time
from pathlib import Path
import collector,derive

def launch(c):
    out=c.HERE/'attempt-v1';c.need(not out.exists(),'One fresh compile dispatch; no retry')
    files,predecessor=c.payload();bootstrap,transport=derive.bootstrap_source()
    c.need(time.time()+1440+180<transport['deadline_epoch'],'Compile and publication fit new deadline')
    manifest=dict(schema='row-owned1d-strict-full-progress-compile-v1',remote_namespace=c.r.NAMESPACE,
        deadline_epoch=transport['deadline_epoch'],bounds=c.r.BOUNDS,params=c.r.PARAMS,
        compile_invocations=1,runtime_sessions=0,automatic_retry=False,candidate_manifest_sha256=c.CANDIDATE_SHA,
        initializer_manifest_sha256=c.INITIALIZER_SHA,predecessor=predecessor,transport_contract=transport,
        files={n:c.t.item(v) for n,v in files.items()})
    raw=json.dumps(manifest,indent=2,allow_nan=False).encode();files['package-manifest.json']=raw;packed=c.t.pack(files)
    code='\n'.join(k+'='+repr(v) for k,v in dict(namespace=c.r.NAMESPACE,job=c.r.JOB,guard_sha=c.t.GUARD_SHA,
        prior_job=derive.PRIOR_JOB,prior_receipt=predecessor['receipt_sha256'],prior_namespace=derive.PRIOR_NAMESPACE,
        prior_preserved=predecessor['preserved_remote_files'],deadline_epoch=manifest['deadline_epoch'],
        package_sha=c.t.sha(packed),package64=base64.b64encode(packed).decode()).items())+'\n'+bootstrap
    compile(code,'detached-compile-bootstrap','exec')
    out.mkdir();c.t.save(out/'intent.json',dict(manifest=manifest,command=c.SSH,ssh_processes_requested=1,
        automatic_retry=False,package=c.t.item(packed),bootstrap=c.t.item(code.encode()),deadline_epoch=transport['deadline_epoch']))
    for name,data in (('package.tar.gz',packed),('bootstrap.py',code.encode())):
        with (out/name).open('xb') as f:f.write(data)
    result=dict(status='FAIL_DETACHED_DISPATCH',automatic_retry=False,ssh_processes_requested=1,
        operation_complete=False,evidence_retrieved=False,native_execution_qualified=False)
    start=time.monotonic()
    try:
        with (out/'stdout.txt').open('xb') as stdout,(out/'stderr.txt').open('xb') as stderr:
            p=subprocess.run(c.SSH,input=code.encode(),stdout=stdout,stderr=stderr,timeout=120)
        result.update(returncode=p.returncode,ssh_known_terminated=True);c.need(p.returncode==0,'Dispatch ambiguous/failed; no relaunch')
        lines=c.t.regular_bytes(out/'stdout.txt').decode().splitlines()
        c.need(len(lines)==1 and lines[0].startswith('DETACHED '),'One process-created acknowledgement only')
        ack=json.loads(lines[0][9:]);intent=expected_launch_intent(c,manifest,packed)
        for key,value in dict(status='PASS_DETACHED_PROCESS_CREATED_ONLY',job=c.r.JOB,namespace=c.r.NAMESPACE,
            deadline_epoch=transport['deadline_epoch'],operation_complete=False,evidence_retrieved=False,automatic_retry=False,
            launch_intent_sha256=c.t.sha(json.dumps(intent,indent=2,allow_nan=False).encode())).items():
            c.need(ack[key]==value and type(ack[key]) is type(value),'Exact detached acknowledgement '+key)
        c.need(type(ack['pid']) is int and ack['pid']>1,'Created remote PID, not scientific success')
        result.update(ack)
    except BaseException as exc:result['error']=repr(exc)
    result['wall_seconds']=time.monotonic()-start;c.t.save(out/'launch-result.json',result)
    print(json.dumps(result,indent=2));return 0 if result['status']=='PASS_DETACHED_PROCESS_CREATED_ONLY' else 2

def expected_launch_intent(c,manifest,packed):
    return dict(schema='detached-launch-intent-v1',job=c.r.JOB,namespace=c.r.NAMESPACE,
        package_sha256=c.t.sha(packed),package_manifest_sha256=c.t.sha(json.dumps(manifest,indent=2,allow_nan=False).encode()),
        contract=manifest['transport_contract'],automatic_retry=False,acknowledge_guard=False,arm_shutdown=False)

def collect(c,wait_seconds,progress_only=False):
    out=c.HERE/'attempt-v1';intent=json.loads(c.t.regular_bytes(out/'intent.json'));manifest=intent['manifest']
    # Collection is safe even when the acknowledgement was lost; it cannot launch.
    files,predecessor=c.payload()
    c.need(manifest['predecessor']==predecessor and manifest['files']=={n:c.t.item(v) for n,v in files.items()},'Exact frozen dispatch input')
    code=collector.query(c.r.JOB,c.r.NAMESPACE,c.t.sha(json.dumps(manifest,indent=2,allow_nan=False).encode()),
        c.t.GUARD_SHA,wait_seconds,progress_only)
    if progress_only:
        index=1
        while (c.HERE/('progress-v'+str(index))).exists():index+=1
        capture=c.HERE/('progress-v'+str(index))
    else:capture=c.HERE/'retrieval-v1'
    capture.mkdir();c.t.save(capture/'intent.json',dict(command=c.SSH,remote_source=c.t.item(code.encode()),
        read_only=True,progress_only=progress_only,wait_seconds=wait_seconds,automatic_retry=False,ssh_processes_requested=1))
    with (capture/'remote-source.py').open('x') as f:f.write(code)
    result=dict(status='FAIL_READ_ONLY_COLLECTION',ssh_processes_requested=1,automatic_retry=False,remote_writes=0)
    start=time.monotonic()
    try:
        with (capture/'stdout.txt').open('xb') as stdout,(capture/'stderr.txt').open('xb') as stderr:
            p=subprocess.run(c.SSH,input=code.encode(),stdout=stdout,stderr=stderr,timeout=wait_seconds+180)
        result.update(returncode=p.returncode,ssh_known_terminated=True);c.need(p.returncode==0,'Read-only collection failed; no automatic retry')
        if progress_only:
            value=json.loads(c.t.regular_bytes(capture/'stdout.txt'));c.need(value['status']=='PASS_READ_ONLY_PROGRESS' and value['job']==c.r.JOB and value['remote_writes']==0,'Exact read-only progress')
            result.update(status='PASS_READ_ONLY_PROGRESS',progress=value)
        else:
            frame,done=collector.parse(c.t.regular_bytes(capture/'stdout.txt'));evidence=base64.b64decode(frame['base64'],validate=True)
            c.need(c.t.item(evidence)=={k:frame[k] for k in ('bytes','sha256')},'Returned exact archive')
            with (out/'evidence.tar.gz').open('xb') as f:f.write(evidence)
            c.t.unpack_evidence(evidence,out/'retrieved');proof=c.t.verify_return(out/'retrieved',manifest,c.r.JOB,done)
            retained=json.loads(c.t.regular_bytes(out/'retrieved/.transport/launch-intent.json'))
            c.need(retained==expected_launch_intent(c,manifest,c.t.regular_bytes(out/'package.tar.gz')),'Exact detached launch-to-receipt join')
            result.update(proof);result['status']='PASS_COMPLETE_RETRIEVAL'
            result['detached_launch_result']=c.t.item(c.t.regular_bytes(out/'launch-result.json'))
            c.t.save(out/'result.json',result)
    except BaseException as exc:result['error']=repr(exc)
    result['wall_seconds']=time.monotonic()-start;c.t.save(capture/'result.json',result)
    print(json.dumps(result,indent=2));return 0 if result['status'].startswith('PASS_') else 2
