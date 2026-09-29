"""Fake runtime, exact old fixture, and independent row-to-column mapping only."""
from pathlib import Path
import argparse,contextlib,importlib.util,io,json,unittest
import numpy as np

ROOT=Path(__file__).resolve().parents[1]
spec=importlib.util.spec_from_file_location('row_owned_native_driver',ROOT/'simulator_driver.py')
d=importlib.util.module_from_spec(spec);spec.loader.exec_module(d)
OUT=None

def wire(a):
    a=np.asarray(a);result=np.empty(a.size,dtype='u4' if a.dtype==np.dtype('u2') else a.dtype)
    for y in range(8):
        for x in range(8):result[y+8*x::64]=a[y,x]
    return result

def unpack(w,n):
    result=np.empty((8,8,n),dtype=w.dtype)
    for y in range(8):
        for x in range(8):result[y,x]=w[y+8*x::64]
    return result

def owned(arrays,label):
    result=np.empty((8,8,3),dtype='u4');rhs=int(label=='t')
    for y in range(8):
        for x in range(8):
            for lane in range(3):result[y,x,lane]=arrays['global_rhs_bits'][24*y+3*x+lane,rhs]
    return result

def golden(epoch,mode,arrays,label):
    out={name:np.zeros((8,8,n),dtype=kind) for name,(n,kind) in d.TIMING_SPEC.items()}
    row=owned(arrays,label)
    out['y_local_buf'][:]=arrays['reference64'][:,int(label=='t')].astype('f4').reshape(8,8,3) if mode else -12345.25
    out['x_tx_buf'][:]=np.float32(-12345.25);out['transpose_received'][:]=np.uint32(0xdeadbeef)
    for y in range(8):
        for x in range(8):
            isroot=int((x,y)==(7,7));offdiag=int(x!=y)
            out['wrapper_status'][y,x]=[1,epoch,2,0,isroot,isroot,1,1,1,mode,epoch,epoch]
            out['body_status'][y,x]=[1,mode,mode,mode]
            out['precheck_result'][y,x]=[epoch,mode,0]
            for name in ('ready_result','done_result','transpose_init_result'):out[name][y,x]=[64,64*epoch,0]
            out['transpose_status'][y,x]=[epoch,mode,1,2*mode,offdiag*mode,offdiag*mode,
                (1-offdiag)*mode,offdiag*mode,3*mode,2*offdiag*mode,0,mode]
            if mode:
                out['transpose_phase_results'][y,x]=[28,28,0,28,28,0]
                out['x_tx_buf'][y,x]=row[x,y].view('f4')
                if offdiag:out['transpose_received'][y,x]=np.r_[np.uint32((epoch<<16)|(y+8*x)),row[x,y]]
    out['time_words'][7,7]=[65535,65535,1,0,0,2]
    return out

