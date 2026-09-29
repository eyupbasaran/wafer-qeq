"""Synthetic SDK doubles driven by independent integer/rational arithmetic."""
import time
START=time.perf_counter()
import argparse
import contextlib
import copy
import hashlib
import importlib.util
import io
import json
from pathlib import Path
import sys
import types
import unittest
from unittest.mock import patch
import numpy as np
from independent_model import row_model

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
spec=importlib.util.spec_from_file_location('reviewed_row_driver',ROOT/'simulator_driver.py')
driver=importlib.util.module_from_spec(spec);spec.loader.exec_module(driver)
import model
OUTPUT=None


def pack(a):
    return np.asarray([a[y,x,k] for k in range(a.shape[2]) for x in range(2) for y in range(2)],dtype=np.uint32)


def unpack(a,extent):
    out=np.empty((2,2,extent),dtype=np.uint32)
    i=0
    for k in range(extent):
        for x in range(2):
            for y in range(2):out[y,x,k]=a[i];i+=1
    return out


class Fake:
    def __init__(self,mode):self.mode=mode;self.memory={};self.stops=0;self.launches=0;self.uploads=[];self.constructs=0
    def __call__(self,path,**kwargs):
        assert kwargs=={'suppress_simfab_trace':True};self.constructs+=1;return self
    def load(self):pass
    def run(self):pass
    def get_id(self,name):return name
    def stop(self):self.stops+=1
    def memcpy_h2d(self,name,wire,x,y,w,h,extent,**kwargs):
        assert (x,y,w,h)==(0,0,2,2) and kwargs==dict(streaming=False,data_type='u32',order='col',nonblock=False)
        assert wire.dtype==np.uint32 and wire.shape==(4*extent,)
        self.uploads.append((name,unpack(wire,extent).copy()))
        self.memory[name]=unpack(wire,extent)
    def memcpy_d2h(self,wire,name,x,y,w,h,extent,**kwargs):
        assert (x,y,w,h)==(0,0,2,2) and kwargs['nonblock'] is False
        if self.mode=='readback' and name=='products':
            wire[:2]=0x12345678;raise RuntimeError('synthetic partial D2H')
        wire[:]=pack(self.memory[name])
    def launch(self,name,**kwargs):
        assert name=='fmain' and kwargs=={'nonblock':False};self.launches+=1
        if self.mode=='noop':return
        for o in range(4):
            y,x=divmod(o,2);e,row,n,w=[int(v) for v in self.memory['row_config'][y,x]]
            result=row_model(self.memory['coefficient_bits'][y,x],self.memory['q_bits'][y,x],n,w)
            for k,v in result.items():self.memory[k][y,x]=v
            self.memory['status'][y,x]=[1,e,o,row,n,w,512,w-1,512,2*w-2,0,self.launches]
        if self.mode=='corrupt':self.memory['tree_nodes'][0,0,0]^=1
        if self.mode=='mutate_input':self.memory['q_bits'][0,0,0]^=1


def fixture():
    rows=[0,1,2,3];c=[];q=[]
    for n in (1,2,3,512):
        c.append(np.arange(1,n+1,dtype=np.float32)/512)
        q.append(np.full(n,0.5,dtype=np.float32))
    arrays=model.make_arrays(rows,c,q)
    return {},arrays


class Tests(unittest.TestCase):
    def run_fake(self,name,mode='valid',stage_failure=False):
        fake=Fake(mode);directory=OUTPUT/name;directory.mkdir();meta,arrays=fixture()
        def loader():return fake,types.SimpleNamespace(MEMCPY_32BIT='u32'),types.SimpleNamespace(COL_MAJOR='col')
        stages=[]
        def stage(label,field=None):
            stages.append((label,field))
            if stage_failure and label=='constructor_end':raise RuntimeError('receipt failed')
        with patch.object(driver,'stage',stage):
            try:result=driver.run_session(Path('synthetic-build'),meta,arrays,directory,loader)
            except Exception as exc:result=exc
        capture=json.loads((directory/'capture.json').read_text())
        return fake,result,capture,stages

    def test_positive_wire_and_two_poisoned_epochs(self):
        f,r,c,s=self.run_fake('positive')
        self.assertIsInstance(r,dict);self.assertEqual((f.constructs,f.launches,f.stops),(1,2,1))
        self.assertEqual((r['raw_record_count'],r['raw_words'],r['operation_count']),(24,41120,38))
        self.assertEqual(len(s),84)
        for name in ('products','tree_nodes','prefix','status'):
            uploads=[a for key,a in f.uploads if key==name]
            self.assertEqual(len(uploads),2);self.assertTrue(all(np.all(a==0xdeadbeef) for a in uploads))
        self.assertIsNone(c['error']);self.assertIsNone(c['stop_error'])
        source=np.arange(24,dtype=np.uint32).reshape(2,2,6)
        np.testing.assert_array_equal(driver.to_wire(source),pack(source))
        np.testing.assert_array_equal(driver.from_wire(pack(source),6),source)

    def test_noop_corruption_inputmutation_stop_without_second_call(self):
        for mode in ('noop','corrupt','mutate_input'):
            f,r,c,_=self.run_fake(mode,mode)
            self.assertIsInstance(r,Exception);self.assertEqual((f.launches,f.stops),(1,1))
            self.assertIsNotNone(c['error']);self.assertLess(len(c['records']),24)

    def test_partial_readback_preserved_and_stopped(self):
        f,r,c,_=self.run_fake('partial','readback')
        self.assertIsInstance(r,Exception);self.assertEqual(f.stops,1)
        partial=[v for v in c['records'] if not v['complete']]
        self.assertEqual(len(partial),1);self.assertTrue(partial[0]['label'].endswith('-partial'))

    def test_constructor_receipt_failure_still_stops(self):
        f,r,c,_=self.run_fake('constructor-receipt',stage_failure=True)
        self.assertIsInstance(r,Exception);self.assertEqual((f.constructs,f.launches,f.stops),(1,0,1))
        self.assertEqual(c['records'],[]);self.assertIsNotNone(c['error'])


def main():
    global OUTPUT
    p=argparse.ArgumentParser();p.add_argument('--output',type=Path,required=True);args=p.parse_args();OUTPUT=args.output;OUTPUT.mkdir()
    r=unittest.TextTestRunner(verbosity=2).run(unittest.defaultTestLoader.loadTestsFromTestCase(Tests))
    record=dict(status='PASS' if r.wasSuccessful() else 'FAIL',tests=r.testsRun,
        failures=[(str(t),e) for t,e in r.failures+r.errors],scope='Synthetic SDK doubles; no source fixture or SDK',
        wall_seconds=time.perf_counter()-START,whole_process_cpu_seconds=time.process_time(),
        scripts={str(q.relative_to(ROOT)):hashlib.sha256(q.read_bytes()).hexdigest() for q in
          [Path(__file__),Path(__file__).with_name('independent_model.py'),ROOT/'simulator_driver.py',ROOT/'model.py']})
    with (OUTPUT/'result.json').open('x',encoding='utf8') as f:json.dump(record,f,indent=2)
    print(json.dumps(record));return 0 if r.wasSuccessful() else 2

if __name__=='__main__':raise SystemExit(main())
