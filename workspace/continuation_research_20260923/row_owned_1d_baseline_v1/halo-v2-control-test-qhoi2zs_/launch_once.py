"""Fresh runtime-only operation; one connection, no retries or automatic receipt acknowledgment."""
import argparse
import base64
import gzip
import hashlib
import importlib.util
import json
from pathlib import Path
import re
import subprocess
import sys
import time

HERE=Path(__file__).resolve().parent
WORKSPACE=HERE.parents[2]
TRANSPORT=WORKSPACE/'continuation_research_20260912/full3000_operator_v1/runtime_once.py'
TRANSPORT_SHA='dd1f9077b242e2073fd1b74ac3217f9b7f67e88974247f4cdb5a01fbef2d8335'
COMPILE=HERE.parent/'full-compile-v2'
COMPILE_LAUNCH_SHA='ab14a2a2a0f5f3bb8f38f8454cb85d6af9c756a8f0e47c19f1c2ba46cfd40eef'
ACK_SHA='ea70b68a46f06bb66abdceda397e8e467d02fe58d6933884d8ea1770fed46879'
DRIVER_RELATIVE='probe_driver.py'
AUDIT_RELATIVE='full-compile-v2/static-audit-v1.json'
SUPPORT=HERE/'process_support.py'
ELF_GATE=WORKSPACE/'continuation_research_20260912/full3000_operator_v1/compile-v3/retrieved/elf_gate.py'
CANDIDATE=HERE.parent/'candidate-full-v1'
PRIOR_NAMESPACE='/home/ubuntu/qeq-concurrent-halo12-20260923-runtime-v1'
PRIOR_RECEIPT_SHA='a71ceaf9ac5ff9859b43e4d7405d37f65d5b2b707d7c39141eef20f3a20e319c'
SSH=['C:/Windows/System32/OpenSSH/ssh.exe','-i','C:/Users/eyupa/Desktop/crbrs.pem',
     '-o','BatchMode=yes','-o','StrictHostKeyChecking=yes','-o','HostKeyAlias=13.48.56.68',
     '-o','ConnectionAttempts=1','-o','ConnectTimeout=10','-o','ServerAliveInterval=15',
     '-o','ServerAliveCountMax=2','ubuntu@13.60.34.91','/usr/bin/python3 -B -']


def module(path,name):
    spec=importlib.util.spec_from_file_location(name,path)
    value=importlib.util.module_from_spec(spec)
    sys.modules[name]=value
    spec.loader.exec_module(value)
    return value


if hashlib.sha256(TRANSPORT.read_bytes()).hexdigest()!=TRANSPORT_SHA:
    raise ValueError('Preserved transport identity changed')
t=module(TRANSPORT,'grid_runtime_transport')
remote=module(HERE/'remote_once.py','grid_runtime_remote')


def prior():
    preparation=json.loads(t.regular_bytes(HERE/'preparation.json'))
    for name,pin in preparation['outputs'].items():
        t.need(t.item(t.regular_bytes(HERE/name))==pin,'Frozen runtime helper: '+name)
    for name,source in preparation['local_qualification'].items():
        t.need(t.item(t.regular_bytes(Path(source['path'])))==source['identity'],'Frozen qualification: '+name)
    old=WORKSPACE/'continuation_research_20260923/row_owned_1d_baseline_v1/concurrent_halo_runtime_control_v1'
    receipt=t.regular_bytes(old/'runtime-v1/retrieved/retrieval-manifest.json')
    result=json.loads(t.regular_bytes(old/'runtime-v1/result.json'))
    ack=json.loads(t.regular_bytes(old/'acknowledgement-v1/result.json'))
    t.need(t.sha(receipt)==PRIOR_RECEIPT_SHA==result['receipt_sha256']==ack['receipt_sha256'],
           'Exact acknowledged compensated compile receipt')
    t.need(result['status']=='PASS_COMPLETE_RETRIEVAL' and result['operation_returncode']==2 and result['operation']['status']=='FAIL_PREFLIGHT' and result['operation']['runtime_sessions_requested']==0
           and ack['status']=='PASS_EXACT_RECEIPT_ACKNOWLEDGED' and ack['remote_completion_confirmed'] is True
           and ack['final_shutdown_requested'] is False and ack['final_deadline_uptime'] is None,
           'Compile evidence delivered and shutdown disabled')
    return dict(job=remote.PRIOR_JOB,namespace=PRIOR_NAMESPACE,receipt_sha256=PRIOR_RECEIPT_SHA)


