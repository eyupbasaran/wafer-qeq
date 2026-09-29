"""Two planned SSH connections: destroy launch transport, then read-only retrieve."""
import argparse
import base64
import hashlib
import json
from pathlib import Path
import secrets
import subprocess
import time
import adapter

HERE=Path(__file__).resolve().parent
CLOSURE=HERE.parent/'failure_closure_v1/capture-v1/result.json'
CLOSURE_SHA='c650be55c6d4d35169b38179c192b1f76b54479cee57f15687c9bac922f14762'
COMMAND=['C:/Windows/System32/OpenSSH/ssh.exe','-i','C:/Users/eyupa/Desktop/crbrs.pem',
         '-o','BatchMode=yes','-o','StrictHostKeyChecking=yes','-o','HostKeyAlias=13.48.56.68',
         '-o','ConnectionAttempts=1','-o','ConnectTimeout=10','-o','ServerAliveInterval=15',
         '-o','ServerAliveCountMax=2','ubuntu@13.60.34.91','/usr/bin/python3 -B -']

def need(ok,label):
    if not bool(ok):raise ValueError(label)
def item(raw):return dict(bytes=len(raw),sha256=hashlib.sha256(raw).hexdigest())
def read(path,limit=1024**2):
    path=Path(path);need(path.is_file() and not path.is_symlink() and path.stat().st_size<=limit,'Bounded local file')
    return path.read_bytes()
def save(path,value):
    with Path(path).open('x',encoding='utf8') as f:json.dump(value,f,indent=2,allow_nan=False)

def prospective(nonce):
    need(isinstance(nonce,str) and len(nonce)==32 and all(c in '0123456789abcdef' for c in nonce),'Fresh fixed nonce')
    closure=read(CLOSURE);need(item(closure)['sha256']==CLOSURE_SHA,'Actual acknowledged failure closure')
    closed=json.loads(closure)
    need(closed['status']=='PASS_EXPLICIT_FAILURE_DELIVERY_CLOSED' and closed['cancellation_confirmed'] is True
         and closed['final_shutdown_requested'] is False and closed['original_guard_exit_code']==120,'Closed prior failure, VM on')
    detach,contract=adapter.toy_detach()
    return dict(schema='real-ssh-disconnect-toy-2200-v1',nonce=nonce,deadline_epoch=adapter.DEADLINE_EPOCH,
        remote_namespace='/home/ubuntu/qeq-disconnect-qualification-20260923-2200-v1',
        closure=item(closure),sources={n:item(read(HERE/n)) for n in ('adapter.py','remote.py','control.py','test_control.py','PROTOCOL.md')},
        parent_adapter_sha256=adapter.PARENT_SHA,detach_source=item(detach.encode()),transport_contract=contract,
        command=COMMAND,ssh_processes_max=2,launches=1,retrievals=1,automatic_retry=False,
        total_bound_seconds=120,sdk_calls=0,scientific_calls=0,compiler_calls=0,cleanup=False,shutdown_armed=False)

def query(action,plan):
    need(action in ('launch','collect'),'Closed operation mode')
    detach,_=adapter.toy_detach()
    text='_ACTION='+repr(action)+'\n_EXPECTED='+repr(plan)+'\n_DETACH='+repr(detach)+'\n'+read(HERE/'remote.py').decode()
    compile(text,'one-shot-disconnect-qualification','exec');return text

def prepare():
    path=HERE/'plan.json';need(not path.exists(),'Exclusive fresh plan')
    tests=json.loads(read(HERE/'tests-v1/result.json'))
    need(tests['passed'] and tests['known_terminated'] and tests['returncode']==0 and tests['failure'] is None,'Offline qualification tests passed')
    plan=prospective(secrets.token_hex(16));need(time.time()+120<plan['deadline_epoch'],'Full toy fits renewed window')
    save(path,plan);return item(read(path))

