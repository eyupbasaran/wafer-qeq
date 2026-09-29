"""Host-only source/input tests; temporary fake math is never compiled."""
import io
import tempfile
import unittest
from pathlib import Path

import numpy as np

import prepare_source as ps
from test_make_kernel import FAKE_FRAGMENT

FAKE_ABI_FRAGMENT = FAKE_FRAGMENT + ("\n".join(
    f'var {name} = @zeros([{spec["words_per_pe"]}]{spec["type"]});\n'
    f'var {name}_ptr: [*]{spec["type"]} = &{name};\n'
    f'comptime {{ @export_symbol({name}_ptr, "{name}"); }}'
    for name, spec in ps.ABI.items()
) + "\n").encode("utf-8")


class PreparationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        with np.load(ps.FROZEN / "solver-inputs.npz", allow_pickle=False) as archive:
            cls.values = {name: archive[name].copy() for name in archive.files}
        with np.load(ps.BASE / "permutation.npz", allow_pickle=False) as archive:
            cls.permutation = {name: archive[name].copy() for name in archive.files}

    def copies(self):
        return ({k: v.copy() for k, v in self.values.items()},
                {k: v.copy() for k, v in self.permutation.items()})

    def test_exact_input_pins_and_shape(self):
        packed, proof = ps.load_packed(ps.FROZEN / "solver-inputs.npz", ps.BASE / "permutation.npz")
        self.assertEqual(packed.shape, (25, 40, 6))
        self.assertEqual(packed.dtype, np.dtype("<u4"))
        self.assertEqual(packed.nbytes, 24000)
        self.assertEqual(proof["solver_input"]["sha256"], ps.SOLVER_INPUT_SHA)

    def test_all_1000_owners_map_exactly(self):
        packed = ps.pack_vectors(self.values, self.permutation)
        p = self.permutation["new_to_old"]
        for owner in range(1000):
            y, x = divmod(owner, 40)
            old = p[3 * owner:3 * owner + 3]
            for name, low in [("chi", 0), ("B", 3)]:
                np.testing.assert_array_equal(packed[y, x, low:low + 3], self.values[name].view(np.uint32)[old])

    def test_inverse_direction_not_substituted(self):
        packed = ps.pack_vectors(self.values, self.permutation)
        inverse = self.permutation["old_to_new"]
        # Input may repeat element-type constants, so compare the complete array.
        wrong = self.values["chi"].view(np.uint32)[inverse]
        self.assertFalse(np.array_equal(packed[:, :, :3].reshape(3000), wrong))

    def test_negative_B_rejected(self):
        values, p = self.copies()
        values["B"][0] = -1.0
        with self.assertRaisesRegex(ValueError, "Positive"):
            ps.pack_vectors(values, p)

    def test_zero_B_rejected(self):
        values, p = self.copies()
        values["B"][0] = 0.0
        with self.assertRaisesRegex(ValueError, "Positive"):
            ps.pack_vectors(values, p)

    def test_mismatched_w_rejected(self):
        values, p = self.copies()
        values["w"].view(np.uint32)[0] += 1
        with self.assertRaisesRegex(ValueError, "w equals B"):
            ps.pack_vectors(values, p)

    def test_subnormal_and_nonfinite_rejected(self):
        for bits in [1, 0x80000001, 0x7f800000, 0x7fc00000]:
            values, p = self.copies()
            values["chi"].view(np.uint32)[0] = bits
            with self.assertRaisesRegex(ValueError, "normal-or-zero"):
                ps.pack_vectors(values, p)

    def test_zero_and_negative_zero_allowed_for_chi(self):
        values, p = self.copies()
        values["chi"].view(np.uint32)[0:2] = [0, 0x80000000]
        packed = ps.pack_vectors(values, p)
        restored = packed[:, :, :3].reshape(3000)[p["old_to_new"]]
        np.testing.assert_array_equal(restored[:2], [0, 0x80000000])

    def test_wrong_shape_or_dtype_rejected(self):
        for wrong in [self.values["chi"][:2], self.values["chi"].astype(np.float64)]:
            values, p = self.copies()
            values["chi"] = wrong
            with self.assertRaisesRegex(ValueError, "shape/type"):
                ps.pack_vectors(values, p)

    def test_extra_source_or_permutation_inventory_rejected(self):
        values, p = self.copies()
        values["expected_output"] = values["chi"]
        with self.assertRaisesRegex(ValueError, "source inventory"):
            ps.pack_vectors(values, p)
        values, p = self.copies()
        p["reference"] = p["new_to_old"]
        with self.assertRaisesRegex(ValueError, "permutation inventory"):
            ps.pack_vectors(values, p)

    def test_nonbijection_or_wrong_inverse_rejected(self):
        values, p = self.copies()
        p["new_to_old"][0] = p["new_to_old"][1]
        with self.assertRaisesRegex(ValueError, "bijection"):
            ps.pack_vectors(values, p)
        values, p = self.copies()
        p["old_to_new"][[0, 1]] = p["old_to_new"][[1, 0]]
        with self.assertRaisesRegex(ValueError, "inverse consistency"):
            ps.pack_vectors(values, p)

    def test_layout_only_adds_seven_exports(self):
        old = (ps.BASE / "source/layout.csl").read_bytes()
        new = ps.transform_layout(old).decode("utf-8")
        for name, spec in ps.ABI.items():
            self.assertEqual(new.count(f'@export_name("{name}", [*]{spec["type"]}, true);'), 1)
        insertion = "\n    // Resident pilot fixed evidence ABI; see separate candidate manifest.\n"
        insertion += "\n".join(f'    @export_name("{name}", [*]{s["type"]}, true);' for name, s in ps.ABI.items())
        self.assertEqual(new.replace(insertion, "", 1).encode("utf-8"), old)
        with self.assertRaisesRegex(ValueError, "Pinned"):
            ps.transform_layout(old + b"\n")

    def test_final_abi_sizes(self):
        self.assertEqual({k: v["words_per_pe"] for k, v in ps.ABI.items()}, {
            "pilot_input_bits": 6, "pilot_status": 16, "pilot_vectors": 12,
            "pilot_sums": 24, "pilot_scalars": 46, "pilot_h_trace": 210, "pilot_time": 171})

    def test_literal_abi_backing_and_exports(self):
        ps.validate_fragment_abi(FAKE_ABI_FRAGMENT)
        for changed in [
            FAKE_ABI_FRAGMENT.replace(b"@zeros([210]u32)", b"@zeros([209]u32)"),
            FAKE_ABI_FRAGMENT.replace(b"&pilot_time;", b"&pilot_status;"),
            FAKE_ABI_FRAGMENT.replace(b'"pilot_sums");', b'"wrong_name");'),
        ]:
            with self.assertRaisesRegex(ValueError, "ABI"):
                ps.validate_fragment_abi(changed)

    def test_bad_fragment_leaves_no_fresh_output(self):
        with tempfile.TemporaryDirectory(prefix="resident-source-test-") as d:
            root = Path(d)
            fragment = root / "invalid.csl"
            fragment.write_bytes(b"")
            output = root / "output"
            with self.assertRaises(ValueError):
                ps.prepare(fragment, output)
            self.assertFalse(output.exists())

    def test_full_source_generation_preserves_all_matrix_bits(self):
        baseline, _ = ps.validated_baseline(ps.BASE / "source", ps.BASE / "initializer-manifest.json")
        with tempfile.TemporaryDirectory(prefix="resident-source-test-") as d:
            root = Path(d)
            fragment = root / "test-only-never-compile.csl"
            fragment.write_bytes(FAKE_ABI_FRAGMENT)
            output = root / "output"
            result = ps.prepare(fragment, output)
            self.assertEqual(result["source_checks"]["matrix_initializers_preserved"], 1000)
            for name, raw in baseline.items():
                if name not in {"kernel.csl", "layout.csl", "source-manifest.json"}:
                    self.assertEqual((output / "source" / name).read_bytes(), raw, name)
                self.assertEqual((ps.BASE / "source" / name).read_bytes(), raw, name)
            self.assertEqual((output / "provenance/baseline-source-manifest.json").read_bytes(),
                             baseline["source-manifest.json"])
            with np.load(output / "input/arrays.npz", allow_pickle=False) as archive:
                self.assertEqual(archive.files, ["pilot_input_bits"])
                np.testing.assert_array_equal(archive["pilot_input_bits"], ps.pack_vectors(self.values, self.permutation))
            self.assertEqual(result["H_products"], 0)
            self.assertEqual(result["compiler_invocations"], 0)
            with self.assertRaisesRegex(ValueError, "Fresh output"):
                ps.prepare(fragment, output)


if __name__ == "__main__":
    unittest.main(verbosity=2)
