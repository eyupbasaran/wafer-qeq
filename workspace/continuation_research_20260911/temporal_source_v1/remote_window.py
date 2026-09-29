"""Fresh pinned-source build and matched continuous MD window. No retries."""
import base64
from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path, PurePosixPath
import platform
import resource
import shutil
import signal
import stat
import subprocess
import sys
import tarfile
import time

ROOT=Path('/home/ubuntu/qeq-temporal-source-20260911-v1')
EVIDENCE=ROOT/'evidence'
SOURCE=Path('/home/ubuntu/waferqeq-tools/lammps-c4fe7a5b')
COMMIT='c4fe7a5bcf91f6b1ee634b1f79c55d671fa0badf'
STOCK=SOURCE/'src/lmp_serial'
STOCK_SHA='b1f50c8155c4150e7b1292796ae10d9f67ce0c0269df1dbdb540c09eb244319b'
UPSTREAM_SHA='4b73d235c90459b562a5844f6a03313c4a63619a0e496a6e3dda7d1b822edf03'
HEADER_SHA='d138941a5cc0f21384cca9d1e044bb4f7604c3a27fb90b71734ee4d07374f780'
EXPECTED={
 'in.water.qeq':'65f498f8c5f0490bd8f71c221c4a133460da93329f454afef5606ce92673fc87',
 'data.water':'6838a18d795410012ddc4810c4efdf615154de9eff75d807ed481f4a697f7f3f',
 'qeq_ff.water':'526dea2d55d748caed94734139dda66064e194f74f46eee9b0f511eead38b7d1',
 'LICENSE':'be38e38d9482c2beae35408e413045b4363e0e067b0d9f31549047948637a7ed'}
MiB=1024**2
CAPTURE_CAP=1300*MiB
BUILD_CAP=900*MiB
FREE_FLOOR=512*MiB
WIRE_CAP=1600*MiB
ENV=dict(PATH='/usr/bin:/bin',HOME='/home/ubuntu',LANG='C',LC_ALL='C',OMP_NUM_THREADS='1')
START=time.monotonic()

def need(ok,message):
    if not ok: raise ValueError(message)

def digest(path):
    with Path(path).open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()

def write(path,data):
    with Path(path).open('xb') as f:f.write(data)

def jsave(path,value):
    write(path,(json.dumps(value,indent=2,allow_nan=False)+'\n').encode())

def derive(original,exporter=False):
    text=original.decode().replace('\r\n','\n')
    lines=text.splitlines()
    thermo=[s for s in lines if s.split()==['thermo','10']]
    style=[s for s in lines if s.split()==['thermo_style','custom','step','temp','press','density','vol']]
    need(len(thermo)==len(style)==1 and text.count('run 20')==1,'Original input structure')
    text=text.replace(thermo[0],'thermo 100').replace(style[0],
        'thermo_style custom step atoms temp pe ke etotal press density vol\nthermo_modify format float %.17g')
    text=text.replace('run 20',
        'variable capture equal "ternary(step<997,997,step+1)"\n'
        'dump capture all custom 1 state.dump id type x y z q vx vy vz\n'
        'dump_modify capture every v_capture first yes sort id format line "%d %d %.17g %.17g %.17g %.17g %.17g %.17g %.17g"\n'
        'run 1016')
    if exporter:
        need(text.count('qeq/reaxff ')==1,'Exactly one QEq fix')
        text=text.replace('qeq/reaxff ','qeq/reaxff/export ')
    return text.encode()

def decode_payload(raw):
    payload=json.loads(raw)
    need(set(payload)=={'files','protocol'},'Closed payload')
    names=set(EXPECTED)|{'stock.in','exporter.in','fix_qeq_reaxff_export.cpp','fix_qeq_reaxff_export.h','PLAN.md'}
    need(set(payload['files'])==names,'Closed source inventory')
    files={}
    for name,meta in payload['files'].items():
        need(set(meta)=={'base64','size','sha256'},'File metadata')
        data=base64.b64decode(meta['base64'],validate=True)
        need(len(data)==meta['size'] and hashlib.sha256(data).hexdigest()==meta['sha256'],'Payload identity '+name)
        if name in EXPECTED:need(meta['sha256']==EXPECTED[name],'Original source identity')
        files[name]=data
    need(sum(map(len,files.values()))<3*MiB,'Input size')
    need(files['stock.in']==derive(files['in.water.qeq']),'Stock derivation')
    need(files['exporter.in']==derive(files['in.water.qeq'],True),'Exporter derivation')
    need(payload['protocol']['frames']==list(range(997,1017)),'Frozen window')
    return payload,files

