"""Package or launch one reviewed tiny prototype; never retries or overwrites."""
import argparse,datetime,hashlib,io,json,shlex,subprocess,tarfile,time
from pathlib import Path,PurePosixPath
HERE=Path(__file__).resolve().parent
REMOTE='/home/ubuntu/qeq-device-row-tree-20260910-v1'
DEADLINE=datetime.datetime(2026,9,10,4,45,tzinfo=datetime.timezone.utc).timestamp()
START_CUTOFF=datetime.datetime(2026,9,10,4,30,tzinfo=datetime.timezone.utc).timestamp()

def digest(b):return hashlib.sha256(b).hexdigest()

def prepare():
 target=HERE/'package-v1';target.mkdir()
 sources={str(p.relative_to(HERE)).replace('\\','/'):p for p in (HERE/'device').rglob('*') if p.is_file()}
 assert 'device/layout_halo.csl' in sources and 'device/pe_row_tree.csl' in sources
 for name in ['simulator_driver.py','remote_runner.py','elf_gate.py','model.py','PLAN.md']:sources[name]=HERE/name
 sources['fixture.json']=HERE/'host/evidence-v1/manifest.json'
 sources['arrays.npz']=HERE/'host/evidence-v1/arrays.npz'
 manifest={'scope':'Four fixed source-row explicit FP32 product/pairwise-tree/sequential-prefix arithmetic replays on2x2PE,two identical poison-reset epochs. No native2D/globalstopping/fullHq/solver/performance/physical-device claim.','deadline_utc':DEADLINE,'files':{}}
 blob=io.BytesIO()
 with tarfile.open(fileobj=blob,mode='w:gz') as t:
  for name,p in sorted(sources.items()):
   raw=p.read_bytes();manifest['files'][name]=dict(bytes=len(raw),sha256=digest(raw))
   member=tarfile.TarInfo(name);member.size=len(raw);member.mode=0o600
   t.addfile(member,io.BytesIO(raw))
  raw=json.dumps(manifest,indent=2).encode();m=tarfile.TarInfo('package_manifest.json');m.size=len(raw);m.mode=0o600;t.addfile(m,io.BytesIO(raw))
 raw=blob.getvalue()
 with (target/'package.tar.gz').open('xb') as f:f.write(raw)
 with (target/'manifest.json').open('x') as f:json.dump(manifest,f,indent=2)
 with (target/'identity.json').open('x') as f:json.dump(dict(bytes=len(raw),sha256=digest(raw)),f,indent=2)
 print(json.dumps(dict(bytes=len(raw),sha256=digest(raw),file_count=len(sources))))

