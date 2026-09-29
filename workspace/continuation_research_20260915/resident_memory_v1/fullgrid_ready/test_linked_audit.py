"""Pure local preparation tests. No compiled candidate or runtime acceptance."""
import copy
import importlib.util
import json
import unittest
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
import linked_audit as audit


class FullGridTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.selected, cls.legacy, named, bind, analyze = audit.helpers()
        cls.named = staticmethod(named)
        cls.bind = staticmethod(bind)
        old_tests = cls.legacy.HERE / 'test_linked_pilot_audit.py'
        sys.path.insert(0, str(cls.legacy.HERE))
        spec = importlib.util.spec_from_file_location('fullgrid_synthetic_elf', old_tests)
        fixture = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(fixture)
        cls.mock_elf = staticmethod(fixture.mock_elf)
        cls.init, cls.scanner, cls.gate = cls.legacy.helpers()

    def named_case(self, owner, missing=(), extra=None):
        sections, symbols = self.scanner.parse_symbols(self.mock_elf(extra=extra))
        symbols = [s for s in symbols if s['name'] not in missing]
        return self.named(self.legacy, sections, symbols, owner)

    def test_pinned_helpers_loaded_without_modification(self):
        self.assertEqual(self.selected.SELECTED, (0, 41, 519, 999))
        self.assertIn('pilot_clock', self.legacy.BACKINGS)

    def test_nonroot_outside_old_selected_domain_allowed_without_clock(self):
        result = self.named_case(123, ('pilot_clock',))
        self.assertEqual(result['named_backing_bytes'], 1734)
        self.assertFalse(result['emitted_clock'])

    def test_root_clock_mandatory(self):
        with self.assertRaisesRegex(ValueError, 'missing pilot_clock'):
            self.named_case(999, ('pilot_clock',))

    def test_root_with_clock_accepted(self):
        self.assertTrue(self.named_case(999)['root_clock_required'])

    def test_all_seven_exports_mandatory(self):
        for name in self.selected.EXPORT_BACKINGS:
            with self.subTest(name=name), self.assertRaises(ValueError):
                self.named_case(100, (name,))

    def test_all_four_control_state_objects_mandatory(self):
        for name in self.legacy.OPTIONAL_STATE:
            with self.subTest(name=name), self.assertRaisesRegex(ValueError, 'four pilot control'):
                self.named_case(100, (name,))

    def test_unknown_backing_rejected(self):
        with self.assertRaisesRegex(ValueError, 'Unreviewed'):
            self.named_case(100, extra=('pilot_surprise', 4))

    def test_full_matrix_identity_required(self):
        arrays = {str(k): {'bytes': 4, 'sha256': str(k)} for k in range(9)}
        payload = {'payload_sha256': 'payload', 'objects': copy.deepcopy(arrays)}
        index = {'payload': {'owner': 123, 'arrays': arrays}}
        self.assertEqual(self.bind(payload, index)['owner'], 123)
        payload['objects']['1']['sha256'] = 'changed'
        with self.assertRaisesRegex(ValueError, 'Exact complete matrix'):
            self.bind(payload, index)

    def test_missing_matrix_array_rejected(self):
        arrays = {str(k): {'bytes': 4, 'sha256': str(k)} for k in range(9)}
        payload = {'payload_sha256': 'payload', 'objects': dict(arrays)}
        del payload['objects']['0']
        with self.assertRaisesRegex(ValueError, 'nine-array'):
            self.bind(payload, {'payload': {'owner': 123, 'arrays': arrays}})

    def rows(self, endpoint=48128):
        return [dict(owner=i, static_end=endpoint, static_headroom=49152-endpoint,
                     reserve_pass=endpoint <= 48128) for i in range(1000)]

    def test_exact_1000_pass_is_static_only(self):
        result = audit.summarize(self.rows())
        self.assertEqual(result['status'], audit.PASS)
        self.assertFalse(result['runtime_executed'])
        self.assertFalse(result['numerical_correctness_proven'])
        self.assertFalse(result['dynamic_stack_or_runtime_fit_proven'])
        self.assertEqual(result['compile_only_stub_images'], 0)

    def test_duplicate_owner_rejected(self):
        rows = self.rows()
        rows[-1]['owner'] = 998
        with self.assertRaisesRegex(ValueError, '1000 distinct'):
            audit.summarize(rows)

    def test_missing_owner_rejected(self):
        with self.assertRaisesRegex(ValueError, '1000 distinct'):
            audit.summarize(self.rows()[:-1])

    def test_selected_four_cannot_pass(self):
        with self.assertRaisesRegex(ValueError, '1000 distinct'):
            audit.summarize([self.rows()[i] for i in self.selected.SELECTED])

    def test_out_of_domain_owner_rejected(self):
        rows = self.rows()
        rows[-1]['owner'] = 1000
        with self.assertRaisesRegex(ValueError, '1000 distinct'):
            audit.summarize(rows)

    def test_reserve_failure_reported_without_relaxation(self):
        result = audit.summarize(self.rows(48129))
        self.assertEqual(result['status'], 'FAIL_FULL_GRID_STATIC_RESERVE')
        self.assertFalse(result['full_grid_static_layout_proven'])

    def test_inconsistent_reserve_flag_rejected(self):
        rows = self.rows()
        rows[1]['reserve_pass'] = False
        with self.assertRaisesRegex(ValueError, '48128'):
            audit.summarize(rows)


