"""One bounded installed-library inspection; no compiler or scientific runtime."""
import base64,datetime,hashlib,json,shlex,subprocess,time
from pathlib import Path
HERE=Path(__file__).resolve().parent
INNER=r'''
import base64,hashlib,json
from pathlib import Path
from cerebras.gen.build_paths import get_cslang_dir
root=Path(get_cslang_dir()).resolve()/'csl-libs'
paths=[root/'simprint.csl']
if (root/'simprint').is_dir():paths+=sorted((root/'simprint').rglob('*.csl'))
files=[]
for path in paths:
 assert path.is_file() and not path.is_symlink()
 raw=path.read_bytes();assert len(raw)<=1048576
 files.append(dict(path=str(path),relative=str(path.relative_to(root)),bytes=len(raw),sha256=hashlib.sha256(raw).hexdigest(),base64=base64.b64encode(raw).decode()))
assert sum(f['bytes'] for f in files)<=2*1048576
print(json.dumps(dict(scope='Installedsimprintlibrary bytes only; no compiler orscientificruntime',files=files)))
'''

def main():
 code=f'''
import hashlib,os,socket,subprocess,sys
from pathlib import Path
assert os.getuid()==1000 and socket.gethostname()=='ip-172-31-47-234'
sdk=Path('/home/ubuntu/software/cerebras/sdk/cs_sdk')
def sha(p):
 h=hashlib.sha256()
 with p.open('rb') as f:
  for b in iter(lambda:f.read(4194304),b''):h.update(b)
 return h.hexdigest()
assert sha(sdk/'cs_python')=='62ae6c68371b453c45b0913bb68c820f8dd4662255c12d15d6d82237da5551c6'
assert sha(sdk/'sdk-cbcore-2.10.0-sdk-202604101435-4586d3f0d8.sif')=='4700f1f4544e0e30b7751840394c517b18ceaf6f35847790ac0bf46f0bfa6b6a'
root=Path('/home/ubuntu/qeq-simprint-inspection-20260910-v1');assert not root.exists()
os.umask(0o077);root.mkdir(mode=0o700);(root/'tmp').mkdir()
env=os.environ.copy();env.update(TMPDIR=str(root/'tmp'),APPTAINER_BINDPATH=f'{{root}}:{{root}}',SINGULARITY_BINDPATH=f'{{root}}:{{root}}',PYTHONDONTWRITEBYTECODE='1',OPENBLAS_NUM_THREADS='1',OMP_NUM_THREADS='1')
r=subprocess.run([str(sdk/'cs_python'),'-B','-c',{INNER!r}],cwd=root,env=env,timeout=60)
sys.exit(r.returncode)
'''
 capture=HERE/'simprint-inspection-v1';capture.mkdir()
 args=['ssh','-i','C:/Users/eyupa/Desktop/crbrs.pem','-o','BatchMode=yes','-o','StrictHostKeyChecking=yes','-o','ConnectionAttempts=1','-o','ConnectTimeout=15','-o','ServerAliveInterval=10','-o','ServerAliveCountMax=2','ubuntu@13.48.56.68','python3 -B -u -c '+shlex.quote(code)]
 with (capture/'intent.json').open('x') as f:json.dump(dict(utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),command=args,retry=False,scope='Authenticatedcontainerhelper forinstalledsimprintlibrary reading only. Freshnamespace/tmp maycontainhelpertemporaryfiles; no priorpathwrites,compiler orsimulation.'),f,indent=2)
 status={'timeout':False};start=time.monotonic()
 with (capture/'stdout.json').open('xb') as out,(capture/'stderr.txt').open('xb') as err:
  p=subprocess.Popen(args,stdin=subprocess.DEVNULL,stdout=out,stderr=err)
  try:p.wait(timeout=120)
  except subprocess.TimeoutExpired:p.kill();p.wait();status['timeout']=True
  status.update(returncode=p.returncode,elapsed_seconds=time.monotonic()-start)
 with (capture/'status.json').open('x') as f:json.dump(status,f,indent=2)
 print(json.dumps(status));assert not status['timeout'] and status['returncode']==0
 result=json.loads((capture/'stdout.json').read_text())
 for index,entry in enumerate(result['files']):
  raw=base64.b64decode(entry.pop('base64'),validate=True)
  assert len(raw)==entry['bytes'] and hashlib.sha256(raw).hexdigest()==entry['sha256']
  name=f'{index:03d}-'+Path(entry['path']).name
  with (capture/name).open('xb') as f:f.write(raw)
  entry['local_name']=name
 with (capture/'inventory.json').open('x') as f:json.dump(result,f,indent=2)
 print(json.dumps(result,indent=2))

if __name__=='__main__':main()
