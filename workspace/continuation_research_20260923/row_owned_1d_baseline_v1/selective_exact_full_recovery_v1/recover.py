"""Deferred one-connection read-only retrieval of the existing failed-transport job."""
import argparse
import base64
import hashlib
import importlib.util
import json
import math
from pathlib import Path
import subprocess
import sys
import time
sys.dont_write_bytecode = True

HERE = Path(__file__).resolve().parent
ORIGINAL = HERE.parent/'selective_exact_full_runtime_control_v1'
ATTEMPT = ORIGINAL/'runtime-v1'
TRANSPORT = HERE.parents[2]/'continuation_research_20260912/full3000_operator_v1/runtime_once.py'
TRANSPORT_SHA = 'dd1f9077b242e2073fd1b74ac3217f9b7f67e88974247f4cdb5a01fbef2d8335'
INTENT_SHA = '56405b77f530dbb5f6c7e3b961bb76357470da7393e584955f9844a64d38dc23'
FAILURE_SHA = '54b1630bf5e45b1ce35943be4efb3ffda7f33dd809ae6e9dd787aa9e5421b330'
BOOTSTRAP_SHA = 'cde128c06b16d92e49d6fb888fb136cc9f488ae0cfe265f7dc7411259cb0eb91'
PREPARATION_SHA = 'a7bc69a9e0ae606d7dffe2694952e86fa5b7ccb07953c47e67a62248ffd1f852'
JOB = 'qeq-row-owned1d-selective-exact-full-runtime-v1-20260923'
NAMESPACE = '/home/ubuntu/qeq-row-owned1d-selective-exact-full-20260923-runtime-v1'
SCHEMA = 'row-owned1d-selective-exact-full-P2-runtime-v1'
PACKAGE_SHA = 'abf4c2797b84d75a8e961aaa0859b6f12663d0a39ad7f3fbd9909008736276df'
PASS_STATUS = 'PASS_ROW_OWNED1D_SELECTIVE_EXACT_FULL_P2_TERMINAL_READBACK_ONLY'
MAX_WAIT_SECONDS = 7200
TRANSFER_SECONDS = 600
MAX_STDOUT = 270*1024*1024


def need(ok,label):
    if not bool(ok):raise ValueError(label)


def item(raw):return dict(bytes=len(raw),sha256=hashlib.sha256(raw).hexdigest())


def read(path,limit=16*1024*1024):
    path=Path(path)
    need(path.is_file() and not path.is_symlink() and path.stat().st_size<=limit,'Bounded regular local artifact '+str(path))
    return path.read_bytes()


def save(path,value):
    with Path(path).open('x',encoding='utf8') as stream:json.dump(value,stream,indent=2,allow_nan=False)


def transport():
    raw=read(TRANSPORT);need(item(raw)['sha256']==TRANSPORT_SHA,'Exact original receipt verifier')
    spec=importlib.util.spec_from_file_location('full_runtime_recovery_transport',TRANSPORT)
    module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module);return module


def bindings():
    raw=read(ATTEMPT/'intent.json');need(item(raw)['sha256']==INTENT_SHA,'Exact original intent')
    intent=json.loads(raw);manifest=intent['manifest']
    failure_raw=read(ATTEMPT/'result.json');need(item(failure_raw)['sha256']==FAILURE_SHA,'Preserved failed transport')
    failure=json.loads(failure_raw)
    need(failure['status']=='FAIL_TRANSPORT' and failure['returncode']==255 and failure['ssh_processes_requested']==1
         and failure['automatic_retry'] is False,'Original transport remains failed; recovery is separate')
    need(item(read(ATTEMPT/'bootstrap.py',64*1024*1024))['sha256']==BOOTSTRAP_SHA,'Exact original bootstrap remains preserved')
    prepared_raw=read(ORIGINAL/'preparation.json')
    need(item(prepared_raw)['sha256']==PREPARATION_SHA,'Exact original preparation')
    prepared=json.loads(prepared_raw)
    need(manifest['remote_namespace']==NAMESPACE and manifest['schema']==SCHEMA
         and manifest['files']=={name:record['identity'] for name,record in prepared['package_sources'].items()},
         'Original intended package joins exact preparation')
    package_raw=json.dumps(manifest,indent=2,allow_nan=False).encode()
    need(item(package_raw)['sha256']==PACKAGE_SHA,'Exact remote package-manifest identity observed in diagnosis')
    for name,identity in prepared['outputs'].items():
        need(item(read(ORIGINAL/name))==identity,'Preserved runtime helper '+name)
    command=intent['command']
    need(command[0]=='C:/Windows/System32/OpenSSH/ssh.exe' and command[-1]=='/usr/bin/python3 -B -'
         and command[-2]=='ubuntu@13.60.34.91' and command.count('ConnectionAttempts=1')==1
         and 'BatchMode=yes' in command and 'StrictHostKeyChecking=yes' in command,'Exact authorized original host and no connection retry')
    return intent,dict(original_intent=item(raw),original_failure=item(failure_raw),original_preparation=item(prepared_raw),
        original_bootstrap_sha256=BOOTSTRAP_SHA,package_manifest=item(package_raw))


