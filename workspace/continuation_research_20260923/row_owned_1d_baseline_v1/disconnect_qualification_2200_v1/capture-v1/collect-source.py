_ACTION='collect'
_EXPECTED={'schema': 'real-ssh-disconnect-toy-2200-v1', 'nonce': '020dfa9f49fffdebdad095e66edc9a46', 'deadline_epoch': 1790190000, 'remote_namespace': '/home/ubuntu/qeq-disconnect-qualification-20260923-2200-v1', 'closure': {'bytes': 49162, 'sha256': 'c650be55c6d4d35169b38179c192b1f76b54479cee57f15687c9bac922f14762'}, 'sources': {'adapter.py': {'bytes': 2064, 'sha256': '8c5fc261312358a89ce944397843243fa0ee246ed59ba4fd4830bb5d34b9e7e6'}, 'remote.py': {'bytes': 8278, 'sha256': '79a1c8a33a2fb90368da23c0bae4330fd06574d2c52d8911654c7b99e0adf2e6'}, 'control.py': {'bytes': 10921, 'sha256': 'ea42ba43f20df4c1d257bf5f916c4385038b48c36e6d57b4d43a53704ec36220'}, 'test_control.py': {'bytes': 6571, 'sha256': '472e4483199e9a8aba41c744d9d87ab296c06396c3cc510c6b8e97d9e179c83a'}, 'PROTOCOL.md': {'bytes': 3233, 'sha256': 'c60d7e120245cce33dbbe337fcdbd8d8a8a7f4db40c6932191f0eb45a48b3da3'}}, 'parent_adapter_sha256': '9975f1764bde20e6ff7c13ab5554be3f6319afc391689de1b5123f8857715b80', 'detach_source': {'bytes': 2272, 'sha256': '86435d26911cc98ed815cfba359514e9ceea0f81706d444db5eae3077f8786f5'}, 'transport_contract': {'schema': 'disconnect-safe-namespace-transport-v1', 'kind': 'runtime', 'deadline_iso': '2026-09-23T22:00:00+03:00', 'deadline_utc': '2026-09-23T19:00:00+00:00', 'deadline_epoch': 1790190000, 'outer_seconds': 60, 'publication_margin_seconds': 180, 'publication_absolute_alarm': True, 'original_bootstrap_sha256': '9f56e761d79bfdb34304a012586cb04d16b435ef6130091a97702e559260a2f2', 'initial_transport_files': ['.transport/launch-intent.json', '.transport/bootstrap-owner.json', '.transport/bootstrap.stdout', '.transport/bootstrap.stderr'], 'transport_log_limit_bytes': 8388608, 'automatic_retry': False, 'acknowledge_guard': False, 'arm_shutdown': False}, 'command': ['C:/Windows/System32/OpenSSH/ssh.exe', '-i', 'C:/Users/eyupa/Desktop/crbrs.pem', '-o', 'BatchMode=yes', '-o', 'StrictHostKeyChecking=yes', '-o', 'HostKeyAlias=13.48.56.68', '-o', 'ConnectionAttempts=1', '-o', 'ConnectTimeout=10', '-o', 'ServerAliveInterval=15', '-o', 'ServerAliveCountMax=2', 'ubuntu@13.60.34.91', '/usr/bin/python3 -B -'], 'ssh_processes_max': 2, 'launches': 1, 'retrievals': 1, 'automatic_retry': False, 'total_bound_seconds': 120, 'sdk_calls': 0, 'scientific_calls': 0, 'compiler_calls': 0, 'cleanup': False, 'shutdown_armed': False}
_DETACH="\ntransport_dir=root/'.transport'\ntransport_dir.mkdir(mode=0o700)\nlaunch_intent=dict(schema='detached-launch-intent-v1',job=job,namespace=namespace,\n    package_sha256=package_sha,package_manifest_sha256=digest(root/'package-manifest.json'),\n    contract=DETACHED_CONTRACT,automatic_retry=False,acknowledge_guard=False,arm_shutdown=False)\nwith (transport_dir/'launch-intent.json').open('x') as f:\n    json.dump(launch_intent,f,indent=2,allow_nan=False)\n(transport_dir/'launch-intent.json').chmod(0o400)\n# Ignore session HUP before fork; the child creates a new session and replaces all\n# three standard descriptors before starting the unchanged operation supervisor.\nsignal.signal(signal.SIGHUP,signal.SIG_IGN)\npid=os.fork()\nif pid:\n    try:\n        until=time.monotonic()+15\n        while not (root/'ready.json').exists():\n            need(time.monotonic()<until,'Detached child ready deadline')\n            time.sleep(.05)\n        ready=json.loads((root/'ready.json').read_text())\n        print('READY '+json.dumps(dict(nonce=nonce,ready=ready,\n            ready_sha256=digest(root/'ready.json'))),flush=True)\n        # Real SSH teardown closes this pipe. The detached child cannot use it.\n        while True:\n            print('TRANSPORT_HEARTBEAT',flush=True)\n            time.sleep(.1)\n    except BaseException:\n        os._exit(0)\nos.setsid()\ndevnull=os.open(os.devnull,os.O_RDONLY)\nos.dup2(devnull,0);os.close(devnull)\nfor fd,name in ((1,'bootstrap.stdout'),(2,'bootstrap.stderr')):\n    localfd=os.open(str(transport_dir/name),os.O_WRONLY|os.O_CREAT|os.O_EXCL,0o600)\n    os.dup2(localfd,fd);os.close(localfd)\nneed(os.fstat(1).st_uid==os.getuid() and stat.S_ISREG(os.fstat(1).st_mode)\n     and os.fstat(2).st_uid==os.getuid() and stat.S_ISREG(os.fstat(2).st_mode),\n     'Detached stdout/stderr are namespace-local regular files')\nprocstat=P('/proc/self/stat').read_text()\nowner=dict(pid=os.getpid(),pgid=os.getpgrp(),sid=os.getsid(0),\n    start_ticks=int(procstat[procstat.rfind(')')+2:].split()[19]),role='detached-bootstrap')\nneed(owner['pid']==owner['pgid']==owner['sid'],'Independent detached session')\nwith (transport_dir/'bootstrap-owner.json').open('x') as f:\n    json.dump(owner,f,indent=2,allow_nan=False)\n(transport_dir/'bootstrap-owner.json').chmod(0o400)\n"
"""Linux-only detached toy and read-only collection. No SDK or science."""
import base64
import hashlib
import json
import os
from pathlib import Path as P
import signal
import stat
import subprocess
import sys
import time

