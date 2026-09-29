"""Synthetic-only primitive and unchanged-recurrence checks."""
import ast
import unittest
from pathlib import Path
import numpy as np
from scipy import sparse
import core
from kahan_model import KahanRows
import driver

F = np.float32
OLD = Path(__file__).resolve().parents[2]/'continuation_research_20260910/r1_1000_policy_v1'

def scalar(H, vector):
    out = np.zeros(H.shape[0], dtype=F)
    for row in range(H.shape[0]):
        s, c = F(0), F(0)
        for i in range(H.indptr[row], H.indptr[row+1]):
            p = F(H.data[i]*vector[H.indices[i]])
            y = F(p-c)
            t = F(s+y)
            c = F(F(t-s)-y)
            s = t
        out[row] = s
    return out

class Tests(unittest.TestCase):
    def same(self, a, b):
        self.assertEqual(a.dtype, b.dtype)
        np.testing.assert_array_equal(a.view(np.uint32), b.view(np.uint32))

    def test_random_ragged_and_empty(self):
        rng = np.random.default_rng(731)
        for n in (1, 2, 7, 19):
            data = rng.normal(size=(n,n)).astype(F)
            data[rng.random((n,n)) < .6] = 0
            data[0] = 0
            H = sparse.csr_matrix(data)
            x = rng.normal(size=n).astype(F)
            model = KahanRows(H)
            self.same(model(x), scalar(H,x))
            self.same(model(x), model(x))
            self.assertEqual(model.stats['add_sub_operations_per_call'],4*H.nnz)

    def test_cancellation_and_signed_zero(self):
        H = sparse.csr_matrix(np.array([[1e8,1,1,-1e8],[1,0,0,0],[-0.,0,0,0],[0,0,0,0]],dtype=F))
        for x in (np.ones(4,dtype=F), np.array([1,-1,0,-0.],dtype=F)):
            self.same(KahanRows(H)(x), scalar(H,x))

    def test_no_final_correction_or_chi_seed(self):
        H=sparse.csr_matrix(np.array([[1e8,4],[0,1]],dtype=F))
        x=np.ones(2,dtype=F)
        self.same(KahanRows(H)(x),scalar(H,x))
        self.assertEqual(KahanRows(H)(x)[0],F(1e8))

    def test_dtype_rejection(self):
        H=sparse.eye(3,format='csr',dtype=F)
        with self.assertRaises(ValueError): KahanRows(H.astype(np.float64))
        with self.assertRaises(ValueError): KahanRows(H)(np.ones(3,dtype=np.float64))

    def test_nonfinite_result_rejection(self):
        H=sparse.eye(2,format='csr',dtype=F)
        with self.assertRaises(FloatingPointError): KahanRows(H)(np.full(2,np.nan,dtype=F))

    def test_unchanged_source(self):
        old=ast.parse((OLD/'core.py').read_text())
        new=ast.parse(Path(core.__file__).read_text())
        for name in ('iterate','reasons','arrays','save'):
            a=next(n for n in old.body if isinstance(n,ast.FunctionDef) and n.name==name)
            b=next(n for n in new.body if isinstance(n,ast.FunctionDef) and n.name==name)
            self.assertEqual(ast.dump(a),ast.dump(b),name)
        oldops=next(n for n in old.body if isinstance(n,ast.ClassDef) and n.name=='Ops')
        newops=next(n for n in new.body if isinstance(n,ast.ClassDef) and n.name=='Ops')
        for a in oldops.body:
            if isinstance(a,ast.FunctionDef) and a.name not in ('__init__','Hproduct'):
                b=next(n for n in newops.body if isinstance(n,ast.FunctionDef) and n.name==a.name)
                self.assertEqual(ast.dump(a),ast.dump(b),a.name)
        self.assertEqual(ast.dump(ast.parse((OLD/'blocked_model.py').read_text())),
                         ast.dump(ast.parse((Path(core.__file__).parent/'blocked_model.py').read_text())))

    def test_shared_prefix_and_checkpoint_count(self):
        n=64
        rng=np.random.default_rng(122)
        R=rng.normal(size=(n,n)).astype(F)
        H=sparse.csr_matrix((R.T@R+np.diag(np.geomspace(1,100,n))).astype(F))
        chi=rng.normal(size=n).astype(F)
        B=np.divide(F(1),H.diagonal(),dtype=F)
        records={}
        for arm in ('csr','kahan_hq'):
            _,stop,state=core.iterate(H,chi,B,B,arm,maxiter=16)
            records[arm]=(stop,state,core.arrays(state))
        a,b=records['csr'],records['kahan_hq']
        first=min(a[1]['checkpoints'][0]['step'],b[1]['checkpoints'][0]['step'])
        for key in a[2]:
            if key.startswith('step_'):
                self.same(a[2][key][:first],b[2][key][:first])
        self.same(a[2]['checkpoint_q_before'][0],b[2]['checkpoint_q_before'][0])
        self.same(a[2]['checkpoint_Hq32'][0],H@a[2]['checkpoint_q_after'][0])
        self.same(b[2]['checkpoint_Hq32'][0],scalar(H,b[2]['checkpoint_q_after'][0]))
        c=b[1]['counts']
        self.assertEqual(c['kahan_add_sub_operations_checkpoint'],4*H.nnz*c['H32_checkpoint'])
        self.assertEqual(c['kahan_products_checkpoint'],c['H32_checkpoint'])

    def test_frozen_driver_sources(self):
        self.assertEqual(set(driver.source_pins()),{'core.py','blocked_model.py','kahan_model.py','driver.py'})
        self.assertEqual(driver.ARMS,('kahan_hq',))

if __name__=='__main__': unittest.main(verbosity=2)
