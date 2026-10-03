"""Short upstream-derived SPC/E dynamics for a prospective shared-frame replay."""
import hashlib
import json
import math
import os
from pathlib import Path
import re
import time

os.environ['OPENMM_CPU_THREADS']='1';os.environ['QEQ_CPU_THREADS']='1'
import numpy as np
import openmm as mm
from openmm import unit
from water_support import Water

started=time.monotonic();w=Water(1)
system,force,dummy,temporary=w.context('Reference','matrix')
del temporary,dummy
bonds=mm.HarmonicBondForce();bonds.setUsesPeriodicBoundaryConditions(True)
pairs=re.findall(r'\{\s*(\d+)\s*,\s*(\d+)\s*\}',Path('conp_bond_indices.dat').read_text())
assert len(pairs)==1600
for a,b in pairs:bonds.addBond(int(a),int(b),.28284271247461906,10000)
system.addForce(bonds)
lj=mm.NonbondedForce();lj.setNonbondedMethod(mm.NonbondedForce.CutoffPeriodic);lj.setCutoffDistance(1)
for i in range(300):lj.addParticle(0,.25,1)
for water in range(222):
    a=300+3*water
    system.addConstraint(a,a+1,.1);system.addConstraint(a,a+2,.1);system.addConstraint(a+1,a+2,.1632980861841278)
    lj.addParticle(0,.3165719505039882,.6497752);lj.addParticle(0,1,0);lj.addParticle(0,1,0)
    for i,j in [(a,a+1),(a,a+2),(a+1,a+2)]:lj.addException(i,j,0,1,0)
system.addForce(lj)
integrator=mm.LangevinMiddleIntegrator(300,1,.001)
integrator.setRandomNumberSeed(20261003);integrator.setConstraintTolerance(1e-8)
context=mm.Context(system,integrator,mm.Platform.getPlatformByName('Reference'))
context.setPositions(w.positions);context.applyConstraints(1e-8)
context.setVelocitiesToTemperature(300,20261003)
Path('system.xml').write_text(mm.XmlSerializer.serialize(system))
Path('integrator.xml').write_text(mm.XmlSerializer.serialize(integrator))
records=[];previous=0
for step in [0,100,250,500,750,1000]:
    if step>previous:integrator.step(step-previous)
    previous=step
    state=context.getState(getPositions=True,getVelocities=True,getEnergy=True,getForces=True)
    positions=np.asarray(state.getPositions(asNumpy=True).value_in_unit(unit.nanometer),dtype=np.float64)
    velocities=np.asarray(state.getVelocities(asNumpy=True).value_in_unit(unit.nanometer/unit.picosecond),dtype=np.float64)
    forces=np.asarray(state.getForces(asNumpy=True).value_in_unit(unit.kilojoule_per_mole/unit.nanometer),dtype=np.float64)
    q=w.charges(force,context) if step==0 else np.asarray(force.getCharges(context).value_in_unit(unit.elementary_charge),dtype=np.float64)
    assert context.getStepCount()==step
    kinetic=state.getKineticEnergy().value_in_unit(unit.kilojoule_per_mole)
    potential=state.getPotentialEnergy().value_in_unit(unit.kilojoule_per_mole)
    temperature=2*kinetic/((3*666-666)*.00831446261815324)
    assert np.isfinite(positions).all() and np.isfinite(forces).all() and math.isfinite(potential) and 0<temperature<2500
    w.positions=np.ascontiguousarray(positions)
    gradient,electrostatic,energy,rms=w.readback(q,0)
    assert rms<1e-7
    output=Path(f'frame-{step:04d}.npz')
    np.savez_compressed(output,positions=positions,velocities=velocities,forces=forces,q=q,gradient=gradient)
    record={'step':step,'time_ps':step*.001,'temperature_K':temperature,'potential_kj_mol':potential,'kinetic_kj_mol':kinetic,
            'matrix_native_projected_rms':rms,'file':output.name,'sha256':hashlib.sha256(output.read_bytes()).hexdigest(),
            'wall_seconds':time.monotonic()-started}
    records.append(record);print(json.dumps(record),flush=True)
    with Path('frames.jsonl').open('a') as f:f.write(json.dumps(record)+'\n')
with Path('summary.json').open('x') as f:json.dump({'trajectory':'one short non-equilibrated upstream-derived trajectory','frames':records,
    'seed':20261003,'temperature_K':300,'electrode_atoms_frozen':300,'steps':1000,'dt_ps':.001,'platform':'official Reference','openmm_version':mm.__version__},f,indent=2)
