import unittest
import numpy as np
from cost_summary import MOD, common_root_span, compare, decode, summarize


def wire(increments=None, starts=None):
    if increments is None:
        increments = np.ones((1000, 9), dtype=np.uint64) * 10
    if starts is None:
        starts = np.arange(1000, dtype=np.uint64) * 100
    ticks = np.concatenate((starts[:, None], starts[:, None] +
                            np.cumsum(increments, axis=1)), axis=1) % MOD
    words = np.stack((ticks & 65535, (ticks >> 16) & 65535,
                      (ticks >> 32) & 65535), axis=-1)
    return words.astype(np.uint16).reshape(25, 40, 30)


class TestCostSummary(unittest.TestCase):
    def test_complete_span_is_not_sum_of_other_PE_maxima(self):
        increments = np.ones((1000, 9), dtype=np.uint64) * 10
        increments[0, 0] = 1000
        increments[1, 3] = 1000
        increments[2, 6] = 1000
        result = summarize(wire(increments))
        self.assertEqual(result["max_of_complete_local_spans"], 1080)
        self.assertEqual(result["sum_of_separate_phase_maxima"], 3060)
        self.assertEqual(result["phase_maximum_sum_excess_over_complete_maximum"], 1980)

    def test_unknown_start_skew_never_enters_duration(self):
        a = summarize(wire(starts=np.zeros(1000, dtype=np.uint64)))
        b = summarize(wire(starts=np.arange(1000, dtype=np.uint64) * 10**9))
        self.assertEqual(a, b)
        self.assertFalse(a["global_common_start_makespan_proven"])

    def test_single_counter_wrap(self):
        a = summarize(wire(starts=np.full(1000, MOD - 30, dtype=np.uint64)))
        self.assertEqual(a["max_of_complete_local_spans"], 90)

    def test_invalid_ABI_rejected(self):
        for bad in (wire().astype(np.uint32), wire().astype(float), wire()[:, :, :27]):
            with self.assertRaises(ValueError):
                decode(bad)

    def test_reverse_timestamp_rejected(self):
        bad = wire(starts=np.zeros(1000, dtype=np.uint64))
        bad[0, 0, 6] = 0
        with self.assertRaises(ValueError):
            decode(bad)

    def test_inner_work_win_does_not_pass_paid_bracket(self):
        dense = np.full((1000, 9), 10, dtype=np.uint64)
        halo = dense.copy()
        halo[:, 0] = 100
        halo[:, 3:] = 5
        result = compare(wire(dense), wire(halo))
        self.assertTrue(result["both_H_local_bracket_wins_root_and_max"])
        self.assertFalse(result["two_use_paid_local_bracket_win_root_and_max"])
        self.assertFalse(result["publication_claim"])

    def test_root_win_only_is_not_unanimous_cost_support(self):
        dense = np.full((1000, 9), 10, dtype=np.uint64)
        halo = np.full((1000, 9), 5, dtype=np.uint64)
        halo[0, 0] = 200
        result = compare(wire(dense), wire(halo))
        row = result["comparisons"]["paid_local_start_through_final_consensus"]
        self.assertTrue(row["root_local_span"]["halo_fewer"])
        self.assertFalse(row["maximum_local_span"]["halo_fewer"])
        self.assertFalse(result["two_use_paid_local_bracket_win_root_and_max"])

    def test_root_common_bracket_including_wrap(self):
        a = np.zeros((25, 40, 6), dtype=np.uint16)
        a[24, 39, :3] = [65516, 65535, 65535]  # 2**48 - 20
        a[24, 39, 3:] = [80, 0, 0]
        self.assertEqual(common_root_span(a)["cycles"], 100)
        self.assertFalse(common_root_span(a)["complete_host_entry_latency"])

    def test_root_common_words_on_wrong_owner_rejected(self):
        a = np.zeros((25, 40, 6), dtype=np.uint16)
        a[24, 39, 3] = 100
        a[0, 0, 0] = 1
        with self.assertRaises(ValueError):
            common_root_span(a)

    def test_common_bracket_can_contradict_local_bracket(self):
        a = np.zeros((25, 40, 6), dtype=np.uint16)
        b = a.copy()
        a[24, 39, 3] = 100
        b[24, 39, 3] = 120
        result = compare(wire(np.full((1000, 9), 10, dtype=np.uint64)),
                         wire(np.full((1000, 9), 5, dtype=np.uint64)), a, b)
        self.assertTrue(result["two_use_paid_local_bracket_win_root_and_max"])
        self.assertFalse(result["two_use_paid_common_bracket_win"])

    def test_positive_cost_support_never_claims_native_qualification(self):
        result = compare(wire(np.full((1000, 9), 10, dtype=np.uint64)),
                         wire(np.full((1000, 9), 5, dtype=np.uint64)))
        self.assertTrue(result["two_use_paid_local_bracket_win_root_and_max"])
        self.assertEqual(result["component_speed_admission"],
                         "EXTERNAL_CORRECTNESS_MEMORY_CUSTODY_AND_START_SCOPE_REQUIRED")


if __name__ == "__main__":
    unittest.main()
