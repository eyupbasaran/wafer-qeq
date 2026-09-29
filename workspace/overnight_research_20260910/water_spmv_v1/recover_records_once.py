"""Read-only recovery of existing bounded records, no scientific rerun."""
import base64,datetime,hashlib,json,shlex,subprocess,time
from pathlib import Path
HERE=Path(__file__).resolve().parent
CODE=r'''
import base64,datetime,hashlib,json,os,socket,stat
from pathlib import Path
root=Path('/home/ubuntu/qeq-halo-water-spmv-20260910-v1')
assert os.getuid()==1000 and socket.gethostname()=='ip-172-31-47-234'
assert root.lstat().st_uid==1000 and stat.S_ISDIR(root.lstat().st_mode)
out={'utc':datetime.datetime.now(datetime.timezone.utc).isoformat(),'remote_writes':False,'records':{},'process':{}}
names=['operation.json','resource-preflight.json','memory.json','bootstrap.stdout','bootstrap.stderr','logs/compile.stdout','logs/compile.stderr','logs/compile.status.json','logs/runtime.stdout','logs/runtime.stderr','logs/runtime.status.json','runtime-output/result.json','trace-state.json','package_manifest.json','preserved_inventory.json','retrieval_manifest.json','sim.log','simconfig.json']
for name in names:
 p=root/name;e={'exists':p.exists()};out['records'][name]=e
 if not p.exists():continue
 st=p.lstat();e.update(bytes=st.st_size,mode=oct(stat.S_IMODE(st.st_mode)))
 assert stat.S_ISREG(st.st_mode) and st.st_size<=2*1024*1024,name
 b=p.read_bytes();e.update(sha256=hashlib.sha256(b).hexdigest(),base64=base64.b64encode(b).decode())
out['runtime_output_entries']=[{'name':p.name,'mode':oct(p.lstat().st_mode),'bytes':p.lstat().st_size} for p in (root/'runtime-output').iterdir()]
d=Path('/proc/17286');out['process']['exists']=d.exists()
if d.exists():
 assert d.stat().st_uid==1000
 argv=(d/'cmdline').read_bytes().replace(b'\0',b' ').decode('utf-8','replace')
 assert str(root) in argv
 for name in ['stat','status','wchan','syscall']:
  try:out['process'][name]=(d/name).read_text()[:16384]
  except OSError as exc:out['process'][name]={'error':str(exc)}
 out['process']['fd']={}
 for fd in (d/'fd').iterdir():
  try:out['process']['fd'][fd.name]=os.readlink(fd)
  except OSError:pass
inventory=json.loads((root/'preserved_inventory.json').read_text())
out['inventory_file_kinds']={}
for name in inventory['files']:
 p=root/name
 try:
  st=p.lstat()
  if not stat.S_ISREG(st.st_mode):out['inventory_file_kinds'][name]={'mode':oct(st.st_mode),'symlink':os.readlink(p) if p.is_symlink() else None}
 except OSError as exc:out['inventory_file_kinds'][name]={'error':str(exc)}
print(json.dumps(out),flush=True)
'''

def main():
 capture=HERE/'record-recovery-v1';capture.mkdir()
 args=['ssh','-i','C:/Users/eyupa/Desktop/crbrs.pem','-o','BatchMode=yes','-o','StrictHostKeyChecking=yes','-o','ConnectionAttempts=1','-o','ConnectTimeout=15','ubuntu@13.48.56.68','python3 -B -u -c '+shlex.quote(CODE)]
 with (capture/'intent.json').open('x') as f:json.dump({'utc':datetime.datetime.now(datetime.timezone.utc).isoformat(),'command':args,'read_only':True,'retry':False,'timeout_seconds':60},f,indent=2)
 start=time.monotonic();status={}
 with (capture/'stdout.json').open('xb') as out,(capture/'stderr.txt').open('xb') as err:
  p=subprocess.Popen(args,stdin=subprocess.DEVNULL,stdout=out,stderr=err)
  try:p.wait(timeout=60);status['timeout']=False
  except subprocess.TimeoutExpired:p.kill();p.wait();status['timeout']=True
  status.update(returncode=p.returncode,elapsed_seconds=time.monotonic()-start)
 with (capture/'status.json').open('x') as f:json.dump(status,f,indent=2)
 print(json.dumps(status));assert not status['timeout'] and status['returncode']==0
 data=json.loads((capture/'stdout.json').read_text())
 dest=capture/'records';dest.mkdir()
 for name,e in data['records'].items():
  if 'base64' not in e:continue
  b=base64.b64decode(e['base64'],validate=True);assert len(b)==e['bytes'] and hashlib.sha256(b).hexdigest()==e['sha256']
  path=dest/name;path.parent.mkdir(parents=True,exist_ok=True)
  with path.open('xb') as f:f.write(b)
 print(json.dumps({'process':data['process'],'nonregular':data['inventory_file_kinds'],'runtime_output_entries':data['runtime_output_entries']},indent=2))

if __name__=='__main__':main()
