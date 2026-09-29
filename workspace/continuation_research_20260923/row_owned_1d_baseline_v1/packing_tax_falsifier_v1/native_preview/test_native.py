"""Source/interface tests only. The SDK stand-in does not execute CSL."""
import contextlib,io,json,tempfile,unittest
from pathlib import Path
from unittest.mock import patch
import numpy as np
import contract as c
import driver
import audit_saved as audit
HERE=Path(__file__).resolve().parent
FIXTURE=HERE.parent/'fixture-v1'

def mock_oracle():
    with np.load(FIXTURE/'oracle-local-only.npz',allow_pickle=False) as z:return {k:z[k].copy() for k in z.files}

class MockSDK:
    meta,items=c.load_fixture(FIXTURE)
    oracle=mock_oracle()
    stopped=0;fail_stop=False;bad_packet=False
    def __init__(self,*a,**k):self.memory={n:np.zeros(shape,dtype='<u4') for n,shape in c.SHAPES.items()}
    def get_id(self,n):return n
    def load(self):pass
    def run(self):pass
    def memcpy_h2d(self,n,v,*a,**k):self.memory[n]=v.copy()
    def memcpy_d2h(self,v,n,*a,**k):v[:]=self.memory[n]
    def stop(self):
        MockSDK.stopped+=1
        if MockSDK.fail_stop:raise RuntimeError('mock stop failure')
    def launch(self,entry,nonblock=False):
        cfg=self.memory['run_config'];item=self.items[int(cfg[0])-1];case=item['case'];key=case['case_id'];step=int(cfg[4]);y=case['owner']//40
        self.memory['status']=c.expected_status(item,step)
        self.memory['tx0']=np.full(241,c.POISON,dtype='<u4');self.memory['tx1']=np.full(241,c.POISON,dtype='<u4')
        if step==0:
            self.memory['tx0']=self.oracle[key+'__forward_bits'][y].copy();self.memory['tx1']=self.oracle[key+'__forward_bits'][25].copy()
        else:self.memory['tx0']=self.oracle[key+'__forward_bits'][int(cfg[5])].copy()
        if MockSDK.bad_packet:self.memory['tx0'][-1]=0
        clock=np.zeros(30,dtype='<u4')
        for j in range(5 if step==0 else 3):clock[6*j]=100*j;clock[6*j+3]=100*j+10
        self.memory['time_words']=clock|np.uint32(0xbeef0000)
        expected=self.oracle[key+'__compact_bits'];full=np.full((c.CAP,2),c.POISON,dtype='<u4');full[:len(expected)]=expected
        self.memory['compact_bits']=full.reshape(-1)
        valid=np.zeros(40,dtype='<u4');v=self.oracle[key+'__valid_bits'];valid[:len(v)]=v;self.memory['valid_bits']=valid

class Enum:
    MEMCPY_32BIT=32;MEMCPY_16BIT=16;COL_MAJOR='COL_MAJOR'

