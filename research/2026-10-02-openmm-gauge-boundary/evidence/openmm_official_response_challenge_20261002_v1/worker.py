"""Official existing wheel, Reference only; no plugin or trajectory execution."""
import gc
import json
import os
from pathlib import Path
import sys

ROOT=Path(__file__).resolve().parent
os.environ['OPENMM_PLUGIN_DIR']=str(ROOT/'disabled-plugins')
sys.path.insert(0,str(ROOT.parent/'openmm_static_control_20261002_v1/site'))
import openmm as mm
from openmm import unit

VOLT=96.48533212331002

def create(n,u,gauge,factor,method):
    system=mm.System()
    system.setDefaultPeriodicBoxVectors(mm.Vec3(n*.288,0,0),mm.Vec3(0,n*.288,0),mm.Vec3(0,0,4))
    force=mm.ConstantPotentialForce();positions=[];electrodes=[]
    for plane in range(2):
        ids=set()
        for i in range(n):
            for j in range(n):
                ids.add(system.addParticle(0));force.addParticle(0)
                positions.append(mm.Vec3((i+.5)*.288,(j+.5)*.288,2+(plane-.5)*.288))
        electrodes.append(ids)
        force.addElectrode(ids,gauge+(-u if plane==0 else u),.08*(1 if plane==0 else factor),0)
    force.setUseChargeConstraint(True);force.setChargeConstraintTarget(0)
    force.setConstantPotentialMethod(mm.ConstantPotentialForce.Matrix if method=='matrix' else mm.ConstantPotentialForce.CG)
    force.setUsePreconditioner(method=='pcg');force.setCGErrorTolerance(1e-4)
    force.setCutoffDistance(.4);force.setPMEParameters(6,4*n,4*n,128)
    system.addForce(force)
    integrator=mm.VerletIntegrator(.001)
    context=mm.Context(system,integrator,mm.Platform.getPlatformByName('Reference'))
    context.setPositions(positions)
    return system,force,integrator,context,electrodes

def main():
    fixture,method,mode=sys.argv[1:]
    protocol=json.loads((ROOT/'protocol.json').read_text())
    case=next(c for c in protocol['fixtures'] if c['name']==fixture)
    assert method in ['matrix','cg','pcg'] and mode in ['warm','cold','qualification']
    assert (method=='matrix')==(mode=='qualification')
    assert mm.__version__=='8.6.1'
    n=4 if method=='matrix' else 128
    indices=[0] if method=='matrix' else protocol['sequence_indices']
    owners=None
    for point,index in enumerate(indices):
        u=case['bias_volts']*VOLT+index*8e-4;gauge=case['gauge_volts']*VOLT
        if owners is None or mode=='cold':
            owners=None;gc.collect()
            owners=create(n,u,gauge,case['width_factor'],method)
        else:
            force,context,electrodes=owners[1],owners[3],owners[4]
            for plane in range(2):
                force.setElectrodeParameters(plane,electrodes[plane],gauge+(-u if plane==0 else u),.08*(1 if plane==0 else case['width_factor']),0)
            force.updateParametersInContext(context)
            del force,context,electrodes
        q=list(owners[1].getCharges(owners[3]).value_in_unit(unit.elementary_charge))
        assert owners[3].getStepCount()==0
        print(json.dumps({'fixture':fixture,'method':method,'mode':mode,'point':point,'index':index,'n':n,'N':2*n*n,
                          'width_factor':case['width_factor'],'half_potential_kj_mol_e':u,'gauge_kj_mol_e':gauge,
                          'target_low_kj_mol_e':gauge-u,'target_high_kj_mol_e':gauge+u,
                          'step_count':0,'platform':'Reference','version':mm.__version__,'charges_e':q}),flush=True)

if __name__=='__main__':main()