BOOT = '41b13af5-1e8d-451a-95b9-897015cb561b'
GUARD_SHA = 'bff325b489fb89b08be88da4b1449e1fc4e8952556f77cfa5fcff39e49d7dc83'
NAMESPACE = '/home/ubuntu/qeq-disconnect-qualification-20260923-2200-v1'
FILES = ('package-manifest.json', '.transport/launch-intent.json',
         '.transport/bootstrap-owner.json', '.transport/bootstrap.stdout',
         '.transport/bootstrap.stderr', 'ready.json', 'parent-exit.json',
         'qualification-result.json')
WORKER = "import json,os,time\nfor i in range(5):\n print('TOY_TICK '+json.dumps(dict(index=i,pid=os.getpid(),monotonic=time.monotonic())),flush=True)\n time.sleep(.2)\n"

def need(ok, label):
    if not bool(ok): raise ValueError(label)

def item(raw): return dict(bytes=len(raw), sha256=hashlib.sha256(raw).hexdigest())
def digest(path): return item(P(path).read_bytes())['sha256']
def save(path, value):
    with P(path).open('x', encoding='utf8') as f:
        json.dump(value, f, indent=2, allow_nan=False)
    P(path).chmod(0o400)

def process(pid):
    try:
        text=(P('/proc')/str(pid)/'stat').read_text()
    except FileNotFoundError: return None
    fields=text[text.rfind(')')+2:].split()
    return dict(pid=pid, state=fields[0], start_ticks=int(fields[19]))

