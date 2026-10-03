"""Call the unchanged official CPU solver, then its own native derivative body."""
import ctypes as ct
import hashlib
import json
import math
import os
from pathlib import Path
import sys
import time

root=Path('/run/qeq-openmm-20261003-v2');plugins=root/'site/OpenMM.libs/lib/plugins'
os.environ['OPENMM_PLUGIN_DIR']=str(plugins)
os.environ['OPENMM_CPU_THREADS']='1';os.environ['QEQ_CPU_THREADS']='1'
import numpy as np
import openmm as mm
from water_support import Water

ct.CDLL(str(plugins/'libOpenMMCPU.so'),mode=ct.RTLD_GLOBAL)
observer=ct.CDLL(str(root/'official-observer-build-v1/official-observer.so'))
dp=ct.POINTER(ct.c_double);ip=ct.POINTER(ct.c_int)
observer.official_cpu_gradient.argtypes=[ct.c_void_p,ct.c_int,ct.c_int,dp,dp,ip,ct.c_char_p,ct.c_char_p]
observer.official_cpu_gradient.restype=ct.c_int
k=int(sys.argv[1]);w=Water(k);base=np.load('base_oracle.npz');rows=[]
system,force,integrator,context=w.context('CPU','pcg')
for point,delta in enumerate([0.,.008,-.008,0.]):
    start=time.monotonic()
    if point:w.change(force,context,delta)
    q=w.charges(force,context);solve_seconds=time.monotonic()-start
    native=np.empty(w.ne,dtype=np.float64);indices=np.empty(w.ne,dtype=np.int32)
    error=ct.create_string_buffer(1024);owner=ct.create_string_buffer(1024)
    rc=observer.official_cpu_gradient(ct.c_void_p(int(context.this)),w.n,w.ne,q.ctypes.data_as(dp),native.ctypes.data_as(dp),indices.ctypes.data_as(ip),error,owner)
    assert rc==0,error.value
    assert Path(owner.value.decode()).resolve()==(plugins/'libOpenMMCPU.so').resolve(),owner.value
    after=w.charges(force,context)
    assert q.tobytes()==after.tobytes() and context.getStepCount()==0
    mean=math.fsum(native)/w.ne;rms=math.sqrt(math.fsum((x-mean)**2 for x in native)/w.ne)
    grad,f,energy,rr=w.readback(q,delta)
    oracle=np.tile(base[str(delta)],w.copies)
    rg,rf,re,orr=w.readback(oracle,delta);assert orr<1e-7
    np.savez_compressed(f'point-{point}.npz',q=q,native_gradient=native,native_gradient_system_indices=indices,
                        reference_gradient=grad,reference_forces=f)
    row={'k':k,'point':point,'increment':delta,'platform':'official CPU','openmm_version':mm.__version__,
         'native_rms':rms,'native_rms_over_tau':rms/1e-4,'reference_rms':rr,'solve_seconds':solve_seconds,
         'q_left_per_cell':math.fsum(q[w.groups[0]])/w.copies,'oracle_q_left_per_cell':math.fsum(oracle[w.groups[0]])/w.copies,
         'max_charge_error':float(np.max(np.abs(q-oracle))),'max_force_error':float(np.max(np.abs(f-rf))),
         'charge_words_unchanged_by_observation':True,'native_derivative_symbol_owner':owner.value.decode(),
         'official_cpu_sha256':hashlib.sha256((plugins/'libOpenMMCPU.so').read_bytes()).hexdigest(),
         'official_core_sha256':hashlib.sha256((plugins.parent/'libOpenMM.so').read_bytes()).hexdigest()}
    rows.append(row);print(json.dumps(row),flush=True)
with Path('summary.json').open('x') as out:json.dump(rows,out,indent=2)
