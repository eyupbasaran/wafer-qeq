"""Read the direct installed MP and WSE3 memcpy resource dependencies."""
import base64,hashlib,json,subprocess
from pathlib import Path
HERE=Path(__file__).resolve().parent
C=HERE/'resource-inspection-v1';C.mkdir()
code=r'''
import base64,hashlib,json
from pathlib import Path
from cerebras.gen.build_paths import get_cslang_dir
root=Path(get_cslang_dir()).resolve()/'csl-libs'
names=['tile_config.csl','memcpy/get_params.csl','memcpy/memcpy.csl','memcpy/memcpy_switches.csl','memcpy/sys_params.csl','memcpy/wse3/memcpy.csl','memcpy/wse3/memcpyd2h.csl','memcpy/wse3/memcpyh2d.csl','memcpy/wse3/sys.csl','tile_config/teardown.csl','time.csl','time/internal.csl']
files=[]
for n in names:
 p=root/n;raw=p.read_bytes()
 files.append(dict(path=str(p),bytes=len(raw),sha256=hashlib.sha256(raw).hexdigest(),b64=base64.b64encode(raw).decode()))
print(json.dumps(dict(files=files)))
'''
payload=base64.b64encode(code.encode()).decode()
script=f'''set -eu
cd /home/ubuntu/qeq-halo-sdk-inspection-20260909-v1
export TMPDIR="$PWD/tmp" PYTHONDONTWRITEBYTECODE=1
export APPTAINER_BINDPATH="$PWD:$PWD" SINGULARITY_BINDPATH="$PWD:$PWD"
printf '%s' '{payload}' | base64 -d | /home/ubuntu/software/cerebras/sdk/cs_sdk/cs_python -B -
'''
args=['ssh','-i','C:/Users/eyupa/Desktop/crbrs.pem','-o','BatchMode=yes','-o','StrictHostKeyChecking=yes','-o','ConnectionAttempts=1','-o','ConnectTimeout=15','ubuntu@13.48.56.68','bash -s']
(C/'intent.json').write_text(json.dumps(dict(command=args,script=script),indent=2))
with (C/'stdout.txt').open('xb') as out,(C/'stderr.txt').open('xb') as err:
 p=subprocess.Popen(args,stdin=subprocess.PIPE,stdout=out,stderr=err)
 try:p.communicate(script.encode(),timeout=120)
 except subprocess.TimeoutExpired:p.kill();p.communicate();raise
(C/'status.json').write_text(json.dumps(dict(returncode=p.returncode)))
assert p.returncode==0
d=json.loads((C/'stdout.txt').read_text())
for i,f in enumerate(d['files']):
 raw=base64.b64decode(f.pop('b64'),validate=True)
 assert len(raw)==f['bytes'] and hashlib.sha256(raw).hexdigest()==f['sha256']
 f['local_name']=f'{i:03d}-{Path(f["path"]).name}'
 with (C/f['local_name']).open('xb') as o:o.write(raw)
(C/'inventory.json').write_text(json.dumps(d,indent=2))
print(json.dumps(d,indent=2))
