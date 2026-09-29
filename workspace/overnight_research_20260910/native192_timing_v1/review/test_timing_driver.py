"""Offline fake-runtime gates; no network, SDK, compiler or simulator."""
from pathlib import Path
import argparse,contextlib,importlib.util,io,json,unittest
from unittest.mock import patch
import numpy as np

ROOT=Path(__file__).resolve().parents[1]
spec=importlib.util.spec_from_file_location('native_timing_driver',ROOT/'simulator_driver.py')
d=importlib.util.module_from_spec(spec);spec.loader.exec_module(d)
OUT=None

def wire(a):
    a=np.asarray(a);w=np.empty(a.size,dtype='u4' if a.dtype==np.dtype('u2') else a.dtype)
    for y in range(8):
        for x in range(8):w[y+8*x::64]=a[y,x]
    return w

def unpack(w,n):
    a=np.empty((8,8,n),dtype=w.dtype)
    for y in range(8):
        for x in range(8):a[y,x]=w[y+8*x::64]
    return a

def raw_epoch(epoch,mode,outputs,label):
    values={}
    for name,(n,kind) in d.TIMING_SPEC.items():values[name]=np.zeros((8,8,n),dtype=kind)
    values['y_local_buf'][:]=outputs[label] if mode else np.float32(-12345.25)
    for y in range(8):
        for x in range(8):
            root=int((x,y)==(7,7))
            values['wrapper_status'][y,x]=[1,epoch,2,0,root,root,1,1,1,mode,epoch,epoch]
            values['body_status'][y,x]=[1,mode,mode,mode]
            values['precheck_result'][y,x]=[epoch,mode,0]
            values['ready_result'][y,x]=[64,64*epoch,0]
            values['done_result'][y,x]=[64,64*epoch,0]
    values['time_words'][7,7]=[65530,1,0,10,2,0]
    return values

