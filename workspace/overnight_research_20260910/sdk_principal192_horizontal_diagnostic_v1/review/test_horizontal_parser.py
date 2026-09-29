import importlib.util
from pathlib import Path
import unittest
import numpy as np

HERE = Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location("horizontal_parser", HERE / "parse_horizontal_log.py")
p = importlib.util.module_from_spec(spec)
spec.loader.exec_module(p)


def arrays():
    a = np.broadcast_to(np.arange(24, dtype=np.uint16), (8, 8, 24)).copy()
    n = np.full((8, 8, 1), 24, dtype=np.uint16)
    return a, n, a.copy(), n.copy()


def complete_log(data=None):
    columns, ncols, rows, nrows = data or arrays()
    lines = []
    for y in range(8):
        for x in range(8):
            seq = 0
            required = [i for i in range(1, 19) if not (i == 6 and y == 0) and not (i == 5 and y == 7)]
            for event in [e for e in required if e <= 13]:
                seq += 1
                payload = (1, 0, 3*y) if event == 11 else (0, 0, 1)
                lines.append(f"@1 QEQPH 1 {seq} {x} {y} {event} " + " ".join(map(str, payload)))
            for task, (first, kind, _) in p.SPEC.items():
                total = p.count_for(task, x)
                initial = 1 if task in ("rx_west", "tx_west") else 0
                for coach in range(total):
                    pred = p.predicted(task, x, y, coach, rows, nrows)
                    for stage in range(4):
                        seq += 1
                        length = 65535 if kind == "rx" and stage == 0 else pred["expected_length"]
                        values = [1, seq, x, y, first+stage, total-coach,
                                  (initial+coach) % 2, length, pred["expected_offset"]]
                        lines.append("@2 QEQHC " + " ".join(map(str, values)))
            for event in [e for e in required if e >= 14]:
                seq += 1
                lines.append(f"@3 QEQPH 1 {seq} {x} {y} {event} 0 0 0")
    return ("\n".join(lines)+"\n").encode()


