"""Focused source-shape and arithmetic-model review, not CSL execution.

The MAX model assumes a correctly completed native allreduce. These tests do
not prove callback liveness, compilation, DSR ownership, or simulator behavior.
"""
from pathlib import Path
import math
import unittest

SOURCE = Path(__file__).resolve().parents[1] / 'pilot_math.csl'


def block(source, marker):
    start = source.index(marker)
    opening = source.index('{', start)
    depth = 1
    cursor = opening + 1
    while cursor < len(source) and depth:
        depth += (source[cursor] == '{') - (source[cursor] == '}')
        cursor += 1
    if depth:
        raise AssertionError('Unclosed source block: ' + marker)
    return source[opening + 1:cursor - 1]


def terminal_model(reasons, error_flags):
    """Exact integer values used by the three native MAX payload lanes."""
    if len(reasons) != 1000 or len(error_flags) != 1000:
        raise ValueError('Exactly 1000 participant payloads')
    maximum = max(reasons)
    negative_minimum = max(-reason for reason in reasons)
    any_error = max(error_flags)
    invalid = (any_error != 0 or not math.isfinite(maximum)
               or not math.isfinite(negative_minimum)
               or maximum != -negative_minimum or maximum < 1 or maximum > 4)
    disposition = 3 if invalid else int(maximum)
    return [disposition] * 1000


def sum_guard_then_commit(local_values, local_errors, completed):
    """Model the error/count lanes before a q/r snapshot is committed."""
    value = sum(v if error == 0 else 0.0 for v, error in zip(local_values, local_errors))
    count = len(local_values)
    errors = sum(0 if error == 0 else 1 for error in local_errors)
    bad = count != 1000 or errors != 0 or not math.isfinite(value)
    if bad or value < 0:
        return completed, 3
    return completed + 1, None


class SourceShapeTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.source = SOURCE.read_text(encoding='utf-8')

    def test_terminal_max_extrema_payload(self):
        source = block(self.source, 'fn pilot_finish(')
        self.assertIn('collective[0] = @as(f32, reason);', source)
        self.assertIn('collective[1] = pilot_neg(@as(f32, reason));', source)
        self.assertIn('collective[2] = if (pilot_status[7] == 0)', source)
        self.assertIn('reduce_mod.TYPE_BINARY_OP.MAX', source)
        self.assertNotIn('reduce_mod.TYPE_BINARY_OP.ADD', source)

    def test_terminal_decision_depends_on_global_packet(self):
        source = block(self.source, 'if (s == 101)')
        decision = source.split('pilot_status[6] =', 1)[0]
        self.assertNotIn('pilot_status[6]', decision)
        self.assertIn('collective[2] != 0.0', decision)
        self.assertIn('total != pilot_neg(collective[1])', decision)
        self.assertIn('total < 1.0 or total > 4.0', decision)
        self.assertIn('pilot_status[6] = if (terminal_bad) @as(u32, 3) else @as(u32, total);', source)

    def test_snapshots_uncommitted_before_guard(self):
        projection = block(self.source, 'if (s == 11 or s == 12 or s == 21 or s == 22)')
        self.assertIn('pilot_vectors[base + j]', projection)
        self.assertNotIn('pilot_status[5] +=', projection)
        self.assertNotIn('pilot_status[11] |=', projection)
        self.assertIn('pilot_reduce(s + 1, pilot_dot(&pilot_r, &pilot_r));', projection)
        callback = block(self.source, 'fn pilot_barrier_done(')
        self.assertLess(callback.index('if (bad)'), callback.index('if (s == 13 or s == 23)'))
        completed = block(self.source, 'if (s == 13 or s == 23)')
        self.assertLess(completed.index('if (total < 0.0)'), completed.index('pilot_status[5] += 1;'))
        self.assertIn('pilot_status[11] |=', completed)
        self.assertLess(completed.index('pilot_status[5] += 1;'), completed.index('const eta: f32'))

    def test_negative_sqrt_result_guard(self):
        source = block(self.source, 'fn pilot_sqrt(')
        self.assertIn('if (out < 0.0) { pilot_error(); }', source)
        self.assertLess(source.index('if (out < 0.0)'), source.index('pilot_scalars[43 + pilot_roots]'))

    def test_stale_status_enters_common_admission(self):
        source = block(self.source, 'fn pilot_start(')
        self.assertIn('const stale: bool = pilot_status[0] != 0;', source)
        self.assertIn('if (stale) { pilot_error(); }', source)
        self.assertIn('pilot_reduce(100, 0.0);', source)
        self.assertLess(source.index('if (stale)'), source.index('pilot_reduce(100, 0.0)'))
        self.assertNotIn('if (pilot_status[0] != 0', source)
        # This is an explicitly excluded ABI misuse, not a liveness guarantee.
        self.assertIn('Concurrent host reentry is outside this one-launch ABI', source)
        self.assertIn('if (active or pilot_armed) { pilot_error(); return; }', source)

    def test_sanitized_fault_is_collectively_visible(self):
        source = block(self.source, 'fn pilot_reduce(')
        self.assertIn('collective[0] = if (pilot_status[7] == 0) checked else @as(f32, 0.0);', source)
        self.assertIn('collective[1] = 1.0;', source)
        self.assertIn('collective[2] = if (pilot_status[7] == 0) @as(f32, 0.0) else @as(f32, 1.0);', source)

    def test_zero_norm_checks_actual_residual(self):
        source = block(self.source, 'if (s == 2)')
        self.assertIn('if (pilot_live[0] == 0.0)', source)
        self.assertIn('if (pilot_r[j] != 0.0) { nonzero = 1.0; }', source)
        self.assertIn('pilot_reduce(104, nonzero); return true;', source)

    def test_second_projection_has_pre_h_common_guard(self):
        source = block(self.source, 'if (s == 6 or s == 7 or s == 16 or s == 17)')
        self.assertIn('pilot_project(&pilot_p, total);', source)
        self.assertIn('pilot_reduce(if (s == 7) @as(u16, 102) else @as(u16, 103), 0.0);', source)
        callback = block(self.source, 'fn pilot_barrier_done(')
        self.assertLess(callback.index('if (bad)'), callback.index('if (s == 102 or s == 103)'))


class ConsensusModelTests(unittest.TestCase):
    def test_unanimous_each_supported_reason(self):
        for reason in range(1, 5):
            with self.subTest(reason=reason):
                self.assertEqual(terminal_model([reason]*1000, [0]*1000), [reason]*1000)

    def test_old_average_counterexample(self):
        reasons = [1]*250 + [2]*500 + [3]*250
        self.assertEqual(sum(reasons), 2000)
        self.assertEqual(terminal_model(reasons, [0]*1000), [3]*1000)

    def test_every_heterogeneous_pair_fails_uniformly(self):
        for left in range(1, 5):
            for right in range(left + 1, 5):
                with self.subTest(left=left, right=right):
                    self.assertEqual(terminal_model([left]*999 + [right], [0]*1000), [3]*1000)

    def test_any_local_error_forces_common_failure(self):
        errors = [0]*1000
        errors[519] = 1
        self.assertEqual(terminal_model([1]*1000, errors), [3]*1000)

    def test_out_of_domain_reason_fails(self):
        for reason in (0, 5, 65535):
            with self.subTest(reason=reason):
                self.assertEqual(terminal_model([reason]*1000, [0]*1000), [3]*1000)

    def test_sanitized_fault_does_not_commit_snapshot(self):
        errors = [0]*1000
        errors[10] = 1
        self.assertEqual(sum_guard_then_commit([1.0]*1000, errors, 1), (1, 3))

    def test_valid_projection_commit(self):
        self.assertEqual(sum_guard_then_commit([1.0]*1000, [0]*1000, 1), (2, None))

    def test_missing_count_does_not_commit(self):
        self.assertEqual(sum_guard_then_commit([1.0]*999, [0]*999, 1), (1, 3))


if __name__ == '__main__':
    unittest.main()
