"""Bounded local mock-SDK lifecycle and source tests; no native execution."""
import json
from pathlib import Path
import tempfile
import unittest
import numpy as np
import driver as d

HERE=Path(__file__).resolve().parent


def inputs():
    a=np.zeros((8,32),dtype='u4');b=a.copy();lengths=np.ones(8,dtype='u4')
    a[:,0]=np.float32(1).view('u4');b[:,0]=np.float32(2).view('u4');lengths[-1]=0
    a[-1]=0;b[-1]=0
    return dict(input_a_bits=a,input_b_bits=b,input_lengths=lengths)


class MockSDK:
    fault=None;last=None
    def __init__(self,build,**kwargs):
        self.data={};self.calls=0;self.stopped=False;self.lifecycle=[];MockSDK.last=self
        assert kwargs==dict(suppress_simfab_trace=True)
    def get_id(self,name):return name
    def load(self):self.lifecycle.append('load')
    def run(self):self.lifecycle.append('run')
    def stop(self):self.stopped=True;self.lifecycle.append('stop')
    def memcpy_h2d(self,name,data,x,y,w,h,n,**kw):
        assert (x,y,w,h)==(0,0,1,1) and n==data.size and kw['nonblock'] is False
        self.data[name]=data.copy()
    def memcpy_d2h(self,target,name,x,y,w,h,n,**kw):
        if self.fault=='read' and self.calls==1 and name=='trace_bits':raise RuntimeError('synthetic read failure')
        target[:]=self.data[name]
    def launch(self,name,nonblock):
        assert name=='start' and nonblock is False
        self.calls+=1
        trace=np.full((8,32,7),d.POISON,dtype='u4');final=np.zeros((8,6),dtype='u4')
        for c,length in enumerate(self.data['input_lengths']):
            if length:
                p=np.float32(2).view('u4')
                trace[c,0]=np.array([p,p,p,0,p,0,0],dtype='u4')
                final[c]=np.array([p,p,0,p,0,p],dtype='u4')
        status=np.array([self.calls,8,7,0,1792,48,1,0],dtype='u4')
        if self.fault=='padding':trace[0,-1]=0
        if self.fault=='counter':status[0]=1
        if self.fault=='nonfinite':final[0,0]=0x7f800000
        if self.fault=='branch':trace[0,0,6]=2
        if self.fault=='echo':self.data['input_a_bits'][0]=0
        if self.fault=='repeat' and self.calls==2:final[0,0]=np.float32(3).view('u4')
        self.data.update(trace_bits=trace.ravel(),final_bits=final.ravel(),status=status)


class Types:MEMCPY_32BIT=0
class Order:COL_MAJOR=0


class DriverTests(unittest.TestCase):
    def setUp(self):
        MockSDK.fault=None
        self.out=Path(tempfile.mkdtemp(prefix='mock-capture-',dir=HERE))
    def run_mock(self):return d.run_session('fake-build',inputs(),self.out,lambda:(MockSDK,Types,Order))
    def test_two_calls_and_echo_capture(self):
        result=self.run_mock();self.assertEqual(result['status'],d.STATUS)
        self.assertEqual(MockSDK.last.calls,2);self.assertTrue(MockSDK.last.stopped)
        self.assertEqual(MockSDK.last.lifecycle,['load','run','stop'])
        with np.load(self.out/'capture.npz',allow_pickle=False) as z:
            self.assertEqual(z['trace_bits'].shape,(2,8,32,7));self.assertEqual(z['status'][:,0].tolist(),[1,2])
        self.assertFalse(result['numerical_accuracy_proven'])
    def test_bad_padding_rejected(self):
        MockSDK.fault='padding'
        with self.assertRaises(ValueError):self.run_mock()
        self.assertTrue((self.out/'call-1-after.npz').is_file());self.assertTrue(MockSDK.last.stopped)
    def test_second_counter_rejected(self):
        MockSDK.fault='counter'
        with self.assertRaises(ValueError):self.run_mock()
        self.assertEqual(MockSDK.last.calls,2)
    def test_nonfinite_rejected(self):
        MockSDK.fault='nonfinite'
        with self.assertRaises(ValueError):self.run_mock()
    def test_bad_branch_rejected(self):
        MockSDK.fault='branch'
        with self.assertRaises(ValueError):self.run_mock()
    def test_changed_echo_rejected(self):
        MockSDK.fault='echo'
        with self.assertRaises(ValueError):self.run_mock()
    def test_repeat_mismatch_rejected(self):
        MockSDK.fault='repeat'
        with self.assertRaises(ValueError):self.run_mock()
    def test_failed_read_preserved(self):
        MockSDK.fault='read'
        with self.assertRaises(RuntimeError):self.run_mock()
        self.assertTrue((self.out/'call-1-after-partial.npz').is_file());self.assertTrue(MockSDK.last.stopped)
    def test_length_rejected_before_sdk(self):
        a=inputs();a['input_lengths'][0]=33
        with self.assertRaises(ValueError):d.validate_inputs(a)
    def test_input_dtype_rejected(self):
        a=inputs();a['input_a_bits']=a['input_a_bits'].astype('i8')
        with self.assertRaises(ValueError):d.validate_inputs(a)
    def test_input_padding_rejected(self):
        a=inputs();a['input_b_bits'][0,-1]=1
        with self.assertRaises(ValueError):d.validate_inputs(a)
    def test_subnormal_rejected(self):
        a=inputs();a['input_a_bits'][0,0]=1
        with self.assertRaises(ValueError):d.validate_inputs(a)
    def test_wrong_manifest_sha(self):
        p=self.out/'fixture';p.mkdir();d.write(p/'native-manifest.json',{})
        with self.assertRaises(ValueError):d.load_fixture(p,'0'*64)
    def test_wrong_params(self):
        d.write(self.out/'out.json',{'params':{'ncases':8,'maxterms':31}})
        with self.assertRaises(ValueError):d.check_params(self.out)
    def test_exact_params(self):
        d.write(self.out/'out.json',{'params':{'ncases':'8','maxterms':'32'}});d.check_params(self.out)


class SourceTests(unittest.TestCase):
    def test_frozen_fixture_load(self):
        meta,a=d.load_fixture(HERE.parent/'numerics/fixture-v1','9a15a2ed7cf5d555fe2ae598366b84a50bc4564ca4edc064f37c5005467250cc')
        self.assertEqual(meta['completed_terms'],37);self.assertEqual(a['input_lengths'].tolist(),[3,3,3,4,4,0,11,9])
    def test_no_manual_arithmetic_dsr_helpers(self):
        kernel=(HERE/'source/kernel.csl').read_text()
        for forbidden in ('@load_to_dsr','@fadds','@fmuls','hq_'):self.assertNotIn(forbidden,kernel)
        self.assertIn('const product: f32 = a * b;',kernel)
        self.assertIn('const neumaier_final: f32 = neumaier_s + neumaier_c;',kernel)
    def test_exports_match_driver(self):
        layout=(HERE/'source/layout.csl').read_text();kernel=(HERE/'source/kernel.csl').read_text()
        for name in d.SHAPES:
            self.assertIn('@export_name("'+name+'", [*]u32, true);',layout)
            self.assertIn('"'+name+'")',kernel)
    def test_reset_and_input_bounds(self):
        kernel=(HERE/'source/kernel.csl').read_text()
        self.assertIn('trace_bits[i] = POISON',kernel);self.assertIn('final_bits[i] = POISON',kernel)
        self.assertIn('input_lengths[c] > @as(u32, maxterms)',kernel)


if __name__=='__main__':unittest.main(verbosity=2)
