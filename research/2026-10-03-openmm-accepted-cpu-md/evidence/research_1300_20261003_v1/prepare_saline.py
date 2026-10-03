"""Generate one shared bounded salt-containing initial state, not a timing trial."""
import faulthandler
faulthandler.enable()
import gzip
import hashlib
import json
from pathlib import Path
import time

from saline_model import pure_water_namespace,substitute_salt

ns = pure_water_namespace()
mm,np,unit = ns['mm'],ns['np'],ns['unit']
from native_endpoint import NativeEndpoint

system,force,positions,electrode,substitution = substitute_salt(ns)
with Path('substitution.json').open('x') as f:
    json.dump(substitution,f,indent=2)
integrator = ns['integrator']
context = mm.Context(system,integrator,mm.Platform.getPlatformByName('CPU'),{'Threads':'1'})
context.setPositions(positions)
context.setVelocitiesToTemperature(300,20261043)
context.applyConstraints(1e-8)
context.applyVelocityConstraints(1e-8)
observer = NativeEndpoint(ns['plugin_directory'])
before,_,_ = observer.read(context,force,electrode,positions,'before-native.npz')
assert before['native_pass'],before
print(json.dumps({'phase':'salt_initialized','endpoint':before}),flush=True)
start = time.monotonic()
mm.LocalEnergyMinimizer.minimize(context,10,100)
minimization_seconds = time.monotonic()-start
context.setVelocitiesToTemperature(300,20261043)
context.applyVelocityConstraints(1e-8)
start = time.monotonic()
integrator.step(128)
NativeEndpoint.charges(context,force)
preparation_md_seconds = time.monotonic()-start
final,p,v = observer.read(context,force,electrode,positions,'prepared-native.npz')
assert final['native_pass'],final
assert context.getStepCount()==128
np.savez_compressed('prepared-frame.npz',positions=p,velocities=v,electrode_indices=electrode)
with Path('prepared-system.xml.gz').open('xb') as f:
    f.write(gzip.compress(mm.XmlSerializer.serialize(system).encode(),mtime=0))
output = {'complete_and_native_accepted':True,'before':before,'after':final,
    'minimization_seconds':minimization_seconds,'preparation_md_seconds':preparation_md_seconds,
    'system_xml_sha256':hashlib.sha256(mm.XmlSerializer.serialize(system).encode()).hexdigest(),
    'counts':substitution['counts'],'single_cpu_library_paths':observer.paths,
    'files':{name:hashlib.sha256(Path(name).read_bytes()).hexdigest() for name in ['prepared-frame.npz','prepared-system.xml.gz','substitution.json']},
    'scope':'Bounded local minimization and128fs thermal preparation of a new salt composition. Not an equilibrated electrolyte, convergence of thermodynamic properties, or a compared solver timing.'}
with Path('summary.json').open('x') as f:
    json.dump(output,f,indent=2)
print(json.dumps(output),flush=True)
