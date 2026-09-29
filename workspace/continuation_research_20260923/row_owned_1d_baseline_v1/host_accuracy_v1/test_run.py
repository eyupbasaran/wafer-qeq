"""Small exact arithmetic/composition tests, no source experiment."""
import unittest
import run
p=run.parent()
import numpy as np
from scipy import sparse

class Tests(unittest.TestCase):
    def test_compensates_cancellation(self):
        h=sparse.csr_matrix(np.asarray([[2**24,1,-2**24],[0,0,0],[2,3,4]],dtype='f4'))
        y,n=run.fullrow(p,h,np.ones(3,dtype='f4'))
        np.testing.assert_array_equal(y,np.asarray([1,0,9],dtype='f4'))
        np.testing.assert_array_equal(n,[3,0,3])
    def test_complete_row_scalar_replay(self):
        h=sparse.csr_matrix(np.asarray([[1.3,0,-5.2],[7.1,-8.3,1.5],[0,1.1,9.9]],dtype='f4'))
        q=np.asarray([0.25,-0.5,3.3],dtype='f4');y,_=run.fullrow(p,h,q)
        expected=[]
        for r in range(3):
            a,b=h.indptr[r:r+2];products=p.mul(h.data[a:b],q[h.indices[a:b]])
            expected.append(p.accumulate(products,'neumaier'))
        np.testing.assert_array_equal(y.view('u4'),np.asarray(expected,dtype='f4').view('u4'))
    def test_zero_sign_has_no_nonzero_effect(self):
        h=sparse.eye(3,format='csr',dtype='f4');q=np.asarray([-0.,0.,1.],dtype='f4')
        normalized=q.copy();normalized[normalized==0]=0
        a,_=run.fullrow(p,h,q);b,_=run.fullrow(p,h,normalized)
        np.testing.assert_array_equal(a,b)
    def test_rejects_nonfinite_and_subnormal(self):
        h=sparse.eye(3,format='csr',dtype='f4')
        for value in (np.float32(np.inf),np.asarray([1],dtype='u4').view('f4')[0]):
            with self.assertRaises(ValueError):run.fullrow(p,h,np.asarray([1,value,1],dtype='f4'))

if __name__=='__main__':unittest.main(verbosity=2)
