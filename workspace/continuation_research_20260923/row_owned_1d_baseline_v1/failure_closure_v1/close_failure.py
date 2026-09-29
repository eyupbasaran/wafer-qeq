"""Deferred explicit acknowledgement of delivered failure evidence, followed by cancel."""
import argparse
import base64
import copy
import hashlib
import importlib.util
import json
from pathlib import Path
import re
import subprocess
import sys
import time
sys.dont_write_bytecode = True

HERE = Path(__file__).resolve().parent
COLLECTOR = HERE.parent/'selective_exact_full_failure_bundle_v1'
PINS = {'retrieve.py':'9847474dd4fc10d0ec91448760722a2f6d9d542da7deb7600d8abca38e12a2dc',
    'remote.py':'d85d2419a9176fa72900253abd4f9c20f04ff0e9481526b8ebfcfae903f99bd0',
    'test_retrieve.py':'9930c5febd938b13a5dac4fe917f2a68a28ba23863d9c5c198a5392887dbac9c',
    'tests-v2/result.json':'2f39f306177cb6d7ee67feba5be8ac9ff27678b09368578d72bd9b0401e30049'}
BUNDLE_SHA = '8b3cdacdfc8c74a00ead6818f9df39a768f4eb7295da60a1cf5a6298c0d4f01d'
CAPTURE_SHA = 'ad0e3ce82e33dbb3483e25d939ca19e822fad456e821755513d945964970fb4b'
SECONDS = 180


def need(ok, label):
    if not bool(ok):raise ValueError(label)


def item(raw):return dict(bytes=len(raw),sha256=hashlib.sha256(raw).hexdigest())


def read(path, limit=4*1024**2):
    path=Path(path)
    need(path.is_file() and not path.is_symlink() and path.stat().st_size<=limit,'Bounded regular local evidence')
    return path.read_bytes()


def load_collector():
    for name,pin in PINS.items():need(item(read(COLLECTOR/name))['sha256']==pin,'Pinned reviewed collector '+name)
    spec=importlib.util.spec_from_file_location('failure_closure_collector',COLLECTOR/'retrieve.py')
    value=importlib.util.module_from_spec(spec);spec.loader.exec_module(value);return value


def query(raw, digest):
    need(isinstance(digest,str) and re.fullmatch('[0-9a-f]{64}',digest) and digest==BUNDLE_SHA,
         'Explicit actual delivered diagnostic digest')
    source=read(COLLECTOR/'remote.py').decode()
    need(item(source.encode())['sha256']==PINS['remote.py'],'Exact read-only helpers')
    tail="if __name__ == '__main__':\n    main(_EXPECTED)\n"
    need(source.count(tail)==1,'Remove only original read-only main entrypoint')
    text=source.replace(tail,'')+'\n_DIAGNOSTIC_RAW=base64.b64decode('+repr(base64.b64encode(raw).decode())+',validate=True)\n'
    text+='_DIAGNOSTIC_SHA='+repr(digest)+'\n'+read(HERE/'remote.py').decode()
    compile(text,'explicit-failure-delivery-closure','exec');return text


def admit(digest):
    need(digest==BUNDLE_SHA,'Exact new diagnostic receipt required; no canonical substitution')
    c=load_collector();r=c.remote()
    command,expected=c.bindings()
    capture=COLLECTOR/'capture-v1'
    raw=read(capture/'retrieved/diagnostic-manifest.json')
    need(item(raw)['sha256']==digest,'Preserved separate diagnostic manifest')
    result_raw=read(capture/'result.json');need(item(result_raw)['sha256']==CAPTURE_SHA,'Actual successful delivery capture')
    result=r.loads(result_raw)
    for name,value in dict(status='PASS_READ_ONLY_FAILURE_BUNDLE_RETRIEVED',returncode=0,ssh_known_terminated=True,
        ssh_processes_requested=1,automatic_retry=False,remote_writes=0,runtime_sessions=0,
        acknowledge_guard=False,arm_shutdown=False,numerical_acceptance_claimed=False,
        original_transport_status='FAIL_TRANSPORT',original_operation_status='FAIL_RUNTIME',
        original_runtime_returncode=-9,original_guard_exit_code=120,canonical_receipt_present=False).items():
        need(result[name]==value and type(result[name]) is type(value),'Exact failed-delivery capture '+name)
    need(result['diagnostic_manifest']==item(raw),'Capture binds delivered diagnostic')
    intent_raw=read(capture/'intent.json');intent=r.loads(intent_raw)
    need(intent['expected']==expected and intent['command']==command and intent['source']==item(read(COLLECTOR/'retrieve.py'))
         and intent['remote_source']==item(c.query(expected).encode()) and intent['timeout_seconds']==180
         and intent['automatic_retry'] is False and intent['acknowledge_guard'] is False,'Original read-only retrieval intent')
    need(item(read(capture/'remote-source.py'))==intent['remote_source'],'Preserved exact retrieval query')
    complete=dict(schema=r.SCHEMA,job=r.JOB,diagnostic_manifest=item(raw),original_guard_exit_code=120,
        remote_writes=0,runtime_sessions=0,acknowledged=False,numerical_acceptance_claimed=False)
    proof=c.verify(capture/'retrieved',expected,complete)
    need(all(result[k]==v for k,v in proof.items()),'Reverified all locally delivered original files')
    query(raw,digest)
    return command,raw,dict(diagnostic_manifest=item(raw),delivery_capture=item(result_raw),
        delivery_intent=item(intent_raw),collector_sources=PINS,proof=proof)


