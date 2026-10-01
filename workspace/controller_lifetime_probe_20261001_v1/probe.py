"""Synthetic constructor-lifetime probe, no solver invocation or timing claim."""
import os
for k in ('OPENBLAS_NUM_THREADS','OMP_NUM_THREADS','MKL_NUM_THREADS','BLIS_NUM_THREADS','NUMEXPR_NUM_THREADS'):os.environ[k]='1'
import gc,hashlib,json,sys,weakref
from pathlib import Path
from datetime import datetime,timezone
HERE=Path(__file__).resolve().parent;ROOT=HERE.parent
STUDY=ROOT/'lattice_endpoint_controls_20261001_v1'
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def main():
    assert datetime.now(timezone.utc)<datetime(2026,10,1,9,tzinfo=timezone.utc)
    freeze=json.loads((STUDY/'FREEZE.json').read_bytes())
    for rel,pin in freeze['files'].items():assert sha(ROOT/rel)==pin
    sys.path.insert(0,str(STUDY))
    import numpy as np
    from scipy import sparse
    import common,engines
    active=common.base.old_candidate('cho')
    H=sparse.csr_matrix(np.array([[4,-1,0,0],[-1,4,-1,0],[0,-1,4,-1],[0,0,-1,4]],dtype=np.float32))
    chi=np.array([-1,0,1,0],dtype=np.float32);B=np.float32(1)/H.diagonal()
    rows=[];original=gc.isenabled();gc.collect();gc.disable()
    def construct(arm):
        op=active.TimedJacobi(H,chi,B,B.copy(),'kahan_hq')
        if arm=='constrained-fsai':
            inverse=engines.Inverse(G=sparse.eye(4,format='csr',dtype=np.float32));inverse.initialize_constraint()
            control=engines.ConstrainedCG(op,H,chi,inverse)
        elif arm=='constrained-jacobi':
            inverse=engines.Inverse(diagonal=B.astype(np.float64));inverse.initialize_constraint()
            control=engines.ConstrainedCG(op,H,chi,inverse)
        elif arm=='projected-jacobi':control=engines.ProjectedCG(op,H,chi)
        elif arm=='minres-kkt':control=engines.Minres(op,H,chi)
        else:control=engines.Direct(op,H,chi)
        assert control.h64==0 and not control.updates and not op.count
        return control
    try:
        for arm in common.ARMS:
            for intervention in ('unchanged','release_A_M'):
                control=construct(arm)
                refs={k:weakref.ref(v) for k,v in dict(controller=control,H64=control.H,fp32_operator=control.op).items()}
                if intervention=='release_A_M':control.A=None;control.M=None
                del control
                before={k:v() is not None for k,v in refs.items()}
                collected=gc.collect();after={k:v() is not None for k,v in refs.items()}
                assert not any(after.values())
                assert all(before.values()) if intervention=='unchanged' else not any(before.values())
                rows.append(dict(arm=arm,intervention=intervention,retained_after_last_external_reference=before,
                    retained_after_explicit_collection=after,collected_objects=collected))
    finally:
        if original:gc.enable()
    result=dict(status='PASS_SYNTHETIC_LIFETIME_MECHANISM',cases=rows,solver_calls=0,H_products=0,
        freeze_sha256=sha(STUDY/'FREEZE.json'),python=sys.version,gc_threshold=gc.get_threshold(),
        automatic_gc_disabled_during_probe=True,old_campaign_causality_established=False,
        scope='4x4 synthetic construction only; explicit A/M edge removal is a lifetime intervention, not a qualified solver change or a measurement of prior GC pauses',
        utc=datetime.now(timezone.utc).isoformat())
    with (HERE/'RESULT.json').open('x') as f:json.dump(result,f,indent=2)
    print(json.dumps(result))
if __name__=='__main__':main()
