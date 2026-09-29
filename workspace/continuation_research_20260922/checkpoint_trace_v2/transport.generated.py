"""Scoped transport for a single compile-only SCA2027 AWS experiment."""
import argparse, hashlib, io, json, shlex, shutil, subprocess, tarfile, time
from pathlib import Path, PurePosixPath
HERE=Path(__file__).resolve().parent
SSH=[r'C:/Windows/System32/OpenSSH/ssh.exe','-i',r'C:/Users/eyupa/Desktop/crbrs.pem','-o','BatchMode=yes','-o','StrictHostKeyChecking=yes','-o','HostKeyAlias=13.48.56.68','-o','ConnectionAttempts=1','-o','ConnectTimeout=10','-o','ServerAliveInterval=15','-o','ServerAliveCountMax=2','ubuntu@13.60.34.91']
SUPPORT=Path(r'C:/Users/eyupa/Documents/Cerebras 2/continuation_research_20260915/ordinary_specialization_v1/compile-v1/retrieved/process_support.py')
SUPPORT_SHA='f94f8faf1f12eed38b87b6f596a7e760d8e20007ae61084feabb8efed5d03fc2'
GUARD_SHA='bff325b489fb89b08be88da4b1449e1fc4e8952556f77cfa5fcff39e49d7dc83'

def sha_bytes(data):return hashlib.sha256(data).hexdigest()
def sha(path):return sha_bytes(path.read_bytes())
def require(ok,msg):
    if not ok:raise ValueError(msg)
def save(path,value):
    with path.open('x',encoding='utf8') as f:json.dump(value,f,indent=2)
def run_remote(code,data=b'',timeout=60):
    return subprocess.run(SSH+['/usr/bin/python3 -c '+shlex.quote(code)],input=data,capture_output=True,timeout=timeout)
def guard_prior():
    verified=json.loads((HERE/'prior_job_review_v1/result.json').read_text(encoding='utf8'))
    require(verified['status']=='PASS_PRIOR_JOB_COMPLETE_CUSTODY','Verified prior custody')
    job=verified['job'];receipt=verified['receipt_sha256']
    require(job=='resident-clockfix50x30-threads1-runtime-v1-20260916' and receipt=='73d7024d2663c1c992ef72f5336ea9302a7b811a44e01e947bf04ef2c92f6c2e','Exact completed prior job')
    code='''import hashlib,json,subprocess
from pathlib import Path, PurePosixPath
assert Path('/sys/devices/virtual/dmi/id/board_asset_tag').read_text().strip()=='i-05427334d0e0bf830'
guard=['sudo','-n','/usr/bin/python3','/opt/waferqeq-vm-guard/v1/guard.py']
assert hashlib.sha256(Path(guard[-1]).read_bytes()).hexdigest()==GUARD_SHA
def call(args):return json.loads(subprocess.check_output(guard+args,timeout=30))
state=call(['--dry-run','status']);j=state['state']['jobs'][JOB]
assert all(k==JOB or v['phase']=='received' for k,v in state['state']['jobs'].items())
assert j['phase'] in ('awaiting_results','received')
assert hashlib.sha256(Path('/home/ubuntu/qeq-resident-pcg-clockfix50x30-threads1-20260916-runtime-v1/retrieval-manifest.json').read_bytes()).hexdigest()==RECEIPT
if j['phase']=='received':assert j['receipt_sha256']==RECEIPT
else:
    try:ack=call(['received',JOB,'--receipt',RECEIPT])
    finally:disarmed=call(['cancel'])
if j['phase']=='received':disarmed=call(['cancel'])
assert disarmed['state']['jobs'][JOB]['phase']=='received' and not disarmed['state']['requested']
print(json.dumps({'status':'PASS_PRIOR_RESULTS_ACKNOWLEDGED_SHUTDOWN_DISARMED','before':state,'after':disarmed}))
'''
    code='GUARD_SHA='+repr(GUARD_SHA)+'\nJOB='+repr(job)+'\nRECEIPT='+repr(receipt)+'\n'+code
    result=run_remote(code,timeout=100)
    out=HERE/'prior_job_review_v1/guard_ack.json'
    save(out,dict(returncode=result.returncode,stdout=result.stdout.decode(),stderr=result.stderr.decode()))
    require(result.returncode==0,'Prior acknowledgement failed; inspect guard_ack.json')
    print(json.loads(result.stdout)['status'])

