import json,tempfile,unittest
from pathlib import Path
from unittest.mock import patch
import numpy as np
import audit_saved_v2 as a
import fixture,contract,model,driver
class SDK:
 def __init__(self,*args,**kw):self.data={};self.i=0;self.expected=model.fixture()
 def load(self):pass
 def run(self):pass
 def stop(self):pass
 def get_id(self,n):return n
 def memcpy_h2d(self,n,v,*args,**kw):self.data[n]=v.copy()
 def memcpy_d2h(self,v,n,*args,**kw):v[:]=self.data[n]
 def launch(self,name,**kw):
  if name!='start':raise ValueError('Wrong entrypoint')
  x=self.expected[self.i];epoch,n,mode,_=map(int,x['upload']['run_config'])
  self.data.update(scalar_products=x['products'].copy(),vector_products=x['products'].copy(),output_bits=np.array([x['output']]*2,dtype='u4'),status=np.array([epoch,n,0,mode,epoch,n,n,0,0,1,1,0],dtype='u4'),time_words=np.array([10,0,0,20,0,0,21,0,0,31,0,0],dtype='u4'));self.i+=1
class DT:MEMCPY_16BIT=16;MEMCPY_32BIT=32
class Order:COL_MAJOR='column'
class Tests(unittest.TestCase):
 def setup_case(self,root):
  (root/'out.json').write_text(json.dumps(dict(params=dict(max_terms='448',qsize='257'))))
  out=root/'output';self.assertEqual(driver.run(root,out,lambda:(SDK,DT,Order))['status'],contract.STATUS)
  p=root/'input-manifest.json';p.write_text(json.dumps(a.input_manifest(fixture.build())))
  return out,p
 def call(self,out,p):return a.audit(out,a.ident((out/'session.json').read_bytes())['sha256'],a.ident((out/'result.json').read_bytes())['sha256'],p,a.ident(p.read_bytes())['sha256'])
 def test_complete_driver_boundary_and_exact_order(self):
  with tempfile.TemporaryDirectory() as tmp:
   out,p=self.setup_case(Path(tmp));got=self.call(out,p);self.assertEqual(len(got['cases']),16)
   s=json.loads((out/'session.json').read_bytes());s['operations'][3],s['operations'][4]=s['operations'][4],s['operations'][3];(out/'session.json').write_text(json.dumps(s))
   with self.assertRaisesRegex(ValueError,'ordered'):self.call(out,p)
 def test_hashed_bytes_only_and_final_rehash(self):
  with tempfile.TemporaryDirectory() as tmp:
   out,p=self.setup_case(Path(tmp));original=a.decode_npz;changed=False
   def mutate_after_read(raw):
    nonlocal changed
    result=original(raw)
    if not changed:
     path=out/'n1-mode0-before.npz';path.write_bytes(path.read_bytes()+b'changed');changed=True
    return result
   with patch.object(a,'decode_npz',side_effect=mutate_after_read):
    with self.assertRaisesRegex(ValueError,'identity'):self.call(out,p)
 def test_manifest_and_explicit_hash_mismatch(self):
  with tempfile.TemporaryDirectory() as tmp:
   out,p=self.setup_case(Path(tmp))
   with self.assertRaisesRegex(ValueError,'identity'):a.audit(out,'0'*64,a.ident((out/'result.json').read_bytes())['sha256'],p,a.ident(p.read_bytes())['sha256'])
   v=json.loads(p.read_bytes());v['case_order'].reverse();p.write_text(json.dumps(v))
   with self.assertRaisesRegex(ValueError,'input identities'):self.call(out,p)
if __name__=='__main__':unittest.main()
