"""Decisive static differential-response probe in the upstream SPC/E fixture."""
import ctypes as ct
import gc
import hashlib
import json
import math
import os
from pathlib import Path
import re
import subprocess
import time
import numpy as np
import openmm as mm
from openmm import unit

P = Path
started=time.monotonic()
site=P(mm.__file__).parent.parent
inc=site/'OpenMM.libs/include'
lib=site/'OpenMM.libs/lib'
header=(inc/'openmm/reference/ReferenceConstantPotential.h').read_text()
assert header.count('friend class ReferenceConstantPotentialCGSolver;')==1
header=header.replace('friend class ReferenceConstantPotentialCGSolver;',
                      'friend class ReferenceConstantPotentialCGSolver;\n    friend struct StaticResidualReadback;')
with P('ReferenceConstantPotential.h').open('x') as f:f.write(header)
command=['g++','-shared','-fPIC','-fvisibility=hidden','-O2','-fno-fast-math','-ffp-contract=off','-std=c++17',
         '-I.','-I'+str(inc),'-I'+str(inc/'openmm/reference'),'-I'+str(inc/'openmm/internal'),
         'water_readback.cpp','ReferenceConstantPotential.cpp','-L'+str(lib),'-lOpenMM',
         '-Wl,-rpath,'+str(lib),'-o','libreadback.so']
r=subprocess.run(command,capture_output=True,text=True,timeout=90)
with P('compile.json').open('x') as f:json.dump({'command':command,'code':r.returncode,'stdout':r.stdout,'stderr':r.stderr},f,indent=2)
assert r.returncode==0,r.stderr
bridge=ct.CDLL(str(P('libreadback.so').resolve()))
dp=ct.POINTER(ct.c_double);ip=ct.POINTER(ct.c_int)
bridge.fixed_readback.argtypes=[ct.c_int,ct.c_int,dp,dp,ct.c_int,ip,ip,dp,dp,dp,ct.c_double,ip,dp,dp,dp,ct.c_char_p]
bridge.fixed_readback.restype=ct.c_int
positions=np.empty((966,3),dtype=np.float64)
matches=re.findall(r'positions\[\s*(\d+)\]\s*=\s*Vec3\(([^)]+)\)',P('conp_positions.dat').read_text())
assert len(matches)==966
for i,nums in matches:positions[int(i)]=[float(x) for x in nums.split(',')]
groups=[[i for i in range(300) if (positions[i,0]<1.5)==left] for left in [True,False]]
assert [len(g) for g in groups]==[150,150]
elec=np.array(groups[0]+groups[1],dtype=np.int32)
pairs=np.array([(300+3*w+a,300+3*w+b) for w in range(222) for a,b in [(0,1),(0,2),(1,2)]],dtype=np.int32)
box=np.array([3.,2.,2.]);field=np.array([100.,50.,25.])

def fixture(platform,method,increment):
    system=mm.System()
    system.setDefaultPeriodicBoxVectors(mm.Vec3(3,0,0),mm.Vec3(0,2,0),mm.Vec3(0,0,2))
    force=mm.ConstantPotentialForce()
    for _ in range(300):system.addParticle(0);force.addParticle(0)
    for w in range(222):
        base=300+3*w
        for mass,q in [(15.99943,-.8476),(1.007947,.4238),(1.007947,.4238)]:
            system.addParticle(mass);force.addParticle(q)
        for a,b,d in [(0,1,.1),(0,2,.1),(1,2,.1632980861841278)]:
            system.addConstraint(base+a,base+b,d);force.addException(base+a,base+b,0)
    force.addElectrode(set(groups[0]),100-increment,.05,0)
    force.addElectrode(set(groups[1]),200+increment,.1,0)
    force.setUseChargeConstraint(True);force.setChargeConstraintTarget(0)
    force.setExternalField(mm.Vec3(*field))
    force.setCutoffDistance(1);force.setEwaldErrorTolerance(5e-5)
    force.setCGErrorTolerance(1e-4)
    force.setConstantPotentialMethod(mm.ConstantPotentialForce.Matrix if method=='matrix' else mm.ConstantPotentialForce.CG)
    force.setUsePreconditioner(method=='pcg')
    system.addForce(force)
    integrator=mm.VerletIntegrator(.001)
    props={'Threads':'4'} if platform=='CPU' else {}
    context=mm.Context(system,integrator,mm.Platform.getPlatformByName(platform),props)
    context.setPositions(positions)
    return system,force,integrator,context

