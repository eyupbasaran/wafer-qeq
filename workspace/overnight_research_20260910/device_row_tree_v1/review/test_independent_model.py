"""Tiny synthetic-only arithmetic and raw-output corruption controls."""
import time
START = time.perf_counter()
from fractions import Fraction
from pathlib import Path
import argparse
import hashlib
import json
import unittest
import numpy as np
from independent_model import add, multiply, round32, row_model, need


class ModelTests(unittest.TestCase):
    def test_ties_and_zero_signs(self):
        self.assertEqual(round32(Fraction(1)+Fraction(1,2**24)),0x3f800000)
        self.assertEqual(round32(Fraction(1)+Fraction(3,2**24)),0x3f800002)
        self.assertEqual(round32(Fraction(1,2**150)),0)
        self.assertEqual(round32(Fraction(3,2**150)),2)
        self.assertEqual(multiply(0x80000000,0x3f800000),0x80000000)
        self.assertEqual(add(0x80000000,0x80000000),0x80000000)
        self.assertEqual(add(0x80000000,0),0)
        self.assertEqual(add(0x3f800000,0xbf800000),0)

    def test_widths_and_every_output_word(self):
        for n in (1,2,3,511,512):
            c = np.zeros(512,dtype=np.float32); x=c.copy()
            c[:n]=np.arange(1,n+1,dtype=np.float32)/512
            x[:n]=1
            width=1<<(n-1).bit_length()
            out=row_model(c.view(np.uint32),x.view(np.uint32),n,width)
            np.testing.assert_array_equal(out['products'],c.view(np.uint32))
            expected=np.r_[np.float32(0),np.cumsum(c,dtype=np.float32)].view(np.uint32)
            np.testing.assert_array_equal(out['prefix'],expected)
            node=out['tree_nodes']; np.testing.assert_array_equal(node[:width],out['products'][:width])
            off=0; dest=width; size=width
            while size>1:
                left=node[off:off+size:2].view(np.float32); right=node[off+1:off+size:2].view(np.float32)
                np.testing.assert_array_equal(node[dest:dest+size//2],np.add(left,right,dtype=np.float32).view(np.uint32))
                off=dest;size//=2;dest+=size
            self.assertTrue(np.all(node[2*width-1:]==0))
            self.assertEqual(int(out['prefix'][-1]),int(node[2*width-2]))

    def test_declared_associations_can_differ(self):
        c=np.zeros(512,dtype=np.float32);x=c.copy()
        c[:4]=[2**24,1,1,-2**24];x[:4]=1
        out=row_model(c.view(np.uint32),x.view(np.uint32),4,4)
        self.assertEqual(int(out['tree_nodes'][6]),0x3f800000)
        self.assertEqual(int(out['prefix'][-1]),0)

    def test_padding_width_dtype_rejected(self):
        c=np.zeros(512,dtype=np.uint32);x=c.copy();c[0]=x[0]=0x3f800000
        with self.assertRaises(AssertionError):row_model(c,x,1,512)
        with self.assertRaises(AssertionError):row_model(c.astype(np.int32),x,1,1)
        with self.assertRaises(AssertionError):row_model(c,x,0,1)
        c[511]=0x80000000
        with self.assertRaises(AssertionError):row_model(c,x,1,1)


def main():
    p=argparse.ArgumentParser();p.add_argument('--output',type=Path,required=True);args=p.parse_args();args.output.mkdir()
    r=unittest.TextTestRunner(verbosity=2).run(unittest.defaultTestLoader.loadTestsFromTestCase(ModelTests))
    record=dict(status='PASS' if r.wasSuccessful() else 'FAIL',tests=r.testsRun,
        failures=[(str(t),v) for t,v in r.failures+r.errors],scope='Synthetic arithmetic only; no source reads, SDK or network',
        wall_seconds=time.perf_counter()-START,whole_process_cpu_seconds=time.process_time(),
        scripts={q.name:hashlib.sha256(q.read_bytes()).hexdigest() for q in [Path(__file__),Path(__file__).with_name('independent_model.py')]})
    with (args.output/'result.json').open('x',encoding='utf8') as f:json.dump(record,f,indent=2)
    print(json.dumps(record));return 0 if r.wasSuccessful() else 2

if __name__=='__main__':raise SystemExit(main())
