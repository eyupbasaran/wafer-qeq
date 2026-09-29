"""Inspect installed compiler/library text in a fresh container scratch directory."""
import base64
import hashlib
import json
from pathlib import Path
import subprocess

HERE = Path(__file__).resolve().parent
capture = HERE / 'sdk-inspection-v1'
capture.mkdir()
remote = '/home/ubuntu/qeq-halo-sdk-inspection-20260909-v1'
code = r'''
import os,json,base64,hashlib
roots=['/opt','/usr/local','/cbcore']
found=[]
for root in roots:
 for directory, dirs, files in os.walk(root):
  dirs[:]=[d for d in dirs if d not in ['node_modules','.git','__pycache__']]
  for name in files:
   path=os.path.join(directory,name)
   if ('message_passing' in name or name in ['sdk_debug_shell','cslc.py'] or
       (name.endswith(('.py','.sh')) and name in ['compile.py','compiler.py'])):
    try:
     data=open(path,'rb').read()
     if len(data)<500000:
      found.append(dict(path=path,bytes=len(data),sha256=hashlib.sha256(data).hexdigest(),b64=base64.b64encode(data).decode()))
    except OSError: pass
print(json.dumps(dict(roots={p:os.listdir(p) if os.path.isdir(p) else None for p in roots},files=found)))
'''
payload = base64.b64encode(code.encode()).decode()
script = f'''set -eu
umask 077
mkdir '{remote}'
mkdir '{remote}/tmp'
cd '{remote}'
export TMPDIR='{remote}/tmp'
export PYTHONDONTWRITEBYTECODE=1
export APPTAINER_BINDPATH='{remote}:{remote}'
export SINGULARITY_BINDPATH='{remote}:{remote}'
printf '%s' '{payload}' | base64 -d | /home/ubuntu/software/cerebras/sdk/cs_sdk/cs_python -B -
'''
args = ['ssh','-i','C:/Users/eyupa/Desktop/crbrs.pem','-o','BatchMode=yes','-o',
        'StrictHostKeyChecking=yes','-o','ConnectionAttempts=1','-o','ConnectTimeout=15',
        'ubuntu@13.48.56.68','bash -s']
(capture/'intent.json').write_text(json.dumps(dict(command=args,script=script,retry=False),indent=2))
with (capture/'stdout.txt').open('xb') as out, (capture/'stderr.txt').open('xb') as err:
 p=subprocess.Popen(args,stdin=subprocess.PIPE,stdout=out,stderr=err)
 try:
  p.communicate(script.encode(),timeout=180)
  status=dict(returncode=p.returncode)
 except subprocess.TimeoutExpired:
  p.kill();p.communicate();status=dict(returncode=p.returncode,local_transport_timeout=True)
(capture/'status.json').write_text(json.dumps(status,indent=2))
print(json.dumps(status))
if status.get('returncode') == 0:
 data=json.loads((capture/'stdout.txt').read_text())
 for i, item in enumerate(data['files']):
  raw=base64.b64decode(item['b64'],validate=True)
  assert len(raw)==item['bytes'] and hashlib.sha256(raw).hexdigest()==item['sha256']
  name=f"{i:03d}-{Path(item['path']).name}"
  with (capture/name).open('xb') as f:f.write(raw)
  item['local_name']=name
  del item['b64']
 (capture/'inventory.json').write_text(json.dumps(data,indent=2))
 print(json.dumps(data,indent=2))
