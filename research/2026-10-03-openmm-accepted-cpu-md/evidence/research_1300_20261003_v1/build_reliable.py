"""Mechanistic CPU ablations, all on the preserved matched build."""
import hashlib
import json
from pathlib import Path
import subprocess

P=Path;root=P('/run/qeq-openmm-20261003-v2');build=root/'cpu-build-v2'
baseline=(root/'cpu-trace-build-v1/fixed-trace.cpp').read_text()
variants=[('reliable',False,True),('homogeneous',True,False),('combined',True,True)]
records=[]
for name,homogeneous,reliable in variants:
    text=baseline
    if homogeneous:
        needle='''        conp.getDerivatives(threads, pmeKernel);
        gradStep.assign(conp.chargeDerivatives.begin(), conp.chargeDerivatives.end());
        for (int ii = 0; ii < numElectrodeParticles; ii++) {
            gradStep[ii] -= grad0[ii];
        }'''
        assert text.count(needle)==1
        text=text.replace(needle,'''        // Evaluate the homogeneous Hessian action, avoiding cancellation
        // between two affine gradients with a large shared constant term.
        std::vector<float> fixedSave(numParticles);
        for(int i=0;i<numParticles;i++)if(conp.sysToElec[i]<0) {
            fixedSave[i]=conp.posq[4*i+3];conp.posq[4*i+3]=0.0f;
        }
        auto potentialSave=conp.electrodePotentials;
        auto fieldSave=conp.externalField;
        std::fill(conp.electrodePotentials.begin(),conp.electrodePotentials.end(),0.0f);
        conp.externalField=fvec4(0.0f);
        auto restoreFixed = [&]() {
            for(int i=0;i<numParticles;i++)if(conp.sysToElec[i]<0)conp.posq[4*i+3]=fixedSave[i];
            conp.electrodePotentials=potentialSave;conp.externalField=fieldSave;
        };
        try {conp.getDerivatives(threads,pmeKernel);}
        catch(...) {restoreFixed();throw;}
        restoreFixed();
        gradStep.assign(conp.chargeDerivatives.begin(),conp.chargeDerivatives.end());''')
    if reliable:
        marker='    int traceIteration=-1;'
        text=text.replace(marker,marker+'\n    int replacements=0;')
        needle='''        if (error <= errorTarget) {
            converged = true;
            break;
        }

        // Project the current gradient with preconditioning.'''
        assert text.count(needle)==1
        text=text.replace(needle,r'''        bool restartDirection=false;
        if(error <= errorTarget) {
            const double recursiveError=std::sqrt((double)error/numElectrodeParticles);
            for(int ii=0;ii<numElectrodeParticles;ii++)
                conp.posq[4*conp.elecToSys[ii]+3]=q[ii];
            conp.getDerivatives(threads,pmeKernel);
            grad.assign(conp.chargeDerivatives.begin(),conp.chargeDerivatives.end());
            offset=0.0;
            if(conp.useChargeConstraint) {
                for(float v:grad)offset+=v;
                offset/=numElectrodeParticles;
            }
            double actualError=0.0;
            for(int ii=0;ii<numElectrodeParticles;ii++) {
                double d=grad[ii]-offset;
                actualError+=d*d;projGrad[ii]=d;
            }
            const bool accepted=actualError <= (double)conp.cgErrorTol*conp.cgErrorTol*numElectrodeParticles;
            std::fprintf(stderr,"{\"gate\":true,\"iteration\":%d,\"recursive_rms\":%.17g,\"true_rms\":%.17g,\"accepted\":%s,\"replacement\":%d}\n",iter,recursiveError,std::sqrt(actualError/numElectrodeParticles),accepted?"true":"false",replacements);
            std::fflush(stderr);
            if(accepted) {traceReason="true_residual";converged=true;break;}
            replacements++;
            restartDirection=true;
            if(replacements>=16)break;
        }

        // Project the current gradient with preconditioning.''')
        marker='''        beta *= paramScale;

        // Update the step vector.'''
        assert text.count(marker)==1
        text=text.replace(marker,'''        beta *= paramScale;
        if(restartDirection)beta=0.0f;

        // Update the step vector.''')
    marker='    for (int iter = 0; iter <= numElectrodeParticles; iter++) {'
    assert text.count(marker)==1
    text=text.replace(marker,'    for (int iter = 0; iter < std::min(numElectrodeParticles+1,256); iter++) {')
    marker='''    if (!converged) {
        throw OpenMMException("Constant potential conjugate gradient iterations not converged");
    }'''
    assert text.count(marker)==1
    text=text.replace(marker,r'''    if (!converged) {
        for(int ii=0;ii<numElectrodeParticles;ii++)conp.posq[4*conp.elecToSys[ii]+3]=q[ii];
        std::ofstream partial("unaccepted-electrode-q.f32",std::ios::binary);
        partial.write(reinterpret_cast<const char*>(q.data()),sizeof(float)*numElectrodeParticles);
        partial.close();
        traceReason="bounded_nonconvergence";traceEndpoint();
        throw OpenMMException("Bounded diagnostic: did not reach the unchanged true residual tolerance");
    }''')
    dst=P(name+'.cpp');dst.write_text(text)
    cmd=json.loads((build/'CpuConstantPotentialForce-fixed-compile.json').read_text())['command']
    cmd=[('-I'+str(build/a[2:])) if a.startswith('-I') and not P(a[2:]).is_absolute() else a for a in cmd]
    cmd[-3:]=[str(dst),'-o',name+'.o']
    result=subprocess.run(cmd,capture_output=True,text=True,timeout=90)
    assert result.returncode==0,result.stderr
    link=next(x for x in json.loads((build/'build.json').read_text())['links'] if x['variant']=='fixed')['command']
    link=[(name+'.o' if P(a).stem=='CpuConstantPotentialForce-fixed' else str(build/a)) if a.endswith('.o') else a for a in link]
    P(name).mkdir();link[-1]=name+'/libOpenMMCPU.so'
    result=subprocess.run(link,capture_output=True,text=True,timeout=30)
    assert result.returncode==0,result.stderr
    P(name+'/libOpenMMPME.so').symlink_to(build/'fixed/libOpenMMPME.so')
    records.append({'variant':name,'homogeneous_hessian':homogeneous,'true_residual_gate':reliable,
        'iteration_cap':256,'replacement_cap':16,'compile':cmd,'link':link,
        'source_sha256':hashlib.sha256(dst.read_bytes()).hexdigest(),
        'plugin_sha256':hashlib.sha256(P(link[-1]).read_bytes()).hexdigest()})
with P('build.json').open('x') as f:json.dump(records,f,indent=2)
print(json.dumps(records),flush=True)
