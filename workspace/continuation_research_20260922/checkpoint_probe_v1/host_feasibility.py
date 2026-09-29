"""One host-only first-checkpoint feasibility check from preserved CPU q1.

This does not execute a native solver, predict its exact iterate, or time it.
"""
import hashlib
import json
from pathlib import Path
import numpy as np
import audit

HERE=Path(__file__).resolve().parent

def ident(path):
    raw=path.read_bytes();return dict(bytes=len(raw),sha256=hashlib.sha256(raw).hexdigest())

def main():
    output=HERE/'host-feasibility-result-v1.json'
    audit.need(not output.exists(),'Fresh host-only observation')
    h,chi,B=audit.load_problem()
    root=audit.SCA/'cpu_control997_v1/output'
    evidence=json.loads((root/'result.json').read_text())
    audit.need(ident(root/'vectors.npz')==evidence['vectors'],'Preserved CPU state identity')
    with np.load(root/'vectors.npz',allow_pickle=False) as z:
        q=z['step_q_after'][0].copy()
    # Production performs two q projections before a checkpoint. This fixture
    # uses host division; it cannot establish native scalar accuracy.
    for _ in range(2):q=audit.sub(q,np.float32(audit.total(q)/np.float32(3000)))
    capture=audit.synthetic_fixture(h,chi,B,q)
    checked=audit.audit(capture,h,chi,B)
    scalar=capture['pilot_scalars'][-1].copy().view('f4')
    result=dict(status='PASS_HOST_FIRST_CHECKPOINT_FEASIBILITY_ONLY',
                source_cpu_q_identity=evidence['vectors'],
                modeled_checkpoint_eta=float(scalar[4]),modeled_scaled_neutrality=float(scalar[7]),
                online_eta_gate=float(np.float32(5e-7)),
                rejection_reason='modeled first checkpoint fails unchanged online gate',
                audit=checked,native_execution=False,native_iterate_prediction=False,
                native_scalar_accuracy_certified=False,performance_claimed=False)
    with output.open('x') as f:json.dump(result,f,indent=2,allow_nan=False)
    print(json.dumps({k:result[k] for k in ('status','modeled_checkpoint_eta','modeled_scaled_neutrality')},indent=2))

if __name__=='__main__':main()
