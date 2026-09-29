"""Independent synthetic arithmetic checks; no actual checkpoint/source reads."""
import time
START=time.perf_counter()
import argparse
import json
from pathlib import Path
import unittest
import numpy as np
from scipy import sparse
import diagnose as subject

F=np.float32


def scalar_kahan(H,q,initial=None):
    """Scalar oracle; all operations explicitly rounded independently of ufuncs."""
    out=np.empty(H.shape[0],dtype=F)
    for row in range(H.shape[0]):
        total=F(0 if initial is None else initial[row]);correction=F(0)
        for pos in range(H.indptr[row],H.indptr[row+1]):
            product=F(float(H.data[pos])*float(q[H.indices[pos]]))
            adjusted=F(float(product)-float(correction))
            new_total=F(float(total)+float(adjusted))
            recovered=F(float(new_total)-float(total))
            correction=F(float(recovered)-float(adjusted))
            total=new_total
        out[row]=total
    return out


def fp32_sum(values):
    total=F(0)
    for value in values:total=F(float(total)+float(value))
    return total


def scalar_online(raw,q,den):
    # Tiny four-lane examples have an unambiguous sequential/pairwise sum here.
    projected=raw.copy()
    for _ in range(2):
        mean=F(float(fp32_sum(projected))/len(projected))
        projected=np.array([F(float(v)-float(mean)) for v in projected],dtype=F)
    fresh=np.array([F(-float(v)) for v in projected],dtype=F)
    squares=[F(float(v)*float(v)) for v in fresh]
    size=F(np.sqrt(float(fp32_sum(squares))))
    eta=F(float(size)/float(den))
    total=fp32_sum(q);l1=fp32_sum(np.abs(q))
    xi=F(abs(float(total))/float(l1)) if l1 else F(0)
    return fresh,eta,total,l1,xi,bool(eta<=F(5e-7) and xi<=F(2.**-24))


def bits_equal(a,b):
    a,b=np.asarray(a),np.asarray(b)
    return a.dtype==b.dtype and a.shape==b.shape and a.tobytes()==b.tobytes()


class Tests(unittest.TestCase):
    def test_variable_rows_cancellation_and_seed(self):
        H=sparse.csr_matrix((np.array([2.**24,1,-2.**24,2.**-30,3,-2],dtype=F),
            np.array([0,1,2,1,0,3]),np.array([0,3,4,4,6])),shape=(4,4))
        q=np.ones(4,dtype=F);model=subject.KahanRows(H)
        for initial in (None,np.array([1,2,3,-1],dtype=F)):
            original=q.copy();seed=None if initial is None else initial.copy()
            actual=model.apply(q,initial)
            self.assertTrue(bits_equal(actual,scalar_kahan(H,q,initial)))
            self.assertTrue(bits_equal(q,original))
            if seed is not None:self.assertTrue(bits_equal(seed,initial))
        self.assertEqual(float(model.apply(q)[0]),1.)
        self.assertEqual(float(model.apply(q,np.array([1,2,3,-1],dtype=F))[2]),3.)

    def test_dense_signed_products_order(self):
        H=sparse.csr_matrix(np.array([[1,2,-3,4],[-8,1,0,2],[0,0,0,0],
                                    [2.**20,1,-2.**20,2.**-10]],dtype=F))
        q=np.array([1.25,-2.5,1.25,2.**-6],dtype=F)
        model=subject.KahanRows(H)
        for initial in (None,np.array([-3,2,4,5],dtype=F)):
            self.assertTrue(bits_equal(model.apply(q,initial),scalar_kahan(H,q,initial)))

    def test_analytical_empty_rows_and_fp32_contract(self):
        H=sparse.csr_matrix((4,4),dtype=F);q=np.ones(4,dtype=F)
        model=subject.KahanRows(H)
        self.assertTrue(bits_equal(model.apply(q),np.zeros(4,dtype=F)))
        seed=np.array([1,-1,3,-3],dtype=F)
        self.assertTrue(bits_equal(model.apply(q,seed),seed))
        for wrong in (q.astype(np.float64),q[:3]):
            with self.assertRaises(ValueError):model.apply(wrong)
        with self.assertRaises(ValueError):model.apply(q,seed.astype(np.float64))

    def test_online_hand_cases(self):
        neutral=np.array([1,-1,2,-2],dtype=F)
        cases=[(np.full(4,7,dtype=F),neutral,True),
               (np.array([2.**-22,-2.**-22,0,0],dtype=F),neutral,True),
               (np.array([2.**-20,-2.**-20,0,0],dtype=F),neutral,False),
               (np.zeros(4,dtype=F),np.array([1,0,0,0],dtype=F),False),
               (np.zeros(4,dtype=F),np.zeros(4,dtype=F),True)]
        for raw,q,decision in cases:
            actual=subject.online(raw,q,F(1));expected=scalar_online(raw,q,F(1))
            for a,b in zip(actual[:-1],expected[:-1]):self.assertTrue(bits_equal(a,b))
            self.assertEqual(actual[-1],decision);self.assertEqual(actual[-1],expected[-1])

    def test_proxy_depths_contiguous_75_column_blocks(self):
        # Four rows, full 3000-column domain: empty; singleton; five in one block;
        # six terms with maximum three terms in a block and a term in block39.
        indices=np.array([2999,0,1,2,3,4,0,1,2,75,76,2999])
        H=sparse.csr_matrix((np.ones(len(indices),dtype=F),indices,np.array([0,0,1,6,12])),shape=(4,3000))
        depths=subject.proxy_depths(H)
        for key,expected in {'csr':[1,2,6,7],'pairwise':[1,1,4,4],
                             'blocked':[7,7,10,9]}.items():
            self.assertTrue(np.array_equal(depths[key],expected),key)
        self.assertTrue(all(np.all(v*subject.U<1) for v in depths.values()))

    def test_concentration_and_original_bit_guard(self):
        zero=subject.concentration(np.zeros(100))
        self.assertTrue(all(value==0 for value in zero.values()))
        one=np.zeros(100);one[3]=2
        self.assertTrue(all(value==1 for value in subject.concentration(one).values()))
        self.assertEqual(subject.concentration(np.ones(100)),{'1':.01,'5':.05,'10':.1,'25':.25})
        good=np.array([1,2],dtype=F);subject.same(good,good.copy(),'synthetic bits')
        for bad in (good.astype(np.float64),good[:1],np.nextafter(good,F(np.inf))):
            with self.assertRaises(ValueError):subject.same(good,bad,'synthetic corruption')
        with self.assertRaises(ValueError):subject.same(np.array(0,dtype=F),np.array(-0.,dtype=F),'sign of zero')


if __name__=='__main__':
    parser=argparse.ArgumentParser();parser.add_argument('--output',type=Path,required=True)
    args=parser.parse_args();args.output.mkdir()
    result=unittest.TextTestRunner(verbosity=2).run(unittest.defaultTestLoader.loadTestsFromTestCase(Tests))
    receipt={'status':'PASS' if result.wasSuccessful() else 'FAIL','tests':result.testsRun,
        'failures':len(result.failures),'errors':len(result.errors),'actual_source_reads':0,
        'actual_saved_checkpoint_reads':0,'solver_runs':0,'diagnostic_main_calls':0,
        'scope':'Independent scalar FP32 oracle on analytical synthetic matrices only',
        'active_wall_seconds':time.perf_counter()-START,'process_cpu_seconds':time.process_time()}
    with (args.output/'result.json').open('x') as stream:json.dump(receipt,stream,indent=2)
    print(json.dumps(receipt));raise SystemExit(0 if result.wasSuccessful() else 2)
