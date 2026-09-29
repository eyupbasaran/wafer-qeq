"""Independent phase capture/fake-runtime checks; no SDK or processes."""
from pathlib import Path
import ast, contextlib, hashlib, importlib.util, io, json, re, sys, unittest
from unittest.mock import patch
import numpy as np

HERE=Path(__file__).resolve().parent
CASE=HERE.parents[1]
OUT=HERE/'evidence-v1'
OUT.mkdir()
def sha(p): return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def module(name,path):
    spec=importlib.util.spec_from_file_location(name,path)
    value=importlib.util.module_from_spec(spec);spec.loader.exec_module(value);return value
d=module('independent_phase_driver',CASE/'simulator_driver.py')
M,A=d.load_fixture(CASE/'host/evidence-v3/manifest.json',CASE/'host/evidence-v3/arrays.npz')
FILES=[CASE/'simulator_driver.py',CASE/'remote_runner.py',CASE/'launch_tiny.py',
       CASE/'device/pe_halo.csl',CASE/'device/layout_halo.csl',
       CASE/'host/evidence-v3/manifest.json',CASE/'host/evidence-v3/arrays.npz']
PINS={str(p.relative_to(CASE)):sha(p) for p in FILES}

def words(value):return np.asarray([(value>>(16*j))&65535 for j in range(3)],dtype='u4')
def fixture(e,m,label):
    raw={k:np.zeros((8,8,n),dtype=t) if k=='time_words' else A[f'epoch_{e:02d}_{k}'].copy()
         for k,(n,t) in M['d2h_spec'].items()}
    # Cross the low-word rollover and retain a high timestamp word.
    base=(9<<32)+65530
    times=[base+1000*i for i in range(15)]
    raw['time_words'][7,7]=np.concatenate([words(times[0]),words(times[14])])
    p={k:np.zeros((8,8,n),dtype=t) for k,(n,t) in d.PROFILE_SPEC.items()}
    p['profile_status'][7,7,0]=0x7fff if m else 0x4003
    p['profile_status'][...,1]=15 if m else 0
    for i in range(15) if m else (0,1,14):p['root_phase_time_words'][7,7,3*i:3*i+3]=words(times[i])
    if m:
        for y in range(8):
            for x in range(8):
                owner=x+8*y
                # Deliberately independent clock origins: no cross-PE absolute comparison is valid.
                t=[200+100000*owner,207+100001*owner,700+100000*owner,713+100002*owner]
                if (x,y)==(7,7):t=[times[1]+40,times[1]+49,times[12]+20,times[12]+37]
                p['arithmetic_time_words'][y,x]=np.concatenate([words(v) for v in t])
    return raw,p

class Fake:
    fault=None;instances=[]
    def __init__(self,build,**kw):
        assert kw=={'suppress_simfab_trace':True}
        self.stored={};self.calls=[];self.launches=0;self.stops=0;Fake.instances.append(self)
    def load(self):pass
    def run(self):pass
    def stop(self):
        self.stops+=1
        if Fake.fault=='stop':raise RuntimeError('injected stop failure')
    def get_id(self,name):return name
    def launch(self,name,**kw):
        assert name=='start' and kw=={'nonblock':False};self.launches+=1
    def memcpy_h2d(self,name,wire,x,y,w,h,n,**kw):
        assert (x,y,w,h)==(0,0,8,8)
        assert kw==dict(streaming=False,data_type=32,order='F',nonblock=False)
        assert wire.dtype==np.dtype('u4')
        # Explicit wire index y+8*x+64*word, independent of reshape order implementation.
        expected=np.empty((8,8,n),dtype='u4')
        for y in range(8):
            for x in range(8):expected[y,x]=wire[np.arange(n)*64+x*8+y]
        self.stored[name]=expected
    def memcpy_d2h(self,wire,name,x,y,w,h,n,**kw):
        assert (x,y,w,h)==(0,0,8,8)
        assert kw==dict(streaming=False,data_type=32,order='F',nonblock=False)
        assert np.all(wire.view('u4')==0xa5a5a5a5)
        if name in M['h2d_extents']:v=self.stored[name].copy()
        else:
            e=int(self.stored['run_config'][0,0,0]);m=int(self.stored['run_config'][0,0,1]);label=d.SEQUENCE[e-1][2]
            raw,p=fixture(e,m,label);v=(p if name in p else raw)[name].copy()
            if Fake.fault=='profile' and name=='profile_status':v[4,3,2]=1
            if Fake.fault=='numerical' and e==2 and name=='kernel_output':v.view('u4')[1,2,0]^=1
            if Fake.fault=='stale' and e==2 and name=='wrapper_status':v[1,2,10]=1
            if Fake.fault=='partial' and name=='root_phase_time_words':
                wire.view('u4')[0]=123
                raise RuntimeError('injected partial profile transfer')
        self.calls.append(name)
        for y in range(8):
            for x in range(8):wire[np.arange(n)*64+x*8+y]=v[y,x]
