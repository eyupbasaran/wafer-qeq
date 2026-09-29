import unittest
import derive
class Tests(unittest.TestCase):
    def test_exact_outputs_and_abi6(self):
        import contract,driver,audit
        for n,raw in derive.outputs().items():self.assertEqual((derive.HERE/n).read_bytes(),raw)
        self.assertEqual(contract.CANDIDATE_SHA,derive.CANDIDATE_SHA)
        self.assertEqual(contract.AUDITOR_SHA,derive.AUDIT_SHA)
        self.assertEqual(len(contract.PLAN),27);self.assertEqual(contract.H2D_WIRE_BYTES,24000)
        self.assertEqual(contract.D2H_WIRE_BYTES,968000)
        self.assertEqual(driver.COMPILE_STATUS,'PASS_COMPILED_ROW_OWNED1D_CONSTRAINT_RESIDUAL_UPDATE_ABI6_SOLVER')
        self.assertIn('23:6',(derive.HERE/'audit.py').read_text())
    def test_unearned_native_flags_absent(self):
        import prepare_outer as p
        self.assertFalse(p.OUT.exists());self.assertFalse((derive.HERE/'fixture-v1').exists())
        self.assertEqual(p.driver_contract()['pilot_abi'],6)
        self.assertEqual(p.driver_contract()['status'],'PASS_ABI6_TERMINAL_READBACK_ONLY')
if __name__=='__main__':unittest.main(verbosity=2)
