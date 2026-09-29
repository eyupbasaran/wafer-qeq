"""Additive saved-only audit: exact ordered trace, authenticated bytes, final rehash."""
import argparse,hashlib,io,json,types
from pathlib import Path
import numpy as np
HERE=Path(__file__).resolve().parent
FREEZE='5ae183471427419604cd5923f5fbdb a5de4e1649311442bed08184fd426d8eb2'.replace(' ','')
def need(v,s):
 if not bool(v):raise ValueError(s)
def ident(raw):return dict(bytes=len(raw),sha256=hashlib.sha256(raw).hexdigest())
class Reader:
 def __init__(self):self.files={}
 def read(self,path,pin=None):
  path=Path(path).resolve();need(path.is_file() and not path.is_symlink() and path.stat().st_size<=4*1024**2,'Bounded regular saved file')
  before=path.stat();raw=path.read_bytes();after=path.stat();got=ident(raw)
  need((before.st_size,before.st_mtime_ns)==(after.st_size,after.st_mtime_ns),'Stable file read')
  need(pin is None or (got['sha256']==pin if isinstance(pin,str) else got==pin),'Explicit saved-file identity')
  key=str(path);need(key not in self.files or self.files[key]==got,'Repeated file identity');self.files[key]=got;return raw
 def finish(self):
  for path,pin in list(self.files.items()):self.read(path,pin)
def load(rd,name,sha):
 path=HERE/name;raw=rd.read(path,sha);m=types.ModuleType('qualified_'+name.replace('.','_'));m.__file__=str(path)
 exec(compile(raw,str(path),'exec'),m.__dict__);return m
def helpers(rd):
 freeze=json.loads(rd.read(HERE/'SOURCE_FREEZE.json',FREEZE))
 for name,sha in freeze['files_sha256'].items():rd.read(HERE/name,sha)
 return load(rd,'fixture.py',freeze['files_sha256']['fixture.py']),load(rd,'contract.py',freeze['files_sha256']['contract.py']),load(rd,'model.py',freeze['files_sha256']['model.py'])
def input_manifest(items):
 return dict(schema='row-product-fixed-synthetic-inputs-v1',case_order=[x['label'] for x in items],cases=[dict(label=x['label'],upload={n:dict(dtype=str(v.dtype),shape=list(v.shape),**ident(np.ascontiguousarray(v).tobytes())) for n,v in x['upload'].items()}) for x in items],expected_outputs_included=False)
def operation_grammar(items,c):
 expected=[dict(op='constructor'),dict(op='load'),dict(op='run')]
 for item in items:
  expected.extend(dict(op='h2d',name=n,words=len(v)) for n,v in item['upload'].items())
  expected.extend(dict(op='d2h',name=n,words=c.SHAPES[n]) for n in c.INPUTS)
  expected.extend([dict(op='launch_started'),dict(op='launch_completed')])
  expected.extend(dict(op='d2h',name=n,words=size) for n,size in c.SHAPES.items())
 expected.append(dict(op='stop'));return expected
def decode_npz(raw):
 with np.load(io.BytesIO(raw),allow_pickle=False) as z:return {n:z[n].copy() for n in z.files}
def audit(folder,session_sha,result_sha,input_manifest_path,input_manifest_sha):
 rd=Reader();rd.read(__file__);fixed,c,m=helpers(rd);items=fixed.build();wanted=m.fixture();folder=Path(folder).resolve()
 manifest=json.loads(rd.read(input_manifest_path,input_manifest_sha));need(manifest==input_manifest(items),'Exact frozen input identities/order')
 session=json.loads(rd.read(folder/'session.json',session_sha));result=json.loads(rd.read(folder/'result.json',result_sha))
 need(result==dict(status=c.STATUS,completed_cases=16,primary_error=None,stop_error=None,local_row_evaluations=32,full_H_applications=0,solver_runs=0,numerical_oracle_audit_pending=True,native_custody_proven=False,performance_qualified=False),'Exact readback-only result scope')
 need(session['primary_error'] is None and session['stop_error'] is None and session['completed_cases']==16,'Complete clean session')
 need(session['operations']==operation_grammar(items,c),'Exact ordered16-entry operation grammar')
 records=session['records'];need(len(records)==32,'Exact raw denominator');reports=[];names={'session.json','result.json'}
 for item,expected,pre,post in zip(items,wanted,records[::2],records[1::2]):
  need(item['label']==expected['label'],'Fixed oracle case order')
  for suffix,record in (('before',pre),('after',post)):
   name=item['label']+'-'+suffix+'.npz';names.add(name)
   need(set(record)=={'file','complete','bytes','sha256'} and record['file']==name and record['complete'] is True,'Exact ordered raw record')
   arrays=decode_npz(rd.read(folder/name,{k:record[k] for k in ('bytes','sha256')}))
   if suffix=='after':reports.append(m.validate(expected,arrays))
   else:
    need(set(arrays)==set(c.INPUTS),'Closed prelaunch arrays')
    for n,v in item['upload'].items():
     a=arrays[n];need(a.dtype==np.dtype('<u4') and a.shape==(c.SHAPES[n],) and np.array_equal(c.decoded(n,a),v),'Exact typed prelaunch input '+n)
 need({p.name for p in folder.iterdir()}==names and all((folder/n).is_file() and not (folder/n).is_symlink() for n in names),'Closed complete output directory')
 rd.finish()
 return dict(status='PASS_SAVED_ROW_PROBE_ORDERED_TRACE_WORDS_CLOCKS_V2',cases=reports,session_sha256=session_sha,result_sha256=result_sha,input_manifest_sha256=input_manifest_sha,source_freeze_sha256=FREEZE,authenticated_files=rd.files,native_custody_joined=False,production_operator_timing=False,full_H_applications=0,solver_runs=0)
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--folder',required=True,type=Path);p.add_argument('--session-sha256',required=True);p.add_argument('--result-sha256',required=True);p.add_argument('--input-manifest',required=True,type=Path);p.add_argument('--input-manifest-sha256',required=True);p.add_argument('--output',required=True,type=Path);a=p.parse_args()
 result=audit(a.folder,a.session_sha256,a.result_sha256,a.input_manifest,a.input_manifest_sha256)
 with a.output.open('x',encoding='utf8') as f:json.dump(result,f,indent=2,allow_nan=False)
