import signal
signal.alarm(230)
from pathlib import Path
assert Path('/proc/sys/kernel/random/boot_id').read_text().strip()=='f8e6ec29-0289-483e-b26e-de0fb325fd54'
job='qeq-cho105-ordinary-abi32-runtime-v1-20260930'
namespace='/home/ubuntu/qeq-cho105-ordinary-abi32-20260930-runtime-v1'
package_manifest_sha='487f3819908f191acec35ddedb594b226d26e1fe8bf5b315b7b6f9625522786a'
guard_sha='bff325b489fb89b08be88da4b1449e1fc4e8952556f77cfa5fcff39e49d7dc83'
wait_seconds=0
progress_only=True

import base64,hashlib,io,json,os,pathlib,stat,subprocess,tarfile,time
P=pathlib.Path
def need(ok,label):
    if not ok:raise ValueError(label)
def digest(p):
    h=hashlib.sha256()
    with p.open('rb') as f:
        for block in iter(lambda:f.read(1048576),b''):h.update(block)
    return h.hexdigest()
def safe(name):
    p=pathlib.PurePosixPath(name)
    need(name and name!='.' and not p.is_absolute() and '..' not in p.parts and '\\' not in name and ':' not in name and p.as_posix()==name,'Safe receipt path')
def regular(p,limit):
    s=p.lstat();need(not p.is_symlink() and stat.S_ISREG(s.st_mode) and s.st_uid==1000 and s.st_size<=limit,'Bounded owned regular file')
    return p.read_bytes()
def live(owner):
    p=P('/proc')/str(owner['pid'])/'stat'
    try:r=p.read_text()
    except FileNotFoundError:return False
    f=r[r.rfind(')')+2:].split()
    return f[0]!='Z' and int(f[19])==owner['start_ticks']
root=P(namespace)
need(os.getuid()==1000 and P('/sys/devices/virtual/dmi/id/board_asset_tag').read_text().strip()=='i-05427334d0e0bf830','Exact instance')
need(root.is_dir() and not root.is_symlink() and root.stat().st_uid==1000 and stat.S_IMODE(root.stat().st_mode)==0o700,'Private namespace')
need(digest(root/'package-manifest.json')==package_manifest_sha,'Exact launched package')
g=P('/opt/waferqeq-vm-guard/v1/guard.py')
need(digest(g)==guard_sha,'Installed guard identity')
def guard():
    p=subprocess.run(['sudo','-n','/usr/bin/python3',str(g),'--dry-run','status'],capture_output=True,timeout=20)
    need(p.returncode==0 and len(p.stdout)<=1048576 and len(p.stderr)<=65536,'Read-only bounded guard')
    v=json.loads(p.stdout);need(v['dry_run'] is True and v['would_request_poweroff'] is False,'No guard transition')
    need(v['state']['requested'] is False and v['state']['deadline_uptime'] is None,'VM remains unarmed')
    return v['state']
if progress_only:
    records={}
    for name in ('.transport/bootstrap-owner.json','.transport/supervisor-owner.json','operation.json','logs/runtime.owner.json','logs/runtime.status.json','.transport/bootstrap-failure.json'):
        p=root/name
        if p.is_file():records[name]=json.loads(regular(p,1048576))
    log=root/'.transport/bootstrap.stdout';tail=''
    if log.is_file():
        with log.open('rb') as f:f.seek(max(0,log.stat().st_size-4096));tail=f.read(4096).decode(errors='replace')
    print(json.dumps(dict(status='PASS_READ_ONLY_PROGRESS',job=job,namespace=namespace,records=records,tail=tail,
        live_handles={k:live(v) for k,v in records.items() if k.endswith('owner.json')},receipt_present=(root/'retrieval-manifest.json').is_file(),guard=guard(),remote_writes=0,scientific_success_claimed=False)),flush=True)
else:
    until=time.monotonic()+wait_seconds;receipt=root/'retrieval-manifest.json';raw=None
    while raw is None:
        need(not (root/'.transport/bootstrap-failure.json').exists(),'Detached bootstrap failed; preserve namespace for diagnosis')
        if receipt.is_file():
            try:
                candidate=regular(receipt,4*1048576);record=json.loads(candidate)
                owner=json.loads(regular(root/'.transport/bootstrap-owner.json',8192))
                if not live(owner):raw=candidate
            except (json.JSONDecodeError,FileNotFoundError):pass
        if raw is None:
            need(time.monotonic()<until,'No closed complete receipt within read-only wait');time.sleep(.25)
    need(record['job']==job and type(record['returncode']) is int and record['returncode'] in (0,2)
         and record['guard_phase']=='awaiting_results' and record['shutdown_armed'] is False,'Exact terminal compile receipt')
    state=guard();entry=state['jobs'][job]
    need(entry['phase']=='awaiting_results' and entry['exit_code']==record['returncode'] and entry['receipt_sha256'] is None,'Unacknowledged receipt outcome matches guard')
    files=record['files'];need(len(files)<=4096 and sum(v['bytes'] for v in files.values())<=512*1048576,'Bounded receipt inventory')
    def verify():
        need(regular(receipt,4*1048576)==raw,'Stable exact receipt bytes')
        for name,pin in files.items():
            safe(name);p=root/name;s=p.lstat()
            need(not p.is_symlink() and stat.S_ISREG(s.st_mode) and s.st_uid==1000 and s.st_size==pin['bytes'] and digest(p)==pin['sha256'],'Exact receipt file '+name)
    verify();buf=io.BytesIO()
    with tarfile.open(fileobj=buf,mode='w:gz') as tar:
        for name in list(files)+['retrieval-manifest.json']:tar.add(root/name,arcname=name,recursive=False)
    evidence=buf.getvalue();need(len(evidence)<=192*1048576,'Bounded compressed return')
    verify();need(guard()==state,'Read-only guard state unchanged')
    print('EVIDENCE '+json.dumps(dict(bytes=len(evidence),sha256=hashlib.sha256(evidence).hexdigest(),base64=base64.b64encode(evidence).decode())),flush=True)
    print('COMPLETE '+json.dumps(dict(job=job,returncode=record['returncode'],guard_phase='awaiting_results',shutdown_armed=False)),flush=True)
