"""Synthetic/static/source tests only; never inspect a candidate compiled image."""
import copy
import importlib.util
import json
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parent))
import linked_audit as audit


class LineageTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.candidate = audit.HERE / 'candidate-v1'
        cls.source = cls.candidate / 'source'
        cls.records = audit.read_tree(cls.source)
        cls.kernel = audit.read(cls.source / 'kernel.csl')
        cls.native = audit.read(cls.source / audit.NATIVE)

    def contract(self, records=None, kernel=None, native=None, kind='selected'):
        bodies = {'kernel.csl': self.kernel if kernel is None else kernel,
                  audit.NATIVE: self.native if native is None else native}
        return audit.source_contract(self.records if records is None else records, bodies.__getitem__, kind)

    def test_actual_generated_candidate_source_only(self):
        result = audit.check_generated_source(self.candidate)
        self.assertEqual(result['kernel']['sha256'], audit.KERNEL_SHA)
        self.assertEqual(result['native']['sha256'], audit.NATIVE_SHA)
        self.assertEqual(result['source_files'], 1010)
        self.assertFalse(result['numerical_correctness_proven'])
        self.assertNotIn('compiled_fit_proven', result)

    def test_independent_reversals_restore_pinned_parent(self):
        kernel = audit.reverse_exact(self.kernel, audit.KERNEL_ANCHORS, audit.KERNEL_PARENT_SHA)
        native = audit.reverse_exact(self.native, audit.NATIVE_ANCHORS, audit.NATIVE_PARENT_SHA)
        parent = audit.SELECTED_PARENT.parent / 'source'
        self.assertEqual(kernel, audit.read(parent / 'kernel.csl'))
        self.assertEqual(native, audit.read(parent / audit.NATIVE))

    def test_actual_source_abi_runs_after_reversal(self):
        proof = self.contract()
        self.assertEqual(proof['actual_source_abi']['status'], 'PASS_SELECTED_SOURCE_ABI_ONLY')
        self.assertEqual(len(proof['actual_source_abi']['exported_symbols']), 7)
        self.assertEqual(len(proof['unchanged_support_files']), 5)

    def test_one_unreviewed_native_byte_rejected(self):
        native = self.native + b'\n'
        records = copy.deepcopy(self.records)
        records[audit.NATIVE] = audit.ident(native)
        with self.assertRaisesRegex(ValueError, 'output identities'):
            self.contract(records, native=native)

    def test_third_annotation_rejected(self):
        kernel = self.kernel.replace(b'\nfn pilot_mul(', b'\nnoinline fn pilot_mul(', 1)
        records = copy.deepcopy(self.records)
        records['kernel.csl'] = audit.ident(kernel)
        with self.assertRaisesRegex(ValueError, 'output identities'):
            self.contract(records, kernel=kernel)

    def test_preserved_mode_assignment_rejected(self):
        native = self.native.replace(b'    (native_status.*)[2] = 1;\n',
                                    b'    h_mode = mode;\n    (native_status.*)[2] = 1;\n', 1)
        with self.assertRaises(ValueError):
            audit.reverse_exact(native, audit.NATIVE_ANCHORS, audit.NATIVE_PARENT_SHA)

    def test_changed_matrix_pin_rejected(self):
        records = copy.deepcopy(self.records)
        records['matrix/pe_0010.csl']['sha256'] = '0' * 64
        with self.assertRaisesRegex(ValueError, 'supporting source pins'):
            self.contract(records)

    def test_changed_other_support_rejected(self):
        records = copy.deepcopy(self.records)
        records['hypersparse_spmv/layout.csl']['sha256'] = '0' * 64
        with self.assertRaisesRegex(ValueError, 'supporting source pins'):
            self.contract(records)

    def test_full_grid_rejects_selected_stub_inventory(self):
        with self.assertRaisesRegex(ValueError, 'no stub promotion'):
            self.contract(kind='full-grid')

    def test_fullgrid_contract_requires_genuine_frozen_full_layout(self):
        records = audit.expected_sources('full-grid')
        records['kernel.csl'] = audit.ident(self.kernel)
        records[audit.NATIVE] = audit.ident(self.native)
        result = self.contract(records, kind='full-grid')
        self.assertEqual(result['source_files'], 1009)
        # This is a synthetic records contract, not a generated full-grid tree.
        records['layout.csl'] = self.records['layout.csl']
        with self.assertRaisesRegex(ValueError, 'supporting source pins'):
            self.contract(records, kind='full-grid')

    def test_manifest_cannot_claim_mode1(self):
        generation = json.loads(audit.read(self.candidate / 'manifest.json'))
        generation['mode1_supported'] = True
        with self.assertRaisesRegex(ValueError, 'capability narrowing'):
            audit.check_selected_manifest(generation, self.records, self.contract())

    def test_manifest_wrong_parent_rejected(self):
        generation = json.loads(audit.read(self.candidate / 'manifest.json'))
        generation['parent_source_files'][audit.NATIVE]['sha256'] = '0' * 64
        with self.assertRaisesRegex(ValueError, 'parent source inventories'):
            audit.check_selected_manifest(generation, self.records, self.contract())


class PreservedStaticGateTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.full = audit.module(audit.FULL_ADAPTER, audit.FULL_SHA, 'ordinary_static_parent_test')
        cls.selected, cls.legacy, named, _, _ = cls.full.helpers()
        cls.named = staticmethod(named)
        sys.path.insert(0, str(cls.legacy.HERE))
        spec = importlib.util.spec_from_file_location('ordinary_synthetic_elf', cls.legacy.HERE / 'test_linked_pilot_audit.py')
        fixture = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(fixture)
        cls.mock_elf = staticmethod(fixture.mock_elf)
        cls.init, cls.scanner, cls.gate = cls.legacy.helpers()

    def named_case(self, owner, missing=()):
        sections, symbols = self.scanner.parse_symbols(self.mock_elf())
        symbols = [s for s in symbols if s['name'] not in missing]
        return self.named(self.legacy, sections, symbols, owner)

    def test_nonroot_clock_can_be_absent(self):
        self.assertFalse(self.named_case(123, ('pilot_clock',))['emitted_clock'])

    def test_root_clock_cannot_be_absent(self):
        with self.assertRaisesRegex(ValueError, 'missing pilot_clock'):
            self.named_case(999, ('pilot_clock',))

    def test_all_seven_exports_required(self):
        for name in self.selected.EXPORT_BACKINGS:
            with self.subTest(name=name), self.assertRaises(ValueError):
                self.named_case(123, (name,))

    def test_all_four_control_state_objects_required(self):
        for name in self.legacy.OPTIONAL_STATE:
            with self.subTest(name=name), self.assertRaises(ValueError):
                self.named_case(123, (name,))

    def rows(self, endpoint=48128):
        return [dict(owner=i, static_end=endpoint, static_headroom=49152-endpoint,
                     reserve_pass=endpoint <= 48128) for i in range(1000)]

    def test_full_grid_summary_remains_static_only(self):
        result = self.full.summarize(self.rows())
        self.assertFalse(result['runtime_executed'])
        self.assertFalse(result['dynamic_stack_or_runtime_fit_proven'])
        self.assertFalse(result['full_solver_qualified'])

    def test_no_reserve_relaxation(self):
        self.assertEqual(self.full.summarize(self.rows(48129))['status'], 'FAIL_FULL_GRID_STATIC_RESERVE')

    def test_duplicate_owner_rejected(self):
        rows = self.rows()
        rows[-1]['owner'] = 998
        with self.assertRaisesRegex(ValueError, '1000 distinct'):
            self.full.summarize(rows)

    def test_missing_owner_rejected(self):
        with self.assertRaisesRegex(ValueError, '1000 distinct'):
            self.full.summarize(self.rows()[:-1])

    def test_selected_coverage_never_becomes_fullgrid_pass(self):
        rows = self.rows()
        with self.assertRaisesRegex(ValueError, '1000 distinct'):
            self.full.summarize([rows[i] for i in (0, 41, 519, 999)])


if __name__ == '__main__':
    unittest.main()
