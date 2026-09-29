"""Offline path tests; no SDK, compiler, network or output files."""
import itertools
import unittest
import bounds_model as model


class BoundsTests(unittest.TestCase):
    def test_empty_first_segment_wrap_witness(self):
        result = model.original_reverse([0]*7, 0, [(6, 7)])
        self.assertEqual(result["status"], "out-of-bounds-read")
        self.assertEqual(result["accesses"], [65535])
        self.assertEqual(result["visited"], [])

    def test_one_column_exhaustion_witness(self):
        result = model.original_reverse([6, 0, 0, 0, 0, 0, 0], 1, [(6, 7)])
        self.assertEqual(result["status"], "out-of-bounds-read")
        self.assertEqual(result["accesses"], [0, 65535])
        self.assertEqual(result["visited"], [0])

    def test_checked_hypothesis_fails_at_arithmetic_not_oob(self):
        empty = model.original_reverse([0]*7, 0, [(6, 7)], "checked_underflow")
        self.assertEqual(empty["location"], "initial-count-minus-one")
        singleton = model.original_reverse([6], 1, [(6, 7)], "checked_underflow")
        self.assertEqual(singleton["location"], "loop-decrement")
        self.assertEqual(singleton["accesses"], [0])

    def test_signed_guard_is_explicit_hypothesis(self):
        result = model.original_reverse([6], 1, [(6, 7), (5, 6)], "signed_guard_hypothesis")
        self.assertEqual(result["status"], "completed")
        self.assertEqual(result["next_index"], 65535)
        self.assertEqual(result["per_segment"], [[0], []])

    def test_candidate_empty_has_no_array_access(self):
        result = model.count_reverse([0]*7, 0, [(6, 7), (0, 1)])
        self.assertEqual(result["accesses"], [])
        self.assertEqual(result["remaining"], 0)

    def test_candidate_decrements_only_after_range_match(self):
        result = model.count_reverse([1, 3, 6], 3, [(6, 7), (5, 6), (4, 5), (3, 4)])
        self.assertEqual(result["per_segment"], [[2], [], [], [1]])
        self.assertEqual(result["remaining"], 1)

    def test_exhaustive_seven_column_sets_and_local_branches(self):
        checks = 0
        for flags in itertools.product([False, True], repeat=7):
            selected = [i for i, present in enumerate(flags) if present]
            padded = selected + [0]*(7-len(selected))
            for py in range(7):
                for branch in ("north", "south"):
                    result = model.block_check(padded, len(selected), py, 7, 1, branch)
                    self.assertTrue(result["all_active_columns_once"])
                    checks += 1
        self.assertEqual(checks, 1792)

    def test_segment_width_three_both_local_branches(self):
        columns = [0, 2, 3, 4, 8, 9, 11]
        for py in range(4):
            for branch in ("north", "south"):
                self.assertTrue(model.block_check(columns, len(columns), py, 4, 3, branch)["all_active_columns_once"])

    def test_malformed_model_inputs_rejected(self):
        for columns, count, segments in (([2, 1], 2, [(0, 3)]), ([0], 2, [(0, 1)]),
                                          ([0], -1, [(0, 1)]), ([0], 1, [(1, 1)])):
            with self.subTest(case=(columns, count, segments)), self.assertRaises(ValueError):
                model.count_reverse(columns, count, segments)
        with self.assertRaises(ValueError):
            model.original_reverse([0], 1, [(0, 1)], "unknown")

    def test_actual_105_blocks_frozen_model_census(self):
        result = model.audit_actual()
        self.assertEqual(result["candidate_block_branch_checks"], 210)
        self.assertTrue(result["candidate_bounds_and_column_order_pass"])
        self.assertEqual(result["empty_blocks_yx"], [[0, 3], [0, 6], [0, 10], [0, 11], [2, 1]])
        self.assertEqual(len(result["remote_north_witnesses_independent_of_local_owner"]), 17)
        self.assertEqual(result["original_model_statuses"]["north"]["unsigned_wrap"],
                         {"completed": 80, "out-of-bounds-read": 25})
        self.assertEqual(result["original_model_statuses"]["south"]["unsigned_wrap"],
                         {"completed": 88, "out-of-bounds-read": 17})
        self.assertFalse(result["scheduler_modeled"])
        self.assertFalse(result["device_executed"])


if __name__ == "__main__":
    unittest.main()