class Tests(unittest.TestCase):
    def setUp(self):MockSDK.stopped=0;MockSDK.fail_stop=False;MockSDK.bad_packet=False
    def test_actual_fixture_schema_without_oracle_in_loader(self):
        meta,items=c.load_fixture(FIXTURE)
        self.assertEqual(len(items),14);self.assertEqual(max(int(x['upload']['rank_prefix'][-1]) for x in items),1276)
        self.assertNotIn('oracle-local-only',c.load_fixture.__code__.co_consts)
    def test_source_scope_and_export_alignment(self):
        kernel=(HERE/'kernel.csl').read_text();layout=(HERE/'layout.csl').read_text()
        self.assertNotIn('SdkRuntime',kernel);self.assertNotIn('allreduce',kernel)
        self.assertNotIn('[25 * 241]',kernel);self.assertNotIn('[26 * 241]',kernel)
        for n in c.SHAPES:
            self.assertIn(f'"{n}"',kernel);self.assertIn(f'"{n}"',layout)
        self.assertIn('var rank_prefix = @zeros([26]u32)',kernel)
        self.assertIn('j / 32',kernel);self.assertIn('j % 32',kernel)
        self.assertIn('if (step == 24)',kernel);self.assertIn('case_id + 1',kernel)
        self.assertEqual(kernel.count('sys_mod.unblock_cmd_stream()'),1)
    def test_clock_wire_low16_and_wrap(self):
        w=np.zeros(30,dtype='<u4');w[:3]=65535;w[3]=4
        self.assertEqual(audit.durations(w|np.uint32(0x12340000))[0],5)
    def test_metadata_counts_and_cumulative_lifecycle(self):
        _,items=c.load_fixture(FIXTURE);item=items[0]
        a=c.expected_status(item,0);b=c.expected_status(item,24)
        self.assertEqual((a[6],b[6],b[12],b[15]),(1,25,24,1))
        self.assertEqual(b[7],item['upload']['rank_prefix'][-1])
        self.assertEqual(b[9],item['upload']['outgoing_counts'].sum())
    def test_full350_call_interface_and_saved_audit(self):
        with tempfile.TemporaryDirectory() as d:
            base=Path(d);build=base/'build';build.mkdir();c.save(build/'out.json',dict(params=dict(cases='14',capacity='1276')))
            with contextlib.redirect_stderr(io.StringIO()):r=driver.run(build,FIXTURE,base/'capture',lambda:(MockSDK,Enum,Enum))
            self.assertEqual(r['status'],c.STATUS);self.assertEqual(MockSDK.stopped,1)
            sha=c.ident(c.read(base/'capture/result.json'))['sha256']
            result=audit.audit(base/'capture',FIXTURE,sha)
            self.assertEqual(len(result['cases']),14)
            self.assertTrue(all(x['local_processing_cycles']==270 for x in result['cases']))
            session=json.loads(c.read(base/'capture/session.json'));ops=session['operations']
            self.assertEqual(sum(x['op']=='h2d' for x in ops),770)
            self.assertEqual(sum(x['op']=='d2h' for x in ops),2296)
            # A well-formed but altered captured packet must not pass the exact audit.
            first=base/'capture'/session['records'][1]['file']
            with np.load(first,allow_pickle=False) as z:raw={k:z[k].copy() for k in z.files}
            raw['tx0'][1]^=np.uint32(1)
            with first.open('wb') as f:np.savez_compressed(f,**raw)
            session['records'][1].update(c.ident(c.read(first)))
            (base/'capture/session.json').write_text(json.dumps(session))
            with self.assertRaisesRegex(ValueError,'packet word'):audit.audit(base/'capture',FIXTURE,sha)
    def test_failure_stops_planned_sequence(self):
        with tempfile.TemporaryDirectory() as d:
            base=Path(d);build=base/'build';build.mkdir();c.save(build/'out.json',dict(params=dict(cases=14,capacity=1276)))
            MockSDK.bad_packet=True
            with contextlib.redirect_stderr(io.StringIO()):r=driver.run(build,FIXTURE,base/'capture',lambda:(MockSDK,Enum,Enum))
            self.assertEqual(r['status'],'FAIL_PACKING_TAX_SESSION');self.assertEqual(r['completed_calls'],1)
            self.assertEqual(MockSDK.stopped,1)
    def test_stop_failure_cannot_be_pass(self):
        with tempfile.TemporaryDirectory() as d:
            base=Path(d);build=base/'build';build.mkdir();c.save(build/'out.json',dict(params=dict(cases=14,capacity=1276)))
            MockSDK.fail_stop=True;MockSDK.bad_packet=True
            with contextlib.redirect_stderr(io.StringIO()):r=driver.run(build,FIXTURE,base/'capture',lambda:(MockSDK,Enum,Enum))
            self.assertIsNotNone(r['stop_error']);self.assertFalse(r['sdk_stop_returned'])

if __name__=='__main__':unittest.main()
