"""Offline synthetic-log tests; no SDK, compiler, network or scientific work."""
import unittest

import trace_evidence as trace


class Log:
    def __init__(self):
        self.lines = []
        self.cycle = 0

    def add(self, category, event, value, prefix="[simprint] "):
        self.cycle += 10
        self.lines.append(f"@{self.cycle} {prefix}QTR {category} {event} {value}\n")
        return self

    def root(self, event, value):
        return self.add("R", event, value)

    def phases(self, phases):
        for value in phases:
            self.root(2, value)
        return self

    def data(self):
        return "".join(self.lines).encode()


def before_hq():
    return (Log().root(1, 0).phases(trace.ROOT_PHASES[:10]).root(3, 2)
            .root(4, 2).phases(trace.ROOT_PHASES[10:19]).root(3, 5).root(5, 2))


def complete_log():
    log = before_hq()
    # Row progress is deliberately interleaved; each row has its own sequence.
    for x in trace.SAMPLE_COLUMNS:
        for y in range(30):
            log.add("C", 1, 50*y+x)
        for y in reversed(range(30)):
            log.add("C", 2, 50*y+x)
    return (log.root(4, 5).phases(trace.ROOT_PHASES[19:]).root(3, 6)
            .root(4, 6).root(2, 101).root(6, 5))