def tree_size(path):
    total=largest=0
    for p in path.rglob('*'):
        try:st=p.lstat()
        except FileNotFoundError:
            if path==ROOT/'build':continue
            raise
        if stat.S_ISLNK(st.st_mode):
            allowed={'src/Obj_serial/liblammps_serial.a':'../liblammps_serial.a','src/liblammps.a':'liblammps_serial.a'}
            need(path==ROOT/'build' and p.relative_to(path).as_posix() in allowed and
                os.readlink(p)==allowed[p.relative_to(path).as_posix()] and
                p.resolve().is_relative_to(path.resolve()),'Unexpected external/evidence symlink')
            continue
        if stat.S_ISREG(st.st_mode):total+=st.st_size;largest=max(largest,st.st_size)
        else:need(stat.S_ISDIR(st.st_mode),'Unexpected special file')
    return total,largest

def guard():
    need(time.monotonic()-START<2100,'Whole remote operation wall limit')
    need(shutil.disk_usage(ROOT).free>=FREE_FLOOR,'Free-space floor')
    if (ROOT/'build').exists():need(tree_size(ROOT/'build')[0]<=BUILD_CAP,'Build/source storage cap')
    if EVIDENCE.exists():need(tree_size(EVIDENCE)[0]<=CAPTURE_CAP,'Evidence storage cap')

def members(pgid):
    out=[]
    for p in Path('/proc').iterdir():
        if p.name.isdigit():
            try:
                raw=(p/'stat').read_text();f=raw[raw.rindex(')')+2:].split()
                if int(f[2])==pgid and f[0]!='Z':out.append(int(p.name))
            except (FileNotFoundError,ProcessLookupError):pass
    return out

def terminate(child):
    for sig in (signal.SIGTERM,signal.SIGKILL):
        try:os.killpg(child.pid,sig)
        except ProcessLookupError:pass
        end=time.monotonic()+5
        while time.monotonic()<end:
            child.poll()
            if child.returncode is not None and not members(child.pid):return True
            time.sleep(.05)
    return child.poll() is not None and not members(child.pid)

def limits():
    resource.setrlimit(resource.RLIMIT_CPU,(900,900))
    resource.setrlimit(resource.RLIMIT_AS,(6*1024**3,6*1024**3))
    resource.setrlimit(resource.RLIMIT_FSIZE,(256*MiB,256*MiB))
    resource.setrlimit(resource.RLIMIT_CORE,(0,0))

def run_stage(name,command,cwd,record,wall,cpu,stdout_path=None):
    print('Starting '+name,file=sys.stderr,flush=True)
    out=stdout_path or EVIDENCE/'logs'/(name+'.stdout')
    err=EVIDENCE/'logs'/(name+'.stderr')
    item=dict(name=name,command=list(map(str,command)),cwd=str(cwd),wall_limit=wall,cpu_limit=cpu,
        cpu_limit_note='RLIMIT_CPU applies per process; aggregate child CPU checked at completion',
        known_terminated=False,returncode=None,failure=None)
    record['stages'].append(item)
    started=time.monotonic();before=resource.getrusage(resource.RUSAGE_CHILDREN);child=None
    try:
        with out.open('xb') as stdout,err.open('xb') as stderr:
            child=subprocess.Popen(item['command'],cwd=cwd,env=ENV,stdin=subprocess.DEVNULL,
                stdout=stdout,stderr=stderr,start_new_session=True,preexec_fn=limits)
            item['pid']=child.pid
            while True:
                guard()
                if child.poll() is not None:
                    need(not members(child.pid),'Live descendants after stage exit')
                    item['known_terminated']=True;break
                if time.monotonic()-started>=wall:raise TimeoutError(name+' wall limit')
                try:child.wait(timeout=.5)
                except subprocess.TimeoutExpired:pass
    except BaseException as exc:item['failure']=repr(exc)
    finally:
        if child is not None:
            if child.poll() is None or not item['known_terminated']:
                item['known_terminated']=terminate(child)
            item['returncode']=child.poll()
        after=resource.getrusage(resource.RUSAGE_CHILDREN)
        item.update(wall_seconds=time.monotonic()-started,
            cpu_seconds=after.ru_utime+after.ru_stime-before.ru_utime-before.ru_stime)
        jsave(EVIDENCE/'logs'/(name+'.json'),item)
    need(item['known_terminated'] and item['returncode']==0 and not item['failure'] and item['cpu_seconds']<=cpu,'Stage failed '+name)
    print('Completed '+name,file=sys.stderr,flush=True)

