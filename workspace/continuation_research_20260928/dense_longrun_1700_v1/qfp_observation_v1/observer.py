"""Render a bounded read-only QFP query. This module never connects or executes it."""
import ast
import re

OWNER_PATHS = ('.transport/bootstrap-owner.json', '.transport/supervisor-owner.json', 'logs/runtime.owner.json')
REMOTE = r'''
import hashlib,json,os,re,stat,time
from pathlib import Path
root=Path(PARAMS['namespace'])
PREFIX=262144
TAIL=65536
LOGS=('logs/runtime.stdout','logs/runtime.stderr','sim.log','scientific/sim.log','scientific/build/sim.log')
def need(ok,label):
    if not ok:raise ValueError(label)
def digest(raw):return hashlib.sha256(raw).hexdigest()
def regular(info):
    return stat.S_ISREG(info.st_mode) and not stat.S_ISLNK(info.st_mode) and info.st_uid==1000 and info.st_nlink==1
def path_for(name):
    path=root/name
    for parent in reversed(path.parent.parents):
        if parent==root or root in parent.parents:
            s=parent.lstat();need(stat.S_ISDIR(s.st_mode) and not stat.S_ISLNK(s.st_mode),'No linked log ancestor')
    s=path.parent.lstat();need(stat.S_ISDIR(s.st_mode) and not stat.S_ISLNK(s.st_mode),'Regular local parent')
    return path
def immutable(name,limit):
    path=path_for(name);before=path.lstat()
    need(regular(before) and before.st_size<=limit,'Bounded owned identity file '+name)
    fd=os.open(path,os.O_RDONLY|os.O_NOFOLLOW)
    with os.fdopen(fd,'rb') as f:
        opened=os.fstat(f.fileno());raw=f.read(limit+1);after=os.fstat(f.fileno())
    end=path.lstat()
    key=lambda s:(s.st_dev,s.st_ino,s.st_size,s.st_mtime_ns)
    need(key(before)==key(opened)==key(after)==key(end) and len(raw)==before.st_size,'Stable identity bytes '+name)
    return raw
def health(owner):
    try:
        with (Path('/proc')/str(owner['pid'])/'stat').open('rb') as f:raw=f.read(8193)
    except FileNotFoundError:return dict(present=False,identity_match=False,live=False,group_termination_proven=False)
    need(len(raw)<=8192,'Bounded proc identity')
    fields=raw[raw.rfind(b')')+2:].split()
    pgid,sid,start=int(fields[2]),int(fields[3]),int(fields[19])
    match=(start==owner['start_ticks'] and pgid==owner['pgid'] and ('sid' not in owner or sid==owner['sid']))
    return dict(present=True,identity_match=match,live=match and fields[0]!=b'Z',state=fields[0].decode('ascii'),
                start_ticks=start,pgid=pgid,sid=sid,group_termination_proven=False)
def records(raw,offset,discard_first):
    out=[];cursor=offset
    rows=raw.split(b'\n')
    if discard_first:
        cursor+=len(rows[0])+1;rows=rows[1:]
    for line in rows[:-1]:
        match=re.search(rb'(?:^|\s)QFP R ([1-9]) ([0-9]{1,5})\r?$',line)
        if match and int(match[2])<=65535:
            need(len(line)<=1024,'Bounded QFP line')
            out.append(dict(event=int(match[1]),value=int(match[2]),byte_offset=cursor,
                            line=line.decode('utf8',errors='replace'),line_sha256=digest(line)))
        cursor+=len(line)+1
    return out
def snapshot(name):
    try:path=path_for(name);before=path.lstat()
    except FileNotFoundError:return dict(present=False,qfp=[])
    need(regular(before),'Owned regular nonlinked log '+name)
    fd=os.open(path,os.O_RDONLY|os.O_NOFOLLOW)
    with os.fdopen(fd,'rb') as f:
        opened=os.fstat(f.fileno())
        need(regular(opened) and (before.st_dev,before.st_ino)==(opened.st_dev,opened.st_ino),'Opened log identity')
        observed=opened.st_size
        prefix=f.read(min(observed,PREFIX))
        tail_offset=max(len(prefix),observed-TAIL)
        f.seek(tail_offset);tail=f.read(max(0,observed-tail_offset))
        after=os.fstat(f.fileno())
    end=path.lstat()
    need(regular(end) and (opened.st_dev,opened.st_ino)==(after.st_dev,after.st_ino)==(end.st_dev,end.st_ino)
         and after.st_size>=observed and end.st_size>=observed,'Preserved growing log identity')
    need(len(prefix)==min(observed,PREFIX) and len(tail)==observed-tail_offset,'Complete bounded regions')
    discard=tail_offset>0 and not (tail_offset==len(prefix) and prefix.endswith(b'\n'))
    found=records(prefix,0,False)+records(tail,tail_offset,discard)
    need(len(found)<=4096,'Bounded QFP census')
    return dict(present=True,observed_bytes=observed,bytes_after_read=after.st_size,bytes_after_close=end.st_size,
        prefix_bytes=len(prefix),prefix_sha256=digest(prefix),tail_offset=tail_offset,tail_bytes=len(tail),tail_sha256=digest(tail),
        uncaptured_middle_bytes=max(0,tail_offset-len(prefix)),qfp=found,
        final_fragment_excluded=True,tail_first_fragment_excluded=discard,
        excerpt=(tail if tail else prefix)[-2048:].decode('utf8',errors='replace'),
        complete_final_log=False,atomic_snapshot=False,append_only_proven=False)
need(os.getuid()==1000,'Ordinary user')
need(Path('/sys/devices/virtual/dmi/id/board_asset_tag').read_text().strip()=='i-05427334d0e0bf830','Exact instance')
need(Path('/proc/sys/kernel/random/boot_id').read_text().strip()==PARAMS['boot_id'],'Exact launched boot')
s=root.lstat();need(stat.S_ISDIR(s.st_mode) and not stat.S_ISLNK(s.st_mode) and s.st_uid==1000 and stat.S_IMODE(s.st_mode)==0o700,'Private launched namespace')
raw=immutable('package-manifest.json',4194304)
need(digest(raw)==PARAMS['manifest_sha256'],'Exact launched manifest')
m=json.loads(raw)
need(m['job']==PARAMS['job'] and m['namespace']==str(root) and m['boot_id']==PARAMS['boot_id'],'Manifest operation join')
for name,expected in PARAMS['owners'].items():
    need(json.loads(immutable(name,8192))==expected,'Exact preserved owner '+name)
before={name:health(owner) for name,owner in PARAMS['owners'].items()}
started=time.time();logs={name:snapshot(name) for name in LOGS};ended=time.time()
after={name:health(owner) for name,owner in PARAMS['owners'].items()}
result=dict(status='PASS_READ_ONLY_QFP_SNAPSHOT',job=PARAMS['job'],namespace=str(root),boot_id=PARAMS['boot_id'],
    manifest_sha256=PARAMS['manifest_sha256'],snapshot_started_epoch=started,snapshot_ended_epoch=ended,
    owners_before=before,owners_after=after,logs=logs,remote_writes=0,processes_spawned=0,signals_sent=0,
    scientific_success_claimed=False,full_log_retrieval=False,per_H_wall_timestamps_proven=False,
    scope='Bounded changing-log observation; QFP markers may be buffered, truncated or repeated across polls. No numerical acceptance or termination proof.')
encoded=json.dumps(result,allow_nan=False)
need(len(encoded.encode())<=1048576,'Bounded observer response')
print(encoded,flush=True)
'''


