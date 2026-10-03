"""Diagnostic CPU evaluator at externally supplied charges; no CG updates."""
import hashlib
import json
from pathlib import Path
import subprocess

P=Path
root=P('/run/qeq-openmm-20261003-v2')
build=root/'cpu-build-v2'
source=(root/'cpu-trace-build-v1/original-trace.cpp').read_text()
source='#include <cstdlib>\n'+source
needle='''    // Set initial guess charges as linear extrapolations from the current and'''
assert source.count(needle)==1
source=source.replace(needle,r'''
    // Diagnostic only: evaluate the native engine gradient at supplied q.
    // The input contains all particle charges, in system-index order.
    const char* fixedFile=std::getenv("QEQ_FIXED_CHARGES");
    if(fixedFile && *fixedFile) {
        std::vector<float> supplied(numParticles);
        std::ifstream in(fixedFile,std::ios::binary);
        in.read(reinterpret_cast<char*>(supplied.data()),sizeof(float)*numParticles);
        if(!in || in.peek()!=std::ifstream::traits_type::eof())
            throw OpenMMException("Invalid fixed-charge diagnostic input");
        for(int i=0;i<numParticles;i++) {
            if(!std::isfinite(supplied[i]))throw OpenMMException("Nonfinite supplied charge");
            if(conp.sysToElec[i]<0 && supplied[i]!=conp.posq[4*i+3])
                throw OpenMMException("Supplied fixed-ion charge mismatch");
        }
        for(int ii=0;ii<numElectrodeParticles;ii++)
            conp.posq[4*conp.elecToSys[ii]+3]=supplied[conp.elecToSys[ii]];
        traceReason="external_fixed_q";
        traceEndpoint();
        return;
    }

'''+needle)
dst=P('fixed-readback.cpp');dst.write_text(source)
cmd=json.loads((build/'CpuConstantPotentialForce-compile.json').read_text())['command']
cmd=[('-I'+str(build/a[2:])) if a.startswith('-I') and not P(a[2:]).is_absolute() else a for a in cmd]
cmd[-3:]=[str(dst),'-o','fixed-readback.o']
r=subprocess.run(cmd,capture_output=True,text=True,timeout=90)
assert r.returncode==0,r.stderr
record=json.loads((build/'build.json').read_text())
link=next(x for x in record['links'] if x['variant']=='original')['command']
link=[('fixed-readback.o' if P(a).stem=='CpuConstantPotentialForce' else str(build/a)) if a.endswith('.o') else a for a in link]
P('readback').mkdir();link[-1]='readback/libOpenMMCPU.so'
r=subprocess.run(link,capture_output=True,text=True,timeout=30)
assert r.returncode==0,r.stderr
P('readback/libOpenMMPME.so').symlink_to(build/'original/libOpenMMPME.so')
with P('build.json').open('x') as f:json.dump({'compile':cmd,'link':link,'sha256':hashlib.sha256(P(link[-1]).read_bytes()).hexdigest(),
    'scope':'Native CPU gradient at supplied float32 charges; no solver iteration, unchanged fixed-ion charges and unchanged q during readback.'},f,indent=2)
print(P('build.json').read_text(),flush=True)
