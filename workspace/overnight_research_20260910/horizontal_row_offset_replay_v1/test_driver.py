"""Local protocol tests. No SDK imports or process launches."""
import importlib.util
import json
from pathlib import Path
import tempfile
import unittest
import numpy as np

HERE=Path(__file__).resolve().parent
spec=importlib.util.spec_from_file_location('replay_driver',HERE/'simulator_driver.py')
d=importlib.util.module_from_spec(spec);spec.loader.exec_module(d)

class DriverTests(unittest.TestCase):
    def test_exact_content_and_both_modes(self):
        for mode in (0,1):
            raw=d.expected(mode)
            self.assertEqual(d.validate(raw,mode)['status'],'PASS_FRAMING_REPLAY')
            self.assertEqual(sum(x.size for x in raw.values()),728)
            self.assertEqual(raw['rows_history'][0,0,24],20)
            self.assertEqual(raw['value_history'][0,0,48],0x3f803001)
            self.assertEqual(raw['rows_history'][0,0,24+12],65535)
            self.assertEqual(raw['value_history'][0,0,24+12],0xdeadbeef)
    def test_every_symbol_corruption(self):
        for name in d.OUTPUTS:
            for role in (0,1):
                raw=d.expected(0);raw[name][0,role,-1]^=1
                self.assertEqual(d.validate(raw,0)['status'],'FAIL_FRAMING_CONTENT')
    def test_bad_headers_and_clamp_are_failures(self):
        raw=d.expected(0);raw['header_history'][0,0,2]=24605
        raw['status'][0,0,6:]=[1,1]
        self.assertEqual(d.validate(raw,0)['status'],'FAIL_FRAMING_CONTENT')
    def test_abi_and_mode(self):
        for mode in (-1,2,True,'0'):
            with self.assertRaises(ValueError):d.config(mode)
        raw=d.expected(0);raw['status']=raw['status'].astype(np.int32)
        with self.assertRaises(ValueError):d.validate(raw,0)
    def fake(self,mode,corrupt=False,fail_read=False):
        raw=d.expected(mode);cfg=d.config(mode);calls=[]
        class Fake:
            def __init__(self,build,**kwargs):
                self.assert_no_trace=kwargs==dict(suppress_simfab_trace=True)
                if not self.assert_no_trace:raise AssertionError('trace')
            def get_id(self,name):return name
            def load(self):calls.append('load')
            def run(self):calls.append('run')
            def stop(self):calls.append('stop')
            def launch(self,name,**kwargs):
                if kwargs!=dict(nonblock=False):raise AssertionError('nonblocking launch')
                calls.append(name)
            def memcpy_h2d(self,name,wire,x,y,w,h,n,**kwargs):
                if (x,y,w,h,n)!=(0,0,2,1,2) or name!='run_config':raise AssertionError('h2d ABI')
                np.testing.assert_array_equal(wire,cfg.ravel(order='F'));calls.append('h2d')
            def memcpy_d2h(self,wire,name,x,y,w,h,n,**kwargs):
                if (x,y,w,h)!=(0,0,2,1) or kwargs!=dict(streaming=False,data_type=32,order='F',nonblock=False):raise AssertionError('transfer contract')
                actual=cfg if name=='run_config' else raw[name]
                if fail_read and name=='rows_history':
                    wire[0]=123;raise RuntimeError('injected partial transfer')
                wire[:]=actual.ravel(order='F')
                if corrupt and name=='value_history':wire[7]^=1
                calls.append('read-'+name)
        class DT:MEMCPY_32BIT=32
        class Order:COL_MAJOR='F'
        return lambda:(Fake,DT,Order),calls
    def test_fake_sessions_and_capture(self):
        for mode in (0,1):
            loader,calls=self.fake(mode)
            with tempfile.TemporaryDirectory() as temp:
                result=d.run_session(Path('fake-build'),Path(temp),mode,loader)
                self.assertEqual(result['status'],'PASS_FRAMING_REPLAY')
                capture=json.loads((Path(temp)/'capture.json').read_text())
                self.assertEqual(len(capture['records']),8)
                self.assertEqual(len(list(Path(temp).glob('receipt-*.json'))),8)
                self.assertEqual(result['raw_words'],736)
            self.assertEqual(calls.count('prepare'),1);self.assertEqual(calls.count('start'),1)
            self.assertEqual(calls[-1],'stop')
    def test_failed_content_is_preserved(self):
        loader,_=self.fake(0,corrupt=True)
        with tempfile.TemporaryDirectory() as temp:
            result=d.run_session(Path('fake-build'),Path(temp),0,loader)
            self.assertEqual(result['status'],'FAIL_FRAMING_CONTENT')
            self.assertTrue((Path(temp)/'content-validation.json').exists())
    def test_partial_read_and_stop(self):
        loader,calls=self.fake(0,fail_read=True)
        with tempfile.TemporaryDirectory() as temp:
            with self.assertRaises(RuntimeError):d.run_session(Path('fake-build'),Path(temp),0,loader)
            capture=json.loads((Path(temp)/'capture.json').read_text())
            self.assertFalse(capture['records'][-1]['complete'])
            self.assertEqual(capture['records'][-1]['symbol'],'rows_history')
            self.assertTrue((Path(temp)/'completed-rows_history-incomplete.npz').exists())
            self.assertEqual(calls[-1],'stop')

if __name__=='__main__':unittest.main()
