"""Tiny analytic source-style dual kernel tests; never reads scientific inputs.

The parent controls test execution. Importing this file runs no tests or solver.
"""
import copy
import json
import struct
import time
import unittest
import numpy as np
from scipy import sparse
from kernel import solve as kernel_solve,predict,reconstruct,counts

F=np.float32


def solve(*args,**kwargs):
    """Only unwrap the public result ABI; arithmetic stays in the tested kernel."""
    result=kernel_solve(*args,**kwargs)
    if set(result)!={'arrays','status'}:raise AssertionError('Exact public kernel return ABI')
    expected={'x','r','z','d','Hx0','Hd','rho','eta','alpha','beta','dHd','bnorm'}
    if set(result['arrays'])!=expected:raise AssertionError('Exact public trace array ABI')
    return dict(result['arrays'],status=result['status'])


def bits_equal(test,actual,expected):
    a=np.asarray(actual);b=np.asarray(expected)
    test.assertEqual(a.dtype,b.dtype);test.assertEqual(a.shape,b.shape)
    test.assertTrue(np.array_equal(a.view('u4'),b.view('u4')))


def mul(a,b):return np.multiply(a,b,dtype=F)
def add(a,b):return np.add(a,b,dtype=F)
def sub(a,b):return np.subtract(a,b,dtype=F)
def div(a,b):return np.divide(F(a),F(b),dtype=F)
def total(v):return np.sum(np.ascontiguousarray(v,dtype=F),dtype=F)
def dot(a,b):return total(mul(a,b))


class CountingCSR(sparse.csr_matrix):
    """Actual CSR subtype, counting only matvecs performed by the tested kernel."""
    def __init__(self,*args,**kwargs):
        super().__init__(*args,**kwargs)
        self.calls=[]
    def __matmul__(self,value):
        self.calls.append(np.asarray(value).copy())
        return super().__matmul__(value)


def problem():
    return CountingCSR(np.array([[2.,1.],[1.,2.]],dtype=F)),np.array([-1.,-3.],dtype=F),np.full(2,.5,dtype=F)


def scalar32(value):
    return struct.unpack('<f',struct.pack('<f',float(value)))[0]


def independent_predict(sh,th):
    s=[];t=[]
    for col in range(sh.shape[1]):
        left=scalar32(4*scalar32(float(sh[0,col])+float(sh[2,col])))
        right=scalar32(scalar32(6*float(sh[1,col]))+float(sh[3,col]))
        s.append(scalar32(left-right))
        difference=scalar32(float(th[0,col])-float(th[1,col]))
        t.append(scalar32(float(th[2,col])+scalar32(3*difference)))
    return np.array(s,dtype=F),np.array(t,dtype=F)


