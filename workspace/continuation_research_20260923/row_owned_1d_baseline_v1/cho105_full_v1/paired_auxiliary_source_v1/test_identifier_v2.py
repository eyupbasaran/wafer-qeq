"""Identifier alpha-equivalence only; no native or new numerical case."""
import re
import unittest
import prepare_identifier_v2 as p


class IdentifierTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.meta, cls.old, cls.new, cls.carried, cls.qualification = p.collect()

    def test_exact_two_token_delta_and_inverse(self):
        self.assertEqual({n for n in self.old if self.old[n] != self.new[n]}, {'kernel.csl'})
        self.assertEqual(self.new['kernel.csl'].replace(p.AFTER, p.BEFORE), self.old['kernel.csl'])
        self.assertEqual(len(re.findall(rb'\bpacked_index\b', self.new['kernel.csl'])), 2)
        self.assertFalse(re.search(rb'\bpacked\b', self.new['kernel.csl']))

    def test_unchanged_geometry_ABI_clocks_and_policy(self):
        self.assertEqual(len(self.new), 39)
        self.assertEqual(self.meta['abi_version'], 8)
        self.assertEqual(len(self.meta['abi']), 22)
        self.assertEqual(self.meta['entrypoints'], ['start'])
        self.assertEqual(self.new['kernel.csl'].count(b'timestamp.enable_tsc();'), 1)
        self.assertEqual(self.new['layout.csl'], self.old['layout.csl'])
        self.assertEqual(self.meta['final_online_eta'], 5e-7)
        self.assertEqual(self.meta['max_updates_per_RHS'], 400)
        self.assertFalse(self.meta['compiled_memory_fit_proven'])

    def test_lane_function_truth_table(self):
        # Only the bound formal's spelling changes; mask2 selects t for packed lane0.
        expected = {1: [0], 2: [1], 3: [0, 1]}
        for mask, selected in expected.items():
            actual = [1 if mask == 2 else index for index in range(len(selected))]
            self.assertEqual(actual, selected)
        self.assertIn(b'operator_mask == 2) @as(u16, 1) else packed_index;', self.new['kernel.csl'])
        self.assertEqual(p.AFTER.replace(b'packed_index', b'packed'), p.BEFORE)

    def test_matrix_artifact_and_local_qualification_preserved(self):
        for name, raw in self.carried.items():
            self.assertEqual(p.identity(raw), self.meta['carried_parent_files'][name])
        self.assertEqual(set(self.qualification), set(p.QUALIFICATIONS))
        self.assertEqual(self.meta['local_qualification_files']['saved-replay-v1.json']['sha256'],
                         '32bc140d43bf3cf3d75f0dd7a9bfddbfb68ee0b50d748da653a8fd6a34680270')

    def test_duplicate_missing_or_extra_identifier_fails(self):
        for raw in (b'', p.BEFORE+p.BEFORE, p.BEFORE+b'\n// packed', p.BEFORE+b'\npacked_index'):
            with self.assertRaises(ValueError): p.transform(raw)


if __name__ == '__main__': unittest.main()
