"""Pure-source runtime extension of the pinned read-only sealed-receipt collector."""
import hashlib,types
from pathlib import Path
PARENT=Path(__file__).resolve().parent.parent/'strict_full_progress_compile_v1/collector.py'
PARENT_SHA='c9228565fd604ceb637b334d8ef03b130d944f57cafc05c941dad14775309d2a'

PROGRESS=r'''
def complete_lines(path,limit):
    if not path.is_file():return dict(present=False,complete_lines=[])
    s=path.lstat();need(not path.is_symlink() and stat.S_ISREG(s.st_mode) and s.st_uid==1000,'Owned diagnostic log')
    offset=max(0,s.st_size-limit)
    with path.open('rb') as f:f.seek(offset);raw=f.read(limit)
    skipped_prefix=0
    if offset:
        split=raw.find(b'\n');skipped_prefix=len(raw) if split<0 else split+1;raw=raw[skipped_prefix:]
    parts=raw.split(b'\n');lines=parts[:-1]
    oversized=sum(len(line)>4096 for line in lines)
    return dict(present=True,observed_bytes=s.st_size,start_offset=offset,bytes_read=min(limit,s.st_size),
        includes_entire_file_at_observation=offset==0 and s.st_size<=limit,
        trailing_partial_bytes=len(parts[-1]),oversized_lines_omitted=oversized,
        complete_lines=[line.decode(errors='replace') for line in lines if len(line)<=4096])
def runtime_progress():
    sim=complete_lines(root/'sim.log',1048576)
    if not sim['present']:sim=complete_lines(root/'build/sim.log',1048576)
    lines=sim.pop('complete_lines');sim['qfp_lines']=[line for line in lines if 'QFP ' in line]
    sim['last_complete_lines']=lines[-16:]
    stderr=complete_lines(root/'logs/runtime.stderr',8192)
    events=[]
    for line in stderr.pop('complete_lines'):
        try:event=json.loads(line)
        except (ValueError,UnicodeError):continue
        if not isinstance(event,dict) or event.get('stage') not in ('begin','end'):continue
        if event.get('operation') not in ('constructor','load','run','h2d','d2h','launch','stop'):continue
        elapsed=event.get('elapsed_seconds')
        if type(elapsed) not in (int,float) or not 0<=elapsed<float('inf'):continue
        if any(event.get(k) is not None and (not isinstance(event[k],str) or len(event[k])>100) for k in ('key','symbol')):continue
        events.append({k:event.get(k) for k in ('stage','operation','key','symbol','elapsed_seconds')})
    stderr['last_host_events']=events[-4:]
    owner=json.loads(regular(root/'.transport/bootstrap-owner.json',8192))
    return dict(sim_log=sim,host_stderr=stderr,bootstrap_live=live(owner),bootstrap_owner=owner,
        provisional=True,receipt_custody_final=False,finite_absence_is_not_deadlock_proof=True,performance_claimed=False)
'''

def parent():
    raw=PARENT.read_bytes()
    if hashlib.sha256(raw).hexdigest()!=PARENT_SHA:raise ValueError('Pinned read-only collector changed')
    m=types.ModuleType('pinned_runtime_collector');exec(compile(raw,str(PARENT),'exec'),m.__dict__);return m

def remote_source():
    source=parent().REMOTE
    old="if progress_only:\n    records={}"
    if source.count(old)!=1:raise ValueError('One progress-only branch')
    source=source.replace(old,PROGRESS+"\nif progress_only:\n    records={}")
    source=source.replace("'logs/compile.status.json'","'logs/runtime.status.json'")
    source=source.replace("records=records,tail=tail,","records=records,tail=tail,runtime=runtime_progress(),")
    source=source.replace("Exact terminal compile receipt","Exact terminal runtime receipt")
    return source

def query(job,namespace,package_manifest_sha,guard_sha,wait_seconds,progress_only=False):
    if type(wait_seconds) is not int or not 0<=wait_seconds<=1500:raise ValueError('Explicit bounded read-only wait')
    source='\n'.join(k+'='+repr(v) for k,v in dict(job=job,namespace=namespace,package_manifest_sha=package_manifest_sha,
        guard_sha=guard_sha,wait_seconds=wait_seconds,progress_only=progress_only).items())+'\n'+remote_source()
    compile(source,'read-only-detached-runtime-collector','exec');return source

def parse(stdout):return parent().parse(stdout)
