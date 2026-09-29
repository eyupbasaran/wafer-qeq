"""Local fake-runtime controls; never imports SDK or starts a process."""
import contextlib,datetime,hashlib,importlib.util,io,json,unittest
from pathlib import Path
from types import SimpleNamespace
import numpy as np

HERE=Path(__file__).resolve().parent;CASE=HERE.parent
spec=importlib.util.spec_from_file_location('scalar_driver',CASE/'simulator_driver.py');d=importlib.util.module_from_spec(spec);spec.loader.exec_module(d)
META,A=d.load_fixture(HERE/'evidence-v2/manifest.json',HERE/'evidence-v2/arrays.npz')
OUT=HERE/('driver-tests-'+datetime.datetime.now(datetime.timezone.utc).strftime('%Y%m%dT%H%M%S%fZ'));OUT.mkdir()

def raw_epoch(epoch,mode,label):
    r={k:A[f'epoch_{epoch:02d}_'+k].copy() for k in META['d2h_spec'] if k!='time_words'}
    t=np.zeros((8,8,6),dtype='u4');t[7,7]=[100+epoch,0,0,1000+100*mode+epoch,0,0];r['time_words']=t
    return r

class Fake:
    instance=None;corrupt=None;stop_bad=False
    def __init__(self,build,**kw):
        assert kw==dict(suppress_simfab_trace=True);Fake.instance=self;self.mem={};self.calls=0;self.stops=0
    def get_id(self,k):return k
    def load(self):pass
    def run(self):pass
    def stop(self):
        self.stops+=1
        if self.stop_bad:raise RuntimeError('synthetic stop failure')
    def memcpy_h2d(self,k,w,x,y,width,height,n,**kw):
        assert (x,y,width,height)==(0,0,8,8);assert kw==dict(streaming=False,data_type=32,order='F',nonblock=False)
        self.mem[k]=w.reshape(8,8,n,order='F').copy()
    def memcpy_d2h(self,w,k,x,y,width,height,n,**kw):
        v=self.mem[k].copy()
        if self.corrupt==k:v.flat[0]=np.array([0x7f800000],dtype='u4').view(v.dtype)[0]
        w[:]=v.ravel(order='F')
    def launch(self,k,nonblock):
        assert k=='start' and nonblock is False;self.calls+=1
        epoch,mode,label=d.SEQUENCE[self.calls-1]
        assert np.array_equal(self.mem['run_config'],A[f'epoch_{epoch:02d}_run_config'])
        assert np.array_equal(self.mem['owned_bits'],A['input_owned_'+label])
        self.mem.update(raw_epoch(epoch,mode,label))

def loader():return Fake,SimpleNamespace(MEMCPY_32BIT=32),SimpleNamespace(COL_MAJOR='F')

