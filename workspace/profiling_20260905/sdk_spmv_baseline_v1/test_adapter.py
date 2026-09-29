"""Compiler-free adapter tests against authenticated official host functions."""
import copy
from pathlib import Path
import unittest

import numpy as np
from scipy import sparse

import adapter as a
from upstream import load_upstream


def fixture(n=7):
    diag = np.arange(1, n + 1, dtype=np.float32)
    lengths = np.zeros(n, np.uint32)
    columns = np.zeros((n, 4), np.uint32)
    values = np.zeros((n, 4), np.float32)
    entries = {0: [(n - 1, np.float32(-0.0)), (1, np.float32(2.5))],
               1: [(0, np.float32(0.0))], 3: [(1, np.float32(-3.25)), (n - 1, np.float32(7.0))]}
    for row, pairs in entries.items():
        lengths[row] = len(pairs)
        for slot, (col, val) in enumerate(pairs):
            columns[row, slot], values[row, slot] = col, val
    return diag, lengths, columns, values


class AdapterTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.up = load_upstream(Path(__file__).resolve().parent / 'vendor-v1')

    def test_ell_coordinates_zeros_asymmetry_and_no_mutation(self):
        inputs = fixture()
        before = [x.copy() for x in inputs]
        converted = a.ell_to_sparse(*inputs)
        self.assertEqual(converted['csr'].nnz, 12)
        self.assertEqual(converted['stats']['explicit_zero_slots'], 2)
        self.assertEqual(converted['stats']['negative_zero_slots'], 1)
        coords = converted['coordinates']
        i = np.flatnonzero((coords['rows'] == 0) & (coords['columns'] == 6))[0]
        self.assertEqual(int(coords['values'].view(np.uint32)[i]), 0x80000000)
        self.assertEqual(float(converted['csr'][0, 1]), 2.5)
        self.assertEqual(float(converted['csr'][1, 0]), 0.0)
        for x, y in zip(inputs, before): a.bits_equal(x, y, 'source preserved')

    def test_inactive_ell_padding_is_not_read(self):
        inputs = list(fixture())
        for row, length in enumerate(inputs[1]):
            inputs[2][row, int(length):] = np.iinfo(np.uint32).max
            inputs[3][row, int(length):] = np.nan
        converted = a.ell_to_sparse(*inputs)
        self.assertEqual(converted['csr'].nnz, 12)
        self.assertTrue(np.all(np.isfinite(converted['csr'].data)))

    def test_invalid_ell_rejected(self):
        for kind in ('diag_nan', 'active_nan', 'active_inf', 'outside', 'length', 'duplicate', 'diagonal_duplicate', 'dtype'):
            inputs = list(fixture())
            if kind == 'diag_nan': inputs[0][0] = np.nan
            elif kind == 'active_nan': inputs[3][0, 0] = np.nan
            elif kind == 'active_inf': inputs[3][0, 0] = np.inf
            elif kind == 'outside': inputs[2][0, 0] = 7
            elif kind == 'length': inputs[1][0] = 5
            elif kind == 'duplicate': inputs[2][0, 1] = inputs[2][0, 0]
            elif kind == 'diagonal_duplicate': inputs[2][0, 0] = 0
            elif kind == 'dtype': inputs[0] = inputs[0].astype(np.float64)
            with self.subTest(kind=kind), self.assertRaises(ValueError): a.ell_to_sparse(*inputs)

    def test_official_matrix_pack_independent_roundtrip_deterministic(self):
        inputs = fixture()
        converted = a.ell_to_sparse(*inputs)
        for width, height in ((3, 2), (2, 3), (9, 8), (1, 1)):
            with self.subTest(width=width, height=height):
                p = a.build_matrix_payload(*inputs, width=width, height=height, upstream=self.up)
                self.assertEqual(a.validate_matrix_payload(p, converted)['stored_entries'], 12)
                q = a.build_matrix_payload(*inputs, width=width, height=height, upstream=self.up)
                for name in a.MATRIX_ARRAYS:
                    a.bits_equal(p['matrix_info'][name], q['matrix_info'][name], 'deterministic matrix')
                    a.bits_equal(p['wire'][name], q['wire'][name], 'deterministic wire')

    def test_empty_blocks_have_zero_counts_and_padding(self):
        diag = np.arange(1, 6, dtype=np.float32)
        inputs = (diag, np.zeros(5, np.uint32), np.zeros((5, 0), np.uint32), np.zeros((5, 0), np.float32))
        p = a.build_matrix_payload(*inputs, width=3, height=2, upstream=self.up)
        self.assertGreater(p['validation']['empty_blocks'], 0)
        self.assertEqual(int(p['matrix_info']['local_nnz'].sum()), 5)

    def test_payload_mutations_rejected(self):
        inputs = fixture()
        converted = a.ell_to_sparse(*inputs)
        base = a.build_matrix_payload(*inputs, width=3, height=2, upstream=self.up)
        for name in a.MATRIX_ARRAYS:
            p = copy.deepcopy(base)
            flat = p['matrix_info'][name].reshape(-1)
            if flat.dtype == np.float32:
                flat[0] = np.float32(1234)
            else:
                flat[0] = np.uint16(int(flat[0]) + 1)
            with self.subTest(name=name), self.assertRaises(ValueError): a.validate_matrix_payload(p, converted)
        p = copy.deepcopy(base)
        p['wire']['local_nnz'][0] ^= np.uint32(65536)
        with self.assertRaises(ValueError): a.validate_matrix_payload(p, converted)

    def test_explicit_zero_elimination_and_sign_change_rejected(self):
        inputs = fixture()
        converted = a.ell_to_sparse(*inputs)
        base = a.build_matrix_payload(*inputs, width=3, height=2, upstream=self.up)
        p = copy.deepcopy(base)
        data = p['matrix_info']['mat_vals_buf']
        negative = np.argwhere(data.view(np.uint32) == 0x80000000)[0]
        data[tuple(negative)] = np.float32(0.0)
        with self.assertRaises(ValueError): a.validate_matrix_payload(p, converted)
        c = copy.deepcopy(converted)
        c['csr'].eliminate_zeros()
        with self.assertRaises(ValueError): a.validate_matrix_payload(base, c)

    def test_preprocess_mutation_is_rejected_without_touching_inputs(self):
        inputs = fixture()
        before = [x.copy() for x in inputs]
        functions = dict(self.up)
        def mutate(*args):
            info = self.up['preprocess'](*args)
            args[-1][0] = np.float32(9876)
            return info
        functions['preprocess'] = mutate
        with self.assertRaises(ValueError): a.build_matrix_payload(*inputs, width=3, height=2, upstream=functions)
        for x, y in zip(inputs, before): a.bits_equal(x, y, 'input preserved after bad upstream')

    def test_u16_counts_guard_before_preprocess(self):
        n = 256
        diag = np.ones(n, np.float32)
        cols = np.array([[j for j in range(n) if j != i] for i in range(n)], np.uint32)
        inputs = (diag, np.full(n, n - 1, np.uint32), cols, np.ones_like(cols, dtype=np.float32))
        def forbidden(*args): self.fail('Overflow reached upstream preprocessing')
        with self.assertRaisesRegex(ValueError, 'u16 guard'):
            a.build_matrix_payload(*inputs, width=1, height=1, upstream={'preprocess': forbidden})

    def test_u16_local_index_guard(self):
        converted = {'csr': sparse.csr_matrix((65537, 65537), dtype=np.float32),
                     'coordinates': {'rows': np.array([65536], np.int64), 'columns': np.array([0], np.int64),
                                     'values': np.array([1], np.float32)}}
        with self.assertRaisesRegex(ValueError, 'row index'): a._block_stats(converted, 1, 1)
        converted['coordinates']['rows'][0] = 0
        converted['coordinates']['columns'][0] = 65536
        with self.assertRaisesRegex(ValueError, 'column index'): a._block_stats(converted, 1, 1)

    def test_source_aware_vector_maps_padding_and_signed_zero(self):
        for n, width, height in ((13, 2, 2), (7, 3, 2), (7, 2, 3), (105, 15, 7), (5, 9, 8)):
            vectors = np.column_stack((np.arange(n, dtype=np.float32), -np.arange(n, dtype=np.float32)))
            x = a.pack_x(vectors, width, height, self.up)
            y = a.pack_y(vectors, width, height, self.up)
            a.bits_equal(a.unpack_x(x, n, width, height, self.up), vectors, 'x exact')
            a.bits_equal(a.unpack_y(y, n, width, height, self.up), vectors, 'y exact')
            x_ids = a._vector_ids(n, width, height, 'x')
            self.assertTrue(np.all(x[x_ids < 0] == 1.0))
            for rhs in range(2):
                wire = a.wire_encode(x[..., rhs], self.up)
                a.bits_equal(a.wire_decode(wire, height, width, x.shape[2], np.float32, self.up), x[..., rhs], 'x wire')

    def test_x_and_y_owners_differ_even_when_local_length_one(self):
        plan = a.ownership_plan(105, 15, 7)
        for item in plan['rows']:
            g = item['row']
            self.assertEqual(item['pcg'], {'rank': g, 'local_index': 0})
            self.assertEqual(item['sdk_y'], item['pcg'])
            self.assertEqual(item['sdk_x'], {'rank': 15 * (g % 7) + g // 7, 'local_index': 0})
        self.assertNotEqual(plan['rows'][1]['sdk_x'], plan['rows'][1]['sdk_y'])
        with self.assertRaises(ValueError): a.ownership_plan(104, 15, 7)

    def test_output_padding_is_not_scientific_data(self):
        vectors = np.arange(26, dtype=np.float32).reshape(13, 2)
        y = a.pack_y(vectors, 2, 2, self.up)
        ids = a._vector_ids(13, 2, 2, 'y')
        y[ids < 0] = np.nan
        a.bits_equal(a.unpack_y(y, 13, 2, 2, self.up), vectors, 'padding ignored')
        x = a.pack_x(vectors, 2, 2, self.up)
        x[a._vector_ids(13, 2, 2, 'x') < 0] = 0.0
        with self.assertRaises(ValueError): a.unpack_x(x, 13, 2, 2, self.up)

    def test_wire_order_and_low16_scalar_semantics(self):
        hwl = np.array([[[0, 65535], [0x1234, 0x8000], [1, 2]],
                        [[3, 4], [5, 6], [7, 8]]], dtype=np.uint16)
        wire = a.wire_encode(hwl, self.up)
        self.assertEqual(wire.dtype, np.uint32)
        self.assertEqual(len(wire), hwl.size)
        np.testing.assert_array_equal(wire, hwl.ravel(order='F').astype(np.uint32))
        self.assertTrue(np.all(wire >> 16 == 0))
        contaminated = wire | np.uint32(0xBEEF0000)
        a.bits_equal(a.wire_decode(contaminated, 2, 3, 2, np.uint16, self.up), hwl, 'D2H low word')
        with self.assertRaises(ValueError): a.wire_encode(hwl.astype(np.uint32), self.up)
        with self.assertRaises(ValueError): a.wire_decode(wire[:-1], 2, 3, 2, np.uint16, self.up)

    def test_bad_upstream_vector_or_wire_order_rejected(self):
        functions = dict(self.up)
        functions['hwl_to_oned_colmajor'] = lambda h, w, l, x, dtype: x.ravel(order='C').astype(dtype)
        with self.assertRaises(ValueError): a.wire_encode(np.arange(12, dtype=np.float32).reshape(2, 3, 2), functions)
        functions = dict(self.up)
        functions['dist_x_to_hwl'] = lambda n, x, length, w, h: np.zeros((h, w, length), np.float32)
        with self.assertRaises(ValueError): a.pack_x(np.ones((7, 2), np.float32), 3, 2, functions)
        functions['dist_x_to_hwl'] = lambda n, x, length, w, h: np.ones((h, w, length), np.float64)
        with self.assertRaises(ValueError): a.pack_x(np.ones((7, 2), np.float32), 3, 2, functions)
        functions['dist_x_to_hwl'] = lambda n, x, length, w, h: np.ones(1, np.float32)
        with self.assertRaises(ValueError): a.pack_x(np.ones((7, 2), np.float32), 3, 2, functions)


if __name__ == '__main__':
    unittest.main()
