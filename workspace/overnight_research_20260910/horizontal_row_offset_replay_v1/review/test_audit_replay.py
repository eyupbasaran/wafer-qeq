"""Offline synthetic tests only; no actual evidence is read by these tests."""
import io
import tarfile
import unittest
import numpy as np
import audit_replay as audit


def log_lines(mode=0):
    result = []
    for coach, (length, offset) in enumerate(audit.COACHES):
        for stage in range(4):
            for x in (1, 0):
                result.append(f"@123 QEQFR 1 {x} {mode} {coach} {stage} "
                              f"{(coach+1)%2 if x else coach%2} "
                              f"{length if x or stage else 65535} {offset if x else 0}")
    return result


class Tests(unittest.TestCase):
    def test_both_reference_modes(self):
        for mode in (0, 1):
            self.assertTrue(audit.compare_raw(audit.expected(mode), mode)["matched"])
            self.assertTrue(audit.parse_log("\n".join(log_lines(mode)).encode(), mode)["complete_and_exact"])

    def test_arbitrary_global_interleaving(self):
        rows = log_lines()
        source = [s for s in rows if "QEQFR 1 1 " in s]
        sink = [s for s in rows if "QEQFR 1 0 " in s]
        self.assertTrue(audit.parse_log("\n".join(source + sink).encode(), 0)["complete_and_exact"])

    def test_partial_log_not_pass(self):
        value = audit.parse_log("\n".join(log_lines()[:13]).encode(), 0)
        self.assertFalse(value["complete_and_exact"])
        self.assertFalse(any(p["issues"] for p in value["per_pe"]))

    def test_duplicate_and_cap(self):
        rows = log_lines()
        rows.append(rows[-1])
        value = audit.parse_log("\n".join(rows).encode(), 0)
        self.assertFalse(value["complete_and_exact"])
        self.assertIn("Record cap exceeded", value["per_pe"][0]["issues"])

    def test_missing_middle_stage(self):
        rows = log_lines(); del rows[4]
        value = audit.parse_log("\n".join(rows).encode(), 0)
        self.assertTrue(value["per_pe"][1]["issues"])

    def test_bad_header_preserved(self):
        rows = log_lines(); rows[3] = rows[3].replace(" 11 0", " 63246 0")
        value = audit.parse_log("\n".join(rows).encode(), 0)
        self.assertEqual(value["records"][3]["header"], 63246)
        self.assertTrue(value["per_pe"][0]["issues"])

    def test_bad_format_run_and_range(self):
        for line in ["QEQFR 1 0", "QEQFR 1 0 1 0 0 0 65535 0", "QEQFR 1 0 0 0 0 0 65536 0"]:
            self.assertEqual(len(audit.parse_log(line.encode(), 0)["malformed"]), 1)

    def test_tail_mutation(self):
        raw = audit.expected(0); raw["value_history"][0, 0, 23] = 0
        result = audit.compare_raw(raw, 0)
        self.assertEqual(result["mismatched_words"], 1)
        self.assertFalse(result["matched"])

    def test_abi_mutation(self):
        raw = audit.expected(0); raw["status"] = raw["status"].astype(np.int64)
        self.assertTrue(audit.compare_raw(raw, 0)["abi_errors"])
        del raw["rows_history"]
        self.assertEqual(len(audit.compare_raw(raw, 0)["abi_errors"]), 2)

    def test_source_and_sink_distinct(self):
        raw = audit.expected(0)
        self.assertEqual(int(raw["rows_history"][0, 1, 24]), 23)
        self.assertEqual(int(raw["rows_history"][0, 0, 24]), 20)
        self.assertEqual(int(raw["value_history"][0, 0, 36]), 0xdeadbeef)

    def test_scratch_prefix_tail_and_unused_receiver(self):
        raw = audit.expected(0)
        self.assertEqual(raw["scratch_history"][0, 1, 24:36].tolist(), list(range(20, 8, -1)))
        self.assertTrue(np.all(raw["scratch_history"][0, 1, 36:48] == 65535))
        self.assertTrue(np.all(raw["scratch_history"][0, 0] == 0xdeadbeef))
        for x, index in ((1, 31), (1, 47), (0, 2)):
            changed = audit.expected(0)
            changed["scratch_history"][0, x, index] = 0
            self.assertEqual(audit.compare_raw(changed, 0)["mismatched_words"], 1)

    def test_mode_comparison_normalizes_only_mode(self):
        files = {}
        for mode in (0, 1):
            for name, value in audit.expected(mode).items():
                buffer = io.BytesIO(); np.savez(buffer, **{name: value})
                files[f"mode-{mode}/runtime-output/completed-{name}.npz"] = buffer.getvalue()
        result = audit.compare_modes(files)
        self.assertTrue(all(item["status"] == "MATCH" for item in result))
        self.assertEqual(next(item for item in result if item["symbol"] == "status")["raw_differing_words"], 2)

    def test_archive_path_rejection(self):
        for name in ("../bad", "/bad"):
            buffer = io.BytesIO()
            with tarfile.open(fileobj=buffer, mode="w:gz") as archive:
                entry = tarfile.TarInfo(name); entry.size = 1
                archive.addfile(entry, io.BytesIO(b"x"))
            with self.assertRaisesRegex(ValueError, "Unsafe"):
                audit.read_archive(buffer.getvalue())

    def test_npz_key_rejection(self):
        buffer = io.BytesIO(); np.savez(buffer, wrong=np.zeros(1, dtype=np.uint32))
        with self.assertRaisesRegex(ValueError, "One-symbol"):
            audit.decode_npz(buffer.getvalue(), "status")


if __name__ == "__main__":
    unittest.main()
