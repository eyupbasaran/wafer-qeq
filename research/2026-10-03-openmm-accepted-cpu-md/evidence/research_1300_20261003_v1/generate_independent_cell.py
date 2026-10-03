"""Larger coupled full-force-field water trajectory with independent velocities."""
import hashlib
import json
import math
import os
from pathlib import Path
import re
import time

os.environ['OPENMM_CPU_THREADS']='1'
os.environ['QEQ_CPU_THREADS']='1'
import numpy as np
import openmm as mm
from openmm import unit
from water_support import Water

spec=json.loads(Path('independent_cell_protocol_v1.json').read_text())
w=Water(2)
base=w.positions[:966].copy()
system,force,dummy,temporary=w.context('Reference','matrix')
del temporary,dummy
bonds=mm.HarmonicBondForce()
bonds.setUsesPeriodicBoundaryConditions(True)
pairs=re.findall(r'\{\s*(\d+)\s*,\s*(\d+)\s*\}',Path('conp_bond_indices.dat').read_text())
assert len(pairs)==1600
for j in range(2):
    for h in range(2):
        cell=2*j+h
        for a,b in pairs:
            a,b=int(a),int(b)
            d=base[b]-base[a]
            nearest=np.rint(d/np.array([3.,2.,2.])).astype(int)
            other=2*((j-nearest[1])%2)+(h-nearest[2])%2
            ia,ib=966*cell+a,966*other+b
            actual=w.positions[ib]-w.positions[ia]
            actual-=w.box*np.rint(actual/w.box)
            expected=d-np.array([3.,2.,2.])*nearest
            assert np.max(np.abs(actual-expected))<1e-12
            bonds.addBond(ia,ib,.28284271247461906,10000)
system.addForce(bonds)
lj=mm.NonbondedForce()
lj.setNonbondedMethod(mm.NonbondedForce.CutoffPeriodic)
lj.setCutoffDistance(1)
for cell in range(4):
    for _ in range(300):
        lj.addParticle(0,.25,1)
    for water in range(222):
        a=966*cell+300+3*water
        system.addConstraint(a,a+1,.1)
        system.addConstraint(a,a+2,.1)
        system.addConstraint(a+1,a+2,.1632980861841278)
        lj.addParticle(0,.3165719505039882,.6497752)
        lj.addParticle(0,1,0)
        lj.addParticle(0,1,0)
        for i,j in [(a,a+1),(a,a+2),(a+1,a+2)]:
            lj.addException(i,j,0,1,0)
system.addForce(lj)
integrator=mm.LangevinMiddleIntegrator(300,1,.001)
integrator.setRandomNumberSeed(20261007)
integrator.setConstraintTolerance(1e-8)
context=mm.Context(system,integrator,mm.Platform.getPlatformByName('Reference'))
context.setPositions(w.positions)
context.applyConstraints(1e-8)
context.setVelocitiesToTemperature(300,20261007)
Path('system.xml').write_text(mm.XmlSerializer.serialize(system))
Path('integrator.xml').write_text(mm.XmlSerializer.serialize(integrator))
rows=[]
previous=0
start=time.monotonic()
for step in spec['dynamics']['saved_steps']:
    if step>previous:
        integrator.step(step-previous)
    previous=step
    state=context.getState(getPositions=True,getVelocities=True,getEnergy=True,getForces=True)
    p=np.asarray(state.getPositions(asNumpy=True).value_in_unit(unit.nanometer),dtype=np.float64)
    v=np.asarray(state.getVelocities(asNumpy=True).value_in_unit(unit.nanometer/unit.picosecond),dtype=np.float64)
    f=np.asarray(state.getForces(asNumpy=True).value_in_unit(unit.kilojoule_per_mole/unit.nanometer),dtype=np.float64)
    q=np.asarray(force.getCharges(context).value_in_unit(unit.elementary_charge),dtype=np.float64)
    kinetic=state.getKineticEnergy().value_in_unit(unit.kilojoule_per_mole)
    potential=state.getPotentialEnergy().value_in_unit(unit.kilojoule_per_mole)
    assert np.isfinite(p).all() and np.isfinite(f).all() and math.isfinite(potential)
    w.positions=np.ascontiguousarray(p)
    g,_,_,rms=w.readback(q,0)
    assert rms<1e-7
    path=Path(f'independent-frame-{step:04d}.npz')
    np.savez_compressed(path,positions=p,velocities=v,forces=f,q=q,gradient=g)
    record={'step':step,'time_ps':step*.001,'temperature_K':2*kinetic/(5328*.00831446261815324),
        'potential_kj_mol':potential,'matrix_native_rms':rms,'file':path.name,
        'sha256':hashlib.sha256(path.read_bytes()).hexdigest(),'wall_seconds':time.monotonic()-start}
    rows.append(record)
    with Path('rows.jsonl').open('a') as f:
        f.write(json.dumps(record)+'\n')
    print(json.dumps(record),flush=True)
with Path('frame-source.json').open('x') as f:
    json.dump({'spec':spec,'rows':rows,'openmm':mm.__version__,'electrode_bonds':bonds.getNumBonds()},f,indent=2)
