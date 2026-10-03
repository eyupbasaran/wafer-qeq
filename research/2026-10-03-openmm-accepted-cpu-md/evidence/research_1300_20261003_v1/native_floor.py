"""Measure native CPU gradients of the independently solved periodic oracle."""
import hashlib
import json
import math
import os
from pathlib import Path
import sys

root=Path('/run/qeq-openmm-20261003-v2')
os.environ['OPENMM_PLUGIN_DIR']=str(root/'cpu-fixed-readback-build-v1/readback')
os.environ['OPENMM_CPU_THREADS']='1'
os.environ['QEQ_CPU_THREADS']='1'
import numpy as np
from water_support import Water

base=np.load('base_oracle.npz');rows=[];serial=0
for k in [1,2,4,8]:
    w=Water(k)
    oracle=np.tile(base['0.0'],w.copies)
    f32=np.asarray(oracle,dtype='<f4')
    file=Path(f'oracle-k{k}.f32');f32.tofile(file)
    os.environ['QEQ_FIXED_CHARGES']=str(file.resolve())
    for repeat in range(2):
        system,force,integrator,context=w.context('CPU','pcg')
        q=w.charges(force,context)
        assert np.array_equal(q.astype('<f4'),f32)
        raw=Path(f'native-gradient-{serial:03d}.f32').read_bytes();serial+=1
        grad=np.frombuffer(raw,dtype='<f4').astype(np.float64)
        assert len(grad)==w.ne
        mean=math.fsum(grad)/w.ne
        rms=math.sqrt(math.fsum((x-mean)**2 for x in grad)/w.ne)
        common=w.readback(q,0)[3]
        row={'k':k,'electrodes':w.ne,'repeat':repeat,'native_rms':rms,'native_rms_over_tau':rms/1e-4,
             'reference_rms_at_rounded_q':common,'q_sha256':hashlib.sha256(f32.tobytes()).hexdigest(),
             'gradient_sha256':hashlib.sha256(raw).hexdigest(),'cpu_threads':1,'pme_threads':1,
             'interpretation':'Oracle q rounded to f32; this measures discrepancy, not a mathematical lower bound on attainable CPU residual.'}
        rows.append(row);print(json.dumps(row),flush=True)
        del context,integrator,force,system
with Path('summary.json').open('x') as f:json.dump(rows,f,indent=2)
