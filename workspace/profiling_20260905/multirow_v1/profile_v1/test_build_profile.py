"""Offline source and arithmetic tests; no compiler or scientific execution."""
import json
from pathlib import Path
import random
import re
import tempfile
import unittest

import build_profile as build

MASK32, MASK48 = (1 << 32) - 1, (1 << 48) - 1


def checked_delta(previous, now, total=0):
    """Independent Python model of the generated bounded CSL arithmetic."""
    old_low, new_low = previous & MASK32, now & MASK32
    carry = int(new_low < old_low)
    delta = MASK32 - old_low + new_low + 1 if carry else new_low - old_low
    if (now >> 32) != (((previous >> 32) + carry) & 65535):
        raise ValueError("high16")
    if delta > build.PROFILE_LIMIT:
        raise ValueError("interval")
    if delta > build.PROFILE_LIMIT - total:
        raise ValueError("total")
    return delta


class BuildProfileTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.originals = {name: (build.SOURCE / name).read_bytes() for name in build.PINS}
        cls.pe = cls.originals["pe_multirow_control.csl"].decode().replace("\r\n", "\n")
        cls.layout = cls.originals["layout_multirow_control.csl"].decode().replace("\r\n", "\n")

    def test_pinned_inputs(self):
        for name, expected in build.PINS.items():
            self.assertEqual(build.sha(self.originals[name]), expected)

    def test_exact_roundtrip_all_edits(self):
        for original, transformer in ((self.pe, build.instrument_pe), (self.layout, build.instrument_layout)):
            result, ledger = transformer(original)
            for operation in reversed(ledger):
                self.assertEqual(result.count(operation["new"]), 1)
                result = result.replace(operation["new"], operation["old"], 1)
            self.assertEqual(result, original)

    def test_collective_calls_unchanged_and_probe_excluded(self):
        generated, _ = build.instrument_pe(self.pe)
        calls = r"reduce_mod\.allreduce\([^\n]+\);"
        self.assertEqual(re.findall(calls, generated), re.findall(calls, self.pe))
        self.assertEqual(generated.count("  profile_mark(PROFILE_SCALAR_COMM);"), 9)
        self.assertIn("  phase = PHASE_PROBE_DOT;\n  reduce_mod.allreduce(2, &collective, reduce_mod.TYPE_BINARY_OP.ADD);", generated)
        self.assertNotIn("var profile_events", generated)

    def test_reused_timestamp_anchors_and_activation_guard(self):
        generated, _ = build.instrument_pe(self.pe)
        self.assertEqual(generated.count("timestamp.get_timestamp(&tsc_start);"), 1)
        self.assertIn("reset_profile();\n  timestamp.get_timestamp(&tsc_start);\n  profile_begin(&tsc_start, diagnostic);", generated)
        self.assertIn("timestamp.get_timestamp(&tsc_end);\n  profile_end(&tsc_end);", generated)
        self.assertIn("if ((ENABLE_PROFILE == 1) and (!diagnostic))", generated)
        self.assertIn("profile_active = false;", generated)

    def test_rejects_missing_duplicate_and_added_scalar_anchors(self):
        for altered in (self.pe.replace("fn gather_p() void {", "fn gather_p_changed() void {"),
                        self.pe + "\nfn gather_p() void {}",
                        self.pe + "\nreduce_mod.allreduce(2, &collective, reduce_mod.TYPE_BINARY_OP.ADD);"):
            with self.assertRaises(ValueError):
                build.instrument_pe(altered)

    def test_declared_census_and_export_bytes(self):
        schema = build.profile_schema()
        expected = schema["expected_successful_path"]
        self.assertEqual(expected["marker_count"], 801)
        self.assertEqual(sum(expected["category_counts"]), 800)
        self.assertEqual(expected["category_counts"][15], 0)
        self.assertEqual(expected["category_counts"][3], 46)
        self.assertEqual(expected["category_counts"][5], 9)
        self.assertEqual(expected["category_counts"][6], 55)
        self.assertEqual(expected["category_counts"][7], 193)
        self.assertEqual(sum(expected["scalar_phase_counts"]), 193)
        self.assertEqual(schema["exported_bytes_per_pe"], sum((4 if dtype == "u32" else 2) * size for dtype, size in build.EXPORTS.values()))
        self.assertEqual(schema["off_contract"]["meta"], [1, 0, 0, 0, 0, 0, 0, 0])

    def test_sequence_fingerprint_detects_permutation(self):
        events = build.expected_sequence()
        changed = list(events)
        changed[25], changed[28] = changed[28], changed[25]
        self.assertNotEqual(build.sequence_hashes(changed), build.sequence_hashes(events))

    def test_timer_no_wrap_low32_wrap_and_full48_wrap(self):
        for previous, delta in ((10, 0), (10, 123), ((1 << 32) - 50, 100),
                                (MASK48 - 25, 100), (12345678, build.PROFILE_LIMIT)):
            self.assertEqual(checked_delta(previous, (previous + delta) & MASK48), delta)

    def test_timer_rejects_missing_high_carry_long_interval_and_total(self):
        with self.assertRaisesRegex(ValueError, "high16"):
            checked_delta((1 << 32) - 1, 1)
        with self.assertRaisesRegex(ValueError, "high16"):
            checked_delta(5, (1 << 32) + 10)
        with self.assertRaisesRegex(ValueError, "interval"):
            checked_delta(5, 5 + (1 << 31))
        with self.assertRaisesRegex(ValueError, "total"):
            checked_delta(1, 101, build.PROFILE_LIMIT - 99)

    def test_random_timer_arithmetic_matches_exact48_differences(self):
        rng = random.Random(20260905)
        for _ in range(2000):
            previous = rng.randrange(1 << 48)
            delta = rng.randrange(1 << 31)
            now = (previous + delta) & MASK48
            self.assertEqual(checked_delta(previous, now), (now - previous) & MASK48)

    def test_additive_cumulative_fixture_with_wrap(self):
        events = build.expected_sequence()
        counts, cycles, scalar_counts, scalar_cycles = [[0] * 16 for _ in range(4)]
        times = [(MASK48 - 100 + i * 13) & MASK48 for i in range(len(events))]
        total = 0
        for index, (category, phase) in enumerate(events[:-1]):
            delta = checked_delta(times[index], times[index + 1], total)
            total += delta
            counts[category] += 1
            cycles[category] += delta
            if category == 7:
                scalar_counts[phase] += 1
                scalar_cycles[phase] += delta
        expected = build.profile_schema()["expected_successful_path"]
        self.assertEqual(counts, expected["category_counts"])
        self.assertEqual(scalar_counts, expected["scalar_phase_counts"])
        self.assertEqual(sum(cycles), total)
        self.assertEqual(total, (times[-1] - times[0]) & MASK48)
        self.assertEqual(sum(scalar_cycles), cycles[7])

    def test_generator_fresh_no_clobber_and_source_hash_failure(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            output = root / "generated"
            result = build.generate(output)
            self.assertEqual(set(result["files"]), {"pe_multirow_profile.csl", "layout_multirow_profile.csl", "profile_schema.json", "SOURCE_SHA256.json"})
            manifest = json.loads((output / "SOURCE_SHA256.json").read_text())
            for name, identity in manifest["generated_sources"].items():
                self.assertEqual(build.sha((output / name).read_bytes()), identity["sha256"])
            with self.assertRaises(FileExistsError):
                build.generate(output)
            source = root / "bad-source"
            source.mkdir()
            for name, data in self.originals.items():
                with (source / name).open("xb") as stream:
                    stream.write(data + b"\n")
            fresh = root / "must-stay-absent"
            with self.assertRaisesRegex(ValueError, "Frozen source hash"):
                build.generate(fresh, source)
            self.assertFalse(fresh.exists())


if __name__ == "__main__":
    unittest.main()
