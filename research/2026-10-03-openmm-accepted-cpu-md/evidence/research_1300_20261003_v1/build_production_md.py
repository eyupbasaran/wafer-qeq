"""Prospectively remove tracing only from the frozen accurate solver."""
import hashlib
import json
from pathlib import Path
import re
import subprocess
import time

P = Path
ROOT = P('/run/qeq-openmm-20261003-v2')
PROJECTED = ROOT/'cpu-projected-build-v1'
ZERO = ROOT/'cpu-zero-work-build-v1'
spec = json.loads(P('production_md_protocol_v1.json').read_text())
text = (PROJECTED/'projected-homogeneous.cpp').read_text()
assert hashlib.sha256(text.encode()).hexdigest() == spec['parent_solver_sha256']
start = text.index('    int traceIteration=-1;')
end = text.index('    // Set initial guess charges', start)
text = text[:start]+'    int replacements=0;\n\n'+text[end:]
replacements = {
    '        traceReason="initial_residual";traceEndpoint();\n':'',
    '        traceIteration=iter;\n':'',
    '        traceReason="recursive_residual";\n':'',
    '            const double recursiveError=std::sqrt((double)error/numElectrodeParticles);\n':'',
    '            if(accepted) {traceReason="true_residual";converged=true;break;}':'            if(accepted) {converged=true;break;}',
    '        traceReason="bounded_nonconvergence";traceEndpoint();\n':'',
    '    traceEndpoint();\n':'',
}
for old, new in replacements.items():
    assert text.count(old) == 1, old
    text = text.replace(old,new)
lines = text.splitlines(keepends=True)
gate_lines = [i for i,line in enumerate(lines) if 'std::fprintf(stderr,' in line]
assert len(gate_lines) == 1 and '\\"gate\\"' in lines[gate_lines[0]]
index = gate_lines[0]
assert lines[index+1].strip() == 'std::fflush(stderr);'
del lines[index:index+2]
text = ''.join(lines)
assert 'traceEndpoint' not in text and 'std::fprintf' not in text
assert 'const bool accepted=actualError <= (double)conp.cgErrorTol*conp.cgErrorTol*numElectrodeParticles;' in text
source = P('accurate-no-trace.cpp')
source.write_text(text)
record = next(x for x in json.loads((PROJECTED/'build.json').read_text()) if x['variant']=='projected-homogeneous')
command = record['compile'].copy()
command[-3:] = [str(source),'-o','accurate-no-trace.o']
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
    link = [str(P('accurate-no-trace.o').resolve()) if P(a).name=='projected-homogeneous.o' else a for a in link]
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
               'parent_source_sha256':spec['parent_solver_sha256'],'hot_path_tracing':False,'true_native_gate_preserved':True},f,indent=2)
print(json.dumps(methods),flush=True)
