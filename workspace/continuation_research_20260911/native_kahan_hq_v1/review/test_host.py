"""Synthetic-only host lifecycle/capture tests. No source arrays or H products."""
import contextlib
import importlib.util
import io
import json
from pathlib import Path
import tempfile
import unittest
import warnings
import zipfile
from unittest.mock import patch
import numpy as np

HERE=Path(__file__).resolve().parent
def module(name,path):
    spec=importlib.util.spec_from_file_location(name,path);m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m);return m
d=module('kahan_host_test_driver',HERE.parent/'simulator_driver.py')
audit=module('kahan_host_test_audit',HERE/'audit_saved.py')
builder=module('kahan_host_test_builder',HERE.parent/'host/build_fixture.py')

def synthetic():
    a={'input_'+n:np.zeros((8,8,e),dtype=k) for n,(e,k) in d.MATRIX.items()}
    a['input_local_nnz'][:]=7
    a['global_rhs_bits']=np.arange(576,dtype='f4').reshape(192,3).view('u4').copy()
    states={}
    for j,c in enumerate(('s','t','q')):
        p=np.empty((8,8,24,2),dtype='u4')
        for y in range(8):
            for x in range(8):
                p[y,x,:,0]=np.asarray(np.arange(24)+24*y+256*x+4096*j,dtype='f4').view('u4')
                p[y,x,:,1]=np.full(24,np.float32((x+1)/16),dtype='f4').view('u4')
        states[c+'_prefix_bits']=p;states[c+'_output_bits']=p[:,7,:,0].ravel().copy()
    return a,states

def make_raw(a,states,epoch,label):
    # Independent explicit fake-device ABI, not driver.validate_epoch output.
    r={n:np.zeros((8,8,e),dtype=k) for n,(e,k) in audit.OBS.items()}
    v=a['global_rhs_bits'][:,('s','t','q').index(label)];p=states[label+'_prefix_bits']
    r['prefix_bits'][:]=p.reshape(8,8,48);r['output_bits'][:]=states[label+'_output_bits'].reshape(8,8,3)
    for y in range(8):
        for x in range(8):
            r['run_config'][y,x]=epoch;r['row_input_bits'][y,x]=v[24*y+3*x:24*y+3*x+3]
            r['x_tx_buf'][y,x]=v[24*x+3*y:24*x+3*y+3].view('f4');r['q_column_bits'][y,x]=v[24*x:24*x+24]
            r['body_status'][y,x]=1
            root=int(x==7 and y==7);r['wrapper_status'][y,x]=[1,epoch,2,0,root,root,1,1,1,1,epoch,epoch]
            nz=int(a['input_local_nnz'][y,x,0])
            r['native_status'][y,x]=[epoch,1,1,255,1,y,7-y,1,1,1,1,int(x>0),1,nz,int(x<7),int(x<7),3,int(x>0),1,0,int(x>0),int(x<7),8,4*nz]
            remote=int(x!=y);r['transpose_status'][y,x]=[epoch,1,1,2,remote,remote,1-remote,remote,3,2*remote,0,1]
            r['transpose_received'][y,x]=audit.DEAD
            if remote:r['transpose_received'][y,x]=np.r_[(epoch<<16)|(8*x+y),v[24*x+3*y:24*x+3*y+3]]
            for n in ('ready_result','done_result','transpose_init_result','q_ready_result'):r[n][y,x]=[64,64*epoch,0]
            r['precheck_result'][y,x]=[epoch,1,0];r['transpose_phase_results'][y,x]=[28,28,0,28,28,0]
            r['carry_rx_bits'][y,x]=audit.DEAD;r['return_rx_bits'][y,x]=audit.DEAD
            if x>0:
                r['carry_rx_bits'][y,x,0]=(epoch<<16)|(1<<12)|(y<<8)|(x-1)
                r['carry_rx_bits'][y,x,1:25]=p[y,x-1,:,0];r['carry_rx_bits'][y,x,25:]=p[y,x-1,:,1]
            if x<7:
                r['return_rx_bits'][y,x,0]=(epoch<<16)|(2<<12)|(y<<8)|(x+1);r['return_rx_bits'][y,x,1:]=p[y,7,:,0]
    r['time_words'][7,7]=[100+epoch,1,0,500+epoch,1,0]
    r['q_ready_time_words'][7,7]=[200+epoch,1,0];r['q_ready_clock_status'][7,7]=1
    return r

