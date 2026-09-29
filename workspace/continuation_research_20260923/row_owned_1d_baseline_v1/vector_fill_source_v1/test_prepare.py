import copy,json,unittest
from unittest import mock
import prepare as p
class Tests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):cls.pm,cls.sources,cls.manifest=p.prepared()
    def test_frozen_arithmetic_ABI_timing_and_matrix(self):
        for key in ('parameters','geometry','abi','profile_abi','timing_scope','arithmetic','source_payload_floor_bytes','exported_array_bytes','initializer_manifest','matrix_array_archive','source_matrix_sha256','permutation_sha256'):
            self.assertEqual(self.pm[key],self.manifest[key],key)
        self.assertEqual(len(self.sources),1004);self.assertEqual(self.manifest['changed_source_files'],['kernel.csl'])
        self.assertEqual(self.manifest['whole_operation_decision_threshold'],.20)
        self.assertTrue(self.manifest['original_initializer_source_hashes_not_reinterpreted'])
    def test_complete_parent_recovered(self):
        old,new=p.d.derive();self.assertEqual(self.sources,new)
        restored=p.d.one(p.d.one(new['kernel.csl'],p.d.NEW,p.d.OLD),p.d.ADDED,b'');self.assertEqual(restored,old['kernel.csl'])
    def test_bad_review_and_actual_parent_gate(self):
        ordinary=p.d.authenticated
        def altered(path,sha):
            raw=ordinary(path,sha)
            if path==p.HERE/'review-v1/manifest.json':
                value=json.loads(raw);value['source_files']['kernel.csl']['bytes']+=1;return json.dumps(value).encode()
            return raw
        with mock.patch.object(p.d,'authenticated',side_effect=altered):
            with self.assertRaisesRegex(ValueError,'Reviewed complete'):p.prepared()
    def test_output_no_clobber_before_reads(self):
        with self.assertRaisesRegex(ValueError,'Exclusive fixed candidate'):p.generate(p.HERE/'review-v1')
        self.assertFalse((p.HERE/'candidate-v1').exists())
if __name__=='__main__':unittest.main(verbosity=2)
