"""Independent local-only review of the frozen SDK q55/q48 bridge fixture."""
from fractions import Fraction
import hashlib
import importlib.util
import json
from pathlib import Path
import unittest

import numpy as np
from scipy import sparse

HERE = Path(__file__).resolve().parent
FIXTURE = HERE.parent / 'fixture-v1'
ROOT = HERE.parents[2]


def load(path):
    with np.load(path, allow_pickle=False) as archive:
        return {name: archive[name].copy() for name in archive.files}


def module(path):
    spec = importlib.util.spec_from_file_location('review_bridge_producer', path)
    result = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(result)
    return result


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def integer_at_149(value):
    # Independent binary64 exact conversion: every FP32 value embeds exactly.
    # Do not reuse either bit-decoder from the producing helper/math modules.
    numerator, denominator = float(value).as_integer_ratio()
    assert denominator > 0 and denominator & (denominator - 1) == 0
    exponent = denominator.bit_length() - 1
    assert exponent <= 149
    return numerator << (149 - exponent)


class FixtureReview(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.producer = module(HERE.parent / 'prepare.py')
        cls.manifest = json.loads((FIXTURE / 'manifest.json').read_text())
        cls.oracle = load(FIXTURE / 'oracle-LOCAL-ONLY.npz')
        cls.inputs = load(FIXTURE / 'inputs.npz')
        cls.source = cls.manifest['source_identities']
        cls.matrix = sparse.load_npz(cls.source['matrix']['path'])
        cls.geo_init = load(cls.source['geometric_initialization']['path'])
        cls.geo_inputs = load(cls.source['geometric_inputs']['path'])
        cls.packed = load(cls.source['seed0_matrix_arrays']['path'])
        cls.math = cls.producer.module(Path(cls.source['independent_math']['path']))

    def test_01_identity_and_oracle_separation(self):
        self.assertEqual(self.manifest['status'], 'PASS_LOCAL_SDK_BRIDGE_FIXTURE_ONLY')
        for name, record in self.source.items():
            path = Path(record['path'])
            self.assertEqual(path.stat().st_size, record['bytes'], name)
            self.assertEqual(sha(path), record['sha256'], name)
        for name, path in [('producer', HERE.parent / 'prepare.py'),
                           ('input_archive', FIXTURE / 'inputs.npz'),
                           ('local_oracle_archive', FIXTURE / 'oracle-LOCAL-ONLY.npz')]:
            self.assertEqual(sha(path), self.manifest[name]['sha256'], name)
            self.assertEqual(path.stat().st_size, self.manifest[name]['bytes'], name)
        self.assertEqual(set(self.inputs), {'input_bits', 'run_config'})
        self.assertEqual(self.inputs['input_bits'].shape, (25, 40, 6))
        self.assertEqual(self.inputs['run_config'].shape, (25, 40, 2))
        for value in self.inputs.values():
            self.assertEqual(value.dtype, np.dtype('<u4'))
        self.assertTrue(np.all(self.inputs['run_config'][..., 0] == 1))
        self.assertTrue(np.all(self.inputs['run_config'][..., 1] == 0))
        self.assertFalse(self.manifest['native_execution'])
        self.assertFalse(self.manifest['full_solver_executed'])
        self.assertIsNone(self.manifest['performance_result'])

    def test_02_mapping_by_scatter_and_every_owner(self):
        o = self.oracle
        s, si = o['seed_new_to_old'], o['seed_old_to_new']
        g, gi = o['geometric_new_to_old'], o['geometric_old_to_new']
        for direct, inverse in [(s, si), (g, gi)]:
            np.testing.assert_array_equal(np.sort(direct), np.arange(3000))
            np.testing.assert_array_equal(direct[inverse], np.arange(3000))
        np.testing.assert_array_equal(s, np.random.default_rng(0).permutation(3000))
        original = np.empty((3000, 2), dtype='<u4')
        for y, x, lane in np.ndindex(25, 40, 3):
            owner = 3 * (40 * y + x) + lane
            for epoch in range(2):
                original[int(g[owner]), epoch] = self.geo_inputs['input_bits'][y, x, 3 * epoch + lane]
        np.testing.assert_array_equal(original, o['source_original_raw_bits'])
        checkpoint = load(self.source['checkpoint']['path'])
        for y, x, lane in np.ndindex(25, 40, 3):
            owner = 3 * (40 * y + x) + lane
            for epoch, key in enumerate(('q55', 'q48')):
                raw = original[int(s[owner]), epoch]
                self.assertEqual(raw, checkpoint[key][owner])
                expected = np.uint32(0) if (int(raw) & 0x7fffffff) == 0 else raw
                self.assertEqual(self.inputs['input_bits'][y, x, 3 * epoch + lane], expected)
                self.assertEqual(o['effective_sdk_bits'][owner, epoch], expected)
        np.testing.assert_array_equal(o['effective_original_bits'], o['effective_sdk_bits'][si])
        self.assertEqual(int(np.count_nonzero(original != o['effective_original_bits'])), 0)

    def test_03_all_owner_matrix_coordinates_bits_and_padding(self):
        # Independently build CSR triplets in ORIGINAL coordinates, using seed
        # inverse mapping rather than the producer's permuted-CSR comparison.
        p, s = self.packed, self.oracle['seed_new_to_old']
        all_rows, all_cols, all_words = [], [], []
        for y, x in np.ndindex(25, 40):
            b = {name[6:]: value[y, x] for name, value in p.items() if name.startswith('input_')}
            nz, nc, nr = [int(b[k][0]) for k in ('local_nnz', 'local_nnz_cols', 'local_nnz_rows')]
            self.assertTrue(0 <= nz <= 1380 and 0 <= nc <= 75 and 0 <= nr <= 120)
            self.assertTrue(np.all(np.diff(b['y_rows_init_buf'][:nr].astype('i8')) > 0))
            self.assertTrue(np.all(np.diff(b['mat_col_idx_buf'][:nc].astype('i8')) > 0))
            end = 0
            for column_slot in range(nc):
                begin = int(b['mat_col_loc_buf'][column_slot])
                count = int(b['mat_col_len_buf'][column_slot])
                self.assertEqual(begin, end)
                self.assertGreater(count, 0)
                end += count
                self.assertLessEqual(end, nz)
                slots = b['mat_rows_buf'][begin:end].astype('i8')
                self.assertTrue(np.all(slots < nr))
                self.assertTrue(np.all(np.diff(slots) > 0))
                relative_rows = b['y_rows_init_buf'][slots].astype('i8')
                relative_col = int(b['mat_col_idx_buf'][column_slot])
                self.assertTrue(np.all(relative_rows < 120))
                self.assertLess(relative_col, 75)
                all_rows.extend(s[120 * y + relative_rows].tolist())
                all_cols.extend([int(s[75 * x + relative_col])] * count)
                all_words.extend(b['mat_vals_buf'][begin:end].view('<u4').tolist())
            self.assertEqual(end, nz)
            for name, used in [('mat_vals_buf', nz), ('mat_rows_buf', nz),
                               ('mat_col_idx_buf', nc), ('mat_col_loc_buf', nc),
                               ('mat_col_len_buf', nc), ('y_rows_init_buf', nr)]:
                self.assertFalse(np.any(b[name][used:].view('u1')))
        keys = np.asarray(all_rows, dtype='i8') * 3000 + np.asarray(all_cols, dtype='i8')
        order = np.argsort(keys)
        keys = keys[order]
        self.assertEqual(len(keys), 1259670)
        self.assertTrue(np.all(np.diff(keys) > 0))
        expected_keys = np.repeat(np.arange(3000), np.diff(self.matrix.indptr)) * 3000 + self.matrix.indices
        np.testing.assert_array_equal(keys, expected_keys)
        np.testing.assert_array_equal(np.asarray(all_words, dtype='<u4')[order], self.matrix.data.view('<u4'))

    def test_04_independent_integer_all_dots_and_bounds(self):
        matrix, oracle = self.matrix, self.oracle
        coefficients = [integer_at_149(v) for v in matrix.data]
        vectors = [[integer_at_149(v) for v in oracle['effective_original_bits'][:, e].copy().view('<f4')] for e in range(2)]
        denom = 2**24 - 117
        max_finite_fixed = ((2**24 - 1) * 2**104) << 298
        checked = 0
        for row in range(3000):
            for epoch in range(2):
                total = absolute = 0
                grid = int(oracle['product_grid_exponents'][row, epoch])
                self.assertGreaterEqual(grid, -126)
                quantum = 1 << (grid + 298)
                for pos in range(int(matrix.indptr[row]), int(matrix.indptr[row + 1])):
                    term = coefficients[pos] * vectors[epoch][int(matrix.indices[pos])]
                    self.assertEqual(term % quantum, 0)
                    total += term
                    absolute += abs(term)
                self.assertEqual(total, int(oracle['exact_sum_numerators'][row, epoch]) * quantum)
                self.assertEqual(absolute, int(oracle['abs_sum_numerators'][row, epoch]) * quantum)
                self.assertLess(absolute * (denom + 117), max_finite_fixed * denom)
                checked += 1
        self.assertEqual(checked, 6000)
        self.assertEqual(int(oracle['product_grid_exponents'].min()), -99)

    def test_05_sign_zero_and_irregular_rejection(self):
        values = np.asarray([0, 0x80000000, 0x3f800000, 0xbf800000], dtype='<u4')
        before = values.copy()
        np.testing.assert_array_equal(self.producer.canonical(values), [0, 0, 0x3f800000, 0xbf800000])
        np.testing.assert_array_equal(values, before)
        self.assertEqual(self.math.exact_fp32(values[0]), self.math.exact_fp32(values[1]))
        self.math.validate_regular(values, 'Zero/sign test')
        for word in [1, 0x80000001, 0x7f800000, 0xff800000, 0x7fc00000]:
            with self.assertRaises(ValueError):
                self.math.validate_regular(np.asarray([word], dtype='<u4'), 'Mutation')

    def test_06_exact_acceptance_and_mutations(self):
        o = self.oracle
        reference = o['reference64'].astype('<f4').view('<u4')
        self.assertTrue(self.producer.audit_original(reference, o, self.math)['accepted'])
        geo_oracle = load(self.source['geometric_oracle']['path'])['output_bits'].reshape(1000, 6)
        neumaier = np.column_stack([geo_oracle[:, 3 * e:3 * e + 3].reshape(3000) for e in range(2)])[o['geometric_old_to_new']]
        self.assertTrue(self.producer.audit_original(neumaier, o, self.math)['accepted'])
        for row, epoch in np.ndindex(3000, 2):
            grid = int(o['product_grid_exponents'][row, epoch])
            unit = Fraction(2)**grid
            exact = int(o['exact_sum_numerators'][row, epoch]) * unit
            bound = Fraction(117, 2**24 - 117) * int(o['abs_sum_numerators'][row, epoch]) * unit
            output = Fraction.from_float(float(neumaier[row, epoch:epoch + 1].copy().view('<f4')[0]))
            self.assertLessEqual(abs(output - exact), bound)
        changed = reference.copy()
        changed[2999, 1] = np.uint32(0x7f7fffff)
        self.assertFalse(self.producer.audit_original(changed, o, self.math)['accepted'])
        for word in [1, 0x7f800000, 0x7fc00000]:
            changed[2999, 1] = np.uint32(word)
            with self.assertRaises(ValueError):
                self.producer.audit_original(changed, o, self.math)
        for changed in [reference.T.copy(), reference.astype('u8')]:
            with self.assertRaises(ValueError):
                self.producer.audit_original(changed, o, self.math)


if __name__ == '__main__':
    unittest.main(verbosity=2)
