import unittest
from unittest import mock
import prepare as p

class FreezeTests(unittest.TestCase):
    def test_actual_closed_packet_without_freeze(self):
        original=p.read
        def read(path):
            if p.Path(path).parent.name.startswith('prepare-tests-') and p.Path(path).name=='result.json':return b'{}'
            return original(path)
        with mock.patch.object(p,'read',read):result=p.packets()
        for abi,(r,files) in result.items():
            self.assertEqual(r['abi_version'],abi);self.assertEqual(r['source_file_count'],39)
            self.assertEqual(r['geometry']['n'],105);self.assertEqual(r['abi']['csr_values']['extent'],196)
            self.assertEqual(r['abi']['global_q']['extent'],105);self.assertFalse(r['fit_proven'])
            self.assertEqual(r['online_relative_residual'],5e-7)
            self.assertEqual(sum(n.startswith('source/matrix/') for n in files),35)
            self.assertEqual(r['sources']['kernel.csl'],p.identity(files['source/kernel.csl']))
        self.assertEqual(result[5][1]['initializer-manifest.json'],result[6][1]['initializer-manifest.json'])
        self.assertEqual(result[5][0]['source_matrix_sha256'],'fdefd849a2f73adbbdfc28be034c2e28eda330e95c5b6bffc54acf70f10742c0')
    def test_exact_input_identity_failure(self):
        with mock.patch.object(p,'DATA_SHA','0'*64):
            with self.assertRaises(ValueError):p.packets()
if __name__=='__main__':unittest.main()
