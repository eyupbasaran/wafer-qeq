"""Shared new-regime preparation; no change to either frozen solver."""
import faulthandler
faulthandler.enable()
import gzip
import hashlib
import json
import os
from pathlib import Path
import time

ROOT = Path('/run/qeq-openmm-20261003-v2')
spec = json.loads(Path('uniform_metal_protocol_v1.json').read_text())
metadata = json.loads((ROOT/'cpu-production-md-build-v1/build.json').read_text())['methods']['all-zero']
plugin = Path(metadata['plugin_directory'])
for filename,key in [('libOpenMMCPU.so','cpu_sha256'),('libOpenMMPME.so','pme_sha256')]:
    assert hashlib.sha256((plugin/filename).read_bytes()).hexdigest()==metadata[key]
os.environ['OPENMM_PLUGIN_DIR']=str(plugin)
os.environ['OPENMM_CPU_THREADS']='1'
import numpy as np
import openmm as mm
from native_endpoint import NativeEndpoint

receipt = json.loads(Path('saline_preparation_receipt_v1.json').read_text())
prepared = ROOT/'saline-preparation-v1'
for name,sha in receipt['files'].items():
    assert hashlib.sha256((prepared/name).read_bytes()).hexdigest()==sha
system = mm.XmlSerializer.deserialize(gzip.decompress((prepared/'prepared-system.xml.gz').read_bytes()).decode())
with np.load(prepared/'prepared-frame.npz') as f:
    positions,electrode = f['positions'].copy(),f['electrode_indices'].copy()
force = next(f for f in system.getForces() if isinstance(f,mm.ConstantPotentialForce))
assert force.getNumElectrodes()==2 and system.getNumParticles()==3800 and len(electrode)==1200
change = spec['parameter_change']
parameter_record = []
for i in range(force.getNumElectrodes()):
    indices,old_potential,old_width,old_tf = force.getElectrodeParameters(i)
    force.setElectrodeParameters(i,indices,change['electrode_potentials_kj_mol_per_e'][i],
                                change['gaussian_width_nm'],change['thomas_fermi_inverse_nm'])
    parameter_record.append({'index':i,'atoms':len(indices),'old_parameters':[str(old_potential),str(old_width),str(old_tf)],
                             'new_parameters':[str(x) for x in force.getElectrodeParameters(i)[1:]]})
with Path('parameter-change.json').open('x') as f:
    json.dump(parameter_record,f,indent=2)
integrator = mm.LangevinMiddleIntegrator(300,1,.001)
integrator.setRandomNumberSeed(spec['md']['seeds'][0])
integrator.setConstraintTolerance(1e-8)
context = mm.Context(system,integrator,mm.Platform.getPlatformByName('CPU'),{'Threads':'1'})
context.setPositions(positions)
context.setVelocitiesToTemperature(300,spec['md']['seeds'][0])
context.applyConstraints(1e-8)
context.applyVelocityConstraints(1e-8)
observer = NativeEndpoint(plugin)
before,_,_ = observer.read(context,force,electrode,positions,'before-native.npz')
assert before['native_pass'],before
print(json.dumps({'phase':'uniform_initialized','endpoint':before}),flush=True)
start=time.monotonic()
mm.LocalEnergyMinimizer.minimize(context,10,100)
minimization_seconds=time.monotonic()-start
context.setVelocitiesToTemperature(300,spec['md']['seeds'][0])
context.applyVelocityConstraints(1e-8)
start=time.monotonic()
integrator.step(128)
observer.charges(context,force)
preparation_seconds=time.monotonic()-start
final,p,v=observer.read(context,force,electrode,positions,'prepared-native.npz')
assert final['native_pass'] and context.getStepCount()==128
np.savez_compressed('prepared-frame.npz',positions=p,velocities=v,electrode_indices=electrode)
xml=mm.XmlSerializer.serialize(system).encode()
with Path('prepared-system.xml.gz').open('xb') as f:
    f.write(gzip.compress(xml,mtime=0))
out={'complete_and_native_accepted':True,'before':before,'after':final,
     'minimization_seconds':minimization_seconds,'preparation_md_seconds':preparation_seconds,
     'system_xml_sha256':hashlib.sha256(xml).hexdigest(),'counts':spec['counts'],
     'parameter_change':parameter_record,'single_cpu_library_paths':observer.paths,
     'files':{name:hashlib.sha256(Path(name).read_bytes()).hexdigest() for name in ['prepared-frame.npz','prepared-system.xml.gz','parameter-change.json']},
     'scope':spec['scope']}
with Path('summary.json').open('x') as f:
    json.dump(out,f,indent=2)
print(json.dumps(out),flush=True)
