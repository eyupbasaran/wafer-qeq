"""Tiny source/order tests; no SDK, native run, reference solve or production input."""
import importlib.util
import unittest
import numpy as np
import derive
import model


class PairedTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.old, cls.new = derive.derive()
        cls.text = cls.new['kernel.csl'].decode()

    def test_closed_source_preservation(self):
        self.assertEqual(len(self.old), 39)
        self.assertEqual({n for n in self.old if self.old[n] != self.new[n]}, {'kernel.csl', 'layout.csl'})
        self.assertEqual(sum(n.startswith('matrix/') for n in self.old), 35)
        self.assertNotIn('pilot_', self.text)

    def test_scalar_arithmetic_and_csr_validation_preserved(self):
        old = self.old['kernel.csl'].decode().replace('\r\n', '\n')
        for begin, end in [('fn regular(', 'fn validate_input_matrix()'),
                           ('    if (csr_rowptr[0]', '\n}\n\nfn complete_rows')]:
            a = old[old.index(begin):old.index(end, old.index(begin))]
            new_end = 'fn source_lane(' if begin == 'fn regular(' else end
            b = self.text[self.text.index(begin):self.text.index(new_end, self.text.index(begin))]
            self.assertEqual(a.rstrip(), b.rstrip())

    def test_only_declared_gather_changes(self):
        old = self.old['kernel.csl'].decode().replace('\r\n', '\n')
        extract = lambda x: x[x.index(derive.BEGIN):x.index(derive.END)+len(derive.END)]
        self.assertEqual(extract(self.text), derive.transform_gather(extract(old)))
        self.assertEqual(derive.length_function().count('@set_dsd_length'), 12)
        self.assertEqual(self.text.count('@bind_local_task('), 3)

    def test_layout_only_export_changes(self):
        old, new = [self.old['layout.csl'].decode(), self.new['layout.csl'].decode()]
        strip = lambda x: [s.strip() for s in x.splitlines() if '@export_name(' not in s]
        self.assertEqual(strip(old), strip(new))
        self.assertIn('@export_name("start_sum", fn()void)', new)

    def test_timestamp_enable_and_operation_reset(self):
        start = self.text[self.text.index('fn start() void {'):self.text.index('fn start_sum()')]
        self.assertEqual(start.count('timestamp.enable_tsc();'), 1)
        self.assertLess(start.index('timestamp.enable_tsc();'), start.index('reduce_mod.allreduce'))
        self.assertIn('output_bits[j] = POISON', start)
        self.assertIn('for (@range(u16, 18))', start)
        self.assertIn('operator_lifecycle[3] != 0', start)
        self.assertIn('for (@range(u16, 2 * N)) |j| { global_q[j] = 0.0; }', self.text)

    def test_mask_packing_and_inactive_poison(self):
        bits = np.arange(210, dtype='f4').reshape(35, 2, 3).view('u4')
        bits[0, 0, 0] = np.uint32(0x80000000)
        for mask, active in [(1, (0,)), (2, (1,)), (3, (0, 1))]:
            packed = model.pack_owner_bits(bits, mask)
            expected = bits[:, active, :].transpose(0, 2, 1).copy().reshape(35, -1)
            expected[(expected & np.uint32(0x7fffffff)) == 0] = 0
            np.testing.assert_array_equal(packed, expected)
        bad = bits.copy(); bad[:, 1, :] = np.uint32(0x7fc0c0de)
        self.assertEqual(model.pack_owner_bits(bad, 1).shape, (35, 3))
        with self.assertRaises(ValueError):
            model.pack_owner_bits(bad, 3)
        for mask in (0, 4, -1):
            with self.assertRaises(ValueError):
                model.pack_owner_bits(bits, mask)

    def test_repeated_width_and_value_changes_async_model(self):
        base = np.arange(210, dtype='f4').reshape(35, 2, 3)
        for policy in ('fifo_send_first', 'fifo_recv_first', 'random_17', 'random_43'):
            session = model.GatherSession(policy)
            for epoch, mask in enumerate((3, 2, 1, 3), 1):
                source = np.add(base, np.float32(epoch * 217), dtype='f4').view('u4')
                source[0, :, 0] = np.uint32(0x80000000)
                report = session.run(source, mask)
                width = len(model.lanes(mask))
                self.assertEqual(report['payload_words'], 105 * width * 34)
                self.assertEqual(report['completed_owners'], 35)
                self.assertEqual(report['epoch'], epoch)
                self.assertTrue(report['all_owner_bits_equal'])
                self.assertTrue(np.all(session.backing[:, 105*width:] == 0))
            self.assertEqual(session.epoch, 4)

    def test_lane_arithmetic_exact_against_separate_order(self):
        values = np.array([1, 1, 1, -1, .5, -.25, 2], dtype='f4')
        columns = np.array([0, 1, 2, 0, 1, 3, 4], dtype='i4')
        rowptr = np.array([0, 3, 3, 7], dtype='i4')
        vectors = np.array([[2**25, -2**25], [1, -1], [-2**25, 2**25], [3, -4], [5, 6]], dtype='f4')
        for mode in (0, 1):
            for mask in (3, 2, 1, 3):
                output, terms = model.paired_csr(values, columns, rowptr, vectors, mask, mode)
                self.assertEqual(terms, len(values) * len(model.lanes(mask)))
                for lane in (0, 1):
                    if lane in model.lanes(mask):
                        np.testing.assert_array_equal(output[lane], model.separate_lane(values, columns, rowptr, vectors[:, lane], mode))
                    else:
                        self.assertTrue(np.all(output[lane] == model.POISON))
                if mask != 2:
                    self.assertEqual(output[0, 0], np.float32(1 if mode else 0).view('u4'))

    def test_explicit_product_rounding_and_zero_rows(self):
        values = np.array([-1, 1 + 2**-23], dtype='f4')
        columns = np.array([0, 1], dtype='i4'); rowptr = np.array([0, 2, 2, 2], dtype='i4')
        vectors = np.array([[1, -1], [1 - 2**-23, -(1 - 2**-23)]], dtype='f4')
        for mode in (0, 1):
            output, terms = model.paired_csr(values, columns, rowptr, vectors, 3, mode)
            self.assertEqual(terms, 4)
            self.assertTrue(np.all(output == 0))

    def test_invalid_arithmetic_and_csr_fail_closed(self):
        with np.errstate(all='ignore'):
            with self.assertRaises(ValueError):
                model.mul(np.float32(3e38), np.float32(3e38))
        for bad in (np.float32(np.inf), np.float32(np.nan), np.array(1, dtype='u4').view('f4')):
            with self.assertRaises(ValueError):
                model.regular(bad)
        with self.assertRaises(ValueError):
            model.paired_csr(np.ones(2, dtype='f4'), [0, 0], [0, 2, 2, 2], np.ones((2, 2), dtype='f4'), 3, 0)

    def test_four_word_sum_against_two_scalar_associations(self):
        path = derive.HERE.parent / 'source_tools/native_sum.py'
        self.assertEqual(derive.identity(path.read_bytes())['sha256'], 'c045bd0d482ff8957d796502733ae3265bac0fdcf4bf77d616d8858d453eeae0')
        spec = importlib.util.spec_from_file_location('retained_cho_sum', path)
        parent = importlib.util.module_from_spec(spec); spec.loader.exec_module(parent)
        values = np.arange(70, dtype='f4').reshape(35, 2) / np.float32(8)
        values[::2, 0] *= np.float32(-1)
        for _ in range(3):
            result = model.guarded_sum(values)
            for lane in (0, 1):
                self.assertEqual(result[lane].view('u4'), parent.reduce_local(values[:, lane]).view('u4'))
            np.testing.assert_array_equal(result[2:], np.array([35, 0], dtype='f4'))
            values[:, 1] = np.float32(0)
        errors = np.zeros(35, dtype='f4'); errors[-1] = 1
        with self.assertRaises(ValueError):
            model.guarded_sum(values, errors)
        malformed = np.column_stack((values, np.ones(35, dtype='f4'), np.zeros(35, dtype='f4')))
        malformed[0, 2] = 0
        self.assertNotEqual(model.reduce_words(malformed)[2], np.float32(35))

    def test_h_precheck_disagreement_propagates_before_gather(self):
        for field, changed in ((0, 2), (1, 1), (2, 2), (3, 1)):
            words = np.tile(np.array([1, 0, 1, 0], dtype='f4'), (35, 1))
            words[3, field] = changed
            maximum = np.max(words, axis=0)
            errors = np.any(words[:, :3] != maximum[:3], axis=1) | (maximum[3] != 0)
            self.assertGreater(int(errors.sum()), 0)
        self.assertIn('if (status[2] != 0) { begin_done(); return; }', self.text)


if __name__ == '__main__':
    unittest.main()