def payload():
    preparation=json.loads(t.regular_bytes(HERE/'preparation.json'))
    files={}
    for name,source in preparation['package_sources'].items():
        t.safe_name(name)
        path=Path(source['path'])
        raw=t.regular_bytes(path)
        t.need(t.item(raw)==source['identity'],'Frozen package source: '+name)
        files[name]=raw
    provenance=remote.validate_provenance(files)
    t.need(len(files)+1<=2048 and sum(map(len,files.values()))<t.MAX_PAYLOAD,'Bounded archive')
    return files,provenance


def replace_once(text,before,after):
    t.need(text.count(before)==1,'Exact reviewed bootstrap anchor')
    return text.replace(before,after,1)


def bootstrap():
    return "import signal\nDETACHED_CONTRACT={'schema': 'disconnect-safe-namespace-transport-v1', 'kind': 'runtime', 'deadline_iso': '2026-09-23T22:00:00+03:00', 'deadline_utc': '2026-09-23T19:00:00+00:00', 'deadline_epoch': 1790190000, 'outer_seconds': 840, 'publication_margin_seconds': 180, 'publication_absolute_alarm': True, 'original_bootstrap_sha256': '9440463218a2852f7b982dd9809a099b4ac1cdb97b633fa835ba9b71ff85cf2c', 'initial_transport_files': ['.transport/launch-intent.json', '.transport/bootstrap-owner.json', '.transport/bootstrap.stdout', '.transport/bootstrap.stderr'], 'transport_log_limit_bytes': 8388608, 'automatic_retry': False, 'acknowledge_guard': False, 'arm_shutdown': False}\n\nimport base64,hashlib,io,json,os,pathlib,stat,subprocess,sys,tarfile,time\nP=pathlib.Path\ndef need(ok,message):\n    if not ok:raise ValueError(message)\ndef digest(path):\n    h=hashlib.sha256()\n    with path.open('rb') as f:\n        for block in iter(lambda:f.read(1024*1024),b''):h.update(block)\n    return h.hexdigest()\nneed(P('/sys/devices/virtual/dmi/id/board_asset_tag').read_text().strip()=='i-05427334d0e0bf830','Wrong instance')\nneed(os.getuid()==1000,'Ordinary ubuntu UID')\nroot=P(namespace)\nneed(deadline_epoch==DETACHED_CONTRACT['deadline_epoch'],'Exact 22:00 Istanbul deadline')\nneed(time.time()+DETACHED_CONTRACT['outer_seconds']+DETACHED_CONTRACT['publication_margin_seconds']<deadline_epoch,'Entire bounded operation fits before 22:00 Istanbul')\n\nneed(root.parent==P('/home/ubuntu') and not root.exists() and not root.is_symlink(),'Fresh namespace')\nguard_path=P('/opt/waferqeq-vm-guard/v1/guard.py')\nneed(not guard_path.is_symlink() and digest(guard_path)==guard_sha,'Installed guard identity')\nguard=['sudo','-n','/usr/bin/python3',str(guard_path)]\nstate=json.loads(subprocess.check_output(guard+['status'],timeout=30))\nneed(state['state']['phase']!='poweroff_requested','OS poweroff already requested')\n\nneed(all(v['phase']=='received' for v in state['state']['jobs'].values()),'Another guarded job pending')\nneed(state['state']['jobs'].get(prior_job,{}).get('phase')=='received'\n     and state['state']['jobs'][prior_job]['receipt_sha256']==prior_receipt,'Exact acknowledged full compile')\noldroot=P(prior_namespace)\nneed(oldroot.is_dir() and not oldroot.is_symlink() and oldroot.stat().st_uid==1000,'Preserved compile namespace')\noldreceipt=oldroot/'retrieval-manifest.json'\nneed(oldreceipt.is_file() and not oldreceipt.is_symlink() and digest(oldreceipt)==prior_receipt,'Preserved full compile receipt')\n\nfor p in P('/proc').glob('[0-9]*/comm'):\n    try:\n        name=p.read_text().strip().lower()\n        procstat=p.with_name('stat').read_text()\n        procstate=procstat[procstat.rfind(')')+2:].split()[0]\n    except FileNotFoundError:continue\n    if procstate=='Z':continue\n    need(not any(word in name for word in ('cslc','ld.lld','simfab','simulator','apptainer','singularity')),'Existing compiler/container/simulator work')\nraw=base64.b64decode(package64,validate=True)\nneed(len(raw)<=192*1024*1024 and hashlib.sha256(raw).hexdigest()==package_sha,'Bounded exact package')\narchive=tarfile.open(fileobj=io.BytesIO(raw),mode='r:gz')\nmembers=archive.getmembers()\nneed(len(members)<=2048 and len({m.name for m in members})==len(members),'Unique bounded package inventory')\nneed(sum(m.size for m in members)<=256*1024*1024,'Bounded unpacked package')\nfor m in members:\n    p=pathlib.PurePosixPath(m.name)\n    need(m.isfile() and m.name and m.name!='.' and not p.is_absolute() and '..' not in p.parts\n         and '\\\\' not in m.name and ':' not in m.name and p.as_posix()==m.name,'Safe canonical package path')\nneed(time.time()+1020<deadline_epoch,'Clock-fixed runtime operation margin')\n# begin atomically disarms arming intent before any experiment namespace write.\n\nstarted=json.loads(subprocess.check_output(guard+['begin',job],timeout=30))\nneed(started['state']['jobs'][job]['phase']=='active' and started['state']['requested'] is False\n     and started['state']['deadline_uptime'] is None and started['would_request_poweroff'] is False,'Runtime job disarms shutdown')\nneed({k:v for k,v in started['state']['jobs'].items() if k!=job}==state['state']['jobs'],'Old jobs unchanged')\n\nroot.mkdir(mode=0o700)\nfor m in members:\n    p=root/m.name;p.parent.mkdir(mode=0o700,parents=True,exist_ok=True)\n    with p.open('xb') as f:f.write(archive.extractfile(m).read())\n    p.chmod(0o400)\n\nneed(json.loads((root/'package-manifest.json').read_text()).get('transport_contract')==DETACHED_CONTRACT,'Exact packaged detached transport contract')\n\ntransport_dir=root/'.transport'\ntransport_dir.mkdir(mode=0o700)\nlaunch_intent=dict(schema='detached-launch-intent-v1',job=job,namespace=namespace,\n    package_sha256=package_sha,package_manifest_sha256=digest(root/'package-manifest.json'),\n    contract=DETACHED_CONTRACT,automatic_retry=False,acknowledge_guard=False,arm_shutdown=False)\nwith (transport_dir/'launch-intent.json').open('x') as f:\n    json.dump(launch_intent,f,indent=2,allow_nan=False)\n(transport_dir/'launch-intent.json').chmod(0o400)\n# Ignore session HUP before fork; the child creates a new session and replaces all\n# three standard descriptors before starting the unchanged operation supervisor.\nsignal.signal(signal.SIGHUP,signal.SIG_IGN)\npid=os.fork()\nif pid:\n    try:\n        print('DETACHED '+json.dumps(dict(status='PASS_DETACHED_PROCESS_CREATED_ONLY',\n            job=job,namespace=namespace,pid=pid,deadline_epoch=deadline_epoch,\n            launch_intent_sha256=digest(transport_dir/'launch-intent.json'),\n            operation_complete=False,evidence_retrieved=False,automatic_retry=False)),flush=True)\n        os._exit(0)\n    except BaseException:\n        # Child may already exist. A transport failure authorizes observation only.\n        os._exit(2)\n\ntry:\n    os.setsid()\n    devnull=os.open(os.devnull,os.O_RDONLY)\n    os.dup2(devnull,0);os.close(devnull)\n    for fd,name in ((1,'bootstrap.stdout'),(2,'bootstrap.stderr')):\n        localfd=os.open(str(transport_dir/name),os.O_WRONLY|os.O_CREAT|os.O_EXCL,0o600)\n        os.dup2(localfd,fd);os.close(localfd)\n    need(os.fstat(1).st_uid==os.getuid() and stat.S_ISREG(os.fstat(1).st_mode)\n         and os.fstat(2).st_uid==os.getuid() and stat.S_ISREG(os.fstat(2).st_mode),\n         'Detached stdout/stderr are namespace-local regular files')\n    procstat=P('/proc/self/stat').read_text()\n    owner=dict(pid=os.getpid(),pgid=os.getpgrp(),sid=os.getsid(0),\n        start_ticks=int(procstat[procstat.rfind(')')+2:].split()[19]),role='detached-bootstrap')\n    need(owner['pid']==owner['pgid']==owner['sid'],'Independent detached session')\n    with (transport_dir/'bootstrap-owner.json').open('x') as f:\n        json.dump(owner,f,indent=2,allow_nan=False)\n    (transport_dir/'bootstrap-owner.json').chmod(0o400)\n\n    child=subprocess.Popen(['/usr/bin/python3','-B',str(root/'remote_once.py')],cwd=root,start_new_session=True)\n    try:rc=child.wait(timeout=840)\n    except subprocess.TimeoutExpired:\n        print('RUNNER_TIMEOUT_GUARD_REMAINS_ACTIVE',flush=True)\n        raise\n    operation=json.loads((root/'operation.json').read_text())\n    need(operation['compile_invocations']==0,'Runtime-only scope')\n    status=root/'logs/runtime.status.json'\n    if operation['runtime_sessions_requested']:\n        need(operation['runtime_sessions_requested']==1 and status.is_file(),'Runtime custody record required')\n        need(json.loads(status.read_text())['known_terminated'] is True,'Runtime custody unresolved; guard remains active')\n    else:need(not status.exists(),'No unexpected runtime status')\n    subprocess.run(guard+['finish',job,'--exit-code',str(rc)],check=True,timeout=30,stdout=sys.stderr)\n\n    # The unchanged child/custody checks and guard.finish have completed. Stop all\n    # writes to these files before their identities enter the receipt. No EVIDENCE\n    # frame is printed by this process; a separate collector reads the receipt later.\n    def publication_deadline(signum,frame):\n        raise TimeoutError('Absolute 22:00 Istanbul receipt-publication deadline')\n    remaining=deadline_epoch-time.time()\n    need(remaining>0,'Receipt publication starts before the absolute deadline')\n    signal.signal(signal.SIGALRM,publication_deadline)\n    signal.setitimer(signal.ITIMER_REAL,remaining)\n    sys.stdout.flush();sys.stderr.flush()\n    devnull=os.open(os.devnull,os.O_WRONLY)\n    os.dup2(devnull,1);os.dup2(devnull,2);os.close(devnull)\n    for name in ('bootstrap.stdout','bootstrap.stderr'):\n        p=transport_dir/name\n        need(p.stat().st_size<=DETACHED_CONTRACT['transport_log_limit_bytes'],'Bounded transport log')\n        p.chmod(0o400)\n    with (transport_dir/'publication.json').open('x') as f:\n        json.dump(dict(status='OPERATION_TERMINATED_RECEIPT_PENDING',job=job,returncode=rc,\n            deadline_epoch=deadline_epoch,guard_phase='awaiting_results',\n            shutdown_armed=False,automatic_retry=False),f,indent=2,allow_nan=False)\n    (transport_dir/'publication.json').chmod(0o400)\n\n    files={};excluded={}\n    for p in sorted(root.rglob('*')):\n        need(not p.is_symlink(),'No output symlink')\n        if p.is_file():\n            need(stat.S_ISREG(p.stat().st_mode),'Regular evidence file')\n            name=p.relative_to(root).as_posix()\n            entry=dict(bytes=p.stat().st_size,sha256=digest(p))\n            temporary=name.startswith('tmp/') or any('simfab_traces' in part for part in pathlib.PurePosixPath(name).parts)\n            (excluded if temporary else files)[name]=entry\n    need(len(files)<=4096 and sum(v['bytes'] for v in files.values())<=512*1024*1024,'Bounded return evidence')\n    with (root/'retrieval-manifest.json').open('x') as f:\n        json.dump(dict(files=files,excluded_temporary_files=excluded,job=job,returncode=rc,\n                       guard_phase='awaiting_results',shutdown_armed=False),f,indent=2)\n\nexcept BaseException as exc:\n    try:\n        with (transport_dir/'bootstrap-failure.json').open('x') as f:\n            json.dump(dict(status='FAIL_DETACHED_BOOTSTRAP',error=repr(exc),\n                receipt_present=(root/'retrieval-manifest.json').exists(),\n                receipt_completion_not_assumed=True,automatic_retry=False,\n                guard_unmodified_by_failure_handler=True),f,indent=2,allow_nan=False)\n    except BaseException:\n        pass\n    os._exit(2)\nsignal.setitimer(signal.ITIMER_REAL,0)\nos._exit(0)\n"


