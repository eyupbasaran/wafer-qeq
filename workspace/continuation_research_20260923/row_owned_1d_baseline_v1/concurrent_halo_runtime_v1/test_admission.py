"""Read-only actual saved compile admission; no SDK or source arithmetic."""
import unittest
from pathlib import Path
import compile_admission as a
import driver as d
BASE=Path(__file__).resolve().parent.parent
ROOT=BASE/'concurrent_halo_compile_v2/attempt-v1/retrieved'
CANDIDATE=BASE/'concurrent_halo_native_v2/review-v1/manifest.json'
ACK=BASE/'concurrent_halo_compile_v2/acknowledgement-v1/result.json'
class Tests(unittest.TestCase):
    def test_actual_closed_failure_with_separate_allbytes_proof(self):
        proof=d.preflight(ROOT/'build',CANDIDATE,ROOT/'retrieval-manifest.json',a.RECEIPT_SHA,ACK,a.ACK_SHA)
        self.assertTrue(proof['exact_compiled_inventory']);self.assertTrue(proof['compile_ACK_verified']);self.assertEqual(proof['initializer_objects'],72)
        self.assertEqual(proof['initializer_correction']['original_status'],'FAIL_INITIALIZERS')
        self.assertEqual(proof['initializer_correction']['original_returncode'],2);self.assertFalse(proof['native_execution_proven'])
    def test_no_general_failure_bypass(self):
        for receipt,ack in [(a.RECEIPT_SHA,'0'*64),('0'*64,a.ACK_SHA)]:
            with self.assertRaisesRegex(ValueError,'Only exact'):a.verify(ROOT,ROOT/'build',receipt,ack)
if __name__=='__main__':unittest.main()
