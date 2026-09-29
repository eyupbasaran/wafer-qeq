import unittest
import prepare as p
class Tests(unittest.TestCase):
    def test_exact_one_source_change(self):
        parent,source,m=p.prepared()
        self.assertEqual(len(source),1004)
        self.assertEqual({n for n,v in source.items() if p.d.identity(v)!=parent['sources'][n]},{'kernel.csl'})
        for n in ('parameters','abi','initializer_manifest','matrix_array_archive','timing_scope','exported_array_bytes'):
            self.assertEqual(m[n],parent[n],n)
        self.assertEqual(m['source_payload_floor_bytes']-parent['source_payload_floor_bytes'],256)
        self.assertEqual(m['product_chunk_words'],64);self.assertFalse(m['native_arithmetic_equivalence_proven'])
    def test_prospective_bytes_deterministic_not_materialized(self):
        _,_,a=p.prepared();_,_,b=p.prepared();self.assertEqual(p.manifest_bytes(a),p.manifest_bytes(b))
        self.assertFalse((p.HERE/'candidate-v1').exists())
    def test_wrong_or_existing_output_forbidden(self):
        with self.assertRaises(ValueError):p.generate(p.HERE/'review-v1')
if __name__=='__main__':unittest.main(verbosity=2)
