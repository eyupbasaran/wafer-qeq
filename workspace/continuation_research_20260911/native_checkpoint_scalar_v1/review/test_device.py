"""Synthetic full-driver capture and independent mutation checks. No real SDK."""
import contextlib
import importlib.util
import io
from pathlib import Path
import tempfile
import types
import unittest
import numpy as np
import audit_device as a
from test_exact import synthetic


def observations(expected,inputs,epoch):
    raw={k:np.zeros((8,8,n),np.uint32) for k,n in a.U32.items()}
    raw.update({k:np.zeros((8,8,n),np.float32) for k,n in a.F32.items()})
    for key in a.NUMERIC:raw[key]=expected[key].copy()
    raw['input_bits']=inputs.copy();raw['input_echo_bits']=inputs.copy();raw['run_config'].fill(epoch)
    for y in range(8):
        for x in range(8):
            valid=39 if (y,x)==(7,7) else 47
            raw['body_status'][y,x]=[1,epoch,4,3,3,valid,1,9*valid,8,0,1,1]
            raw['wrapper_status'][y,x]=[1,epoch,2,0,int((y,x)==(7,7)),int((y,x)==(7,7)),1,1,1,1,epoch,epoch]
    for name,values in [('precheck_result',[epoch,1,0]),('ready_result',[64,64*epoch,0]),('done_result',[64,64*epoch,0])]:
        raw[name][:]=values
    raw['time_words'][7,7]=[100,0,0,200+epoch,0,0]
    return raw


class DeviceTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.arrays={'input_A':synthetic('balanced'),'input_B':synthetic('zero_q')}
        cls.expected={k:a.exact.replay(v) for k,v in cls.arrays.items()}
        cls.raw=observations(cls.expected['input_A'],cls.arrays['input_A'],1)

    def test_all_fields_and_zero_q_rejection(self):
        good=a.check_epoch(self.raw,self.arrays['input_A'],1,self.expected['input_A'])
        self.assertTrue(good['protocol_pass'] and good['exact_arithmetic_pass'])
        raw=observations(self.expected['input_B'],self.arrays['input_B'],2)
        rejected=a.check_epoch(raw,self.arrays['input_B'],2,self.expected['input_B'])
        self.assertTrue(rejected['protocol_pass'] and rejected['exact_arithmetic_pass'])
        self.assertEqual(rejected['gate_flags'],[1,0,1,0])

    def test_all_mismatch_fields_preserved(self):
        raw={k:v.copy() for k,v in self.raw.items()}
        for key in ('vector_bits','global_sum_bits','scalar_bits'):raw[key][0,0,0]^=np.uint32(1)
        result=a.check_epoch(raw,self.arrays['input_A'],1,self.expected['input_A'])
        self.assertFalse(result['exact_arithmetic_pass'])
        for key in ('vector_bits','global_sum_bits','scalar_bits'):
            self.assertEqual(result['fields'][key]['mismatched_words'],1)
            self.assertEqual(result['fields'][key]['first_mismatch']['index'],[0,0,0])
        self.assertTrue(result['protocol_issues'])

    def test_protocol_shape_padding_and_clock(self):
        raw={k:v.copy() for k,v in self.raw.items()};raw['vector_bits'][7,7,46]=0;raw['time_words'][0,0,0]=1
        result=a.check_epoch(raw,self.arrays['input_A'],1,self.expected['input_A'])
        self.assertFalse(result['protocol_pass']);self.assertFalse(result['exact_arithmetic_pass'])
        raw={k:v.copy() for k,v in self.raw.items()};raw['unknown']=np.zeros(1,np.uint32)
        with self.assertRaises(ValueError):a.check_epoch(raw,self.arrays['input_A'],1,self.expected['input_A'])

    def test_frozen_driver_full_fake_session_capture(self):
        path=a.ROOT/'simulator_driver.py'
        spec=importlib.util.spec_from_file_location('synthetic_only_scalar_driver',path)
        driver=importlib.util.module_from_spec(spec);spec.loader.exec_module(driver)
        arrays=self.arrays;expected=self.expected
        class FakeSDK:
            created=stops=launches=0
            def __init__(self,*args,**kwargs):
                assert kwargs==dict(suppress_simfab_trace=True)
                FakeSDK.created+=1;self.values={}
            def get_id(self,name):return name
            def load(self):pass
            def run(self):pass
            def stop(self):FakeSDK.stops+=1
            def memcpy_h2d(self,name,wire,*geometry,**kwargs):
                self.values[name]=driver.from_wire(wire,driver.SPEC[name][0])
            def memcpy_d2h(self,wire,name,*geometry,**kwargs):wire[:]=driver.to_wire(self.values[name])
            def launch(self,name,**kwargs):
                assert name=='start' and kwargs==dict(nonblock=False)
                FakeSDK.launches+=1;epoch=FakeSDK.launches;key='input_'+a.SEQUENCE[epoch-1]
                assert np.array_equal(self.values['input_bits'],arrays[key])
                self.values=observations(expected[key],arrays[key],epoch)
        enum=types.SimpleNamespace(MEMCPY_32BIT=1,COL_MAJOR=1)
        with tempfile.TemporaryDirectory() as tmp:
            output=Path(tmp)
            with contextlib.redirect_stderr(io.StringIO()):
                result=driver.run_session(Path('synthetic-unused-build'),arrays,output,lambda:(FakeSDK,enum,enum))
            driver.write(output/'result.json',result)
            capture=a.common.load_json(output/'capture.json')
            found=a.check_capture(output,arrays,capture,result,a.common.Custody())
            self.assertEqual(found['status'],'PASS_INDEPENDENT_NATIVE_SCALAR_BITS')
            self.assertEqual((FakeSDK.created,FakeSDK.stops,FakeSDK.launches),(1,1,3))
            self.assertEqual(found['observation_words'],265536)
            # The exact actual driver order, not an independently invented wire,
            # qualifies the consumer schema. A reordered receipt is rejected.
            bad=dict(capture,operations=list(capture['operations']))
            bad['operations'][0],bad['operations'][1]=bad['operations'][1],bad['operations'][0]
            with self.assertRaises(ValueError):a.check_capture(output,arrays,bad,result,a.common.Custody())


if __name__=='__main__':unittest.main()
