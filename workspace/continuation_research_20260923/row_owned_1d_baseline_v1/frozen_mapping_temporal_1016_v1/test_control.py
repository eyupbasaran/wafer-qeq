import ast,copy,json,unittest
import numpy as np
from scipy import sparse
import prepare as p
import run as r
class Tests(unittest.TestCase):
 def test_fixed_selection_no_remap_or_solver_call(self):
  self.assertEqual(p.NAMES,('geometric_rcb','current_random'))
  tree=ast.parse(p.read(p.HERE/'run.py'));calls=[]
  for node in ast.walk(tree):
   if isinstance(node,ast.Call):calls.append(node.func.attr if isinstance(node.func,ast.Attribute) else node.func.id if isinstance(node.func,ast.Name) else '')
  self.assertTrue(set(calls).isdisjoint({'geometric_rcb','mapping','reverse_cuthill_mckee','permutation','solve','splu','dot','Simulation'}))
 def test_nonselfinverse_csr_signed_zero_roundtrip(self):
  s=r.module('screen');h=sparse.csr_matrix(np.array([[3,1,2],[1,4,0],[2,0,5]],dtype='f4'))
  h.data[1]=np.float32(-0.0);h.data[3]=np.float32(-0.0)
  perm=np.array([1,2,0],dtype='i8');mapped,inv=s.permute(h,perm)
  self.assertFalse(np.array_equal(perm,inv));back=mapped[inv,:][:,inv].tocsr();back.sort_indices()
  np.testing.assert_array_equal(h.data.view('u4'),back.data.view('u4'))
 def test_source_cast_fault(self):
  h64=sparse.csr_matrix(np.array([[2.00000001,1],[1,3]],dtype='f8'));h=h64.astype('f4');r.represented(h,h64)
  q=h.copy();q.data[0]=np.nextafter(q.data[0],np.float32(9))
  with self.assertRaises(ValueError):r.represented(q,h64)
 def test_mapping_identity_rejects_inverse_fault(self):
  a=np.array([1,2,0],dtype='i8');inv=np.argsort(a).astype('i8');z=dict(permutation_new_to_old=a,permutation_old_to_new=inv)
  row=dict(array_identities={n:dict(dtype=str(v.dtype),shape=list(v.shape),sha256=p.ident(v.tobytes())['sha256']) for n,v in z.items()})
  r.frozen_mapping(z,row);z['permutation_old_to_new']=a
  with self.assertRaises(ValueError):r.frozen_mapping(z,row)
 def test_small_nonempty_descriptor_and_empty_groups(self):
  e=r.module('encoder');local=np.zeros((25,4),dtype='<u4');far=np.zeros((26,4),dtype='<u4');local[0,0]=0b1011;local[2,0]=0b1100;far[2,0]=0b100
  counts=np.zeros(25,dtype='i8');counts[0]=3;counts[2]=2;prefix=np.r_[0,np.cumsum(counts)].astype('<u2')
  program=e.encode(local,far,prefix,0);self.assertTrue(e.verify(program,local,far,prefix,0));self.assertEqual(program['offsets'].shape,(54,))
  damaged=copy.deepcopy(program);damaged['descriptors'][0,2]+=1
  with self.assertRaises(ValueError):e.verify(damaged,local,far,prefix,0)
 def test_uniform_metadata_not_selected_owner_capacity(self):
  m=r.module('metadata');rows=[dict(descriptors=d,**{k:v for k,v in m.metadata(d).items() if k!='descriptors'}) for d in (1,100)]
  c=dict(rhs=1,per_PE=[dict(static_proxy_plus4096=47000),dict(static_proxy_plus4096=47000)])
  got=r.adjusted_proxy(c,rows,m.metadata);self.assertEqual(got['mapping_uniform_max'],47000+m.metadata(100)['delta_aligned4_from_old968'])
  self.assertFalse(got['compiled_fit']);self.assertTrue(got['RHS1_proxy_is_not_MAX_RHS2_fit'])
if __name__=='__main__':
 print(json.dumps(dict(tested_sources={n:p.ident(p.read(p.HERE/n)) for n in p.FILES})),flush=True)
 unittest.main()
