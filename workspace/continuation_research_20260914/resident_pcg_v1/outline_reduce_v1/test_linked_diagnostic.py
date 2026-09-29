"""Pure synthetic ELF/ABI tests; no compiler, runtime, or network."""
import copy
import importlib.util
from pathlib import Path
import sys
import unittest

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import linked_diagnostic as d
sys.path.insert(0, str(HERE.parent / 'memory_review'))
from test_linked_pilot_audit import mock_elf


class SelectedLinkedTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.legacy = d.legacy_module()
        cls.init, cls.scanner, cls.gate = cls.legacy.helpers()

    def parsed(self, changes=None, extra=None, absent=()):
        raw = mock_elf(changes, extra)
        self.gate.inspect_elf(raw, 'synthetic.elf', True)
        sections, symbols = self.scanner.parse_symbols(raw)
        symbols = [s for s in symbols if self.legacy.canonical(s['name']) not in absent]
        return sections, symbols

    def check(self, owner=999, **kwargs):
        return d.named_for_owner(self.legacy, *self.parsed(**kwargs), owner)

    def test_root_exact17_backings(self):
        r = self.check()
        self.assertEqual(r['named_backing_bytes'], 1740)
        self.assertEqual(r['optional_state_bytes'], 8)
        self.assertTrue(r['emitted_clock'])
        self.assertTrue(set(d.EXPORT_BACKINGS).issubset(r['backings']))

    def test_nonroot_optional_clock_absent(self):
        for owner in (0, 41, 519):
            r = self.check(owner, absent=('pilot_clock',))
            self.assertEqual(r['named_backing_bytes'], 1734)
            self.assertFalse(r['emitted_clock'])

    def test_nonroot_clock_present_exact(self):
        self.assertEqual(self.check(0)['named_backing_bytes'], 1740)

    def test_root_missing_clock_fails(self):
        with self.assertRaises(ValueError): self.check(absent=('pilot_clock',))

    def test_root_wrong_clock_fails(self):
        with self.assertRaises(ValueError): self.check(changes={'pilot_clock': 8})

    def test_nonroot_wrong_clock_fails(self):
        with self.assertRaises(ValueError): self.check(41, changes={'pilot_clock': 4})

    def test_each_export_missing_fails(self):
        for name in d.EXPORT_BACKINGS:
            with self.subTest(name=name), self.assertRaises(ValueError): self.check(absent=(name,))

    def test_wrong_export_extent_fails(self):
        with self.assertRaises(ValueError): self.check(changes={'pilot_h_trace': 836})

    def test_other_private_array_stays_required(self):
        with self.assertRaises(ValueError): self.check(0, absent=('pilot_clock', 'pilot_aa'))

    def test_each_control_state_required(self):
        for name in self.legacy.OPTIONAL_STATE:
            with self.subTest(name=name), self.assertRaisesRegex(ValueError, 'control-state'):
                self.check(absent=(name,))

    def test_wrong_state_extent_fails(self):
        with self.assertRaises(ValueError): self.check(changes={'pilot_phase': 4})

    def test_unknown_pilot_object_fails(self):
        with self.assertRaisesRegex(ValueError, 'Unreviewed'): self.check(extra=('pilot_extra', 4))

    def test_emitted_pointer_is_accounted(self):
        self.assertEqual(self.check(extra=('pilot_status_ptr', 2))['pointer_bytes'], 2)

    def test_preserved_constants_unchanged(self):
        old = dict(self.legacy.BACKINGS)
        self.check(0, absent=('pilot_clock',))
        self.assertEqual(self.legacy.BACKINGS, old)
        self.assertEqual(sum(old.values()), 1740)

    def test_out_of_scope_owner_fails(self):
        with self.assertRaises(ValueError): self.check(10)

    def test_duplicate_backing_fails(self):
        with self.assertRaises(ValueError): self.check(extra=('$$csl_base_address$$99$$pilot_q', 12))

    def test_unrelated_overlap_fails(self):
        sections, symbols = self.parsed()
        other = dict(symbols[0], name='unrelated')
        with self.assertRaises(ValueError): d.named_for_owner(self.legacy, sections, symbols + [other], 999)

    def test_pilot_allocation_outside_sram_fails(self):
        sections, symbols = self.parsed()
        symbols[0]['address'] = 49152
        with self.assertRaises(ValueError): d.named_for_owner(self.legacy, sections, symbols, 999)

    def test_truncated_elf_fails(self):
        with self.assertRaises(ValueError): self.scanner.parse_symbols(mock_elf()[:-1])

    def records(self):
        return [dict(owner=o, static_end=48128, static_headroom=1024, reserve_pass=True) for o in d.SELECTED]

    def test_equal_reserve_boundary_passes_without_fullgrid_claim(self):
        r = d.summarize(self.records(), 1000, 996)
        self.assertTrue(r['status'].startswith('PASS_'))
        self.assertFalse(r['full_grid_fit_proven'])
        self.assertFalse(r['dynamic_stack_or_runtime_fit_proven'])

    def test_above_reserve_fails_and_keeps_measurement(self):
        rows = self.records(); rows[0].update(static_end=48129, static_headroom=1023, reserve_pass=False)
        r = d.summarize(rows, 1000, 996)
        self.assertTrue(r['status'].startswith('FAIL_'))
        self.assertEqual(r['representative_max_static_end'], 48129)

    def test_duplicate_or_missing_owner_fails(self):
        for rows in (self.records()[:-1], self.records()[:-1] + [self.records()[0]]):
            with self.assertRaises(ValueError): d.summarize(rows, 1000, 996)

    def test_forged_reserve_flag_fails(self):
        rows = self.records(); rows[0]['static_end'] = 49000
        with self.assertRaises(ValueError): d.summarize(rows, 1000, 996)

    def test_exact_payload_owner_binding_and_array_check(self):
        actual = {'payload_sha256': 'a', 'objects': {'x': {'bytes': 4, 'sha256': 'b'}}}
        expected = {'a': {'owner': 999, 'arrays': {'x': {'bytes': 4, 'sha256': 'b'}}}}
        self.assertEqual(d.bind_owner(actual, expected)['owner'], 999)
        with self.assertRaises(ValueError): d.bind_owner(actual, {})
        expected['a']['arrays']['x']['sha256'] = 'changed'
        with self.assertRaises(ValueError): d.bind_owner(actual, expected)

    def test_path_rejections(self):
        for path in ('../a', '/a', 'a/../b', 'C:/a', 'a\\b', '.', 'a//b'):
            with self.subTest(path=path), self.assertRaises(ValueError): d.safe_relative(path)


if __name__ == '__main__':
    unittest.main()
