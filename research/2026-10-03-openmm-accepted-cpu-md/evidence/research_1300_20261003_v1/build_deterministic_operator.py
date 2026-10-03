"""Static direct-derivative partition, matched across both frozen zero-work variants."""
import hashlib
import json
from pathlib import Path
import subprocess
import time

P = Path
ROOT = P('/run/qeq-openmm-20261003-v2')
PROJECTED = ROOT/'cpu-projected-build-v1'
ZERO = ROOT/'cpu-zero-work-build-v1'
text = (PROJECTED/'projected-homogeneous.cpp').read_text()
assert hashlib.sha256(text.encode()).hexdigest() == '7d8c2d9f83e2e41b560c0d304a8e143edbad7c74c9ddf649cc11b425de324e67'
head, body = text.split('void CpuConstantPotentialForce::getDerivativesThread(',1)
old = '''    while (true) {
        int nextBlock = atomicBlockCounter++;
        if (nextBlock >= neighborList->getNumBlocks()) {
            break;
        }

        getDerivativesBlock(nextBlock, derivatives);
    }'''
new = '''    // Reproducible float accumulation for a fixed thread count.
    for (int nextBlock = threadIndex; nextBlock < neighborList->getNumBlocks(); nextBlock += numThreads) {
        getDerivativesBlock(nextBlock, derivatives);
    }'''
assert body.count(old) == 1
text = head+'void CpuConstantPotentialForce::getDerivativesThread('+body.replace(old,new)
source = P('deterministic-operator.cpp')
source.write_text(text)
record = next(x for x in json.loads((PROJECTED/'build.json').read_text()) if x['variant']=='projected-homogeneous')
command = record['compile'].copy()
command[-3:] = [str(source),'-o','deterministic-operator.o']
commands = []
def run(cmd,label,timeout):
    started = time.monotonic()
    r = subprocess.run(cmd,capture_output=True,text=True,timeout=timeout)
    obj = {'label':label,'command':cmd,'returncode':r.returncode,'stdout':r.stdout,'stderr':r.stderr,'seconds':time.monotonic()-started}
    with P(label+'-command.json').open('x') as f:
        json.dump(obj,f,indent=2)
    assert r.returncode == 0,r.stderr
    commands.append(obj)
run(command,'compile',90)
prior = json.loads((ZERO/'build.json').read_text())
methods = {}
for variant,label in [('baseline','safe'),('all-zero','direct-zero')]:
    link = next(x['command'] for x in prior['commands'] if x['label']==label+'-link').copy()
    link = [str(P('deterministic-operator.o').resolve()) if P(a).name=='projected-homogeneous.o' else a for a in link]
    directory = P('plugins')/variant
    directory.mkdir(parents=True)
    link[-1] = str(directory/'libOpenMMCPU.so')
    run(link,variant+'-link',30)
    pme = ZERO/('pme-original.so' if variant=='baseline' else 'pme-zero.so')
    (directory/'libOpenMMPME.so').symlink_to(pme)
    methods[variant] = {'plugin_directory':str(directory.resolve()),
        'cpu_sha256':hashlib.sha256((directory/'libOpenMMCPU.so').read_bytes()).hexdigest(),
        'pme_sha256':hashlib.sha256(pme.read_bytes()).hexdigest()}
with P('build.json').open('x') as f:
    json.dump({'methods':methods,'commands':commands,'source_sha256':hashlib.sha256(source.read_bytes()).hexdigest(),
               'required_context_properties':{'Threads':'4','DeterministicForces':'true'}},f,indent=2)
print(json.dumps(methods),flush=True)