def unpack_source(archive,build):
    total=0;seen=set()
    with tarfile.open(archive,'r:') as tar:
        for item in tar:
            p=PurePosixPath(item.name)
            need(not p.is_absolute() and '..' not in p.parts and p.parts and p.parts[0] in ('src','LICENSE'),'Source archive path')
            need(item.name not in seen,'Duplicate archive entry');seen.add(item.name)
            dest=build.joinpath(*p.parts)
            if item.isdir():dest.mkdir(exist_ok=True)
            else:
                need(item.isfile() and 0<=item.size<=32*MiB,'Source regular file')
                total+=item.size;need(total<=200*MiB,'Expanded source bound')
                dest.parent.mkdir(exist_ok=True,parents=True)
                with tar.extractfile(item) as source,dest.open('xb') as target:shutil.copyfileobj(source,target)
                dest.chmod(item.mode&0o777)
            if len(seen)%128==0:guard()
    return dict(archive_sha256=digest(archive),entries=len(seen),expanded_bytes=total)

def inventory(path):
    return {p.relative_to(path).as_posix():dict(size=p.stat().st_size,sha256=digest(p))
        for p in sorted(path.rglob('*')) if p.is_file()}

def emit(record):
    jsave(EVIDENCE/'result.json',record)
    jsave(EVIDENCE/'manifest.json',inventory(EVIDENCE))
    class BoundedWriter:
        def __init__(self):self.count=0
        def write(self,data):
            need(time.monotonic()-START<2100,'Retrieval wall limit')
            self.count+=len(data);need(self.count<=WIRE_CAP,'Evidence wire cap')
            return sys.stdout.buffer.write(data)
        def flush(self):sys.stdout.buffer.flush()
    with tarfile.open(fileobj=BoundedWriter(),mode='w|gz',compresslevel=1,format=tarfile.PAX_FORMAT) as tar:
        for p in sorted(EVIDENCE.rglob('*')):
            if p.is_file():
                st=p.lstat();need(stat.S_ISREG(st.st_mode),'Only regular streamed evidence')
                info=tarfile.TarInfo(p.relative_to(EVIDENCE).as_posix())
                info.size=st.st_size;info.mode=0o600;info.uid=info.gid=0;info.uname=info.gname='';info.mtime=0
                with p.open('rb') as source:tar.addfile(info,source)
    sys.stdout.buffer.flush()

