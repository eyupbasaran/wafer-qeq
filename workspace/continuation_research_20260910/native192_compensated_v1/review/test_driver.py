"""Fake SDK tests only; fabricate protocol words, never device arithmetic."""
import time
START=time.perf_counter()
import argparse
import contextlib
import io
import json
from pathlib import Path
import sys
import unittest
import numpy as np
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
import simulator_driver as d
OUT=None

def wire(a):
    a=np.asarray(a);out=np.empty(a.size,dtype='u4' if a.dtype==np.dtype('u2') else a.dtype)
    for y in range(8):
        for x in range(8):out[y+8*x::64]=a[y,x]
    return out

def unpack(w,n):
    out=np.empty((8,8,n),dtype=w.dtype)
    for y in range(8):
        for x in range(8):out[y,x]=w[y+8*x::64]
    return out

def golden(a,epoch,work,mode,label):
    out={k:np.zeros((8,8,n),dtype=t) for k,(n,t) in d.SPEC.items()}
    for k in ('directional_history','owner_arrivals','owner_final_state','transpose_received'):out[k][:]=d.POISON
    rhs=d.LABELS.index(label);row=a['global_rhs_bits'][:,rhs].reshape(8,8,3)
    out['x_tx_buf'][:]=row.transpose(1,0,2).view('f4') if work else -12345.25
    out['y_local_buf'][:]=a['reference64'][:,rhs].astype('f4').reshape(8,8,3) if work else -12345.25
    for y in range(8):
        for x in range(8):
            root=int((x,y)==(7,7));off=int(x!=y)
            out['wrapper_status'][y,x]=[1,epoch,2,0,root,root,1,1,1,work,epoch,epoch]
            out['body_status'][y,x]=[1,work,work,work]
            out['precheck_result'][y,x]=[epoch,work+2*mode,0]
            for k in ('ready_result','done_result','transpose_init_result'):out[k][y,x]=[64,64*epoch,0]
            out['transpose_status'][y,x]=[epoch,work,1,2*work,off*work,off*work,(1-off)*work,off*work,3*work,2*off*work,0,work]
            out['arithmetic_status'][y,x,1]=1
            if work:
                out['transpose_phase_results'][y,x]=[28,28,0,28,28,0]
                if off:out['transpose_received'][y,x]=np.r_[np.uint32((epoch<<16)|(y+8*x)),row[x,y]]
                # These fake words test the driver ABI only, not stage replay.
                out['arithmetic_status'][y,x]=[mode,1,1,int(a['input_local_nnz'][y,x,0]),0,int(a['input_local_nnz_rows'][y,x,0]),0,1,1,0,1,0]
    out['time_words'][7,7]=[65535,65535,1,0,0,2]
    return out

