"""One fresh Reference context. Never calls Integrator.step or minimizes."""
import datetime as dt
import hashlib
import json
import os
from pathlib import Path
import sys
import time
ROOT=Path(__file__).resolve().parent
os.environ['OPENMM_PLUGIN_DIR']=str(ROOT/'disabled-plugins')
sys.path.insert(0,str(ROOT/'site'))
import openmm as mm
from openmm import unit
import model as M

def main():
    name,charged,method,gauge,polarity=sys.argv[1:]
    charged=bool(int(charged));gauge=int(gauge);polarity=int(polarity)
    pos,fixed,widths,potential=M.fixture(charged,polarity,gauge)
    system=mm.System();system.setDefaultPeriodicBoxVectors(mm.Vec3(4,0,0),mm.Vec3(0,4,0),mm.Vec3(0,0,6))
    f=mm.ConstantPotentialForce()
    for i,q in enumerate(fixed):system.addParticle(0 if i<32 else (15.9994 if i==32 else 1.008));f.addParticle(q)
    for start in [0,16]:f.addElectrode(set(range(start,start+16)),potential[start],widths[start],0)
    f.setUseChargeConstraint(True);f.setChargeConstraintTarget(0)
    f.setConstantPotentialMethod(mm.ConstantPotentialForce.Matrix if method=='matrix' else mm.ConstantPotentialForce.CG)
    f.setUsePreconditioner(method=='pcg');f.setCGErrorTolerance(1e-6)
    f.setCutoffDistance(M.CUT);f.setPMEParameters(M.ALPHA,*M.MESH)
    for i,j in M.PAIRS:f.addException(i,j,0)
    f.setForceGroup(0);system.addForce(f)
    bond=mm.HarmonicBondForce();bond.setForceGroup(1)
    for i,j in M.PAIRS[:2]:bond.addBond(i,j,M.R0,2*M.KBOND)
    bond.setUsesPeriodicBoundaryConditions(True);system.addForce(bond)
    angle=mm.HarmonicAngleForce();angle.setForceGroup(1)
    angle.addAngle(33,32,34,M.THETA0,2*M.KANGLE);angle.setUsesPeriodicBoundaryConditions(True);system.addForce(angle)
    integrator=mm.VerletIntegrator(.001)
    start=time.monotonic();context=mm.Context(system,integrator,mm.Platform.getPlatformByName('Reference'));context.setPositions(pos)
    state=context.getState(getEnergy=True,getForces=True)
    charges=[float(q.value_in_unit(unit.elementary_charge)) if hasattr(q,'value_in_unit') else float(q) for q in f.getCharges(context)]
    force_unit=unit.kilojoule_per_mole/unit.nanometer
    forces=[list(v) for v in state.getForces().value_in_unit(force_unit)]
    bonded=context.getState(getEnergy=True,getForces=True,groups=2)
    electro=context.getState(getEnergy=True,getForces=True,groups=1)
    fd=[]
    if gauge==0 and polarity==1:
        for h in [1e-4,5e-5]:
            vals=[]
            for i in [32,33,34]:
                for j in range(3):
                    energies=[]
                    for sign in [-1,1]:
                        moved=[r.copy() for r in pos];moved[i][j]+=sign*h;context.setPositions(moved)
                        energies.append(context.getState(getEnergy=True).getPotentialEnergy().value_in_unit(unit.kilojoule_per_mole))
                    vals.append({'particle':i,'axis':j,'force':-(energies[1]-energies[0])/(2*h),'energies':energies})
            fd.append({'h_nm':h,'components':vals})
        context.setPositions(pos)
    result={'name':name,'utc':dt.datetime.now(dt.timezone.utc).isoformat(),'openmm_version':mm.__version__,'platform':context.getPlatform().getName(),'method':method,'charged_solute':charged,'gauge_volt':gauge,'polarity':polarity,'actual_pme':list(f.getPMEParametersInContext(context)),'positions_nm':pos,'fixed_charges':fixed,'charges_e':charges,'forces_kj_mol_nm':forces,'grand_energy_kj_mol':state.getPotentialEnergy().value_in_unit(unit.kilojoule_per_mole),'electrostatic_grand_energy_kj_mol':electro.getPotentialEnergy().value_in_unit(unit.kilojoule_per_mole),'bonded_energy_kj_mol':bonded.getPotentialEnergy().value_in_unit(unit.kilojoule_per_mole),'bonded_forces_kj_mol_nm':[list(v) for v in bonded.getForces().value_in_unit(force_unit)],'finite_differences':fd,'elapsed_seconds_observational_only':time.monotonic()-start,'step_count':context.getStepCount(),'hashes':{p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in [ROOT/'protocol.json',ROOT/'model.py',Path(__file__)]}}
    assert result['step_count']==0
    d=ROOT/'runs'/name
    with (d/'endpoint.json').open('x',encoding='utf-8') as out:json.dump(result,out,indent=2)
    print(json.dumps({'name':name,'seconds':result['elapsed_seconds_observational_only'],'total_q':sum(charges),'pme':result['actual_pme'],'version':mm.__version__}),flush=True)

if __name__=='__main__':main()
