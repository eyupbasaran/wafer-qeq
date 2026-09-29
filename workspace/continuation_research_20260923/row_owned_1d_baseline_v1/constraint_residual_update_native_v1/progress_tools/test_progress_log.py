"""All nine preserved parser tests plus ABI6 source-context checks; synthetic only."""
import hashlib,types,unittest
from pathlib import Path
import progress_log as p
PARENT=Path(__file__).resolve().parents[2]/'strict_full_progress_source_v1/test_progress_log.py'
PIN='08e4ae3d2cb78835961379967cb2b57914e40c6b2ecb8974dbe9a3bec77d531c'
raw=PARENT.read_bytes()
assert hashlib.sha256(raw).hexdigest()==PIN
text=raw.decode().replace('(1,5)','(1,6)').replace('QFP R 1 5','QFP R 1 6')
parent=types.ModuleType('inherited_ABI6_QFP_tests')
exec(compile(text,str(PARENT),'exec'),parent.__dict__)
InheritedTests=parent.Tests

class AdditionalTests(unittest.TestCase):
    def test_actual_candidate_and_schema(self):
        result=p.parse_bytes(b'@1 PE(39,24): QFP R 1 6\n')
        self.assertEqual(result['schema'],'constraint-residual-update-ABI6-QFP-log-evidence-v1')
        self.assertEqual(result['source_candidate_sha256'],'539cd442847af7a81a439e4cc7dd1bb19d7597b45deee3c2a81310fe1a7df351')
        self.assertTrue(result['source_binding_is_expected_schema_not_receipt_authentication'])
        self.assertFalse(result['native_execution_proven']);self.assertFalse(result['numerical_acceptance'])

    def test_old_ABI5_rejected(self):
        with self.assertRaises(p.EvidenceError):p.parse_bytes(b'@1 PE(39,24): QFP R 1 5\n')

    def test_no_source_instrumentation_changes_required(self):
        kernel=Path(__file__).resolve().parents[1]/'candidate-v1/source/kernel.csl'
        self.assertEqual(hashlib.sha256(kernel.read_bytes()).hexdigest(),'6d8036508c5001f593a7fe152d197cd304feade245b415334fa52510da32bfbf')
        self.assertIn('qfp_root(1, 6);',kernel.read_text())

if __name__=='__main__':unittest.main(verbosity=2)
