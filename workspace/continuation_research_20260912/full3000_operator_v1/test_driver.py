"""Fake-SDK driver tests only. The fake never computes H and proves no numerics."""
import json
from pathlib import Path
import tempfile
import unittest
import numpy as np
import simulator_driver as d
import protocol_validation as v


class Kind:
    MEMCPY_16BIT='16'
    MEMCPY_32BIT='32'


class Order:
    COL_MAJOR='column-major'


class FakeRuntime:
    source=None
    last=None
    fault=None

    def __init__(self,name,suppress_simfab_trace):
        assert suppress_simfab_trace is True
        self.mem={};self.launches=[];self.stopped=False;self.upload_names=[]
        FakeRuntime.last=self

    def load(self):pass
    def run(self):pass
    def stop(self):self.stopped=True
    def get_id(self,name):return name

    def memcpy_h2d(self,name,wire,x,y,w,h,n,**kw):
        assert (x,y,w,h)==(0,0,40,25)
        assert kw['order']==Order.COL_MAJOR and not kw['nonblock'] and not kw['streaming']
        self.mem[name]=d.from_wire(wire,n)
        self.upload_names.append(name)

    def memcpy_d2h(self,wire,name,x,y,w,h,n,**kw):
        assert (x,y,w,h)==(0,0,40,25)
        wire[:]=self.mem[name].ravel(order='F')

    def launch(self,name,nonblock):
        assert name=='start' and not nonblock
        epoch=int(self.mem['run_config'][0,0,0]);self.launches.append(epoch)
        snapshot={n:np.zeros((25,40,extent),dtype=kind) for n,(extent,kind) in v.SPEC.items()}
        snapshot.update(v.expected_fields(self.source['global_rhs_bits'],self.source['input_local_nnz'],epoch))
        snapshot['time_words'][24,39]=[10*epoch,0,0,10*epoch+4,0,0]
        if v.SEQUENCE[epoch-1][0]:snapshot['q_ready_time_words'][24,39]=[10*epoch+2,0,0]
        if self.fault=='bad_clock' and epoch==2:snapshot['time_words'][0,0,0]=1
        if self.fault=='bad_last_matrix' and epoch==4:self.mem['mat_vals_buf'][0,0,0]=3
        self.mem.update(snapshot)


class DriverTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.arrays={'input_'+n:np.ones((25,40,extent),dtype=kind) for n,(extent,kind) in v.MATRIX.items()}
        cls.arrays['global_rhs_bits']=np.stack((np.arange(3000,dtype='f4'),-np.arange(3000,dtype='f4')),axis=1).view('u4')
        FakeRuntime.source=cls.arrays

    def setUp(self):FakeRuntime.fault=None

    def session(self,root):
        return d.run_session(Path('fake-build'),self.arrays,root,lambda:(FakeRuntime,Kind,Order))

    def test_complete_four_call_protocol_only(self):
        with tempfile.TemporaryDirectory() as tmp:
            result=self.session(Path(tmp))
            self.assertEqual(result['status'],'PASS_FULL3000_MIXED_PROTOCOL_ONLY')
            self.assertTrue(result['numerical_audit_required'])
            self.assertEqual(FakeRuntime.last.launches,[1,2,3,4])
            self.assertTrue(FakeRuntime.last.stopped)
            self.assertNotIn('x_tx_buf',FakeRuntime.last.upload_names)
            cap=json.loads((Path(tmp)/'capture.json').read_text())
            self.assertEqual(len(cap['records']),6)
            self.assertTrue(all(r['complete'] for r in cap['records']))

    def test_error_stops_without_later_calls(self):
        FakeRuntime.fault='bad_clock'
        with tempfile.TemporaryDirectory() as tmp:
            with self.assertRaisesRegex(ValueError,'Same-root'):
                self.session(Path(tmp))
            self.assertEqual(FakeRuntime.last.launches,[1,2])
            self.assertTrue(FakeRuntime.last.stopped)
            self.assertTrue((Path(tmp)/'raw/call-2.npz').is_file())

    def test_final_matrix_corruption_preserved(self):
        FakeRuntime.fault='bad_last_matrix'
        with tempfile.TemporaryDirectory() as tmp:
            with self.assertRaisesRegex(ValueError,'Matrix echo'):
                self.session(Path(tmp))
            self.assertTrue(FakeRuntime.last.stopped)
            self.assertTrue((Path(tmp)/'raw/final-matrix-partial.npz').is_file())

    def test_wire_coordinates(self):
        for kind in ('u2','u4','f4'):
            a=np.arange(25*40*3).reshape(25,40,3).astype(kind)
            wire=d.to_wire(a)
            for y,x,lane in ((0,0,0),(24,39,2),(7,19,1)):
                self.assertEqual(wire[y+25*x+1000*lane],a[y,x,lane])
            self.assertTrue(np.array_equal(d.from_wire(wire,3),a))


if __name__=='__main__':unittest.main(verbosity=2)