class Tests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        path=ROOT/'host/evidence-v1/manifest.json'
        cls.meta,cls.a=d.load_fixture(path,path.parent/'arrays.npz',d.sha(path))
    def fake(self,fault=None):
        test=self
        class Runtime:
            latest=None
            def __init__(self,*args,**kw):
                Runtime.latest=self;self.data={};self.n=0;self.stops=0;self.uploads=[]
                test.assertEqual(kw,{'suppress_simfab_trace':True})
            def get_id(self,n):return n
            def load(self):pass
            def run(self):pass
            def stop(self):self.stops+=1
            def check(self,name,coords,kw):
                n,t=d.MATRIX.get(name,d.SPEC.get(name,(3,'u4')))
                test.assertEqual(coords,(0,0,8,8,n))
                test.assertEqual(kw,dict(streaming=False,data_type='16' if t=='u2' else '32',order='COL',nonblock=False))
                return n
            def memcpy_h2d(self,name,w,*coords,**kw):
                n=self.check(name,coords,kw);test.assertNotEqual(name,'x_tx_buf')
                self.uploads.append(name);self.data[name]=unpack(w.copy(),n)
            def memcpy_d2h(self,w,name,*coords,**kw):
                self.check(name,coords,kw);test.assertTrue(np.all(w.view('u4')==0xffffffff))
                if fault=='partial' and name=='owner_arrivals':w[0]=123;raise RuntimeError('partial')
                if fault=='noop' and name=='arithmetic_status':return
                a=self.data[name].copy()
                if fault=='upper32' and name=='row_input_bits':a.flat[0]^=0x10000
                w[:]=wire(a)
            def launch(self,name,**kw):
                self.n+=1;ep,work,mode,label=d.SEQUENCE[self.n-1]
                test.assertEqual(name,'start');test.assertEqual(kw,{'nonblock':False})
                test.assertTrue(np.all(self.data['run_config']==[ep,work,mode]))
                raw=golden(test.a,ep,work,mode,label)
                if fault=='mode' and work:raw['precheck_result'][0,0,1]=work
                if fault=='repeat' and ep==8:raw['y_local_buf'].view('u4')[0,0,0]^=1
                if fault=='status' and work:raw['arithmetic_status'][0,0,9]=1
                self.data.update(raw)
        return lambda:(Runtime,type('T',(),{'MEMCPY_16BIT':'16','MEMCPY_32BIT':'32'}),type('O',(),{'COL_MAJOR':'COL'})),Runtime
    def test_all_ten_protocol_epochs(self):
        for args in d.SEQUENCE:
            ep,work,mode,label=args
            v=d.validate_epoch(golden(self.a,*args),self.a,*args)
            self.assertEqual(v['cycles'],1);self.assertEqual(v['accuracy'] is None,work==0)
    def test_three_labels_and_exact32_wire(self):
        for j,label in enumerate(d.LABELS):
            np.testing.assert_array_equal(d.row_input(self.a,label).ravel(),self.a['global_rhs_bits'][:,j])
        words=np.resize(np.array([0,0x80000000,0xbf800000,0xffffffff],dtype='u4'),(8,8,3))
        np.testing.assert_array_equal(unpack(d.base.to_wire(words,True),3),words)
        with self.assertRaises(ValueError):d.base.to_wire(words)
    def test_required_new_status_fields(self):
        for f in (0,1,2,3,5,7,9,10,11):
            raw=golden(self.a,3,1,1,'s');raw['arithmetic_status'][0,0,f]+=1
            with self.assertRaises(ValueError):d.validate_epoch(raw,self.a,3,1,1,'s')
        for name in d.OBS:
            raw=golden(self.a,1,0,0,'s');raw[name].view('u4').flat[0]^=1
            with self.assertRaises(ValueError):d.validate_epoch(raw,self.a,1,0,0,'s')
    def test_success_and_bounded_failures(self):
        for fault in (None,'partial','noop','upper32','mode','repeat','status'):
            out=OUT/str(fault);out.mkdir();loader,cls=self.fake(fault)
            with contextlib.redirect_stderr(io.StringIO()):
                if fault:
                    with self.assertRaises(Exception):d.run_session(Path('fake'),self.a,out,loader)
                else:
                    r=d.run_session(Path('fake'),self.a,out,loader)
                    self.assertEqual(r['entrypoint_calls'],10);self.assertEqual(r['scalar_calls'],8)
            self.assertEqual(cls.latest.stops,1);self.assertLessEqual(cls.latest.n,10)
            self.assertNotIn('x_tx_buf',cls.latest.uploads)
            capture=json.loads((out/'capture.json').read_text())
            if fault=='partial':
                last=capture['records'][-1];self.assertFalse(last['complete'])
                with np.load(out/last['file']) as z:w=wire(z['owner_arrivals'])
                self.assertEqual(w[0],123);self.assertTrue(np.all(w[1:]==0xffffffff))

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--output',type=Path,required=True);OUT=p.parse_args().output;OUT.mkdir()
    stream=io.StringIO();r=unittest.TextTestRunner(stream=stream,verbosity=2).run(unittest.defaultTestLoader.loadTestsFromTestCase(Tests))
    with (OUT/'tests.txt').open('x') as f:f.write(stream.getvalue())
    result=dict(status='PASS' if r.wasSuccessful() else 'FAIL',tests=r.testsRun,failures=len(r.failures),errors=len(r.errors),
        wall_seconds=time.perf_counter()-START,cpu_seconds=time.process_time(),real_sdk_calls=0,real_matrix_products=0,scope='Fake protocol/readback tests only')
    with (OUT/'result.json').open('x') as f:json.dump(result,f,indent=2)
    print(stream.getvalue());print(json.dumps(result));raise SystemExit(0 if r.wasSuccessful() else 2)
