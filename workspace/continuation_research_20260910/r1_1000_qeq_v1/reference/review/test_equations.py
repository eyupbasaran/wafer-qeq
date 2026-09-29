"""Hand-derived diagonal three-atom reference; no numerical solve."""
import time
START=time.perf_counter()
import argparse
import json
import math
from pathlib import Path
import unittest
import numpy as np
from scipy import sparse
import check_equations as c


def fixture():
    h64=sparse.diags([2.,4.,8.],format='csr',dtype=np.float64);h32=h64.astype(np.float32)
    chi64=np.array([1.,2.,3.],dtype=np.float64)
    B=(1./h32.diagonal().astype(np.float64)).astype(np.float32)
    solver=dict(chi=chi64.astype(np.float32),B=B,w=B.copy())
    s=np.array([-.5,-.5,-.375]);t=np.array([-.5,-.25,-.125])
    u=math.fsum(s)/math.fsum(t)
    ref=dict(aux_s=s,aux_t=t,u_aux=np.array(u),q_aux=s-u*t,
             q_kkt=np.array([2./7.,-3./28.,-5./28.]),lambda_kkt=np.array(-11./7.))
    return h64,chi64,h32,solver,ref


class Tests(unittest.TestCase):
    def test_analytic_reference(self):
        h64,chi64,h32,solver,ref=fixture()
        bits=c.represented_inputs(h64,chi64,h32,solver)
        result=c.saved_equations(h32,solver['chi'],ref)
        self.assertTrue(bits['coefficient_cast_bit_exact'])
        self.assertTrue(all(result['gates'].values()))
        self.assertEqual(result['audit_H32_products'],4)
        self.assertEqual(result['audit_rhs_solves'],0)

    def test_exact_cast_vector_and_isolation_checks(self):
        for change in ('matrixbit','chibit','Bbit','wbit','extra','dtype','pattern'):
            h64,chi64,h32,solver,_=fixture()
            if change=='matrixbit':h32.data.view(np.uint32)[0]^=1
            elif change=='chibit':solver['chi'].view(np.uint32)[0]^=1
            elif change=='Bbit':solver['B'].view(np.uint32)[0]^=1
            elif change=='wbit':solver['w'].view(np.uint32)[0]^=1
            elif change=='extra':solver['q_reference']=np.zeros(3,dtype=np.float32)
            elif change=='dtype':solver['B']=solver['B'].astype(np.float64)
            elif change=='pattern':h32=h32.tolil();h32[0,1]=1.;h32=h32.tocsr()
            with self.subTest(change=change),self.assertRaises(ValueError):
                c.represented_inputs(h64,chi64,h32,solver)

    def test_auxiliary_and_kkt_signs(self):
        for change in ('s','t','lambda','charge','nonfinite','unknown','shape'):
            _,_,h32,solver,ref=fixture()
            if change=='s':ref['aux_s']=-ref['aux_s']
            elif change=='t':ref['aux_t']=-ref['aux_t']
            elif change=='lambda':ref['lambda_kkt']=-ref['lambda_kkt']
            elif change=='charge':ref['q_kkt']=ref['q_kkt']+1e-7
            elif change=='nonfinite':ref['q_kkt'][0]=np.nan
            elif change=='unknown':ref['other']=np.zeros(3)
            elif change=='shape':ref['u_aux']=ref['u_aux'].reshape(1)
            with self.subTest(change=change),self.assertRaises(ValueError):c.saved_equations(h32,solver['chi'],ref)

    def test_algebra_is_not_only_residual_self_consistency(self):
        _,_,h32,solver,ref=fixture()
        ref['q_aux'].view(np.uint64)[0]^=1
        with self.assertRaises(ValueError):c.saved_equations(h32,solver['chi'],ref)
        _,_,h32,solver,ref=fixture();ref['u_aux'].view(np.uint64)[...]^=np.uint64(1)
        with self.assertRaises(ValueError):c.saved_equations(h32,solver['chi'],ref)

    def test_four_products_and_guard(self):
        _,_,h32,solver,ref=fixture();calls=[]
        c.saved_equations(h32,solver['chi'],ref,guard=lambda:calls.append(1))
        self.assertEqual(len(calls),5)
        def stopped():raise TimeoutError('synthetic')
        with self.assertRaises(TimeoutError):c.saved_equations(h32,solver['chi'],ref,guard=stopped)


if __name__=='__main__':
    ap=argparse.ArgumentParser();ap.add_argument('--output',type=Path,required=True)
    output=ap.parse_args().output;output.mkdir()
    result=unittest.TextTestRunner(verbosity=2).run(unittest.defaultTestLoader.loadTestsFromTestCase(Tests))
    receipt=dict(status='PASS' if result.wasSuccessful() else 'FAIL',tests=result.testsRun,
        failures=len(result.failures),errors=len(result.errors),actual_source_reads=0,
        factorization_calls=0,rhs_solve_calls=0,actual_saved_reference_checks=0,
        active_wall_seconds=time.perf_counter()-START,process_cpu_seconds_before_terminal_write=time.process_time())
    with (output/'result.json').open('x') as f:json.dump(receipt,f,indent=2);f.write('\n')
    print(json.dumps(receipt));raise SystemExit(0 if result.wasSuccessful() else 2)