def launch():
 assert time.time()<START_CUTOFF,'No new device operation after04:30UTC'
 assert time.time()+500<DEADLINE,'Insufficient time before wrap deadline'
 package=HERE/'package-v1/package.tar.gz';raw=package.read_bytes()
 identity=json.loads((HERE/'package-v1/identity.json').read_text())
 assert identity==dict(bytes=len(raw),sha256=digest(raw))
 capture=HERE/'launch-v1';capture.mkdir()
 # Bootstrap does not invoke a shell, packaged script, or compiler before all
 # archive paths and exact bytes have been checked in memory.
 code=f'''
import hashlib,io,json,os,signal,socket,stat,subprocess,sys,tarfile,time
from pathlib import Path,PurePosixPath
raw=sys.stdin.buffer.read()
assert len(raw)=={len(raw)} and hashlib.sha256(raw).hexdigest()=={digest(raw)!r}
root=Path({REMOTE!r});assert os.getuid()==1000 and not root.exists()
assert socket.gethostname()=='ip-172-31-47-234'
assert time.time()<{START_CUTOFF!r},'Remote start cutoff reached'
assert time.time()+450<{DEADLINE!r},'Insufficient remote deadline margin'
print('Authenticated package received; beginning fresh four-row arithmetic replay.',file=sys.stderr,flush=True)
t=tarfile.open(fileobj=io.BytesIO(raw),mode='r:gz');members=t.getmembers();seen=set()
for m in members:
 p=PurePosixPath(m.name)
 assert m.isfile() and not p.is_absolute() and '..' not in p.parts and m.name not in seen
 seen.add(m.name)
os.umask(0o077);root.mkdir(mode=0o700)
for m in members:
 p=root/m.name;p.parent.mkdir(parents=True,exist_ok=True)
 with p.open('xb') as f:f.write(t.extractfile(m).read())
runner_status={{'outer_timeout':False,'forced_kill':False}}
with (root/'bootstrap.stdout').open('xb') as out,(root/'bootstrap.stderr').open('xb') as err:
 runner_process=subprocess.Popen(['python3','-B',str(root/'remote_runner.py')],cwd=root,stdout=out,stderr=err,start_new_session=True)
 try:runner_process.wait(timeout=330)
 except subprocess.TimeoutExpired:
  runner_status['outer_timeout']=True
  try:os.killpg(runner_process.pid,signal.SIGTERM)
  except ProcessLookupError:pass
  try:runner_process.wait(timeout=30)
  except subprocess.TimeoutExpired:
   runner_status['forced_kill']=True
   try:os.killpg(runner_process.pid,signal.SIGKILL)
   except ProcessLookupError:pass
   runner_process.wait(timeout=10)
runner_status['returncode']=runner_process.returncode
with (root/'bootstrap-runner-status.json').open('x') as f:json.dump(runner_status,f,indent=2)
print('Bounded runner returned; beginning evidence inventory.',file=sys.stderr,flush=True)
signal.alarm(60)
def sha_file(path):
 h=hashlib.sha256()
 with path.open('rb') as handle:
  for block in iter(lambda:handle.read(4*1024*1024),b''):h.update(block)
 return h.hexdigest()
all_files=sorted(p for p in root.rglob('*') if p.is_file() and 'tmp' not in p.relative_to(root).parts)
inventory={{}};files=[];total=0
for path in all_files:
 assert not path.is_symlink() and stat.S_ISREG(path.lstat().st_mode),'Nonregular retrieval path'
 name=str(path.relative_to(root));size=path.stat().st_size
 reason='trace_preserved_remote' if 'simfab_traces' in path.relative_to(root).parts else 'file_size_limit' if size>32*1024*1024 else 'total_size_limit' if total+size>256*1024*1024 else None
 inventory[name]=dict(bytes=size,sha256=sha_file(path),returned=reason is None,exclusion_reason=reason)
 if reason is None:files.append(path);total+=size
with (root/'preserved_inventory.json').open('x') as f:json.dump(dict(files=inventory,returned_bytes=total,no_cleanup=True),f,indent=2)
files.append(root/'preserved_inventory.json')
manifest={{str(p.relative_to(root)):dict(bytes=p.stat().st_size,sha256=sha_file(p)) for p in files}}
with (root/'retrieval_manifest.json').open('x') as f:json.dump(manifest,f,indent=2)
with tarfile.open(fileobj=sys.stdout.buffer,mode='w|gz') as archive:
 for p in sorted(files+[root/'retrieval_manifest.json']):
  name=str(p.relative_to(root));size=p.stat().st_size
  m=tarfile.TarInfo(name);m.size=size;m.mode=0o600
  with p.open('rb') as handle:archive.addfile(m,handle)
sys.stdout.buffer.flush();signal.alarm(0)
print('Evidence stream complete.',file=sys.stderr,flush=True)
'''
 args=['ssh','-i','C:/Users/eyupa/Desktop/crbrs.pem','-o','BatchMode=yes','-o','StrictHostKeyChecking=yes',
       '-o','ConnectionAttempts=1','-o','ConnectTimeout=15','-o','ServerAliveInterval=10','-o','ServerAliveCountMax=2','ubuntu@13.48.56.68','python3 -B -u -c '+shlex.quote(code)]
 with (capture/'intent.json').open('x') as f:json.dump(dict(command=args,package_identity=identity,retry=False),f,indent=2)
 status={'timeout':False,'termination_error':None};start=time.monotonic()
 with (capture/'returned.tar.gz').open('xb') as out,(capture/'stderr.txt').open('xb') as err,package.open('rb') as inp:
  p=subprocess.Popen(args,stdin=inp,stdout=out,stderr=err)
  try:p.wait(timeout=450)
  except subprocess.TimeoutExpired:
   status['timeout']=True
   try:p.kill();p.wait(timeout=10)
   except BaseException as exc:status['termination_error']=repr(exc)
  status.update(returncode=p.returncode,elapsed_seconds=time.monotonic()-start)
 with (capture/'status.json').open('x') as f:json.dump(status,f)
 assert p.returncode==0 and not status['timeout'] and status['termination_error'] is None,'SSH/bootstrap failed; preserved, no retry'
 dest=HERE/'device-evidence-v1';dest.mkdir()
 with tarfile.open(capture/'returned.tar.gz','r:gz') as t:
  members=t.getmembers();seen=set()
  for m in members:
   name=PurePosixPath(m.name)
   assert m.isfile() and not name.is_absolute() and '..' not in name.parts and m.name not in seen
   seen.add(m.name)
  manifest=json.load(t.extractfile('retrieval_manifest.json'))
  assert seen==set(manifest)|{'retrieval_manifest.json'}
  for m in members:
   data=t.extractfile(m).read()
   if m.name!='retrieval_manifest.json':assert manifest[m.name]==dict(bytes=len(data),sha256=digest(data))
   target=dest/m.name;target.parent.mkdir(parents=True,exist_ok=True)
   with target.open('xb') as f:f.write(data)
 print((dest/'operation.json').read_text())

if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('mode',choices=['prepare','launch']);a=p.parse_args()
 (prepare if a.mode=='prepare' else launch)()