class Tests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.meta,cls.arrays=d.load_fixture(ROOT/'host/evidence-v1/manifest.json',ROOT/'host/evidence-v1/arrays.npz')

    def fake(self,fault=None):
        test=self
        class Runtime:
            latest=None
            def __init__(self,*args,**kwargs):
                Runtime.latest=self;self.state={};self.epoch=0;self.stops=0;self.launches=[];self.reads={};self.uploads=[]
                test.assertEqual(kwargs,{'suppress_simfab_trace':True})
            def get_id(self,name):
                test.assertIn(name,set(d.MATRIX)|set(d.TIMING_SPEC)|{'run_config','row_input_bits'});return name
            def load(self):pass
            def run(self):pass
            def stop(self):
                self.stops+=1
                if fault=='stop':raise RuntimeError('injected stop')
            def params(self,name,coords,params):
                if name in d.MATRIX:n,kind=d.MATRIX[name]
                elif name=='run_config':n,kind=2,'u4'
                elif name=='row_input_bits':n,kind=3,'u4'
                else:n,kind=d.TIMING_SPEC[name]
                test.assertEqual(coords,(0,0,8,8,n))
                test.assertEqual(params,dict(streaming=False,data_type='16' if kind=='u2' else '32',order='COL',nonblock=False))
                return n,kind
            def memcpy_h2d(self,name,w,*coords,**params):
                test.assertNotEqual(name,'x_tx_buf','Expected native-layout input must never be uploaded')
                n,kind=self.params(name,coords,params);self.uploads.append((self.epoch,name))
                test.assertEqual(w.dtype,np.dtype('u4' if kind in ('u2','u4') else 'f4'))
                self.state[name]=unpack(w.copy(),n)
            def memcpy_d2h(self,w,name,*coords,**params):
                n,kind=self.params(name,coords,params);self.reads[name]=self.reads.get(name,0)+1
                test.assertTrue(np.all(w.view('u4')==0xffffffff),'Every D2H starts poisoned')
                if fault=='partial' and name=='transpose_received':w[0]=123;raise RuntimeError('injected partial D2H')
                if fault=='noop' and name=='transpose_status':return
                actual=self.state[name].copy()
                if fault=='row_before' and name=='row_input_bits' and self.reads[name]%2==1:actual.flat[0]^=1
                if fault=='row_after' and name=='row_input_bits' and self.reads[name]%2==0:actual.flat[0]^=1
                if fault=='native_x' and name=='x_tx_buf':actual.view('u4').flat[0]^=1
                if fault=='config' and name=='run_config' and self.epoch:actual.flat[0]^=1
                if fault=='matrix' and name=='mat_rows_buf' and self.epoch:actual.flat[0]^=1
                w[:]=wire(actual)
            def launch(self,name,**params):
                test.assertEqual(name,'start');test.assertEqual(params,dict(nonblock=False))
                self.epoch+=1;self.launches.append(name);epoch,mode,label=d.EPOCH_SEQUENCE[self.epoch-1]
                test.assertTrue(np.all(self.state['run_config']==[epoch,mode]))
                np.testing.assert_array_equal(self.state['row_input_bits'],owned(test.arrays,label))
                if fault=='launch':raise RuntimeError('injected launch')
                raw=golden(epoch,mode,test.arrays,label)
                if fault=='status':raw['transpose_status'][0,1,9]+=1
                if fault=='tag' and mode:raw['transpose_received'][0,1,0]^=1
                if fault=='packet' and mode:raw['transpose_received'][0,1,2]^=1
                if fault=='phase':raw['transpose_phase_results'][0,1,0]+=1
                if fault=='init':raw['transpose_init_result'][0,1,0]+=1
                if fault=='time':raw['time_words'][7,7,3:]=raw['time_words'][7,7,:3]
                if fault=='numerical' and mode:raw['y_local_buf'][0,0,0]=1e20
                if fault=='repeat' and epoch==4:raw['y_local_buf'].view('u4')[0,0,0]^=1
                self.state.update(raw)
        return lambda:(Runtime,type('D',(),{'MEMCPY_16BIT':'16','MEMCPY_32BIT':'32'}),type('O',(),{'COL_MAJOR':'COL'})),Runtime

    def test_all_192_transpose_entries_two_phases_and_no_output_transpose(self):
        for label in ('s','t'):
            actual=d.row_input_bits(self.arrays,label);np.testing.assert_array_equal(actual,owned(self.arrays,label))
            for y in range(8):
                for x in range(8):
                    np.testing.assert_array_equal(actual[x,y],self.arrays['input_x_'+label][y,x].view('u4'))
                    np.testing.assert_array_equal(self.arrays['native_y_global_ids'][y,x],np.arange(24*y+3*x,24*y+3*x+3))
        sends=[set(),set()];receives=[set(),set()]
        for y in range(8):
            for x in range(8):
                if x!=y:
                    phase=int(x>y);sends[phase].add((x,y));receives[phase].add((y,x))
        for phase in range(2):
            self.assertEqual(len(sends[phase]),28);self.assertEqual(len(receives[phase]),28);self.assertFalse(sends[phase]&receives[phase])
        self.assertEqual(len(sends[0]|sends[1]),56)
    def test_u32_full_bits_preserved_only_explicit_wire_mode(self):
        values=np.resize(np.array([0,0x80000000,0x3f800000,0xbf800000,0xdeadbeef,0xffffffff],dtype='u4'),(8,8,3))
        with self.assertRaises(ValueError):d.to_wire(values)
        np.testing.assert_array_equal(unpack(d.to_wire(values,full_u32=True),3),values)
        small=np.arange(192,dtype='u2').reshape(8,8,3)
        np.testing.assert_array_equal(d.to_wire(small),wire(small))
    def test_all_epoch_state_packet_bit_and_dyadic_gates(self):
        for epoch,mode,label in d.EPOCH_SEQUENCE:
            r=d.validate_epoch(golden(epoch,mode,self.arrays,label),self.arrays,epoch,mode,label)
            self.assertEqual(r['cycles'],1);self.assertEqual(r['transpose']['remote_messages'],56*mode)
            self.assertEqual(r['numerical'] is None,mode==0)
    def test_every_transpose_status_lane_and_packet_word_is_enforced(self):
        base=golden(2,1,self.arrays,'s')
        for y,x in ((0,0),(0,1),(1,0),(7,7)):
            for name in ('transpose_status','transpose_received','transpose_init_result','transpose_phase_results','x_tx_buf'):
                for i in range(base[name].shape[-1]):
                    raw={k:v.copy() for k,v in base.items()};raw[name].view('u4')[y,x,i]^=1
                    with self.assertRaises(ValueError):d.validate_epoch(raw,self.arrays,2,1,'s')
    def test_mode_zero_native_x_and_rx_stay_poison(self):
        for name in ('x_tx_buf','transpose_received','transpose_phase_results'):
            raw=golden(1,0,self.arrays,'s');raw[name].view('u4').flat[0]^=1
            with self.assertRaises(ValueError):d.validate_epoch(raw,self.arrays,1,0,'s')
    def test_nonroot_time_wrap_and_nonfinite_outputs_fail(self):
        for name,value in [('time_words',np.uint32(1)),('y_local_buf',np.float32(np.nan))]:
            raw=golden(2,1,self.arrays,'s');raw[name][0,0,0]=value
            with self.assertRaises(ValueError):d.validate_epoch(raw,self.arrays,2,1,'s')
        raw=golden(2,1,self.arrays,'s');raw['time_words'][7,7]=[10,0,0,9,0,0]
        with self.assertRaises(ValueError):d.validate_epoch(raw,self.arrays,2,1,'s')
    def test_full_session_inventory_host_upload_scope_and_stage_counts(self):
        out=OUT/'success';out.mkdir();loader,cls=self.fake();stages=io.StringIO()
        with contextlib.redirect_stderr(stages):result=d.run_session(Path('fake-build'),self.meta,self.arrays,out,loader)
        capture=json.loads((out/'capture.json').read_bytes())
        self.assertEqual(result['status'],'PASS_NATIVE_ROWOWNED_TIMING_SIX_EPOCHS');self.assertEqual(result['raw_record_count'],121)
        self.assertEqual(sum(np.prod(r['shape']) for r in capture['records']),92096)
        self.assertEqual(len(capture['operations']),149);self.assertEqual(len(stages.getvalue().splitlines()),306)
        self.assertEqual(cls.latest.launches,['start']*6);self.assertEqual(cls.latest.stops,1)
        self.assertNotIn('x_tx_buf',[name for _,name in cls.latest.uploads])
        self.assertEqual([name for _,name in cls.latest.uploads[10:]],['run_config','row_input_bits']*6)
        launches=[i for i,o in enumerate(capture['operations']) if o['operation']=='launch']
        for i in launches:
            self.assertEqual(capture['operations'][i-1]['symbol'],'row_input_bits')
            self.assertEqual(capture['operations'][i-1]['operation'],'d2h')
            self.assertTrue(all(o['operation']=='d2h' for o in capture['operations'][i+1:i+14]))
    def test_failure_stops_once_and_keeps_partial_poison(self):
        for fault in ('row_before','row_after','native_x','config','matrix','status','tag','packet','phase','init','time','numerical','repeat','partial','noop','launch','stop'):
            with self.subTest(fault=fault):
                out=OUT/fault;out.mkdir();loader,cls=self.fake(fault)
                with self.assertRaises(Exception):d.run_session(Path('fake-build'),self.meta,self.arrays,out,loader)
                self.assertEqual(cls.latest.stops,1)
                self.assertLessEqual(len(cls.latest.launches),6 if fault in ('matrix','stop') else 4 if fault=='repeat' else 2)
                capture=json.loads((out/'capture.json').read_bytes())
                self.assertIsNotNone(capture['stop_error'] if fault=='stop' else capture['error'])
                if fault=='partial':
                    r=capture['records'][-1];self.assertFalse(r['complete'])
                    with np.load(out/r['file'],allow_pickle=False) as z:
                        w=wire(z['transpose_received']);self.assertEqual(w[0],123);self.assertTrue(np.all(w[1:]==0xffffffff))

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--output',type=Path,required=True);OUT=p.parse_args().output;OUT.mkdir()
    log=io.StringIO()
    with (OUT/'stages.txt').open('x') as f,contextlib.redirect_stderr(f):
        r=unittest.TextTestRunner(stream=log,verbosity=2).run(unittest.defaultTestLoader.loadTestsFromTestCase(Tests))
    with (OUT/'tests.txt').open('x') as f:f.write(log.getvalue())
    d.write_json(OUT/'result.json',dict(status='PASS' if r.wasSuccessful() else 'FAIL',tests=r.testsRun,failures=len(r.failures),errors=len(r.errors),
        driver_sha256=d.sha(ROOT/'simulator_driver.py'),test_sha256=d.sha(__file__),actual_sdk_calls=0,actual_ssh_calls=0,
        scope='Offline fake runtime and preserved authenticated fixture; actual source and device remain unqualified'))
    print(log.getvalue());raise SystemExit(0 if r.wasSuccessful() else 1)
