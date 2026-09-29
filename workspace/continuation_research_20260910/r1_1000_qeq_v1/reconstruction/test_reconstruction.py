"""Tiny independent pair/cutoff/formula tests; no real snapshot evaluation."""
import time
START=time.perf_counter()
import argparse
import itertools
import json
from pathlib import Path
import unittest
from unittest.mock import patch
import numpy as np
import kernel as k


def brute_pairs(points,lengths,cutoff):
    found=[]
    for i,j in itertools.combinations(range(len(points)),2):
        images=[]
        for shift in itertools.product((-1,0,1),repeat=3):
            d=[float(points[j][a])-float(points[i][a])+shift[a]*float(lengths[a]) for a in range(3)]
            r2=(d[0]*d[0]+d[1]*d[1])+d[2]*d[2]
            if r2<=cutoff*cutoff:images.append((d,r2))
        if images:
            if len(images)!=1:raise ValueError('nonunique tiny oracle')
            found.append((i,j,*images[0][0],images[0][1]))
    return np.array(found,dtype=np.float64).reshape((-1,6))


class Tests(unittest.TestCase):
    def test_every_pair_and_periodic_image(self):
        points=np.array([[1,1,1],[29,1,1],[10,1,1],[15,15,15],[1,29,1]],dtype=np.float64)
        matrix,pairs,wrapped,meta=k.reconstruct(points,[0,0,0],[30,30,30],np.ones(5)*20,np.ones(5))
        expected=brute_pairs(points,[30]*3,10.)
        np.testing.assert_array_equal(pairs['edge_rows'],expected[:,:2].astype(np.int64))
        np.testing.assert_array_equal(pairs['displacements'],expected[:,2:5])
        np.testing.assert_array_equal(pairs['distance_squared'],expected[:,5])
        self.assertEqual(meta['pairs_examined'],10)
        self.assertEqual((matrix-matrix.T).nnz,0)
        # The reference inventory comparison rejects a missing nonzero or zero edge alike.
        with self.assertRaises(AssertionError):
            np.testing.assert_array_equal(pairs['edge_rows'][:-1],expected[:,:2].astype(np.int64))

    def test_closed_cutoff_and_just_outside(self):
        for distance,count in [(10.,1),(np.nextafter(10.,np.inf),0),(np.nextafter(10.,0.),1)]:
            _,pairs,_,meta=k.reconstruct([[0,0,0],[distance,0,0]],[0]*3,[30]*3,[20,20],[1,1])
            self.assertEqual(len(pairs['edge_rows']),count)
            self.assertEqual(meta['pairs_examined'],1)
        _,pairs,_,_=k.reconstruct([[0,0,0],[20,0,0]],[0]*3,[30]*3,[20,20],[1,1])
        np.testing.assert_array_equal(pairs['displacements'],[[-10.,0.,0.]])

    def test_raw_zero_is_retained_before_csr_elimination(self):
        with patch.object(k,'evaluate_taper',lambda r,c:np.zeros_like(r)):
            h,pairs,_,meta=k.reconstruct([[0,0,0],[10,0,0]],[0]*3,[30]*3,[20,21],[1,1])
        self.assertEqual(meta['raw_zero_values'],1);self.assertEqual(h.nnz,2)
        np.testing.assert_array_equal(pairs['edge_rows'],[[0,1]])
        np.testing.assert_array_equal(pairs['values'],[0.])
        np.testing.assert_array_equal(h.diagonal(),[20.,21.])

    def test_known_formula_and_forcefield_field_offsets(self):
        first=lambda name,gamma:f'{name} 1 2 3 4 5 {gamma} 7 8\n'
        second=lambda chi,eta:f'1 2 3 4 5 {chi} {eta} 8\n'
        rest='1 2 3 4 5 6 7 8\n'*2
        ff=''.join(first(name,gamma)+second(chi,eta)+rest for name,gamma,chi,eta in
                   [('H',.8203,3.7248,9.6093),('O',1.0898,8.5,8.3122),('X',1.,8.5,1.5)])
        p=k.forcefield_parameters(ff)
        self.assertEqual(p['H'],dict(gamma=.8203,chi=3.7248,eta_effective=19.2186))
        self.assertEqual(p['O']['eta_effective'],16.6244)
        h,pairs,_,_=k.reconstruct([[0,0,0],[5,0,0]],[0]*3,[30]*3,[20,20],[1,1])
        # For cutlo0/cuthi10, the degree7 taper at r5 is exactly1/2.
        self.assertAlmostEqual(pairs['values'][0],.5*14.4/(126.**(1./3.)),places=13)
        with self.assertRaises(ValueError):k.forcefield_parameters(ff+first('H',1)+second(2,3)+rest)

    def test_wrap_origin_and_unique_image_gate(self):
        x=np.array([[-.5,31.,60.],[29.5,1.,0.]])
        wrapped,error=k.wrap_positions(x,[0,0,0],[30,30,30])
        np.testing.assert_array_equal(wrapped,[[29.5,1.,0.],[29.5,1.,0.]])
        self.assertEqual(error,0.)
        with self.assertRaises(ValueError):k.reconstruct(x,[0]*3,[30]*3,[20,20],[1,1])
        with self.assertRaises(ValueError):k.reconstruct([[0,0,0],[1,0,0]],[0]*3,[20]*3,[20,20],[1,1])
        wrapped,error=k.wrap_positions([[31.,-29.,1.]],[1,1,1],[30,30,30])
        np.testing.assert_array_equal(wrapped,[[1.,1.,1.]])

    def test_guard_failures_propagate(self):
        def stop():raise TimeoutError('synthetic deadline')
        with self.assertRaises(TimeoutError):k.reconstruct([[0,0,0],[1,0,0]],[0]*3,[30]*3,[20,20],[1,1],guard=stop)


if __name__=='__main__':
    ap=argparse.ArgumentParser();ap.add_argument('--output',type=Path,required=True)
    output=ap.parse_args().output;output.mkdir()
    result=unittest.TextTestRunner(verbosity=2).run(unittest.defaultTestLoader.loadTestsFromTestCase(Tests))
    receipt=dict(status='PASS' if result.wasSuccessful() else 'FAIL',tests=result.testsRun,
        errors=len(result.errors),failures=len(result.failures),actual_source_reads=0,
        actual_matrix_evaluations=0,actual_network_connections=0,
        active_wall_seconds=time.perf_counter()-START,process_cpu_seconds_before_terminal_write=time.process_time())
    with (output/'result.json').open('x') as f:json.dump(receipt,f,indent=2);f.write('\n')
    print(json.dumps(receipt));raise SystemExit(0 if result.wasSuccessful() else 2)
