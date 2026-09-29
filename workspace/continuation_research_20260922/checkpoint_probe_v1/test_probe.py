"""Host-only positive/adversarial tests; synthetic captures are not native results."""
import unittest
import numpy as np
import audit
import prepare


class ProbeTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.h,cls.chi,cls.B=audit.load_problem()
        q=np.where(np.arange(3000)%2,np.float32(.02),np.float32(-.02)).astype('f4')
        cls.fixture=audit.synthetic_fixture(cls.h,cls.chi,cls.B,q)

    def capture(self):return {k:v.copy() for k,v in self.fixture.items()}
    def check(self,capture,hp=False):return audit.audit(capture,self.h,self.chi,self.B,check_hp=hp)
    def test_positive_and_exact_hp(self):
        r=self.check(self.capture(),True)
        self.assertEqual(r['status'],'PASS_RESTART_TRACE_AND_HP_ONLY')
        self.assertFalse(r['native_execution_proven'])
        self.assertFalse(r['native_division_accuracy_certified'])
        self.assertFalse(r['full_solver_qualified'])
        self.assertLessEqual(r['hp']['max_error_over_bound'],1)
    def test_every_counter_is_checked(self):
        for col in range(24):
            c=self.capture();c['pilot_status'][:,col]+=100
            with self.subTest(col=col),self.assertRaises(ValueError):self.check(c)
    def test_owner_disagreement(self):
        c=self.capture();c['pilot_status'][17,8]+=1
        with self.assertRaises(ValueError):self.check(c)
    def test_accepted_checkpoint_is_not_restart_evidence(self):
        c=self.capture();c['pilot_status'][:,6]=1
        with self.assertRaises(ValueError):self.check(c)
    def test_fabricated_rejection(self):
        c=self.capture();c['pilot_scalars'][:,4]=0;c['pilot_scalars'][:,7]=0
        with self.assertRaises(ValueError):self.check(c)
    def test_changed_input(self):
        c=self.capture();c['pilot_input_bits'][0,0]^=1
        with self.assertRaises(ValueError):self.check(c)
    def test_wrong_residual(self):
        c=self.capture();c['pilot_vectors'][0,2]^=1
        with self.assertRaises(ValueError):self.check(c)
    def test_wrong_restart_vector(self):
        c=self.capture();c['pilot_vectors'][0,4]^=1
        with self.assertRaises(ValueError):self.check(c)
    def test_bad_hp(self):
        c=self.capture();c['pilot_vectors'][0,6]=np.asarray(np.float32(100)).view('u4')
        with self.assertRaises(ValueError):self.check(c,True)
    def test_nonfinite_and_subnormal(self):
        for word in (1,0x7f800000,0x7fc00000):
            c=self.capture();c['pilot_vectors'][0,0]=word
            with self.subTest(word=word),self.assertRaises(ValueError):self.check(c)
    def test_wrong_scalar_consensus(self):
        c=self.capture();c['pilot_scalars'][3,9]^=1
        with self.assertRaises(ValueError):self.check(c)
    def test_closed_export_inventory(self):
        c=self.capture();c['unexpected']=np.zeros(2,dtype='u4')
        with self.assertRaises(ValueError):self.check(c)
    def test_fragment_derivation_and_native_hooks(self):
        raw=(prepare.PARENT/'solver_math.csl').read_bytes()
        result,edits=prepare.fragment(raw)
        self.assertEqual(len(edits),13)
        self.assertIn(b'if (epoch == 3) { pilot_finish(5); return; }',result)
        self.assertIn(b'if (q_column_bits[j] != PILOT_POISON) { pilot_error(); }',result)
        self.assertIn(b'if (eta <= PILOT_ONLINE_TOL and xi <= PILOT_NEUTRAL_TOL)',result)
        for edit in reversed(edits):
            result=prepare.once(result,edit['new'].encode(),edit['old'].encode())
        self.assertEqual(raw,result)
    def test_parent_mutation_rejected(self):
        raw=(prepare.PARENT/'solver_math.csl').read_bytes()+b'\n'
        with self.assertRaises(ValueError):prepare.fragment(raw)


if __name__=='__main__':unittest.main(verbosity=2)
