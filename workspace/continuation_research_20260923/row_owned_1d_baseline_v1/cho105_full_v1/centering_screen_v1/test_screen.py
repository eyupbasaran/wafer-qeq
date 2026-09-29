import unittest
import numpy as np
import screen as s
class Tests(unittest.TestCase):
    def test_only_RHS_and_prediction_event(self):
        text=s.kernel().decode();text=text.replace(s.REPLACEMENT,s.ANCHOR)
        text=text.replace('dict(center_sum=np.asarray(center_sum),center=np.asarray(center),centered_chi=centered_chi,sh=sh,th=th,s0=s,t0=t,b_s=b_s,b_t=b_t,','dict(sh=sh,th=th,s0=s,t0=t,b_s=b_s,b_t=b_t,')
        self.assertEqual(text,(s.OLD/'candidate-v1/kernel.py').read_text())
    def test_exact_math_fixed_charge_invariance(self):
        h=np.array([[4.,1.,0.],[1.,5.,1.],[0.,1.,3.]])
        chi=np.array([5.,7.,9.]);ones=np.ones(3)
        k=np.block([[h,ones[:,None]],[ones[None,:],np.zeros((1,1))]])
        for charge in (0.,1.):
            a=np.linalg.solve(k,np.r_[-chi,charge]);b=np.linalg.solve(k,np.r_[-(chi-chi.mean()),charge])
            np.testing.assert_allclose(a[:3],b[:3],atol=1e-14,rtol=0)
    def test_original_online_gradient_retained(self):
        text=s.kernel().decode()
        self.assertIn("projected_rhs = op.neg(op.project(chi,'initial',2),'initial')",text)
        self.assertIn('hp,raw,fresh,eta,charge_sum,l1,xi = op.online(q,den)',text)
        self.assertIn("extra['centering_logical_SUM'] += 1",text)
        self.assertNotIn('reference',s.REPLACEMENT)
if __name__=='__main__':unittest.main()
