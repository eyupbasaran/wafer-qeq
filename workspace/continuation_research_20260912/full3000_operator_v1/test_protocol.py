"""Synthetic host protocol validation tests; no SDK or scientific execution."""
import unittest
import numpy as np
import protocol_validation as v


class ProtocolTests(unittest.TestCase):
    def setUp(self):
        self.vectors = np.stack((np.arange(3000, dtype='f4')/np.float32(4096),
                                 -np.arange(3000, dtype='f4')/np.float32(2048)), axis=1).view('u4')
        self.nnz = np.ones((25, 40, 1), dtype='u2')

    def snapshot(self, epoch):
        raw = {n: np.zeros((25, 40, extent), dtype=kind) for n, (extent, kind) in v.SPEC.items()}
        raw.update(v.expected_fields(self.vectors, self.nnz, epoch))
        raw['time_words'][24, 39] = [1, 0, 0, 3, 0, 0]
        if v.SEQUENCE[epoch-1][0]:
            raw['q_ready_time_words'][24, 39] = [2, 0, 0]
        return raw

    def test_four_fixed_modes(self):
        for epoch in range(1, 5):
            self.assertEqual(v.validate(self.snapshot(epoch), self.vectors, self.nnz, epoch)['status'], 'PASS_PROTOCOL_ONLY')

    def test_non_square_owner_mapping(self):
        raw = self.snapshot(1)
        self.assertEqual(raw['x_tx_buf'][24, 39].tobytes(), self.vectors[2997:3000, 0].copy().view('f4').tobytes())
        self.assertEqual(raw['x_tx_buf'][0, 1].tobytes(), self.vectors[75:78, 0].copy().view('f4').tobytes())
        self.assertEqual(np.sum(raw['transpose_status'][..., 6]), 4)

    def test_wrong_owner_tag_rejected(self):
        raw=self.snapshot(2);raw['transpose_received'][24, 38, 0] ^= np.uint32(1)
        with self.assertRaisesRegex(ValueError,'transpose_received'):
            v.validate(raw,self.vectors,self.nnz,2)

    def test_missing_high_gather_bit(self):
        raw=self.snapshot(2);raw['native_status'][24, 39, 3] &= np.uint32(0x00ffffff)
        with self.assertRaisesRegex(ValueError,'native_status'):
            v.validate(raw,self.vectors,self.nnz,2)

    def test_ordinary_stale_kahan_column(self):
        raw=self.snapshot(4);raw['q_column_bits'][0, 0, 0] = 0
        with self.assertRaisesRegex(ValueError,'q_column_bits'):
            v.validate(raw,self.vectors,self.nnz,4)

    def test_third_phase_missing(self):
        raw=self.snapshot(1);raw['transpose_phase_results'][0, 0, 6] = 0
        with self.assertRaisesRegex(ValueError,'transpose_phase_results'):
            v.validate(raw,self.vectors,self.nnz,1)

    def test_missing_completion(self):
        raw=self.snapshot(2);raw['native_status'][3, 4, 17] = 0
        with self.assertRaisesRegex(ValueError,'native_status'):
            v.validate(raw,self.vectors,self.nnz,2)

    def test_false_output_alias(self):
        raw=self.snapshot(3);raw['y_local_buf'][1, 2, 0] = 1
        with self.assertRaisesRegex(ValueError,'Output alias'):
            v.validate(raw,self.vectors,self.nnz,3)

    def test_nonroot_or_stale_clocks(self):
        for epoch in (1,2):
            raw=self.snapshot(epoch);raw['time_words'][0, 0, 0] = 1
            with self.assertRaisesRegex(ValueError,'Same-root'):
                v.validate(raw,self.vectors,self.nnz,epoch)

    def test_missing_symbol(self):
        raw=self.snapshot(1);del raw['q_ready_result']
        with self.assertRaisesRegex(ValueError,'symbol inventory'):
            v.validate(raw,self.vectors,self.nnz,1)


if __name__=='__main__':unittest.main(verbosity=2)
