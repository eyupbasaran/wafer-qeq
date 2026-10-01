"""One prescribed source case, at most three bounded serial children.

Executed with an authenticated `manifest` and base64 `files` prefix. No retry,
resource purchase, compilation, deletion, shutdown or old-source modification.
"""
import base64,hashlib,json,os,resource,signal,subprocess,time,traceback,shutil,tarfile
from pathlib import Path
START=time.monotonic();CURRENT=None;OWNER=None;REQUESTED=0
def time_limit(signum,frame):raise TimeoutError('Whole source operation phase deadline')
signal.signal(signal.SIGALRM,time_limit);signal.alarm(580)
GUARD=Path('/opt/waferqeq-vm-guard/v1/guard.py')
def need(ok,label):
    if not ok:raise ValueError(label)
def sha(path):
    with path.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def save(path,value):
    with path.open('x') as f:json.dump(value,f,indent=2,allow_nan=False);f.flush();os.fsync(f.fileno())
def owner(pid):
    raw=(Path('/proc')/str(pid)/'stat').read_text();s=raw.split(') ',1)[1].split()
    return dict(pid=pid,pgid=int(s[2]),sid=int(s[3]),start_ticks=int(s[19]),state=s[0])
def group_members(pgid):
    found=[]
    for p in Path('/proc').glob('[0-9]*/stat'):
        try:
            s=p.read_text().split(') ',1)[1].split()
            if int(s[2])==pgid and s[0]!='Z':found.append(int(p.parent.name))
        except FileNotFoundError:pass
    return found
def terminate(child,identity):
    if identity is None:
        need(child.poll() is not None and not group_members(child.pid),'Unobserved child already terminal, no surviving group')
        return dict(known_terminated=True,returncode=child.returncode,owner=None)
    if child.poll() is None:
        current=owner(child.pid)
        need(all(current[k]==identity[k] for k in ('pid','pgid','sid','start_ticks')),'Owned child before signal')
        os.killpg(identity['pgid'],signal.SIGTERM)
        try:child.wait(timeout=5)
        except subprocess.TimeoutExpired:
            current=owner(child.pid)
            need(current['start_ticks']==identity['start_ticks'] and current['pgid']==identity['pgid'],'Owned child before kill')
            os.killpg(identity['pgid'],signal.SIGKILL);child.wait(timeout=5)
    need(child.poll() is not None and not group_members(identity['pgid']),'Entire owned process group terminal')
    return dict(known_terminated=True,returncode=child.returncode,owner=identity)
def child_limits():
    resource.setrlimit(resource.RLIMIT_CPU,(170,170));resource.setrlimit(resource.RLIMIT_AS,(3*1024**3,3*1024**3))
    resource.setrlimit(resource.RLIMIT_FSIZE,(64*1024**2,64*1024**2));resource.setrlimit(resource.RLIMIT_CORE,(0,0))
def guard(*args):
    r=subprocess.run(['sudo','-n','/usr/bin/python3',str(GUARD),*args],capture_output=True,text=True,timeout=30)
    need(r.returncode==0,'Guard command '+str(args));return json.loads(r.stdout)
def inventory(root):
    paths=sorted(root.rglob('*'));need(len(paths)<512,'Bounded namespace entries');total=0;items={}
    for p in paths:
        need(not p.is_symlink(),'No evidence links')
        if p.is_file():
            total+=p.stat().st_size;need(total<=512*1024**2,'Aggregate evidence bound')
            items[p.relative_to(root).as_posix()]=dict(bytes=p.stat().st_size,sha256=sha(p))
    return items
need(os.getuid()==1000,'Ordinary source user')
need(Path('/sys/devices/virtual/dmi/id/board_asset_tag').read_text().strip()==manifest['instance_id'],'Instance')
need(Path('/proc/sys/kernel/random/boot_id').read_text().strip()==manifest['boot_id'],'Boot')
need(time.time()+1500<manifest['deadline_epoch'],'Operation, retrieval and validation margin')
need(not GUARD.is_symlink() and sha(GUARD)==manifest['guard_sha256'],'Guard identity')
before=guard('--dry-run','status')
need(before['busy']==['process:'+str(os.getpid())+':python3'],'No other guarded process')
need(not before['state']['requested'] and before['state']['deadline_uptime'] is None,'Keep-on state')
need(all(x['phase']=='received' for x in before['state']['jobs'].values()),'No outstanding managed job')
for p in Path('/proc').glob('[0-9]*/comm'):
    try:
        name=p.read_text().strip().lower();s=p.with_name('stat').read_text().split(') ',1)[1].split()
        need(s[0]=='Z' or not name.startswith(('lmp','mpirun','mpiexec','cslc','simfab','simulator','apptainer','singularity')),'No conflicting science')
    except FileNotFoundError:pass
root=Path(manifest['namespace']);need(root.parent==Path('/home/ubuntu') and not root.exists(),'Fresh namespace')
need(shutil.disk_usage(root.parent).free>=8*1024**3,'Free disk floor')
for name,b in manifest['binaries'].items():
    p=Path(b['path']);need(p.is_file() and not p.is_symlink() and sha(p)==b['sha256'],'Pinned '+name+' binary')
payload={}
for name,item in files.items():
    need(Path(name).name==name and name not in ('.','..'),'Flat prescribed payload')
    raw=base64.b64decode(item,validate=True);pin=manifest['files'][name]
    need(len(raw)==pin['bytes'] and hashlib.sha256(raw).hexdigest()==pin['sha256'],'Exact source payload')
    payload[name]=raw