class SourceIdentityTests(unittest.TestCase):
    """Replay source identity only from an old failed compile, never promote it."""
    @classmethod
    def setUpClass(cls):
        cls.selected, cls.legacy, _, _, _ = audit.helpers()
        cls.root = audit.WORKSPACE / 'continuation_research_20260914/resident_pcg_v1/compile-v1/retrieved'
        raw = cls.selected.read(cls.root / 'retrieval-manifest.json')
        cls.receipt_sha = cls.selected.identity(raw)['sha256']
        cls.actual = json.loads(raw)['files']
        cls.package = json.loads(cls.selected.read(cls.root / 'package-manifest.json'))

    def check(self, actual=None, package=None):
        return audit.source_identity(self.root, actual if actual is not None else self.actual,
                                     package if package is not None else self.package, self.selected, self.legacy)

    def test_source_provenance_readonly_replay_is_not_compile_acceptance(self):
        result = self.check()
        self.assertEqual(result['kernel']['sha256'], self.package['source_kernel_sha256'])
        self.assertEqual(result['source_files'], 1009)
        self.assertNotIn('status', result)

    def test_kernel_pin_mismatch_rejected(self):
        package = copy.deepcopy(self.package)
        package['source_kernel_sha256'] = '0' * 64
        with self.assertRaisesRegex(ValueError, 'kernel/layout identity'):
            self.check(package=package)

    def test_added_stub_source_rejected(self):
        actual = dict(self.actual, **{'source/compile_only_stub.csl': {'bytes': 0, 'sha256': '0' * 64}})
        with self.assertRaisesRegex(ValueError, 'full-grid source inventory'):
            self.check(actual=actual)

    def test_missing_matrix_source_rejected(self):
        actual = dict(self.actual)
        del actual['source/matrix/pe_0000.csl']
        with self.assertRaisesRegex(ValueError, 'full-grid source inventory'):
            self.check(actual=actual)

    def test_altered_matrix_source_rejected(self):
        actual = copy.deepcopy(self.actual)
        actual['source/matrix/pe_0000.csl']['sha256'] = '0' * 64
        with self.assertRaisesRegex(ValueError, 'matrix and supporting'):
            self.check(actual=actual)

    def test_generation_pin_mismatch_rejected(self):
        package = copy.deepcopy(self.package)
        package['source_generation_manifest_sha256'] = '0' * 64
        with self.assertRaisesRegex(ValueError, 'generation manifest supplied'):
            self.check(package=package)

    def test_failed_compiler_cannot_be_requalified(self):
        with self.assertRaisesRegex(ValueError, 'successful compiler'):
            audit.authenticate(self.root, self.receipt_sha, self.selected, self.legacy)


if __name__ == '__main__':
    unittest.main()
