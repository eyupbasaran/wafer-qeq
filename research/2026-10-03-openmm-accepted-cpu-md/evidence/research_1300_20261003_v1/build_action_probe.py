"""Observe affine cancellation on the original solver's actual directions."""
import hashlib
import json
from pathlib import Path
import subprocess

P=Path;root=P('/run/qeq-openmm-20261003-v2');build=root/'cpu-build-v2'
text=(root/'cpu-trace-build-v1/original-trace.cpp').read_text()
needle='    // Set initial guess charges as linear extrapolations from the current and'
assert text.count(needle)==1
text=text.replace(needle,r'''
    auto probeAction = [&](const char* role) {
        std::vector<float> qSave(numParticles);
        for(int i=0;i<numParticles;i++)qSave[i]=conp.posq[4*i+3];
        auto derivSave=conp.chargeDerivatives;
        auto potentials=conp.electrodePotentials;
        auto field=conp.externalField;
        auto restoreAll = [&]() {
            for(int i=0;i<numParticles;i++)conp.posq[4*i+3]=qSave[i];
            conp.electrodePotentials=potentials;conp.externalField=field;
            conp.chargeDerivatives=derivSave;
        };
        std::vector<float> scaled(numElectrodeParticles),homogeneous(numElectrodeParticles);
        try {
            for(int ii=0;ii<numElectrodeParticles;ii++)
                conp.posq[4*conp.elecToSys[ii]+3]=(double)qStep[ii]*numElectrodeParticles;
            conp.getDerivatives(threads,pmeKernel);
            for(int ii=0;ii<numElectrodeParticles;ii++)
                scaled[ii]=(conp.chargeDerivatives[ii]-grad0[ii])/(float)numElectrodeParticles;
            for(int i=0;i<numParticles;i++)if(conp.sysToElec[i]<0)conp.posq[4*i+3]=0.0f;
            for(int ii=0;ii<numElectrodeParticles;ii++)conp.posq[4*conp.elecToSys[ii]+3]=qStep[ii];
            std::fill(conp.electrodePotentials.begin(),conp.electrodePotentials.end(),0.0f);
            conp.externalField=fvec4(0.0f);
            conp.getDerivatives(threads,pmeKernel);
            homogeneous=conp.chargeDerivatives;
        } catch(...) {restoreAll();throw;}
        restoreAll();
        auto dotProjected = [&](const std::vector<float>& a,const std::vector<float>& b) {
            double ma=0,mb=0;
            if(conp.useChargeConstraint){for(int ii=0;ii<numElectrodeParticles;ii++){ma+=a[ii];mb+=b[ii];}ma/=numElectrodeParticles;mb/=numElectrodeParticles;}
            double sum=0;for(int ii=0;ii<numElectrodeParticles;ii++)sum+=(a[ii]-ma)*(b[ii]-mb);
            return sum;
        };
        std::vector<float> originalDifference(numElectrodeParticles),scaledDifference(numElectrodeParticles);
        for(int ii=0;ii<numElectrodeParticles;ii++) {
            originalDifference[ii]=gradStep[ii]-homogeneous[ii];
            scaledDifference[ii]=scaled[ii]-homogeneous[ii];
        }
        double denominator=dotProjected(homogeneous,homogeneous);
        static int probeSerial=0;char file[128];std::snprintf(file,sizeof(file),"action-%03d.f32",probeSerial++);
        std::ofstream out(file,std::ios::binary);
        for(auto v:{&qStep,&gradStep,&scaled,&homogeneous})out.write(reinterpret_cast<const char*>(v->data()),sizeof(float)*numElectrodeParticles);
        out.close();
        std::fprintf(stderr,"{\"action_probe\":true,\"N\":%d,\"iteration\":%d,\"role\":\"%s\",\"p_rms\":%.17g,\"homogeneous_projected_rms\":%.17g,\"relative_affine_discrepancy\":%.17g,\"relative_scaled_affine_discrepancy\":%.17g,\"file\":\"%s\"}\n",numElectrodeParticles,traceIteration,role,std::sqrt(dotProjected(qStep,qStep)/numElectrodeParticles),std::sqrt(denominator/numElectrodeParticles),std::sqrt(dotProjected(originalDifference,originalDifference)/denominator),std::sqrt(dotProjected(scaledDifference,scaledDifference)/denominator),file);
        std::fflush(stderr);
    };

'''+needle)
needle='''        // If A qStep is small enough, stop to prevent, e.g., division by'''
assert text.count(needle)==1
text=text.replace(needle,'''        if(iter==0)probeAction("first");

'''+needle)
needle='''            converged = true;
            break;'''
assert text.count(needle)==2
text=text.replace(needle,'''            probeAction(traceReason);
'''+needle)
dst=P('action-probe.cpp');dst.write_text(text)
cmd=json.loads((build/'CpuConstantPotentialForce-compile.json').read_text())['command']
cmd=[('-I'+str(build/a[2:])) if a.startswith('-I') and not P(a[2:]).is_absolute() else a for a in cmd]
cmd[-3:]=[str(dst),'-o','action-probe.o']
r=subprocess.run(cmd,capture_output=True,text=True,timeout=90);assert r.returncode==0,r.stderr
link=next(x for x in json.loads((build/'build.json').read_text())['links'] if x['variant']=='original')['command']
link=[('action-probe.o' if P(a).stem=='CpuConstantPotentialForce' else str(build/a)) if a.endswith('.o') else a for a in link]
P('probe').mkdir();link[-1]='probe/libOpenMMCPU.so'
r=subprocess.run(link,capture_output=True,text=True,timeout=30);assert r.returncode==0,r.stderr
P('probe/libOpenMMPME.so').symlink_to(build/'original/libOpenMMPME.so')
with P('build.json').open('x') as f:json.dump({'compile':cmd,'link':link,
    'plugin_sha256':hashlib.sha256(P(link[-1]).read_bytes()).hexdigest(),
    'scope':'On original actual qStep, compare affine action to homogeneous action and N-amplified affine action, then restore all charges, electrode potentials, field and derivative vector. Fixed native arithmetic, not an exact Hessian oracle.'},f,indent=2)
print(P('build.json').read_text(),flush=True)
