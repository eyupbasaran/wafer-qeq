"""Offline source, traversal and FP32 order tests; no compiler/SDK execution."""
import json
from pathlib import Path
import re
import tempfile
import unittest

import numpy as np

import build_unroll2 as build


def paired_slots(length):
    """Independent control-flow model, recording pair and tail positions."""
    slot, visits, pairs, tails = 0, [], [], []
    while slot + 1 < length:
        pairs.append((slot, slot + 1))
        visits.extend((slot, slot + 1))
        slot += 2
    if slot < length:
        tails.append(slot)
        visits.append(slot)
        slot += 1
    return visits, pairs, tails, slot


def ordered_result(diag, owner, columns, values, vector, visits):
    """FP32 multiply followed by FP32 add; intentionally no FMA/reassociation."""
    n = len(vector) // 2
    result = np.array([np.float32(diag * vector[owner]), np.float32(diag * vector[n + owner])], dtype=np.float32)
    for slot in visits:
        column, value = int(columns[slot]), values[slot]
        result[0] = np.float32(result[0] + np.float32(value * vector[column]))
        result[1] = np.float32(result[1] + np.float32(value * vector[n + column]))
    return result.view(np.uint32)


class BuildUnroll2Tests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.originals = {name: (build.SOURCE / name).read_bytes() for name in build.PINS}
        cls.pe = cls.originals["pe_multirow_control.csl"].decode().replace("\r\n", "\n")
        cls.layout = cls.originals["layout_multirow_control.csl"].decode().replace("\r\n", "\n")

    def test_frozen_pins(self):
        for name, value in self.originals.items():
            self.assertEqual(build.sha(value), build.PINS[name])

    def test_reversibility_and_only_declared_changes(self):
        for original, transform in ((self.pe, build.transform_pe), (self.layout, build.transform_layout)):
            generated, operations = transform(original)
            for operation in reversed(operations):
                self.assertEqual(generated.count(operation["new"]), 1)
                generated = generated.replace(operation["new"], operation["old"], 1)
            self.assertEqual(generated, original)

    def test_original_else_loop_byte_exact(self):
        generated, _ = build.transform_pe(self.pe)
        self.assertEqual(generated.count(build.OLD_LOOP), 1)
        self.assertIn("    } else {\n" + build.OLD_LOOP + "    }\n", generated)
        pattern = r"fn fused_spmv\(vector: \[\*\]f32\) void \{\n(.*?)\n\}\n\n// Global gather ABI"
        old_body = re.search(pattern, self.pe, re.S).group(1)
        new_body = re.search(pattern, generated, re.S).group(1)
        self.assertEqual(new_body.replace(build.PAIRED_LOOP, build.OLD_LOOP), old_body)

    def test_sequence_operations_are_same_two_accumulators(self):
        paired = build.PAIRED_LOOP.split("    } else {\n", 1)[0]
        expected = [
            ("value0", "column0"), ("value1", "column1"), ("value", "column"),
        ]
        operations = re.findall(r"product_([st]) \+= (\w+) \* vector\[([^\]]+)\];", paired)
        self.assertEqual(operations, [(rhs, value, column if rhs == "s" else "N + " + column)
                                      for value, column in expected for rhs in ("s", "t")])
        self.assertIn("while (slot + 1 < local_length) : (slot += 2)", paired)
        self.assertIn("if (slot < local_length)", paired)
        self.assertEqual(re.findall(r"var product_[^\n]+", paired), [])
        self.assertEqual(paired.count("columns[ell_base + slot + 1]"), 1)
        self.assertEqual(paired.count("values[ell_base + slot + 1]"), 1)
        self.assertEqual(paired.count("columns[ell_base + slot]"), 2)
        self.assertEqual(paired.count("values[ell_base + slot]"), 2)

    def test_every_length_and_all_local_row_address_bounds(self):
        for length in range(67):
            visits, pairs, tails, final_slot = paired_slots(length)
            self.assertEqual(visits, list(range(length)))
            self.assertEqual(len(pairs), length // 2)
            self.assertEqual(len(tails), length % 2)
            self.assertEqual(final_slot, length)
            for rows_per_pe in (1, 3):
                for row in range(rows_per_pe):
                    addresses = [row * 66 + slot for slot in visits]
                    self.assertEqual(addresses, list(range(row * 66, row * 66 + length)))
                    self.assertTrue(all(row * 66 <= x < (row + 1) * 66 for x in addresses))
                    self.assertTrue(all(0 <= x < rows_per_pe * 66 for x in addresses))

    def test_fp32_parity_all_lengths_and_adversarial_values(self):
        rng = np.random.default_rng(20260906)
        # Signed zero, cancellation, subnormals and wide finite magnitudes.
        special = np.array([0.0, -0.0, 1.0, -1.0, 2**-149, -(2**-149), 2**-126,
                            -(2**-126), 2**24, -(2**24), 2**-24, -(2**-24)], dtype=np.float32)
        cases = [(np.resize(special, 210), np.resize(special[::-1], 66), np.float32(-0.0))]
        for _ in range(16):
            vector = rng.uniform(-1, 1, 210).astype(np.float32) * np.exp2(rng.integers(-30, 30, 210)).astype(np.float32)
            values = rng.uniform(-1, 1, 66).astype(np.float32) * np.exp2(rng.integers(-30, 30, 66)).astype(np.float32)
            cases.append((vector, values, np.float32(rng.uniform(0.1, 10))))
        for vector, values, diagonal in cases:
            for length in range(67):
                # Arrays terminate at length: accidental tail reads must fail.
                columns = rng.integers(0, 105, length, dtype=np.int32)
                before = (columns.tobytes(), values.tobytes(), vector.tobytes())
                expected = ordered_result(diagonal, 52, columns, values[:length], vector, range(length))
                actual = ordered_result(diagonal, 52, columns, values[:length], vector, paired_slots(length)[0])
                np.testing.assert_array_equal(actual, expected)
                self.assertEqual(before, (columns.tobytes(), values.tobytes(), vector.tobytes()))

    def test_zero_length_preserves_negative_zero_seed(self):
        vector = np.ones(210, dtype=np.float32)
        actual = ordered_result(np.float32(-0.0), 0, [], [], vector, paired_slots(0)[0])
        np.testing.assert_array_equal(actual, np.array([0x80000000, 0x80000000], dtype=np.uint32))

    def test_existing_abi_calls_timestamps_and_global_state_unchanged(self):
        generated, _ = build.transform_pe(self.pe)
        for pattern in (r"@export_symbol\([^\n]+\);", r"reduce_mod\.allreduce\([^\n]+\);",
                        r"timestamp\.get_timestamp\([^\n]+\);", r"^var [^\n]+",
                        r"fused_spmv\(&global_vector\)"):
            self.assertEqual(re.findall(pattern, generated, re.M), re.findall(pattern, self.pe, re.M))
        self.assertEqual(generated.count("fused_spmv(&global_vector)"), 5)
        for entry in ("probe_spmv", "one_update_control", "solve_control", "enable_timer", "sync", "reference_timestamps"):
            self.assertEqual(generated.count("fn " + entry + "("), 1)

    def test_compile_parameter_and_layout_contract(self):
        pe, _ = build.transform_pe(self.pe)
        layout, _ = build.transform_layout(self.layout)
        self.assertIn("param UNROLL2: i16;", pe)
        self.assertIn("param UNROLL2: i16 = 0;", layout)
        self.assertIn(".UNROLL2 = UNROLL2,", layout)
        self.assertIn('"pe_unroll2.csl"', layout)
        for text in (pe, layout):
            self.assertEqual(text.count("@comptime_assert((UNROLL2 == 0) or (UNROLL2 == 1));"), 1)
        self.assertEqual(re.findall(r"@export_name\([^\n]+\);", layout), re.findall(r"@export_name\([^\n]+\);", self.layout))

    def test_mutated_and_duplicate_anchors_rejected(self):
        for altered in (self.pe.replace("product_s += value * vector[column];", "product_s += 0.0;", 1),
                        self.pe + build.OLD_LOOP,
                        self.pe.replace("param MAX_GATHER_RECORDS: i16;", "param OTHER: i16;")):
            with self.assertRaises(ValueError):
                build.transform_pe(altered)

    def test_exclusive_deterministic_generation_and_hashes(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            out = root / "generated"
            result = build.generate(out)
            self.assertEqual(set(result["files"]), {"pe_unroll2.csl", "layout_unroll2.csl", "SOURCE_SHA256.json"})
            manifest = json.loads((out / "SOURCE_SHA256.json").read_text())
            self.assertEqual(manifest["compile_parameter"], {"name": "UNROLL2", "type": "i16", "default": 0, "allowed": [0, 1]})
            for name, identity in manifest["generated_sources"].items():
                value = (out / name).read_bytes()
                self.assertEqual(len(value), identity["bytes"])
                self.assertEqual(build.sha(value), identity["sha256"])
            original_output = {p.name: p.read_bytes() for p in out.iterdir()}
            with self.assertRaises(FileExistsError):
                build.generate(out)
            self.assertEqual(original_output, {p.name: p.read_bytes() for p in out.iterdir()})
            second = root / "second"
            build.generate(second)
            self.assertEqual(original_output, {p.name: p.read_bytes() for p in second.iterdir()})
            altered = root / "altered"
            altered.mkdir()
            for name, value in self.originals.items():
                with (altered / name).open("xb") as stream:
                    stream.write(value + b"\n")
            with self.assertRaisesRegex(ValueError, "Frozen source hash"):
                build.generate(root / "rejected", altered)
            self.assertFalse((root / "rejected").exists())


if __name__ == "__main__":
    unittest.main()
