import hashlib
import importlib.util
import io
import json
from pathlib import Path
import tempfile
import unittest

import numpy as np

PATH = Path(__file__).with_name("parse_phase_log.py")
spec = importlib.util.spec_from_file_location("phase_parser", PATH)
p = importlib.util.module_from_spec(spec)
spec.loader.exec_module(p)


def line(seq, event, *, x=0, y=3, call=1, a=0, b=0, c=0):
    return f"@100 P4.4 [simprint] QEQPH {call} {seq} {x} {y} {event} {a} {b} {c}\n"


class ParserTests(unittest.TestCase):
    def setUp(self):
        self.cols = np.broadcast_to(np.arange(24, dtype=np.uint16), (8, 8, 24)).copy()
        self.ns = np.full((8, 8, 1), 24, dtype=np.uint16)

    def parse(self, text):
        return p.parse_log(text.encode(), self.cols, self.ns)

    def test_partial_missing_pes_remain_unobserved(self):
        r = self.parse(line(1, 1) + line(2, 2))
        self.assertEqual(r["status"], "PARTIAL_DIAGNOSTIC_LOG")
        self.assertEqual(r["pes_observed"], 1)
        self.assertEqual(r["last_event_counts"], {"unobserved": 63, "init": 1})

    def test_full64_eventsets_not_numerical_success(self):
        text = ""
        for y in range(8):
            ids = [i for i in range(1, 19) if not (i == 6 and y == 0 or i == 5 and y == 7)]
            for x in range(8):
                text += "".join(line(j, event, x=x, y=y, c=3*y+3 if event == 11 else 0)
                                for j, event in enumerate(ids, 1))
        r = self.parse(text)
        self.assertEqual(r["status"], "COMPLETE_EVENT_SETS_OBSERVED")
        self.assertEqual(r["valid_records"], 1136)
        self.assertEqual(r["pes_before_host_callback_observed"], 64)
        self.assertIn("numerical-success", r["scope"])

    def test_crosspe_interleaving_preserves_local_sequences(self):
        r = self.parse(line(1, 1, x=0) + line(1, 1, x=1) + line(2, 2, x=1) + line(2, 2, x=0))
        self.assertFalse(r["local_sequence_issues"])

    def test_duplicate_sequence_retained_and_rejected(self):
        r = self.parse(line(1, 1) + line(2, 2) + line(2, 2))
        self.assertEqual(r["valid_records"], 3)
        self.assertEqual(r["status"], "LOG_CONTRACT_ERRORS")
        self.assertTrue(r["local_sequence_issues"])

    def test_gap_and_reordering(self):
        for text in [line(1, 1) + line(3, 3), line(2, 2) + line(1, 1)]:
            self.assertTrue(self.parse(text)["local_sequence_issues"])

    def test_malformed_and_general_lines_preserved(self):
        bad = ["QEQPH 1 2\n", line(1, 1, x=8), line(1, 1, call=2),
               line(1, 99), line(1, 1, a=65536), line(32, 1), line(2, 65535)]
        r = self.parse("@0 reading ELF\n" + "".join(bad))
        self.assertEqual(len(r["malformed_lines"]), len(bad))
        self.assertEqual(r["unparsed_lines"][0]["text"], "@0 reading ELF")

    def test_cap_includes_last_record_and_no_inferred_completion(self):
        text = line(1, 1) + line(2, 2) + "".join(line(i, 3) for i in range(3, 32)) + line(32, 65535)
        r = self.parse(text)
        pe = next(v for v in r["per_pe"] if v["x"] == 0 and v["y"] == 3)
        self.assertTrue(pe["cap_seen"])
        self.assertEqual(pe["records"], 32)
        self.assertFalse(pe["normal_complete_event_set_observed"])
        self.assertEqual(pe["duplicate_event_ids"], [3])

    def cursor(self, a, b, c):
        r = {"line": 1, "x": 0, "y": 3, "a": a, "b": b, "c": c}
        return p.inspect_cursor(r, self.cols, self.ns)

    def test_pending_count_alone_not_unsafe(self):
        r = self.cursor(0, 1, 12)
        self.assertEqual(r["assessment"], "PENDING_COMPUTE_WITH_APPLICABLE_CURSOR")
        self.assertEqual(r["source_selected_columns"], [11, 10, 9])

    def test_north_blocked_cursor_predicts_omission(self):
        r = self.cursor(0, 1, 13)
        self.assertEqual(r["source_selected_columns"], [])
        self.assertEqual(r["local_columns_not_consumed_by_this_call"], [9, 10, 11])

    def test_south_bad_cursor_predicts_negative_index(self):
        r = self.cursor(1, 1, 8)
        self.assertEqual(r["source_predicted_negative_index_columns"], [8])
        self.assertEqual(r["source_predicted_cursor_after"], 12)

    def test_invalid_cursor_no_array_read(self):
        for a, c in [(7, 0), (0, 25), (1, 65535)]:
            self.assertEqual(self.cursor(a, 0, c)["assessment"], "INVALID_DIRECTION_OR_CURSOR")

    def test_frozen_local_package_and_input_schema(self):
        raw = (p.HERE / "package-v1/package.tar.gz").read_bytes()
        self.assertEqual(hashlib.sha256(raw).hexdigest(), p.PACKAGE_SHA)
        archive = p.read_tar(p.HERE / "package-v1/package.tar.gz")
        self.assertEqual(p.sha(archive[p.PE_NAME]), p.PE_SHA)
        self.assertEqual(p.sha(archive["arrays.npz"]), p.ARRAYS_SHA)
        self.assertEqual(p.sha(archive["fixture.json"]), p.FIXTURE_SHA)
        with np.load(io.BytesIO(archive["arrays.npz"]), allow_pickle=False) as z:
            self.assertEqual(z["input_mat_col_idx_buf"].shape, (8, 8, 24))

    def test_authentication_failure_does_not_parse(self):
        with tempfile.TemporaryDirectory() as tmp:
            with self.assertRaises(FileNotFoundError):
                p.authenticate(Path(tmp))


if __name__ == "__main__":
    out = Path(__file__).with_name("parser-tests-v1")
    out.mkdir()
    stream = io.StringIO()
    result = unittest.TextTestRunner(stream=stream, verbosity=2).run(
        unittest.defaultTestLoader.loadTestsFromTestCase(ParserTests))
    (out / "tests.txt").write_text(stream.getvalue(), encoding="utf-8")
    (out / "result.json").write_text(json.dumps({"status": "PASS" if result.wasSuccessful() else "FAIL",
        "tests_run": result.testsRun, "parser_sha256": p.sha(PATH.read_bytes()),
        "scope": "Synthetic parser/cursor tests and frozen local package inspection; no SSH or runtime."}, indent=2), encoding="utf-8")
    print(stream.getvalue())
    if not result.wasSuccessful(): raise SystemExit(1)
