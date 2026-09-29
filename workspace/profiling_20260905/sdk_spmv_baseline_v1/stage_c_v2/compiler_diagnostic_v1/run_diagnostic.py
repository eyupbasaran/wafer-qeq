"""Two gated compiler-only diagnostics; never imports or runs an SDK runtime."""
import base64
import hashlib
import io
import json
from pathlib import Path, PurePosixPath
import shlex
import subprocess
import tarfile

HERE = Path(__file__).resolve().parent
V2 = HERE.parent
REMOTE = '/home/ubuntu/qeq-sdk-compiler-diagnostic-20260908-v1'
SDK = '/home/ubuntu/software/cerebras/sdk/cs_sdk'
IMAGE = 'sdk-cbcore-2.10.0-sdk-202604101435-4586d3f0d8.sif'
ASSERTION = 'mlir::Attribute::cast() const [with U = mlir::StringAttr]'


def sha(data):return hashlib.sha256(data).hexdigest()


def write(path,value):
    with Path(path).open('x',encoding='utf-8') as stream:json.dump(value,stream,indent=2,sort_keys=True)


REMOTE_CODE = r'''
import base64,hashlib,io,json,os,pathlib,shutil,signal,socket,subprocess,sys,tarfile,time
def check(ok,msg):
 if not ok:raise ValueError(msg)
def sha(path):
 h=hashlib.sha256()
 with path.open('rb') as f:
  for b in iter(lambda:f.read(1024*1024),b''):h.update(b)
 return h.hexdigest()
def write(path,value):
 with path.open('x') as f:json.dump(value,f,indent=2,sort_keys=True)
raw=sys.stdin.buffer.read();check(hashlib.sha256(raw).hexdigest()==sys.argv[1],'Input bundle differs')
cfg=json.loads(raw);root=pathlib.Path(cfg['root']);sdk=pathlib.Path(cfg['sdk'])
check(socket.gethostname()=='ip-172-31-47-234','Unexpected VM')
check(not root.exists() and not root.is_symlink(),'Diagnostic namespace exists')
check(shutil.disk_usage(root.parent).free>4*1024**3,'Insufficient disk')
check(sha(sdk/'cslc')==cfg['cslc_sha256'] and sha(sdk/cfg['image'])==cfg['image_sha256'],'SDK differs')
old=pathlib.Path(cfg['v2_root'])
check(sha(old/'package_manifest.json')==cfg['v2_manifest_sha256'],'V2 identity differs')
check(sha(old/'logs/compile-candidate.log')==cfg['v2_failure_log_sha256'],'V2 failure differs')
files={}
for name,record in cfg['files'].items():
 p=pathlib.PurePosixPath(name)
 check(p.parts and not p.is_absolute() and '..' not in p.parts and p.as_posix()==name and '\\' not in name and ':' not in name,'Unsafe member')
 b=base64.b64decode(record['base64'],validate=True)
 check(len(b)==record['bytes'] and hashlib.sha256(b).hexdigest()==record['sha256'],'Source bytes differ')
 files[name]=b
root.mkdir(mode=0o700,exist_ok=False)
with (root/'input-bundle.json').open('xb') as f:f.write(raw)
for name,data in files.items():
 p=root/name;p.parent.mkdir(parents=True,exist_ok=True)
 with p.open('xb') as f:f.write(data)
(root/'tmp').mkdir();(root/'logs').mkdir()
os.environ.update(TMPDIR=str(root/'tmp'),APPTAINER_BINDPATH=f'{root}:{root}',SINGULARITY_BINDPATH=f'{root}:{root}',PYTHONDONTWRITEBYTECODE='1',OPENBLAS_NUM_THREADS='1',OMP_NUM_THREADS='1',PATH=str(sdk)+':'+os.environ['PATH'])
results=[]
for i,case in enumerate(cfg['cases']):
 if i and not (results[0]['exit_code']!=0 and cfg['assertion'] in (root/'logs/source-no-routes.log').read_text(errors='replace')):break
 argv=[x.replace('{ROOT}',str(root)) for x in case['argv']]
 cwd=root/case['cwd'];log=root/'logs'/(case['name']+'.log')
 started=time.monotonic();record={'name':case['name'],'argv':argv,'cwd':str(cwd),'compiler_only':True,'automatic_retry':False}
 with log.open('xb') as output:
  proc=subprocess.Popen(argv,cwd=cwd,stdin=subprocess.DEVNULL,stdout=output,stderr=subprocess.STDOUT,start_new_session=True)
  try:record['exit_code']=proc.wait(timeout=180)
  except subprocess.TimeoutExpired:
   record['timeout']=True
   try:os.killpg(proc.pid,signal.SIGTERM)
   except ProcessLookupError:pass
   until=time.monotonic()+10
   while time.monotonic()<until:
    proc.poll()
    try:os.killpg(proc.pid,0)
    except ProcessLookupError:break
    time.sleep(0.2)
   try:os.killpg(proc.pid,signal.SIGKILL)
   except ProcessLookupError:pass
   proc.wait(timeout=10);record['exit_code']=proc.returncode
 record['wall_seconds_custody_only']=time.monotonic()-started;record['log_sha256']=sha(log)
 results.append(record);write(root/'logs'/(case['name']+'.json'),record)
 if record.get('timeout'):break
write(root/'completed.json',{'status':'compiler-diagnostics-finished','cases':results,'sdk_runtime_calls':0,'performance_result':None,'source_bundle_sha256':sys.argv[1]})
inventory={};total=0
for p in sorted(root.rglob('*')):
 rel=p.relative_to(root).as_posix()
 if rel=='tmp' or rel.startswith('tmp/'):continue
 check(not p.is_symlink(),'Symlink in diagnostic evidence')
 if p.is_file():
  total+=p.stat().st_size;check(total<150*1024**2,'Evidence size limit')
  inventory[rel]={'bytes':p.stat().st_size,'sha256':sha(p)}
manifest=(json.dumps({'files':inventory,'excluded':['tmp/**']},indent=2,sort_keys=True)+'\n').encode()
with tarfile.open(fileobj=sys.stdout.buffer,mode='w|gz') as tar:
 for name in inventory:
  data=(root/name).read_bytes();item=tarfile.TarInfo(name);item.size=len(data);item.mode=0o600
  tar.addfile(item,io.BytesIO(data))
 item=tarfile.TarInfo('retrieval-manifest.json');item.size=len(manifest);tar.addfile(item,io.BytesIO(manifest))
'''


