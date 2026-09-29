"""Offline source and record-model checks only; no SDK, network or solver run."""
from collections import Counter
import json
from pathlib import Path
import re
import tempfile
import unittest

import build_timeline as build


class RecordModel:
    """Independent small model of the generated bounded recording logic."""
    def __init__(self, enabled):
        self.enabled = bool(enabled)
        self.records = [[0, 0, 0] for _ in range(102)]
        self.meta = [1, int(enabled), 0, 0]
        self.active = False

    def append(self, words):
        if self.meta[2] >= 102:
            self.meta[3] = 1
        else:
            self.records[self.meta[2]] = list(words)
            self.meta[2] += 1

    def begin(self, words, diagnostic=False):
        self.active = self.enabled and not diagnostic
        if self.active:
            self.append(words)

    def mark(self, words):
        if self.enabled and self.active:
            self.append(words)

    def end(self, words):
        if self.enabled and self.active:
            self.append(words)
        self.active = False


class BuildTimelineTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.originals = {name: (build.SOURCE / name).read_bytes() for name in build.PINS}
        cls.pe = cls.originals["pe_multirow_control.csl"].decode().replace("\r\n", "\n")
        cls.layout = cls.originals["layout_multirow_control.csl"].decode().replace("\r\n", "\n")

    def test_frozen_source_pins(self):
        for name, digest in build.PINS.items():
            self.assertEqual(build.sha(self.originals[name]), digest)

    def test_exact_reversal_pe_and_layout(self):
        for original, transform in ((self.pe, build.instrument_pe), (self.layout, build.instrument_layout)):
            result, operations = transform(original)
            for operation in reversed(operations):
                self.assertEqual(result.count(operation["new"]), 1)
                result = result.replace(operation["new"], operation["old"], 1)
            self.assertEqual(result, original)

    def test_only_three_transition_hook_sites_and_one_timer_helper(self):
        output, _ = build.instrument_pe(self.pe)
        self.assertEqual(output.count("\n  timeline_mark();"), 3)
        for signature, _ in build.HOOKS:
            self.assertIn(signature + "\n  timeline_mark();", output)
        self.assertEqual(output.count("timestamp.get_timestamp("), self.pe.count("timestamp.get_timestamp(") + 1)
        self.assertEqual(output.count("timestamp.get_timestamp(&timeline_scratch);"), 1)
        self.assertEqual(output.count("timeline_append(&tsc_start);"), 1)
        self.assertEqual(output.count("timeline_append(&tsc_end);"), 1)

    def test_no_device_duration_math_or_scientific_failure_branch(self):
        for forbidden in ("delta", "profile_cycles", "sequence_hash", "@fadds", "@fmovs", "allreduce", "fail_both", "finish_run"):
            self.assertNotIn(forbidden, build.DECLARATIONS)
        self.assertEqual(len(re.findall(r"phase_trace_words\[base(?: \+ [12])?\] =", build.DECLARATIONS)), 3)
        self.assertNotIn("return", build.DECLARATIONS.replace("No scientific return path.", ""))

    def test_science_calls_guards_trace_and_functions_retained(self):
        output, ledger = build.instrument_pe(self.pe)
        for pattern in (r"reduce_mod\.allreduce\([^\n]+\);", r"fused_spmv\(&global_vector\)",
                        r"(?:stats|metrics|p_trace|ap_trace|active_trace|path_audit)\[[^\n]+"):
            self.assertEqual(re.findall(pattern, self.pe), re.findall(pattern, output))
        # Removing each injected operation reconstructs all old bodies, not just calls.
        for entry in reversed(ledger):
            output = output.replace(entry["new"], entry["old"], 1)
        self.assertEqual(output, self.pe)

    def test_diagnostic_sync_and_probe_stay_inactive(self):
        for enabled, diagnostic, expected in ((False, False, [1, 0, 0, 0]), (True, True, [1, 1, 0, 0])):
            model = RecordModel(enabled)
            model.begin([1, 2, 3], diagnostic)
            model.mark([4, 5, 6])
            model.end([7, 8, 9])
            self.assertEqual(model.meta, expected)
            self.assertEqual(model.records, [[0, 0, 0]] * 102)
        model = RecordModel(True)
        model.mark([1, 1, 1])
        self.assertEqual(model.meta, [1, 1, 0, 0])
        output, _ = build.instrument_pe(self.pe)
        self.assertIn(build.BEGIN, output)
        self.assertIn(build.END, output)
        for name, following in (("probe_spmv", "prepare_probe_dot"), ("sync", "reference_timestamps")):
            pattern = rf"fn {name}\(.*?(?=\nfn {following}\()"
            self.assertEqual(re.search(pattern, output, re.S).group(), re.search(pattern, self.pe, re.S).group())

    def test_exact102_point_capacity_endpoint_copies_and_post_end_exclusion(self):
        model = RecordModel(True)
        first, last = [65535, 65535, 42], [77, 3, 43]
        model.begin(first)
        for value in range(100):
            model.mark([value, value + 1, value + 2])
        model.end(last)
        self.assertEqual(model.meta, [1, 1, 102, 0])
        self.assertEqual(model.records[0], first)
        self.assertEqual(model.records[-1], last)
        saved = [row.copy() for row in model.records]
        model.mark([0, 0, 0])
        self.assertEqual(model.records, saved)
        self.assertFalse(model.active)

    def test_overflow_preserves_records_saturates_count(self):
        model = RecordModel(True)
        model.begin([0, 0, 0])
        for value in range(1, 102):
            model.mark([value, 0, 0])
        saved = [row.copy() for row in model.records]
        model.mark([65535, 65535, 65535])
        model.end([65535, 65535, 65535])
        self.assertEqual(model.meta, [1, 1, 102, 1])
        self.assertEqual(model.records, saved)
        self.assertIn("timeline_meta[2] >= @as(u32, TIMELINE_CAPACITY)", build.DECLARATIONS)

    def test_early_failure_preserves_partial_capture(self):
        model = RecordModel(True)
        model.begin([1, 0, 0])
        model.mark([2, 0, 0])
        model.end([3, 0, 0])
        self.assertEqual(model.meta, [1, 1, 3, 0])
        self.assertEqual(model.records[3:], [[0, 0, 0]] * 99)
        self.assertFalse(model.active)

    def test_schema_abi_and_independent_order(self):
        schema = build.timeline_schema()
        self.assertEqual(schema["capacity"], 102)
        self.assertEqual(schema["arrays"]["phase_trace_words"]["per_pe_shape"], [102, 3])
        self.assertEqual(schema["exported_bytes_per_pe"], sum((2 if dtype == "u16" else 4) * count for dtype, count in build.EXPORTS.values()))
        expected = [("whole_start", 0), ("initial_x", 0)]
        for index in range(46):
            iteration = index + 1
            expected.append(("p_update", iteration))
            if iteration % 8 == 0 or iteration in (45, 46):
                expected.append(("refresh_x", iteration))
            if iteration != 46:
                expected.append(("rho_direction", iteration))
        expected += [("final_x", 46), ("whole_end", 46)]
        points = schema["expected_successful_path"]["points"]
        self.assertEqual([(p["marker"], p["iteration"]) for p in points], expected)
        self.assertEqual([p["point_index"] for p in points], list(range(102)))
        self.assertEqual(points[-1]["interval_category"], None)
        counts = Counter(p["interval_category"] for p in points[:-1])
        self.assertEqual(dict(counts), {"setup": 1, "initial_x": 1, "p_update": 46, "refresh_x": 7, "direction": 45, "final_x": 1})
        self.assertEqual(schema["expected_successful_path"]["new_timestamp_calls"], 100)

    def test_schema_nested_gather_indices_and_work_census(self):
        path = build.timeline_schema()["expected_successful_path"]
        points = path["points"]
        nested = path["nested_p_gathers"]
        self.assertEqual(len(nested), 46)
        for index, record in enumerate(nested):
            self.assertEqual(record["gather_index"], index)
            self.assertEqual(record["iteration"], index + 1)
            self.assertEqual(points[record["start_point_index"]]["marker"], "p_update")
            self.assertEqual(record["end_point_index"], record["start_point_index"] + 1)
        work = path["macro_work"]
        self.assertEqual(sum(v["calls"] for v in work.values()), 101)
        self.assertEqual(sum(v["scalar_collectives"] for v in work.values()), 193)
        self.assertEqual(sum(v["spmvs"] for v in work.values()), 55)
        self.assertEqual(sum(v["vector_gathers"] for v in work.values()), 55)

    def test_layout_and_existing_exports_retained(self):
        pe, _ = build.instrument_pe(self.pe)
        layout, _ = build.instrument_layout(self.layout)
        self.assertIn("param ENABLE_PROFILE: i16 = 0;", layout)
        self.assertIn("@comptime_assert((ENABLE_PROFILE == 0) or (ENABLE_PROFILE == 1));", layout)
        self.assertIn('"pe_timeline.csl"', layout)
        self.assertIn(".ENABLE_PROFILE = ENABLE_PROFILE,", layout)
        for name, (dtype, _) in build.EXPORTS.items():
            self.assertIn(f'@export_symbol({name}_ptr, "{name}");', pe)
            self.assertIn(f'@export_name("{name}", [*]{dtype}, true);', layout)
        for original, output, pattern in ((self.pe, pe, r"@export_symbol\([^\n]+\);"), (self.layout, layout, r"@export_name\([^\n]+\);")):
            old_exports = re.findall(pattern, original)
            new_exports = [entry for entry in re.findall(pattern, output) if not any('"' + name + '"' in entry for name in build.EXPORTS)]
            self.assertEqual(new_exports, old_exports)

    def test_missing_and_duplicate_anchors_rejected(self):
        variants = [self.pe.replace("fn gather_p() void {", "fn changed_gather_p() void {"),
                    self.pe + "\n  timestamp.get_timestamp(&tsc_start);",
                    self.pe.replace("fn start_rho_reduction(restart: bool) void {", "fn another_function(restart: bool) void {")]
        for altered in variants:
            with self.assertRaises(ValueError):
                build.instrument_pe(altered)

    def test_generate_exclusive_files_hashes_and_wrong_input_rejection(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            out = root / "generated"
            result = build.generate(out)
            self.assertEqual(set(result["files"]), {"pe_timeline.csl", "layout_timeline.csl", "timeline_schema.json", "SOURCE_SHA256.json"})
            manifest = json.loads((out / "SOURCE_SHA256.json").read_text())
            for name, identity in manifest["generated_sources"].items():
                raw = (out / name).read_bytes()
                self.assertEqual(build.sha(raw), identity["sha256"])
                self.assertEqual(len(raw), identity["bytes"])
            saved = {p.name: p.read_bytes() for p in out.iterdir()}
            with self.assertRaises(FileExistsError):
                build.generate(out)
            self.assertEqual(saved, {p.name: p.read_bytes() for p in out.iterdir()})
            source = root / "wrong-source"
            source.mkdir()
            for name, value in self.originals.items():
                with (source / name).open("xb") as stream:
                    stream.write(value + b"\n")
            with self.assertRaisesRegex(ValueError, "Frozen source hash"):
                build.generate(root / "bad-output", source)
            self.assertFalse((root / "bad-output").exists())


if __name__ == "__main__":
    unittest.main()