def live(owner):
    value=process(owner['pid'])
    return value is not None and value['start_ticks']==owner['start_ticks'] and value['state']!='Z'

def guard():
    path=P('/opt/waferqeq-vm-guard/v1/guard.py')
    need(path.is_file() and not path.is_symlink() and path.stat().st_uid==0 and digest(path)==GUARD_SHA, 'Pinned guard')
    p=subprocess.run(['sudo','-n','/usr/bin/python3',str(path),'--dry-run','status'],capture_output=True,timeout=10)
    need(p.returncode==0 and len(p.stdout)<=131072 and len(p.stderr)<=65536,'Bounded read-only guard')
    reply=json.loads(p.stdout);value=reply['state']
    need(reply['dry_run'] is True and reply['would_request_poweroff'] is False and value['boot_id']==BOOT
         and value['requested'] is False and value['deadline_uptime'] is None and value['phase']=='idle'
         and all(v['phase']=='received' for v in value['jobs'].values()),'No pending job or shutdown')
    return value

def alarm(signum, frame): raise TimeoutError('Bounded toy, no retry')

def launch(expected, detach):
    global root, namespace, nonce, job, package_sha, deadline_epoch, DETACHED_CONTRACT
    need(sys.platform=='linux' and os.getuid()==1000 and P('/proc/sys/kernel/random/boot_id').read_text().strip()==BOOT,'Exact authorized Linux boot')
    need(expected['deadline_epoch']==1790190000 and time.time()+120<expected['deadline_epoch'],'New 22:00 Istanbul bound')
    need(item(detach.encode())==expected['detach_source'],'Exact tested detached fragment')
    namespace=NAMESPACE;root=P(namespace);nonce=expected['nonce'];job='disconnect-qualification-toy-v1'
    deadline_epoch=expected['deadline_epoch'];DETACHED_CONTRACT=expected['transport_contract']
    before=guard();root.mkdir(mode=0o700)
    need(root.stat().st_uid==1000 and stat.S_IMODE(root.stat().st_mode)==0o700,'Exclusive private namespace')
    save(root/'package-manifest.json',expected)
    package_sha=digest(root/'package-manifest.json')
    original_parent=process(os.getpid())
    signal.signal(signal.SIGALRM,alarm);signal.setitimer(signal.ITIMER_REAL,85)
    # This contains exactly the reviewed setsid/descriptor/owner-record code.
    # The only toy adaptation holds the transport parent open for deliberate loss.
    exec(compile(detach,'authenticated-detach-fragment','exec'),globals())
    # Only detached child reaches this line. fork does not inherit interval timers.
    signal.signal(signal.SIGALRM,alarm);signal.setitimer(signal.ITIMER_REAL,75)
    child=None
    try:
        owner=json.loads((root/'.transport/bootstrap-owner.json').read_text())
        ready=dict(nonce=nonce,bootstrap=owner,parent=original_parent,
                   package_manifest_sha256=package_sha,detached_stdio=True)
        save(root/'ready.json',ready)
        end=time.monotonic()+40
        while live(original_parent):
            need(time.monotonic()<end,'Original SSH-side parent did not exit')
            time.sleep(.05)
        gone=dict(parent=original_parent,observed=process(original_parent['pid']),monotonic=time.monotonic(),
                  parent_not_live=True,nonce=nonce)
        save(root/'parent-exit.json',gone)
        start=time.monotonic()
        child=subprocess.Popen(['/usr/bin/python3','-B','-c',WORKER],stdin=subprocess.DEVNULL)
        rc=child.wait(timeout=5)
        need(rc==0 and child.poll()==0,'Sole toy worker cleanly terminated')
        print('TOY_SUPERVISOR_COMPLETE',flush=True)
        after=guard();need(after==before,'VM guard unchanged')
        sys.stdout.flush();sys.stderr.flush()
        null=os.open(os.devnull,os.O_WRONLY);os.dup2(null,1);os.dup2(null,2);os.close(null)
        logs={}
        for name in ('bootstrap.stdout','bootstrap.stderr'):
            path=root/'.transport'/name
            need(path.stat().st_size<=65536,'Bounded toy log');path.chmod(0o400)
            logs[name]=item(path.read_bytes())
        save(root/'qualification-result.json',dict(status='PASS_DETACHED_TOY_AFTER_TRANSPORT_PARENT_EXIT',
            nonce=nonce,bootstrap=owner,parent_exit=gone,worker_pid=child.pid,worker_started_monotonic=start,
            worker_returncode=rc,worker_known_terminated=True,worker_calls=1,logs=logs,
            guard_before=before,guard_after=after,deadline_epoch=deadline_epoch,
            sdk_calls=0,compiler_calls=0,scientific_calls=0,canonical_native_receipt=False,
            automatic_retry=False,shutdown_armed=False,remote_namespace=namespace))
        signal.setitimer(signal.ITIMER_REAL,0);os._exit(0)
    except BaseException as exc:
        if child is not None and child.poll() is None:
            child.kill()
            try:child.wait(timeout=2)
            except subprocess.TimeoutExpired:pass
        try: save(root/'toy-failure.json',dict(status='FAIL_TOY',error=repr(exc),automatic_retry=False))
        except BaseException: pass
        os._exit(2)