class DT:MEMCPY_32BIT=32
class MO:COL_MAJOR='F'

class Tests(unittest.TestCase):
    def check(self,e=2,m=1,label='s'):
        raw,p=fixture(e,m,label)
        return raw,p,d.validate(raw,M,A,e,m,label)
    def test_all_six_same_clock_telescoping_and_ordinal_controls(self):
        for e,m,label in d.SEQUENCE:
            raw,p,v=self.check(e,m,label);got=d.validate_profile(raw,p,e,m,v)
            self.assertEqual([z['cycles'] for z in got['root_windows']],[1000]*14 if m else [1000,13000])
            self.assertEqual(got['control_cycles'],(7621,164859,161770,161770,161770,7621)[e-1])
            self.assertEqual(got['difference_cycles'],14000-got['control_cycles'])
            if m:
                self.assertEqual(got['arithmetic_per_pe'][63],dict(x=7,y=7,local_cycles=9,remote_cycles=17))
                self.assertEqual(len(got['arithmetic_per_pe']),64)
    def test_each_event_mask_and_error_location(self):
        for y in range(8):
            for x in range(8):
                for j in range(3):
                    raw,p,v=self.check();p['profile_status'][y,x,j]^=1
                    with self.assertRaises(ValueError):d.validate_profile(raw,p,2,1,v)
    def test_all_phase_events_missing_duplicate_or_invalid_word(self):
        for event in range(15):
            for kind in ('zero','duplicate','upper'):
                raw,p,v=self.check();a=p['root_phase_time_words'][7,7]
                if kind=='zero':a[3*event:3*event+3]=0
                elif kind=='upper':a[3*event+1]=65536
                else:a[3*event:3*event+3]=a[3*max(0,event-1):3*max(0,event-1)+3] if event else words(1)
                with self.assertRaises(ValueError):d.validate_profile(raw,p,2,1,v)
    def test_nonroot_phase_residue_and_noop_residue(self):
        for key,coord,e,m in [('root_phase_time_words',(4,2,9),2,1),('root_phase_time_words',(7,7,8),1,0),('arithmetic_time_words',(2,4,11),1,0)]:
            raw,p,v=self.check(e,m);p[key][coord]=1
            with self.assertRaises(ValueError):d.validate_profile(raw,p,e,m,v)
    def test_same_pe_arithmetic_order_and_root_enclosure(self):
        for owner in range(64):
            raw,p,v=self.check();y,x=divmod(owner,8)
            p['arithmetic_time_words'][y,x,3:6]=p['arithmetic_time_words'][y,x,:3]
            with self.assertRaises(ValueError):d.validate_profile(raw,p,2,1,v)
        for field in (0,6):
            raw,p,v=self.check();p['arithmetic_time_words'][7,7,field:field+3]=words(2)
            with self.assertRaises(ValueError):d.validate_profile(raw,p,2,1,v)
    def test_abi_and_telescoping_binding(self):
        for key in d.PROFILE_SPEC:
            raw,p,v=self.check();p[key]=p[key].astype('i4')
            with self.assertRaises(ValueError):d.validate_profile(raw,p,2,1,v)
        raw,p,v=self.check();v['cycles']+=1
        with self.assertRaises(ValueError):d.validate_profile(raw,p,2,1,v)
    def run_fake(self,fault=None):
        Fake.fault=fault;out=OUT/('fake-'+str(fault));out.mkdir()
        with contextlib.redirect_stderr(io.StringIO()) as stream:
            if fault:
                with self.assertRaises(Exception):d.run_session(Path('not-an-sdk-build'),M,A,out,lambda:(Fake,DT,MO))
                result=None
            else:result=d.run_session(Path('not-an-sdk-build'),M,A,out,lambda:(Fake,DT,MO))
        return out,result,len(stream.getvalue().splitlines()),Fake.instances[-1]
    def test_fake_six_epoch_every_word_and_count(self):
        out,result,markers,f=self.run_fake()
        cap=json.loads((out/'capture.json').read_bytes())
        self.assertEqual((f.launches,f.stops),(6,1))
        self.assertEqual((len(cap['records']),len(cap['operations']),markers),(162,192,392))
        self.assertEqual(sum(int(np.prod(r['shape'])) for r in cap['records']),171008)
        self.assertEqual(result['status'],'PASS_SCALAR_PHASE_PROFILE_SIX_EPOCHS')
    def test_bad_profile_stops_before_further_epoch(self):
        out,result,markers,f=self.run_fake('profile');self.assertEqual((f.launches,f.stops),(1,1))
    def test_one_bit_numerical_change_rejected_even_inside_error_bound(self):
        out,result,markers,f=self.run_fake('numerical');self.assertEqual((f.launches,f.stops),(2,1))
        self.assertIn('bit-identical',json.loads((out/'capture.json').read_bytes())['error'])
    def test_stale_epoch_old_state_rejected(self):
        out,result,markers,f=self.run_fake('stale');self.assertEqual((f.launches,f.stops),(2,1))
    def test_partial_profile_saved_and_stop_called(self):
        out,result,markers,f=self.run_fake('partial');self.assertEqual((f.launches,f.stops),(1,1))
        cap=json.loads((out/'capture.json').read_bytes());rec=cap['records'][-1]
        self.assertFalse(rec['complete'])
        with np.load(out/rec['file'],allow_pickle=False) as z:
            value=z['root_phase_time_words'];self.assertEqual(value[0,0,0],123)
            self.assertEqual(np.count_nonzero(value==0xa5a5a5a5),64*45-1)
    def test_stop_failure_preserved(self):
        out,result,markers,f=self.run_fake('stop');self.assertEqual((f.launches,f.stops),(6,1))
        self.assertIn('stop failure',json.loads((out/'capture.json').read_bytes())['stop_error'])
    def test_profile_blocks_strip_exactly_to_preserved_control(self):
        for name in ('pe_halo.csl','layout_halo.csl'):
            new=(CASE/'device'/name).read_text()
            old=(CASE.parent/'scalar_custom_timing_v2/device'/name).read_text()
            stripped=re.sub(r'^[ \t]*// PROFILE_BEGIN [^\n]*\n.*?^[ \t]*// PROFILE_END [^\n]*\n','',new,flags=re.M|re.S)
            self.assertEqual(stripped,old)
    def test_main_environment_metadata_without_runtime(self):
        out=OUT/'metadata-only';meta=[]
        argv=['driver','--build','missing-build','--fixture','missing-fixture','--arrays','missing-arrays','--output',str(out)]
        with patch.object(sys,'argv',argv),patch.object(d,'load_fixture',side_effect=ValueError('expected preflight exit')),contextlib.redirect_stdout(io.StringIO()):
            self.assertEqual(d.main(),2)
        value=json.loads((out/'runtime-environment.json').read_bytes())
        self.assertEqual(value['python_version_info'],list(sys.version_info[:3]))
        self.assertEqual(set(value['packages']),{'numpy','scipy','typing_extensions'})

stream=io.StringIO()
result=unittest.TextTestRunner(stream=stream,verbosity=2).run(unittest.defaultTestLoader.loadTestsFromTestCase(Tests))
assert PINS=={str(p.relative_to(CASE)):sha(p) for p in FILES}
with (OUT/'tests.txt').open('x') as f:f.write(stream.getvalue())
with (OUT/'result.json').open('x') as f:json.dump(dict(status='PASS' if result.wasSuccessful() else 'FAIL',tests=result.testsRun,
    failures=len(result.failures),errors=len(result.errors),source_hashes=PINS,review_sha256=sha(__file__),
    actual_sdk_calls=0,actual_processes=0,scope='Local fake driver and source-equivalence review only'),f,indent=2)
print(stream.getvalue());raise SystemExit(0 if result.wasSuccessful() else 1)
