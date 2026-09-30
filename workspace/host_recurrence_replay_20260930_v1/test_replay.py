"""Synthetic original-core fixtures only; real-data replay never imports it."""
import copy
import importlib.util
import json
from pathlib import Path
import unittest
import numpy as np
from scipy import sparse
import replay as r

OPS=r.ROOT/'continuation_research_20260928/research_redteam_v1/fsai_fp32_v1/ops.py'
spec=importlib.util.spec_from_file_location('synthetic_only_original_ops',OPS)
ops=importlib.util.module_from_spec(spec);spec.loader.exec_module(ops)

def fixture(n=9,factor=False,start_at_solution=False,diagonal_spectrum=False):
    H=sparse.diags([-np.ones(n-1),2*np.ones(n),-np.ones(n-1)],[-1,0,1],format='csr',dtype=np.float32)
    if start_at_solution:H=sparse.eye(n,dtype=np.float32,format='csr')
    if diagonal_spectrum:H=sparse.diags(np.arange(1,n+1,dtype=np.float32),format='csr')
    chi=np.arange(n,dtype=np.float32)-np.float32((n-1)/2)
    B=np.divide(np.float32(1),H.diagonal(),dtype=np.float32)
    G=sparse.eye(n,dtype=np.float32,format='csr') if factor else None
    op=ops.FSAIOps(H,chi,B,B.copy(),G) if factor else ops.QualifiedOps(H,chi,B,B.copy(),'kahan_hq')
    q0=-chi if start_at_solution else np.zeros(n,dtype=np.float32)
    q,stop,state=ops.run_with_operator(op,q0)
    r.need(stop['status']=='ONLINE_CANDIDATE_RETURNED','synthetic fixture converged')
    t=ops.core.arrays(state);t.update(ops.factor_trace(op));t.update(final_q=q,q_initial=q0,history_incoming=np.empty((0,n),dtype=np.float32))
    rec=dict(status=stop['status'],updates=op.count['completed_updates'],steps=state['steps'],checkpoints=state['checkpoints'],
             preconditioners=state['preconditioners'],total_H=op.count['H32_krylov']+op.count['H32_checkpoint'],counts=dict(op.count))
    return rec,t,H,chi,B,G,q0

class Tests(unittest.TestCase):
    def test_scalar_row_oracle(self):
        data=np.array([1,1e8,-1e8,3,-0.,2],dtype=np.float32)
        A=sparse.csr_matrix((data,np.array([0,1,2,0,1,2]),np.array([0,3,6])),shape=(2,3))
        V=np.array([[1,1,1],[-1,0,2]],dtype=np.float32)
        for compensated in (False,True):
            expected=np.empty((2,2),dtype=np.float32)
            for j,x in enumerate(V):
                for row in range(2):
                    total=np.float32(0);corr=np.float32(0)
                    for pos in range(A.indptr[row],A.indptr[row+1]):
                        term=np.float32(A.data[pos]*x[A.indices[pos]])
                        if compensated:
                            y=np.float32(term-corr);tmp=np.float32(total+y)
                            corr=np.float32(np.float32(tmp-total)-y);total=tmp
                        else:total=np.float32(total+term)
                    expected[j,row]=total
            r.bits(r.product(A,V,compensated),expected,'scalar oracle')

    def test_baseline_and_factors(self):
        for use_factor in (False,True):
            with self.subTest(factor=use_factor):
                args=fixture(factor=use_factor);out=r.replay_trace(*args)
                self.assertGreater(out['updates'],0);self.assertGreater(out['beta_transitions'],0)

    def test_initial_return(self):
        for f in (False,True):self.assertEqual(r.replay_trace(*fixture(factor=f,start_at_solution=True))['updates'],0)

    def test_restarts(self):
        args=fixture(n=33,factor=True,diagonal_spectrum=True);out=r.replay_trace(*args)
        self.assertGreater(out['restarts'],0)

    def test_signed_zero(self):
        with self.assertRaises(ValueError):r.bits(np.array([0],dtype='f4'),np.array([-0.],dtype='f4'),'signed zero')

    def test_predictor(self):
        history=[np.array([x,-x],dtype=np.float32) for x in (1,2,3,4)]
        r.bits(r.prediction(history,2),np.array([5,-5],dtype=np.float32),'cubic')

    def test_mutations(self):
        args=fixture(factor=True)
        for key in ('step_Hp','checkpoint_Hq32','step_alpha','step_p_candidate','step_r_before','step_q_after','step_pHp',
                    'step_PHp','step_pPHp','step_rho','ordinary_beta','ordinary_rho_next','final_q','last_q',
                    'factor_middle','factor_output','actual_w','prec_y','prec_z','prec_rho','checkpoint_r_before'):
            with self.subTest(key=key):
                changed=list(args);changed[1]=copy.deepcopy(args[1]);value=changed[1][key]
                value.flat[0]=np.nextafter(value.flat[0],np.float32(np.inf),dtype=np.float32)
                with self.assertRaises(ValueError):r.replay_trace(*changed)
        for field in ('transition','completed'):
            with self.subTest(field=field):
                changed=list(args);changed[0]=copy.deepcopy(args[0]);changed[0]['steps'][0][field]='CORRUPTED'
                with self.assertRaises(ValueError):r.replay_trace(*changed)

if __name__=='__main__':unittest.main(verbosity=2)
