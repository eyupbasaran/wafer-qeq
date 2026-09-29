"""One bounded read-only SSH diagnostic; no retry and no remote writes."""
import datetime, hashlib, json, shlex, subprocess, time
from pathlib import Path
HERE=Path(__file__).resolve().parent
CODE=r'''
import datetime,hashlib,json,os,socket,stat,time
from pathlib import Path
root=Path('/home/ubuntu/qeq-halo-water-spmv-20260910-v1')
out={'utc':datetime.datetime.now(datetime.timezone.utc).isoformat(),'uid':os.getuid(),'hostname':socket.gethostname(),'remote_writes':False}
assert out['uid']==1000 and out['hostname']=='ip-172-31-47-234'
for name in ['meminfo','loadavg','uptime']:
 out[name]=Path('/proc',name).read_text()[:16384]
s=os.statvfs('/home/ubuntu');out['disk_free_bytes']=s.f_bavail*s.f_frsize
out['root_exists']=root.exists();out['files']={}
if root.exists():
 st=root.lstat();out['root_identity']={'uid':st.st_uid,'mode':oct(stat.S_IMODE(st.st_mode)),'symlink':root.is_symlink()}
 assert not root.is_symlink() and st.st_uid==1000
 out['top_level']=[{'name':p.name,'bytes':p.lstat().st_size,'mode':oct(stat.S_IMODE(p.lstat().st_mode))} for p in sorted(root.iterdir())]
 names=['operation.json','resource-preflight.json','memory.json','bootstrap.stdout','bootstrap.stderr','logs/compile.stdout','logs/compile.stderr','logs/compile.status.json','logs/runtime.stdout','logs/runtime.stderr','logs/runtime.status.json','runtime-output/result.json','trace-state.json','package_manifest.json']
 for name in names:
  p=root/name;entry={'exists':p.exists()};out['files'][name]=entry
  if not p.exists():continue
  st=p.lstat();entry.update(bytes=st.st_size,uid=st.st_uid,symlink=p.is_symlink())
  if p.is_symlink() or not stat.S_ISREG(st.st_mode):continue
  with p.open('rb') as f:
   if st.st_size>65536:f.seek(-65536,2)
   b=f.read(65536)
  entry.update(captured_tail_bytes=len(b),truncated=st.st_size>65536,tail_sha256=hashlib.sha256(b).hexdigest(),text=b.decode('utf-8','replace'))
 out['trace_directory_exists']=(root/'simfab_traces').exists()
 out['build_exists']=(root/'build').exists()
out['matching_processes']=[]
for d in Path('/proc').iterdir():
 if not d.name.isdigit() or int(d.name) in [os.getpid(),os.getppid()]:continue
 try:
  if d.stat().st_uid!=1000:continue
  argv=(d/'cmdline').read_bytes().replace(b'\0',b' ').decode('utf-8','replace')
  try:cwd=os.readlink(d/'cwd')
  except OSError:cwd=''
  if str(root) not in argv and not(cwd==str(root) or cwd.startswith(str(root)+'/')):continue
  out['matching_processes'].append({'pid':int(d.name),'cmdline':argv[:8192],'cwd':cwd,'stat':(d/'stat').read_text()[:2048]})
 except (OSError,PermissionError):pass
print(json.dumps(out,indent=2),flush=True)
'''

def main():
 capture=HERE/'diagnostic-v1';capture.mkdir()
 args=['ssh','-i','C:/Users/eyupa/Desktop/crbrs.pem','-o','BatchMode=yes','-o','StrictHostKeyChecking=yes','-o','ConnectionAttempts=1','-o','ConnectTimeout=15','ubuntu@13.48.56.68','python3 -B -u -c '+shlex.quote(CODE)]
 with (capture/'intent.json').open('x') as f:json.dump({'utc':datetime.datetime.now(datetime.timezone.utc).isoformat(),'command':args,'read_only':True,'retry':False,'timeout_seconds':60},f,indent=2)
 start=time.monotonic();status={}
 with (capture/'stdout.json').open('xb') as out,(capture/'stderr.txt').open('xb') as err:
  p=subprocess.Popen(args,stdin=subprocess.DEVNULL,stdout=out,stderr=err)
  try:p.wait(timeout=60);status['timeout']=False
  except subprocess.TimeoutExpired:p.kill();p.wait();status['timeout']=True
  status.update(returncode=p.returncode,elapsed_seconds=time.monotonic()-start)
 with (capture/'status.json').open('x') as f:json.dump(status,f,indent=2)
 print(json.dumps(status))
 if not status['timeout'] and status['returncode']==0:print((capture/'stdout.json').read_text())

if __name__=='__main__':main()
