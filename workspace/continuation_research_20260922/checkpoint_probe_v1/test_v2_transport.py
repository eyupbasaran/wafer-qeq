"""Offline repair-scope checks; no compiler, SSH, or guard execution."""
import unittest
import full_compile
import full_compile_v2

class TransportTests(unittest.TestCase):
    def setUp(self):
        self.parent=full_compile.artifacts()
        self.m=full_compile_v2.configure()
        self.files=self.m.artifacts()
    def test_change_set(self):
        self.assertEqual({n for n in self.files if self.files[n]!=self.parent[n]},
                         {'host_admission.py','transport.generated.py'})
    def test_all_helpers_parse_and_match_prepared_bytes(self):
        for name,raw in self.files.items():
            compile(raw,name,'exec')
            self.assertEqual((full_compile_v2.HERE/name).read_bytes(),raw)
    def test_no_old_remote_namespace_reuse(self):
        local=self.files['transport.generated.py'].decode()
        self.assertIn('qeq-checkpoint-probe-full-20260922-attempt2-compile-',local)
        self.assertNotIn('qeq-checkpoint-probe-full-20260922-compile-',local)
        self.assertIn("job='qeq-checkpoint-probe-full-attempt2-compile-'",local)
    def test_compiler_and_scientific_candidate_unchanged(self):
        self.assertEqual(self.files['remote_compile.py'],self.parent['remote_compile.py'])
        self.assertEqual(self.files['process_support.py'],self.parent['process_support.py'])
        self.assertEqual(self.files['inspect_elf.py'],self.parent['inspect_elf.py'])
        self.assertEqual(self.m.CANDIDATE_SHA,full_compile.CANDIDATE_SHA)
    def test_rest_of_admission_unchanged(self):
        old=self.parent['host_admission.py'].decode();new=self.files['host_admission.py'].decode()
        tail='def process_inventory('
        self.assertEqual(old[old.index(tail):],new[new.index(tail):])
        head='def verified_guard_probe('
        self.assertTrue(new.startswith(old[:old.index(head)]))
    def test_previous_custody_remains_valid(self):full_compile_v2.verify_prior()

if __name__=='__main__':unittest.main(verbosity=2)
