import ast,json,unittest
import numpy as np
from scipy import sparse
import prepare as p
import run as r
class Tests(unittest.TestCase):
 def test_fixed_all20_both_maps(self):
  self.assertEqual(p.FRAMES,tuple(range(997,1017)));self.assertEqual(p.NAMES,('geometric_rcb','current_random'))
  tree=ast.parse(p.read(p.HERE/'run.py'));calls=[]
  for n in ast.walk(tree):
   if isinstance(n,ast.Call):calls.append(n.func.attr if isinstance(n.func,ast.Attribute) else n.func.id if isinstance(n.func,ast.Name) else '')
  self.assertTrue(set(calls).isdisjoint({'mapping','geometric_rcb','reverse_cuthill_mckee','permutation','solve','splu','dot','Simulation'}))
 def fixture(self):
  a=sparse.eye(6,dtype='f4',format='lil');b=a.copy();a[0,3]=2;a[3,0]=2;b[0,4]=3;b[4,0]=3
  return a.tocsr(),b.tocsr()
 def test_union_covers_disappearing_and_appearing_edges(self):
  a,b=self.fixture();u=np.zeros((2,6),dtype=bool);ca=r.union_update(u,a);cb=r.union_update(u,b)
  self.assertTrue(u[0,3] and u[0,4]);cols=[np.flatnonzero(row).astype('<u2') for row in u]
  for h in (a,b):
   proof=r.compact_coverage(h,cols,max(ca,cb));self.assertTrue(proof['all_compact_addresses_covered']);self.assertGreater(proof['unused_union_compact_slots_total'],0)
  with self.assertRaises(ValueError):r.compact_coverage(b,[np.array([0,1,2,3],dtype='<u2'),cols[1]],4)
 def test_actual_cap_not_union_nnz(self):
  a,b=self.fixture();u=np.zeros((2,6),dtype=bool);cap=max(r.union_update(u,a),r.union_update(u,b))
  self.assertEqual(cap,4);self.assertEqual(int(u[0].sum()),5)
  with self.assertRaises(ValueError):r.compact_coverage(a,[np.flatnonzero(row).astype('<u2') for row in u],3)
 def test_signed_zero_bits_preserved_and_roundtrip(self):
  old=r.helpers();s=old.module('screen');a,b=self.fixture();a.data[0]=np.float32(-0.0);perm=np.array([1,2,0,4,5,3],dtype='i8')
  h,inv=s.permute(a,perm);u=r.demand(h,2);proof=r.compact_coverage(h,[np.flatnonzero(row).astype('<u2') for row in u],5)
  self.assertEqual(proof['coefficient_bits'],p.ident(h.data.tobytes()));self.assertTrue(proof['coefficient_and_term_order_unchanged'])
  self.assertFalse(np.array_equal(perm,inv))
 def test_reused_metadata_and_address_primitives(self):
  old=r.helpers();e=old.module('encoder');m=old.module('metadata')
  local=np.zeros((25,4),dtype='<u4');far=np.zeros((26,4),dtype='<u4');local[0,0]=5;local[1,0]=8;far[1,0]=12
  counts=np.zeros(25,dtype='i8');counts[:2]=[2,1];prefix=np.r_[0,np.cumsum(counts)].astype('<u2')
  q=e.encode(local,far,prefix,0);self.assertTrue(e.verify(q,local,far,prefix,0));self.assertEqual(e.memory(q,3)['metadata_native_u32_with_masks'],m.metadata(len(q['descriptors']))['metadata_bytes'])
if __name__=='__main__':
 print(json.dumps(dict(tested_sources={n:p.ident(p.read(p.HERE/n)) for n in p.FILES})),flush=True);unittest.main()