def verify_answer(value,digest):
    for key,expected in dict(status='PASS_EXPLICIT_FAILURE_DELIVERY_CLOSED',diagnostic_manifest_sha256=digest,
        original_transport_status='FAIL_TRANSPORT',original_operation_status='FAIL_RUNTIME',
        original_runtime_returncode=-9,original_guard_exit_code=120,canonical_receipt_created=False,
        numerical_acceptance_claimed=False,compiler_invocations=0,runtime_sessions=0,
        original_namespace_writes=0,automatic_retry=False,received_attempted=True,
        received_reply_validated=True,cancel_attempted=True,cancellation_confirmed=True,
        exact_failed_job_received=True,other_jobs_unchanged=True,original_files_unchanged=True,
        final_shutdown_requested=False,final_deadline_uptime=None,guard_exit_code_preserved=120,
        errors=[],live_compute_after=[]).items():
        need(value[key]==expected and type(value[key]) is type(expected),'Exact closure outcome '+key)
    c=load_collector();r=c.remote()
    need(value['job']==r.JOB,'Exact failed job')
    report=r.loads(read(COLLECTOR/'capture-v1/retrieved/diagnostic-manifest.json'))
    expected_jobs=copy.deepcopy(report['guard_before']['jobs'])
    expected_jobs[r.JOB].update(phase='received',receipt_sha256=digest)
    need(value['expected_jobs']==expected_jobs,'Other jobs match the actual delivered ledger')
    need(expected_jobs[r.JOB]==dict(phase='received',boot_id=r.BOOT,exit_code=120,receipt_sha256=digest),
         'Preserved guard exit120 with new diagnostic digest')
    for name in ('received_reply','cancel_reply'):
        need(value[name]['state']['jobs']==expected_jobs and value[name]['state']['boot_id']==r.BOOT
             and value[name]['dry_run'] is False and value[name]['would_request_poweroff'] is False,'Exact real guard transition reply')
    need(value['received_reply']['state']['requested'] is True
         and value['cancel_reply']['state']['requested'] is False
         and value['cancel_reply']['state']['deadline_uptime'] is None
         and value['cancel_reply']['state']['phase']=='idle','Acknowledgement followed by VM-on cancellation')


def close(digest):
    command,raw,proof=admit(digest)
    tests=load_collector().remote().loads(read(HERE/'tests-v1/result.json'))
    need(tests['passed'] is True and tests['known_terminated'] is True and tests['returncode']==0
         and tests['failure'] is None,'Bounded closure adapter tests passed')
    out=HERE/'capture-v1';need(not out.exists(),'One exclusive closure attempt; no retry')
    code=query(raw,digest);out.mkdir()
    def save(name,value):
        with (out/name).open('x',encoding='utf8') as stream:json.dump(value,stream,indent=2,allow_nan=False)
    save('intent.json',dict(action='explicit_failure_delivery_ack_then_cancel',diagnostic_manifest_sha256=digest,
        command=command,proof=proof,source=item(read(Path(__file__))),remote_source=item(code.encode()),
        ssh_processes_requested=1,automatic_retry=False,timeout_seconds=SECONDS,
        received_invocations_max=1,cancel_invocations_max=1,compiler_invocations=0,runtime_sessions=0))
    with (out/'remote-source.py').open('xb') as stream:stream.write(code.encode())
    result=dict(status='FAIL_EXPLICIT_FAILURE_DELIVERY_CLOSURE',diagnostic_manifest_sha256=digest,
        ssh_processes_requested=1,automatic_retry=False,remote_completion_confirmed=False,
        numerical_acceptance_claimed=False,original_guard_exit_code=120)
    started=time.monotonic()
    try:
        with (out/'stdout.txt').open('xb') as stdout,(out/'stderr.txt').open('xb') as stderr:
            child=subprocess.run(command,input=code.encode(),stdout=stdout,stderr=stderr,timeout=SECONDS)
        result.update(returncode=child.returncode,ssh_known_terminated=True)
        need(child.returncode==0,'Sole closure connection failed; no repeat')
        answer=load_collector().remote().loads(read(out/'stdout.txt'))
        verify_answer(answer,digest)
        need(admit(digest)[2]==proof,'All original and delivered evidence preserved')
        result.update(answer);result['remote_completion_confirmed']=True
    except BaseException as exc:result['error']=repr(exc)
    result['wall_seconds']=time.monotonic()-started
    save('result.json',result);print(json.dumps(result,indent=2))
    return 0 if result['remote_completion_confirmed'] else 2


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--diagnostic-sha256',required=True)
    parser.add_argument('--closure-approved',required=True,action='store_true')
    args=parser.parse_args();raise SystemExit(close(args.diagnostic_sha256))