def verify_return(target,intended,complete):
    return t.verify_return(target,intended,remote.JOB,complete)


def launch():
    import lifecycle
    return lifecycle.launch(sys.modules[__name__])


TRANSPORT_CONTRACT = {'schema': 'disconnect-safe-namespace-transport-v1', 'kind': 'runtime', 'deadline_iso': '2026-09-23T22:00:00+03:00', 'deadline_utc': '2026-09-23T19:00:00+00:00', 'deadline_epoch': 1790190000, 'outer_seconds': 840, 'publication_margin_seconds': 180, 'publication_absolute_alarm': True, 'original_bootstrap_sha256': '9440463218a2852f7b982dd9809a099b4ac1cdb97b633fa835ba9b71ff85cf2c', 'initial_transport_files': ['.transport/launch-intent.json', '.transport/bootstrap-owner.json', '.transport/bootstrap.stdout', '.transport/bootstrap.stderr'], 'transport_log_limit_bytes': 8388608, 'automatic_retry': False, 'acknowledge_guard': False, 'arm_shutdown': False}
if __name__=='__main__':
    import lifecycle
    parser=argparse.ArgumentParser(description=__doc__)
    mode=parser.add_mutually_exclusive_group(required=True)
    mode.add_argument('--review',action='store_true');mode.add_argument('--launch-approved',action='store_true')
    mode.add_argument('--progress-read-only',action='store_true');mode.add_argument('--collect-read-only',action='store_true')
    parser.add_argument('--wait-seconds',type=int,default=0)
    args=parser.parse_args()
    if args.review:
        predecessor=prior();files,provenance=payload();bootstrap()
        print(json.dumps(dict(status='PASS_LOCAL_DETACHED_RUNTIME_PAYLOAD_REVIEW_ONLY',package_files=len(files)+1,
            unpacked_bytes=sum(map(len,files.values())),provenance=provenance,prior=predecessor,
            network_connections=0,runtime_sessions=0,transport=TRANSPORT_CONTRACT),indent=2))
    elif args.launch_approved:raise SystemExit(launch())
    else:raise SystemExit(lifecycle.collect(sys.modules[__name__],args.wait_seconds,args.progress_read_only))
