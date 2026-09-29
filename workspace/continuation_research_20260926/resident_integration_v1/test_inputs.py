import unittest
import numpy as np
import prepare_inputs as p


class Inputs(unittest.TestCase):
    def data(self):
        x = np.arange(6, dtype='<f4')
        b = np.arange(1, 7, dtype='<f4')
        return {'chi': x, 'B': b, 'w': b.copy()}

    def test_all_bits_and_owner_layout(self):
        permutation = np.asarray([3, 0, 5, 1, 4, 2], dtype='<i8')
        inverse = np.argsort(permutation).astype('<i8')
        data = self.data()
        actual = p.compose(data, permutation, inverse).view('<f4')
        np.testing.assert_array_equal(actual[:, :3].reshape(-1), data['chi'][permutation])
        np.testing.assert_array_equal(actual[:, 3:].reshape(-1), data['B'][permutation])

    def test_reject_old_solution_field(self):
        data = self.data(); data['q'] = np.zeros(6, dtype='f4')
        with self.assertRaises(ValueError):
            p.compose(data, np.arange(6), np.arange(6))

    def test_reject_invalid_method_input(self):
        for key, value in (('chi', np.nan), ('chi', np.inf), ('chi', np.float32(1e-40)), ('B', -1)):
            data = self.data(); data[key][0] = value
            with self.assertRaises(ValueError):
                p.compose(data, np.arange(6, dtype='i8'), np.arange(6, dtype='i8'))

    def test_reject_changed_B_or_nonbijection(self):
        data = self.data(); data['w'][0] = 2
        with self.assertRaises(ValueError):
            p.compose(data, np.arange(6, dtype='i8'), np.arange(6, dtype='i8'))
        with self.assertRaises(ValueError):
            p.compose(self.data(), np.zeros(6, dtype='i8'), np.arange(6, dtype='i8'))


if __name__ == '__main__':
    unittest.main()
