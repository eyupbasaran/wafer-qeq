import json
import math
from pathlib import Path
import sys
import time
import numpy as np
from water_support import Water

k=int(sys.argv[1]);points=int(sys.argv[2]);w=Water(k);start=time.monotonic();rows=[]
base=np.load(Path(__file__).parent/'base_oracle.npz')
system,force,integrator,context=w.context('CPU','pcg')
for point,delta in enumerate([0.,.008,-.008,0.][:points]):
    if point:w.change(force,context,delta)
    try:q=w.charges(force,context)
    except Exception as error:
        row={'k':k,'point':point,'increment':delta,'exception':str(error),'returned':False,'seconds':time.monotonic()-start}
        rows.append(row);print(json.dumps(row),flush=True);break
    gradient,f,energy,rms=w.readback(q,delta)
    oracle=np.tile(base[str(delta)],w.copies)
    rg,rf,re,rr=w.readback(oracle,delta)
    assert rr<1e-7
    np.savez_compressed(f'point-{point}.npz',q=q,reference_gradient=gradient,reference_electrostatic_forces=f)
    native=np.fromfile(f'native-gradient-{point:03d}.f32',dtype='<f4').astype(np.float64)
    assert len(native)==w.ne
    mean=math.fsum(native)/w.ne
    native_rms=math.sqrt(math.fsum((g-mean)**2 for g in native)/w.ne)
    row={'k':k,'point':point,'increment':delta,'returned':True,'native_rms':native_rms,'native_rms_over_tau':native_rms/1e-4,
         'reference_rms':rms,'q_left_per_cell':math.fsum(q[w.groups[0]])/w.copies,
         'oracle_q_left_per_cell':math.fsum(oracle[w.groups[0]])/w.copies,
         'max_charge_error':float(np.max(np.abs(q-oracle))),
         'max_force_error':float(np.max(np.abs(f-rf))),
         'force_error_rms':float(np.sqrt(np.mean((f-rf)**2))),'seconds':time.monotonic()-start}
    rows.append(row);print(json.dumps(row),flush=True)
with Path('summary.json').open('x') as out:json.dump(rows,out,indent=2)
