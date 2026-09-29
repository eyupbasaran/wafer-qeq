"""Package or launch one reviewed tiny prototype; never retries or overwrites."""
import argparse,datetime,hashlib,io,json,shlex,subprocess,tarfile,time
from pathlib import Path,PurePosixPath
HERE=Path(__file__).resolve().parent
REMOTE='/home/ubuntu/qeq-halo-concurrent-20260910-v1'
DEADLINE=datetime.datetime(2026,9,10,5,0,tzinfo=datetime.timezone.utc).timestamp()

def digest(b):return hashlib.sha256(b).hexdigest()

def prepare():
 target=HERE/'package-v1';target.mkdir()
 sources={str(p.relative_to(HERE)).replace('\\','/'):p for p in (HERE/'device').rglob('*') if p.is_file()}
 assert 'device/layout_halo.csl' in sources and 'device/pe_halo.csl' in sources
 for name in ['simulator_driver.py','remote_runner.py']:sources[name]=HERE/name
 sources['toy-fixture.json']=HERE.parents[1]/'halo_transport_prototype_20260909/paired_spmv_v1/host/evidence-v1/spmv-fixture.json'
 manifest={'scope':'Tiny paired device CSR SpMV with bit-cut concurrent-enabled transport; no speedup or water solver','deadline_utc':DEADLINE,'files':{}}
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
 assert time.time()+650<DEADLINE,'Insufficient time before overnight deadline'
 package=HERE/'package-v1/package.tar.gz';raw=package.read_bytes()
 identity=json.loads((HERE/'package-v1/identity.json').read_text())
 assert identity==dict(bytes=len(raw),sha256=digest(raw))
 capture=HERE/'launch-v1';capture.mkdir()
 # Bootstrap does not invoke a shell, packaged script, or compiler before all
 # archive paths and exact bytes have been checked in memory.
 code=f'''
import hashlib,io,json,os,socket,subprocess,sys,tarfile,time
from pathlib import Path,PurePosixPath
raw=sys.stdin.buffer.read()
assert len(raw)=={len(raw)} and hashlib.sha256(raw).hexdigest()=={digest(raw)!r}
root=Path({REMOTE!r});assert os.getuid()==1000 and not root.exists()
assert socket.gethostname()=='ip-172-31-47-234'
assert time.time()+600<{DEADLINE!r},'Insufficient remote deadline margin'
t=tarfile.open(fileobj=io.BytesIO(raw),mode='r:gz');members=t.getmembers();seen=set()
for m in members:
 p=PurePosixPath(m.name)
 assert m.isfile() and not p.is_absolute() and '..' not in p.parts and m.name not in seen
 seen.add(m.name)
os.umask(0o077);root.mkdir(mode=0o700)
for m in members:
 p=root/m.name;p.parent.mkdir(parents=True,exist_ok=True)
 with p.open('xb') as f:f.write(t.extractfile(m).read())
with (root/'bootstrap.stdout').open('xb') as out,(root/'bootstrap.stderr').open('xb') as err:
 result=subprocess.run(['python3','-B',str(root/'remote_runner.py')],cwd=root,stdout=out,stderr=err,timeout=550)
assert result.returncode==0
files=[p for p in root.rglob('*') if p.is_file() and 'tmp' not in p.relative_to(root).parts]
manifest={{str(p.relative_to(root)):dict(bytes=p.stat().st_size,sha256=hashlib.sha256(p.read_bytes()).hexdigest()) for p in files}}
with (root/'retrieval_manifest.json').open('x') as f:json.dump(manifest,f,indent=2)
with tarfile.open(fileobj=sys.stdout.buffer,mode='w|gz') as archive:
 for p in sorted(files):archive.add(p,arcname=str(p.relative_to(root)),recursive=False)
 archive.add(root/'retrieval_manifest.json',arcname='retrieval_manifest.json',recursive=False)
'''
 args=['ssh','-i','C:/Users/eyupa/Desktop/crbrs.pem','-o','BatchMode=yes','-o','StrictHostKeyChecking=yes',
       '-o','ConnectionAttempts=1','-o','ConnectTimeout=15','ubuntu@13.48.56.68','python3 -u -c '+shlex.quote(code)]
 with (capture/'intent.json').open('x') as f:json.dump(dict(command=args,package_identity=identity,retry=False),f,indent=2)
 with (capture/'returned.tar.gz').open('xb') as out,(capture/'stderr.txt').open('xb') as err:
  p=subprocess.Popen(args,stdin=subprocess.PIPE,stdout=out,stderr=err)
  try:p.communicate(raw,timeout=600)
  except subprocess.TimeoutExpired:p.kill();p.communicate();raise
 with (capture/'status.json').open('x') as f:json.dump(dict(returncode=p.returncode),f)
 assert p.returncode==0,'SSH/bootstrap failed; preserved, no retry'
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
