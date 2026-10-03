"""Continuous matched MD from an identical retained salt-containing input."""
import faulthandler
faulthandler.enable()
import gzip
import hashlib
import json
import os
from pathlib import Path
import sys
import time

ROOT = Path('/run/qeq-openmm-20261003-v2')
spec = json.loads(Path('saline_protocol_v1.json').read_text())
method,trial = sys.argv[1],int(sys.argv[2])
assert method in spec['methods'] and trial in [0,1,2]
build = json.loads((ROOT/'cpu-production-md-build-v1/build.json').read_text())['methods'][method]
plugin = Path(build['plugin_directory'])
for filename,key in [('libOpenMMCPU.so','cpu_sha256'),('libOpenMMPME.so','pme_sha256')]:
    assert hashlib.sha256((plugin/filename).read_bytes()).hexdigest()==build[key]
os.environ['OPENMM_PLUGIN_DIR']=str(plugin)
os.environ['OPENMM_CPU_THREADS']='1'
import numpy as np
import openmm as mm
from openmm import unit
from native_endpoint import NativeEndpoint

receipt = json.loads(Path('saline_preparation_receipt_v1.json').read_text())
prepared = ROOT/'saline-preparation-v1'
for name,sha in receipt['files'].items():
    assert hashlib.sha256((prepared/name).read_bytes()).hexdigest()==sha
system = mm.XmlSerializer.deserialize(gzip.decompress((prepared/'prepared-system.xml.gz').read_bytes()).decode())
with np.load(prepared/'prepared-frame.npz') as f:
    positions = f['positions'].copy()
    electrode = f['electrode_indices'].copy()
assert system.getNumParticles()==3800 and positions.shape==(3800,3) and len(electrode)==1200
force = next(f for f in system.getForces() if isinstance(f,mm.ConstantPotentialForce))
seed = spec['md']['seeds'][trial]
integrator = mm.LangevinMiddleIntegrator(300,1,.001)
integrator.setRandomNumberSeed(seed)
integrator.setConstraintTolerance(1e-8)
started = time.monotonic()
context = mm.Context(system,integrator,mm.Platform.getPlatformByName('CPU'),{'Threads':'1'})
context.setPositions(positions)
context.setVelocitiesToTemperature(300,seed)
context.applyConstraints(1e-8)
context.applyVelocityConstraints(1e-8)
setup_seconds = time.monotonic()-started
observer = NativeEndpoint(plugin)
started = time.monotonic()
observer.charges(context,force)
initial_seconds = time.monotonic()-started
initial,_,_ = observer.read(context,force,electrode,positions,'endpoint-00.npz')
rows = [initial]
print(json.dumps({'phase':'initial_endpoint','endpoint':initial}),flush=True)
elapsed = None
failure = None
if initial['native_pass']:
    started = time.monotonic()
    try:
        integrator.step(spec['md']['steps'])
        observer.charges(context,force)
        elapsed = time.monotonic()-started
        assert context.getStepCount()==spec['md']['steps']
        final,_,_ = observer.read(context,force,electrode,positions,'endpoint-1000.npz')
        rows.append(final)
    except Exception as exc:
        failure = {'error':str(exc),'step_count':context.getStepCount(),'elapsed_seconds':time.monotonic()-started}
result = {'variant':method,'trial':trial,'seed':seed,'build':build,'preparation_receipt':receipt,
    'setup_seconds':setup_seconds,'initial_charge_solve_seconds':initial_seconds,
    'continuous_1000_step_seconds':elapsed,'rows':rows,'failure':failure,
    'completed_and_endpoint_accepted':failure is None and len(rows)==2 and all(r['native_pass'] for r in rows),
    'single_cpu_library_paths':observer.paths,'all_internal_true_native_gates_retained':True,
    'intermediate_external_gradients_retained':False,
    'system_xml_sha256':hashlib.sha256(mm.XmlSerializer.serialize(system).encode()).hexdigest(),
    'timing_boundary':spec['primary_timing'],'scope':spec['scope']}
assert not list(Path('.').glob('native-gradient-*.f32'))
with Path('summary.json').open('x') as f:
    json.dump(result,f,indent=2)
print(json.dumps(result),flush=True)