class Tests(unittest.TestCase):
    def check_trace(self,H,b,B,x0,record,imax,tol):
        """Recompute saved primitive relations, not another iterative solver."""
        k=len(record['alpha']);n=len(b)
        self.assertLessEqual(k,imax-1)
        self.assertEqual(record['status'] in ('SOURCE_TARGET','ITERATION_CAP'),True)
        for name in ('x','r','z','d'):
            self.assertEqual(record[name].shape,(k+1,n));self.assertEqual(record[name].dtype,F)
            self.assertTrue(np.isfinite(record[name]).all())
        for name in ('rho','eta'):
            self.assertEqual(record[name].shape,(k+1,));self.assertEqual(record[name].dtype,F)
        for name in ('alpha','beta','dHd'):
            self.assertEqual(record[name].shape,(k,));self.assertEqual(record[name].dtype,F)
        self.assertEqual(record['Hd'].shape,(k,n));self.assertEqual(record['Hd'].dtype,F)
        self.assertEqual(record['Hx0'].shape,(n,));self.assertEqual(record['Hx0'].dtype,F)
        self.assertEqual(np.asarray(record['bnorm']).shape,());self.assertEqual(np.asarray(record['bnorm']).dtype,F)
        plain=sparse.csr_matrix(H)
        bits_equal(self,record['Hx0'],plain@x0)
        bits_equal(self,record['x'][0],x0)
        bits_equal(self,record['r'][0],sub(b,record['Hx0']))
        bits_equal(self,record['d'][0],mul(B,record['r'][0]))
        bits_equal(self,record['bnorm'],np.sqrt(dot(b,b),dtype=F))
        for i in range(k+1):
            bits_equal(self,record['z'][i],mul(B,record['r'][i]))
            bits_equal(self,record['rho'][i],np.asarray(dot(record['r'][i],record['z'][i])))
            eta=div(np.sqrt(record['rho'][i],dtype=F),record['bnorm'])
            bits_equal(self,record['eta'][i],np.asarray(eta))
        for i in range(k):
            bits_equal(self,record['Hd'][i],plain@record['d'][i])
            bits_equal(self,record['dHd'][i],np.asarray(dot(record['d'][i],record['Hd'][i])))
            self.assertGreater(float(record['dHd'][i]),0)
            alpha=div(record['rho'][i],record['dHd'][i])
            bits_equal(self,record['alpha'][i],np.asarray(alpha))
            bits_equal(self,record['x'][i+1],add(record['x'][i],mul(alpha,record['d'][i])))
            bits_equal(self,record['r'][i+1],sub(record['r'][i],mul(alpha,record['Hd'][i])))
            beta=div(record['rho'][i+1],record['rho'][i])
            bits_equal(self,record['beta'][i],np.asarray(beta))
            bits_equal(self,record['d'][i+1],add(record['z'][i+1],mul(beta,record['d'][i])))
        self.assertTrue(np.all(record['eta'][:-1]>tol))
        if record['status']=='SOURCE_TARGET':self.assertLessEqual(record['eta'][-1],tol)
        else:self.assertEqual(k,imax-1)

    def test_source_predicate_is_not_euclidean_relative_residual(self):
        H=CountingCSR(np.eye(2,dtype=F)*F(4));b=np.array([1.,-1.],dtype=F);B=np.full(2,.25,dtype=F)
        x0=np.array([.249999625,-.249999625],dtype=F);tol=F(1e-6)
        result=solve(H,b,B,x0,imax=8,tol=tol)
        self.assertEqual(result['status'],'SOURCE_TARGET');self.assertEqual(len(result['alpha']),0)
        residual=result['r'][0]
        euclidean=div(np.sqrt(dot(residual,residual),dtype=F),np.sqrt(dot(b,b),dtype=F))
        self.assertGreater(euclidean,tol);self.assertLessEqual(result['eta'][0],tol)
        self.assertEqual(len(H.calls),1);self.check_trace(H,b,B,x0,result,8,tol)

    def test_exact_nonzero_initial_guess_still_pays_initial_product(self):
        H=CountingCSR(np.eye(2,dtype=F)*F(2));b=np.array([2.,-2.],dtype=F);B=np.full(2,.5,dtype=F);x0=b/F(2)
        result=solve(H,b,B,x0,imax=8,tol=F(1e-6))
        self.assertEqual(result['status'],'SOURCE_TARGET');self.assertEqual(len(H.calls),1)
        bits_equal(self,H.calls[0],x0);bits_equal(self,result['Hx0'],b)
        self.assertEqual(result['rho'][0],0);self.assertEqual(result['eta'][0],0)
        self.check_trace(H,b,B,x0,result,8,F(1e-6))

    def test_auxiliary_rhs_can_require_different_update_counts(self):
        H,b,B=problem();zero=np.zeros(2,dtype=F)
        s=solve(H,b,B,zero,imax=10,tol=F(1e-6));calls_s=len(H.calls)
        t_rhs=np.full(2,-1,dtype=F);t=solve(H,t_rhs,B,zero,imax=10,tol=F(1e-6))
        self.assertEqual(len(s['alpha']),2);self.assertEqual(len(t['alpha']),1)
        self.assertEqual(calls_s,3);self.assertEqual(len(H.calls)-calls_s,2)
        self.check_trace(H,b,B,zero,s,10,F(1e-6));self.check_trace(H,t_rhs,B,zero,t,10,F(1e-6))

    def test_imax_two_permits_one_update_and_terminal_direction(self):
        H,b,B=problem();zero=np.zeros(2,dtype=F);tol=F(1e-12)
        result=solve(H,b,B,zero,imax=2,tol=tol)
        self.assertEqual(result['status'],'ITERATION_CAP');self.assertEqual(len(result['alpha']),1)
        self.assertEqual(len(H.calls),2);self.assertGreater(result['eta'][-1],tol)
        self.check_trace(H,b,B,zero,result,2,tol)

    def test_imax_one_exact_initial_solution_retains_source_cap_precedence(self):
        H=CountingCSR(np.eye(2,dtype=F)*F(2));b=np.array([2.,-2.],dtype=F)
        B=np.full(2,.5,dtype=F);x0=b/F(2)
        result=solve(H,b,B,x0,imax=1,tol=F(1e-6))
        self.assertEqual(result['status'],'ITERATION_CAP');self.assertEqual(len(result['alpha']),0)
        self.assertEqual(result['eta'][-1],0);self.assertEqual(len(H.calls),1)
        self.check_trace(H,b,B,x0,result,1,F(1e-6))

    def test_imax_two_converging_first_update_retains_source_cap_precedence(self):
        H=CountingCSR(np.eye(2,dtype=F)*F(2));b=np.array([1.,-1.],dtype=F)
        B=np.full(2,.5,dtype=F);x0=np.zeros(2,dtype=F)
        result=solve(H,b,B,x0,imax=2,tol=F(1e-6))
        self.assertEqual(result['status'],'ITERATION_CAP');self.assertEqual(len(result['alpha']),1)
        self.assertEqual(result['eta'][-1],0);self.assertEqual(len(H.calls),2)
        self.check_trace(H,b,B,x0,result,2,F(1e-6))

    def test_converging_last_update_still_computes_nonzero_beta(self):
        H,b,B=problem();zero=np.zeros(2,dtype=F);tol=F(.3)
        result=solve(H,b,B,zero,imax=8,tol=tol)
        self.assertEqual(result['status'],'SOURCE_TARGET');self.assertEqual(len(result['alpha']),1)
        self.assertGreater(result['rho'][-1],0);self.assertGreater(result['beta'][-1],0)
        self.assertTrue(np.any(result['d'][-1]!=0));self.assertEqual(len(H.calls),2)
        self.check_trace(H,b,B,zero,result,8,tol)

    def test_exact_terminal_zero_rho_beta_and_direction_are_legal(self):
        H=CountingCSR(np.eye(2,dtype=F)*F(2));b=np.array([1.,-1.],dtype=F);B=np.full(2,.5,dtype=F);zero=np.zeros(2,dtype=F)
        result=solve(H,b,B,zero,imax=8,tol=F(1e-6))
        self.assertEqual(result['status'],'SOURCE_TARGET');self.assertEqual(len(result['beta']),1)
        self.assertEqual(result['rho'][-1],0);self.assertEqual(result['beta'][-1],0)
        self.assertTrue(np.all(result['d'][-1]==0));self.assertEqual(len(H.calls),2)
        self.check_trace(H,b,B,zero,result,8,F(1e-6))

    def test_full_source_history_formula_and_underfilled_startup(self):
        sh=np.array([[1,2,-1],[3,-4,5],[6,7,-8],[9,-10,11]],dtype=F);th=sh.copy();before=(sh.copy(),th.copy())
        s,t=predict(sh,th)
        bits_equal(self,s,np.array([1,70,-77],dtype=F));bits_equal(self,t,np.array([0,25,-26],dtype=F))
        for actual,expected in zip((s,t),independent_predict(sh,th)):bits_equal(self,actual,expected)
        bits_equal(self,sh,before[0]);bits_equal(self,th,before[1])
        sh.fill(0);th.fill(0)
        s,t=predict(sh,th);bits_equal(self,s,np.zeros(3,dtype=F));bits_equal(self,t,np.zeros(3,dtype=F))
        sh[0]=[1,2,3];th[0]=[-1,-2,-3]
        s,t=predict(sh,th)
        bits_equal(self,s,np.array([4,8,12],dtype=F));bits_equal(self,t,np.array([-3,-6,-9],dtype=F))
        self.assertFalse(np.shares_memory(s,sh));self.assertFalse(np.shares_memory(t,th))

    def test_predictor_fp32_association_and_zero_sign_bits(self):
        sh=np.array([[2**24,1+2**-23,-0.0],[1,2,-1],[1,-1,-0.0],[2,-3,0]],dtype=F)
        th=np.array([[2**24,1+2**-23,-0.0],[2**24,-1,0],[1,2,-0.0],[0,0,0]],dtype=F)
        for actual,expected in zip(predict(sh,th),independent_predict(sh,th)):bits_equal(self,actual,expected)

    def test_auxiliary_signs_and_separate_charge_reconstruction(self):
        # H=2I, chi=[2,6], exact Hs=-chi and Ht=-1.
        s=np.array([-1.,-3.],dtype=F);t=np.array([-.5,-.5],dtype=F)
        q,u,ss,tt=reconstruct(s,t)
        bits_equal(self,q,np.array([1.,-1.],dtype=F));bits_equal(self,np.asarray(u),np.asarray(F(4)))
        bits_equal(self,np.asarray(ss),np.asarray(F(-4)));bits_equal(self,np.asarray(tt),np.asarray(F(-1)))
        gradient=add(mul(F(2),q),np.array([2.,6.],dtype=F))
        bits_equal(self,gradient,np.full(2,4,dtype=F));self.assertEqual(total(q),0)
        s=np.array([1e6,1,-1e6,2],dtype=F);t=np.array([-1,-.5,-2,-1],dtype=F)
        q,u,ss,tt=reconstruct(s,t);expected_u=div(total(s),total(t))
        bits_equal(self,np.asarray(u),np.asarray(expected_u));bits_equal(self,q,sub(s,mul(expected_u,t)))

    def test_zero_denominator_and_indefinite_curvature_fail(self):
        with self.assertRaises((ValueError,FloatingPointError)):
            reconstruct(np.array([1.,2.],dtype=F),np.array([-1.,1.],dtype=F))
        H=CountingCSR(-np.eye(2,dtype=F));b=np.array([1.,-1.],dtype=F)
        with self.assertRaises((ValueError,FloatingPointError)):
            solve(H,b,np.ones(2,dtype=F),np.zeros(2,dtype=F),imax=8,tol=F(1e-6))

    def test_source_logical_count_formula_zero_and_terminal_update(self):
        self.assertEqual(counts(0,2,4),dict(initial_H_products=1,krylov_H_products=0,completed_updates=0,
            logical_sum_reductions=2,inverse_actions=1,inverse_scalar_multiplies=2,vector_multiplies=0,
            vector_add_sub=2,dot_scalar_multiplies=4,scalar_divisions=1,scalar_square_roots=2,
            H_coefficient_multiplies=4,source_returned_matvecs=1))
        self.assertEqual(counts(1,2,4),dict(initial_H_products=1,krylov_H_products=1,completed_updates=1,
            logical_sum_reductions=4,inverse_actions=2,inverse_scalar_multiplies=4,vector_multiplies=6,
            vector_add_sub=8,dot_scalar_multiplies=8,scalar_divisions=4,scalar_square_roots=3,
            H_coefficient_multiplies=8,source_returned_matvecs=2))

    def test_invalid_dtype_and_nonfinite_contracts(self):
        for changed in ('H','b','B','x0'):
            H,b,B=problem();values=dict(H=H,b=b,B=B,x0=np.zeros(2,dtype=F))
            values[changed]=values[changed].astype(np.float64)
            with self.subTest(changed=changed),self.assertRaises((ValueError,FloatingPointError)):
                solve(**values,imax=8,tol=F(1e-6))
        for changed in ('b','B','x0'):
            H,b,B=problem();values=dict(H=H,b=b,B=B,x0=np.zeros(2,dtype=F));values[changed][0]=np.nan
            with self.subTest(changed=changed),self.assertRaises((ValueError,FloatingPointError)):
                solve(**values,imax=8,tol=F(1e-6))
        with self.assertRaises((ValueError,FloatingPointError)):
            predict(np.zeros((4,2),dtype='f8'),np.zeros((4,2),dtype=F))
        with self.assertRaises((ValueError,FloatingPointError)):
            reconstruct(np.ones(2,dtype='f8'),-np.ones(2,dtype=F))


if __name__=='__main__':
    start=time.perf_counter()
    result=unittest.TextTestRunner(verbosity=2).run(unittest.defaultTestLoader.loadTestsFromTestCase(Tests))
    print(json.dumps(dict(tests=result.testsRun,passed=result.wasSuccessful(),test_wall_seconds=time.perf_counter()-start,
        process_cpu_seconds=time.process_time(),maximum_rows=4,scientific_input_reads=0,source_case_invocations=0)))
    raise SystemExit(0 if result.wasSuccessful() else 2)
