"""Native accepted-solution screen of prospectively tighter official controls."""
import ctypes as ct
import faulthandler
faulthandler.enable()
import hashlib
import json
import math
import os
from pathlib import Path
import sys
import time

ROOT = Path('/run/qeq-openmm-20261003-v2')
spec = json.loads(Path('tight_control_protocol_v1.json').read_text())
cfg = next(c for c in spec['controls'] if c['name']==sys.argv[1])
if cfg['name'].startswith('official-'):
    plugins = ROOT/'site/OpenMM.libs/lib/plugins'
    assert hashlib.sha256((plugins/'libOpenMMCPU.so').read_bytes()).hexdigest()=='8681807a6f29d1ac272c1baf4a354dcad778c02c71f12331c052495550dd5df0'
else:
    which = 'baseline' if cfg['name']=='homogeneous' else 'all-zero'
    build = json.loads((ROOT/'cpu-production-md-build-v1/build.json').read_text())['methods'][which]
    plugins = Path(build['plugin_directory'])
    assert hashlib.sha256((plugins/'libOpenMMCPU.so').read_bytes()).hexdigest()==build['cpu_sha256']
    assert hashlib.sha256((plugins/'libOpenMMPME.so').read_bytes()).hexdigest()==build['pme_sha256']
os.environ['OPENMM_PLUGIN_DIR']=str(plugins)
os.environ['OPENMM_CPU_THREADS']='1'
os.environ['QEQ_CPU_THREADS']='1'
import numpy as np
import openmm as mm
from openmm import unit

support = ROOT/'production-md-b0-baseline-v2/water_support.py'
source = support.read_text()
positions_source = ROOT/'production-md-b0-baseline-v2/conp_positions.dat'
old = "P('conp_positions.dat')"
assert source.count(old)==1
source = source.replace(old,"P("+repr(str(positions_source))+")")
ns = {'__name__':'registered-tight-control-model'}
exec(compile(source,'registered-tight-control-model','exec'),ns)
w = ns['Water'](8)
system,force,integrator,context = w.context('CPU',cfg['method'],tau=cfg['internal_tau'])
ct.CDLL(str(plugins/'libOpenMMCPU.so'),mode=ct.RTLD_GLOBAL)
observer_file = ROOT/'plugin-neutral-observer-build-v1/plugin-neutral-observer.so'
assert hashlib.sha256(observer_file.read_bytes()).hexdigest()=='25f57af2df0cd676bc1cd36bfcacea340c223aca3c258cd3de3f03b8e83816ee'
observer = ct.CDLL(str(observer_file))
paths = sorted(set(line.split()[-1] for line in Path('/proc/self/maps').read_text().splitlines() if 'libOpenMMCPU.so' in line))
assert paths==[str((plugins/'libOpenMMCPU.so').resolve())],paths
dp,ip = ct.POINTER(ct.c_double),ct.POINTER(ct.c_int)
observer.official_cpu_gradient.argtypes=[ct.c_void_p,ct.c_int,ct.c_int,dp,dp,ip,ct.c_char_p,ct.c_char_p]
observer.official_cpu_gradient.restype=ct.c_int
rows = []
for frame in spec['frames']:
    input_file = ROOT/'independent-cell-frames-v1'/f'independent-frame-{frame:04d}.npz'
    with np.load(input_file) as f:
        base = f['positions']
    positions = np.ascontiguousarray(np.concatenate([base+np.array([0,4*j,4*k]) for j in range(4) for k in range(4)]))
    started = time.monotonic()
    try:
        context.setPositions(positions)
        q = np.ascontiguousarray(force.getCharges(context).value_in_unit(unit.elementary_charge),dtype=np.float64)
        solve_seconds = time.monotonic()-started
        native = np.empty(w.ne,dtype=np.float64)
        indices = np.empty(w.ne,dtype=np.int32)
        error,owner = ct.create_string_buffer(1024),ct.create_string_buffer(1024)
        before = time.monotonic()
        rc = observer.official_cpu_gradient(ct.c_void_p(int(context.this)),w.n,w.ne,q.ctypes.data_as(dp),native.ctypes.data_as(dp),indices.ctypes.data_as(ip),error,owner)
        assert rc==0,error.value
        assert Path(owner.value.decode()).resolve()==(plugins/'libOpenMMCPU.so').resolve()
        q2 = np.asarray(force.getCharges(context).value_in_unit(unit.elementary_charge),dtype=np.float64)
        assert q2.tobytes()==q.tobytes() and context.getStepCount()==0
        assert np.array_equal(np.sort(indices),np.sort(w.elec))
        assert np.isfinite(q).all() and np.isfinite(native).all()
        assert np.array_equal(native.astype(np.float32).astype(np.float64),native)
        mean = math.fsum(native)/w.ne
        rms = math.sqrt(math.fsum((v-mean)**2 for v in native)/w.ne)
        certificate_seconds = time.monotonic()-before
        total,norm = math.fsum(q[w.elec]),math.fsum(abs(x) for x in q[w.elec])
        np.savez_compressed(f'native-{frame:04d}.npz',native_gradient=native.astype(np.float32))
        row = {'frame':frame,'returned':True,'accepted':rms<=float(np.float32(1e-4)),
            'native_rms':rms,'solve_seconds':solve_seconds,'external_acceptance_seconds':certificate_seconds,
            'solve_plus_acceptance_seconds':solve_seconds+certificate_seconds,
            'q_sha256':hashlib.sha256(q.tobytes()).hexdigest(),'native_gradient_sha256':hashlib.sha256(native.tobytes()).hexdigest(),
            'input_sha256':hashlib.sha256(input_file.read_bytes()).hexdigest(),
            'charge_sum_e':total,'scaled_neutrality':abs(total)/max(1.,norm),'charge_words_preserved':True}
    except Exception as exc:
        row = {'frame':frame,'returned':False,'accepted':False,'error':str(exc),'elapsed_seconds':time.monotonic()-started}
    rows.append(row)
    with Path('rows.jsonl').open('a') as f:
        f.write(json.dumps(row)+'\n')
    print(json.dumps(row),flush=True)
    if not row['returned']:
        break
summary = {'configuration':cfg,'rows':rows,'all_returned_and_accepted':len(rows)==len(spec['frames']) and all(r['accepted'] for r in rows),
    'cpu_sha256':hashlib.sha256((plugins/'libOpenMMCPU.so').read_bytes()).hexdigest(),
    'pme_sha256':hashlib.sha256((plugins/'libOpenMMPME.so').read_bytes()).hexdigest(),
    'single_cpu_library_paths':paths,'timing_boundary':spec['timing'],'scope':spec['screen_scope']}
if summary['all_returned_and_accepted']:
    summary['sum_solve_seconds']=math.fsum(r['solve_seconds'] for r in rows)
    summary['sum_solve_plus_acceptance_seconds']=math.fsum(r['solve_plus_acceptance_seconds'] for r in rows)
with Path('summary.json').open('x') as f:
    json.dump(summary,f,indent=2)
print(json.dumps(summary),flush=True)
