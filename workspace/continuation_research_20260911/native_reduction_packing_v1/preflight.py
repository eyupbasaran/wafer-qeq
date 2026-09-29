"""One bounded read-only VM inventory. No retry, remote writes or SDK execution."""
import hashlib
import json
from pathlib import Path
import subprocess
import time

HERE=Path(__file__).resolve().parent
CAPTURE=HERE/'preflight-v1'
KEY=Path('C:/Users/eyupa/Desktop/crbrs.pem')
REMOTE_CODE='''import datetime,hashlib,json,os,shutil,socket,stat
from pathlib import Path
sdk=Path('/home/ubuntu/software/cerebras/sdk/cs_sdk')
image=sdk/'sdk-cbcore-2.10.0-sdk-202604101435-4586d3f0d8.sif'
wrapper=sdk/'cs_python'
mem={line.split(':')[0]:int(line.split()[1])*1024 for line in Path('/proc/meminfo').read_text().splitlines() if line.startswith(('MemTotal:','MemAvailable:'))}
files={}
for p in (wrapper,image):
 s=p.lstat();files[p.name]=dict(regular=stat.S_ISREG(s.st_mode),bytes=s.st_size)
with wrapper.open('rb') as f:wrapper_sha=hashlib.file_digest(f,'sha256').hexdigest()
print(json.dumps(dict(utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),uid=os.getuid(),hostname=socket.gethostname(),cpu_count=os.cpu_count(),memory_bytes=mem,disk_free_bytes=shutil.disk_usage('/home/ubuntu').free,sdk_files=files,cs_python_sha256=wrapper_sha,fresh_namespace_absent=not Path('/home/ubuntu/qeq-reduction-packing-20260911-v1').exists())))
'''

def save(name,value):
    with (CAPTURE/name).open('x',encoding='utf8') as f:json.dump(value,f,indent=2)

def main():
    if not KEY.is_file():raise FileNotFoundError('SSH key missing; no connection started')
    CAPTURE.mkdir(exist_ok=False)
    command=['ssh','-i',str(KEY),'-o','BatchMode=yes','-o','StrictHostKeyChecking=yes',
        '-o','ConnectionAttempts=1','-o','ConnectTimeout=15','-o','ServerAliveInterval=10',
        '-o','ServerAliveCountMax=2','ubuntu@13.48.56.68','timeout -k 2s 20s python3 -B -']
    save('intent.json',dict(command=command,read_only=True,retry=False,script_sha256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest()))
    started=time.monotonic();p=None;result=dict(processes=0,known_terminated=False,timeout=False,returncode=None,passed=False)
    with (CAPTURE/'stdout.txt').open('xb') as out,(CAPTURE/'stderr.txt').open('xb') as err:
        try:
            p=subprocess.Popen(command,stdin=subprocess.PIPE,stdout=out,stderr=err);result['processes']=1
            p.communicate(REMOTE_CODE.encode(),timeout=45)
        except subprocess.TimeoutExpired:
            result['timeout']=True;p.kill()
            try:p.communicate(timeout=5)
            except subprocess.TimeoutExpired:result['termination_error']='SSH termination not confirmed within five seconds'
        except BaseException as exc:result['error']=repr(exc)
    if p is not None:result.update(returncode=p.poll(),known_terminated=p.poll() is not None)
    result['wall_seconds']=time.monotonic()-started
    if result['known_terminated'] and result['returncode']==0 and not result['timeout']:
        try:
            inv=json.loads((CAPTURE/'stdout.txt').read_bytes());save('inventory.json',inv)
            expected=inv['uid']==1000 and inv['hostname']=='ip-172-31-47-234' and inv['cs_python_sha256']=='62ae6c68371b453c45b0913bb68c820f8dd4662255c12d15d6d82237da5551c6'
            result.update(identity_pass=expected,resource_headroom_pass=inv['memory_bytes']['MemAvailable']>=2*1024**3 and inv['disk_free_bytes']>=1024**3,
                fresh_namespace_absent=inv['fresh_namespace_absent'],passed=expected)
        except BaseException as exc:result['error']=repr(exc)
    save('result.json',result);print(json.dumps(result,indent=2))
    return 0 if result['passed'] else 2

if __name__=='__main__':raise SystemExit(main())
