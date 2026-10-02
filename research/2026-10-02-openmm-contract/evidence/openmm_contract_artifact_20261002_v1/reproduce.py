"""Three small black-box cases; no native build, NumPy, or integrator steps.

Requires an already available OpenMM installation. Does not install anything.
Only the built-in Reference platform is used; plugin autoload is disabled.
"""
import argparse
import json
import os
from pathlib import Path
import sys
import tempfile
from contracts import zero_charge_witness


def run_case(mm,unit,n,method):
    a=.288;gap=.288;width=.08;u=2e-4;tol=1e-4
    system=mm.System()
    system.setDefaultPeriodicBoxVectors(mm.Vec3(n*a,0,0),mm.Vec3(0,n*a,0),mm.Vec3(0,0,4))
    force=mm.ConstantPotentialForce();positions=[]
    targets=[]
    for plane in range(2):
        ids=set()
        for i in range(n):
            for j in range(n):
                ids.add(system.addParticle(0));force.addParticle(0)
                positions.append(mm.Vec3((i+.5)*a,(j+.5)*a,2+(plane-.5)*gap))
                targets.append(-u if plane==0 else u)
        force.addElectrode(ids,-u if plane==0 else u,width,0)
    force.setUseChargeConstraint(True);force.setChargeConstraintTarget(0)
    force.setConstantPotentialMethod(mm.ConstantPotentialForce.Matrix if method=='matrix' else mm.ConstantPotentialForce.CG)
    force.setUsePreconditioner(method=='pcg');force.setCGErrorTolerance(tol)
    force.setCutoffDistance(.4);force.setPMEParameters(6,4*n,4*n,128)
    system.addForce(force)
    integrator=mm.VerletIntegrator(.001)
    context=mm.Context(system,integrator,mm.Platform.getPlatformByName('Reference'))
    context.setPositions(positions)
    charges=list(force.getCharges(context).value_in_unit(unit.elementary_charge))
    assert context.getStepCount()==0
    return {'n':n,'particles':2*n*n,'method':method,'charges_e':charges,
            'potential_half_difference_kj_mol_e':u,'tolerance_kj_mol_e':tol,
            'platform':context.getPlatform().getName(),'version':mm.__version__,
            'actual_pme':list(force.getPMEParametersInContext(context)),
            'step_count':context.getStepCount(),
            'exact_witness':zero_charge_witness(charges,targets,tol)}


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('--site',type=Path,help='Optional existing extracted wheel site directory; no installation')
    parser.add_argument('--output',type=Path,required=True,help='New JSON output file; overwrite refused')
    args=parser.parse_args()
    if args.output.exists():raise FileExistsError(args.output)
    if args.site is not None:sys.path.insert(0,str(args.site.resolve()))
    with tempfile.TemporaryDirectory(prefix='openmm-reference-empty-plugins-') as disabled:
        os.environ['OPENMM_PLUGIN_DIR']=disabled
        import openmm as mm
        from openmm import unit
        results=[run_case(mm,unit,4,'matrix'),run_case(mm,unit,64,'cg'),run_case(mm,unit,64,'pcg')]
    payload={'cases':results,'scope':'Static ideal capacitor. Exact zero-charge witness only; nonzero outcomes are not certified by this simple checker. No plugin, MD, speed or production chemistry claim.'}
    with args.output.open('x',encoding='utf-8') as f:json.dump(payload,f,indent=2)
    print(json.dumps([{'method':r['method'],'n':r['n'],'verdict':r['exact_witness']['verdict']} for r in results]))


if __name__=='__main__':main()
