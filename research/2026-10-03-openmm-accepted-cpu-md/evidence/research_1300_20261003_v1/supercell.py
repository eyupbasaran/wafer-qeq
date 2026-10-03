import gc
import hashlib
import json
import math
from pathlib import Path
import sys
import time
import numpy as np
from water_support import Water

k=int(sys.argv[1]);assert k in [1,2,4,8]
started=time.monotonic();w=Water(k);rows=[];increments=[0.,.008,-.008,0.]
oracle={};oracle_force={};oracle_rms={}
if k==1:
    system,force,integrator,context=w.context('Reference','matrix')
    for j,delta in enumerate(increments[:3]):
        if j:w.change(force,context,delta)
        q=w.charges(force,context)
        g,f,e,r=w.readback(q,delta)
        assert r<=1e-7,('matrix_residual',r)
        oracle[str(delta)]=q;oracle_force[str(delta)]=f;oracle_rms[str(delta)]=r
    np.savez_compressed('base_oracle.npz',**oracle)
    del context,integrator,force,system;gc.collect()
else:
    with np.load('base_oracle.npz') as z:
        for delta in increments[:3]:
            q=np.tile(z[str(delta)],w.copies)
            g,f,e,r=w.readback(q,delta)
            assert r<=1e-7,('replicated_oracle_residual',k,r)
            oracle[str(delta)]=q;oracle_force[str(delta)]=f;oracle_rms[str(delta)]=r
print(json.dumps({'k':k,'oracle_rms':oracle_rms}),flush=True)

for platform,method in [('CPU','cg'),('CPU','pcg'),('Reference','pcg')]:
    system,force,integrator,context=w.context(platform,method)
    first=None
    for point,delta in enumerate(increments):
        if point:w.change(force,context,delta)
        q=w.charges(force,context)
        if first is None:first=q.copy()
        g,f,e,r=w.readback(q,delta)
        refq=oracle[str(delta)];reff=oracle_force[str(delta)]
        name=f'{platform}-{method}-{point}'
        np.savez_compressed(name+'.npz',q=q,gradient=g,force=f)
        row={'k':k,'cells':w.copies,'electrodes':w.ne,'platform':platform,'method':method,'point':point,'increment':delta,
             'common_rms':r,'rms_over_tau':r/1e-4,'q_left_per_cell':math.fsum(q[w.groups[0]])/w.copies,
             'oracle_q_left_per_cell':math.fsum(refq[w.groups[0]])/w.copies,
             'max_charge_error':float(np.max(np.abs(q-refq))),
             'max_force_error':float(np.max(np.abs(f-reff))),
             'force_error_rms':float(np.sqrt(np.mean((f-reff)**2))),
             'neutrality':math.fsum(q[w.elec]),'same_as_initial':bool(np.array_equal(first,q)),
             'max_abs_change_from_initial':float(np.max(np.abs(q-first))),'seconds':time.monotonic()-started}
        rows.append(row)
        with Path('rows.jsonl').open('a') as out:out.write(json.dumps(row)+'\n')
        print(json.dumps(row),flush=True)
    del context,integrator,force,system;gc.collect()
comparisons=[]
for platform,method in [('CPU','cg'),('CPU','pcg'),('Reference','pcg')]:
    arm=[r for r in rows if r['platform']==platform and r['method']==method]
    ref_response=(arm[1]['oracle_q_left_per_cell']-arm[2]['oracle_q_left_per_cell'])/.016
    response=(arm[1]['q_left_per_cell']-arm[2]['q_left_per_cell'])/.016
    comparisons.append({'platform':platform,'method':method,'response':response,'oracle_response':ref_response,
          'relative_response_error':abs(response/ref_response-1),'max_rms_over_tau':max(r['rms_over_tau'] for r in arm),
          'max_force_error':max(r['max_force_error'] for r in arm),'max_charge_error':max(r['max_charge_error'] for r in arm)})
summary={'k':k,'cells':w.copies,'electrodes':w.ne,'oracle_rms':oracle_rms,'comparisons':comparisons,
         'seconds':time.monotonic()-started,'integration_steps':0}
with Path('summary.json').open('x') as out:json.dump(summary,out,indent=2)
print(json.dumps(summary),flush=True)