REMOTE = r'''
import base64,hashlib,io,json,os,pathlib,re,signal,stat,tarfile,time
P=pathlib.Path
MAX_FILES=4096
MAX_BYTES=512*1024*1024
MAX_COMPRESSED=192*1024*1024
MAX_MANIFEST=2*1024*1024

def need(ok,label):
    if not bool(ok):raise ValueError(label)

def item(raw):return dict(bytes=len(raw),sha256=hashlib.sha256(raw).hexdigest())

def safe_name(name):
    need(isinstance(name,str) and name and name!='.','Nonempty receipt path')
    p=pathlib.PurePosixPath(name)
    need(not p.is_absolute() and '..' not in p.parts and '\\' not in name and ':' not in name
         and p.as_posix()==name,'Canonical receipt path')
    return p

def regular(root,name,limit):
    parts=safe_name(name).parts;p=root
    for part in parts:
        p=p/part;need(not p.is_symlink(),'No receipt path symlink')
    info=p.stat()
    need(stat.S_ISREG(info.st_mode) and info.st_uid==1000 and info.st_size<=limit,'Bounded existing owned regular file')
    raw=p.read_bytes();need(len(raw)==info.st_size,'Stable file size during read')
    return raw

def validate_manifest(record,job):
    need(record['job']==job and type(record['returncode']) is int and record['returncode'] in (0,2)
         and record['guard_phase']=='awaiting_results' and record['shutdown_armed'] is False,'Existing terminal receipt identity')
    files=record['files'];excluded=record['excluded_temporary_files']
    need(isinstance(files,dict) and isinstance(excluded,dict) and len(files)<=MAX_FILES
         and not set(files)&set(excluded) and 'retrieval-manifest.json' not in files,'Closed bounded existing receipt')
    total=0
    for name,entry in files.items():
        safe_name(name)
        need(type(entry['bytes']) is int and 0<=entry['bytes']<=MAX_BYTES
             and isinstance(entry['sha256'],str) and re.fullmatch('[0-9a-f]{64}',entry['sha256']), 'Valid existing file identity')
        total+=entry['bytes']
    need(total<=MAX_BYTES and {'operation.json','package-manifest.json'}<=set(files),'Bounded complete recorded evidence')
    for name in excluded:
        path=safe_name(name)
        need(name.startswith('tmp/') or any('simfab_traces' in part for part in path.parts),'Only original temporary exclusions')
    return files

def wait_receipt(root,wait_seconds):
    end=time.monotonic()+min(wait_seconds,max(0,publication_deadline_epoch-time.time()))
    next_progress=0;seen_partial=False;previous=None
    while True:
        receipt=root/'retrieval-manifest.json'
        if receipt.exists():
            raw=regular(root,'retrieval-manifest.json',MAX_MANIFEST)
            try:record=json.loads(raw)
            except json.JSONDecodeError:seen_partial=True;previous=None
            else:
                if previous==raw:return raw,record
                previous=raw
        now=time.monotonic()
        if now>=end:
            print('RECOVERY_TIMEOUT '+json.dumps(dict(receipt_published=False,partial_json_observed=seen_partial,
                remote_writes=0,new_runtime_sessions=0)),flush=True)
            raise TimeoutError('Original bootstrap did not publish a complete receipt within observation bound')
        if now>=next_progress:
            print('RECOVERY_WAIT '+json.dumps(dict(remaining_seconds=round(end-now,3),receipt_complete=False,
                remote_writes=0,new_runtime_sessions=0)),flush=True);next_progress=now+60
        time.sleep(min(1 if previous is not None else 5,max(0,end-now)))

def main():
    remaining=min(wait_seconds,max(0,publication_deadline_epoch-time.time()))
    signal.alarm(max(1,int(remaining+transfer_seconds)))
    need(os.getuid()==1000,'Read-only Ubuntu identity')
    need(P('/sys/devices/virtual/dmi/id/board_asset_tag').read_text().strip()=='i-05427334d0e0bf830','Exact original VM')
    root=P(namespace)
    need(root==P('/home/ubuntu/qeq-row-owned1d-selective-exact-full-20260923-runtime-v1') and root.is_dir()
         and not root.is_symlink() and root.stat().st_uid==1000 and stat.S_IMODE(root.stat().st_mode)==0o700,
         'Only the existing original namespace')
    package=regular(root,'package-manifest.json',MAX_MANIFEST)
    need(item(package)==expected_package,'Existing exact original package')
    receipt_raw,record=wait_receipt(root,wait_seconds)
    files=validate_manifest(record,job)
    need(files['package-manifest.json']==expected_package,'Existing receipt retains original package')
    # Observe the closed non-temporary inventory. Never read excluded trace payloads.
    actual=set()
    for path in root.rglob('*'):
        need(not path.is_symlink(),'No existing namespace symlink')
        if path.is_file():
            name=path.relative_to(root).as_posix()
            temporary=name.startswith('tmp/') or any('simfab_traces' in p for p in pathlib.PurePosixPath(name).parts)
            if not temporary:actual.add(name)
    need(actual==set(files)|{'retrieval-manifest.json'},'Exact existing non-temporary inventory')
    # The archive is produced only in memory; no remote directory or file is created.
    buffer=io.BytesIO()
    with tarfile.open(fileobj=buffer,mode='w:gz') as archive:
        for name in sorted(files):
            raw=regular(root,name,MAX_BYTES);need(item(raw)==files[name],'Stable receipt-bound existing bytes '+name)
            entry=tarfile.TarInfo(name);entry.size=len(raw);entry.mode=0o400
            archive.addfile(entry,io.BytesIO(raw))
        # A separate post-read pass detects mutation after any archived file was read.
        for name in sorted(files):
            need(item(regular(root,name,MAX_BYTES))==files[name],'Post-archive unchanged existing bytes '+name)
        need(regular(root,'retrieval-manifest.json',MAX_MANIFEST)==receipt_raw,'Original receipt unchanged during retrieval')
        entry=tarfile.TarInfo('retrieval-manifest.json');entry.size=len(receipt_raw);entry.mode=0o400
        archive.addfile(entry,io.BytesIO(receipt_raw))
    raw=buffer.getvalue();need(len(raw)<=MAX_COMPRESSED,'Bounded in-memory return archive')
    print('RECOVERY_EVIDENCE '+json.dumps(dict(**item(raw),base64=base64.b64encode(raw).decode())),flush=True)
    print('RECOVERY_COMPLETE '+json.dumps(dict(job=job,returncode=record['returncode'],receipt_sha256=item(receipt_raw)['sha256'],
        guard_phase='awaiting_results',shutdown_armed=False,remote_writes=0,new_runtime_sessions=0,acknowledged=False)),flush=True)

if __name__=='__main__':main()
'''


