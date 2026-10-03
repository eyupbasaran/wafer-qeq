"""Execute the registered existing scale worker with prospective deterministic plumbing."""
from pathlib import Path

# The numerical work, measurement boundary and retained outputs remain those
# of the frozen scale worker. Only the registered build and Context differ.
source = Path('scale_thread_worker.py').read_text()
assert source.count("cpu-zero-work-build-v1") == 2
source = source.replace('cpu-zero-work-build-v1','cpu-deterministic-build-v1')
needle = "system, force, integrator, context = w.context('CPU','pcg')"
assert source.count(needle) == 1
source = source.replace(needle, '''system, force, old_integrator, old_context = w.context('CPU','pcg')
del old_context, old_integrator
import openmm as mm
integrator = mm.VerletIntegrator(.001)
context = mm.Context(system,integrator,mm.Platform.getPlatformByName('CPU'),
                     {'Threads':str(threads),'DeterministicForces':'true'})
context.setPositions(w.positions)''')
assert "'setup_seconds':setup_seconds" in source
source = source.replace("'setup_seconds':setup_seconds", "'deterministic_forces':True,'direct_partition':'static-strided','setup_seconds':setup_seconds")
exec(compile(source,'registered-deterministic-scale-worker','exec'))