def read_files(root):
    need(root.is_dir() and not root.is_symlink() and root.stat().st_uid==1000
         and stat.S_IMODE(root.stat().st_mode)==0o700,'Owned namespace')
    entries=list(root.rglob('*'))
    need(not any(p.is_symlink() for p in entries),'No toy links')
    paths={p.relative_to(root).as_posix():p for p in entries if p.is_file()}
    need(set(paths)==set(FILES),'Closed toy evidence inventory')
    out={}
    for name,path in paths.items():
        st=path.stat()
        need(stat.S_ISREG(st.st_mode) and st.st_uid==1000 and stat.S_IMODE(st.st_mode)==0o400 and st.st_size<=65536,'Sealed bounded evidence')
        out[name]=path.read_bytes()
    return out

def collect(expected):
    need(P('/proc/sys/kernel/random/boot_id').read_text().strip()==BOOT and os.getuid()==1000,'Same Linux boot')
    root=P(NAMESPACE);end=time.monotonic()+55
    while not (root/'qualification-result.json').is_file():
        need(not (root/'toy-failure.json').exists(),'Toy failure retained')
        need(time.monotonic()<end,'No sealed toy result before retrieval bound')
        time.sleep(.1)
    result=json.loads((root/'qualification-result.json').read_text())
    while live(result['bootstrap']):
        need(time.monotonic()<end,'Detached bootstrap has not exited');time.sleep(.05)
    before=guard();first=read_files(root)
    need(json.loads(first['package-manifest.json'])==expected,'Exact admitted toy manifest')
    need(result['guard_after']==before,'Unchanged guard and VM-on policy')
    second=read_files(root);need(first==second,'Stable sealed evidence')
    print(json.dumps(dict(status='PASS_READ_ONLY_TOY_DELIVERY',remote_writes=0,files={
        k:dict(**item(v),base64=base64.b64encode(v).decode()) for k,v in first.items()}),allow_nan=False),flush=True)

if __name__=='__main__':
    if _ACTION=='launch': launch(_EXPECTED,_DETACH)
    elif _ACTION=='collect': collect(_EXPECTED)
    else: raise ValueError('Explicit launch or collection only')
