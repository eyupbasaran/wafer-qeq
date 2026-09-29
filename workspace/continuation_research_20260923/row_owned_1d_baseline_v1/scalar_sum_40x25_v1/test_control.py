"""Tiny source, exact-reduction and fake-SDK tests; no native operation."""
import contextlib
import io
import json
from pathlib import Path
import tempfile
import unittest
import numpy as np
import contract as c
import driver as d
import prepare as p


def captured():
    replay=c.oracle(p.ORACLE);a={name:np.zeros((25,40,e),dtype='u4') for name,e in c.FULL.items()}
    a['input_bits']=c.fixture();a['input_echo_bits']=c.fixture();a['output_bits'].fill(c.POISON)
    words=c.expected_words(c.fixture(),replay)
    for row in c.SEQUENCE:
        i,w=row['case'],row['width']
        a['output_bits'][:,:,3*i:3*i+w]=words[:w]
        a['case_status'][:,:,4*i:4*i+4]=[w,1,1,w]
        for name in ('ready_results','done_results'):
            a[name][:,:,3*i:3*i+3]=np.asarray([1000.,1000.*(i+1),0.],dtype='f4').view('u4')
    a['precheck_result'][:]=np.asarray([1.,1.,0.],dtype='f4').view('u4')
    a['status'][:]=[1,1,4,0,37,37,12,12,12,12,12,0,0,0,0,1];a['status'][-1,-1,11:15]=12
    for name,delta in (('body_time',100),('wrapper_time',0)):
        a[name]=np.zeros(72,dtype='u2')
        for i in range(12):
            a[name][6*i]=1000+1000*i+delta
            a[name][6*i+3]=1000+1000*i+(700 if name=='body_time' else 800)
    return a


class FakeTypes:
    MEMCPY_16BIT='u16';MEMCPY_32BIT='u32';COL_MAJOR='F'


class FakeSdk:
    error_at=None;instances=[]
    def __init__(self,*args,**kwargs):
        self.ops=[];self.started=False;self.input=np.zeros((25,40,3),dtype='u4');self.expected=captured()
        self.__class__.instances.append(self);self.do('constructor')
    def do(self,name):
        self.ops.append(name)
        if name==self.error_at:raise RuntimeError('synthetic '+name)
    def load(self):self.do('load')
    def run(self):self.do('run')
    def stop(self):self.do('stop')
    def get_id(self,name):return name
    def memcpy_h2d(self,name,wire,x,y,w,h,e,**kwargs):
        self.do('h2d');assert(name,x,y,w,h,e)==('input_bits',0,0,40,25,3)
        self.input=wire.reshape((h,w,e),order='F').copy()
    def launch(self,name,**kwargs):
        self.do('launch');assert name=='start' and not self.started
        assert np.array_equal(self.input,c.fixture());self.started=True
    def memcpy_d2h(self,wire,name,x,y,w,h,e,**kwargs):
        self.do('d2h')
        if not self.started:
            source=self.input if name=='input_bits' else np.zeros((h,w,e),dtype='u4')
        else:source=self.expected[name]
        wire[:]=source.astype('u4').ravel(order='F')