def check_ready(value,plan):
    need(value['nonce']==plan['nonce'],'Authenticated ready nonce')
    ready=value['ready'];owner=ready['bootstrap']
    need(ready['nonce']==plan['nonce'] and ready['detached_stdio'] is True and owner['pid']==owner['pgid']==owner['sid']
         and type(owner['start_ticks']) is int and owner['start_ticks']>0 and owner['pid']!=ready['parent']['pid'],'Independent detached Linux session')
    need(ready['package_manifest_sha256']==item(json.dumps(plan,indent=2,allow_nan=False).encode())['sha256'],'Ready package binding')
    need(value['ready_sha256']==item(json.dumps(ready,indent=2,allow_nan=False).encode())['sha256'],'Ready bytes binding')
    return ready

def verify_delivery(value,plan,ready):
    from remote import FILES
    need(value['status']=='PASS_READ_ONLY_TOY_DELIVERY' and value['remote_writes']==0 and set(value['files'])==set(FILES),'Closed read-only toy evidence')
    files={}
    for name,rec in value['files'].items():
        raw=base64.b64decode(rec['base64'],validate=True)
        need(len(raw)<=65536 and item(raw)=={k:rec[k] for k in ('bytes','sha256')},'Exact bounded artifact')
        files[name]=raw
    need(json.loads(files['package-manifest.json'])==plan and json.loads(files['ready.json'])==ready,'Same launch and collection')
    intent=json.loads(files['.transport/launch-intent.json'])
    need(intent['schema']=='detached-launch-intent-v1' and intent['job']=='disconnect-qualification-toy-v1'
         and intent['namespace']==plan['remote_namespace'] and intent['contract']==plan['transport_contract']
         and intent['package_sha256']==intent['package_manifest_sha256']==ready['package_manifest_sha256']
         and intent['automatic_retry'] is False and intent['acknowledge_guard'] is False
         and intent['arm_shutdown'] is False,'Exact child launch intent')
    need(json.loads(files['.transport/bootstrap-owner.json'])==ready['bootstrap'],'Same detached owner')
    result=json.loads(files['qualification-result.json']);gone=json.loads(files['parent-exit.json'])
    for k,v in dict(status='PASS_DETACHED_TOY_AFTER_TRANSPORT_PARENT_EXIT',nonce=plan['nonce'],
        worker_returncode=0,worker_known_terminated=True,worker_calls=1,sdk_calls=0,compiler_calls=0,
        scientific_calls=0,canonical_native_receipt=False,automatic_retry=False,shutdown_armed=False,
        deadline_epoch=plan['deadline_epoch'],remote_namespace=plan['remote_namespace']).items():
        need(result[k]==v and type(result[k]) is type(v),'Exact toy outcome '+k)
    need(result['bootstrap']==ready['bootstrap'] and result['parent_exit']==gone and gone['parent']==ready['parent']
         and gone['parent_not_live'] is True and (gone['observed'] is None or gone['observed']['state']=='Z'
         or gone['observed']['start_ticks']!=gone['parent']['start_ticks']),'Authenticated original parent exited')
    need(result['worker_started_monotonic']>gone['monotonic'],'Worker started after original transport parent exit')
    need(result['guard_before']==result['guard_after'] and result['guard_after']['requested'] is False
         and result['guard_after']['deadline_uptime'] is None,'Guard unchanged and unarmed')
    for name in ('bootstrap.stdout','bootstrap.stderr'):need(result['logs'][name]==item(files['.transport/'+name]),'Sealed log identities')
    lines=files['.transport/bootstrap.stdout'].decode().splitlines()
    ticks=[json.loads(line[len('TOY_TICK '):]) for line in lines if line.startswith('TOY_TICK ')]
    need(len(lines)==6 and lines[-1]=='TOY_SUPERVISOR_COMPLETE' and len(ticks)==5 and [x['index'] for x in ticks]==list(range(5)),'Complete bounded worker output')
    need(all(x['pid']==result['worker_pid'] and x['monotonic']>result['worker_started_monotonic'] for x in ticks)
         and all(a['monotonic']<b['monotonic'] for a,b in zip(ticks,ticks[1:])),'Progress after transport parent exit')
    need(files['.transport/bootstrap.stderr']==b'','No detached toy errors')
    return files,result

