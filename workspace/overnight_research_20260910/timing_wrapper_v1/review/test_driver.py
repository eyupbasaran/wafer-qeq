"""Local timing ABI/decoder/control tests; no SDK import or process execution."""
import importlib.util
import io
import json
from pathlib import Path
import unittest
import uuid

import numpy as np

HERE=Path(__file__).resolve().parent
spec=importlib.util.spec_from_file_location('timing_driver',HERE.parent/'simulator_driver.py')
d=importlib.util.module_from_spec(spec);spec.loader.exec_module(d)


def raw_epoch(epoch,steps,width=2,height=2,t0=65530,t1=65560):
    raw={n:np.zeros((height,width,e),dtype=k) for n,(e,k) in d.OUTPUTS.items()}
    s=raw['status'];s[...,0]=1;s[...,1]=epoch;s[...,2]=2
    s[-1,-1,4:6]=1;s[...,6:9]=1;s[...,9]=steps;s[...,10]=epoch;s[...,11]=epoch
    for n in ('ready_result','done_result'):
        raw[n][...,0]=width*height;raw[n][...,1]=epoch*width*height
    raw['work_output']=d.inputs(width,height,epoch,steps)[1]+np.float32(steps)
    raw['time_words'][-1,-1]=[(t>>shift)&65535 for t in (t0,t1) for shift in (0,16,32)]
    return raw