def main():
    os.umask(0o077)
    need(os.getuid()==1000 and Path.home()==Path('/home/ubuntu') and platform.node()=='ip-172-31-47-234','Authorized host identity')
    raw=sys.stdin.buffer.read(4*MiB+1);need(len(raw)<=4*MiB,'Payload wire cap')
    payload,files=decode_payload(raw)
    need(digest(STOCK)==STOCK_SHA and not STOCK.is_symlink(),'Pinned stock binary')
    need(digest(SOURCE/'src/REAXFF/fix_qeq_reaxff.cpp')==UPSTREAM_SHA,'Pinned upstream implementation')
    need(digest(SOURCE/'src/REAXFF/fix_qeq_reaxff.h')==HEADER_SHA,'Pinned upstream header')
    head=subprocess.run(['git','-C',str(SOURCE),'rev-parse','HEAD'],capture_output=True,text=True,timeout=5,check=True).stdout.strip()
    need(head==COMMIT,'Pinned source revision')
    need(shutil.disk_usage(ROOT.parent).free>=CAPTURE_CAP+FREE_FLOOR+400*MiB,'Initial disk headroom')
    ROOT.mkdir(mode=0o700);EVIDENCE.mkdir();(EVIDENCE/'logs').mkdir();(EVIDENCE/'inputs').mkdir();(ROOT/'build').mkdir()
    for name,data in files.items():write(EVIDENCE/'inputs'/name,data)
    jsave(EVIDENCE/'protocol.json',payload['protocol'])
    record=dict(status='STARTED',namespace=str(ROOT),utc_started=datetime.now(timezone.utc).isoformat(),
        payload_sha256=hashlib.sha256(raw).hexdigest(),stages=[],stock_sha256=STOCK_SHA,
        source_commit=head,limits=dict(evidence_bytes=CAPTURE_CAP,build_bytes=BUILD_CAP,free_floor_bytes=FREE_FLOOR),
        source_steps=1016,window=list(range(997,1017)),source_processes_started=0,old_paths_modified=False)
    jsave(EVIDENCE/'intent.json',record)
    def interrupted(signum,frame):raise InterruptedError('Remote signal '+str(signum))
    for sig in (signal.SIGHUP,signal.SIGTERM,signal.SIGINT):signal.signal(sig,interrupted)
    try:
        build=ROOT/'build';archive=build/'source.tar'
        run_stage('source-archive',['git','-C',str(SOURCE),'archive','--format=tar',COMMIT,'src','LICENSE'],ROOT,record,60,60,archive)
        record['source_archive']=unpack_source(archive,build)
        need(digest(build/'src/REAXFF/fix_qeq_reaxff.cpp')==UPSTREAM_SHA and digest(build/'src/REAXFF/fix_qeq_reaxff.h')==HEADER_SHA,'Archived QEq identity')
        for name in ('fix_qeq_reaxff_export.cpp','fix_qeq_reaxff_export.h'):write(build/'src/REAXFF'/name,files[name])
        record['makefile_serial_sha256']=digest(build/'src/MAKE/Makefile.serial')
        run_stage('enable-reaxff',['make','-C',str(build/'src'),'yes-REAXFF'],build,record,60,60)
        run_stage('build-serial',['make','-C',str(build/'src'),'-j4','serial'],build,record,900,3000)
        exported=build/'src/lmp_serial';need(exported.is_file(),'Compiled exporter exists')
        record['new_binary']=dict(path=str(exported),size=exported.stat().st_size,sha256=digest(exported))
        need(shutil.disk_usage(ROOT).free>=CAPTURE_CAP+FREE_FLOOR,'Post-build capture headroom')
        for arm,binary in [('stock',STOCK),('exporter',exported)]:
            work=EVIDENCE/arm;work.mkdir()
            for name in ('data.water','qeq_ff.water','LICENSE'):write(work/name,files[name])
            write(work/'in.window',files[arm+'.in'])
            record['source_processes_started']+=1
            run_stage(arm,[str(binary),'-in','in.window','-log','log.lammps'],work,record,420,420)
            if arm=='stock':need('Loop time of' in (work/'log.lammps').read_text(),'Completed stock run')
        need(digest(STOCK)==STOCK_SHA and digest(SOURCE/'src/REAXFF/fix_qeq_reaxff.cpp')==UPSTREAM_SHA,'Old source/binary post-check')
        outputs={p.name for p in (EVIDENCE/'exporter').glob('*.wqeq')}
        need(outputs=={'waferqeq_1_'+str(k)+'.wqeq' for k in range(997,1017)},'Exact20operator window')
        need((EVIDENCE/'stock/state.dump').read_bytes()==(EVIDENCE/'exporter/state.dump').read_bytes(),'Matched observable stock/exporter state bytes')
        record['status']='PASS_SOURCE_EXECUTION_AND_MATCHED_STATES'
    except BaseException as exc:
        import traceback
        record.update(status='FAIL_PRESERVED',failure=repr(exc),traceback=traceback.format_exc())
    record.update(wall_seconds=time.monotonic()-START,utc_finished=datetime.now(timezone.utc).isoformat(),
        evidence_bytes=tree_size(EVIDENCE)[0],free_bytes=shutil.disk_usage(ROOT).free)
    emit(record)
    return 0 if record['status']=='PASS_SOURCE_EXECUTION_AND_MATCHED_STATES' else 2

if __name__=='__main__':raise SystemExit(main())
