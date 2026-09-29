"""Pure-source delta tests; no SDK, remote calls, or actual runtime preparation."""
import unittest
import derive
class Tests(unittest.TestCase):
    def test_generated_source_exact_and_science_unchanged(self):
        for name,raw in derive.outputs().items():self.assertEqual((derive.HERE/name).read_bytes(),raw)
        for name in ('check_session.py','finalize.py','prepare_fixture.py'):
            self.assertEqual((derive.HERE/name).read_bytes(),(derive.PARENT/name).read_bytes())
    def test_strict_source_pins_and_readback_schedule(self):
        import contract,driver,audit
        self.assertEqual(contract.CANDIDATE_SHA,derive.CANDIDATE_SHA)
        self.assertEqual(audit.SOURCE_PINS['kernel.csl'],derive.KERNEL_SHA)
        self.assertEqual(contract.AUDITOR_SHA,derive.identity((derive.HERE/'audit.py').read_bytes())['sha256'])
        self.assertEqual(len(contract.PLAN),27);self.assertEqual(contract.D2H_WIRE_BYTES,968000)
        self.assertEqual(contract.H2D_WIRE_BYTES,24000)
        self.assertEqual(driver.COMPILE_STATUS,'PASS_COMPILED_ROW_OWNED1D_STRICT_FULL_PROGRESS_P2_SOLVER')
if __name__=='__main__':unittest.main(verbosity=2)