def readback(q,increment,alpha,grid):
    params=np.array([[100-increment,.05,0]]*len(groups[0])+[[200+increment,.1,0]]*len(groups[1]),dtype=np.float64)
    gradient=np.empty(300);forces=np.empty((966,3));energy=ct.c_double();error=ct.create_string_buffer(1000)
    grid=np.array(grid,dtype=np.int32)
    code=bridge.fixed_readback(966,300,positions.ctypes.data_as(dp),q.ctypes.data_as(dp),len(pairs),pairs.ctypes.data_as(ip),
         elec.ctypes.data_as(ip),params.ctypes.data_as(dp),box.ctypes.data_as(dp),field.ctypes.data_as(dp),alpha,
         grid.ctypes.data_as(ip),gradient.ctypes.data_as(dp),forces.ctypes.data_as(dp),ct.byref(energy),error)
    assert code==0,error.value
    mean=math.fsum(gradient)/300
    rms=math.sqrt(math.fsum((v-mean)**2 for v in gradient)/300)
    return gradient,forces,energy.value,rms

rows=[]
for platform,method in [('Reference','matrix'),('Reference','pcg'),('CPU','pcg'),('CPU','cg')]:
    f=fixture(platform,method,0.)
    system,force,integrator,context=f
    # One fixed snapshot and one small closed potential excursion; no MD.
    for index,increment in enumerate([0.,.0008,-.0008,0.]):
        if index:
            force.setElectrodeParameters(0,set(groups[0]),100-increment,.05,0)
            force.setElectrodeParameters(1,set(groups[1]),200+increment,.1,0)
            force.updateParametersInContext(context)
        q=np.array(force.getCharges(context).value_in_unit(unit.elementary_charge),dtype=np.float64)
        alpha,*grid=force.getPMEParametersInContext(context)
        if hasattr(alpha,'value_in_unit'):alpha=alpha.value_in_unit(unit.nanometer**-1)
        g,forces,energy,rms=readback(q,increment,float(alpha),grid)
        assert context.getStepCount()==0
        row={'platform':platform,'method':method,'point':index,'increment':increment,'charge_calls':index+1,
             'reference_pme_rms':rms,'rms_over_tau':rms/1e-4,'electrode_charge_left':math.fsum(q[groups[0]]),
             'electrode_charge_right':math.fsum(q[groups[1]]),'neutrality':math.fsum(q[:300]),
             'fixed_q_electrostatic_energy_kj_mol':energy,'q_sha256':hashlib.sha256(q.tobytes()).hexdigest(),
             'alpha':float(alpha),'grid':grid,'charges_e':q.tolist(),'gradient':g.tolist(),'electrostatic_forces_kj_mol_nm':forces.tolist()}
        rows.append(row)
        with P('endpoints.jsonl').open('a') as out:out.write(json.dumps(row)+'\n')
        print(json.dumps({k:v for k,v in row.items() if k not in ('charges_e','gradient','electrostatic_forces_kj_mol_nm')}),flush=True)
    del context,integrator,force,system,f;gc.collect()
summary=[]
reference=[r for r in rows if r['platform']=='Reference' and r['method']=='matrix']
for platform,method in [('Reference','pcg'),('CPU','pcg'),('CPU','cg')]:
    rr=[r for r in rows if r['platform']==platform and r['method']==method]
    actual=(rr[1]['electrode_charge_left']-rr[2]['electrode_charge_left'])/.0016
    expected=(reference[1]['electrode_charge_left']-reference[2]['electrode_charge_left'])/.0016
    maxforce=max(float(np.max(np.abs(np.array(a['electrostatic_forces_kj_mol_nm'])-np.array(b['electrostatic_forces_kj_mol_nm'])))) for a,b in zip(rr,reference))
    summary.append({'platform':platform,'method':method,'max_reference_rms_over_tau':max(r['rms_over_tau'] for r in rr),
         'response_dQleft_dhalfpotential':actual,'matrix_response':expected,'relative_response_error':abs(actual/expected-1),
         'max_abs_electrostatic_force_difference':maxforce})
result={'version':mm.__version__,'endpoints':len(rows),'seconds':time.monotonic()-started,
        'matrix_max_reference_rms':max(r['reference_pme_rms'] for r in reference),'comparisons':summary,
        'scope':'Static upstream 966-particle SPC/E electrostatic fixture. Bond/LJ forces omitted identically: they do not enter charge equations and cancel in force differences. Reference native-PME readback does not solve or change q. CPU readback is a high-precision common-operator comparison, not a native CPU arithmetic residual certificate. No MD.'}
with P('summary.json').open('x') as f:json.dump(result,f,indent=2)
print(json.dumps(result),flush=True)
