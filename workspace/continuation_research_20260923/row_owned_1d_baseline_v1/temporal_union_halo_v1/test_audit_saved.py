import ast,copy,io,json,unittest
from pathlib import Path
import numpy as np
from scipy import sparse
import audit_saved as u

class Reader:
 def __init__(self,files):self.files=files
 def read(self,path,pin):
  raw=self.files[path];u.need(u.a.ident(raw)==pin,'Toy exact input pin');return raw

class Tests(unittest.TestCase):
 def test_closed_scope_no_producer_calls(self):
  self.assertEqual(u.FRAMES,tuple(range(997,1017)));self.assertEqual(u.NAMES,('geometric_rcb','current_random'))
  tree=ast.parse(Path(u.__file__).read_text());imports=[];calls=[]
  for n in ast.walk(tree):
   if isinstance(n,ast.Import):imports.extend(x.name for x in n.names)
   elif isinstance(n,ast.ImportFrom):imports.append(n.module)
   elif isinstance(n,ast.Call):calls.append(n.func.attr if isinstance(n.func,ast.Attribute) else n.func.id if isinstance(n.func,ast.Name) else '')
  self.assertTrue(set(imports).isdisjoint({'prepare','run','encoder','schedule','screen'}))
  self.assertTrue(set(calls).isdisjoint({'encode','Schedule','mapping','geometric_rcb','solve','dot','run','prospective'}))
  self.assertEqual(u.a.ident(u.PARENT.read_bytes())['sha256'],u.PARENT_SHA)

 def test_all20_required_no_reorder(self):
  rows=[dict(frame=f) for f in u.FRAMES];u.require_sequence(rows,'frame',u.FRAMES)
  for bad in (rows[:-1],rows[::-1],rows[:-1]+[rows[0]]):
   with self.assertRaises(ValueError):u.require_sequence(bad,'frame',u.FRAMES)

 def test_union_exact_not_merely_cover(self):
  a=np.array([[1,0,0],[0,1,0]],dtype=bool);b=np.array([[0,0,1],[1,0,0]],dtype=bool);union=a|b
  u.exact_union(union,union)
  for idx in ((0,0),(0,1)):
   bad=union.copy();bad[idx]=not bad[idx]
   with self.assertRaises(ValueError):u.exact_union(bad,union)

 def compact_fixture(self):
  h=sparse.csr_matrix(np.array([[2,0,1,0,0,0],[0,3,0,0,0,0],[1,0,4,0,0,0],[0,0,0,5,0,1],[0,0,0,0,6,0],[0,0,0,1,0,7]],dtype='f4'))
  h.data[1]=np.float32(-0.0);h.data[3]=np.float32(-0.0)
  union=np.zeros((2,6),dtype=bool);union[0,[0,1,2,4]]=True;union[1,[0,3,4,5]]=True
  slots=np.array([0,2,1,0,2,1,3,2,1,3],dtype='<u2')
  proof=dict(nnz=10,coefficient_bits=u.a.ident(h.data.tobytes()),row_pointer_bits=u.a.ident(h.indptr.tobytes()),global_columns=u.a.ident(h.indices.tobytes()),
   compact_columns=u.a.ident(slots.tobytes()),all_compact_addresses_covered=True,coefficient_and_term_order_unchanged=True,actual_max_three_row_nnz=5,
   unused_union_compact_slots_per_owner=[1,1],unused_union_compact_slots_total=2,unused_slots_are_not_an_extra_network_word_count=True)
  return h,union,proof

 def test_full_compact_proof_signedzero_and_cap(self):
  h,union,p=self.compact_fixture();u.compact_check(h,union,5,p)
  with self.assertRaises(ValueError):u.compact_check(h,union,4,p)
  bad=union.copy();bad[0,2]=False
  with self.assertRaises(ValueError):u.compact_check(h,bad,5,p)
  for key in ('coefficient_bits','compact_columns'):
   bad=copy.deepcopy(p);bad[key]['sha256']='0'*64
   with self.assertRaises(ValueError):u.compact_check(h,union,5,bad)
  bad=copy.deepcopy(p);bad['unused_union_compact_slots_total']=0
  with self.assertRaises(ValueError):u.compact_check(h,union,5,bad)

 def test_nonselfinverse_term_bits(self):
  h,_,_=self.compact_fixture();p=np.array([1,3,0,5,2,4],dtype='i8');inv=np.argsort(p).astype('i8');m=h[p,:][:,p].tocsr();m.sort_indices()
  ids={n:dict(dtype=str(getattr(m,n).dtype),shape=list(getattr(m,n).shape),sha256=u.a.ahash(getattr(m,n))) for n in ('data','indices','indptr')}
  u.a.csr_check(h,p,inv,ids)
  with self.assertRaises(ValueError):u.a.csr_check(h,p,p,ids)

 def test_live_program_helpers_maximal_empty_faults(self):
  want=[np.empty((0,2),dtype='i8') for _ in range(53)];want[1]=np.array([[1,4],[2,5],[8,6]],dtype='i8')
  d=np.array([[1,4,2],[8,6,1]],dtype='<u2');off=np.zeros(54,dtype='<u2');off[2:]=2;u.a.program_check(d,off,want)
  bad=d.copy();bad[0,1]+=1
  with self.assertRaises(ValueError):u.a.program_check(bad,off,want)
  split=np.array([[1,4,1],[2,5,1],[8,6,1]],dtype='<u2');off[2:]=3
  with self.assertRaises(ValueError):u.a.program_check(split,off,want)

 def test_synthetic_source_window_and_cast(self):
  files={};n=3000
  def add(name,raw):files[name]=raw;return dict(path=name,**u.a.ident(raw))
  def csrraw(h):
   b=io.BytesIO();sparse.save_npz(b,h);return b.getvalue()
  h64=sparse.eye(n,format='csr',dtype='f8')*1.0000000001;h32=h64.astype('f4')
  p32=add('h32',csrraw(h32));p64=add('h64',csrraw(h64));b=io.BytesIO()
  np.savez(b,atom_ids=np.arange(1,n+1),atom_types=np.ones(n,dtype='i4'),periodic=np.ones(3,dtype='i4'),raw_atom_values=np.zeros((n,6)),cell=np.eye(3),box_origin=np.zeros(3))
  pg=add('geometry',b.getvalue());outputs={'source_hessian_csr.npz':u.a.ident(files['h64']),'source_vectors.npz':u.a.ident(files['geometry'])}
  val=dict(status='PASS_SOURCE_FRAME',timestep=1004,failed_gates=[],gates={'toy':True},outputs=outputs);pv=add('validation',json.dumps(val).encode())
  rep=dict(status='PASS_REPRESENTED_H32_REFERENCE',timestep=1004,failed_gates=[],source_validation_sha256=pv['sha256'],source_outputs=outputs,geometry={'nnz':n},outputs={'solver-only/h32_csr.npz':u.a.ident(files['h32'])})
  pr=add('represented',json.dumps(rep).encode());f=dict(frame=1004,nnz=n,H32=p32,H64=p64,geometry=pg,validation=pv,represented=pr)
  rw={'frames':[dict(step=1004,result_sha256=pr['sha256'])]};sw={'frames':[dict(timestep=1004,validation_sha256=pv['sha256'])]}
  got,_=u.source_frame(Reader(files),f,rw,sw);self.assertEqual(got.nnz,n)
  bad=copy.deepcopy(sw);bad['frames'][0]['validation_sha256']='0'*64
  with self.assertRaises(ValueError):u.source_frame(Reader(files),f,rw,bad)
  h32.data[0]=np.float32(2);bad32=add('bad32',csrraw(h32));fb=dict(f,H32=bad32)
  with self.assertRaises(ValueError):u.source_frame(Reader(files),fb,rw,sw)

 def test_uniform_proxy_all_owners(self):
  q={'proxy':np.array([40000,41000],dtype='i8')};counts=[1,200];old=q['proxy']+4096
  per=old+np.array([u.a.meta(n)['delta_aligned4_from_old968'] for n in counts]);uniform=old+u.a.meta(200)['delta_aligned4_from_old968']
  s=dict(rhs=1,per_owner_sized_max=int(per.max()),per_owner_sized_above48128=int((per>48128).sum()),mapping_uniform_max=int(uniform.max()),mapping_uniform_above48128=int((uniform>48128).sum()),per_owner_uniform_proxy=uniform.tolist(),compiled_fit=False,RHS1_proxy_is_not_MAX_RHS2_fit=True)
  u.a.proxy_check(s,q,counts,1);s['per_owner_uniform_proxy'][0]-=1
  with self.assertRaises(ValueError):u.a.proxy_check(s,q,counts,1)

if __name__=='__main__':
 print(json.dumps(dict(tested_sources={n:u.a.ident((u.HERE/n).read_bytes()) for n in u.FILES})),flush=True)
 unittest.main()
