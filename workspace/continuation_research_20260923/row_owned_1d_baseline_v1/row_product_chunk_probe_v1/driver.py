"""Deferred one-session input-only driver; no compile/custody admission implied."""
import argparse,json,sys
from pathlib import Path
import numpy as np
import contract as c
import fixture
def run(build,output,sdk_loader=None):
 output=Path(output);c.need(not output.exists(),'Exclusive output');output.mkdir()
 items=fixture.build();runner=None;records=[];ops=[];complete=0;primary=stop=None
 def upload(name,value):
  runner.memcpy_h2d(runner.get_id(name),np.ascontiguousarray(value,dtype='<u4'),0,0,1,1,len(value),streaming=False,data_type=DT.MEMCPY_16BIT if name=='csr_columns' else DT.MEMCPY_32BIT,order=ORDER.COL_MAJOR,nonblock=False)
  ops.append(dict(op='h2d',name=name,words=len(value)))
 def capture(label,names):
  out={}
  try:
   for name in names:
    a=np.full(c.SHAPES[name],0xa5a5a5a5,dtype='<u4');runner.memcpy_d2h(a,runner.get_id(name),0,0,1,1,len(a),streaming=False,data_type=DT.MEMCPY_16BIT if name in ('csr_columns','time_words') else DT.MEMCPY_32BIT,order=ORDER.COL_MAJOR,nonblock=False)
    out[name]=a.copy();ops.append(dict(op='d2h',name=name,words=len(a)))
  finally:
   path=output/(label+'.npz')
   with path.open('xb') as f:np.savez_compressed(f,**out)
   records.append(dict(file=path.name,complete=set(out)==set(names),**c.ident(path.read_bytes())))
  return out
 try:
  meta=json.loads((Path(build)/'out.json').read_bytes());c.need(meta['params']=={'max_terms':'448','qsize':'257'},'Exact source parameter keys/values; actual compiler admission still required')
  if sdk_loader is None:
   from cerebras.sdk.runtime.sdkruntimepybind import SdkRuntime,MemcpyDataType,MemcpyOrder
  else:SdkRuntime,MemcpyDataType,MemcpyOrder=sdk_loader()
  DT,ORDER=MemcpyDataType,MemcpyOrder
  ops.append(dict(op='constructor'));runner=SdkRuntime(str(build),suppress_simfab_trace=True);runner.load();ops.append(dict(op='load'));runner.run();ops.append(dict(op='run'))
  for item in items:
   print(json.dumps(dict(stage='case_begin',label=item['label'])),file=sys.stderr,flush=True)
   for name,value in item['upload'].items():upload(name,value)
   pre=capture(item['label']+'-before',c.INPUTS)
   for name,value in item['upload'].items():c.need(np.array_equal(c.decoded(name,pre[name]),value),'Exact uploaded input '+name)
   ops.append(dict(op='launch_started'));runner.launch('start',nonblock=False);ops.append(dict(op='launch_completed'));post=capture(item['label']+'-after',tuple(c.SHAPES))
   for name,value in item['upload'].items():c.need(np.array_equal(c.decoded(name,post[name]),value),'Input persistence '+name)
   epoch,n,mode,_=map(int,item['upload']['run_config']);want=np.array([epoch,n,0,mode,epoch,n,n,0,0,1,1,0],dtype='<u4');c.need(np.array_equal(post['status'],want),'Clean complete per-path/reset counters');complete+=1
 except BaseException as e:primary=repr(e)
 finally:
  if runner is not None:
   try:runner.stop();ops.append(dict(op='stop'))
   except BaseException as e:stop=repr(e)
  c.save(output/'session.json',dict(operations=ops,records=records,completed_cases=complete,primary_error=primary,stop_error=stop))
 result=dict(status=c.STATUS if complete==16 and primary is None and stop is None else 'FAIL_ROW_PRODUCT_PROBE',completed_cases=complete,primary_error=primary,stop_error=stop,local_row_evaluations=2*complete,full_H_applications=0,solver_runs=0,numerical_oracle_audit_pending=True,native_custody_proven=False,performance_qualified=False)
 c.save(output/'result.json',result);return result
if __name__=='__main__':
 a=argparse.ArgumentParser();a.add_argument('--build',type=Path,required=True);a.add_argument('--output',type=Path,required=True);v=a.parse_args();r=run(v.build,v.output);print(json.dumps(r));raise SystemExit(0 if r['status']==c.STATUS else 2)
