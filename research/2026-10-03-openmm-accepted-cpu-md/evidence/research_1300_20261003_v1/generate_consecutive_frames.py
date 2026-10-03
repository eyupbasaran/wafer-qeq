"""A registered 24-step full-force-field Reference-Matrix MD segment."""
import hashlib
import json
import math
import os
from pathlib import Path
import time

os.environ['OPENMM_CPU_THREADS'] = '1'
os.environ['QEQ_CPU_THREADS'] = '1'
import numpy as np
import openmm as mm
from openmm import unit
from water_support import Water

protocol = json.loads(Path('consecutive_protocol_v1.json').read_text())
parent = Path('frame-1000.npz')
assert hashlib.sha256(parent.read_bytes()).hexdigest() == protocol['parent_sha256']
with np.load(parent) as raw:
    initial_positions = raw['positions']
    initial_velocities = raw['velocities']
system = mm.XmlSerializer.deserialize(Path('system.xml').read_text())
assert system.getNumParticles() == 966
forces = [system.getForce(i) for i in range(system.getNumForces())]
force = next(f for f in forces if isinstance(f, mm.ConstantPotentialForce))
assert force.getConstantPotentialMethod() == mm.ConstantPotentialForce.Matrix
integrator = mm.LangevinMiddleIntegrator(300, 1, .001)
integrator.setConstraintTolerance(1e-8)
integrator.setRandomNumberSeed(20261005)
context = mm.Context(system, integrator, mm.Platform.getPlatformByName('Reference'))
context.setPositions(initial_positions)
context.setVelocities(initial_velocities)
context.setTime(1.0)
w = Water(1)
positions, charges, rows = [], [], []
begin = time.monotonic()
for step in range(25):
    if step:
        integrator.step(1)
    state = context.getState(getPositions=True, getEnergy=True)
    p = np.asarray(state.getPositions(asNumpy=True).value_in_unit(unit.nanometer), dtype=np.float64)
    q = np.asarray(force.getCharges(context).value_in_unit(unit.elementary_charge), dtype=np.float64)
    energy = state.getPotentialEnergy().value_in_unit(unit.kilojoule_per_mole)
    assert np.isfinite(p).all() and np.isfinite(q).all() and math.isfinite(energy)
    positions.append(p)
    charges.append(q)
    w.positions = np.ascontiguousarray(p)
    _, electrostatic, _, rms = w.readback(q, 0)
    assert rms < 1e-7
    row = {'step':step, 'time_ps':1+step*.001, 'potential_kj_mol':energy,
           'matrix_native_rms':rms, 'wall_seconds':time.monotonic()-begin}
    rows.append(row)
    print(json.dumps(row), flush=True)
    if step in protocol['physical_readback_frames']:
        np.savez_compressed(f'base-readback-{step:02d}.npz', q=q, electrostatic_forces=electrostatic)
np.savez_compressed('consecutive-frames.npz', positions=np.stack(positions), q=np.stack(charges))
summary = {'parent_sha256':protocol['parent_sha256'], 'rows':rows, 'openmm':mm.__version__,
           'positions_sha256':hashlib.sha256(np.stack(positions).tobytes()).hexdigest(),
           'frames_file_sha256':hashlib.sha256(Path('consecutive-frames.npz').read_bytes()).hexdigest()}
for name in ['summary.json', 'frame-source.json']:
    with Path(name).open('x') as f:
        json.dump(summary, f, indent=2)