def main():
    if any((HERE/name).exists() for name in ('intent.json','evidence.tar.gz','capture.json','evidence')):raise FileExistsError('Diagnostic/capture already exists; no retry')
    parent=json.loads((V2/'package-v1/package_manifest.json').read_text())
    parent_sha=sha((V2/'package-v1/package_manifest.json').read_bytes())
    if parent_sha!='991046bd44e89ddd3a794db22f09143b0c5b8a810d99efeeda6912f14a9c1b36':raise ValueError('V2 pin differs')
    files={}
    for name,record in parent['files'].items():
        if name.startswith('source/'):
            data=(V2/'package-v1'/name).read_bytes()
            if len(data)!=record['bytes'] or sha(data)!=record['sha256']:raise ValueError('V2 source changed')
            files[name]=data
    canary_bytes=(HERE/'canary_manifest.json').read_bytes()
    if sha(canary_bytes)!='ad753169539f3280cae941b68b184817e2cbf14a45eebc2303e4e988acc8438e':raise ValueError('Canary manifest pin differs')
    canary=json.loads(canary_bytes)
    for name,record in canary['files'].items():
        data=(HERE/'canary'/name).read_bytes()
        if len(data)!=record['bytes'] or sha(data)!=record['sha256']:raise ValueError('Canary changed')
        files['canary/'+name]=data
    old_bytes=(V2/'evidence-v1/logs/compile-candidate.json').read_bytes()
    if sha(old_bytes)!='4fb50a8b7d6526c62cc4073b1795d7a26adea5e79ffd76cc3ed09946bf0978d6':raise ValueError('Compiler command pin differs')
    retrieval=json.loads((V2/'evidence-v1/retrieval-manifest.json').read_text())
    if sha(old_bytes)!=retrieval['files']['logs/compile-candidate.json']['sha256']:raise ValueError('V2 compiler record changed')
    old=json.loads(old_bytes)
    if old['log_sha256']!='ac46be1f63970a3169a5ac5c023fbd7f4ddab6c0fb05660d10464ee55cefe5c5' or old['argv'].count('--out-routes')!=1:raise ValueError('Wrong predecessor failure')
    args=[x for x in old['argv'] if x!='--out-routes'];args[args.index('-o')+1]='{ROOT}/build-source-no-routes'
    canary_args=[SDK+'/cslc','--arch=wse3','./layout.csl','--fabric-dims=11,3','--fabric-offsets=4,1','-o','{ROOT}/build-canary','--memcpy','--channels','1']
    expected_canary=list(canary['official_compile_argv']);expected_canary[0]=SDK+'/cslc';expected_canary[expected_canary.index('-o')+1]='{ROOT}/build-canary'
    if canary_args!=expected_canary:raise ValueError('Canary argv differs from official command')
    files['driver-source.py']=Path(__file__).read_bytes()
    cfg={'root':REMOTE,'sdk':SDK,'image':IMAGE,'image_sha256':parent['sdk_image_sha256'],
         'cslc_sha256':parent['sdk_launchers']['cslc'],'v2_root':'/home/ubuntu/qeq-sdk-native-correctness-20260908-v2',
         'v2_manifest_sha256':parent_sha,'v2_failure_log_sha256':old['log_sha256'],'assertion':ASSERTION,
         'canary_provenance':canary,'files':{n:{'bytes':len(b),'sha256':sha(b),'base64':base64.b64encode(b).decode()} for n,b in files.items()},
         'cases':[{'name':'source-no-routes','argv':args,'cwd':'source/benchmarks/spmv-hypersparse/src'},
                  {'name':'official-canary','argv':canary_args,'cwd':'canary'}]}
    data=json.dumps(cfg,sort_keys=True).encode();write(HERE/'intent.json',{'root':REMOTE,'bundle_sha256':sha(data),'maximum_compiler_invocations':2,'sdk_runtime_calls':0,'automatic_retry':False})
    ssh=['ssh','-i',r'C:\Users\eyupa\Desktop\crbrs.pem','-o','BatchMode=yes','-o','ConnectionAttempts=1','-o','ConnectTimeout=15','-o','StrictHostKeyChecking=yes','ubuntu@13.48.56.68',
         'python3 -c '+shlex.quote(REMOTE_CODE)+' '+shlex.quote(sha(data))]
    result=None
    try:
        result=subprocess.run(ssh,input=data,capture_output=True,timeout=440)
    except subprocess.TimeoutExpired as error:
        with (HERE/'evidence.tar.gz').open('xb') as f:f.write(error.stdout or b'')
        write(HERE/'capture.json',{'error':repr(error),'stderr':(error.stderr or b'').decode(errors='replace'),'automatic_retry':False})
        raise
    with (HERE/'evidence.tar.gz').open('xb') as f:f.write(result.stdout)
    write(HERE/'capture.json',{'returncode':result.returncode,'stderr':result.stderr.decode(errors='replace'),'archive_bytes':len(result.stdout),'archive_sha256':sha(result.stdout)})
    if result.returncode:raise RuntimeError('Diagnostic transport/driver failed; preserve capture')
    payload={}
    with tarfile.open(fileobj=io.BytesIO(result.stdout),mode='r:gz') as tar:
        for item in tar:
            p=PurePosixPath(item.name)
            if not item.isfile() or p.is_absolute() or '..' in p.parts or '\\' in item.name or ':' in item.name or item.name in payload:raise ValueError('Unsafe evidence')
            payload[item.name]=tar.extractfile(item).read()
    records=json.loads(payload['retrieval-manifest.json'])['files']
    if set(payload)!=set(records)|{'retrieval-manifest.json'}:raise ValueError('Evidence file set differs')
    for name,record in records.items():
        if len(payload[name])!=record['bytes'] or sha(payload[name])!=record['sha256']:raise ValueError('Evidence hash differs')
    root=HERE/'evidence';root.mkdir(exist_ok=False)
    for name,content in payload.items():
        path=root/name;path.parent.mkdir(parents=True,exist_ok=True)
        with path.open('xb') as f:f.write(content)
    print(json.dumps(json.loads(payload['completed.json']),indent=2))


if __name__=='__main__':main()