class TraceTests(unittest.TestCase):
    def result(self, log):
        result = trace.parse_bytes(log.data() if isinstance(log, Log) else log)
        self.assertFalse(result["numerical_correctness_proven"])
        self.assertFalse(result["uninstrumented_performance_proven"])
        self.assertFalse(result["deadlock_proven"])
        return result

    def fails(self, log):
        self.assertEqual(self.result(log)["status"], "FAIL_TRACE_EVIDENCE")

    def test_full_trace_is_only_control_observation(self):
        result = self.result(complete_log())
        self.assertEqual(result["status"], "PASS_LOG_EVIDENCE_ONLY")
        self.assertEqual(result["classification"], "TERMINAL_PROBE_UNBLOCK_OBSERVED")
        self.assertEqual(result["marker_count"], 340)
        self.assertEqual(result["completed_sampled_carry_rows"], list(range(30)))
        self.assertEqual([(h["epoch"], h["mode"], h["exited"]) for h in result["H_stages"]],
                         [(1, 0, True), (2, 1, True), (3, 0, True)])

    def test_no_markers_cannot_localize(self):
        result = self.result(b"@0 Reading ELF\n@5053532 Stopping due to signal15\n")
        self.assertEqual(result["classification"], "NO_MARKERS_NO_LOCALIZATION")
        self.assertIsNone(result["max_observed_cycle"])

    def test_partial_Hq_does_not_claim_hang(self):
        result = self.result(before_hq())
        self.assertEqual(result["classification"], "PARTIAL_PROGRESS_OBSERVED")
        self.assertFalse(result["H_stages"][-1]["exited"])
        self.assertFalse(result["all_30_rows_sampled_carry_complete"])

    def test_one_row_is_not_every_row(self):
        log = before_hq()
        for x in trace.SAMPLE_COLUMNS:
            log.add("C", 1, 50*7+x).add("C", 2, 50*7+x)
        result = self.result(log)
        self.assertEqual(result["completed_sampled_carry_rows"], [7])
        self.assertFalse(result["all_30_rows_sampled_carry_complete"])

    def test_pending_compute_entry(self):
        result = self.result(before_hq().add("C", 1, 400))
        self.assertEqual(result["carry_rows"][0]["row"], 8)
        self.assertEqual(result["carry_rows"][0]["pending_sampled_column"], 0)

    def test_terminal_failure(self):
        result = self.result(Log().root(1, 0).root(2, 100).root(2, 101).root(6, 3))
        self.assertEqual(result["classification"], "TERMINAL_FAILURE_OBSERVED")

    def test_checkpoint_acceptance_does_not_exercise_restart(self):
        log = before_hq()
        for x in trace.SAMPLE_COLUMNS:
            for y in range(30):
                log.add("C", 1, 50*y+x).add("C", 2, 50*y+x)
        log.root(4, 5).phases(trace.ROOT_PHASES[19:25]).root(2, 101).root(6, 1)
        result = self.result(log)
        self.assertEqual(result["classification"], "TERMINAL_NOT_EXERCISED_OBSERVED")

    def test_missing_row_cannot_complete(self):
        log = complete_log()
        log.lines = [line for line in log.lines if not any(
            f"QTR C {event} {50*29+x}\n" in line for event in (1, 2) for x in trace.SAMPLE_COLUMNS)]
        self.fails(log)

    def test_truncated_marker(self):
        self.fails(b"@15 [simprint] QTR R 1 ")

    def test_truncated_nonmarker(self):
        self.fails(b"@0 Reading ELF")

    def test_marker_without_cycle(self):
        self.fails(b"[simprint] QTR R 1 0\n")

    def test_malformed_token(self):
        self.fails(b"@0 QTR R 1 x\n")

    def test_unknown_marker(self):
        self.fails(b"@0 QTR X 1 0\n")

    def test_duplicate_tokens(self):
        self.fails(b"@0 QTR R 1 0 QTR R 1 0\n")

    def test_extra_tokens(self):
        self.fails(b"@0 QTR R 1 0 invalid\n")

    def test_invalid_utf8(self):
        self.fails(b"@0 \xff\n")

    def test_line_bound(self):
        self.fails(b"x" * trace.MAX_LINE + b"\n")

    def test_file_bound(self):
        self.fails(b"normal\n" * (trace.MAX_BYTES // 7 + 1))

    def test_duplicate_start(self):
        self.fails(Log().root(1, 0).root(1, 0))

    def test_reversed_root_cycles(self):
        self.fails(b"@20 QTR R 1 0\n@10 QTR R 2 100\n")

    def test_carry_exit_without_entry(self):
        self.fails(before_hq().add("C", 2, 0))

    def test_unsampled_column(self):
        self.fails(before_hq().add("C", 1, 1))

    def test_missing_sample_column(self):
        self.fails(before_hq().add("C", 1, 12))

    def test_invalid_owner(self):
        self.fails(before_hq().add("C", 1, 1500))

    def test_bad_phase_order(self):
        self.fails(Log().root(1, 0).root(2, 0))

    def test_missing_H_cycle_cannot_skip_to_post_H_phase(self):
        self.fails(Log().root(1, 0).phases(trace.ROOT_PHASES[:11]))

    def test_carry_before_Hq_is_inconsistent(self):
        self.fails(Log().root(1, 0).add("C", 1, 0))

    def test_early_acceptance_is_inconsistent(self):
        self.fails(Log().root(1, 0).root(2, 101).root(6, 1))

    def test_duplicate_carry_entry(self):
        self.fails(before_hq().add("C", 1, 0).add("C", 1, 0))

    def test_cross_row_cycle_reordering_does_not_imply_error(self):
        log = before_hq().add("C", 1, 0)
        log.cycle -= 15
        log.add("C", 1, 50)
        result = self.result(log)
        self.assertEqual(result["observed_carry_rows"], [0, 1])
        self.assertTrue(result["cross_pe_append_reordered"])

    def test_carry_append_after_root_terminal_uses_actual_cycles(self):
        log = complete_log()
        log.lines = ([line for line in log.lines if "QTR C" not in line]
                     + [line for line in log.lines if "QTR C" in line])
        result = self.result(log)
        self.assertEqual(result["classification"], "TERMINAL_PROBE_UNBLOCK_OBSERVED")
        self.assertTrue(result["cross_pe_append_reordered"])

    def test_carry_can_precede_root_QREADY_callback(self):
        log = before_hq()
        log.cycle -= 15
        log.add("C", 1, 0)
        result = self.result(log)
        self.assertEqual(result["classification"], "PARTIAL_PROGRESS_OBSERVED")
        self.assertEqual(result["observed_carry_rows"], [0])

    def test_same_owner_cycle_reversal_is_rejected(self):
        log = before_hq().add("C", 1, 0)
        log.cycle -= 15
        log.add("C", 2, 0)
        self.fails(log)

    def test_wrong_H_completion(self):
        self.fails(before_hq().root(4, 6))

    def test_duplicate_Hq_QREADY(self):
        self.fails(before_hq().root(5, 2))

    def test_marker_after_unblock(self):
        self.fails(complete_log().root(1, 0))

    def test_reason5_without_complete_root(self):
        self.fails(Log().root(1, 0).root(2, 101).root(6, 5))

    def test_integer_bound(self):
        self.fails(b"@0 QTR R 1 65536\n")
        self.fails(b"@18446744073709551616 QTR R 1 0\n")

    def test_CRLF(self):
        result = self.result(complete_log().data().replace(b"\n", b"\r\n"))
        self.assertEqual(result["classification"], "TERMINAL_PROBE_UNBLOCK_OBSERVED")


if __name__ == "__main__":
    unittest.main(verbosity=2)
