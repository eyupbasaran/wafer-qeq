import unittest
from unittest import mock
import prepare as p
class Tests(unittest.TestCase):
 def test_complete_exact_source(self):
  meta,sources,carried,preview=p.collect()
  self.assertEqual(len(sources),39);self.assertEqual(len(carried),4)
  self.assertEqual(p.identity(sources['kernel.csl'])['sha256'],p.V['kernel'])
  self.assertEqual(sum(p.identity(b)!=meta['sources'][n] for n,b in sources.items()),1)
  self.assertEqual(sources['layout.csl'],(p.d.PARENT/'source/layout.csl').read_bytes())
  self.assertEqual(set(meta['abi']),set(preview['abi']))
 def test_exact_data_and_parent_provenance(self):
  meta,sources,carried,preview=p.collect()
  self.assertEqual({n:p.identity(v) for n,v in carried.items()},meta['carried_parent_files'])
  self.assertEqual(meta['final_online_eta'],5e-7)
  self.assertEqual(meta['max_H_traversals'],825)
  self.assertEqual(meta['abi_version'],8)
  self.assertEqual(meta['entrypoints'],['start'])
 def test_wrong_preview_rejected(self):
  with mock.patch.dict(p.V,{'preview':'0'*64}):
   with self.assertRaises(ValueError):p.collect()
 def test_reversible_variant_and_no_mixed_change(self):
  meta,sources,carried,preview=p.collect();raw=sources['kernel.csl']
  if p.V['outlined']:
   self.assertNotIn(b'aux_centered_chi',raw)
   self.assertEqual(raw.replace(p.d.AFTER,p.d.BEFORE),(p.d.PARENT/'source/kernel.csl').read_bytes())
  else:
   self.assertNotIn(b'noinline fn aux_launch_h',raw)
   self.assertEqual(p.d.reverse(raw),(p.d.PARENT/'source/kernel.csl').read_bytes())
if __name__=='__main__':unittest.main()