def render(*, job, namespace, boot_id, manifest_sha256, owners):
    """Root supplies exact launched identities; return source only, no transport."""
    if not re.fullmatch(r'qeq-denseabi27-[a-z0-9][a-z0-9-]{0,79}',job) or namespace!='/home/ubuntu/'+job:
        raise ValueError('Exact launched job/namespace')
    if not re.fullmatch(r'[0-9a-f]{8}(-[0-9a-f]{4}){3}-[0-9a-f]{12}',boot_id):raise ValueError('Boot identity')
    if not re.fullmatch('[0-9a-f]{64}',manifest_sha256):raise ValueError('Manifest identity')
    if type(owners) is not dict or set(owners)!=set(OWNER_PATHS):raise ValueError('Three exact owner files')
    for name,owner in owners.items():
        keys={'pid','pgid','start_ticks','role'}|({'sid'} if name.startswith('.transport/') else set())
        if type(owner) is not dict or set(owner)!=keys:raise ValueError('Exact owner grammar')
        if any(type(owner[k]) is not int or owner[k]<=0 for k in keys-{'role'}):raise ValueError('Typed owner identity')
        if owner['pid']!=owner['pgid'] or ('sid' in owner and owner['sid']!=owner['pid']):raise ValueError('Owned process group')
        role={'logs/runtime.owner.json':'runtime','.transport/bootstrap-owner.json':'detached-bootstrap','.transport/supervisor-owner.json':'runtime-supervisor'}[name]
        if owner['role']!=role:raise ValueError('Owner role')
    if len({owner['pid'] for owner in owners.values()})!=3:raise ValueError('Distinct owned processes')
    params=dict(job=job,namespace=namespace,boot_id=boot_id,manifest_sha256=manifest_sha256,owners=owners)
    code='PARAMS='+repr(params)+'\n'+REMOTE
    ast.parse(code)
    return code
