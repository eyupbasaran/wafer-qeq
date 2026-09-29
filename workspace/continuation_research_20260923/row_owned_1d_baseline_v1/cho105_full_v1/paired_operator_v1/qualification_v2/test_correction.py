"""Source-bound terminal-state regression plus the preserved synthetic core suite."""
import copy,unittest
import numpy as np
import derive_core as d
import contract as c
import test_component as t
class CorrectionTests(unittest.TestCase):
    def test_generated_core_exact_and_parent_unchanged(self):
        made,old,idle=d.outputs();self.assertEqual(idle,5)
        for name,data in made.items():self.assertEqual((d.HERE/name).read_bytes(),data)
        for name in d.FILES:self.assertEqual(d.identity((d.PARENT/name).read_bytes()),old['files'][name])
        self.assertEqual([n for n in d.FILES if made[n]!=(d.PARENT/n).read_bytes()],['contract.py','test_component.py'])
    def test_actual_kernel_terminal_phase_and_zero_rejected(self):
        kernel=d.pinned(d.KERNEL,d.KERNEL_SHA).decode();actual=d.idle_from_source(kernel)
        self.assertEqual(c.H_TERMINAL_PHASE,actual);a=t.toy();cap=t.capture(a)
        for i in range(8):
            cap['h%d_status'%(i+1)][:,:,3]=actual;c.check_h(cap,a,i)
            bad={k:v.copy() for k,v in cap.items()};bad['h%d_status'%(i+1)][:,:,3]=0
            with self.assertRaises(ValueError):c.check_h(bad,a,i)
    def test_source_guard_mutation_rejected(self):
        text=d.pinned(d.KERNEL,d.KERNEL_SHA).decode()
        with self.assertRaises(ValueError):d.idle_from_source(text.replace('phase = IDLE; status[3] = phase;','phase = IDLE; status[3] = 0;'))
    def test_reuses_exact_fixture_without_regeneration(self):
        raw=d.pinned(d.PARENT/'fixture-v1/manifest.json',d.FIXTURE_SHA);m=c.closed_json(raw)
        a,loaded=c.load_fixture(d.PARENT/'fixture-v1',d.FIXTURE_SHA)
        self.assertEqual(m,loaded);self.assertEqual(a['run_config'].shape,(8,5,7,3));self.assertFalse((d.HERE/'fixture-v1').exists())
if __name__=='__main__':
    suite=unittest.TestSuite((unittest.defaultTestLoader.loadTestsFromModule(t),unittest.defaultTestLoader.loadTestsFromTestCase(CorrectionTests)))
    result=unittest.TextTestRunner(verbosity=2).run(suite);raise SystemExit(0 if result.wasSuccessful() else 1)
