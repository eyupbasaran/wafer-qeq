"""Synthetic-only tests of the independent saved-partial checker."""
import time
START=time.perf_counter()
import argparse
import hashlib
import importlib.util
import json
from pathlib import Path
import unittest
import numpy as np
from scipy import sparse
from independent_association import SegmentedBlockAudit,bits,online

ROOT=Path(__file__).resolve().parents[1]
spec=importlib.util.spec_from_file_location('producer_association_model',ROOT/'model.py')
model=importlib.util.module_from_spec(spec);spec.loader.exec_module(model)


def sequential_tree(v):
    values=list(np.asarray(v,dtype=np.float32));width=1<<(max(1,len(values))-1).bit_length()
    values += [np.float32(0)]*(width-len(values))
    while len(values)>1:values=[np.add(values[i],values[i+1],dtype=np.float32) for i in range(0,len(values),2)]
    return values[0]


class Tests(unittest.TestCase):
    def test_all_partials_with_empty_nonpower_and_maximal_blocks(self):
        dense=np.zeros((8,15),dtype=np.float32)
        dense[0]=np.arange(1,16,dtype=np.float32)/8
        dense[1,[0,2,9,14]]=[2**24,1,1,-2**24]
        dense[3,[1,3,7,10]]=[-0.25,0.5,1,2]
        dense[7,0]=1
        H=sparse.csr_matrix(dense);q=np.linspace(-1,1,15,dtype=np.float32)
        a=SegmentedBlockAudit(H,3,5);partial,hq=a.apply(q)
        expected=np.zeros((8,5),dtype=np.float32)
        for r in range(8):
            for b in range(5):
                terms=[np.multiply(dense[r,c],q[c],dtype=np.float32) for c in range(3*b,3*b+3) if dense[r,c]!=0]
                expected[r,b]=sequential_tree(terms)
        bits(partial,expected,'independent scalar rows/blocks')
        bits(hq,np.asarray([sequential_tree(row) for row in expected]),'independent scalar merge')
        producer=model.BlockedRows(H,3,5);out,blocks=producer.apply(q)
        bits(blocks,partial,'producer partials');bits(out,hq,'producer merge')
        self.assertEqual(producer.stats,a.stats)
        self.assertEqual(sum(a.counts),H.nnz)

    def test_fp32_online_bits_and_threshold(self):
        h=np.array([1,2,-1,-2],dtype=np.float32);chi=-h;q=np.array([-1,1,-2,2],dtype=np.float32)
        got,decision=online(h,chi,q,np.float32(1));production,summary=model.online32(h,chi,q,np.float32(1))
        self.assertTrue(decision);self.assertTrue(summary['candidate'])
        for key in got:bits(got[key],production[key],key)
        changed=h.copy();changed[0]+=np.float32(1e-3)
        self.assertFalse(online(changed,chi,q,np.float32(1))[1])

    def test_partition_and_partial_corruption_rejected(self):
        H=sparse.eye(8,format='csr',dtype=np.float32)
        with self.assertRaises(AssertionError):SegmentedBlockAudit(H,3,3)
        a=SegmentedBlockAudit(H,2,4);p,h=a.apply(np.ones(8,dtype=np.float32));bad=p.copy();bad[0,0]=2
        with self.assertRaises(AssertionError):bits(p,bad,'mutated block')
        with self.assertRaises(AssertionError):bits(p,p.astype(np.float64),'dtype')


def main():
    p=argparse.ArgumentParser();p.add_argument('--output',type=Path,required=True);a=p.parse_args();a.output.mkdir()
    r=unittest.TextTestRunner(verbosity=2).run(unittest.defaultTestLoader.loadTestsFromTestCase(Tests))
    result=dict(status='PASS' if r.wasSuccessful() else 'FAIL',tests=r.testsRun,
        failures=[(str(t),e) for t,e in r.failures+r.errors],scope='Synthetic<=8row inputs only; no actual source data',
        wall_seconds=time.perf_counter()-START,whole_process_cpu_seconds=time.process_time(),
        scripts={q.name:hashlib.sha256(q.read_bytes()).hexdigest() for q in [Path(__file__),Path(__file__).with_name('independent_association.py'),ROOT/'model.py']})
    with (a.output/'result.json').open('x',encoding='utf8') as f:json.dump(result,f,indent=2)
    print(json.dumps(result));return 0 if r.wasSuccessful() else 2

if __name__=='__main__':raise SystemExit(main())