def prepare(version):
    require(version in ('v1','v2','v3'),'Explicit bounded version')
    out=HERE/('compile-'+version);out.mkdir()
    candidate=HERE/('candidate-selected-'+version)
    cm=json.loads((candidate/'manifest.json').read_text(encoding='utf8'))
    require(cm['stub_grid_must_never_run'] is True and cm['compiler_invocations']==0,'Source-only selected candidate')
    require(sha(SUPPORT)==SUPPORT_SHA,'Exact process containment helper')
    package=out/'package';package.mkdir()
    shutil.copytree(candidate/'source',package/'source')
    shutil.copyfile(candidate/'manifest.json',package/'candidate-manifest.json')
    for src,dst in [(SUPPORT,'process_support.py'),(HERE/'remote_compile.py','remote_compile.py')]:shutil.copyfile(src,package/dst)
    namespace='/home/ubuntu/qeq-checkpoint-trace2-selected-20260922-compile-'+version
    manifest=dict(schema='sca-selected-compile-package-v1',job='qeq-checkpoint-trace2-selected-compile-'+version+'-20260922',namespace=namespace,compile_seconds=240,runtime_sessions=0,candidate_manifest_sha256=sha(package/'candidate-manifest.json'),files={})
    for p in sorted(package.rglob('*')):
        if p.is_file():manifest['files'][p.relative_to(package).as_posix()]=dict(bytes=p.stat().st_size,sha256=sha(p))
    save(package/'package-manifest.json',manifest)
    archive=out/'package.tar.gz'
    with tarfile.open(archive,'w:gz') as t:
        for p in sorted(package.rglob('*')):
            if p.is_file():t.add(p,arcname=p.relative_to(package).as_posix(),recursive=False)
    require(archive.stat().st_size<64*1024**2,'Bounded upload')
    save(out/'intent.json',dict(namespace=namespace,job=manifest['job'],candidate_manifest_sha256=manifest['candidate_manifest_sha256'],package_manifest_sha256=sha(package/'package-manifest.json'),archive_sha256=sha(archive),archive_bytes=archive.stat().st_size,compiler_seconds=240,runtime_sessions=0,existing_instance='i-05427334d0e0bf830'))
    print(json.dumps(json.loads((out/'intent.json').read_text()),indent=2))