def source(wait_seconds,expected_package,publication_deadline_epoch):
    need(type(wait_seconds) is int and 0<=wait_seconds<=MAX_WAIT_SECONDS,'Explicit finite observation bound0..7200seconds')
    need(type(publication_deadline_epoch) in (int,float) and math.isfinite(publication_deadline_epoch)
         and publication_deadline_epoch>0,'Fixed original absolute receipt-publication deadline')
    header='\n'.join(('namespace='+repr(NAMESPACE),'job='+repr(JOB),'wait_seconds='+repr(wait_seconds),
        'transfer_seconds='+repr(TRANSFER_SECONDS),'expected_package='+repr(expected_package),
        'publication_deadline_epoch='+repr(publication_deadline_epoch)))
    text=header+'\n'+REMOTE;compile(text,'read-only-existing-receipt-recovery','exec');return text


def verify_recovery(t,target,intended,complete):
    need(complete['remote_writes']==0 and complete['new_runtime_sessions']==0 and complete['acknowledged'] is False,
         'Read-only retrieval does not execute or acknowledge anything')
    proof=t.verify_return(target,intended,JOB,complete)
    need(proof['receipt_sha256']==complete['receipt_sha256'],'Exact recovered existing receipt')
    op=proof['operation'];stages={'FAIL_PREFLIGHT':0,'FAIL_RUNTIME':1,'FAIL_POSTRUNTIME_CUSTODY':1,PASS_STATUS:1}
    need(op['status'] in stages and type(op['compile_invocations']) is int and op['compile_invocations']==0
         and type(op['runtime_sessions_requested']) is int and op['runtime_sessions_requested']==stages[op['status']]
         and op['automatic_retry'] is False and op['cleanup'] is False,'Original recorded runtime stage only')
    need(proof['operation_returncode']==(0 if op['status']==PASS_STATUS else 2),'Preserved original outcome and exit')
    path=target/'logs/runtime.status.json'
    if stages[op['status']]:
        status=json.loads(t.regular_bytes(path))
        need(status['known_terminated'] is True and type(status['returncode']) is int,'Original runtime group resolved')
        if status.get('termination') is not None:
            need(status['termination']['known_terminated'] is True,'Original termination resolved')
    else:need(not path.exists(),'No unrecorded runtime attempt')
    return proof