class Review(unittest.TestCase):
    def test_all_declared_epochs_and_dimensions(self):
        for w,h in ((2,2),(8,8)):
            for e,s in d.EPOCHS:
                self.assertEqual(d.validate(raw_epoch(e,s,w,h),w,h,e,s)['cycles'],30)

    def test_32bit_carry_decoded_without_float(self):
        v=d.validate(raw_epoch(1,0,t0=2**32-16,t1=2**32+16),2,2,1,0)
        self.assertEqual(v['cycles'],32)

    def test_actual_sdk_string_typed_build_parameters(self):
        old=HERE.parents[1]/'generic_spmv_v1/device-evidence-v1/build/out.json'
        config=json.loads(old.read_text())['params']
        d.validate_build_params({k:config[k] for k in ('width','height')},8,8)
        d.validate_build_params(dict(width='2',height='2'),2,2)
        for bad in (dict(width=2,height=2),dict(width='02',height='2'),
                    dict(width='2.0',height='2'),dict(width='2',height='2',extra='1')):
            with self.assertRaises(ValueError):d.validate_build_params(bad,2,2)

    def test_negative_raw_mutations_rejected(self):
        for key,pos,val in [('status',(0,0,11),0),('status',(1,1,4),2),
                            ('status',(0,0,6),2),('cumulative_errors',(0,0,0),1),
                            ('time_words',(0,0,0),1),('time_words',(1,1,0),65536),
                            ('ready_result',(0,0,0),3),('work_output',(0,0,0),999)]:
            with self.subTest(key=key,pos=pos):
                raw=raw_epoch(1,0);raw[key][pos]=val
                with self.assertRaises(ValueError):d.validate(raw,2,2,1,0)

    def test_missing_and_wrong_dtype_rejected(self):
        raw=raw_epoch(1,0);raw.pop('status')
        with self.assertRaises(ValueError):d.validate(raw,2,2,1,0)
        raw=raw_epoch(1,0);raw['status']=raw['status'].astype(np.float32)
        with self.assertRaises(ValueError):d.validate(raw,2,2,1,0)

    def test_nonpositive_and_wrapped_intervals_rejected(self):
        for t0,t1 in ((0,10),(10,10),(65540,65530),(2**48-1,1)):
            with self.assertRaises(ValueError):d.validate(raw_epoch(1,0,t0=t0,t1=t1),2,2,1,0)

    def fake_session(self,bad_epoch=None,fail_readback_epoch=None):
        record={'constructors':0,'starts':0,'stops':0,'uploads':[]}
        class Fake:
            def __init__(self,build,**kwargs):
                record['constructors']+=1
                record['kwargs']=kwargs;self.config=None
            def load(self):pass
            def run(self):pass
            def get_id(self,symbol):return symbol
            def memcpy_h2d(self,symbol,wire,x,y,w,h,extent,**kwargs):
                a=wire.reshape((h,w,extent),order='F')
                record['uploads'].append(symbol)
                if symbol=='run_config':self.config=tuple(map(int,a[0,0]))
                else:self.work=a.copy()
            def launch(self,name,**kwargs):
                self.assert_start=name;record['starts']+=1
            def memcpy_d2h(self,wire,symbol,x,y,w,h,extent,**kwargs):
                epoch,steps=self.config;raw=raw_epoch(epoch,steps,w,h)
                if epoch==fail_readback_epoch and symbol=='work_output':
                    wire[0]=np.float32(77.25)
                    raise ValueError('fake incomplete D2H')
                if epoch==bad_epoch:raw['work_output'][0,0,0]=999
                wire[:]=raw[symbol].ravel(order='F')
            def stop(self):record['stops']+=1
        class Data:MEMCPY_32BIT=0
        class Order:COL_MAJOR=0
        out=HERE/('run-'+uuid.uuid4().hex[:8]);out.mkdir()
        try:
            result=d.run_session(Path('unopened-fake-build'),out,sdk_loader=lambda:(Fake,Data,Order))
        except ValueError:
            result=None
        return record,out,result

    def test_one_session_three_calls_and_all_capture_records(self):
        record,out,result=self.fake_session()
        self.assertEqual(record['constructors'],1);self.assertEqual(record['starts'],3);self.assertEqual(record['stops'],1)
        self.assertEqual(record['kwargs'],dict(suppress_simfab_trace=True))
        self.assertEqual(record['uploads'],['run_config','work_input']*3)
        self.assertEqual(result['entrypoint_calls'],3)
        capture=json.loads((out/'capture.json').read_text())
        self.assertEqual(len(capture['records']),18);self.assertEqual(len(capture['completed_epochs']),3)

    def test_failed_second_epoch_preserves_first_and_all_readbacks(self):
        record,out,result=self.fake_session(bad_epoch=2)
        self.assertIsNone(result);self.assertEqual(record['starts'],2);self.assertEqual(record['stops'],1)
        capture=json.loads((out/'capture.json').read_text())
        self.assertEqual(len(capture['records']),12);self.assertEqual(len(capture['completed_epochs']),1)
        self.assertIn('Observable bounded body',capture['error'])

    def test_failed_d2h_preserves_partial_buffer_and_stops(self):
        record,out,result=self.fake_session(fail_readback_epoch=2)
        self.assertIsNone(result);self.assertEqual(record['starts'],2);self.assertEqual(record['stops'],1)
        capture=json.loads((out/'capture.json').read_text())
        self.assertEqual(len(capture['completed_epochs']),1)
        self.assertEqual(len(capture['records']),11)
        self.assertFalse(capture['records'][-1]['complete'])
        partial=out/capture['records'][-1]['file']
        with np.load(partial,allow_pickle=False) as z:
            a=z['work_output'];self.assertEqual(a[0,0,0],np.float32(77.25))
            self.assertEqual(int(a[1,1,0].view(np.uint32)),0xa5a5a5a5)


if __name__=='__main__':
    stream=io.StringIO()
    result=unittest.TextTestRunner(stream=stream,verbosity=2).run(unittest.defaultTestLoader.loadTestsFromTestCase(Review))
    target=HERE/'evidence-v2';target.mkdir()
    with (target/'tests.txt').open('x') as f:f.write(stream.getvalue())
    with (target/'result.json').open('x') as f:json.dump(dict(status='PASS' if result.wasSuccessful() else 'FAIL',tests_run=result.testsRun,
        failures=len(result.failures),errors=len(result.errors),scope='Local synthetic data and fake runtime. No SDK, network or device execution.'),f,indent=2)
    print(stream.getvalue());raise SystemExit(0 if result.wasSuccessful() else 2)
