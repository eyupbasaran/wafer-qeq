"""Small synthetic mutation checks for the scoped partial parser."""
import importlib.util
from pathlib import Path
import unittest
import numpy as np

HERE=Path(__file__).resolve().parent
def load(n,p):
    s=importlib.util.spec_from_file_location(n,p);m=importlib.util.module_from_spec(s);s.loader.exec_module(m);return m
p=load('partial_test_target',HERE/'audit_partial.py')
t=load('synthetic_host_fixture_only',HERE/'test_host.py')

class Tests(unittest.TestCase):
    def setUp(self):
        self.h=p.helper();self.a,self.states=t.synthetic();self.raw={}
        self.raw['matrix-before']={n:self.a['input_'+n].astype('u4') if k=='u2' else self.a['input_'+n].copy() for n,(e,k) in self.h.MATRIX.items()}
        for epoch,label in enumerate(('s','t','q','s'),1):
            before={n:np.full((8,8,self.h.OBS[n][0]),self.h.HOST,dtype='u4') for n in self.h.BEFORE}
            before['run_config'][:]=epoch;before['row_input_bits']=self.a['global_rhs_bits'][:,('s','t','q').index(label)].reshape(8,8,3).copy()
            self.raw[f'epoch-{epoch:02d}-before']=before
            if epoch<=3:self.raw[f'epoch-{epoch:02d}']=t.make_raw(self.a,self.states,epoch,label)
    def test_valid_partial_only(self):
        r=p.check_raw(self.h,self.raw,self.a,self.states)
        self.assertEqual((len(r['calls']),r['available_raw_staging_words']),(3,124096))
    def test_corrupt_prefix_rejected(self):
        self.raw['epoch-02']['prefix_bits'][1,2,3]^=1
        with self.assertRaises(ValueError):p.check_raw(self.h,self.raw,self.a,self.states)
    def test_before_poison_rejected(self):
        self.raw['epoch-04-before']['output_bits'][0,0,0]=0
        with self.assertRaises(ValueError):p.check_raw(self.h,self.raw,self.a,self.states)
    def test_missing_or_extra_call_rejected(self):
        del self.raw['epoch-03']
        with self.assertRaises(ValueError):p.check_raw(self.h,self.raw,self.a,self.states)

if __name__=='__main__':unittest.main(verbosity=2)
