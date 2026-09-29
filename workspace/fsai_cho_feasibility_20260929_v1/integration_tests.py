"""Synthetic candidate-to-independent-auditor interface test, no real inputs."""
import time
import argparse
from pathlib import Path
import numpy as np
from scipy import sparse
import candidate as c
import audit as a
from common import HERE,save,sha,need

def main(output):
    started=time.perf_counter();a.START=started;c.builder.guard=a.guard
    need(a.selftests()['status']=='PASS_AUDITOR_SYNTHETIC_TESTS','Auditor independent selftests')
    H=sparse.csr_matrix(np.array([[4.,1.,.5],[1.,3.,.25],[.5,.25,2.]],dtype=np.float32))
    chi=np.array([1.,-2.,3.],dtype=np.float32);B=np.divide(np.float32(1),H.diagonal(),dtype=np.float32)
    graph=sparse.csr_matrix(np.ones((3,3),dtype=np.int8)-np.eye(3,dtype=np.int8))
    _,_,G,_,_=c.builder.build_factor(H.astype(np.float64),graph)
    passed=[]
    for kind in ('jacobi','fsai'):
        op=c.TimedJacobi(H,chi,B,B.copy(),'kahan_hq') if kind=='jacobi' else c.TimedFSAI(H,chi,B,B.copy(),G)
        q0=np.zeros(3,dtype=np.float32);q,status,state=c.ops.run_with_operator(op,q0,state={},guard=a.guard)
        tr=c.ops.core.arrays(state);tr.update(c.ops.factor_trace(op));tr.update(final_q=q,q_initial=q0)
        rec=dict(status=status['status'],stop=status,updates=op.count['completed_updates'],total_H=op.count['H32_krylov']+op.count['H32_checkpoint'],
            steps=state['steps'],checkpoints=state['checkpoints'],preconditioners=state['preconditioners'],counts=dict(op.count),reference_reads=0)
        factor=None if kind=='jacobi' else (G,G.T.tocsr())
        result=a.verify_trace(rec,tr,H,dict(chi=chi,B=B),np.arange(3),factor,True)
        need(result['online_candidate'],'Synthetic complete trace accepted');passed.append(kind+'_actual_complete_trace_audited')
        if kind=='fsai':
            bad={k:v.copy() for k,v in tr.items()};bad['factor_middle'][0,0]+=np.float32(.001)
            rejected=False
            try:a.verify_trace(rec,bad,H,dict(chi=chi,B=B),np.arange(3),factor,True)
            except AssertionError:rejected=True
            need(rejected,'Corrupted factor intermediate rejected');passed.append('factor_trace_tampering_rejected')
    save(output,dict(status='PASS_SYNTHETIC_INTEGRATION',tests=passed,water_inputs_read=False,wall_seconds=time.perf_counter()-started,
        sources={name:sha(HERE/name) for name in ('candidate.py','audit.py','integration_tests.py')}))
    print(passed,flush=True)

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--output',type=Path,required=True);main(p.parse_args().output)
