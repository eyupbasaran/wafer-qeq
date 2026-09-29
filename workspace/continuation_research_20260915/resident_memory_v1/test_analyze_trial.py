"""Synthetic local allocation-shape tests; no real compile evidence is read."""
import contextlib
import copy
import io
import json
from pathlib import Path
import tempfile
from types import SimpleNamespace
import unittest
from unittest import mock

import analyze_trial as analysis


def symbol(**updates):
    value = dict(name='state', canonical_name='state', section='.bss',
                 section_index=2, section_offset=0, bytes=16,
                 section_type=8, section_flags=3)
    value.update(updates)
    return value


def shape(*symbols):
    return analysis.static_objects(dict(object_symbols=list(symbols)))


class StaticObjectShapeTests(unittest.TestCase):
    def test_true_aliases_of_same_canonical_storage_are_deduplicated(self):
        direct = symbol()
        alias = symbol(name='$$csl_base_address$$7$$state')
        self.assertEqual(shape(direct, alias), shape(direct))

    def test_same_canonical_name_at_distinct_offsets_preserves_multiplicity(self):
        one = shape(symbol())
        two = shape(symbol(), symbol(section_offset=16))
        self.assertEqual(len(two), 2)
        self.assertEqual(two, one + one)
        self.assertNotEqual(one, two)

    def test_distinct_same_named_sections_preserve_multiplicity(self):
        self.assertEqual(len(shape(symbol(), symbol(section_index=3))), 2)

    def test_aliases_do_not_hide_an_additional_storage_range(self):
        actual = shape(symbol(), symbol(name='alias'), symbol(section_offset=16))
        self.assertEqual(len(actual), 2)

    def test_relocation_of_single_storage_object_preserves_shape(self):
        # Shape intentionally ignores placement; linked endpoints are separate.
        self.assertEqual(shape(symbol()), shape(symbol(section_offset=64)))

    def test_changed_storage_extent_changes_shape(self):
        self.assertNotEqual(shape(symbol()), shape(symbol(bytes=20)))

    def test_changed_storage_kind_or_flags_changes_shape(self):
        for changed in (symbol(section_type=1), symbol(section_flags=2),
                        symbol(section='.data'), symbol(canonical_name='other')):
            with self.subTest(changed=changed):
                self.assertNotEqual(shape(symbol()), shape(changed))


class SyntheticAnalysisInvariantTests(unittest.TestCase):
    """Exercise real report predicate with stubbed receipt/object providers.

    These fixtures test only predicate/report wiring. They provide no evidence
    about actual receipts, object parsing, compiled code, or runtime behavior.
    """
    @staticmethod
    def rows():
        return [dict(owner=owner, object_symbols=[symbol()], common_symbols=[],
                     category_bytes=dict(code=10000, initialized_data=128, bss=16),
                     raw_allocated_section_bytes=10144,
                     allocated_sections=[dict(name='.text', bytes=10000)])
                for owner in (0, 41, 519, 999)]

    def report(self, alter=None):
        original = self.rows()
        inspected = copy.deepcopy(original)
        current = copy.deepcopy(original)
        if alter:
            alter(original, inspected, current)
        pairs = [dict(owner=o, raw_allocated_bytes_delta=0) for o in (0, 41, 519, 999)]
        with tempfile.TemporaryDirectory(prefix='scalar-shape-test-') as td:
            base = Path(td)
            attempt = base / 'synthetic-attempt'
            attempt.mkdir()
            with (attempt / 'intent.json').open('x') as f:
                json.dump(dict(manifest={}), f)
            with (attempt / 'result.json').open('x') as f:
                json.dump(dict(status='PASS_COMPLETE_RETRIEVAL', job='synthetic',
                               operation_returncode=0, receipt_sha256='synthetic'), f)
            memory = SimpleNamespace(
                MANIFEST=base/'unused-manifest', read_regular=lambda p: b'',
                manifest_index=lambda raw: {},
                inspect_set=mock.Mock(side_effect=[original, inspected, current]),
                compare=mock.Mock(side_effect=[pairs, copy.deepcopy(pairs)]))
            launch = SimpleNamespace(
                verify_return=lambda *args: dict(receipt_sha256='synthetic', files=0, operation={}),
                source_parent=lambda: None, prior=lambda: None)
            with mock.patch.dict('sys.modules', {'launch_once': launch}), \
                 mock.patch.object(analysis, 'load_memory', return_value=memory), \
                 mock.patch.object(analysis, 'ORIGINAL', base/'unused-original'), \
                 mock.patch.object(analysis, 'INSPECT', base/'unused-inspect'), \
                 contextlib.redirect_stdout(io.StringIO()):
                return analysis.analyze(attempt, base/'synthetic-report')

    def test_unchanged_shape_and_totals_pass(self):
        result = self.report()
        self.assertTrue(result['static_allocation_shape_unchanged_all_owners'])
        self.assertFalse(result['linked_fit_proven'])
        self.assertFalse(result['dynamic_stack_proven'])
        self.assertFalse(result['numerical_correctness_proven'])

    def test_anonymous_initialized_data_growth_is_detected(self):
        result = self.report(lambda old, prior, now: now[0]['category_bytes'].update(initialized_data=132))
        self.assertFalse(result['static_allocation_shape_unchanged_all_owners'])

    def test_anonymous_bss_growth_is_detected(self):
        result = self.report(lambda old, prior, now: now[1]['category_bytes'].update(bss=20))
        self.assertFalse(result['static_allocation_shape_unchanged_all_owners'])

    def test_prior_variant_storage_change_is_detected(self):
        result = self.report(lambda old, prior, now: prior[2]['object_symbols'][0].update(bytes=20))
        self.assertFalse(result['static_allocation_shape_unchanged_all_owners'])

    def test_common_storage_change_is_detected(self):
        result = self.report(lambda old, prior, now: now[3]['common_symbols'].append({'bytes': 4}))
        self.assertFalse(result['static_allocation_shape_unchanged_all_owners'])


if __name__ == '__main__':
    unittest.main(verbosity=2)
