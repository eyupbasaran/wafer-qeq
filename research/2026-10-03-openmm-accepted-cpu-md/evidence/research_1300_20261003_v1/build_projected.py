"""Ablate scalar cancellation in the constrained CG recurrence."""
import hashlib
import json
from pathlib import Path
import subprocess

P=Path;root=P('/run/qeq-openmm-20261003-v2');build=root/'cpu-build-v2'
records=[]
for name,baseline in [('projected-affine','reliable'),('projected-homogeneous','combined')]:
    text=(root/'cpu-reliable-build-v1'/f'{baseline}.cpp').read_text()
    marker='    float error, paramScale, alpha, beta;'
    assert text.count(marker)==1
    text=text.replace(marker,'    double error, paramScale, alpha, beta;')
    marker='            paramScale += qStep[ii] * gradStep[ii];'
    assert text.count(marker)==1
    text=text.replace(marker,'            paramScale += (double)qStep[ii] * gradStep[ii];')
    marker='            alpha -= qStep[ii] * grad[ii];'
    assert text.count(marker)==1
    text=text.replace(marker,'            alpha -= (double)qStep[ii] * projGrad[ii];')
    marker='            beta += precGrad[ii] * gradStep[ii];'
    assert text.count(marker)==1
    text=text.replace(marker,'            beta += (double)precGrad[ii] * gradStep[ii];')
    text=text.replace('error += projGrad[ii] * projGrad[ii];','error += (double)projGrad[ii] * projGrad[ii];')
    text=text.replace('error += gradStep[ii] * gradStep[ii];','error += (double)gradStep[ii] * gradStep[ii];')
    dst=P(name+'.cpp');dst.write_text(text)
    cmd=json.loads((build/'CpuConstantPotentialForce-fixed-compile.json').read_text())['command']
    cmd=[('-I'+str(build/a[2:])) if a.startswith('-I') and not P(a[2:]).is_absolute() else a for a in cmd]
    cmd[-3:]=[str(dst),'-o',name+'.o']
    r=subprocess.run(cmd,capture_output=True,text=True,timeout=90)
    assert r.returncode==0,r.stderr
    link=next(x for x in json.loads((build/'build.json').read_text())['links'] if x['variant']=='fixed')['command']
    link=[(name+'.o' if P(a).stem=='CpuConstantPotentialForce-fixed' else str(build/a)) if a.endswith('.o') else a for a in link]
    P(name).mkdir();link[-1]=name+'/libOpenMMCPU.so'
    r=subprocess.run(link,capture_output=True,text=True,timeout=30)
    assert r.returncode==0,r.stderr
    P(name+'/libOpenMMPME.so').symlink_to(build/'fixed/libOpenMMPME.so')
    records.append({'variant':name,'baseline':baseline,'compile':cmd,'link':link,
        'plugin_sha256':hashlib.sha256(P(link[-1]).read_bytes()).hexdigest(),
        'source_sha256':hashlib.sha256(dst.read_bytes()).hexdigest(),
        'scope':'f64 scalar reductions and recurrence coefficients; alpha numerator uses projected gradient; float32 q and engine unchanged; true native acceptance gate retained.'})
with P('build.json').open('x') as f:json.dump(records,f,indent=2)
print(json.dumps(records),flush=True)
