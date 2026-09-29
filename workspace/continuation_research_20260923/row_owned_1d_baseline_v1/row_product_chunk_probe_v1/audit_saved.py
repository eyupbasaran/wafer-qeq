"""Local-only full raw product/output audit; native custody is an outer obligation."""
import argparse,hashlib,json
from pathlib import Path
import numpy as np
import model
def audit(folder):
 folder=Path(folder);session=json.loads((folder/'session.json').read_bytes());result=json.loads((folder/'result.json').read_bytes())
 model.need(result['status']=='PASS_ROW_PRODUCT_PROBE_READBACK_ONLY' and result['completed_cases']==16 and session['primary_error'] is None and session['stop_error'] is None,'Complete clean single session')
 ops=session['operations'];counts={k:sum(x['op']==k for x in ops) for k in ('constructor','load','run','h2d','d2h','launch_started','launch_completed','stop')}
 model.need(counts==dict(constructor=1,load=1,run=1,h2d=64,d2h=208,launch_started=16,launch_completed=16,stop=1),'Exact operation census')
 expected=model.fixture();records=session['records'];model.need(len(records)==32,'All raw records');reports=[]
 for item,pre,post in zip(expected,records[::2],records[1::2]):
  for label,rec in (('before',pre),('after',post)):
   model.need(rec['file']==item['label']+'-'+label+'.npz' and rec['complete'] is True,'Fixed record order')
   raw=(folder/rec['file']).read_bytes();model.need(len(raw)==rec['bytes'] and hashlib.sha256(raw).hexdigest()==rec['sha256'],'Raw saved identity')
   with np.load(folder/rec['file'],allow_pickle=False) as z:arrays={n:z[n].copy() for n in z.files}
   if label=='after':reports.append(model.validate(item,arrays))
   else:
    model.need(set(arrays)==set(model.INPUTS),'Closed prelaunch inputs')
    for n,v in item['upload'].items():model.need(np.array_equal(arrays[n]&0xffff if n=='csr_columns' else arrays[n],v),'Every prelaunch input word')
 return dict(status='PASS_SAVED_ALL_ROW_PRODUCTS_OUTPUTS_AND_CLOCKS',cases=reports,native_custody_joined=False,production_operator_timing=False,full_H_applications=0,solver_runs=0)
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--folder',type=Path,required=True);p.add_argument('--output',type=Path,required=True);a=p.parse_args();r=audit(a.folder)
 with a.output.open('x',encoding='utf8') as f:json.dump(r,f,indent=2)