class FakeSDK:
    a=None;states=None;failure=None;instances=[]
    def __init__(self,name,**kwargs):
        self.kwargs=kwargs;self.mem={n:np.zeros((8,8,e),dtype=k) for n,(e,k) in d.SPEC.items()}
        self.stops=0;self.launches=0;self.reads={};self.uploads=[];self.instances.append(self)
        if self.failure=='constructor':raise RuntimeError('synthetic constructor')
    def get_id(self,n):return n
    def load(self):
        if self.failure=='load':raise RuntimeError('synthetic load')
    def run(self):pass
    def stop(self):
        self.stops+=1
        if self.failure=='stop':raise RuntimeError('synthetic stop')
    def memcpy_h2d(self,n,wire,x,y,w,h,e,**params):
        assert (x,y,w,h)==(0,0,8,8) and params['nonblock'] is False
        assert params['streaming'] is False and params['order']=='col'
        kind=d.MATRIX[n][1] if n in d.MATRIX else d.SPEC[n][1]
        assert params['data_type']==('16' if kind=='u2' else '32')
        self.mem[n]=wire.reshape((8,8,e),order='F').copy();self.uploads.append(n)
    def memcpy_d2h(self,wire,n,x,y,w,h,e,**params):
        self.reads[n]=self.reads.get(n,0)+1
        if self.failure=='read' and n=='prefix_bits' and self.reads[n]==2:
            wire[0]=0;raise RuntimeError('synthetic partially written read')
        v=self.mem[n].copy()
        if n in d.MATRIX and d.MATRIX[n][1]=='u2':v |= np.uint32(0x12340000)
        wire[:]=v.ravel(order='F')
    def launch(self,n,nonblock):
        assert n=='start' and nonblock is False;self.launches+=1
        if self.failure=='launch':raise RuntimeError('synthetic launch')
        if self.failure=='noop':return
        epoch=int(self.mem['run_config'][0,0,0]);label=d.SEQUENCE[epoch-1]
        self.mem.update(make_raw(self.a,self.states,epoch,label))

class DataType:MEMCPY_16BIT='16';MEMCPY_32BIT='32'
class Order:COL_MAJOR='col'

def run_fake(path,a,states,failure=None):
    FakeSDK.a=a;FakeSDK.states=states;FakeSDK.failure=failure;FakeSDK.instances=[]
    with contextlib.redirect_stderr(io.StringIO()):
        return d.run_session(Path('synthetic-build'),a,path,lambda:(FakeSDK,DataType,Order))

