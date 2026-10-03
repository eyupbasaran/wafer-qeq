"""One exposed-geometry CPU cold-zero test, official binary unmodified."""
import hashlib
import json
import os
from pathlib import Path
import struct
import time
import openmm as mm
from openmm import unit
import reproduce

start = time.monotonic()
positions, digest = reproduce.make_positions(20261002)
system = mm.System()
system.setDefaultPeriodicBoxVectors(mm.Vec3(28.8,0,0),mm.Vec3(0,28.8,0),mm.Vec3(0,0,4))
force = mm.ConstantPotentialForce()
for _ in range(20000):
    system.addParticle(0)
    force.addParticle(0)
force.addElectrode(set(range(10000)),-.0008,.08,0)
force.addElectrode(set(range(10000,20000)),.0008,.0808,0)
force.setUseChargeConstraint(True)
force.setChargeConstraintTarget(0)
force.setConstantPotentialMethod(mm.ConstantPotentialForce.CG)
force.setUsePreconditioner(True)
force.setCGErrorTolerance(.0001)
force.setCutoffDistance(.4)
force.setPMEParameters(6,400,400,128)
system.addForce(force)
integrator = mm.VerletIntegrator(.001)
context = mm.Context(system,integrator,mm.Platform.getPlatformByName('CPU'),{'Threads':'4'})
context.setPositions(positions)
q = list(force.getCharges(context).value_in_unit(unit.elementary_charge))
assert context.getStepCount()==0 and len(q)==20000
finding = reproduce.zero_witness(q,.0008,.0001)
result = {'openmm':mm.__version__,'platform':context.getPlatform().getName(),'N':20000,
          'plugin_provenance':os.environ.get('QEQ_PLUGIN_PROVENANCE','official OpenMM 8.6.1 wheel'),
          'seed':20261002,'positions_sha256':digest,'tolerance':.0001,'half_potential':.0008,
          'preconditioned':True,'steps':0,'charges_e':q,
          'charge_words_sha256':hashlib.sha256(struct.pack('<20000d',*q)).hexdigest(),
          'finding':finding,'seconds':time.monotonic()-start,
          'scope':'One Linux CPU execution with explicitly recorded plugin provenance on exposed synthetic geometry; not independent-researcher replication or evidence of large physical effects.'}
with Path('result.json').open('x') as f:
    json.dump(result,f,indent=2)
print(json.dumps({k:v for k,v in result.items() if k!='charges_e'}),flush=True)
