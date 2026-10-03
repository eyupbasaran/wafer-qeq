"""Continuous moving-electrode MD with no hot-path diagnostic instrumentation."""
import ctypes as ct
import hashlib
import json
import math
from pathlib import Path
import sys
import time

trial = int(sys.argv[2])
assert trial in [0,1,2]
parent = Path('full_supercell_md.py').read_text()
assert hashlib.sha256(parent.encode()).hexdigest() == 'b1f0165f7b098cf19de17f3609801ec1401d30aabea4bdd9746d3d1154330214'
prefix = parent.split('for name,obj in ',1)[0]
replacements = {
    "Path('full_supercell_md_protocol_v1.json')":"Path('production_md_protocol_v1.json')",
    "ROOT/'cpu-zero-work-build-v1/build.json'":"ROOT/'cpu-production-md-build-v1/build.json'",
    "frame = Path('independent-frame-1000.npz')":"frame = ROOT/'independent-cell-frames-v1/independent-frame-1000.npz'",
    'integrator = mm.LangevinMiddleIntegrator(300,1,.001)':'''for cell in range(64):
    for index in list(range(100))+list(range(200,300)):
        system.setParticleMass(966*cell+index,195.08)
integrator = mm.LangevinMiddleIntegrator(300,1,.001)''',
    "spec['integrator']['seed']":"spec['md']['seeds'][trial]",
    'context.setVelocities(velocities)':"context.setVelocitiesToTemperature(300,spec['md']['seeds'][trial])",
}
for old,new in replacements.items():
    assert prefix.count(old) == 1,(old,prefix.count(old))
    prefix = prefix.replace(old,new)
exec(compile(prefix,'registered-production-md-model','exec'))

ct.CDLL(str(plugin_directory/'libOpenMMCPU.so'),mode=ct.RTLD_GLOBAL)
observer_path = ROOT/'official-observer-build-v2/official-observer.so'
assert hashlib.sha256(observer_path.read_bytes()).hexdigest() == '8c2704b18975251b8068d1a01e2ce9d7d2bdcf9d4d0e888d814ef355e4c942e8'
observer = ct.CDLL(str(observer_path))
dp,ip = ct.POINTER(ct.c_double),ct.POINTER(ct.c_int)
observer.official_cpu_gradient.argtypes=[ct.c_void_p,ct.c_int,ct.c_int,dp,dp,ip,ct.c_char_p,ct.c_char_p]
observer.official_cpu_gradient.restype=ct.c_int

def charge_vector():
    return np.ascontiguousarray(force.getCharges(context).value_in_unit(unit.elementary_charge),dtype=np.float64)

def endpoint(step,q):
    started = time.monotonic()
    native = np.empty(w.ne,dtype=np.float64)
    indices = np.empty(w.ne,dtype=np.int32)
    error,owner = ct.create_string_buffer(1024),ct.create_string_buffer(1024)
    rc = observer.official_cpu_gradient(ct.c_void_p(int(context.this)),w.n,w.ne,
        q.ctypes.data_as(dp),native.ctypes.data_as(dp),indices.ctypes.data_as(ip),error,owner)
    assert rc == 0,error.value
    assert Path(owner.value.decode()).resolve() == (plugin_directory/'libOpenMMCPU.so').resolve()
    assert charge_vector().tobytes() == q.tobytes()
    assert np.array_equal(np.sort(indices),np.sort(w.elec))
    state = context.getState(getPositions=True,getVelocities=True,getForces=True,getEnergy=True)
    p = np.ascontiguousarray(state.getPositions(asNumpy=True).value_in_unit(unit.nanometer),dtype=np.float64)
    v = np.ascontiguousarray(state.getVelocities(asNumpy=True).value_in_unit(unit.nanometer/unit.picosecond),dtype=np.float64)
    f = np.ascontiguousarray(state.getForces(asNumpy=True).value_in_unit(unit.kilojoule_per_mole/unit.nanometer),dtype=np.float64)
    for values in [p,v,f,q,native]:
        assert np.isfinite(values).all()
    mean = math.fsum(native)/w.ne
    rms = math.sqrt(math.fsum((x-mean)**2 for x in native)/w.ne)
    total,norm = math.fsum(q[w.elec]),math.fsum(abs(x) for x in q[w.elec])
    potential = state.getPotentialEnergy().value_in_unit(unit.kilojoule_per_mole)
    kinetic = state.getKineticEnergy().value_in_unit(unit.kilojoule_per_mole)
    row = {'step':step,'native_rms':rms,'native_pass':rms<=float(np.float32(1e-4)),
        'charge_sum_e':total,'scaled_neutrality':abs(total)/max(1.,norm),
        'positions_sha256':digest(p),'velocities_sha256':digest(v),'q_sha256':digest(q),
        'native_gradient_sha256':digest(native),'forces_sha256':digest(f),
        'potential_kj_mol':potential,'kinetic_kj_mol':kinetic,
        'max_electrode_displacement_nm':float(np.max(np.linalg.norm((p-positions)[w.elec],axis=1))),
        'charge_words_preserved':True,'derivative_symbol_owner':owner.value.decode(),
        'endpoint_readback_seconds':time.monotonic()-started}
    np.savez_compressed(f'endpoint-{step:02d}.npz',electrode_q=q[indices],native_gradient=native,system_indices=indices)
    print(json.dumps(row),flush=True)
    return row

rows = []
initial_time = time.monotonic()
q = charge_vector()
initial_seconds = time.monotonic()-initial_time
rows.append(endpoint(0,q))
md_seconds = None
failure = None
if rows[-1]['native_pass']:
    started = time.monotonic()
    try:
        integrator.step(spec['md']['steps'])
        q = charge_vector()
        md_seconds = time.monotonic()-started
        assert context.getStepCount() == spec['md']['steps']
        rows.append(endpoint(spec['md']['steps'],q))
    except Exception as error:
        failure = {'error':str(error),'step_count':context.getStepCount(),'elapsed_seconds':time.monotonic()-started}
        print(json.dumps({'failure':failure}),flush=True)

summary = {'variant':variant,'trial':trial,'seed':spec['md']['seeds'][trial],'build':metadata,
    'setup_seconds':setup_seconds,'initial_charge_solve_seconds':initial_seconds,
    'continuous_48_step_seconds':md_seconds,'rows':rows,'failure':failure,
    'completed_and_endpoint_accepted':failure is None and len(rows)==2 and all(r['native_pass'] for r in rows),
    'all_internal_true_native_gates_retained':True,'intermediate_external_gradients_retained':False,
    'system_xml_sha256':hashlib.sha256(mm.XmlSerializer.serialize(system).encode()).hexdigest(),
    'integrator_xml_sha256':hashlib.sha256(mm.XmlSerializer.serialize(integrator).encode()).hexdigest(),
    'timing_boundary':spec['primary_timing'],'scope':spec['scope']}
assert not list(Path('.').glob('native-gradient-*.f32')), 'Tracing unexpectedly enabled'
with Path('summary.json').open('x') as out:
    json.dump(summary,out,indent=2)