class Tests(unittest.TestCase):
    def setUp(self):self.a,self.states=synthetic()

    def test_01_wire_full32_and_native16(self):
        for kind in ('u2','u4','f4'):
            a=np.arange(8*8*3,dtype=np.uint32).reshape(8,8,3).astype(kind)
            if kind=='u4':a|=np.uint32(0xf0000000)
            actual=d.from_wire(d.to_wire(a),3)
            self.assertTrue(d.equal(actual,a))
        with self.assertRaises(ValueError):d.to_wire(np.zeros((8,8,3),dtype='i4'))

    def test_02_input_only_extraction(self):
        source=dict(self.a,expected_secret=np.ones(2),reference=np.ones(2))
        a=builder.extract(source);self.assertEqual(set(a),set(self.a))
        for n in a:self.assertEqual(a[n].tobytes(),self.a[n].tobytes())
        source['global_rhs_bits']=source['global_rhs_bits'].view('i4')
        with self.assertRaises(ValueError):builder.extract(source)

    def test_03_six_call_actual_driver_capture_to_independent_audit(self):
        with tempfile.TemporaryDirectory() as tmp:
            stages=[];p=Path(tmp)
            with patch.object(d,'stage',lambda name,field=None:stages.append((name,field))):result=run_fake(p,self.a,self.states)
            d.write(p/'result.json',result)
            report=audit.check_capture(p,self.a,self.states)
            self.assertEqual((report['observation_words'],report['SDK_operations']),(225536,267))
            instance=FakeSDK.instances[0]
            self.assertEqual((len(FakeSDK.instances),instance.stops,instance.launches),(1,1,6))
            self.assertEqual(instance.kwargs,{'suppress_simfab_trace':True})
            self.assertNotIn('x_tx_buf',instance.uploads)
            self.assertEqual(len(stages),542)

    def test_04_every_observation_bit_and_dtype_mutation(self):
        raw=make_raw(self.a,self.states,1,'s');audit.check_epoch(raw,self.a,self.states,1,'s')
        for n in raw:
            with self.subTest(field=n):
                bad={k:v.copy() for k,v in raw.items()};bad[n].view('u4').flat[0]^=1
                with self.assertRaises(ValueError):audit.check_epoch(bad,self.a,self.states,1,'s')
                bad={**raw,n:raw[n].view('i4')}
                with self.assertRaises(ValueError):audit.check_epoch(bad,self.a,self.states,1,'s')
                bad={**raw,n:raw[n][:,:,:-1]}
                with self.assertRaises(ValueError):audit.check_epoch(bad,self.a,self.states,1,'s')

    def test_05_fieldmajor_prefix_swap_rejected(self):
        raw=make_raw(self.a,self.states,1,'s');p=self.states['s_prefix_bits']
        raw['prefix_bits']=np.concatenate((p[:,:,:,0],p[:,:,:,1]),axis=2)
        with self.assertRaisesRegex(ValueError,'prefix'):audit.check_epoch(raw,self.a,self.states,1,'s')

    def test_06_packet_payload_and_boundary_reset(self):
        for name,index in [('carry_rx_bits',(2,3,25)),('return_rx_bits',(2,3,1)),('carry_rx_bits',(2,0,4)),('return_rx_bits',(2,7,3))]:
            r=make_raw(self.a,self.states,1,'s');r[name][index]^=1
            with self.assertRaises(ValueError):audit.check_epoch(r,self.a,self.states,1,'s')

    def test_07_failed_read_preserves_completed_and_partial(self):
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp)
            with self.assertRaises(RuntimeError):run_fake(p,self.a,self.states,'read')
            cap=json.loads((p/'capture.json').read_bytes())
            self.assertIsNotNone(cap['error']);self.assertTrue(any(not r['complete'] for r in cap['records']))
            self.assertEqual((FakeSDK.instances[0].stops,FakeSDK.instances[0].launches),(1,1))

    def test_08_load_launch_stop_and_noop_fail_closed(self):
        for failure in ('load','launch','stop','noop'):
            with self.subTest(failure=failure),tempfile.TemporaryDirectory() as tmp:
                p=Path(tmp)
                with self.assertRaises((RuntimeError,ValueError)):run_fake(p,self.a,self.states,failure)
                cap=json.loads((p/'capture.json').read_bytes())
                self.assertTrue(cap['error'] is not None or cap['stop_error'] is not None)
                self.assertEqual(FakeSDK.instances[0].stops,1)
                if failure!='stop':self.assertLessEqual(FakeSDK.instances[0].launches,1)

    def test_09_constructor_receipt_failure_still_stops(self):
        def stage(name,field=None):
            if name=='constructor_end':raise RuntimeError('synthetic receipt failure')
        with tempfile.TemporaryDirectory() as tmp,patch.object(d,'stage',stage):
            with self.assertRaises(RuntimeError):run_fake(Path(tmp),self.a,self.states)
            self.assertEqual(FakeSDK.instances[0].stops,1)

    def test_10_parameter_int_string_normalization_not_float_bool(self):
        d.check_params(d.PARAMS);d.check_params({k:str(v) for k,v in d.PARAMS.items()})
        for changed in (dict(d.PARAMS,nrows=192.0),dict(d.PARAMS,nrows=True),dict(d.PARAMS,nrows='0192'),dict(d.PARAMS,extra=1)):
            with self.assertRaises(ValueError):d.check_params(changed)

    def test_11_unknown_fields_and_split_clock(self):
        r=make_raw(self.a,self.states,1,'s')
        with self.assertRaises(ValueError):audit.check_epoch(dict(r,extra=np.zeros(1)),self.a,self.states,1,'s')
        r['q_ready_time_words'][7,7]=r['time_words'][7,7,3:]
        with self.assertRaises(ValueError):audit.check_epoch(r,self.a,self.states,1,'s')

    def test_12_operation_and_capture_closure(self):
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp);result=run_fake(p,self.a,self.states);d.write(p/'result.json',result)
            cp=p/'capture.json';cap=json.loads(cp.read_bytes());cap['operations'][-1]['symbol']='unexpected'
            cp.write_text(json.dumps(cap),encoding='utf8')
            with self.assertRaises(ValueError):audit.check_capture(p,self.a,self.states)
            cap['operations'][-1]['symbol']='local_nnz_rows';cp.write_text(json.dumps(cap),encoding='utf8')
            (p/'partial.json').write_text('{}')
            with self.assertRaises(ValueError):audit.check_capture(p,self.a,self.states)

    def test_13_duplicate_npz_member(self):
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp)/'duplicate.npz';b=io.BytesIO();np.save(b,np.zeros(1,dtype='u4'))
            with warnings.catch_warnings():
                warnings.simplefilter('ignore')
                with zipfile.ZipFile(p,'w') as z:
                    z.writestr('a.npy',b.getvalue());z.writestr('a.npy',b.getvalue())
            with self.assertRaises(ValueError):audit.npz(p)

    def test_14_authorized_real_input_evidence_binding_zero_H(self):
        # Parent authorized this read-only qualification separately: it loads
        # already saved inputs/prefixes and compares custody/bytes, never Hq.
        a,states=audit.inputs(HERE.parent/'host/evidence-v1')
        self.assertEqual(len(a),10);self.assertEqual(len(states),6)

if __name__=='__main__':unittest.main(verbosity=2)
