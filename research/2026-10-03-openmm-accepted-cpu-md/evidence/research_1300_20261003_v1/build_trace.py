"""Two diagnostic CPU plugins with true native residual at the returned q."""
import hashlib
import json
from pathlib import Path
import subprocess

P=Path;build=P('/run/qeq-openmm-20261003-v2/cpu-build-v2')
record=json.loads((build/'build.json').read_text())
injection=r'''
    int traceIteration=-1;
    double traceApRms=-1;
    const char* traceReason="unknown";
    auto traceEndpoint = [&]() {
        std::vector<float> before(numElectrodeParticles);
        for(int ii=0;ii<numElectrodeParticles;ii++)before[ii]=conp.posq[4*conp.elecToSys[ii]+3];
        conp.getDerivatives(threads,pmeKernel);
        double mean=0;
        if(conp.useChargeConstraint) {
            for(float x:conp.chargeDerivatives)mean+=x;
            mean/=numElectrodeParticles;
        }
        double ss=0;
        for(float x:conp.chargeDerivatives){double d=x-mean;ss+=d*d;}
        bool preserved=true;
        for(int ii=0;ii<numElectrodeParticles;ii++) {
            float after=conp.posq[4*conp.elecToSys[ii]+3];
            if(std::memcmp(&after,&before[ii],sizeof(float)))preserved=false;
        }
        static int serial=0;
        char name[128];std::snprintf(name,sizeof(name),"native-gradient-%03d.f32",serial++);
        std::ofstream out(name,std::ios::binary);
        out.write(reinterpret_cast<const char*>(conp.chargeDerivatives.data()),sizeof(float)*numElectrodeParticles);
        out.close();
        std::fprintf(stderr,"{\"native_trace\":true,\"N\":%d,\"iteration\":%d,\"reason\":\"%s\",\"preconditioner_active\":%s,\"rms\":%.17g,\"tau\":%.17g,\"ap_rms\":%.17g,\"charge_words_preserved\":%s,\"gradient_file\":\"%s\"}\n",numElectrodeParticles,traceIteration,traceReason,precondActivated?"true":"false",std::sqrt(ss/numElectrodeParticles),(double)conp.cgErrorTol,traceApRms,preserved?"true":"false",name);
        std::fflush(stderr);
        if(!preserved)throw OpenMMException("Diagnostic readback changed q");
    };
'''
compile_records=[];links=[]
for variant in ['original','fixed']:
    original=build/('source/platforms/cpu/src/CpuConstantPotentialForce.cpp' if variant=='original' else 'CpuConstantPotentialForce-fixed.cpp')
    text=original.read_text()
    text='#include <cstdio>\n#include <cstring>\n#include <fstream>\n'+text
    marker='    const float errorTarget = conp.cgErrorTol * conp.cgErrorTol * numElectrodeParticles;'
    assert text.count(marker)==1;text=text.replace(marker,marker+injection)
    marker='''    if (error <= errorTarget) {
        return;
    }'''
    assert text.count(marker)==1;text=text.replace(marker,'''    if (error <= errorTarget) {
        traceReason="initial_residual";traceEndpoint();
        return;
    }''')
    marker='    for (int iter = 0; iter <= numElectrodeParticles; iter++) {'
    assert text.count(marker)==1;text=text.replace(marker,marker+'\n        traceIteration=iter;')
    if variant=='original':
        marker='''        if (error <= errorTarget) {
            converged = true;
            break;
        }

        // Evaluate the scalar'''
        assert text.count(marker)==1;text=text.replace(marker,'''        traceApRms=std::sqrt((double)error/numElectrodeParticles);
        if (error <= errorTarget) {
            traceReason="small_ap";
            converged = true;
            break;
        }

        // Evaluate the scalar''')
    marker='''        // Check for convergence.
        error = 0.0f;'''
    assert text.count(marker)==1;text=text.replace(marker,'''        // Check for convergence.
        traceReason="recursive_residual";
        error = 0.0f;''')
    marker='''        conp.posq[4 * conp.elecToSys[ii] + 3] = q[ii];
    }
}

void CpuConstantPotentialCGSolver::ensureValid'''
    assert text.count(marker)==1;text=text.replace(marker,'''        conp.posq[4 * conp.elecToSys[ii] + 3] = q[ii];
    }
    traceEndpoint();
}

void CpuConstantPotentialCGSolver::ensureValid''')
    dst=P(variant+'-trace.cpp');dst.write_text(text)
    base=json.loads((build/('CpuConstantPotentialForce'+('' if variant=='original' else '-fixed')+'-compile.json')).read_text())
    cmd=base['command']
    # Resolve all relative include paths and compile inputs against the preserved build.
    converted=[]
    for arg in cmd:
        if arg.startswith('-I') and not P(arg[2:]).is_absolute():arg='-I'+str(build/arg[2:])
        converted.append(arg)
    converted[-3:]=[str(dst),'-o',variant+'-trace.o']
    r=subprocess.run(converted,capture_output=True,text=True,timeout=90)
    compile_records.append({'variant':variant,'command':converted,'code':r.returncode,'stderr':r.stderr})
    assert r.returncode==0,r.stderr
    link=next(l for l in record['links'] if l['variant']==variant)['command']
    output=P(variant);output.mkdir()
    cmd=[]
    for arg in link:
        if arg.endswith('.o'):
            arg=variant+'-trace.o' if P(arg).stem in ['CpuConstantPotentialForce','CpuConstantPotentialForce-fixed'] else str(build/arg)
        cmd.append(arg)
    cmd[-1]=str(output/'libOpenMMCPU.so')
    r=subprocess.run(cmd,capture_output=True,text=True,timeout=30)
    assert r.returncode==0,r.stderr
    (output/'libOpenMMPME.so').symlink_to(build/variant/'libOpenMMPME.so')
    links.append({'variant':variant,'command':cmd,'sha256':hashlib.sha256((output/'libOpenMMCPU.so').read_bytes()).hexdigest()})
with P('trace-build.json').open('x') as f:json.dump({'compile':compile_records,'links':links,
     'scope':'Native CPU derivative evaluated only after restoring endpoint q; saves f32 gradient and verifies q words unchanged. This is diagnostic instrumentation, not an official binary.'},f,indent=2)
print(json.dumps({'links':links}),flush=True)
