"""Synthetic tests of independent replay derivative; never execute source case."""
import unittest
import numpy as np
import replay_saved as r


class Tests(unittest.TestCase):
    def test_three_sites_and_actual_source_pins(self):
        text = r.derive(r.PARENT.read_bytes())
        self.assertEqual(text.count('source_sum('), 3)
        self.assertNotIn('np.sum(', text)
        self.assertIn("source_sum(mul(r, z))", text)
        self.assertIn("source_sum(mul(centered, centered))", text)
        self.assertNotIn('native_sum', text)
        r.oracle()

    def test_parent_tampering_rejected(self):
        with self.assertRaises(ValueError): r.derive(r.PARENT.read_bytes()+b'\n')

    def test_local_association_and_negative_zero(self):
        model = r.oracle()
        values = np.resize(np.array([2**24,1,-2**24],dtype='f4'),3000)
        self.assertEqual(r.integer_sum(values,model), np.float32(0))
        zeros = np.full(3000,np.float32(-0.),dtype='f4')
        self.assertEqual(int(r.integer_sum(zeros,model).view('u4')),0x80000000)
        self.assertEqual(r.integer_sum(np.ones(3000,dtype='f4'),model),np.float32(3000))

    def test_reject_wrong_abi_and_subnormal(self):
        model = r.oracle()
        with self.assertRaises(ValueError):r.integer_sum(np.ones(3000,dtype='f8'),model)
        with self.assertRaises(ValueError):r.integer_sum(np.ones(1000,dtype='f4'),model)
        value=np.zeros(3000,dtype='f4');value[0]=np.asarray([1],dtype='u4').view('f4')[0]
        with self.assertRaises(ValueError):r.integer_sum(value,model)


if __name__ == '__main__':unittest.main(verbosity=2)
