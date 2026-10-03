"""Frozen source-aware derivative timing across size and thread count."""
import hashlib
import json
import math
import os
from pathlib import Path
import sys
import time

ROOT = Path('/run/qeq-openmm-20261003-v2')
spec = json.loads(Path('scale_thread_protocol_v1.json').read_text())
variant, k, threads = sys.argv[1], int(sys.argv[2]), int(sys.argv[3])
assert variant in spec['methods'] and k in [2,4,8] and threads in spec['thread_settings']
metadata = json.loads((ROOT/'cpu-zero-work-build-v1/build.json').read_text())['methods'][variant]
plugins = Path(metadata['plugin_directory'])
assert plugins == ROOT/'cpu-zero-work-build-v1/plugins'/variant
for name, key in [('libOpenMMCPU.so','cpu_sha256'),('libOpenMMPME.so','pme_sha256')]:
    assert hashlib.sha256((plugins/name).read_bytes()).hexdigest() == metadata[key]
os.environ['OPENMM_PLUGIN_DIR'] = str(plugins)
os.environ['OPENMM_CPU_THREADS'] = str(threads)
os.environ['QEQ_CPU_THREADS'] = str(threads)

import numpy as np
from water_support import Water

w = Water(k)
start = time.monotonic()
system, force, integrator, context = w.context('CPU','pcg')
setup_seconds = time.monotonic()-start
rows = []
for frame, step in enumerate([0,500,1000]):
    path = ROOT/'independent-cell-frames-v1'/f'independent-frame-{step:04d}.npz'
    assert hashlib.sha256(path.read_bytes()).hexdigest() == spec['input_sha256'][str(step)]
    with np.load(path) as raw:
        base = raw['positions']
    assert base.shape == (3864,3)
    rep = k//2
    p = np.ascontiguousarray(np.concatenate([
        base+np.array([0,4*j,4*h]) for j in range(rep) for h in range(rep)]))
    start = time.monotonic()
    context.setPositions(p)
    try:
        q = w.charges(force,context)
    except Exception as error:
        row = {'frame':frame,'step':step,'returned':False,'error':str(error),
               'solve_seconds':time.monotonic()-start}
        rows.append(row)
        print(json.dumps(row),flush=True)
        break
    elapsed = time.monotonic()-start
    native = np.fromfile(f'native-gradient-{frame:03d}.f32',dtype='<f4').astype(np.float64)
    assert len(native) == w.ne and np.isfinite(native).all() and np.isfinite(q).all()
    mean = math.fsum(native)/w.ne
    rms = math.sqrt(math.fsum((x-mean)**2 for x in native)/w.ne)
    total, norm = math.fsum(q[w.elec]), math.fsum(abs(x) for x in q[w.elec])
    row = {'frame':frame,'step':step,'returned':True,'solve_seconds':elapsed,
           'native_rms':rms,'native_pass':rms <= float(np.float32(1e-4)),
           'charge_sum_e':total,'scaled_neutrality':abs(total)/max(1.,norm),
           'positions_sha256':hashlib.sha256(p.tobytes()).hexdigest(),
           'q_sha256':hashlib.sha256(q.tobytes()).hexdigest(),
           'native_gradient_sha256':hashlib.sha256(native.tobytes()).hexdigest(),
           'source_sha256':spec['input_sha256'][str(step)]}
    np.savez_compressed(f'endpoint-{step:04d}.npz',q=q,native_gradient=native)
    rows.append(row)
    with Path('rows.jsonl').open('a') as f:
        f.write(json.dumps(row)+'\n')
    print(json.dumps(row),flush=True)
    if not row['native_pass']:
        break
with Path('summary.json').open('x') as f:
    json.dump({'variant':variant,'k':k,'cpu_threads':threads,'pme_threads':threads,
        'electrodes':w.ne,'particles':w.n,'build':metadata,'rows':rows,
        'setup_seconds':setup_seconds,'sequence_seconds':math.fsum(r['solve_seconds'] for r in rows),
        'complete_and_accepted':len(rows)==3 and all(r.get('native_pass',False) for r in rows),
        'timing_boundary':spec['timing_boundary'],'scope':spec['scope']},f,indent=2)
