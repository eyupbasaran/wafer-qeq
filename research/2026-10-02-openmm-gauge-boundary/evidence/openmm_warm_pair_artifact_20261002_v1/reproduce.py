"""Public-API warm charge-pair audit; only built-in OpenMM Reference is used."""
import argparse
import gc
import hashlib
import json
import math
import os
from pathlib import Path
import struct
import sys
from contracts import identical_charge_pair_witness

VOLT=96.48533212331002
TAU=1e-4

def create(mm,n,u,preconditioned):
    system=mm.System();positions=[];electrodes=[]
    system.setDefaultPeriodicBoxVectors(mm.Vec3(n*.288,0,0),mm.Vec3(0,n*.288,0),mm.Vec3(0,0,4))
    force=mm.ConstantPotentialForce()
    for plane in range(2):
        ids=set()
        for i in range(n):
            for j in range(n):
                ids.add(system.addParticle(0));force.addParticle(0)
                positions.append(mm.Vec3((i+.5)*.288,(j+.5)*.288,2+(plane-.5)*.288))
        electrodes.append(ids);force.addElectrode(ids,-u if plane==0 else u,.08,0)
    force.setUseChargeConstraint(True);force.setChargeConstraintTarget(0)
    force.setConstantPotentialMethod(mm.ConstantPotentialForce.CG);force.setUsePreconditioner(preconditioned)
    force.setCGErrorTolerance(TAU);force.setCutoffDistance(.4);force.setPMEParameters(6,4*n,4*n,128)
    system.addForce(force);integrator=mm.VerletIntegrator(.001)
    context=mm.Context(system,integrator,mm.Platform.getPlatformByName('Reference'))
    context.setPositions(positions)
    return system,force,integrator,context,electrodes

def run_group(mm,unit,n,group):
    indices=[-1] if group=='pcg-cold-control' else [-2,-1]
    owners=None;rows=[]
    for index in indices:
        u=VOLT+index*8*TAU
        if owners is None:owners=create(mm,n,u,group!='cg-warm')
        else:
            for plane in range(2):owners[1].setElectrodeParameters(plane,owners[4][plane],-u if plane==0 else u,.08,0)
            owners[1].updateParametersInContext(owners[3])
        q=list(owners[1].getCharges(owners[3]).value_in_unit(unit.elementary_charge))
        assert len(q)==2*n*n and all(math.isfinite(v) for v in q) and owners[3].getStepCount()==0
        alpha,nx,ny,nz=owners[1].getPMEParametersInContext(owners[3]);assert (nx,ny,nz)==(4*n,4*n,128)
        rows.append({'index':index,'target_low':-u,'target_high':u,'charges_e':q,'step_count':0,
                     'mesh':[nx,ny,nz],'alpha_reported':str(alpha),'charge_sha256':hashlib.sha256(struct.pack('<'+str(len(q))+'d',*q)).hexdigest()})
    del owners;gc.collect()
    return rows

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--n',type=int,choices=[96,100],default=100)
    parser.add_argument('--site',type=Path,help='Optional existing extracted-wheel site, not an installer.')
    parser.add_argument('--output',type=Path,required=True,help='A new JSON file; existing files are never overwritten.')
    args=parser.parse_args();assert not args.output.exists(),'Output must be a new path'
    os.environ['OPENMM_PLUGIN_DIR']=str(Path(__file__).resolve().parent/'plugins-disabled')
    if args.site:sys.path.insert(0,str(args.site.resolve()))
    import openmm as mm
    from openmm import unit
    groups={g:run_group(mm,unit,args.n,g) for g in ['pcg-warm','cg-warm','pcg-cold-control']}
    findings={};N=2*args.n*args.n
    for group in ['pcg-warm','cg-warm']:
        a,b=groups[group]
        va=[a['target_low']]*(N//2)+[a['target_high']]*(N//2)
        vb=[b['target_low']]*(N//2)+[b['target_high']]*(N//2)
        findings[group]=identical_charge_pair_witness(a['charges_e'],b['charges_e'],va,vb,TAU)
    def error(a,b):return max(abs(x-y)/max(1.,abs(x),abs(y)) for x,y in zip(a,b))
    first=error(groups['pcg-warm'][0]['charges_e'],groups['cg-warm'][0]['charges_e'])
    second=error(groups['pcg-cold-control'][0]['charges_e'],groups['cg-warm'][1]['charges_e'])
    result={'version':mm.__version__,'platform':'Reference','n':args.n,'N':N,'tolerance_kj_mol_e':TAU,
        'contexts':3,'charge_solver_calls':5,'integration_steps':0,'energy_and_force_evaluations_requested':0,
        'findings':findings,'controls':{'first_point_scaled_charge_difference':first,'second_cold_control_scaled_charge_difference':second,
        'both_within_predeclared_1e_minus7_gate':first<=1e-7 and second<=1e-7},'groups':groups,
        'scope':'One-sided exact full-vector witness. A proven inconsistent pair means at least one endpoint violates the potential-gradient contract. A different-vector label does not certify either endpoint. Reference-only static test; no MD or native derivative reader.'}
    with args.output.open('x',encoding='utf-8') as f:json.dump(result,f,indent=2)
    print(json.dumps({k:v for k,v in result.items() if k!='groups'},indent=2))
if __name__=='__main__':main()
