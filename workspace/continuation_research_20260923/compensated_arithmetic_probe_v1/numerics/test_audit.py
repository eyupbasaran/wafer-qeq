"""Synthetic exact-capture auditor tests; no SDK, native run or reference change."""
import hashlib
from pathlib import Path
import tempfile
import unittest
import numpy as np
import audit as a
import fixture as f

HERE=Path(__file__).resolve().parent
FIXTURE=HERE/'fixture-v1'
FIXTURE_SHA='9a15a2ed7cf5d555fe2ae598366b84a50bc4564ca4edc064f37c5005467250cc'


class AuditTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        with np.load(FIXTURE/'native-inputs.npz',allow_pickle=False) as archive:
            cls.inputs={k:archive[k].copy() for k in archive.files}
        with np.load(FIXTURE/'reference.npz',allow_pickle=False) as archive:
            cls.reference={k:archive[k].copy() for k in archive.files}

    def payload(self):
        result={k:np.stack([v,v]) for k,v in {**self.inputs,**self.reference}.items()}
        result['status']=np.array([[i,8,37,0,1792,48,1,0] for i in (1,2)],dtype='<u4')
        return result

    def run_capture(self,values,fixture_sha=FIXTURE_SHA,capture_sha=None):
        with tempfile.TemporaryDirectory(prefix='synthetic-',dir=HERE) as temp:
            path=Path(temp)/'capture.npz';f.write_npz(path,values)
            return a.audit(path,capture_sha or hashlib.sha256(path.read_bytes()).hexdigest(),FIXTURE,fixture_sha)

    def test_exact_two_call_capture(self):
        result=self.run_capture(self.payload())
        self.assertTrue(result['passed']);self.assertEqual(result['active_terms_per_call'],37)
        self.assertFalse(result['native_custody_proven']);self.assertFalse(result['spmv_qualified'])

    def test_every_field_mutation_rejected(self):
        for field in self.payload():
            with self.subTest(field=field):
                values=self.payload();values[field].flat[0]^=np.uint32(1)
                result=self.run_capture(values)
                self.assertFalse(result['passed']);self.assertEqual(result['comparisons'][field]['mismatches'],1)

    def test_unreset_second_launch_count(self):
        values=self.payload();values['status'][1,0]=1
        self.assertFalse(self.run_capture(values)['passed'])

    def test_inactive_padding_overwrite_detected(self):
        values=self.payload();values['trace_bits'][1,5,0,0]=0
        self.assertFalse(self.run_capture(values)['passed'])

    def test_neumaier_wrong_final_without_correction_detected(self):
        values=self.payload();values['final_bits'][1,0,5]=values['final_bits'][1,0,3]
        self.assertFalse(self.run_capture(values)['passed'])

    def test_fused_product_sum_detected(self):
        values=self.payload();values['trace_bits'][0,3,1,1]=f.rounded(-f.Fraction(1,2**46))
        self.assertFalse(self.run_capture(values)['passed'])

    def test_wrong_input_echo_detected(self):
        values=self.payload();values['input_a_bits'][1,6,0]^=np.uint32(1)
        self.assertFalse(self.run_capture(values)['passed'])

    def test_wrong_shape_rejected(self):
        values=self.payload();values['trace_bits']=values['trace_bits'][0]
        with self.assertRaises(ValueError):self.run_capture(values)

    def test_wrong_dtype_rejected(self):
        values=self.payload();values['status']=values['status'].astype('i4')
        with self.assertRaises(ValueError):self.run_capture(values)

    def test_extra_field_rejected(self):
        values=self.payload();values['extra']=np.zeros(1,dtype='u4')
        with self.assertRaises(ValueError):self.run_capture(values)

    def test_missing_field_rejected(self):
        values=self.payload();del values['status']
        with self.assertRaises(ValueError):self.run_capture(values)

    def test_wrong_capture_hash_rejected(self):
        with self.assertRaises(ValueError):self.run_capture(self.payload(),capture_sha='0'*64)

    def test_wrong_fixture_hash_rejected(self):
        with self.assertRaises(ValueError):self.run_capture(self.payload(),fixture_sha='0'*64)

    def test_duplicate_json_rejected(self):
        with self.assertRaises(ValueError):a.pairs([('x',1),('x',2)])


if __name__=='__main__':unittest.main(verbosity=2)
