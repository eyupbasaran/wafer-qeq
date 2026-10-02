import datetime as dt
import hashlib
import json
import os
from pathlib import Path
import sys
ROOT=Path(__file__).resolve().parent
OLD=ROOT.parent/'openmm_static_control_20261002_v1'
os.environ['OPENMM_PLUGIN_DIR']=str(OLD/'disabled-plugins');sys.path.insert(0,str(OLD/'site'))
import openmm as mm
from openmm import unit
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def main():
    name,d,u,method=sys.argv[1:];d=float(d);u=float(u)
    system=mm.System();system.setDefaultPeriodicBoxVectors(mm.Vec3(4,0,0),mm.Vec3(0,4,0),mm.Vec3(0,0,4))
    force=mm.ConstantPotentialForce()
    for i,potential in enumerate([-u,u]):system.addParticle(0);force.addParticle(0);force.addElectrode({i},potential,.1,0)
    force.setUseChargeConstraint(True);force.setChargeConstraintTarget(0)
    force.setConstantPotentialMethod(mm.ConstantPotentialForce.Matrix if method=='matrix' else mm.ConstantPotentialForce.CG)
    force.setUsePreconditioner(method=='pcg');force.setCGErrorTolerance(1e-6)
    force.setCutoffDistance(1.5);force.setPMEParameters(3,96,96,96);system.addForce(force)
    integrator=mm.VerletIntegrator(.001);context=mm.Context(system,integrator,mm.Platform.getPlatformByName('Reference'))
    context.setPositions([mm.Vec3(1,2,2),mm.Vec3(1+d,2,2)])
    state=context.getState(getEnergy=True,getForces=True)
    charges=list(force.getCharges(context).value_in_unit(unit.elementary_charge))
    result={'utc':dt.datetime.now(dt.timezone.utc).isoformat(),'name':name,'d_nm':d,'u_kj_mol_e':u,'method':method,'charges_e':charges,'grand_energy_kj_mol':state.getPotentialEnergy().value_in_unit(unit.kilojoule_per_mole),'forces_kj_mol_nm':[list(v) for v in state.getForces().value_in_unit(unit.kilojoule_per_mole/unit.nanometer)],'actual_pme':list(force.getPMEParametersInContext(context)),'platform':context.getPlatform().getName(),'version':mm.__version__,'step_count':context.getStepCount(),'hashes':{'protocol':sha(ROOT/'protocol.json'),'worker':sha(Path(__file__))}}
    assert result['step_count']==0
    with (ROOT/'runs'/name/'endpoint.json').open('x',encoding='utf-8') as f:json.dump(result,f,indent=2)
    print(json.dumps(result),flush=True)
if __name__=='__main__':main()