class Tests(unittest.TestCase):
    def setUp(self):Fake.corrupt=None;Fake.stop_bad=False
    def test_complete_six_epoch_protocol(self):
        target=OUT/'success';target.mkdir();stream=io.StringIO()
        with contextlib.redirect_stderr(stream):r=d.run_session(Path('fake'),META,A,target,loader)
        self.assertEqual(r['status'],'PASS_SCALAR_CUSTOM_SIX_EPOCHS');self.assertEqual(r['raw_record_count'],138)
        self.assertEqual(r['output_scalars'],768);self.assertEqual(Fake.instance.calls,6);self.assertEqual(Fake.instance.stops,1)
        c=json.loads((target/'capture.json').read_text());self.assertEqual(len(c['operations']),168)
        self.assertTrue(all(q['status']=='completed' for q in c['operations']))
        self.assertEqual(len(stream.getvalue().splitlines()),344)
        # Two static echoes:2*64*484. Six epochs:(15 outputs=211 words
        # plus5 dynamic words echoed before and after)*64 each.
        total=sum(np.prod(r['shape']) for r in c['records']);self.assertEqual(total,146816)
    def test_every_exact_state_field_rejects_corruption(self):
        for epoch,mode,label in d.SEQUENCE:
            for k in META['d2h_spec']:
                if k in ('kernel_output','time_words'):continue
                r=raw_epoch(epoch,mode,label);r[k].view('u4').flat[0]^=1
                with self.subTest(epoch=epoch,field=k),self.assertRaises(ValueError):d.validate(r,META,A,epoch,mode,label)
    def test_output_rejects_nonfinite_large_error_and_subnormal(self):
        for v in (np.float32('nan'),np.float32('inf'),np.float32(1e30),np.nextafter(np.float32(0),np.float32(1))):
            r=raw_epoch(2,1,'s');r['kernel_output'][0,0,0]=v
            with self.subTest(value=str(v)),self.assertRaises(ValueError):d.validate(r,META,A,2,1,'s')
    def test_noop_must_preserve_sentinel(self):
        r=raw_epoch(1,0,'s');r['kernel_output'][0,0,0]=0
        with self.assertRaises(ValueError):d.validate(r,META,A,1,0,'s')
    def test_timestamp_boundaries_and_nonroot(self):
        self.assertEqual(d.timestamp(np.array([65535,65535,65535],dtype='u4')),2**48-1)
        for w in (np.array([65536,0,0],dtype='u4'),np.zeros(3,dtype='f4')):
            with self.assertRaises(ValueError):d.timestamp(w)
        r=raw_epoch(2,1,'s');r['time_words'][0,0,0]=1
        with self.assertRaises(ValueError):d.validate(r,META,A,2,1,'s')
        r=raw_epoch(2,1,'s');r['time_words'][7,7,3:]=r['time_words'][7,7,:3]
        with self.assertRaises(ValueError):d.validate(r,META,A,2,1,'s')
    def test_initial_echo_failure_prevents_calls(self):
        Fake.corrupt='csr_value_bits';target=OUT/'bad-input';target.mkdir()
        with contextlib.redirect_stderr(io.StringIO()),self.assertRaises(ValueError):d.run_session(Path('fake'),META,A,target,loader)
        self.assertEqual(Fake.instance.calls,0);self.assertEqual(Fake.instance.stops,1)
        self.assertIsNotNone(json.loads((target/'capture.json').read_text())['error'])
    def test_stop_error_is_not_success(self):
        Fake.stop_bad=True;target=OUT/'bad-stop';target.mkdir()
        with contextlib.redirect_stderr(io.StringIO()),self.assertRaises(RuntimeError):d.run_session(Path('fake'),META,A,target,loader)
        self.assertEqual(Fake.instance.calls,6);self.assertEqual(Fake.instance.stops,1)
        self.assertIsNotNone(json.loads((target/'capture.json').read_text())['stop_error'])
    def test_missing_or_wrong_dtype_readback_rejected(self):
        r=raw_epoch(2,1,'s');r.pop('halo_seen')
        with self.assertRaises(ValueError):d.validate(r,META,A,2,1,'s')
        r=raw_epoch(2,1,'s');r['status']=r['status'].astype('i4')
        with self.assertRaises(ValueError):d.validate(r,META,A,2,1,'s')

if __name__=='__main__':
    output=io.StringIO();result=unittest.TextTestRunner(stream=output,verbosity=2).run(unittest.defaultTestLoader.loadTestsFromTestCase(Tests))
    with (OUT/'tests.txt').open('x') as f:f.write(output.getvalue())
    with (OUT/'result.json').open('x') as f:json.dump(dict(status='PASS' if result.wasSuccessful() else 'FAIL',tests=result.testsRun,
        failures=len(result.failures),errors=len(result.errors),driver_sha256=d.sha(CASE/'simulator_driver.py'),test_sha256=d.sha(Path(__file__)),scope='Mocked runtime only'),f,indent=2)
    print(output.getvalue());raise SystemExit(0 if result.wasSuccessful() else 2)
