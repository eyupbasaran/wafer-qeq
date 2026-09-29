"""Source invariants, tiny FP32 arithmetic, and independent phase ledger only."""
import unittest
import numpy as np
import derive,ledger
class Tests(unittest.TestCase):
    def test_only_intended_source_regions_change(self):
        new=derive.source().decode();old=(derive.PARENT/'source/kernel.csl').read_text()
        for first,last in [('fn pilot_begin_checkpoint(','fn pilot_before_root_broadcast()'),
            ('    if (s == 20 or s == 21) {','fn pilot_start()')]:
            self.assertEqual(derive.block(old,first,last),derive.block(new,first,last))
        self.assertEqual(new.count('@zeros('),old.count('@zeros('))
        self.assertIn('pilot_status[23] = 6;',new)
        self.assertIn('reduce_mod.allreduce(3, &collective, reduce_mod.TYPE_BINARY_OP.ADD);',new)
        for phase in (6,7,9,10,11,12):self.assertNotIn('if (s == '+str(phase)+')',new)
        self.assertNotIn('if (s == 6 or s == 7)',new);self.assertNotIn('if (s == 11 or s == 12)',new)
    def test_rho_precedes_recentering_and_rr_is_paid(self):
        s=derive.source().decode();start=s.index('    if (s == 4) {');stop=s.index('    if (s == 30) {',start);p=s[start:stop]
        self.assertLess(p.index('const local_rho: f32 = pilot_dot(&pilot_r, &pilot_z);'),p.index('pilot_r[j] = pilot_sub(pilot_r[j], c);'))
        self.assertIn('pilot_reduce(13, pilot_dot(&pilot_r, &pilot_r));',p)
        self.assertIn('if (total < 0.0)',p);self.assertNotIn('if (total <= 0.0)',p)
        self.assertIn('if (rho <= 0.0) { pilot_finish(3); return; }',s)
    def test_fixed_separate_rounding_and_constraint_shift(self):
        F=np.float32;b=np.array([.1,.3,.7],dtype=F);r=np.array([1,3,7],dtype=F)
        y=np.multiply(b,r,dtype=F);c=np.divide(np.sum(y,dtype=F),np.sum(b,dtype=F),dtype=F)
        z=np.subtract(y,np.multiply(b,c,dtype=F),dtype=F);rho=np.sum(np.multiply(r,z,dtype=F),dtype=F)
        centered=np.subtract(r,c,dtype=F);rr=np.sum(np.multiply(centered,centered,dtype=F),dtype=F)
        self.assertTrue(np.isfinite(rho) and rho>0 and rr>=0)
        self.assertFalse(np.array_equal(z.view('u4'),np.multiply(b,centered,dtype=F).view('u4')))
    def test_acceptance_cap_restart_and_zero_path_counts(self):
        for K,Cs in [(1,[1]),(16,[16]),(52,[16,32,48,50,52]),(200,list(range(16,200,16))+[200])]:
            C=len(Cs);value=ledger.path(K,Cs)
            self.assertEqual(len(value['phases']),5*K+12*C+5)
            self.assertEqual(value['H'],K+C);self.assertEqual(value['preconditioners'],K+C)
            self.assertEqual(value['divisions_min'],4*K+5*C+2);self.assertEqual(value['divisions_max'],4*K+6*C+2)
            self.assertEqual(value['sqrts'],1+K+C)
            self.assertEqual(value['phases'].count(5),K+C);self.assertEqual(value['phases'].count(13),K+C)
            self.assertEqual(value['phases'].count(30),K)
        zero=ledger.path(0,[0],True);self.assertEqual((len(zero['phases']),zero['H'],zero['divisions_min'],zero['sqrts']),(15,1,6,2))
        with self.assertRaises(ValueError):ledger.path(52,[52])
    def test_preview_exact_and_auditor_derivation(self):
        import derive_audit
        self.assertEqual((derive.HERE/'review-v1/source/kernel.csl').read_bytes(),derive.source())
        for n,raw in derive_audit.outputs().items():self.assertEqual((derive.HERE/n).read_bytes(),raw)
if __name__=='__main__':unittest.main(verbosity=2)