need(set(payload)==set(manifest['files']) and sum(map(len,payload.values()))<262144,'Exact bounded file set')
started=guard('begin',manifest['job'])['state']
need(not started['requested'] and started['jobs'][manifest['job']]['phase']=='active','Managed disarmed begin')
need({k:v for k,v in started['jobs'].items() if k!=manifest['job']}==before['state']['jobs'],'Other jobs unchanged')
root.mkdir(mode=0o700);os.umask(0o077)
inputs=root/'inputs';inputs.mkdir()
for name,raw in payload.items():
    with (inputs/name).open('xb') as f:f.write(raw)
save(root/'manifest.json',manifest);save(root/'supervisor-owner.json',owner(os.getpid()))
save(root/'preflight.json',dict(guard=before,utc_epoch=time.time()))
signal.signal(signal.SIGHUP,signal.SIG_IGN)
results=[];failure=None;terminal_groups=True
try:
    for arm in ('stock','exporter-a','exporter-b'):
        need(time.monotonic()-START<430 and time.time()+600<manifest['deadline_epoch'],'Next child fits case and absolute bound')
        work=root/arm;work.mkdir();export=work/'raw';export.mkdir()
        binary=manifest['binaries']['stock' if arm=='stock' else 'exporter']['path']
        recipe=inputs/('stock.in' if arm=='stock' else 'exporter.in')
        env=dict(PATH='/usr/bin:/bin',HOME='/home/ubuntu',LANG='C',LC_ALL='C',OMP_NUM_THREADS='1',OPENBLAS_NUM_THREADS='1')
        if arm!='stock':env['WAFERQEQ_EXPORT_DIR']=str(export)
        command=[binary,'-var','source_dir',str(inputs),'-in',str(recipe),'-log','log.lammps']
        record=dict(arm=arm,command=command,environment=env,wall_bound_seconds=180,cpu_bound_seconds=170,utc_epoch=time.time())
        save(work/'intent.json',record);wall=time.monotonic();error=None
        REQUESTED+=1
        with (work/'stdout.txt').open('xb') as out,(work/'stderr.txt').open('xb') as err:
            CURRENT=subprocess.Popen(command,cwd=work,env=env,stdin=subprocess.DEVNULL,stdout=out,stderr=err,start_new_session=True,preexec_fn=child_limits)
            OWNER=owner(CURRENT.pid);need(OWNER['pid']==OWNER['pgid']==OWNER['sid'],'Owned child session')
            save(work/'owner.json',OWNER)
            try:
                while CURRENT.poll() is None:
                    need(time.monotonic()-wall<180 and time.monotonic()-START<610,'Child/case wall bound')
                    need(shutil.disk_usage(root).free>=8*1024**3,'Disk floor while source runs')
                    sizes=[p.stat().st_size for p in root.rglob('*') if p.is_file()]
                    need(len(sizes)<512 and sum(sizes)<=512*1024**2,'Evidence byte/file bound')
                    try:CURRENT.wait(timeout=.25)
                    except subprocess.TimeoutExpired:pass
            except BaseException as exc:error=repr(exc)
            finally:record.update(terminate(CURRENT,OWNER))
        record.update(wall_seconds=time.monotonic()-wall,failure=error,ended_utc_epoch=time.time())
        save(work/'result.json',record);results.append(record);CURRENT=None;OWNER=None
        need(record['known_terminated'] and record['returncode']==0 and not error,'Source child failed; no subsequent arm')
        for name,pin in manifest['files'].items():need(sha(inputs/name)==pin['sha256'],'Source remained frozen')
    expected={f'waferqeq_qeq_{i}.wqeq' for i in range(16)}
    need({p.name for p in (root/'exporter-a/raw').iterdir()}==expected,'Exactly16 source exports A')
    need({p.name for p in (root/'exporter-b/raw').iterdir()}==expected,'Exactly16 source exports B')
    need(sha(root/'stock/state.dump')==sha(root/'exporter-a/state.dump')==sha(root/'exporter-b/state.dump'),'Identical whole stock/exporter state dumps')
    for name in expected:need(sha(root/'exporter-a/raw'/name)==sha(root/'exporter-b/raw'/name),'Identical repeated export '+name)
except BaseException as exc:
    signal.alarm(0)
    failure=dict(error=repr(exc),traceback=traceback.format_exc())
    if CURRENT is not None:
        try:terminate(CURRENT,OWNER)
        except BaseException as cleanup:terminal_groups=False;failure['cleanup_error']=repr(cleanup)
signal.alarm(max(1,min(60,int(650-(time.monotonic()-START)))))
operation=dict(status='PASS_SOURCE_BYTE_REGRESSION_ONLY' if failure is None else 'FAILED_OR_PARTIAL',case=manifest['case'],
    job=manifest['job'],runs=results,failure=failure,all_groups_terminal=terminal_groups,source_calls_requested=REQUESTED,
    wall_seconds=time.monotonic()-START,utc_epoch=time.time(),compile_invocations=0,cerebras_runtime_sessions=0)
save(root/'operation.json',operation)
need(terminal_groups,'Custody unresolved: guard deliberately remains active')
code=0 if failure is None else 2
finished=guard('finish',manifest['job'],'--exit-code',str(code))['state']
need(finished['jobs'][manifest['job']]['phase']=='awaiting_results' and not finished['requested'] and finished['deadline_uptime'] is None,'Finished, unarmed, awaiting receipt')
save(root/'guard-finished.json',finished)
receipt=dict(job=manifest['job'],returncode=code,files=inventory(root),shutdown_armed=False,guard_phase='awaiting_results')
save(root/'retrieval-manifest.json',receipt)
print(json.dumps(dict(status=operation['status'],job=manifest['job'],namespace=str(root),receipt_sha256=sha(root/'retrieval-manifest.json'),
    all_groups_terminal=terminal_groups,wall_seconds=time.monotonic()-START)),flush=True)
signal.alarm(0)
