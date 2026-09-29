import copy,json,tempfile,unittest
from pathlib import Path
import numpy as np
import derive,model,fixture,driver,contract,audit_saved
class Tests(unittest.TestCase):
 def test_source_exact_helpers_and_synchronous_dsr(self):
  s=derive.sources();t=s['kernel'].decode();self.assertIn(s['exact_helper_bytes'].decode(),t)
  self.assertEqual(t.count('@fmuls(dst, src0, src1);'),1);self.assertNotIn('@fmac',t);self.assertNotIn('.async',t)
  self.assertIn('@set_dsd_length(chunk_values_dsd, count)',t);self.assertIn('stamp(2); run_vector',t)
  self.assertEqual(t.count('const PRODUCT_CHUNK: u16 = 64;'),1)
 def test_fixed_inputs_oracle_and_chunks(self):
  a=model.fixture();b=fixture.build();self.assertEqual(len(a),16)
  self.assertEqual([int(x['upload']['run_config'][1]) for x in a[::2]],[1,63,64,65,66,429,430,431])
  for x,y in zip(a,b):
   for n in model.INPUTS:np.testing.assert_array_equal(x['upload'][n],y['upload'][n])
   _,n,mode,_=map(int,x['upload']['run_config']);u=x['upload'];p,out,e=model.chunk_model(u['csr_values'][:n].view('f4'),u['csr_columns'][:n],u['global_q'].view('f4'),mode)
   np.testing.assert_array_equal(p,x['products'][:n]);self.assertEqual((out,e),(x['output'],0))
 def test_checked_overflow_subnormal_and_cancellation(self):
  for vals,q in [(np.array([3e38],dtype='f4'),np.array([2],dtype='f4')),(np.array([2**-126],dtype='f4'),np.array([.5],dtype='f4'))]:
   for mode in (0,1):
    x=model.oracle(vals,np.zeros(len(vals),dtype='u2'),q,mode);y=model.chunk_model(vals,np.zeros(len(vals),dtype='u2'),q,mode)
    np.testing.assert_array_equal(x[0],y[0]);self.assertEqual(x[1:],y[1:]);self.assertEqual(x[2],1)
  vals=np.array([2**24,1,-2**24],dtype='f4');cols=np.zeros(3,dtype='u2');q=np.ones(1,dtype='f4')
  self.assertNotEqual(model.oracle(vals,cols,q,0)[1],model.oracle(vals,cols,q,1)[1])
 def test_full_driver_mock_and_saved_audit(self):
  expected=model.fixture()
  class SDK:
   def __init__(self,*args,**kw):self.data={};self.i=0
   def load(self):pass
   def run(self):pass
   def stop(self):pass
   def get_id(self,n):return n
   def memcpy_h2d(self,n,a,*args,**kw):self.data[n]=a.copy()
   def memcpy_d2h(self,a,n,*args,**kw):a[:]=self.data[n]
   def launch(self,name,**kw):
    self.assert_name=name;x=expected[self.i];epoch,n,mode,_=map(int,x['upload']['run_config'])
    self.data.update(scalar_products=x['products'].copy(),vector_products=x['products'].copy(),output_bits=np.array([x['output']]*2,dtype='u4'),status=np.array([epoch,n,0,mode,epoch,n,n,0,0,1,1,0],dtype='u4'),time_words=np.array([10,0,0,20,0,0,21,0,0,31,0,0],dtype='u4'));self.i+=1
  class DT:MEMCPY_16BIT=16;MEMCPY_32BIT=32
  class ORDER:COL_MAJOR='col'
  with tempfile.TemporaryDirectory() as tmp:
   root=Path(tmp);(root/'out.json').write_text(json.dumps(dict(params=dict(max_terms='448',qsize='257'))))
   result=driver.run(root,root/'output',lambda:(SDK,DT,ORDER));self.assertEqual(result['status'],contract.STATUS)
   got=audit_saved.audit(root/'output');self.assertEqual(len(got['cases']),16)
 def test_tail_and_clock_fault_rejected(self):
  x=model.fixture()[0];e,n,m,_=map(int,x['upload']['run_config']);raw={**copy.deepcopy(x['upload']), 'scalar_products':x['products'].copy(),'vector_products':x['products'].copy(),'output_bits':np.array([x['output']]*2,dtype='u4'),'status':np.array([e,n,0,m,e,n,n,0,0,1,1,0],dtype='u4'),'time_words':np.array([1,0,0,2,0,0,3,0,0,4,0,0],dtype='u4')}
  model.validate(x,raw);raw['vector_products'][-1]=0
  with self.assertRaises(ValueError):model.validate(x,raw)
  raw['vector_products'][-1]=model.POISON;raw['time_words'][9]=3
  with self.assertRaises(ValueError):model.validate(x,raw)
if __name__=='__main__':unittest.main()
