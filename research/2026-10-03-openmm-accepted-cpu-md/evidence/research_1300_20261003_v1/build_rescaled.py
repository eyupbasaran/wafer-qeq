"""Scale the already constrained preconditioned residual, not its projector."""
import hashlib
import json
from pathlib import Path
import subprocess

P=Path;root=P('/run/qeq-openmm-20261003-v2');build=root/'cpu-build-v2';records=[]
for name,base in [('rescaled',root/'cpu-reliable-build-v1/reliable.cpp'),('rescaled-projected',root/'cpu-projected-build-v1/projected-affine.cpp')]:
    text=base.read_text()
    needle='precGrad[ii] = precondVector[ii] * (grad[ii] - offset);'
    assert text.count(needle)==2
    text=text.replace(needle,'precGrad[ii] = (double)numElectrodeParticles * precondVector[ii] * (grad[ii] - offset);')
    dst=P(name+'.cpp');dst.write_text(text)
    cmd=json.loads((build/'CpuConstantPotentialForce-fixed-compile.json').read_text())['command']
    cmd=[('-I'+str(build/a[2:])) if a.startswith('-I') and not P(a[2:]).is_absolute() else a for a in cmd]
    cmd[-3:]=[str(dst),'-o',name+'.o']
    r=subprocess.run(cmd,capture_output=True,text=True,timeout=90);assert r.returncode==0,r.stderr
    link=next(x for x in json.loads((build/'build.json').read_text())['links'] if x['variant']=='fixed')['command']
    link=[(name+'.o' if P(a).stem=='CpuConstantPotentialForce-fixed' else str(build/a)) if a.endswith('.o') else a for a in link]
    P(name).mkdir();link[-1]=name+'/libOpenMMCPU.so'
    r=subprocess.run(link,capture_output=True,text=True,timeout=30);assert r.returncode==0,r.stderr
    P(name+'/libOpenMMPME.so').symlink_to(build/'fixed/libOpenMMPME.so')
    records.append({'variant':name,'baseline':str(base),'compile':cmd,'link':link,'scale':'number of electrode particles',
        'plugin_sha256':hashlib.sha256(P(link[-1]).read_bytes()).hexdigest(),
        'source_sha256':hashlib.sha256(dst.read_bytes()).hexdigest(),
        'scope':'The weighted constraint projector and its normalization are unchanged; only the resulting preconditioned projected gradient is scaled by N. Exact arithmetic PCG iterates should be unchanged.'})
with P('build.json').open('x') as f:json.dump(records,f,indent=2)
print(json.dumps(records),flush=True)
