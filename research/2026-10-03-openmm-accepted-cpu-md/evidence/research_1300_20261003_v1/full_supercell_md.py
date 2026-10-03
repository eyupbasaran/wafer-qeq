"""Actual paired full-force-field MD with the frozen matched accurate methods."""
import gzip
import hashlib
import json
import math
import os
from pathlib import Path
import re
import sys
import time

ROOT = Path('/run/qeq-openmm-20261003-v2')
spec = json.loads(Path('full_supercell_md_protocol_v1.json').read_text())
variant = sys.argv[1]
assert variant in spec['methods']
metadata = json.loads((ROOT/'cpu-zero-work-build-v1/build.json').read_text())['methods'][variant]
plugin_directory = Path(metadata['plugin_directory'])
for filename, key in [('libOpenMMCPU.so','cpu_sha256'),('libOpenMMPME.so','pme_sha256')]:
    assert hashlib.sha256((plugin_directory/filename).read_bytes()).hexdigest() == metadata[key]
os.environ['OPENMM_PLUGIN_DIR'] = str(plugin_directory)
os.environ['OPENMM_CPU_THREADS'] = '1'
os.environ['QEQ_CPU_THREADS'] = '1'

import numpy as np
import openmm as mm
from openmm import unit
from water_support import Water

def digest(array):
    return hashlib.sha256(np.ascontiguousarray(array).tobytes()).hexdigest()

frame = Path('independent-frame-1000.npz')
assert hashlib.sha256(frame.read_bytes()).hexdigest() == '493264f0e343980db8732b8f7c90a1b36c56a4b9b0eb6e8720fc53cdadb555d8'
with np.load(frame) as raw:
    base_position, base_velocity = raw['positions'], raw['velocities']
assert base_position.shape == base_velocity.shape == (3864,3)
positions = np.ascontiguousarray(np.concatenate([
    base_position+np.array([0,4*j,4*h]) for j in range(4) for h in range(4)]))
velocities = np.ascontiguousarray(np.tile(base_velocity,(16,1)))
w = Water(8)
system, force, dummy_integrator, temporary_context = w.context('CPU','pcg')
del temporary_context, dummy_integrator

addresses = [(2*j+u,2*h+v) for j in range(4) for h in range(4) for u in range(2) for v in range(2)]
inverse = {address:cell for cell,address in enumerate(addresses)}
assert len(inverse) == 64
pairs = re.findall(r'\{\s*(\d+)\s*,\s*(\d+)\s*\}',Path('conp_bond_indices.dat').read_text())
assert len(pairs) == 1600
bonds = mm.HarmonicBondForce()
bonds.setUsesPeriodicBoundaryConditions(True)
base = base_position[:966]
for cell,(y,z) in enumerate(addresses):
    for a,b in pairs:
        a,b = int(a),int(b)
        d = base[b]-base[a]
        image = np.rint(d/np.array([3.,2.,2.])).astype(int)
        other = inverse[((y-image[1])%8,(z-image[2])%8)]
        ia,ib = 966*cell+a,966*other+b
        actual = positions[ib]-positions[ia]
        actual -= w.box*np.rint(actual/w.box)
        expected = d-np.array([3.,2.,2.])*image
        assert np.max(np.abs(actual-expected)) < 1e-12
        bonds.addBond(ia,ib,.28284271247461906,10000)
system.addForce(bonds)
lj = mm.NonbondedForce()
lj.setNonbondedMethod(mm.NonbondedForce.CutoffPeriodic)
lj.setCutoffDistance(1)
for cell in range(64):
    for _ in range(300):
        lj.addParticle(0,.25,1)
    for water in range(222):
        a = 966*cell+300+3*water
        system.addConstraint(a,a+1,.1)
        system.addConstraint(a,a+2,.1)
        system.addConstraint(a+1,a+2,.1632980861841278)
        lj.addParticle(0,.3165719505039882,.6497752)
        lj.addParticle(0,1,0)
        lj.addParticle(0,1,0)
        for i,j in [(a,a+1),(a,a+2),(a+1,a+2)]:
            lj.addException(i,j,0,1,0)
