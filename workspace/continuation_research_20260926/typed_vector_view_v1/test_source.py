"""Host/source checks only; neither CSL compilation nor native pointer qualification."""
import hashlib
import importlib.util
import json
from pathlib import Path
import unittest
import numpy as np
import derive

HERE = Path(__file__).resolve().parent


class SourceTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.raw = (derive.PARENT/'manifest.json').read_bytes()
        cls.parent = json.loads(cls.raw)
        cls.kernel = (derive.PARENT/'source/kernel.csl').read_bytes()
        cls.changed = derive.transform(cls.kernel)

    def test_exact_parent_and_all_sources(self):
        self.assertEqual(hashlib.sha256(self.raw).hexdigest(), derive.PARENT_SHA)
        self.assertEqual(len(self.parent['sources']), 1004)
        for name, pin in self.parent['sources'].items():
            self.assertEqual(derive.ident((derive.PARENT/'source'/name).read_bytes()), pin)

    def test_only_accessor_changes(self):
        self.assertEqual(self.changed.replace(derive.AFTER.encode(), derive.BEFORE.encode()), self.kernel)
        self.assertEqual(self.changed.count(b'@ptrcast'), 1)
        self.assertIn(b'var compact_bits = @zeros([VECTOR_SIZE]u32);', self.changed)
        self.assertIn(b'const values: [*]f32 = @ptrcast([*]f32, &compact_bits);', self.changed)
        self.assertNotIn(b'@as(f32, compact_bits', self.changed)

    def test_changed_or_duplicate_anchor_rejected(self):
        for raw in (self.kernel.replace(derive.BEFORE.encode(), b''), self.kernel+derive.BEFORE.encode()):
            with self.assertRaises(ValueError):
                derive.transform(raw)

    def test_runtime_view_is_address_not_numeric_conversion(self):
        # Host bit-pattern model only. Native alias handling is explicitly unproven.
        special = np.array([0, 0x80000000, 1, 0x007fffff, 0x00800000, 0x3f800000,
                            0x7f800000, 0xff800000, 0x7fc00000, 0x7f800001, 0xffffffff], dtype='<u4')
        rng = np.random.default_rng(260926)
        words = np.concatenate([special, rng.integers(0, 2**32, size=100000, dtype=np.uint32)])
        floats = words.view('<f4')
        self.assertTrue(np.shares_memory(words, floats))
        np.testing.assert_array_equal(floats.view('<u4'), words)
        words[12] = 0x40000000
        self.assertEqual(float(floats[12]), 2.0)
        words[12] = 0x7fc00000
        self.assertEqual(int(floats.view('<u4')[12]), 0x7fc00000)

    def test_all_actual_active_indices_are_in_same_compact_storage(self):
        path = HERE.parent/'operator_harness_v1/fixture-v1/initialization.npz'
        self.assertEqual(hashlib.sha256(path.read_bytes()).hexdigest(),
                         'a5dcd623cff8c0e24969ea3aac0018ee5eb82a41ce7d8e3ad39f377c5d72da8b')
        count = 0
        with np.load(path, allow_pickle=False) as fixture:
            self.assertEqual(fixture['csr_columns_compact'].shape, (1000, 1327))
            for owner in range(1000):
                terms = int(fixture['csr_rowptr'][owner, 3])
                extent = int(fixture['compact_slots'][owner])
                indices = fixture['csr_columns_compact'][owner, :terms]
                self.assertTrue(np.all(indices < extent))
                self.assertGreaterEqual(extent, 456); self.assertLessEqual(extent, 681)
                count += terms
        self.assertEqual(count, 1259670)


if __name__ == '__main__':
    unittest.main()
