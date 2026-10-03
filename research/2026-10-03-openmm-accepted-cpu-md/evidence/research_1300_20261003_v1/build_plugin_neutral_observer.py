"""Keep readback code, remove its DT_NEEDED edge to a second CPU library."""
import hashlib
import json
from pathlib import Path
import subprocess

ROOT = Path('/run/qeq-openmm-20261003-v2')
prior = ROOT/'official-observer-build-v2'
source = prior/'official-observer-v2.cpp'
original = json.loads((prior/'build.json').read_text())
command = original['command']
plugin = str(ROOT/'site/OpenMM.libs/lib/plugins')
command = [x for x in command if x not in ['-L'+plugin,'-lOpenMMCPU','-Wl,-rpath,'+plugin]]
command = [str(source) if x=='official-observer-v2.cpp' else x for x in command]
command[-1] = 'plugin-neutral-observer.so'
r = subprocess.run(command,capture_output=True,text=True,timeout=75)
assert r.returncode == 0,r.stderr
dynamic = subprocess.run(['readelf','-d',command[-1]],capture_output=True,text=True,timeout=10)
assert dynamic.returncode == 0 and 'libOpenMMCPU.so' not in dynamic.stdout
record = {'command':command,'stdout':r.stdout,'stderr':r.stderr,'source_sha256':hashlib.sha256(source.read_bytes()).hexdigest(),
    'observer_sha256':hashlib.sha256(Path(command[-1]).read_bytes()).hexdigest(),
    'dynamic_dependencies':dynamic.stdout,'scope':'Same deep-copy readback body. CPU symbols resolve from the single explicitly RTLD_GLOBAL-loaded selected plugin; no CPU DT_NEEDED entry. No solver or model change.'}
with Path('build.json').open('x') as f:
    json.dump(record,f,indent=2)
print(json.dumps(record),flush=True)
