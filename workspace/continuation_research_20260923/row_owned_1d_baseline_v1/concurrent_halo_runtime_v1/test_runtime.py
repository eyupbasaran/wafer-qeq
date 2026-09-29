import contextlib,copy,importlib.util,io,json,tempfile,unittest
from pathlib import Path
import numpy as np
import contract as c
import driver as d
import prepare_inputs as p
import check_session as a
class Type:MEMCPY_16BIT=16;MEMCPY_32BIT=32
class Order:COL_MAJOR='F'
class Mock:
    def __init__(self,inputs,built,f,fail=None):self.inputs=inputs;self.built=built;self.f=f;self.fail=fail;self.i=0;self.uploads=[];self.stops=0;self.device={n:inputs[n].copy() for n in c.METADATA}
    def get_id(self,n):return n
    def load(self):pass
    def run(self):pass
    def stop(self):
        self.stops+=1
        if self.fail=='stop':raise RuntimeError('stop failure')
    def memcpy_h2d(self,symbol,wire,x,y,w,h,n,**kw):
        assert (x,y,w,h)==(0,0,4,3) and symbol in ('input_bits','run_config') and kw['order']=='F'
        self.uploads.append(symbol);self.device[symbol]=wire.reshape(3,4,n,order='F').copy()
    def launch(self,symbol,nonblock):
        assert symbol=='start' and nonblock is False
        if self.fail=='launch':raise RuntimeError('first launch failed')
        e,rhs=c.SEQUENCE[self.i];c.equal(self.device['input_bits'],self.inputs['input_bits'][self.i],'Mock actual input');c.equal(self.device['run_config'],self.inputs['run_config'][self.i],'Mock config')
        self.device=self.f.terminal_arrays(e,rhs,self.built['schedule'],self.built['metadata']);self.i+=1
        if self.fail=='status':self.device['status'][0,0,2]=1
        if self.fail=='payload':self.device['compact_bits'][0,0,0]^=1
    def memcpy_d2h(self,wire,symbol,x,y,w,h,n,**kw):
        v=self.device[symbol].ravel(order='F')
        if kw['data_type']==16:wire[:]=(wire&0xffff0000)|v.astype('u4')
        else:wire[:]=v.view('u4')
class Tests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.inputs=p.arrays();s=importlib.util.spec_from_file_location('local_test_oracle',a.ORACLE);cls.f=importlib.util.module_from_spec(s);s.loader.exec_module(cls.f);cls.built=cls.f.build()
    def run_mock(self,fail=None):
        out=Path(tempfile.mkdtemp(prefix='halo-runtime-mock-',dir=Path(__file__).resolve().parent));mock=Mock(self.inputs,self.built,self.f,fail)
        def constructor(*args,**kw):self.assertEqual(kw,dict(suppress_simfab_trace=True,simfab_numthreads=5));return mock
        with contextlib.redirect_stderr(io.StringIO()):result=d.run_session('mock-build',self.inputs,out,dict(mock=True),lambda:(constructor,Type,Order))
        return out,result,mock
    def test_complete_three_call_wire_audit(self):
        out,result,mock=self.run_mock();self.assertEqual(result['status'],'PASS_SMALL_HALO_THREE_CALL_READBACK_ONLY');self.assertEqual(mock.i,3);self.assertEqual(mock.stops,1)
        proof=a.check(out,self.inputs,dict(mock=True));self.assertEqual(proof['entries'],3);self.assertFalse(proof['native_execution_proven'])
        self.assertEqual(mock.uploads,['input_bits','run_config']*3)
        self.assertEqual(len(c.PLAN),72);self.assertEqual(len(c.EXPORTS),18)
    def test_nonzero_high_half_16bit_wire_is_retained_and_decoded(self):
        out,_,_=self.run_mock();z=a.archive(out/'raw/initial_rank_prefix.npz');self.assertTrue(np.all(z['wire_u32']>>16==0xa5a5));c.equal(z['values'],self.inputs['rank_prefix'],'Exact low16 metadata')
    def test_no_reentry_after_status_failure(self):
        out,r,m=self.run_mock('status');self.assertEqual(r['status'],'FAIL_SMALL_HALO_SESSION');self.assertEqual(m.i,1);self.assertEqual(m.stops,1)
        with self.assertRaises(ValueError):a.check(out,self.inputs,dict(mock=True))
    def test_first_launch_failure_stops_once_without_retry(self):
        _,r,m=self.run_mock('launch');self.assertEqual(r['entrypoint_calls'],1);self.assertEqual(r['counters']['h2d_calls'],2);self.assertEqual(m.stops,1);self.assertFalse(r['readback_complete'])
    def test_stop_failure_cannot_pass(self):
        out,r,m=self.run_mock('stop');self.assertIsNotNone(r['stop_error']);self.assertEqual(m.stops,1)
        with self.assertRaises(ValueError):a.check(out,self.inputs,dict(mock=True))
    def test_payload_corruption_only_local_oracle_detects(self):
        out,r,_=self.run_mock('payload');self.assertEqual(r['status'],'PASS_SMALL_HALO_THREE_CALL_READBACK_ONLY')
        with self.assertRaisesRegex(ValueError,'Every saved bit compact_bits'):a.check(out,self.inputs,dict(mock=True))
    def test_missing_read_or_wrong_order_rejected(self):
        out,_,_=self.run_mock();j=json.loads((out/'capture.json').read_bytes());j['operations'][3],j['operations'][4]=j['operations'][4],j['operations'][3];(out/'capture.json').write_text(json.dumps(j))
        with self.assertRaisesRegex(ValueError,'ordered SDK'):a.check(out,self.inputs,dict(mock=True))
    def test_raw_alias_tamper_rejected(self):
        out,_,_=self.run_mock();z=a.archive(out/'capture.npz');z['e2_row_bits'][0,0,0]^=1
        with (out/'capture.npz').open('wb') as f:np.savez_compressed(f,**z)
        with self.assertRaisesRegex(ValueError,'capture hash'):a.check(out,self.inputs,dict(mock=True))
    def test_input_only_no_oracle_and_width_reset(self):
        self.assertEqual(set(self.inputs),set(c.METADATA)|{'input_bits','run_config'})
        self.assertFalse(any('expected' in n or 'compact' in n for n in self.inputs));self.assertEqual(self.inputs['run_config'][:,0,0].tolist(),[[1,1],[2,2],[3,1]])
        bad=copy.deepcopy(self.inputs);bad['run_config'][2,...,1]=2
        with self.assertRaises(ValueError):c.input_arrays(bad)
    def test_preflight_missing_actual_receipt_fails_before_sdk(self):
        with self.assertRaisesRegex(ValueError,'Explicit actual'):d.preflight('not-read','not-read','not-read','', 'not-read','')
if __name__=='__main__':unittest.main()
