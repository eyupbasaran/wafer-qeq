"""Synthetic SDK boundary tests; these never import the actual SDK."""
import json
from pathlib import Path
import tempfile
import unittest
import numpy as np
import contract as c
import driver
import audit_saved as audit

HERE=Path(__file__).resolve().parent
FIXTURE=HERE.parent/'operator_harness_v1/fixture-v1'

def timestamps():
    ticks=np.arange(10,dtype='u8')*1000+100
    parts=np.stack([((ticks>>(16*j))&65535).astype('u2') for j in range(3)],axis=1).ravel()
    local=np.broadcast_to(parts,(25,40,30)).copy()
    root=np.zeros((25,40,6),dtype='u2');root[24,39]=[50,0,0,9200,0,0]
    return local,root

class MockSdk:
    def __init__(self,inputs,init,oracle,arm,fail_launch=False):
        self.data=c.static_arrays(init,arm)
        self.data.update({name:np.zeros((25,40,n),dtype=kind) for name,(n,kind) in c.COMMON.items()})
        self.inputs=inputs;self.init=init;self.oracle=oracle;self.arm=arm;self.fail_launch=fail_launch
        self.launches=0;self.writes=[];self.stops=0
    def get_id(self,name):return name
    def load(self):pass
    def run(self):pass
    def stop(self):self.stops+=1
    def memcpy_h2d(self,symbol,wire,x,y,w,h,n,**kwargs):
        self.writes.append(symbol);self.data[symbol]=wire.reshape(h,w,n,order='F').copy()
    def memcpy_d2h(self,wire,symbol,x,y,w,h,n,**kwargs):
        wire[:]=self.data[symbol].ravel(order='F').astype('u4')
        if self.data[symbol].dtype==np.dtype('u2'):wire[:]|=np.uint32(0xa5a50000)
    def launch(self,name,nonblock):
        self.launches+=1
        if self.fail_launch:raise RuntimeError('synthetic launch failure')
        self.data['output_bits']=self.oracle['output_bits'].copy()
        self.data['status']=audit.expected_status(self.init,self.arm)
        self.data['lifecycle'][:]=[1,2,2,0]
        for name,values in (('precheck_result',[1000,1000,0,0]),('ready_result',[1000,2000,0,0]),('done_result',[1000,2000,0,0])):
            self.data[name][:]=np.array(values,dtype='f4').view('u4')
        self.data['time_words'],self.data['root_time']=timestamps()
    def loader(self):
        class Type:MEMCPY_16BIT=16;MEMCPY_32BIT=32
        class Order:COL_MAJOR='F'
        return lambda *args,**kwargs:self,Type,Order

class RuntimeTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.inputs,cls.init,cls.manifest=c.load_inputs(FIXTURE)
        cls.oracle=c.arrays(c.read(FIXTURE/'oracle-LOCAL-ONLY.npz'))
    def run_mock(self,arm,fail=False):
        temp=tempfile.TemporaryDirectory(prefix='synthetic-runtime-',dir=HERE);self.addCleanup(temp.cleanup)
        folder=Path(temp.name)
        mock=MockSdk(self.inputs,self.init,self.oracle,arm,fail)
        result=driver.run_session('mock-build',self.inputs,self.init,folder,arm,dict(synthetic=True),mock.loader)
        driver.save_json(folder/'result.json',result)
        return result,mock,folder
    def test_dense_full_raw_audit(self):
        result,mock,folder=self.run_mock('dense')
        self.assertEqual(result['status'],'PASS_TWO_H_READBACK_V2_ONLY')
        got=audit.audit(folder,FIXTURE,'dense',c.FIXTURE_SHA)
        self.assertEqual(got['status'],'PASS_LOCAL_RAW_TWO_H_V2_AUDIT_PENDING_OUTER_CUSTODY')
        self.assertFalse(got['full_runtime_CSR_persistence_verified'])
        self.assertFalse(got['unread_static_tail_bytes_observed'])
        self.assertEqual(mock.writes,['input_bits','run_config']);self.assertEqual(mock.launches,1)
    def test_sparse_full_raw_audit(self):
        result,mock,folder=self.run_mock('sparse')
        self.assertEqual(result['status'],'PASS_TWO_H_READBACK_V2_ONLY')
        got=audit.audit(folder,FIXTURE,'sparse',c.FIXTURE_SHA)
        self.assertFalse(got['all1000_metadata_initial_and_final_exact'])
        self.assertTrue(got['all1000_metadata_fixed_samples_initial_and_final_exact'])
        self.assertEqual(result['counters']['d2h'],len(c.plan('sparse')))
    def test_launch_failure_never_retries(self):
        result,mock,folder=self.run_mock('dense',True)
        self.assertEqual(result['status'],'FAIL_TWO_H_SESSION_V2')
        self.assertEqual(mock.launches,1);self.assertEqual(mock.stops,1)
        self.assertEqual(result['counters']['launches'],1)
    def test_sparse_counter_census(self):
        status=audit.expected_status(self.init,'sparse').reshape(1000,40)
        self.assertEqual(int(status[:,22].sum()),1165210)
        self.assertTrue(np.all(status[:,18]+status[:,24]==126))
        self.assertTrue(np.all(status[:,20]+status[:,25]==126))
    def test_metadata_corruption_rejected(self):
        expected=c.static_arrays(self.init,'sparse');capture={'initial_'+k:v.copy() for k,v in expected.items()}
        capture['initial_descriptor_words'][24,39,15]^=1
        with self.assertRaisesRegex(ValueError,'descriptor_words'):c.check_static(capture,expected,'initial')
    def test_output_corruption_rejected(self):
        result,_,folder=self.run_mock('dense');capture=c.arrays(c.read(folder/'capture.npz'))
        capture['final_output_bits'][24,39,5]^=1
        with self.assertRaisesRegex(ValueError,'All6000 output'):audit.terminal(capture,self.inputs,self.init,'dense',self.oracle)
    def test_nonroot_clock_rejected(self):
        result,_,folder=self.run_mock('dense');capture=c.arrays(c.read(folder/'capture.npz'))
        capture['final_root_time'][0,0,0]=1
        with self.assertRaisesRegex(ValueError,'actual root'):audit.terminal(capture,self.inputs,self.init,'dense',self.oracle)

    def test_static_tail_unobserved_and_no_full_claim(self):
        result,_,folder=self.run_mock('sparse');capture=c.arrays(c.read(folder/'capture.npz'))
        changed={k:v.copy() for k,v in self.init.items()}
        changed['csr_values'][999,1326]=np.float32(99.)
        # The unobserved tail is deliberately not claimed checked. A separate
        # all-byte ELF initializer gate still rejects this as compiled input.
        proof=audit.terminal(capture,self.inputs,changed,'sparse',self.oracle)
        self.assertFalse(proof['full_runtime_CSR_persistence_verified'])
        self.assertFalse(proof['full_runtime_metadata_persistence_verified'])
        self.assertFalse(proof['unread_static_tail_bytes_observed'])

    def test_exact_prospective_word_budgets(self):
        self.assertEqual(len(c.plan('dense')),22)
        self.assertEqual(len(c.plan('sparse')),36)
        self.assertEqual(sum(r['extent'] for r in c.plan('dense')),232)
        self.assertEqual(sum(r['extent'] for r in c.plan('sparse')),512)
        self.assertEqual(c.MATRIX['csr_values'][0],16)
        self.assertEqual(c.MATRIX['csr_columns'][0],16)
        self.assertEqual(c.COMMON['output_bits'][0],6)

if __name__=='__main__':unittest.main()
