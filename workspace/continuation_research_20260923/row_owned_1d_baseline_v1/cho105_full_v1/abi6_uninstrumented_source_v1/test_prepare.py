import unittest
from unittest import mock
import prepare as p
class Tests(unittest.TestCase):
 def test_complete_candidate_source_inputs(self):
  meta,sources,carried,preview=p.collect()
  self.assertEqual(len(sources),39);self.assertEqual(len(carried),4)
  self.assertEqual(sum(p.d.ident(v)!=meta['sources'][n] for n,v in sources.items()),1)
  self.assertEqual(p.d.ident(sources['kernel.csl'])['sha256'],p.KERNEL_SHA)
  self.assertNotIn(b'qfp_',sources['kernel.csl']);self.assertNotIn(b'<simprint>',sources['kernel.csl'])
 def test_same_policy_ABI_and_clock(self):
  meta,sources,carried,preview=p.collect()
  self.assertEqual(meta['abi_version'],6);self.assertEqual(len(meta['abi']),19)
  self.assertEqual(meta['maximum_H_calls'],400);self.assertEqual(meta['online_relative_residual'],5e-7)
  self.assertEqual(sources['kernel.csl'].count(b'timestamp.enable_tsc();'),1)
  self.assertEqual(preview['removed_calls'],12)
 def test_wrong_preview_rejected(self):
  with mock.patch.object(p,'PREVIEW_SHA','0'*64):
   with self.assertRaises(ValueError):p.collect()
 def test_carried_identity_order_and_matrix(self):
  meta,sources,carried,preview=p.collect()
  self.assertEqual(p.d.ident(carried['matrix-arrays.npz']),meta['matrix_array_archive'])
  self.assertEqual(p.d.ident(carried['permutation.npz'])['sha256'],meta['permutation_sha256'])
  self.assertEqual(p.d.ident(carried['h32_csr.npz'])['sha256'],meta['source_matrix_sha256'])
if __name__=='__main__':unittest.main()
