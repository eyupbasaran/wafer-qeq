"""Focused host-only contract tests; dense arrays occur only in tiny test oracles."""
import copy
from fractions import Fraction
import unittest

import numpy as np
from scipy import sparse

import native_bundle as subject


class NativeInputTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.upstream, cls.adapter = subject.load_helpers()
        matrix = np.zeros((24,24), dtype=np.float32)
        for row in range(24):
            matrix[row,row] = np.float32(4+row/8)
            matrix[row,(row+5)%24] = np.float32(-0.5)
            matrix[row,(row+13)%24] = np.float32(0.125)
        cls.matrix = sparse.csr_matrix(matrix)
        cls.info, cls.expected, cls.report = subject.pack_matrix(cls.matrix,3,4,cls.upstream,cls.adapter)

    def validate(self, info):
        return self.adapter.validate_matrix_payload({'width':3,'height':4,'matrix_info':info},self.expected)

    def test_complete_native_matrix_decode(self):
        self.assertEqual(self.report['stored_entries'],72)
        self.assertTrue(self.report['coordinates_and_fp32_values_bitwise_equal'])

    def test_one_coefficient_bit_change_rejected(self):
        info=copy.deepcopy(self.info)
        pos=np.argwhere(info['local_nnz'][...,0]>0)[0]
        info['mat_vals_buf'][int(pos[0]),int(pos[1]),0]=np.nextafter(info['mat_vals_buf'][int(pos[0]),int(pos[1]),0],np.float32(np.inf))
        with self.assertRaises(ValueError):self.validate(info)

    def test_column_prefix_corruption_rejected(self):
        info=copy.deepcopy(self.info);info['mat_col_loc_buf'][0,0,0]=1
        with self.assertRaises(ValueError):self.validate(info)

    def test_missing_entry_rejected(self):
        info=copy.deepcopy(self.info);info['local_nnz'][0,0,0]-=1
        with self.assertRaises(ValueError):self.validate(info)

    def test_duplicate_row_map_rejected(self):
        info=copy.deepcopy(self.info)
        info['y_rows_init_buf'][0,0,1]=info['y_rows_init_buf'][0,0,0]
        with self.assertRaises(ValueError):self.validate(info)

    def test_out_of_range_relative_row_rejected(self):
        info=copy.deepcopy(self.info);info['mat_rows_buf'][0,0,0]=65535
        with self.assertRaises(ValueError):self.validate(info)

    def test_nonzero_inactive_padding_rejected(self):
        info=copy.deepcopy(self.info);found=False
        for y,x in np.ndindex((4,3)):
            used=int(info['local_nnz'][y,x,0])
            if used < info['mat_vals_buf'].shape[2]:
                info['mat_vals_buf'][y,x,used]=1;found=True;break
        self.assertTrue(found)
        with self.assertRaises(ValueError):self.validate(info)

    def test_negative_zero_entry_retained(self):
        matrix=self.matrix.copy();matrix.data[0]=np.float32(-0.0)
        info,expected,report=subject.pack_matrix(matrix,3,4,self.upstream,self.adapter)
        self.assertEqual(report['stored_entries'],72)
        self.assertEqual(np.count_nonzero(info['mat_vals_buf'].view(np.uint32)==0x80000000),1)

    def test_duplicate_csr_rejected(self):
        matrix=sparse.csr_matrix((np.asarray([1,2],np.float32),[0,0],[0,2,2]),shape=(2,2))
        with self.assertRaises(ValueError):subject.validate_csr(matrix)

    def test_native_vector_mapping_and_wire(self):
        values=np.column_stack((np.arange(24,dtype=np.float32),-np.arange(24,dtype=np.float32)))
        x,ix,iy=subject.pack_vectors(values,3,4,self.upstream,self.adapter)
        self.assertEqual(ix[2,1,1],13)
        self.assertEqual(iy[2,1,1],15)
        self.assertFalse(np.array_equal(ix,iy))
        self.assertTrue(np.array_equal(x.view(np.uint32),values[ix].view(np.uint32)))
        wire=self.adapter.wire_encode(x[...,0].copy(),self.upstream)
        self.assertTrue(np.array_equal(wire,x[...,0].ravel(order='F')))
        self.assertFalse(np.array_equal(wire,x[...,0].ravel(order='C')))

    def test_wrong_native_layout_is_detectable(self):
        values=np.column_stack((np.arange(24,dtype=np.float32),np.arange(24,dtype=np.float32)+101))
        wrong=values[subject.native_ids(24,3,4,'y')]
        actual=self.adapter.pack_x(values,3,4,self.upstream)
        self.assertFalse(np.array_equal(wrong.view(np.uint32),actual.view(np.uint32)))

    def test_invalid_geometry_rejected(self):
        for args in [(25,3,4,'x'),(24,0,4,'x'),(24,3,4,'z'),(True,3,4,'x')]:
            with self.assertRaises(ValueError):subject.native_ids(*args)


