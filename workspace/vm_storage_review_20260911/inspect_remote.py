"""Read-only, bounded VM disk inventory. Never executes cleanup or SDK tools."""
import argparse
import datetime
import hashlib
import json
from pathlib import Path
import subprocess
import time

HERE=Path(__file__).resolve().parent
REMOTE=r'''import datetime,json,os,shutil,socket,subprocess,time
from pathlib import Path
started=time.monotonic()
assert os.getuid()==1000 and socket.gethostname()=='ip-172-31-47-234','Unexpected host'
def measure(paths,depth,seconds):
    command=['du','-x','-B1','--max-depth='+str(depth),*paths]
    p=subprocess.run(command,stdout=subprocess.PIPE,stderr=subprocess.PIPE,timeout=seconds,check=False,text=True)
    entries=[]
    for line in p.stdout.splitlines():
        count,sep,path=line.partition('\t')
        if sep and count.isdecimal():entries.append(dict(path=path,allocated_bytes=int(count)))
    return dict(command=command,returncode=p.returncode,entries=sorted(entries,key=lambda e:e['allocated_bytes'],reverse=True),errors=p.stderr.splitlines()[:60])
root=shutil.disk_usage('/home/ubuntu')
result=dict(utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),uid=os.getuid(),hostname=socket.gethostname(),
    disk=dict(total_bytes=root.total,used_bytes=root.used,free_bytes=root.free),read_only=True)
result['usage']=measure(['/home/ubuntu','/tmp','/var/tmp','/var/cache','/var/log'],1,40)
result['wall_seconds']=time.monotonic()-started
print(json.dumps(result))
'''

def main():
    ap=argparse.ArgumentParser();ap.add_argument('--output',type=Path,required=True)
    ap.add_argument('--remote-script',type=Path);a=ap.parse_args()
    code=REMOTE if a.remote_script is None else a.remote_script.read_text(encoding='utf8')
    a.output.mkdir(exist_ok=False)
    args=['ssh','-i','C:/Users/eyupa/Desktop/crbrs.pem','-o','BatchMode=yes','-o','StrictHostKeyChecking=yes',
        '-o','ConnectionAttempts=1','-o','ConnectTimeout=15','-o','ServerAliveInterval=10',
        '-o','ServerAliveCountMax=2','ubuntu@13.48.56.68','timeout -k 2s 50s python3 -B -']
    def save(name,value):
        with (a.output/name).open('x',encoding='utf8') as f:json.dump(value,f,indent=2)
    save('intent.json',dict(command=args,remote_script_sha256=hashlib.sha256(code.encode()).hexdigest(),
        utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),remote_writes=False,retry=False))
    p=None;start=time.monotonic();r=dict(processes=0,known_terminated=False,timeout=False,passed=False)
    with (a.output/'stdout.json').open('xb') as out,(a.output/'stderr.txt').open('xb') as err:
        try:
            p=subprocess.Popen(args,stdin=subprocess.PIPE,stdout=out,stderr=err);r['processes']=1
            p.communicate(code.encode(),timeout=65)
        except BaseException as exc:
            r['error']=repr(exc);r['timeout']=isinstance(exc,subprocess.TimeoutExpired)
        finally:
            if p is not None and p.poll() is None:
                p.kill()
                try:p.communicate(timeout=5)
                except BaseException as exc:r['termination_error']=repr(exc)
    if p is not None:r.update(returncode=p.poll(),known_terminated=p.poll() is not None)
    r['wall_seconds']=time.monotonic()-start
    r['passed']=r['known_terminated'] and r.get('returncode')==0 and 'error' not in r
    if r['passed']:
        try:
            value=json.loads((a.output/'stdout.json').read_bytes())
            if value['uid']!=1000 or value['hostname']!='ip-172-31-47-234':raise ValueError('Identity mismatch')
            r['inventory_sha256']=hashlib.sha256((a.output/'stdout.json').read_bytes()).hexdigest()
        except BaseException as exc:r.update(passed=False,error=repr(exc))
    save('result.json',r);print(json.dumps(r,indent=2))
    return 0 if r['passed'] else 2

if __name__=='__main__':raise SystemExit(main())
