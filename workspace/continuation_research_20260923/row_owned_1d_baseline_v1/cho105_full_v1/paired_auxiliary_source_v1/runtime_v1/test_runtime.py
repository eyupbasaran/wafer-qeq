"""Mock SDK and synthetic terminal tests; no scientific or native execution."""
import importlib.util,json,tempfile,unittest
from pathlib import Path
from types import SimpleNamespace
import numpy as np
import contract as c
import driver,check_session,finalize,prepare_fixture,derive

def toy():
    path=Path(__file__).resolve().parents[1]/'test_audit_terminal.py'
    raw=c.read(path,20000);c.need(c.identity(raw)['sha256']=='a09249778038d19fb7853f7cb5a706eef7c552a4e615a9bc5eca6f583d2c499c','Pinned synthetic terminal source')
    import sys
    sys.path.insert(0,str(path.parent))
    spec=importlib.util.spec_from_file_location('ABI8_synthetic_fixture',path);m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)
    term,problem=m.fixture();fixture={'aux_input_bits':term['aux_input_bits'].reshape(5,7,6)}
    for n in c.PREFIX:
        e,k=c.TERMINAL[n];a=np.zeros((35,e),dtype=k);a[:,:term[n].shape[1]]=term[n];fixture[n]=a.reshape(5,7,e)
        term[n]=a
    terminal={n:term[n].reshape(5,7,e).copy() for n,(e,k) in c.TERMINAL.items()}
    return fixture,terminal,problem

class Fake:
    def __init__(self,fixture,terminal,fail=False):self.fixture=fixture;self.terminal=terminal;self.started=False;self.upload=None;self.fail=fail;self.starts=0;self.stops=0
    def get_id(self,n):return n
    def load(self):pass
    def run(self):pass
    def stop(self):self.stops+=1
    def launch(self,name,nonblock=False):
        if self.fail:raise RuntimeError('mock launch failure')
        self.starts+=1;self.started=True
    def memcpy_h2d(self,n,wire,x,y,w,h,e,**kwargs):self.upload=wire.reshape(h,w,e,order='F').copy()
    def memcpy_d2h(self,wire,n,x,y,w,h,e,**kwargs):
        if self.started:a=self.terminal[n]
        elif n in c.PREFIX:a=self.fixture[n]
        elif n=='aux_input_bits' and self.upload is not None:a=self.upload
        else:a=np.zeros((h,w,e),dtype=c.TERMINAL[n][1])
        wire[:]=a.astype('u4').ravel(order='F')
        if a.dtype==np.dtype('u2'):wire[:]|=np.uint32(0xaaaa0000)
    def loader(self):return (lambda *args,**kw:self),SimpleNamespace(MEMCPY_16BIT=16,MEMCPY_32BIT=32),SimpleNamespace(COL_MAJOR='F')

def provenance(fixture):return dict(candidate_manifest_sha256=c.CANDIDATE_SHA,compile_receipt_sha256='1'*64)

class Tests(unittest.TestCase):
    def test_source_derivative_bytes(self):
        for n,b in derive.outputs().items():self.assertEqual((derive.HERE/n).read_bytes(),b)
    def test_closed_scope_and_matrix_extent(self):
        self.assertEqual(len(c.PLAN),32);self.assertEqual(len(c.FINAL),21);self.assertEqual(c.H2D_WIRE_BYTES,840)
        self.assertNotIn('global_q',c.TERMINAL);self.assertEqual(c.TERMINAL['csr_values'][0],196)
        self.assertEqual({r['symbol'] for r in c.INITIAL}&set(c.PREFIX),set(c.PREFIX))
    def test_actual_input_only_source_read(self):
        a,p=prepare_fixture.source_arrays();self.assertEqual(a['aux_input_bits'].shape,(5,7,6));self.assertEqual(p['original_inputs']['sha256'],c.INPUT_SHA)
        self.assertEqual(a['csr_values'].shape,(5,7,196))
    def test_mock_complete_terminal_and_auditor(self):
        f,t,p=toy();fake=Fake(f,t)
        with tempfile.TemporaryDirectory() as tmp:
            out=Path(tmp);result=driver.run_session('mock-build',f,out,provenance(f),fake.loader)
            driver.write_json(out/'result.json',result)
            self.assertEqual(result['status'],'PASS_ABI8_TERMINAL_READBACK_ONLY');self.assertEqual(fake.starts,1);self.assertEqual(fake.stops,1)
            joined=finalize.audit_saved_output(out,{k:result['capture'][k] for k in ('bytes','sha256')},f,provenance(f),p)
            self.assertTrue(joined['native_endpoint_candidate_pending_custody']);self.assertFalse(joined['native_execution_proven'])
            self.assertTrue(joined['session']['complete_runtime_matrix_persistence_verified'])
            self.assertEqual(joined['numerical']['terminal']['all_collective_invocations'],23)
    def test_full_tail_corruption_rejected(self):
        f,t,p=toy();t['csr_values'][0,0,195]=np.float32(1).view('u4');fake=Fake(f,t)
        with tempfile.TemporaryDirectory() as tmp:
            out=Path(tmp);r=driver.run_session('mock',f,out,provenance(f),fake.loader);driver.write_json(out/'result.json',r)
            with self.assertRaises(ValueError):check_session.check_session(out,{k:r['capture'][k] for k in ('bytes','sha256')},f,provenance(f))
    def test_bad_upload_echo_prevents_start(self):
        f,t,p=toy();fake=Fake(f,t);old=fake.memcpy_h2d
        def wrong(*a,**k):old(*a,**k);fake.upload[0,0,0]^=np.uint32(1)
        fake.memcpy_h2d=wrong
        with tempfile.TemporaryDirectory() as tmp:
            r=driver.run_session('mock',f,Path(tmp),provenance(f),fake.loader);self.assertEqual(r['status'],'FAIL_ABI8_SESSION');self.assertEqual(fake.starts,0);self.assertEqual(fake.stops,1)
    def test_failure_stops_once_and_keeps_partial(self):
        f,t,p=toy();fake=Fake(f,t,True)
        with tempfile.TemporaryDirectory() as tmp:
            r=driver.run_session('mock',f,Path(tmp),provenance(f),fake.loader);self.assertEqual(r['status'],'FAIL_ABI8_SESSION');self.assertEqual(fake.stops,1);self.assertTrue((Path(tmp)/'capture.npz').exists())
    def test_width_order_roundtrip(self):
        for r in c.PLAN:
            a=np.arange(5*7*r['extent'],dtype='u4').reshape(5,7,r['extent']);wire=a.ravel(order='F').copy()
            if r['kind']=='u2':wire|=np.uint32(0xffff0000)
            np.testing.assert_array_equal(c.decode(wire,r),a.astype(r['kind']))

if __name__=='__main__':unittest.main(verbosity=2)