class TestTiming(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.meta,cls.arrays=d.load_fixture(ROOT/'host/evidence-v1/manifest.json',ROOT/'host/evidence-v1/arrays.npz')
        cls.outputs={label:cls.arrays['reference64'][:,i].astype('f4').reshape(8,8,3) for i,label in enumerate(('s','t'))}

    def fake(self,fault=None):
        test=self
        class Runtime:
            latest=None
            def __init__(self,*args,**kwargs):
                Runtime.latest=self;self.state={};self.epoch=0;self.stops=0;self.launches=[];self.reads={}
                test.assertEqual(kwargs,{'suppress_simfab_trace':True})
            def get_id(self,name):
                test.assertIn(name,set(d.MATRIX)|set(d.TIMING_SPEC)|{'run_config','x_tx_buf'});return name
            def load(self):pass
            def run(self):pass
            def stop(self):
                self.stops+=1
                if fault=='stop':raise RuntimeError('injected stop')
            def params(self,name,coords,params):
                if name in d.MATRIX:n,kind=d.MATRIX[name]
                elif name=='run_config':n,kind=2,'u4'
                elif name=='x_tx_buf':n,kind=3,'f4'
                else:n,kind=d.TIMING_SPEC[name]
                test.assertEqual(coords,(0,0,8,8,n))
                test.assertEqual(params,dict(streaming=False,data_type='16' if kind=='u2' else '32',order='COL',nonblock=False))
                return n,kind
            def memcpy_h2d(self,name,w,*coords,**params):
                n,kind=self.params(name,coords,params)
                test.assertEqual(w.dtype,np.dtype('u4' if kind in ('u2','u4') else 'f4'))
                self.state[name]=unpack(w.copy(),n)
            def memcpy_d2h(self,w,name,*coords,**params):
                n,kind=self.params(name,coords,params);self.reads[name]=self.reads.get(name,0)+1
                actual=self.state[name].copy()
                if fault=='partial' and name=='time_words':
                    w[0]=123;raise RuntimeError('injected partial D2H')
                if self.epoch:
                    if fault=='config' and name=='run_config':actual.flat[0]+=1
                    if fault=='x' and name=='x_tx_buf':actual.view('u4').flat[0]^=1
                    if fault=='matrix' and name=='mat_rows_buf':actual.flat[0]^=1
                w[:]=wire(actual)
            def launch(self,name,**params):
                test.assertEqual(name,'start');test.assertEqual(params,dict(nonblock=False))
                self.epoch+=1;self.launches.append(name)
                epoch,mode,label=d.EPOCH_SEQUENCE[self.epoch-1]
                test.assertEqual(epoch,self.epoch)
                test.assertTrue(np.all(self.state['run_config']==[epoch,mode]))
                test.assertTrue(np.array_equal(self.state['x_tx_buf'].view('u4'),test.arrays['input_x_'+label].view('u4')))
                if fault=='launch':raise RuntimeError('injected launch')
                raw=raw_epoch(epoch,mode,test.outputs,label)
                if fault=='status':raw['wrapper_status'][0,0,6]=2
                if fault=='time':raw['time_words'][7,7,3:]=raw['time_words'][7,7,:3]
                if fault=='body':raw['body_status'][0,0,0]=0
                if fault=='numerical' and mode:raw['y_local_buf'][0,0,0]=1e20
                self.state.update(raw)
        return lambda:(Runtime,type('D',(),{'MEMCPY_16BIT':'16','MEMCPY_32BIT':'32'}),type('O',(),{'COL_MAJOR':'COL'})),Runtime

    def test_all_six_epoch_validators_and_timestamp_carry(self):
        for epoch,mode,label in d.EPOCH_SEQUENCE:
            r=d.validate_epoch(raw_epoch(epoch,mode,self.outputs,label),self.arrays,epoch,mode,label)
            self.assertEqual(r['cycles'],16)
            self.assertEqual(r['numerical'] is None,mode==0)
        with self.assertRaises(ValueError):d.timestamp(np.array([65536,0,0],dtype='u4'))

    def test_reject_each_state_field_nonroot_time_and_malformed(self):
        base=raw_epoch(2,1,self.outputs,'s')
        for name in ('wrapper_status','body_status','cumulative_errors','precheck_result','ready_result','done_result'):
            raw={k:v.copy() for k,v in base.items()};raw[name].view('u4').flat[0]^=1
            with self.assertRaises(ValueError):d.validate_epoch(raw,self.arrays,2,1,'s')
        raw={k:v.copy() for k,v in base.items()};raw['time_words'][0,0,0]=1
        with self.assertRaisesRegex(ValueError,'Nonroot'):d.validate_epoch(raw,self.arrays,2,1,'s')
        raw={k:v.copy() for k,v in base.items()};raw.pop('body_status')
        with self.assertRaisesRegex(ValueError,'inventory'):d.validate_epoch(raw,self.arrays,2,1,'s')
        raw={k:v.copy() for k,v in base.items()};raw['time_words']=raw['time_words'].astype('f4')
        with self.assertRaisesRegex(ValueError,'ABI'):d.validate_epoch(raw,self.arrays,2,1,'s')

    def test_wrapper_only_output_must_be_poison(self):
        r=raw_epoch(1,0,self.outputs,'s');r['y_local_buf'][0,0,0]=0
        with self.assertRaisesRegex(ValueError,'state/bit'):d.validate_epoch(r,self.arrays,1,0,'s')

    def test_full_session_inventory_and_only_start(self):
        out=OUT/'success';out.mkdir();loader,cls=self.fake()
        result=d.run_session(Path('fake-build'),self.meta,self.arrays,out,loader)
        capture=json.loads((out/'capture.json').read_text())
        self.assertEqual(result['status'],'PASS_NATIVE_LAYOUT_TIMING_SIX_EPOCHS')
        self.assertEqual(result['raw_record_count'],91)
        self.assertEqual(sum(np.prod(r['shape']) for r in capture['records']),81344)
        self.assertEqual(len(capture['operations']),119)
        self.assertEqual(cls.latest.launches,['start']*6);self.assertEqual(cls.latest.stops,1)
        self.assertTrue(all(o['status']=='completed' for o in capture['operations']))
        self.assertEqual([r['numerical'] is not None for r in result['epochs']],[False,True,True,True,True,False])

    def test_failures_stop_without_retry_and_preserve_partial(self):
        for fault in ('status','time','body','config','x','matrix','numerical','partial','launch','stop'):
            with self.subTest(fault=fault):
                out=OUT/fault;out.mkdir();loader,cls=self.fake(fault)
                with self.assertRaises(Exception):d.run_session(Path('fake-build'),self.meta,self.arrays,out,loader)
                self.assertEqual(cls.latest.stops,1)
                self.assertLessEqual(len(cls.latest.launches),6 if fault in ('matrix','stop') else 2)
                c=json.loads((out/'capture.json').read_text())
                self.assertIsNotNone(c['stop_error'] if fault=='stop' else c['error'])
                if fault=='partial':
                    rec=c['records'][-1];self.assertFalse(rec['complete'])
                    with np.load(out/rec['file'],allow_pickle=False) as z:
                        w=wire(z['time_words']);self.assertEqual(w[0],123);self.assertTrue(np.all(w[1:]==0xffffffff))

def main():
    global OUT
    parser=argparse.ArgumentParser();parser.add_argument('--output',type=Path,required=True);OUT=parser.parse_args().output
    OUT.mkdir();log=io.StringIO()
    with (OUT/'stages.txt').open('x') as stages,contextlib.redirect_stderr(stages):
        result=unittest.TextTestRunner(stream=log,verbosity=2).run(unittest.defaultTestLoader.loadTestsFromTestCase(TestTiming))
    (OUT/'tests.txt').write_text(log.getvalue())
    record=dict(status='PASS' if result.wasSuccessful() else 'FAIL',tests=result.testsRun,failures=len(result.failures),errors=len(result.errors),driver_sha256=d.sha(ROOT/'simulator_driver.py'),test_sha256=d.sha(__file__),scope='Offline fake runtime; no SDK or SSH')
    with (OUT/'result.json').open('x') as f:json.dump(record,f,indent=2)
    print(json.dumps(record));return 0 if result.wasSuccessful() else 1

if __name__=='__main__':raise SystemExit(main())
