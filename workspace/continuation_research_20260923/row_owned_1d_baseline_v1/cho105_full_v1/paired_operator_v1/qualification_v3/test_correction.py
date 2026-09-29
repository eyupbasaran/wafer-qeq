import hashlib,json,unittest
import derive_core as d
import contract as c
import test_component as t
class CorrectionTests(unittest.TestCase):
    def test_exact_derivation_and_preserved_parent(self):
        made,meta,archive=d.outputs()
        for n,raw in made.items():self.assertEqual((d.HERE/n).read_bytes(),raw)
        self.assertEqual([n for n in d.FILES if made[n]!=(d.PARENT/n).read_bytes()],['contract.py','fixture.py'])
        self.assertEqual(c.CANDIDATE_SHA,d.CANDIDATE_SHA);self.assertEqual(c.H_TERMINAL_PHASE,5)
    def test_rebound_fixture_identical_archive(self):
        made,meta,archive=d.outputs();p=d.HERE/'fixture-v1'
        self.assertEqual((p/'driver-inputs.npz').read_bytes(),archive)
        sha=hashlib.sha256((p/'manifest.json').read_bytes()).hexdigest();a,m=c.load_fixture(p,sha)
        self.assertEqual(m,meta);self.assertEqual(a['run_config'].shape,(8,5,7,3))
        with self.assertRaises(ValueError):c.load_fixture(d.FIXTURE,d.FIXTURE_SHA)
    def test_zero_H_terminal_phase_rejected_all_epochs(self):
        a=t.toy();cap=t.capture(a)
        for i in range(8):
            c.check_h(cap,a,i);bad={n:v.copy() for n,v in cap.items()};bad['h%d_status'%(i+1)][:,:,3]=0
            with self.assertRaises(ValueError):c.check_h(bad,a,i)
if __name__=='__main__':
    suite=unittest.TestSuite((unittest.defaultTestLoader.loadTestsFromModule(t),unittest.defaultTestLoader.loadTestsFromTestCase(CorrectionTests)))
    result=unittest.TextTestRunner(verbosity=2).run(suite);raise SystemExit(0 if result.wasSuccessful() else 1)
