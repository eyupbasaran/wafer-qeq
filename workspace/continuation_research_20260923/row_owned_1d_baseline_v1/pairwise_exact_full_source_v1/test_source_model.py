"""Toy pairwise arithmetic and source-delta tests; no frame solve or native call."""
import hashlib
import importlib.util
from pathlib import Path
import unittest
import numpy as np
from scipy import sparse
import derive as d
import model as m

HOST=d.HERE.parent/'pairwise_checkpoint_host_v1/model.py'
HOST_SHA='a7a0205fcd0038b7826d13fd8b9789684f7126a7d8e54cd7cbdf66e87cf50c08'


def host():
    raw=HOST.read_bytes();d.need(hashlib.sha256(raw).hexdigest()==HOST_SHA,'Exact frozen host pair tree')
    spec=importlib.util.spec_from_file_location('tiny_frozen_pairtree',HOST);module=importlib.util.module_from_spec(spec)
    exec(compile(raw,str(HOST),'exec'),module.__dict__);return module


def oracle(a,b):
    n=max(1,len(a));ptr=np.full(n+1,len(a),dtype='i4');ptr[0]=0
    h=sparse.csr_matrix((a,np.arange(len(a),dtype='i4'),ptr),shape=(n,n),dtype='f4')
    q=b if len(b) else np.zeros(1,dtype='f4')
    y,counts=host().modeled_spmv(h,q,'pairwise')
    return y[0],int(counts[0])


class Tests(unittest.TestCase):
    def test_tiny_lengths_padding_and_host_exact_bits(self):
        for n in (0,1,2,3,5,7,15,32,64,127,256,511,512):
            a=((np.arange(n,dtype='i4')%13)-6).astype('f4')
            b=np.where(np.arange(n)%2, np.float32(-.5),np.float32(.25)).astype('f4')
            y,c=m.row(a,b);expected,terms=oracle(a,b)
            self.assertEqual(y.view('u4'),expected.view('u4'),n)
            self.assertEqual(c['terms'],terms);self.assertEqual(c['additions'],c['leaves']-1)
            self.assertEqual(c['padding'],c['leaves']-n)

    def test_adjacent_tree_order_cancellation_and_sign(self):
        for values,want in [([2**25,1,-2**25],0),([2**25,-2**25,1],1),([-2**25,2**25,-1],-1)]:
            a=np.asarray(values,dtype='f4');b=np.ones(3,dtype='f4');y,_=m.row(a,b)
            self.assertEqual(y,np.float32(want));self.assertEqual(y.view('u4'),oracle(a,b)[0].view('u4'))

    def test_separate_product_rounding_discriminator(self):
        a=np.asarray([-1,1+2**-23],dtype='f4');b=np.asarray([1,1-2**-23],dtype='f4')
        y,_=m.row(a,b);self.assertEqual(y,np.float32(0))
        self.assertNotEqual(float(np.dot(a.astype('f8'),b.astype('f8'))),float(y))
        self.assertEqual(y.view('u4'),oracle(a,b)[0].view('u4'))

    def test_scratch_reset_across_rows_and_calls(self):
        scratch=np.full(512,np.nan,dtype='f4')
        for values in ([1]*512,[],[-2],[-0.0,0.0,3],[2**25,-2**25,1],[],[7]*7):
            a=np.asarray(values,dtype='f4');b=np.ones(len(a),dtype='f4')
            y,_=m.row(a,b,scratch);self.assertEqual(y.view('u4'),oracle(a,b)[0].view('u4'))

    def test_signed_zero_empty_single_and_padding(self):
        for values in ([],[-0.0],[0.0],[-0.0,-0.0],[-0.0,-0.0,-0.0]):
            a=np.asarray(values,dtype='f4');b=np.ones(len(a),dtype='f4')
            y,_=m.row(a,b);self.assertEqual(y.view('u4'),oracle(a,b)[0].view('u4'))

    def test_oversize_rejected_without_scratch_touch(self):
        scratch=np.full(512,np.float32(17));before=scratch.copy()
        with self.assertRaisesRegex(ValueError,'At most512'):m.row(np.ones(513,dtype='f4'),np.ones(513,dtype='f4'),scratch)
        np.testing.assert_array_equal(scratch,before)
        for bad in (np.ones(3,dtype='f8'),np.ones((1,3),dtype='f4')):
            with self.assertRaisesRegex(ValueError,'Exact FP32'):m.row(bad,bad)

    def test_nonfinite_overflow_and_subnormal_rejection(self):
        for value in (np.inf,-np.inf,np.nan,np.nextafter(np.float32(0),np.float32(1))):
            with self.assertRaisesRegex(ValueError,'Finite normal'):m.row(np.asarray([value],dtype='f4'),np.ones(1,dtype='f4'))
        maximum=np.finfo('f4').max
        with self.assertRaisesRegex(ValueError,'Finite normal'):m.row(np.asarray([maximum],dtype='f4'),np.asarray([2],dtype='f4'))
        with self.assertRaisesRegex(ValueError,'Finite normal'):m.row(np.asarray([maximum,maximum],dtype='f4'),np.ones(2,dtype='f4'))
        with self.assertRaisesRegex(ValueError,'Finite normal'):m.row(np.asarray([np.finfo('f4').tiny],dtype='f4'),np.asarray([.5],dtype='f4'))

    def test_source_only_changes_policy_checkpoint_and_scratch(self):
        parent,old,new,layout,_=d.derive();old=old.decode();new=new.decode()
        self.assertEqual(d.identity(layout),parent['sources']['layout.csl'])
        for name in ('complete_rows_naive','start_operator','finish_gather','validate_input_matrix','fp_add','fp_mul','fp_sub','checked'):
            self.assertEqual(d.function(old,name),d.function(new,name))
        self.assertIn(d.NEW_POLICY,new);self.assertNotIn(d.OLD_POLICY,new)
        self.assertEqual(new.count('var pairwise_scratch = @zeros([512]f32);'),1)
        self.assertEqual(new.count('PILOT_ONLINE_TOL'),3)
        self.assertEqual(d.function(new,'complete_rows').replace('complete_rows_pairwise();','complete_rows_neumaier();'),d.function(old,'complete_rows'))
        self.assertNotIn('complete_rows_neumaier',new)

    def test_bound_and_zero_fill_precede_product_access(self):
        code=d.PAIRWISE
        self.assertLess(code.index('if (terms > 512)'),code.index('pairwise_scratch[j] = 0.0'))
        self.assertLess(code.index('pairwise_scratch[j] = 0.0'),code.index('pairwise_scratch[j] = fp_mul'))
        self.assertEqual(code.count('status[10] += 1'),1);self.assertEqual(code.count('status[9] += 1'),1)
        self.assertIn('fp_add(pairwise_scratch[2 * j], pairwise_scratch[2 * j + 1])',code)
        self.assertNotIn('@activate',code);self.assertNotIn('@load_to_dsr',code)

    def test_parent_and_no_complete_candidate(self):
        parent,_,_,_,_=d.derive()
        self.assertEqual(len(parent['sources']),1004)
        self.assertEqual(parent['online_relative_residual'],5e-7)
        self.assertFalse((d.HERE/'candidate-v1').exists())
        self.assertFalse((d.HERE/'control.py').exists())


if __name__=='__main__':unittest.main(verbosity=2)
