import unittest
import prepare as p


class Tests(unittest.TestCase):
    def test_complete_matrix_and_only_two_source_changes(self):
        parent,source,m=p.prepared()
        self.assertEqual(len(source),1004)
        self.assertEqual({n for n in source if p.d.identity(source[n])!=parent['sources'][n]}, {'kernel.csl','layout.csl'})
        self.assertEqual(m['parameters'],parent['parameters'])
        self.assertEqual(m['initializer_manifest'],parent['initializer_manifest'])
        self.assertEqual(m['matrix_array_archive'],parent['matrix_array_archive'])
        self.assertEqual({k:v for k,v in m['abi'].items() if k!='profile_words'},parent['abi'])

    def test_truthful_math_profile_and_scope(self):
        parent,_,m=p.prepared()
        self.assertIn('forward naive',m['arithmetic'])
        self.assertNotIn('Neumaier',m['arithmetic'])
        self.assertEqual(m['exported_array_bytes']-parent['exported_array_bytes'],50)
        self.assertEqual(m['source_payload_floor_bytes']-parent['source_payload_floor_bytes'],56)
        self.assertEqual(m['abi']['profile_words'],dict(bytes=50,dtype='u2',extent=25))
        self.assertFalse(m['old_neumaier_output_hash_applicable'])
        self.assertFalse(m['instrumentation_overhead_measured'])
        self.assertFalse(m['observed_first_native_Hp_replayed'])
        self.assertFalse(m['fit_proven'])

    def test_output_overwrite_or_wrong_directory_forbidden(self):
        with self.assertRaises(ValueError):p.generate(p.HERE/'review-v1')


if __name__=='__main__':unittest.main(verbosity=2)