def run(expected_sha):
    raw=read(HERE/'plan.json');need(item(raw)['sha256']==expected_sha,'Explicit actual plan SHA')
    plan=json.loads(raw);need(plan==prospective(plan['nonce']),'Frozen source and closure')
    need(time.time()+120<plan['deadline_epoch'],'Full toy fits renewed window')
    out=HERE/'capture-v1';out.mkdir()
    save(out/'intent.json',dict(plan=item(raw),command=COMMAND,ssh_processes_max=2,automatic_retry=False))
    started=time.monotonic();child=None;count=0
    result=dict(status='FAIL_DISCONNECT_QUALIFICATION',ssh_processes=0,automatic_retry=False,native_execution_qualified=False)
    try:
        source=query('launch',plan);(out/'launch-source.py').write_bytes(source.encode())
        with (out/'launch.stdout').open('xb') as stdout,(out/'launch.stderr').open('xb') as stderr:
            count+=1;child=subprocess.Popen(COMMAND,stdin=subprocess.PIPE,stdout=stdout,stderr=stderr)
            child.stdin.write(source.encode());child.stdin.close()
            until=time.monotonic()+20;ready=None
            while ready is None:
                need(child.poll() is None,'Launch SSH exited before deliberate disconnect')
                data=read(out/'launch.stdout',65536)
                for line in data.splitlines(keepends=True):
                    if line.endswith(b'\n') and line.startswith(b'READY '):ready=check_ready(json.loads(line[6:]),plan);break
                need(time.monotonic()<until,'Authenticated READY deadline')
                if ready is None:time.sleep(.05)
            child.kill();child.wait(timeout=5)
            result.update(launch_ssh_known_terminated=True,launch_ssh_returncode=child.returncode,
                deliberate_owned_ssh_termination=True,local_disconnect_epoch=time.time(),ready=ready)
        need(time.monotonic()-started<40,'Retrieval retains bounded time')
        source=query('collect',plan);(out/'collect-source.py').write_bytes(source.encode())
        with (out/'collect.stdout').open('xb') as stdout,(out/'collect.stderr').open('xb') as stderr:
            count+=1;p=subprocess.run(COMMAND,input=source.encode(),stdout=stdout,stderr=stderr,timeout=70)
        need(p.returncode==0,'Sole read-only collection failed; no retry')
        files,toy=verify_delivery(json.loads(read(out/'collect.stdout',1024**2)),plan,ready)
        retrieved=out/'retrieved';retrieved.mkdir()
        for name,data in files.items():
            path=retrieved/name;path.parent.mkdir(parents=True,exist_ok=True)
            with path.open('xb') as f:f.write(data)
            path.chmod(0o400)
        need(plan==prospective(plan['nonce']),'Source/evidence unchanged')
        need(time.monotonic()-started<120,'Whole qualification within its fixed bound')
        result.update(status='PASS_REAL_SSH_DISCONNECT_LINUX_TOY',toy_result=toy,
            retrieval_ssh_returncode=0,actual_ssh_disconnect=True,linux_transport_qualified=True,
            sdk_runtime_qualified=False,compiler_qualified=False,full_solver_qualified=False)
    except BaseException as exc:result['error']=repr(exc)
    finally:
        if child is not None and child.poll() is None:
            child.kill();child.wait(timeout=5)
        result.update(ssh_processes=count,wall_seconds=time.monotonic()-started)
        save(out/'result.json',result)
    print(json.dumps(result,indent=2));return 0 if result['status']=='PASS_REAL_SSH_DISCONNECT_LINUX_TOY' else 2

if __name__=='__main__':
    parser=argparse.ArgumentParser();parser.add_argument('action',choices=('prepare','run'));parser.add_argument('--plan-sha256')
    args=parser.parse_args()
    if args.action=='prepare':print(json.dumps(prepare(),indent=2))
    else:raise SystemExit(run(args.plan_sha256))
