import ast,copy,json,unittest
from pathlib import Path
import numpy as np
from scipy import sparse
import audit_saved as a
class Tests(unittest.TestCase):
 def test_no_production_import_or_encoder(self):
  tree=ast.parse(Path(a.__file__).read_text());imports=[];calls=[]
  for n in ast.walk(tree):
   if isinstance(n,ast.Import):imports.extend(x.name for x in n.names)
   elif isinstance(n,ast.ImportFrom):imports.append(n.module)
   elif isinstance(n,ast.Call):calls.append(n.func.attr if isinstance(n.func,ast.Attribute) else n.func.id if isinstance(n.func,ast.Name) else '')
  self.assertTrue(set(imports).isdisjoint({'prepare','run','encoder','schedule','screen'}))
  self.assertTrue(set(calls).isdisjoint({'encode','Schedule','mapping','geometric_rcb','reverse_cuthill_mckee','solve','dot','Simulation'}))
 def test_program_empty_and_exact_group(self):
  wanted=[np.empty((0,2),dtype='i8') for _ in range(53)];wanted[3]=np.array([[1,4],[2,5],[8,6]],dtype='i8')
  p=np.array([[1,4,2],[8,6,1]],dtype='<u2');off=np.zeros(54,dtype='<u2');off[4:]=2
  a.program_check(p,off,wanted)
  bad=p.copy();bad[0,1]+=1
  with self.assertRaises(ValueError):a.program_check(bad,off,wanted)
 def test_nonmaximal_or_overflow_rejected(self):
  w=[np.empty((0,2),dtype='i8') for _ in range(53)];w[0]=np.array([[1,4],[2,5]])
  off=np.full(54,2,dtype='<u2');off[0]=0
  with self.assertRaises(ValueError):a.program_check(np.array([[1,4,1],[2,5,1]],dtype='<u2'),off,w)
  off[1:]=1
  with self.assertRaises(ValueError):a.program_check(np.array([[65535,4,2]],dtype='<u2'),off,w)
  with self.assertRaises(ValueError):a.program_check(np.array([[1,4,0]],dtype='<u2'),off,w)
 def test_group_positions_not_dense_ids(self):
  local=np.zeros((25,120),dtype=bool);far=np.zeros((26,120),dtype=bool)
  local[0,[1,3]]=True;local[2,[2,7]]=True;far[2,[4,7]]=True;far[25,[5]]=True
  prefix=np.r_[0,np.cumsum(local.sum(axis=1))];got=a.groups(local,far,prefix,0)
  np.testing.assert_array_equal(got[0],[[1,0],[3,1]])
  np.testing.assert_array_equal(got[5],[[0,2],[2,3]])
  np.testing.assert_array_equal(got[30],[[1,0],[2,1]])
  np.testing.assert_array_equal(got[2],[[5,0]])
  self.assertEqual(got[3].shape,(0,2))
 def test_union_direction_and_count_fault(self):
  local=np.zeros((4,2,3),dtype=bool)
  local[0,0,0]=True;local[0,1,2]=True;local[2,0,1]=True
  far=np.zeros((4,3,3),dtype=bool);rx=np.zeros((4,1),dtype='u2');tx=np.zeros((4,3),dtype='u2')
  far[0,0,1]=True;tx[0,0]=1;rx[0,0]=1
  far[2,1,2]=True;tx[2,1]=1;rx[2,0]=1
  # own-source north direction at bottom owner includes top owner's source1 demand.
  far[2,2,2]=True;tx[2,2]=1
  # far[2,1] is south-of-bottom (empty), unlike the separate north initial stream.
  far[2,1]=False;tx[2,1]=0
  a.union_check(local,far,rx,tx,width=2)
  rx[0,0]=0
  with self.assertRaises(ValueError):a.union_check(local,far,rx,tx,width=2)
 def test_nonselfinverse_signed_zero_csr(self):
  h=sparse.csr_matrix(np.array([[4,1,2],[1,5,3],[2,3,6]],dtype='f4'));h.data[1]=np.float32(-0.0);h.data[3]=np.float32(-0.0)
  p=np.array([1,2,0],dtype='i8');inv=np.argsort(p).astype('i8');m=h[p,:][:,p].tocsr();m.sort_indices()
  ids={n:dict(dtype=str(getattr(m,n).dtype),shape=list(getattr(m,n).shape),sha256=a.ahash(getattr(m,n))) for n in ('data','indices','indptr')}
  a.csr_check(h,p,inv,ids)
  with self.assertRaises(ValueError):a.csr_check(h,p,p,ids)
  bad=copy.deepcopy(ids);bad['data']['sha256']='0'*64
  with self.assertRaises(ValueError):a.csr_check(h,p,inv,bad)
 def test_padded_initializer_and_column_fault(self):
  h=sparse.csr_matrix(np.array([[2,0,1],[0,3,0],[1,0,4]],dtype='f4'));cap=8;d=np.ones((1,3),dtype=bool)
  v=np.zeros(cap,dtype='<f4');v[:h.nnz]=h.data;col=np.zeros(cap,dtype='<u2');col[:h.nnz]=h.indices;ptr=h.indptr.astype('<u4')
  g=dict(owner=0,nnz=h.nnz,csr_values=a.ahash(v),csr_columns=a.ahash(col),csr_rowptr=a.ahash(ptr));c=dict(g,compact_slots=3)
  a.initializers(h,cap,d,[g],[c]);bad=copy.deepcopy(c);bad['csr_columns']='f'*64
  with self.assertRaises(ValueError):a.initializers(h,cap,d,[g],[bad])
 def test_uniform_proxy_uses_max_and_all_owners(self):
  q=dict(proxy=np.array([40000,41000],dtype='i8'));counts=[1,200];old=q['proxy']+4096
  per=old+np.array([a.meta(x)['delta_aligned4_from_old968'] for x in counts]);u=old+a.meta(200)['delta_aligned4_from_old968']
  saved=dict(rhs=1,per_owner_sized_max=int(per.max()),per_owner_sized_above48128=int((per>48128).sum()),mapping_uniform_max=int(u.max()),mapping_uniform_above48128=int((u>48128).sum()),per_owner_uniform_proxy=u.tolist(),compiled_fit=False,RHS1_proxy_is_not_MAX_RHS2_fit=True)
  a.proxy_check(saved,q,counts,1);saved['per_owner_uniform_proxy'][0]-=1
  with self.assertRaises(ValueError):a.proxy_check(saved,q,counts,1)
if __name__=='__main__':
 print(json.dumps(dict(tested_sources={n:a.ident((a.HERE/n).read_bytes()) for n in a.FILES})),flush=True)
 unittest.main()