def recover(wait_seconds):
    intent,original=bindings();t=transport()
    deadline=intent['manifest']['deadline_epoch']
    remote=source(wait_seconds,original['package_manifest'],deadline)
    out=HERE/'recovery-v1';need(not out.exists(),'One fresh local recovery capture; no retry or overwrite')
    test_raw=read(HERE/'tests-v1/result.json');test=json.loads(test_raw)
    need(test['passed'] is True and test['known_terminated'] is True and test['returncode']==0
         and test['failure'] is None,'Bounded local recovery-source tests passed')
    out.mkdir()
    save(out/'intent.json',dict(action='read_only_existing_receipt_recovery',manifest=intent['manifest'],
        command=intent['command'],original=original,wait_seconds=wait_seconds,publication_deadline_epoch=deadline,transfer_seconds=TRANSFER_SECONDS,
        ssh_processes_requested=1,automatic_retry=False,remote_writes=0,new_runtime_sessions=0,acknowledge_guard=False,
        producer=item(read(Path(__file__))),source_tests=item(test_raw)))
    with (out/'remote-source.py').open('xb') as stream:stream.write(remote.encode())
    result=dict(status='FAIL_READ_ONLY_RECOVERY',original_transport_status='FAIL_TRANSPORT',original=original,
        ssh_processes_requested=1,automatic_retry=False,remote_writes=0,new_runtime_sessions=0,
        acknowledge_guard=False,arm_shutdown=False,scientific_acceptance_claimed=False)
    started=time.monotonic()
    try:
        with (out/'stdout.txt').open('xb') as stdout,(out/'stderr.txt').open('xb') as stderr:
            child=subprocess.run(intent['command'],input=remote.encode(),stdout=stdout,stderr=stderr,
                timeout=min(wait_seconds,max(0,deadline-time.time()))+TRANSFER_SECONDS+60)
        result.update(returncode=child.returncode,ssh_known_terminated=True)
        need(child.returncode==0,'Sole read-only recovery connection failed; no retry')
        lines=read(out/'stdout.txt',MAX_STDOUT).decode().splitlines()
        frames=[json.loads(line[len('RECOVERY_EVIDENCE '):]) for line in lines if line.startswith('RECOVERY_EVIDENCE ')]
        completed=[json.loads(line[len('RECOVERY_COMPLETE '):]) for line in lines if line.startswith('RECOVERY_COMPLETE ')]
        need(len(frames)==len(completed)==1,'One existing receipt retrieval frame')
        frame=frames[0];raw=base64.b64decode(frame['base64'],validate=True)
        need(item(raw)=={key:frame[key] for key in ('bytes','sha256')},'Exact recovered archive bytes')
        with (out/'evidence.tar.gz').open('xb') as stream:stream.write(raw)
        t.unpack_evidence(raw,out/'retrieved')
        proof=verify_recovery(t,out/'retrieved',intent['manifest'],completed[0])
        result.update(proof);result['status']='PASS_RECOVERED_COMPLETE_RETRIEVAL'
    except BaseException as exc:
        result['error']=repr(exc)
    result['wall_seconds']=time.monotonic()-started
    need(bindings()[1]==original,'Original failed capture and intent remain unchanged')
    save(out/'result.json',result)
    print(json.dumps(result,indent=2))
    return 0 if result['status']=='PASS_RECOVERED_COMPLETE_RETRIEVAL' else 2


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--wait-seconds',required=True,type=int)
    parser.add_argument('--recover-approved',required=True,action='store_true')
    args=parser.parse_args();raise SystemExit(recover(args.wait_seconds))
