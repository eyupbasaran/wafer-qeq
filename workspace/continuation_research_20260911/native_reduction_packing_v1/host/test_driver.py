"""Tiny offline fake-runtime/corruption tests. No SDK imports or remote work."""
import importlib.util
import json
from pathlib import Path
import tempfile
import unittest
import numpy as np

HERE=Path(__file__).resolve().parent
def load(name,path):
    spec=importlib.util.spec_from_file_location(name,path);m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m);return m
d=load('driver',HERE.parent/'simulator_driver.py')
b=load('builder',HERE/'build_fixture.py')

def raw_epoch(inputs,expected,epoch,mode):
    raw={name:np.zeros((8,8,n),dtype=kind) for name,(n,kind) in d.SPEC.items()}
    raw['input_bits'][:]=inputs;raw['input_echo_bits'][:]=inputs
    raw['run_config'][:]=[epoch,mode]
    answer=expected if mode else np.full(3,d.POISON,dtype='u4')
    raw['output_bits'][:]=answer
    c=[0,3,1][mode];raw['body_status'][:]=[1,mode,c,c,3*bool(mode),1,0,1]
    raw['lane_status'][:]=np.array([[epoch,mode,bool(mode),v] for v in answer],dtype='u4').ravel()
    raw['wrapper_status'][:]=[1,epoch,2,0,0,0,1,1,1,mode,epoch,epoch]
    raw['wrapper_status'][7,7,4:6]=1
    raw['arithmetic_status'][:,:,1]=1
    for name in ('directional_history','owner_arrivals','owner_final_state'):raw[name][:]=d.POISON
    for name,values in [('precheck_result',[epoch,mode,0]),('ready_result',[64,64*epoch,0]),('done_result',[64,64*epoch,0])]:raw[name][:]=values
    raw['time_words'][7,7]=[1000+epoch,0,0,1100+epoch,0,0]
    return raw

class Types:
    MEMCPY_32BIT=1;COL_MAJOR=1

class Fake:
    fail=False
    def __init__(self,build,**kwargs):
        assert kwargs==dict(suppress_simfab_trace=True)
        self.memory={};self.started=0;self.stopped=False
    def get_id(self,name):return name
    def load(self):pass
    def run(self):pass
    def stop(self):self.stopped=True
    def memcpy_h2d(self,name,wire,*pos,**kwargs):self.memory[name]=d.from_wire(wire,pos[-1])
    def memcpy_d2h(self,wire,name,*pos,**kwargs):
        if self.fail and self.started==3 and name=='lane_status':
            wire[0]=123;raise RuntimeError('injected readback failure')
        wire[:]=d.to_wire(self.memory[name])
    def launch(self,name,**kwargs):
        assert name=='start';self.started+=1
        epoch,mode=map(int,self.memory['run_config'][0,0]);inputs=self.memory['input_bits'].copy()
        self.memory=raw_epoch(inputs,b.replay(inputs),epoch,mode)

class Tests(unittest.TestCase):
    def setUp(self):self.a=b.construct(np.linspace(-1,1,192,dtype='f4').view('u4'))
    def test_wire_roundtrip(self):
        for kind in ('u4','f4'):
            a=np.arange(192,dtype=kind).reshape(8,8,3)
            np.testing.assert_array_equal(a,d.from_wire(d.to_wire(a),3))
    def test_fixture_zero_and_probe(self):
        self.assertFalse(self.a['expected_zero'].any())
        self.assertEqual(self.a['input_checkpoint_like'].shape,(8,8,3))
        self.assertTrue(np.isfinite(self.a['input_association_probe'].view('f4')).all())
    def test_three_modes(self):
        for mode in range(3):
            i=self.a['input_checkpoint_like'];e=self.a['expected_checkpoint_like']
            self.assertEqual(d.validate_epoch(raw_epoch(i,e,1,mode),i,e,1,mode)['cycles'],100)
    def test_corrupt_each_observation_rejected(self):
        i=self.a['input_checkpoint_like'];e=self.a['expected_checkpoint_like']
        for name in d.SPEC:
            raw=raw_epoch(i,e,1,1);raw[name].view('u4')[0,0,0]^=np.uint32(1)
            with self.subTest(name=name),self.assertRaises(ValueError):d.validate_epoch(raw,i,e,1,1)
    def test_wrong_shape_rejected(self):
        i=self.a['input_checkpoint_like'];e=self.a['expected_checkpoint_like'];raw=raw_epoch(i,e,1,1)
        raw['output_bits']=raw['output_bits'][0]
        with self.assertRaises(ValueError):d.validate_epoch(raw,i,e,1,1)
    def test_ten_epoch_fake_session(self):
        with tempfile.TemporaryDirectory() as tmp:
            result=d.run_session('fake',self.a,Path(tmp),lambda:(Fake,Types,Types))
            self.assertEqual(result['status'],d.STATUS)
            capture=json.loads((Path(tmp)/'capture.json').read_text())
            self.assertEqual(len(capture['records']),20)
            self.assertIsNone(capture['error']);self.assertIsNone(capture['stop_error'])
            with np.load(Path(tmp)/'raw/epoch-01-before.npz') as z:self.assertTrue(np.all(z['output_bits']==d.HOST_POISON))
            with np.load(Path(tmp)/'raw/epoch-01.npz') as z:self.assertTrue(np.all(z['output_bits']==d.POISON))
    def test_partial_failure_saved_and_no_later_launch(self):
        class Broken(Fake):fail=True
        with tempfile.TemporaryDirectory() as tmp:
            with self.assertRaises(RuntimeError):d.run_session('fake',self.a,Path(tmp),lambda:(Broken,Types,Types))
            capture=json.loads((Path(tmp)/'capture.json').read_text())
            self.assertEqual(sum(v['operation']=='launch' for v in capture['operations']),3)
            self.assertTrue(any(not v['complete'] for v in capture['records']))
            self.assertIn('injected',capture['error'])

if __name__=='__main__':unittest.main()
