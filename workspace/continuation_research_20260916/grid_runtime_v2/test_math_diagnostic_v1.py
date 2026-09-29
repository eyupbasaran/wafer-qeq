"""Focused local diagnostic admission tests; no matrix or scientific run."""
import copy
import hashlib
import importlib.util
from pathlib import Path
import sys
import unittest
from unittest import mock

HERE = Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location('posthoc_under_test', HERE / 'math_diagnostic_v1.py')
m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m)
sys.path.insert(0, str(m.GRID))
from test_capture_audit import fixture, clock_words
import capture_audit as protocol


class DiagnosticTests(unittest.TestCase):
    def setUp(self):
        self.capture = fixture()
        # Backward coarse clock only; no fake device/H product evaluation.
        self.capture['pilot_time'][1499][162:165] = clock_words(500)

    def verdict(self):
        return protocol.audit_capture(self.capture, self.capture['pilot_input_bits'])

    def test_exact_clock_failure_admits_diagnostic_only(self):
        v = self.verdict()
        m.timing_only_failure(v)
        self.assertFalse(v['complete_capture'])
        self.assertEqual(v['status'], 'FAIL_CAPTURE_PROTOCOL_OR_TIMING')

    def test_non_timing_corruption_still_refused(self):
        changes = [lambda c: c['pilot_status'][0].__setitem__(7, 1),
                   lambda c: c['pilot_scalars'][0].__setitem__(0, protocol.float_bits(2)),
                   lambda c: c['pilot_h_trace'][0].__setitem__(0, 2),
                   lambda c: c['pilot_vectors'][0].__setitem__(0, 0x7f800000)]
        for change in changes:
            c = copy.deepcopy(self.capture); change(c)
            with self.assertRaises(ValueError):
                m.timing_only_failure(protocol.audit_capture(c, c['pilot_input_bits']))

    def test_early_or_partial_never_admitted(self):
        for row in self.capture['pilot_status']:
            row[6] = 2
        with self.assertRaises(ValueError): m.timing_only_failure(self.verdict())

    def test_other_timing_failure_not_silently_admitted(self):
        v = self.verdict(); v['error'] = 'time: SUM intervals must not overlap'
        with self.assertRaises(ValueError): m.timing_only_failure(v)

    def test_full_pass_is_not_a_clock_failure(self):
        c = fixture()
        with self.assertRaises(ValueError):
            m.timing_only_failure(protocol.audit_capture(c, c['pilot_input_bits']))

    def test_source_and_sdk_reset_contract(self):
        a = m.module(m.GRID / 'audit_pilot_capture.py', m.AUDITOR_SHA, 'test_pinned_math_auditor')
        result = m.reset_source_evidence(a)
        self.assertTrue(result['clock_resets_at_initialization_and_each_H'])
        self.assertFalse(result['global_monotonic_time_valid'])

    def test_original_failure_and_sources_unchanged(self):
        self.assertEqual(hashlib.sha256((m.GRID/'runtime-v2-numerical-audit-v1/result.json').read_bytes()).hexdigest(), m.FAILURE_SHA)
        self.assertEqual(hashlib.sha256((m.GRID/'audit_pilot_capture.py').read_bytes()).hexdigest(), m.AUDITOR_SHA)

    def test_hp_failure_cannot_produce_quality(self):
        a = mock.Mock()
        a.load_matrix.return_value = (object(), {})
        a.audit_complete_math.return_value = {'hp_pass': False}
        q = mock.Mock()
        with self.assertRaisesRegex(ValueError, 'gamma112'):
            m.compute_math_and_quality(a, q, {}, {}, {})
        q.authenticated_auditor.assert_not_called()
        q.quality.assert_not_called()

    def test_recurrence_failure_stops_quality(self):
        a = mock.Mock(); a.load_matrix.return_value = (object(), {})
        a.audit_complete_math.side_effect = ValueError('Native SUM mismatch')
        q = mock.Mock()
        with self.assertRaisesRegex(ValueError, 'Native SUM'):
            m.compute_math_and_quality(a, q, {}, {}, {})
        q.quality.assert_not_called()


if __name__ == '__main__': unittest.main()
