"""Deferred one-session streamed microkernel driver. No launch from source preparation."""
import argparse,json,sys
from pathlib import Path
import numpy as np
import contract as c

def run(build,fixture,output,sdk_loader=None):
    output=Path(output);c.need(not output.exists(),'Exclusive runtime output');output.mkdir()
    meta,items=c.load_fixture(fixture)
    if sdk_loader is None:
        from cerebras.sdk.runtime.sdkruntimepybind import SdkRuntime,MemcpyDataType,MemcpyOrder
    else:SdkRuntime,MemcpyDataType,MemcpyOrder=sdk_loader()
    runner=None;operations=[];records=[];calls=0;cases=0;primary=None;stop=None
    def stage(s,**kw):print(json.dumps(dict(stage=s,**kw)),file=sys.stderr,flush=True)
    def upload(name,value):
        value=np.ascontiguousarray(value,dtype='<u4').reshape(-1)
        runner.memcpy_h2d(runner.get_id(name),value,0,0,1,1,len(value),streaming=False,
          data_type=MemcpyDataType.MEMCPY_32BIT,order=MemcpyOrder.COL_MAJOR,nonblock=False)
        operations.append(dict(op='h2d',name=name,words=len(value)))
    def capture(label,names):
        arrays={}
        try:
            for name in names:
                wire=np.full(c.SHAPES[name],0xa5a5a5a5,dtype='<u4')
                runner.memcpy_d2h(wire,runner.get_id(name),0,0,1,1,wire.size,streaming=False,
                  data_type=MemcpyDataType.MEMCPY_16BIT if name=='time_words' else MemcpyDataType.MEMCPY_32BIT,
                  order=MemcpyOrder.COL_MAJOR,nonblock=False)
                arrays[name]=wire.copy();operations.append(dict(op='d2h',name=name,words=wire.size))
        finally:
            path=output/(label+'.npz')
            with path.open('xb') as f:np.savez_compressed(f,**arrays)
            records.append(dict(file=path.name,complete=set(arrays)==set(names),**c.ident(c.read(path))))
        return arrays
    try:
        params=json.loads(c.read(Path(build)/'out.json'))['params']
        c.need(str(params.get('cases'))=='14' and str(params.get('capacity'))=='1276','Compiled dimensions')
        stage('constructor');runner=SdkRuntime(str(build),suppress_simfab_trace=True);runner.load();runner.run()
        for item in items:
            case=item['case'];key=case['case_id'];stage('case_begin',case=key)
            for name,value in item['upload'].items():upload(name,value)
            cfg=c.config(case);upload('run_config',cfg)
            pre=capture(key+'-before',c.PRE)
            for name,value in {**item['upload'],'run_config':cfg}.items():c.need(c.same(pre[name],value),'Exact prelaunch input '+name)
            for step in range(25):
                if step:
                    sy=int(item['inputs']['source_order'][step-1]);upload('rx_bits',item['inputs']['incoming_bits'][sy]);upload('run_config',c.config(case,step,sy))
                entry='begin_case' if step==0 else 'step_band'
                operations.append(dict(op='launch_started',entry=entry,case=key,step=step));runner.launch(entry,nonblock=False)
                operations.append(dict(op='launch_completed',entry=entry,case=key,step=step));calls+=1
                raw=capture(key+f'-step{step:02}',c.BEGIN if step==0 else c.STEP);c.validate_capture(item,step,raw)
            end=capture(key+'-after',c.END)
            for name,value in item['upload'].items():c.need(c.same(end[name],value),'Metadata/row persistence '+name)
            slots=int(item['upload']['rank_prefix'][-1]);compact=end['compact_bits'].reshape(c.CAP,2)
            c.need(np.all(compact[slots:]==c.POISON),'All unused compact capacity')
            if case['rhs']==1:c.need(np.all(compact[:,1]==c.POISON),'All inactive compact lanes')
            expected=np.zeros(40,dtype='<u4')
            for slot in range(slots):expected[slot//32]|=np.uint32(1<<(slot%32))
            c.need(c.same(expected,end['valid_bits']),'Every compact word exactly marked')
            cases+=1;stage('case_complete',case=key)
    except BaseException as exc:primary=repr(exc)
    finally:
        if runner is not None:
            try:runner.stop()
            except BaseException as exc:stop=repr(exc)
        c.save(output/'session.json',dict(operations=operations,records=records,primary_error=primary,stop_error=stop,completed_calls=calls,completed_cases=cases))
    result=dict(status=c.STATUS if primary is None and stop is None and calls==350 and cases==14 else 'FAIL_PACKING_TAX_SESSION',
        primary_error=primary,stop_error=stop,completed_calls=calls,completed_cases=cases,sdk_stop_returned=runner is not None and stop is None,
        fixture_sha256=c.FIXTURE_SHA,input_sha256=c.INPUT_SHA,complete_expected_word_audit=False,NoC_measured=False,performance_qualified=False)
    c.save(output/'result.json',result);return result

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--build',type=Path,required=True);p.add_argument('--fixture',type=Path,required=True);p.add_argument('--output',type=Path,required=True)
    a=p.parse_args();r=run(a.build,a.fixture,a.output);print(json.dumps(r));raise SystemExit(0 if r['status']==c.STATUS else 2)
