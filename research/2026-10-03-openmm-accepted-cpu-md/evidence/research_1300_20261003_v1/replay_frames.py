"""Frozen-method shared-frame application replay; no MD in this worker."""
import ctypes as ct
import hashlib
import json
import math
import os
from pathlib import Path
import sys
import time

root=Path('/run/qeq-openmm-20261003-v2');variant=sys.argv[1];k=int(sys.argv[2])
assert variant in ['official-pcg','official-cg','rescaled-projected'] and k in [1,2,4,8]
plugins=root/('cpu-rescaled-build-v1/rescaled-projected' if variant=='rescaled-projected' else 'site/OpenMM.libs/lib/plugins')
os.environ['OPENMM_PLUGIN_DIR']=str(plugins);os.environ['OPENMM_CPU_THREADS']='1';os.environ['QEQ_CPU_THREADS']='1'
expected='3aec7a7a7f7e0509817f0e4990ddaf755ad2b60efe3473e2bee6dedf99bd3bc2' if variant=='rescaled-projected' else '8681807a6f29d1ac272c1baf4a354dcad778c02c71f12331c052495550dd5df0'
assert hashlib.sha256((plugins/'libOpenMMCPU.so').read_bytes()).hexdigest()==expected
import numpy as np
import openmm as mm
from water_support import Water

if variant.startswith('official-'):
    ct.CDLL(str(plugins/'libOpenMMCPU.so'),mode=ct.RTLD_GLOBAL)
    observer=ct.CDLL(str(root/'official-observer-build-v2/official-observer.so'))
    dp=ct.POINTER(ct.c_double);ip=ct.POINTER(ct.c_int)
    observer.official_cpu_gradient.argtypes=[ct.c_void_p,ct.c_int,ct.c_int,dp,dp,ip,ct.c_char_p,ct.c_char_p]
    observer.official_cpu_gradient.restype=ct.c_int

w=Water(k);method='cg' if variant=='official-cg' else 'pcg'
system,force,integrator,context=w.context('CPU',method);rows=[]
for frame,step in enumerate([0,100,250,500,750,1000]):
    file=Path(f'frame-{step:04d}.npz')
    with np.load(file) as raw:
        base_position=raw['positions'];base_q=raw['q']
    w.positions=np.ascontiguousarray(np.concatenate([base_position+np.array([0,2*j,2*h]) for j in range(k) for h in range(k)]))
    start=time.monotonic();context.setPositions(w.positions)
    try:q=w.charges(force,context)
    except Exception as error:
        row={'frame':frame,'step':step,'returned':False,'error':str(error),'solve_seconds':time.monotonic()-start}
        rows.append(row);print(json.dumps(row),flush=True);break
    elapsed=time.monotonic()-start
    if variant.startswith('official-'):
        native=np.empty(w.ne,dtype=np.float64);indices=np.empty(w.ne,dtype=np.int32)
        error=ct.create_string_buffer(1024);owner=ct.create_string_buffer(1024)
        rc=observer.official_cpu_gradient(ct.c_void_p(int(context.this)),w.n,w.ne,q.ctypes.data_as(dp),native.ctypes.data_as(dp),indices.ctypes.data_as(ip),error,owner)
        assert rc==0,error.value
        assert Path(owner.value.decode()).resolve()==(plugins/'libOpenMMCPU.so').resolve()
        assert q.tobytes()==w.charges(force,context).tobytes()
    else:
        native=np.fromfile(f'native-gradient-{frame:03d}.f32',dtype='<f4').astype(np.float64)
        assert len(native)==w.ne
    mean=math.fsum(native)/w.ne
    nr=math.sqrt(math.fsum((x-mean)**2 for x in native)/w.ne)
    gradient,f,energy,rr=w.readback(q,0)
    oracle=np.tile(base_q,w.copies)
    rg,rf,re,orr=w.readback(oracle,0);assert orr<1e-7
    electrodes=q[w.elec];total=math.fsum(electrodes);norm1=math.fsum(abs(x) for x in electrodes)
    np.savez_compressed(f'replay-{step:04d}.npz',q=q,native_gradient=native,reference_gradient=gradient,reference_electrostatic_forces=f)
    row={'frame':frame,'step':step,'returned':True,'native_rms':nr,'native_rms_over_tau':nr/1e-4,
         'native_pass':nr<=float(np.float32(1e-4)),'reference_rms':rr,'matrix_oracle_rms':orr,
         'solve_seconds':elapsed,'q_left_per_cell':math.fsum(q[w.groups[0]])/w.copies,
         'oracle_q_left_per_cell':math.fsum(oracle[w.groups[0]])/w.copies,
         'max_charge_error':float(np.max(np.abs(q-oracle))),
         'max_force_error':float(np.max(np.abs(f-rf))),'force_error_rms':float(np.sqrt(np.mean((f-rf)**2))),
         'electrode_charge_sum_e':total,'scaled_neutrality':abs(total)/max(1.,norm1),
         'input_frame_sha256':hashlib.sha256(file.read_bytes()).hexdigest()}
    rows.append(row);print(json.dumps(row),flush=True)
    with Path('replay.jsonl').open('a') as f:f.write(json.dumps(row)+'\n')
with Path('summary.json').open('x') as f:json.dump({'variant':variant,'k':k,'electrodes':w.ne,'particles':w.n,
    'plugin_sha256':expected,'cpu_threads':1,'pme_threads':1,'rows':rows,
    'all_six_returned_and_native_accepted':len(rows)==6 and all(r.get('native_pass',False) for r in rows),
    'scope':'Static shared-frame replay from an actual 1 ps base trajectory. No MD in the supercell; correlated replicas/frames, not independent samples.'},f,indent=2)