class Tests(unittest.TestCase):
    def setUp(self):
        self.data = arrays()
        self.raw = complete_log(self.data)

    def parse(self, raw):
        return p.parse_log(raw, *self.data)

    def mutate(self, event, field, value):
        lines = self.raw.decode().splitlines()
        for i, line in enumerate(lines):
            words = line.split()
            if words[1] == "QEQHC" and int(words[6]) == event:
                words[field] = str(value)
                lines[i] = " ".join(words)
                break
        return ("\n".join(lines)+"\n").encode()

    def test_complete_4720_records(self):
        r = self.parse(self.raw)
        self.assertEqual(r["status"], "COMPLETE_PROTOCOL_EVENT_SETS_OBSERVED")
        self.assertEqual(r["valid_records"], 4720)
        self.assertEqual(r["neighbor_header_pairs"], {"MATCH": 448})
        self.assertEqual(r["pes_before_host_callback_observed"], 64)

    def test_partial_prefix_no_deadlock_claim(self):
        r = self.parse(b"\n".join(self.raw.splitlines()[:20])+b"\n")
        self.assertEqual(r["status"], "PARTIAL_DIAGNOSTIC_LOG")
        self.assertEqual(r["pes_observed"], 1)
        self.assertEqual(r["malformed_lines"], [])

    def test_header_mismatch(self):
        r = self.parse(self.mutate(21, 9, 22))
        self.assertEqual(r["status"], "OBSERVED_HORIZONTAL_CONTRACT_MISMATCH")
        self.assertGreater(r["neighbor_header_mismatches"], 0)

    def test_unknown_preheader_length(self):
        r = self.parse(self.mutate(20, 9, 0))
        self.assertGreater(r["coach_contract_issue_records"], 0)
        self.assertEqual(r["malformed_lines"], [])

    def test_bad_buffer_count_offset(self):
        for event, field, value in [(20, 8, 1), (20, 7, 6), (28, 10, 24)]:
            with self.subTest(event=event, field=field):
                r = self.parse(self.mutate(event, field, value))
                self.assertGreater(r["coach_contract_issue_records"], 0)

    def test_duplicate_or_skipped_task_stage(self):
        r = self.parse(self.mutate(21, 6, 22))
        self.assertGreater(r["coach_contract_issue_records"], 0)

    def test_shared_sequence_duplicate(self):
        r = self.parse(self.mutate(20, 3, 2))
        self.assertEqual(r["status"], "LOG_CONTRACT_ERRORS")
        self.assertGreater(len(r["local_sequence_issues"]), 0)

    def test_malformed_interleaving_retained(self):
        r = self.parse(b"QEQPH 1 1 QEQHC 2 3 4\n@5 ordinary text\n")
        self.assertEqual(len(r["malformed_lines"]), 1)
        self.assertEqual(r["unparsed_lines"][0]["text"], "@5 ordinary text")

    def test_cap_families_and_range(self):
        for record in [b"QEQPH 1 128 0 0 65535 0 0 0\n", b"QEQHC 1 128 0 0 65535 0 0 0 0\n"]:
            r = self.parse(record)
            self.assertEqual(r["malformed_lines"], [])
            self.assertTrue(r["per_pe"][0]["cap_seen"])
            self.assertEqual(r["status"], "LOG_CONTRACT_ERRORS")  # missing1..127 is retained
        self.assertEqual(len(self.parse(b"QEQHC 1 129 0 0 65535 0 0 0 0\n")["malformed_lines"]), 1)
        self.assertEqual(len(self.parse(b"QEQHC 1 3 8 0 20 7 0 65535 0\n")["malformed_lines"]), 1)

    def test_wrong_family_and_utf8(self):
        self.assertEqual(len(self.parse(b"QEQPH 1 3 0 0 20 0 0 0\n")["malformed_lines"]), 1)
        r = self.parse(b"\xff\n")
        self.assertTrue(r["invalid_utf8_present"])
        self.assertEqual(r["status"], "LOG_CONTRACT_ERRORS")

    def test_source_dictionary_model_by_explicit_forwarding(self):
        # Independent sequential removal, including sparse/empty payloads.
        rows, nrows = self.data[2:]
        for y in range(8):
            for origin in range(8):
                dictionary = [r for r in range(24) if (r+origin+y) % 3 != 1]
                rows[y, origin, :] = 65535
                rows[y, origin, :len(dictionary)] = dictionary
                nrows[y, origin, 0] = len(dictionary)
        for y in range(8):
            for origin in range(8):
                source = [int(v) for v in rows[y, origin, :int(nrows[y, origin, 0])]]
                payload = [r for r in source if r >= 3*(origin+1)]
                previous_removed = 0
                for sender in range(origin, 7):
                    pred = p.predicted("tx_east", sender, y, sender-origin, rows, nrows)
                    self.assertEqual(pred["expected_rows"], payload)
                    self.assertEqual(pred["expected_offset"], previous_removed)
                    target = sender+1
                    rx = p.predicted("rx_west", target, y, sender-origin, rows, nrows)
                    self.assertEqual(rx["expected_rows"], payload)
                    consumed = [r for r in payload if r < 3*(target+1)]
                    previous_removed = len(consumed)
                    payload = payload[len(consumed):]
                payload = list(reversed([r for r in source if r < 3*origin]))
                previous_removed = 0
                for sender in range(origin, 0, -1):
                    pred = p.predicted("tx_west", sender, y, origin-sender, rows, nrows)
                    self.assertEqual(pred["expected_rows"], payload)
                    self.assertEqual(pred["expected_offset"], previous_removed)
                    target = sender-1
                    rx = p.predicted("rx_east", target, y, origin-sender, rows, nrows)
                    self.assertEqual(rx["expected_rows"], payload)
                    consumed = [r for r in payload if r >= 3*target]
                    previous_removed = len(consumed)
                    payload = payload[len(consumed):]

    def test_custody_helper_pin_and_bad_package(self):
        base = p.load_base()
        self.assertEqual(base.ARRAYS_SHA, "b1382067a9099e887de0725f059f4fa509569fcca6a07c3862979a49373df093")
        with self.assertRaises(AssertionError):
            p.authenticate(p.ROOT, "invalid")


if __name__ == "__main__":
    unittest.main(verbosity=2)