def launch(version):
    out=HERE/('compile-'+version);intent=json.loads((out/'intent.json').read_text())
    require(not (out/'transport.json').exists() and not (out/'launch-attempt.json').exists(),'Never relaunch existing attempt')
    payload=(out/'package.tar.gz').read_bytes();require(sha_bytes(payload)==intent['archive_sha256'],'Upload binding')
    bootstrap='''import hashlib,io,json,os,sys,tarfile
from pathlib import Path, PurePosixPath
assert Path('/sys/devices/virtual/dmi/id/board_asset_tag').read_text().strip()=='i-05427334d0e0bf830'
root=Path(NAMESPACE)
assert root.parent==Path('/home/ubuntu') and root.name.startswith('qeq-checkpoint-trace2-selected-') and not root.exists()
raw=sys.stdin.buffer.read(64*1024**2+1)
assert len(raw)<=64*1024**2 and hashlib.sha256(raw).hexdigest()==ARCHIVE_SHA
with tarfile.open(fileobj=io.BytesIO(raw),mode='r:gz') as t:
    members=t.getmembers();names=[m.name for m in members]
    assert len(names)==len(set(names)) and len(names)<2000 and sum(m.size for m in members)<128*1024**2
    assert all(m.isfile() and not Path(m.name).is_absolute() and '..' not in Path(m.name).parts for m in members)
    root.mkdir(mode=0o700)
    for m in members:
        p=root/m.name;p.parent.mkdir(parents=True,exist_ok=True)
        with p.open('xb') as f:f.write(t.extractfile(m).read())
assert hashlib.sha256((root/'package-manifest.json').read_bytes()).hexdigest()==MANIFEST_SHA
os.chdir(root)
os.execv('/usr/bin/python3',['/usr/bin/python3','-B',str(root/'remote_compile.py')])
'''
    code='NAMESPACE='+repr(intent['namespace'])+'\nARCHIVE_SHA='+repr(intent['archive_sha256'])+'\nMANIFEST_SHA='+repr(intent['package_manifest_sha256'])+'\n'+bootstrap
    (out/'bootstrap.py').write_text(code,encoding='utf8')
    save(out/'launch-attempt.json',dict(start_epoch=time.time(),intent_sha256=sha(out/'intent.json'),bootstrap_sha256=sha(out/'bootstrap.py')))
    start=time.time()
    try:
        r=run_remote(code,payload,timeout=600)
        (out/'ssh.stdout.txt').write_bytes(r.stdout);(out/'ssh.stderr.txt').write_bytes(r.stderr)
        record=dict(returncode=r.returncode,wall_seconds=time.time()-start,ssh_timed_out=False)
    except subprocess.TimeoutExpired as e:
        (out/'ssh.stdout.txt').write_bytes(e.stdout or b'');(out/'ssh.stderr.txt').write_bytes(e.stderr or b'')
        record=dict(returncode=None,wall_seconds=time.time()-start,ssh_timed_out=True,remote_termination='UNKNOWN_MUST_CHECK')
    save(out/'transport.json',record);print(json.dumps(record))

def retrieve(version):
    out=HERE/('compile-'+version);intent=json.loads((out/'intent.json').read_text())
    # Only retrieves a completed archive; no execution and no guard mutation here.
    code='''import hashlib,json,sys
from pathlib import Path, PurePosixPath
root=Path(NAMESPACE);p=root/'result.tar.gz'
assert p.is_file() and not p.is_symlink() and p.stat().st_size<512*1024**2
sys.stdout.buffer.write(p.read_bytes())
'''
    r=run_remote('NAMESPACE='+repr(intent['namespace'])+'\n'+code,timeout=120)
    require(r.returncode==0,'Archive unavailable: '+r.stderr.decode())
    completion=[]
    for line in (out/'ssh.stdout.txt').read_text(encoding='utf8').splitlines():
        try:item=json.loads(line)
        except ValueError:continue
        if isinstance(item,dict) and 'archive_sha256' in item:completion.append(item)
    require(len(completion)==1 and completion[0]['job']==intent['job'],'One exact terminal runner receipt')
    completion=completion[0]
    require(sha_bytes(r.stdout)==completion['archive_sha256'],'Archive matches completed runner hash')
    archive=out/'result.tar.gz'
    with archive.open('xb') as f:f.write(r.stdout)
    with tarfile.open(archive,'r:gz') as t:
        members=t.getmembers();names=[m.name for m in members]
        require(len(names)==len(set(names)) and len(names)<5000,'Closed safe archive inventory')
        require(all(m.isfile() and ':' not in m.name and chr(92) not in m.name and not PurePosixPath(m.name).is_absolute() and '..' not in PurePosixPath(m.name).parts and str(PurePosixPath(m.name))==m.name for m in members),'Regular canonical archive paths')
        require(sum(m.size for m in members)<512*1024**2,'Bounded extraction')
        receipt_raw=t.extractfile('retrieval-manifest.json').read();receipt=json.loads(receipt_raw)
        require(sha_bytes(receipt_raw)==completion['receipt_sha256'],'Receipt matches completed runner hash')
        require(receipt['job']==intent['job'] and receipt['namespace']==intent['namespace'] and receipt['candidate_manifest_sha256']==intent['candidate_manifest_sha256'],'Receipt exact job')
        require(set(names)==set(receipt['files'])|{'retrieval-manifest.json'},'Closed retrieved inventory')
        dest=out/'retrieved';dest.mkdir()
        for m in members:
            raw=t.extractfile(m).read()
            if m.name!='retrieval-manifest.json':require(len(raw)==receipt['files'][m.name]['bytes'] and sha_bytes(raw)==receipt['files'][m.name]['sha256'],'Output bytes: '+m.name)
            p=dest/m.name;p.parent.mkdir(parents=True,exist_ok=True)
            with p.open('xb') as f:f.write(raw)
    operation=json.loads((dest/'operation.json').read_text())
    result=dict(status='PASS_COMPLETE_RETRIEVAL',files=len(receipt['files']),receipt_sha256=sha_bytes(receipt_raw),archive_sha256=sha(archive),operation=operation)
    save(out/'retrieval.json',result);print(json.dumps(result,indent=2))

