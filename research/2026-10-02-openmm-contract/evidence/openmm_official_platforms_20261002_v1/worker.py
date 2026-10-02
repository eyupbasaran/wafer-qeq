import datetime as dt
import hashlib
import json
import os
from pathlib import Path
import sys
ROOT=Path(__file__).resolve().parent;OLD=ROOT.parent/'openmm_static_control_20261002_v1'
os.environ['OPENMM_PLUGIN_DIR']=str(ROOT/'disabled-plugins')
sys.path.insert(0,str(OLD/'site'))
import openmm as mm
from openmm import unit
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def main():
    name,platform,method,n,a,gap,width,factor,u=sys.argv[1:]
    n=int(n);a=float(a);gap=float(gap);width=float(width);factor=float(factor);u=float(u)
    if platform=='CPU':
        for dll in ['OpenMMCPU.dll','OpenMMPME.dll']:mm.Platform.loadPluginLibrary(str(OLD/'site/OpenMM.libs/lib/plugins'/dll))
    system=mm.System();system.setDefaultPeriodicBoxVectors(mm.Vec3(n*a,0,0),mm.Vec3(0,n*a,0),mm.Vec3(0,0,4))
    f=mm.ConstantPotentialForce();positions=[]
    for plane in range(2):
        ids=set()
        for i in range(n):
            for j in range(n):
                index=system.addParticle(0);ids.add(index);f.addParticle(0)
                positions.append(mm.Vec3((i+.5)*a,(j+.5)*a,2+(-.5 if plane==0 else .5)*gap))
        f.addElectrode(ids,-u if plane==0 else u,width if plane==0 else width*factor,0)
    f.setUseChargeConstraint(True);f.setChargeConstraintTarget(0)
    f.setConstantPotentialMethod(mm.ConstantPotentialForce.Matrix if method=='matrix' else mm.ConstantPotentialForce.CG)
    f.setUsePreconditioner(method=='pcg');f.setCGErrorTolerance(1e-4)
    f.setCutoffDistance(.4);f.setPMEParameters(6,4*n,4*n,128);system.addForce(f)
    integrator=mm.VerletIntegrator(.001)
    result={'name':name,'utc':dt.datetime.now(dt.timezone.utc).isoformat(),'platform':platform,'method':method,'n':n,'N':2*n*n,'a_nm':a,'gap_nm':gap,'width_nm':width,'second_width_factor':factor,'u_kj_mol_e':u,'version':mm.__version__,'hashes':{'protocol':sha(ROOT/'protocol.json'),'worker':sha(Path(__file__))}}
    try:
        context=mm.Context(system,integrator,mm.Platform.getPlatformByName(platform),{'Threads':'1'} if platform=='CPU' else {})
        context.setPositions(positions)
        state=context.getState(getEnergy=True,getForces=True)
        result.update(status='returned_endpoint',charges_e=list(f.getCharges(context).value_in_unit(unit.elementary_charge)),
                      grand_energy_kj_mol=state.getPotentialEnergy().value_in_unit(unit.kilojoule_per_mole),
                      forces_kj_mol_nm=[list(v) for v in state.getForces().value_in_unit(unit.kilojoule_per_mole/unit.nanometer)],
                      actual_pme=list(f.getPMEParametersInContext(context)),step_count=context.getStepCount())
        assert result['step_count']==0
    except mm.OpenMMException as e:
        result.update(status='native_rejected_no_endpoint',exception=str(e))
    with (ROOT/'runs'/name/'endpoint.json').open('x',encoding='utf-8') as out:json.dump(result,out,indent=2)
    print(json.dumps({'name':name,'status':result['status'],'N':result['N'],'exception':result.get('exception')}),flush=True)
if __name__=='__main__':main()