class NumericalTests(unittest.TestCase):
    def test_dyadic_decode_matches_fraction(self):
        rng=np.random.default_rng(1047)
        samples=np.concatenate((rng.uniform(-100,100,100).astype(np.float32),np.asarray([0,-0.,1,np.finfo(np.float32).tiny],np.float32)))
        for value in samples:
            m,e=subject.dyadic_word(np.asarray(value).view(np.uint32))
            self.assertEqual(subject.exact_value(m,e),Fraction.from_float(float(value)))
            if m:self.assertEqual(abs(m)%2,1)

    def test_exact_sparse_sum_and_outward_bound(self):
        a=np.asarray([[3,0.125,-2],[0,4,1.25],[2,0,-0.5]],np.float32)
        x=np.asarray([[1.125,-2.25],[3,0.5],[0.875,7]],np.float32)
        oracle=subject.numerical_oracle(sparse.csr_matrix(a),x)
        for row,rhs in np.ndindex((3,2)):
            terms=[Fraction.from_float(float(a[row,j]))*Fraction.from_float(float(x[j,rhs])) for j in range(3)]
            z,s=sum(terms,Fraction()),sum(map(abs,terms),Fraction())
            grid=int(oracle['product_grid_exponents'][row,rhs])
            self.assertEqual(subject.exact_value(int(oracle['exact_sum_numerators'][row,rhs]),grid),z)
            self.assertEqual(subject.exact_value(int(oracle['abs_sum_numerators'][row,rhs]),grid),s)
            self.assertEqual(oracle['reference64'][row,rhs],float(z))
            extra=abs(Fraction.from_float(float(z))-z)
            self.assertGreaterEqual(Fraction.from_float(float(oracle['bound64'][row,rhs])),subject.GAMMA*s+extra)
        self.assertTrue(subject.validate_captured(oracle['reference64'].astype(np.float32),oracle)['accepted'])

    def test_cancellation_grid_not_product_magnitude(self):
        tiny=np.float32(np.finfo(np.float32).tiny)
        a=sparse.csr_matrix(np.asarray([[tiny,-tiny],[0,1]],np.float32))
        x=np.asarray([[np.nextafter(np.float32(1),np.float32(2)),1],[1,1]],np.float32)
        # Each row0/rhs0 product is individually normal; their exact sum is 2^-149.
        self.assertGreaterEqual(abs(float(a[0,0])*float(x[0,0])),float(tiny))
        with self.assertRaisesRegex(ValueError,'Common product grid'):
            subject.numerical_oracle(a,x)

    def test_exact_cancellation_zero_has_positive_bound(self):
        a=sparse.csr_matrix(np.asarray([[1,-1],[0,1]],np.float32));x=np.ones((2,2),np.float32)
        oracle=subject.numerical_oracle(a,x)
        self.assertEqual(oracle['reference64'][0,0],0)
        self.assertGreater(oracle['bound64'][0,0],0)
        output=oracle['reference64'].astype(np.float32);output[0,0]=np.float32(-0.0)
        self.assertTrue(subject.validate_captured(output,oracle)['accepted'])

    def test_subnormal_and_nonfinite_inputs_rejected(self):
        for value in [np.nextafter(np.float32(0),np.float32(1)),np.float32(np.inf),np.float32(np.nan)]:
            with self.assertRaises(ValueError):subject.dyadic_word(np.asarray(value).view(np.uint32))

    def test_overflow_domain_rejected(self):
        matrix=sparse.csr_matrix(np.asarray([[np.finfo(np.float32).max]],np.float32))
        with self.assertRaisesRegex(ValueError,'Overflow certificate'):
            subject.numerical_oracle(matrix,np.asarray([[2,2]],np.float32))

    def test_bad_output_or_noop_rejected(self):
        oracle=subject.numerical_oracle(sparse.eye(2,dtype=np.float32,format='csr'),np.ones((2,2),np.float32))
        self.assertFalse(subject.validate_captured(np.full((2,2),123.25,np.float32),oracle)['accepted'])
        with self.assertRaises(ValueError):subject.validate_captured(np.full((2,2),np.nan,np.float32),oracle)
        with self.assertRaises(ValueError):subject.validate_captured(np.ones((2,2),np.float64),oracle)

    def test_zero_scale_requires_exact_zero(self):
        oracle=subject.numerical_oracle(sparse.csr_matrix((2,2),dtype=np.float32),np.ones((2,2),np.float32))
        self.assertTrue(subject.validate_captured(np.zeros((2,2),np.float32),oracle)['accepted'])
        self.assertFalse(subject.validate_captured(np.ones((2,2),np.float32),oracle)['accepted'])


if __name__=='__main__':
    unittest.main(verbosity=2)
