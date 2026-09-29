"""Mock SDK tests. Preserved synthetic captures are never native evidence."""
import importlib.util
import json
from pathlib import Path
import sys
import unittest
import uuid
import numpy as np
import endpoint_audit as endpoint
import raw_audit
from test_endpoint import Ledger

HERE=Path(__file__).resolve().parent
PORTABLE=HERE/'portable-v1'
c=raw_audit.portable_contract()
sys.modules['contract']=c
spec=importlib.util.spec_from_file_location('resident_mock_driver',PORTABLE/'driver.py')
driver=importlib.util.module_from_spec(spec);spec.loader.exec_module(driver)


class MockSdk:
    def __init__(self,inputs,init,terminal,arm,failure=None):
        self.data=c.static_arrays(init,arm)
        self.data.update({n:np.zeros((25,40,e),dtype=k) for n,(e,k) in c.COMMON.items()})
        self.terminal=terminal;self.failure=failure;self.launches=0;self.stops=0;self.writes=[]
    def get_id(self,name):return name
    def load(self):pass
    def run(self):pass
    def stop(self):
        self.stops+=1
        if self.failure=='stop':raise RuntimeError('synthetic stop failure')
    def memcpy_h2d(self,symbol,wire,x,y,w,h,n,**kwargs):
        self.writes.append(symbol);self.data[symbol]=wire.reshape(h,w,n,order='F').copy()
        if self.failure=='prepared-input':self.data[symbol][0,0,0]^=1
    def memcpy_d2h(self,wire,symbol,x,y,w,h,n,**kwargs):
        if self.failure=='readback' and self.launches and symbol=='pilot_vectors':
            raise RuntimeError('synthetic readback failure')
        wire[:]=self.data[symbol].ravel(order='F').astype('u4')
        if self.data[symbol].dtype==np.dtype('u2'):wire[:]|=np.uint32(0xa5a50000)
    def launch(self,name,nonblock):
        self.launches+=1
        if self.failure=='launch':raise RuntimeError('synthetic launch failure')
        for key,value in self.terminal.items():self.data[key]=value.reshape(25,40,-1).copy()
    def loader(self):
        class Type:MEMCPY_16BIT=16;MEMCPY_32BIT=32
        class Order:COL_MAJOR='F'
        return lambda *args,**kwargs:self,Type,Order


class Runtime(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.inputs,cls.init,_=c.load_inputs(PORTABLE/'fixture')
        cls.problem=endpoint.load_problem()
        helper=Ledger();helper.problem=cls.problem
        cls.dense=helper.numerical_capture(True)
        cls.capture_root=(HERE/('mock-sessions-'+uuid.uuid4().hex)).resolve()
        if cls.capture_root.parent!=HERE.resolve():raise ValueError('Contained fresh synthetic directory')
        cls.capture_root.mkdir(exist_ok=False)
        cls.sequence=0
    def run_mock(self,arm='dense',failure=None):
        terminal={n:v.copy() for n,v in self.dense.items()}
        terminal.update({n:v.copy() for n,v in self.problem['static'][arm].items()})
        terminal['status']=endpoint.operator_status(self.init,arm,57)
        Runtime.sequence+=1
        folder=self.capture_root/('%02d-%s-%s'%(self.sequence,arm,failure or 'complete'))
        folder.mkdir(exist_ok=False)
        mock=MockSdk(self.inputs,self.init,terminal,arm,failure)
        result=driver.run_session('not-a-native-build',self.inputs,self.init,folder,arm,
            dict(synthetic=True,native_build=False),mock.loader)
        driver.save_json(folder/'result.json',result)
        return result,mock,folder
    def test_complete_dense_raw_to_endpoint_join(self):
        result,mock,folder=self.run_mock()
        self.assertEqual(result['status'],'PASS_RESIDENT_READBACK_ABI27_ONLY')
        audit=raw_audit.audit(folder,PORTABLE/'fixture','dense',self.problem)
        self.assertTrue(audit['numerical']['online_and_independent_endpoint_pass'])
        self.assertFalse(audit['native_execution_proven'])
        self.assertFalse(audit['actual_compile_admission_verified_here'])
        self.assertEqual(mock.writes,['pilot_input_bits']);self.assertEqual(mock.launches,1)
    def test_complete_sparse_raw_to_endpoint_join(self):
        result,mock,folder=self.run_mock('sparse')
        audit=raw_audit.audit(folder,PORTABLE/'fixture','sparse',self.problem)
        self.assertTrue(audit['numerical']['final_Hq_exact_replay_from_actual_q'])
        self.assertFalse(audit['full_solver_qualified'])
        self.assertEqual(result['counters']['h2d'],1)
    def test_failed_launch_is_never_retried(self):
        result,mock,folder=self.run_mock(failure='launch')
        self.assertEqual(result['status'],'FAIL_RESIDENT_SESSION_ABI27')
        self.assertEqual(mock.launches,1);self.assertEqual(mock.stops,1)
        with self.assertRaises(ValueError):raw_audit.audit(folder,PORTABLE/'fixture','dense',self.problem)
    def test_stop_failure_overrides_otherwise_complete_readback(self):
        result,mock,folder=self.run_mock(failure='stop')
        self.assertEqual(result['status'],'FAIL_RESIDENT_SESSION_ABI27')
        self.assertTrue(result['readback_complete']);self.assertFalse(result['sdk_stop_returned'])
        self.assertEqual(mock.stops,1)
        with self.assertRaises(ValueError):raw_audit.audit(folder,PORTABLE/'fixture','dense',self.problem)
    def test_readback_failure_remains_incomplete(self):
        result,mock,folder=self.run_mock(failure='readback')
        self.assertEqual(result['status'],'FAIL_RESIDENT_SESSION_ABI27')
        self.assertFalse(result['readback_complete']);self.assertEqual(mock.stops,1)
    def test_bad_prepared_inputs_prevent_entry(self):
        result,mock,folder=self.run_mock(failure='prepared-input')
        self.assertEqual(result['status'],'FAIL_RESIDENT_SESSION_ABI27')
        self.assertEqual(mock.launches,0);self.assertEqual(mock.stops,1)
    def test_both_protocols_have_closed_metadata(self):
        for arm in ('dense','sparse'):
            rows=c.plan(arm)
            self.assertEqual(len(rows),len({r['key'] for r in rows}))
            self.assertEqual([r['symbol'] for r in rows if r['key'].startswith('prepared_')],['pilot_input_bits'])
            self.assertEqual(c.COMMON['pilot_snapshots'],(12,'u4'))
            self.assertEqual(c.COMMON['input_bits'],(3,'u4'))


if __name__=='__main__':unittest.main()
