"""Offline source-transform and bounded-record tests; no SDK or science execution."""
import json
from pathlib import Path
import re
import tempfile
import unittest
import types
from unittest.mock import patch

import build_spmv_profile as build


class RecordModel:
    """Minimal independent model of activation, stores and saturating count."""
    def __init__(self, enabled, diagnostic=False):
        self.records = [[0] * 6 for _ in range(55)]
        self.meta = [1, int(enabled), 0, 0]
        self.active = enabled and not diagnostic

    def record(self, words):
        if not self.active:
            return
        if self.meta[2] >= 55:
            self.meta[3] = 1
        else:
            self.records[self.meta[2]] = list(words)
            self.meta[2] += 1


class BuildSpmvProfileTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.originals = {name: (build.SOURCE / name).read_bytes() for name in build.PINS}
        cls.pe = cls.originals["pe_multirow_control.csl"].decode().replace("\r\n", "\n")
        cls.layout = cls.originals["layout_multirow_control.csl"].decode().replace("\r\n", "\n")

    def test_frozen_pins(self):
        for name, digest in build.PINS.items():
            self.assertEqual(build.sha(self.originals[name]), digest)

    def test_reversibility(self):
        for original, transform in ((self.pe, build.instrument_pe), (self.layout, build.instrument_layout)):
            value, operations = transform(original)
            for operation in reversed(operations):
                self.assertEqual(value.count(operation["new"]), 1)
                value = value.replace(operation["new"], operation["old"], 1)
            self.assertEqual(value, original)

    def test_v2_recorder_constants_and_layout_are_unchanged(self):
        path = build.HERE.parent / "spmv_profile_v2/package-v1/build_spmv_profile.py"
        data = path.read_bytes()
        self.assertEqual(build.sha(data), "432e4b58c3feeb1273e492a5860af7d1fbc99671fb0b6640c73e93f34a2cbe9e")
        old = types.ModuleType("frozen_v2_recorder_for_source_test")
        old.__file__ = str(path)
        exec(compile(data, str(path), "exec"), old.__dict__)
        for name in ("PINS", "CAPACITY", "EXPORTS", "META_FIELDS", "DECLARATIONS", "ENTRY", "EXIT"):
            self.assertEqual(getattr(build, name), getattr(old, name), name)
        self.assertEqual(build.expected_calls(), old.expected_calls())
        layout, _ = build.instrument_layout(self.layout)
        self.assertEqual(layout, old.instrument_layout(self.layout)[0])
        self.assertEqual(build.sha(layout.encode()), build.V2_LAYOUT_SHA256)

    def test_only_marker_location_differs_from_v2_pe(self):
        generated, _ = build.instrument_pe(self.pe)
        self.assertEqual(generated.count(build.HELPERS), 1)
        restored = generated.replace(build.HELPERS, "", 1)
        restored = restored.replace("  spmv_profile_begin();\n", "")
        restored = restored.replace("  spmv_profile_finish();\n", "")
        start = "fn fused_spmv(vector: [*]f32) void {\n"
        self.assertEqual(restored.count(start), 1)
        restored = restored.replace(start, start + build.ENTRY, 1)
        end = "    ap_local[b] = product_s;\n    ap_local[b + 1] = product_t;\n  }\n}\n\n// Global gather ABI"
        replacement = "    ap_local[b] = product_s;\n    ap_local[b + 1] = product_t;\n  }\n" + build.EXIT + "}\n\n// Global gather ABI"
        self.assertEqual(restored.count(end), 1)
        restored = restored.replace(end, replacement, 1)
        self.assertEqual(build.sha(restored.encode()), "1cb8a756f7bada0163e26b4ae11a011bcfa6795091345c7e9ae59aeaa616afb1")

    def test_exact_four_callsite_pairs_and_original_functions(self):
        result, _ = build.instrument_pe(self.pe)
        self.assertEqual(result.count("  spmv_profile_begin();"), 4)
        self.assertEqual(result.count("  spmv_profile_finish();"), 4)
        self.assertEqual(build.CALL_SITES, ("prepare_initial_scalars", "prepare_php_scalars",
                                          "prepare_refresh_scalars", "prepare_final_scalars"))
        for name in build.CALL_SITES:
            value = build.function_text(result, name)
            self.assertIn("  spmv_profile_begin();\n  fused_spmv(&global_vector);\n  spmv_profile_finish();", value)
            restored = value.replace("  spmv_profile_begin();\n", "").replace("  spmv_profile_finish();\n", "")
            self.assertEqual(restored, build.function_text(self.pe, name))
        for name in ("fused_spmv", "probe_spmv", "prepare_probe_dot", "finish_probe"):
            self.assertEqual(build.function_text(result, name), build.function_text(self.pe, name))
            self.assertNotIn("spmv_profile_", build.function_text(result, name))
        self.assertEqual(result.count("fused_spmv(&global_vector)"), 5)
        for pattern in (r"reduce_mod\.allreduce\([^\n]+\);", r"@export_name\([^\n]*fn[^\n]+\);",
                        r"@export_symbol\([^\n]*fn[^\n]+\);"):
            self.assertEqual(re.findall(pattern, result), re.findall(pattern, self.pe))

    def test_layout_hash_drift_rejected_before_output(self):
        transform = build.instrument_layout
        def altered(original):
            value, operations = transform(original)
            return value + "\n", operations
        with tempfile.TemporaryDirectory() as temp:
            output = Path(temp) / "rejected"
            with patch.object(build, "instrument_layout", altered):
                with self.assertRaisesRegex(ValueError, "Generated layout differs from accepted v2"):
                    build.generate(output)
            self.assertFalse(output.exists())

    def test_only_two_new_timestamp_sites_and_no_duration_math(self):
        result, _ = build.instrument_pe(self.pe)
        self.assertEqual(result.count("timestamp.get_timestamp("), self.pe.count("timestamp.get_timestamp(") + 2)
        self.assertEqual(result.count("timestamp.get_timestamp(&spmv_profile_start);"), 1)
        self.assertEqual(result.count("timestamp.get_timestamp(&spmv_profile_end);"), 1)
        for forbidden in ("profile_record(", "profile_cycles", "sequence_hash", "profile_last_low", "delta ="):
            self.assertNotIn(forbidden, result)
        self.assertEqual(len(re.findall(r"spmv_trace_words\[base(?: \+ [1-5])?\] =", build.EXIT)), 6)

    def test_activation_anchors_and_probe_diagnostic_exclusion(self):
        result, _ = build.instrument_pe(self.pe)
        self.assertIn("reset_spmv_profile();\n  timestamp.get_timestamp(&tsc_start);\n  spmv_profile_active = (ENABLE_PROFILE == 1) and (!diagnostic);", result)
        self.assertIn("timestamp.get_timestamp(&tsc_end);\n  spmv_profile_active = false;", result)
        self.assertEqual(result.count("spmv_profile_active = (ENABLE_PROFILE == 1) and (!diagnostic);"), 1)
        for enabled, diagnostic, expected in ((False, False, [1, 0, 0, 0]), (True, True, [1, 1, 0, 0])):
            model = RecordModel(enabled, diagnostic)
            model.record([1, 2, 3, 4, 5, 6])
            self.assertEqual(model.meta, expected)
            self.assertTrue(all(row == [0] * 6 for row in model.records))
        probe = RecordModel(True)
        probe.active = False
        probe.record([1] * 6)
        self.assertEqual(probe.meta[2], 0)

    def test_record_capacity_preserves_all55_and_flags56(self):
        self.assertIn("spmv_profile_meta[2] >= @as(u32, SPMV_PROFILE_CAPACITY)", build.EXIT)
        self.assertIn("const SPMV_PROFILE_CAPACITY: i16 = 55;", build.DECLARATIONS)
        self.assertNotIn("return", build.EXIT)
        model = RecordModel(True)
        for index in range(55):
            model.record([index * 6 + word for word in range(6)])
        self.assertEqual(model.meta, [1, 1, 55, 0])
        preserved = [row.copy() for row in model.records]
        model.record([65535] * 6)
        self.assertEqual(model.meta, [1, 1, 55, 1])
        self.assertEqual(model.records, preserved)
        model.active = False
        model.record([0] * 6)
        self.assertEqual(model.records, preserved)

    def test_schema_abi_and_exact_spmv_order(self):
        schema = build.profile_schema()
        self.assertEqual(schema["exported_bytes_per_pe"], 676)
        self.assertEqual(schema["exported_bytes_per_pe"], sum((2 if dtype == "u16" else 4) * length for dtype, length in build.EXPORTS.values()))
        self.assertEqual(schema["arrays"]["spmv_trace_words"]["per_pe_shape"], [55, 6])
        calls = build.expected_calls()
        self.assertEqual(len(calls), 55)
        self.assertEqual(calls[0], {"kind": "initial_x", "iteration": 0})
        self.assertEqual(calls[-1], {"kind": "final_x", "iteration": 46})
        self.assertEqual([x["iteration"] for x in calls if x["kind"] == "direction_p"], list(range(1, 47)))
        self.assertEqual([x["iteration"] for x in calls if x["kind"] == "refresh_x"], [8, 16, 24, 32, 40, 45, 46])
        for index, call in enumerate(calls):
            if call["kind"] == "refresh_x":
                self.assertEqual(calls[index - 1], {"kind": "direction_p", "iteration": call["iteration"]})

    def test_both_geometry_metadata_and_unchanged_raw_abi(self):
        schema = build.profile_schema()
        self.assertEqual(schema["schema"], "waferqeq-multirow-spmv-profile-v3")
        self.assertEqual(schema["version"], 3)
        self.assertEqual(schema["host_validation_schema"], "qeq-multirow-spmv-raw-profile-validation-v2")
        self.assertEqual(schema["raw_abi_version"], 1)
        self.assertNotIn("pilot_geometry", schema)
        self.assertEqual(schema["supported_geometries"], [
            {"nrows": 105, "rows_per_pe": 1, "width": 15, "height": 7, "physical_pes": 105},
            {"nrows": 105, "rows_per_pe": 3, "width": 7, "height": 5, "physical_pes": 35}])
        for geometry in schema["supported_geometries"]:
            with self.subTest(rows_per_pe=geometry["rows_per_pe"]):
                npe = geometry["physical_pes"]
                self.assertEqual(npe, geometry["width"] * geometry["height"])
                self.assertEqual(npe * geometry["rows_per_pe"], geometry["nrows"])
                self.assertEqual(schema["enabled_success_meta"], [1, 1, 55, 0])
                self.assertEqual(schema["disabled_meta"], [1, 0, 0, 0])
                self.assertTrue(schema["disabled_trace_zero"])
                self.assertEqual([npe, *schema["arrays"]["spmv_trace_words"]["per_pe_shape"]],
                                 [105 if geometry["rows_per_pe"] == 1 else 35, 55, 6])
        self.assertEqual(schema["layout_unchanged_from_v2_sha256"], build.V2_LAYOUT_SHA256)
        self.assertEqual(schema["full_solve_call_sites"], list(build.CALL_SITES))

    def test_layout_exports_and_entrypoints(self):
        result, _ = build.instrument_layout(self.layout)
        self.assertIn("param ENABLE_PROFILE: i16 = 0;", result)
        self.assertIn('"pe_spmv_profile.csl"', result)
        self.assertIn(".ENABLE_PROFILE = ENABLE_PROFILE,", result)
        self.assertEqual(re.findall(r'@export_name\("[^\"]+", fn[^\n]+', result),
                         re.findall(r'@export_name\("[^\"]+", fn[^\n]+', self.layout))
        for name, (dtype, _) in build.EXPORTS.items():
            self.assertIn(f'@export_name("{name}", [*]{dtype}, true);', result)

    def test_anchor_failure_and_instrumented_input_rejected(self):
        for site in build.CALL_SITES:
            anchor = "fn " + site + "() void {\n  fused_spmv(&global_vector);"
            for altered in (self.pe.replace(anchor, anchor.replace("fused_spmv", "renamed_spmv"), 1),
                            self.pe + "\n" + anchor):
                with self.assertRaises(ValueError):
                    build.instrument_pe(altered)
        result, _ = build.instrument_pe(self.pe)
        with self.assertRaises(ValueError):
            build.instrument_pe(result)

    def test_generation_fresh_exclusive_and_hash_bound(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            out = root / "generated"
            result = build.generate(out)
            self.assertEqual(set(result["files"]), {"pe_spmv_profile.csl", "layout_spmv_profile.csl", "spmv_profile_schema.json", "SOURCE_SHA256.json"})
            manifest = json.loads((out / "SOURCE_SHA256.json").read_text())
            self.assertEqual(manifest["schema"], "waferqeq-multirow-spmv-profile-source-v3")
            self.assertEqual(manifest["v2_layout_sha256"], build.V2_LAYOUT_SHA256)
            self.assertEqual(manifest["fused_spmv_sha256"], build.sha(build.function_text(self.pe, "fused_spmv").encode()))
            self.assertEqual(json.loads((out / "spmv_profile_schema.json").read_text()), build.profile_schema())
            for name, identity in manifest["generated_sources"].items():
                self.assertEqual(build.sha((out / name).read_bytes()), identity["sha256"])
            with self.assertRaises(FileExistsError):
                build.generate(out)
            altered = root / "altered-source"
            altered.mkdir()
            for name, value in self.originals.items():
                with (altered / name).open("xb") as stream:
                    stream.write(value + b"\n")
            with self.assertRaisesRegex(ValueError, "Frozen source hash"):
                build.generate(root / "bad-generated", altered)
            self.assertFalse((root / "bad-generated").exists())


if __name__ == "__main__":
    unittest.main()