def acknowledge(version):
    out=HERE/('compile-'+version);intent=json.loads((out/'intent.json').read_text())
    custody=json.loads((out/'retrieval.json').read_text());operation=custody['operation']
    require(custody['status']=='PASS_COMPLETE_RETRIEVAL' and operation['known_terminated'] and operation['guard_completion_confirmed'] and not operation['guard_unresolved'],'Complete custody and confirmed job finish')
    require(operation['runtime_sessions']==0 and operation['scientific_entrypoints']==0,'Compile only')
    receipt=out/'retrieved/retrieval-manifest.json'
    require(sha(receipt)==custody['receipt_sha256'],'Verified receipt remains unchanged')
    for rel,pin in json.loads(receipt.read_text())['files'].items():
        f=out/'retrieved'/rel
        require(f.is_file() and not f.is_symlink() and f.stat().st_size==pin['bytes'] and sha(f)==pin['sha256'],'Retained output unchanged')
    code="""import hashlib,json,subprocess
from pathlib import Path
assert Path('/sys/devices/virtual/dmi/id/board_asset_tag').read_text().strip()=='i-05427334d0e0bf830'
g=['sudo','-n','/usr/bin/python3','/opt/waferqeq-vm-guard/v1/guard.py']
assert hashlib.sha256(Path(g[-1]).read_bytes()).hexdigest()==GUARD_SHA
def call(a):return json.loads(subprocess.check_output(g+a,timeout=30))
before=call(['--dry-run','status']);j=before['state']['jobs'][JOB]
assert all(k==JOB or v['phase']=='received' for k,v in before['state']['jobs'].items())
assert j['phase']=='awaiting_results'
assert hashlib.sha256((Path(NAMESPACE)/'retrieval-manifest.json').read_bytes()).hexdigest()==RECEIPT
try:ack=call(['received',JOB,'--receipt',RECEIPT])
finally:after=call(['cancel'])
assert after['state']['jobs'][JOB]['phase']=='received' and not after['state']['requested']
assert {k:v for k,v in after['state']['jobs'].items() if k!=JOB}=={k:v for k,v in before['state']['jobs'].items() if k!=JOB}
print(json.dumps({'status':'PASS_RESULTS_RECEIVED_SHUTDOWN_DISARMED','before':before,'after':after}))
"""
    code='GUARD_SHA='+repr(GUARD_SHA)+'\nJOB='+repr(intent['job'])+'\nNAMESPACE='+repr(intent['namespace'])+'\nRECEIPT='+repr(custody['receipt_sha256'])+'\n'+code
    r=run_remote(code,timeout=100)
    save(out/'guard_ack.json',dict(returncode=r.returncode,stdout=r.stdout.decode(),stderr=r.stderr.decode()))
    require(r.returncode==0,'Guard acknowledgement failed')
    print(json.loads(r.stdout)['status'])

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('action',choices=['close-prior','prepare','launch','retrieve','acknowledge']);p.add_argument('--version',default='v1');a=p.parse_args()
    require(a.version in ('v1','v2','v3'),'Explicit bounded version')
    if a.action=='close-prior':guard_prior()
    else:globals()[a.action](a.version)
