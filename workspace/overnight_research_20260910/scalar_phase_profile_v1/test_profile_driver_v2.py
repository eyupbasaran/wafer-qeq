"""Profile ABI/clock tests with a fake six-epoch runtime; no SDK/processes."""
import contextlib
import importlib.util
import io
import json
from pathlib import Path
import tempfile
import unittest
import numpy as np

HERE=Path(__file__).resolve().parent
spec=importlib.util.spec_from_file_location('profile_driver',HERE/'simulator_driver.py')
d=importlib.util.module_from_spec(spec);spec.loader.exec_module(d)
META,ARRAYS=d.load_fixture(HERE/'host/evidence-v3/manifest.json',HERE/'host/evidence-v3/arrays.npz')

def words(value):return np.array([value&65535,(value>>16)&65535,(value>>32)&65535],dtype='u4')

def example(epoch,mode,label):
    raw={k:(np.zeros((8,8,n),dtype=dtype) if k=='time_words' else ARRAYS[f'epoch_{epoch:02d}_'+k].copy()) for k,(n,dtype) in META['d2h_spec'].items()}
    raw['time_words'][7,7,:3]=words(100);raw['time_words'][7,7,3:]=words(1500)
    profile={k:np.zeros((8,8,n),dtype=dtype) for k,(n,dtype) in d.PROFILE_SPEC.items()}
    profile['profile_status'][7,7,0]=0x7fff if mode else 0x4003
    profile['profile_status'][...,1]=15 if mode else 0
    for index in (range(15) if mode else (0,1,14)):
        profile['root_phase_time_words'][7,7,index*3:index*3+3]=words(100+100*index)
    if mode:
        for y in range(8):
            for x in range(8):
                endpoints=(210,230,1310,1330) if (x,y)==(7,7) else (50,70,170,205)
                for index,value in enumerate(endpoints):
                    profile['arithmetic_time_words'][y,x,index*3:index*3+3]=words(value)
    verdict=d.validate(raw,META,ARRAYS,epoch,mode,label)
    return raw,profile,verdict

class ProfileTests(unittest.TestCase):
    def test_six_profiles(self):
        for epoch,mode,label in d.SEQUENCE:
            raw,profile,verdict=example(epoch,mode,label)
            result=d.validate_profile(raw,profile,epoch,mode,verdict)
            self.assertEqual(sum(x['cycles'] for x in result['root_windows']),1400)
            self.assertEqual(len(result['arithmetic_per_pe']),64 if mode else 0)
            self.assertEqual(len(result['root_windows']),14 if mode else 2)
            self.assertEqual(result['control_cycles'],d.CONTROL_CYCLES[epoch-1])
    def test_masks_and_errors(self):
        for slot in range(3):
            raw,p,v=example(2,1,'s');p['profile_status'][3,4,slot]^=1
            with self.assertRaises(ValueError):d.validate_profile(raw,p,2,1,v)
        raw,p,v=example(1,0,'s');p['profile_status'][7,7,0]=0x7fff
        with self.assertRaises(ValueError):d.validate_profile(raw,p,1,0,v)
    def test_phase_word_bounds_and_ordering(self):
        for value in (0,65536):
            raw,p,v=example(2,1,'s');p['root_phase_time_words'][7,7,3]=value
            with self.assertRaises(ValueError):d.validate_profile(raw,p,2,1,v)
        raw,p,v=example(2,1,'s');p['root_phase_time_words'][7,7,3:6]=words(100)
        with self.assertRaises(ValueError):d.validate_profile(raw,p,2,1,v)
    def test_wrong_endpoint_and_nonroot(self):
        for coord in ((7,7,0),(0,0,0)):
            raw,p,v=example(2,1,'s');p['root_phase_time_words'][coord]+=1
            with self.assertRaises(ValueError):d.validate_profile(raw,p,2,1,v)
    def test_reset_residue(self):
        for key,coord in (('arithmetic_time_words',(1,2,0)),('root_phase_time_words',(7,7,6))):
            raw,p,v=example(1,0,'s');p[key][coord]=123
            with self.assertRaises(ValueError):d.validate_profile(raw,p,1,0,v)
    def test_arithmetic_order_and_root_inclusion(self):
        for coord,value in (((0,0,3),40),((7,7,0),199),((7,7,6),1299),((0,0,9),65536)):
            raw,p,v=example(2,1,'s');p['arithmetic_time_words'][coord]=value
            with self.assertRaises(ValueError):d.validate_profile(raw,p,2,1,v)
    def test_profile_abi(self):
        raw,p,v=example(2,1,'s');p['profile_status']=p['profile_status'].astype('i4')
        with self.assertRaises(ValueError):d.validate_profile(raw,p,2,1,v)
        raw,p,v=example(2,1,'s');del p['profile_status']
        with self.assertRaises(ValueError):d.validate_profile(raw,p,2,1,v)
    def test_fake_six_epoch_session(self):
        calls=[];stored={}
        class Fake:
            def __init__(self,build,**kwargs):
                if kwargs!=dict(suppress_simfab_trace=True):raise AssertionError('trace')
            def load(self):calls.append('load')
            def run(self):calls.append('run')
            def stop(self):calls.append('stop')
            def get_id(self,name):return name
            def launch(self,name,**kwargs):
                if name!='start' or kwargs!=dict(nonblock=False):raise AssertionError('launch')
                calls.append('launch')
            def memcpy_h2d(self,name,wire,x,y,w,h,n,**kwargs):
                if (x,y,w,h)!=(0,0,8,8):raise AssertionError('shape')
                stored[name]=wire.reshape(8,8,n,order='F').copy();calls.append('h2d')
            def memcpy_d2h(self,wire,name,x,y,w,h,n,**kwargs):
                if (x,y,w,h)!=(0,0,8,8) or kwargs!=dict(streaming=False,data_type=32,order='F',nonblock=False):raise AssertionError('ABI')
                if name in META['h2d_extents']:value=stored[name]
                else:
                    epoch=int(stored['run_config'][0,0,0]);mode=int(stored['run_config'][0,0,1])
                    label=d.SEQUENCE[epoch-1][2];raw,p,_=example(epoch,mode,label)
                    value=p[name] if name in p else raw[name]
                wire[:]=value.ravel(order='F');calls.append('d2h')
        class DT:MEMCPY_32BIT=32
        class Order:COL_MAJOR='F'
        with tempfile.TemporaryDirectory() as temp,contextlib.redirect_stderr(io.StringIO()) as out:
            result=d.run_session(Path('fake-build'),META,ARRAYS,Path(temp),lambda:(Fake,DT,Order))
            capture=json.loads((Path(temp)/'capture.json').read_text())
            self.assertEqual(result['status'],'PASS_SCALAR_PHASE_PROFILE_SIX_EPOCHS')
            self.assertEqual(len(capture['records']),162)
            self.assertEqual(len(capture['operations']),192)
            self.assertEqual(sum(np.prod(record['shape']) for record in capture['records']),171008)
            self.assertEqual(len(out.getvalue().splitlines()),392)
        self.assertEqual(calls.count('launch'),6);self.assertEqual(calls[-1],'stop')

if __name__=='__main__':unittest.main()
