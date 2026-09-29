import ast,unittest
import prepare_outer as p
import finalize_outer as f

class Tests(unittest.TestCase):
    def test_actual_receipt_required(self):
        for x in (None,'','not-a-receipt'):
            with self.assertRaises(ValueError):p.compile_gate(x)

    def test_sources_in_memory_scoped_and_bounded(self):
        # Synthetic hash only exercises source construction; it creates no controls.
        out=p.sources('a'*64,40000,dict(driver_contract=p.driver_contract()))
        for n,raw in out.items():compile(raw,n,'exec')
        remote=out['remote_once.py'].decode();launch=out['launch_once.py'].decode();life=out['lifecycle.py'].decode()
        self.assertIn('d2h_calls=19',remote)
        tree=ast.parse(remote);bounds=ast.literal_eval(next(n.value for n in tree.body if isinstance(n,ast.Assign) and any(isinstance(x,ast.Name) and x.id=='BOUNDS' for x in n.targets)))
        self.assertEqual(bounds,p.BOUNDS)
        self.assertIn('runtime_seconds\']==2400',life)
        self.assertIn('time.time()+2640+180',life)
        self.assertIn('H_applications_max=1',life)
        self.assertNotIn('H_applications_max=400',life)
        self.assertIn('naive_hp_subphase_compile_v2',launch)
        self.assertIn('child.wait(timeout=2640)',launch)
        self.assertFalse(p.OUT.exists())

    def test_accuracy_failure_is_visible_not_solver_acceptance(self):
        self.assertEqual(f.classify(dict(all_3000_words_bitwise_equal=True,numerical_screen_pass=False)),
            'PASS_NATIVE_NAIVE_HP_PROFILE_DIAGNOSTIC')
        self.assertEqual(f.classify(dict(all_3000_words_bitwise_equal=False,numerical_screen_pass=True)),
            'FAIL_NATIVE_NAIVE_HP_ARITHMETIC_EQUIVALENCE')
        with self.assertRaises(ValueError):f.classify(dict(all_3000_words_bitwise_equal=1,numerical_screen_pass=True))

    def test_incomplete_ack_rejected(self):
        with self.assertRaises(ValueError):f.verify_ack({},'a'*64)

if __name__=='__main__':unittest.main(verbosity=2)