class Tests(unittest.TestCase):
    def setUp(self):FakeSdk.instances=[];FakeSdk.error_at=None

    def test_source_pins_and_package(self):
        files=p.packet();m=json.loads(files['manifest.json'])
        self.assertEqual(len(m['sources']),4)
        for name,pin in p.PINS.items():self.assertEqual(c.identity(files['source/'+name])['sha256'],pin)
        self.assertEqual(m['body_collectives'],12);self.assertEqual(m['total_collectives'],37)
        self.assertEqual([r['case'] for r in m['sequence'] if r['warmup']],[0,4,8])
        self.assertFalse(m['native_fit_proven'])

    def test_source_lifecycle(self):
        text=(p.HERE/'kernel.csl').read_text()
        self.assertEqual(text.count('sys_mod.unblock_cmd_stream();'),1)
        self.assertIn('reduce_mod.allreduce(@as(i16, width()), &work',text)
        self.assertIn('work[j] = @bitcast(f32, input_bits[j])',text)
        self.assertLess(text.index('stamp(&body_time, 6*case_index);'),text.index('reduce_mod.allreduce(@as(i16, width())'))
        callback=text.split('fn barrier_done() void {',1)[1]
        self.assertLess(callback.index('stamp(&body_time, 6*case_index+3)'),callback.index('status[5] += 1'))
        self.assertIn('status[4] != 37 or status[5] != 37',text)
        self.assertNotIn('SdkRuntime',text);self.assertNotIn('initialization_module',text)

    def test_fixture_and_association(self):
        x=c.fixture();self.assertEqual(x.shape,(25,40,3));self.assertEqual(x.dtype,np.dtype('u4'))
        replay=c.oracle(p.ORACLE);words=c.expected_words(x,replay)
        naive=np.float32(0)
        for v in x[:,:,2].copy().view('f4').ravel():naive=np.float32(naive+v)
        self.assertNotEqual(int(np.asarray([naive],dtype='f4').view('u4')[0]),int(words[2]))

    def test_all_arrays_and_timing(self):
        result=c.check(captured(),c.oracle(p.ORACLE))
        self.assertEqual(len(result['samples']),12);self.assertEqual(len(result['measured_summary']),3)
        self.assertEqual(result['measured_summary'][1]['timed_body_cycles'],[600,600,600])
        self.assertFalse(result['native_execution_proven']);self.assertFalse(result['QEq_speedup_claimed'])

    def test_faults_fail_closed(self):
        original=captured();replay=c.oracle(p.ORACLE)
        mutations=[('input_bits',(0,0,0)),('input_echo_bits',(0,0,0)),('output_bits',(1,2,0)),
                   ('output_bits',(1,2,2)),('case_status',(0,0,1)),('status',(0,0,3)),
                   ('ready_results',(0,0,4)),('done_results',(0,0,4)),('precheck_result',(0,0,0))]
        for name,index in mutations:
            a={k:v.copy() for k,v in original.items()};a[name][index]^=np.uint32(1)
            with self.subTest(name=name,index=index):
                with self.assertRaises(ValueError):c.check(a,replay)
        a={k:v.copy() for k,v in original.items()};a['body_time'][3]=a['body_time'][0]
        with self.assertRaises(ValueError):c.check(a,replay)

    def test_one_cold_mock_session(self):
        with tempfile.TemporaryDirectory() as td,contextlib.redirect_stdout(io.StringIO()):
            result=d.run_session('mock-build',Path(td),dict(mock=True),lambda:(FakeSdk,FakeTypes,FakeTypes))
            self.assertEqual(result['status'],'PASS_SUM_SESSION_READBACK_ONLY')
            self.assertEqual(result['counters'],dict(constructors=1,loads=1,runs=1,h2d=1,starts=1,d2h=13,stops=1))
            raw=json.loads((Path(td)/'session.json').read_text());self.assertEqual(len(raw['records']),13)
            with np.load(Path(td)/'capture.npz') as z:
                final={n:z[n].copy() for n in set(c.FULL)|set(c.TIMES)}
            self.assertEqual(c.check(final,c.oracle(p.ORACLE))['status'],'PASS_SUM_ARRAYS_AND_SOURCE_ORDER_ONLY')

    def test_no_retry_on_failure(self):
        for failure in ('load','h2d','launch','stop'):
            FakeSdk.instances=[];FakeSdk.error_at=failure
            with tempfile.TemporaryDirectory() as td,contextlib.redirect_stdout(io.StringIO()):
                result=d.run_session('mock',Path(td),{},lambda:(FakeSdk,FakeTypes,FakeTypes))
                self.assertEqual(result['status'],'FAIL_SUM_SESSION')
                self.assertEqual(result['counters']['constructors'],1);self.assertEqual(result['counters']['stops'],1)
                self.assertLessEqual(result['counters']['starts'],1);self.assertFalse(result['automatic_retry'])

    def test_compile_must_be_actual(self):
        with tempfile.TemporaryDirectory() as td:
            with self.assertRaises(ValueError):d.preflight(Path(td),Path(td)/'missing','placeholder',Path(td)/'none','x')


if __name__=='__main__':unittest.main()
