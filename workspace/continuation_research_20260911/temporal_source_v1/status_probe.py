"""One separate read-only status connection; no scientific retry or writes."""
from datetime import datetime, timezone
import json
from pathlib import Path
import shlex
import subprocess

HERE=Path(__file__).resolve().parent
SCRIPT=r'''
import json,os,pathlib,platform,shutil
root=pathlib.Path('/home/ubuntu/qeq-temporal-source-20260911-v1')
assert os.getuid()==1000 and platform.node()=='ip-172-31-47-234'
result={'namespace':str(root),'free_bytes':shutil.disk_usage(root).free,'stages':[],'tails':{},'remote_writes':0,'scientific_invocations':0}
for p in sorted((root/'evidence/logs').glob('*.json')):
    r=json.loads(p.read_text());result['stages'].append({k:r.get(k) for k in ('name','known_terminated','returncode','failure','wall_seconds','cpu_seconds')})
for name in ('build-serial.stdout','build-serial.stderr','stock.stdout','stock.stderr','exporter.stdout','exporter.stderr'):
    p=root/'evidence/logs'/name
    if p.is_file():
        with p.open('rb') as f:
            size=p.stat().st_size;f.seek(max(0,size-1200));tail=f.read().decode(errors='replace')
        result['tails'][name]={'bytes':size,'tail':tail}
result['operator_files']=len(list((root/'evidence/exporter').glob('*.wqeq')))
print(json.dumps(result,indent=2))
'''

def save(path,value):
    with path.open('x',encoding='utf8') as f:json.dump(value,f,indent=2)

save(HERE/'status-probe-intent.json',dict(utc=datetime.now(timezone.utc).isoformat(),scope='Read-only stage logs and space; separate from the running execution connection',retry=False))
cmd=['ssh','-i','C:/Users/eyupa/Desktop/crbrs.pem','-o','BatchMode=yes','-o','ConnectionAttempts=1','-o','ConnectTimeout=15','-o','StrictHostKeyChecking=yes','ubuntu@13.48.56.68','python3 -B -c '+shlex.quote(SCRIPT)]
try:
    p=subprocess.run(cmd,capture_output=True,timeout=30)
    r=dict(returncode=p.returncode,stdout=p.stdout.decode(errors='replace'),stderr=p.stderr.decode(errors='replace'))
except subprocess.TimeoutExpired as exc:r=dict(returncode=None,failure='Status timeout; no retry',stdout=(exc.stdout or b'').decode(errors='replace'),stderr=(exc.stderr or b'').decode(errors='replace'))
save(HERE/'status-probe-capture.json',r)
print(json.dumps(r,indent=2))