system.addForce(lj)
integrator = mm.LangevinMiddleIntegrator(300,1,.001)
integrator.setRandomNumberSeed(spec['integrator']['seed'])
integrator.setConstraintTolerance(1e-8)
start = time.monotonic()
context = mm.Context(system,integrator,mm.Platform.getPlatformByName('CPU'),{'Threads':'1'})
context.setPositions(positions)
context.setVelocities(velocities)
context.applyConstraints(1e-8)
context.applyVelocityConstraints(1e-8)
setup_seconds = time.monotonic()-start
for name,obj in [('system',system),('integrator',integrator)]:
    with Path(name+'.xml.gz').open('xb') as f:
        f.write(gzip.compress(mm.XmlSerializer.serialize(obj).encode(),mtime=0))

rows = []
initial_seconds = None
for step in range(25):
    start = time.monotonic()
    try:
        if step:
            integrator.step(1)
        q = np.asarray(force.getCharges(context).value_in_unit(unit.elementary_charge),dtype=np.float64)
    except Exception as error:
        rows.append({'step':step,'returned':False,'error':str(error),'step_seconds':time.monotonic()-start})
        print(json.dumps(rows[-1]),flush=True)
        break
    elapsed = time.monotonic()-start
    if step == 0:
        initial_seconds = elapsed
    assert context.getStepCount() == step
    state = context.getState(getPositions=True,getVelocities=True)
    p = np.asarray(state.getPositions(asNumpy=True).value_in_unit(unit.nanometer),dtype=np.float64)
    v = np.asarray(state.getVelocities(asNumpy=True).value_in_unit(unit.nanometer/unit.picosecond),dtype=np.float64)
    assert np.isfinite(p).all() and np.isfinite(v).all() and np.isfinite(q).all()
    gradient_files = sorted(Path('.').glob('native-gradient-*.f32'))
    native = np.fromfile(gradient_files[-1],dtype='<f4').astype(np.float64)
    assert len(native) == w.ne
    mean = math.fsum(native)/w.ne
    rms = math.sqrt(math.fsum((x-mean)**2 for x in native)/w.ne)
    total = math.fsum(q[w.elec])
    norm = math.fsum(abs(x) for x in q[w.elec])
    row = {'step':step,'returned':True,'step_seconds':elapsed,'native_rms':rms,
        'native_pass':rms <= float(np.float32(1e-4)),
        'charge_sum_e':total,'scaled_neutrality':abs(total)/max(1.,norm),
        'positions_sha256':digest(p),'velocities_sha256':digest(v),'q_sha256':digest(q),
        'native_gradient_sha256':digest(native),'native_gradient_file':gradient_files[-1].name,
        'native_trace_count_so_far':len(gradient_files)}
    if step in [0,12,24]:
        physical = context.getState(getForces=True,getEnergy=True)
        f = np.asarray(physical.getForces(asNumpy=True).value_in_unit(unit.kilojoule_per_mole/unit.nanometer),dtype=np.float64)
        assert np.isfinite(f).all()
        kinetic = physical.getKineticEnergy().value_in_unit(unit.kilojoule_per_mole)
        row.update(potential_kj_mol=physical.getPotentialEnergy().value_in_unit(unit.kilojoule_per_mole),
            kinetic_kj_mol=kinetic,temperature_K=2*kinetic/(85248*.00831446261815324),forces_sha256=digest(f))
        np.savez_compressed(f'snapshot-{step:02d}.npz',positions=p,velocities=v,q=q,forces=f,native_gradient=native)
    rows.append(row)
    with Path('rows.jsonl').open('a') as f:
        f.write(json.dumps(row)+'\n')
    print(json.dumps(row),flush=True)
    if not row['native_pass']:
        break

with Path('summary.json').open('x') as f:
    json.dump({'variant':variant,'build':metadata,'setup_seconds':setup_seconds,
        'initial_charge_solve_seconds':initial_seconds,'rows':rows,
        'completed_24_md_steps_and_native_accepted':len(rows)==25 and all(r.get('native_pass',False) for r in rows),
        'sum_24_step_brackets_seconds':math.fsum(r['step_seconds'] for r in rows if r['step']>0),
        'model':spec['system'],'integrator':spec['integrator'],
        'timing_boundary':spec['primary_timing'],'scope':spec['scope']},f,indent=2)
