"""Offline numerical contract tests. Synthetic captures are not device evidence."""
from pathlib import Path
import sys
import unittest

import numpy as np

import reference_solve as ref


def full_fixture(frozen, layout, oracle):
    out = oracle["result"]
    count = out.synchronized_iterations
    capture = {key: value.copy() for key, value in oracle["final_state"].items()}
    capture.update(x=out.auxiliary.copy(), q=out.charges.copy(),
        p=oracle["p_trace"][:, -1].copy(), row_ids=np.arange(105, dtype=np.uint32),
        gathered_p=ref._base.gather_expected(out.auxiliary, layout),
        status_words=ref._status_expected(frozen, layout, 2),
        stats=ref._physical(out.stats, layout), metrics=ref._physical(out.metrics, layout),
        diagnostics=ref._physical(oracle["expected_diagnostics"], layout),
        path_audit=ref._physical(np.asarray([0, count, count, 0, 0], np.uint32), layout),
        active_trace=np.zeros((layout.npe, 128), np.uint32),
        p_trace=np.zeros((105, 128, 2), np.float32),
        ap_trace=np.zeros((105, 128, 2), np.float32))
    capture["fresh_residual"] = np.subtract(frozen.inputs["rhs"], capture["ap"], dtype=np.float32)
    for rhs, bit in enumerate((1, 2)):
        capture["active_trace"][:, :int(out.stats[1 + rhs])] |= np.uint32(bit)
    for key in ("p_trace", "ap_trace"):
        capture[key][:, :count] = oracle[key]
    return capture


class ReferenceSolveTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.frozen = ref.load_frozen_inputs()
        cls.one = {layout.rows_per_pe: ref.one_update_reference(cls.frozen, layout)
                   for layout in (ref.ONE_ROW, ref.THREE_ROWS)}
        cls.full = {layout.rows_per_pe: ref.solve_reference(cls.frozen, layout)
                    for layout in (ref.ONE_ROW, ref.THREE_ROWS)}

    def test_frozen_source_identity_and_private_setting(self):
        self.assertEqual(ref.sha(ref.BASE_PATH), ref.BASE_SHA256)
        self.assertEqual(ref._base.RTOL, 5e-6)
        self.assertIn("RTOL, ATOL, MAX_ITERATIONS, REPLACE_INTERVAL = 1.0e-5", ref.BASE_PATH.read_text())
        self.assertEqual(self.frozen.input_hashes, ref.INPUT_HASHES)

    def test_one_step_intrinsic_settings_and_physical_metadata(self):
        for layout in (ref.ONE_ROW, ref.THREE_ROWS):
            oracle = self.one[layout.rows_per_pe]
            result = ref.validate_one_update(oracle["expected"], self.frozen, layout,
                                            input_echo=self.frozen.inputs, oracle=oracle)
            self.assertEqual(result["stats"], [1, 1, 1, 7, 7, 5, 0, 0])
            self.assertEqual(result["settings"]["rtol"], 0)
            self.assertFalse(result["convergence_claim"])
            self.assertFalse(result["chemistry_claim"])
            self.assertEqual(oracle["expected"]["metrics"].shape, (layout.npe, 16))

    def test_one_step_historical_device_scalar_anchors(self):
        self.assertEqual(ref.qualify_historical_r1_one_update(self.frozen, self.one[1])["status"], "validated")
        expected_hashes = {
            "x": "f3e7c5d16b870fe6b36aeb4fee83573a5fa1c3d900b473d59dc1c36358511010",
            "residual": "fbea3e103ea58f15e219d9f8e5dee73e9780c80fcd2d8522aabaaa10638fa788",
            "z": "28ba5c4c799079db2514ca4d12a7aecb33cf43f7c7911f44a16bee3184887929",
            "p": "8a3fcb6911ff3bd93119cee7a7c7db8188ef6645ac0f51cff65bdc48b3800c7b",
            "ap": "f37839228fe44dc2a8f11c92a84ee8c837b37e2f0d27c58e82d9b1a223e84b35",
            "gathered_p": "0945210978718898abb3809c8a66034d3635a43e0f34adb54c544fbed08f0f5f",
            "diagnostics": "bea52f87c3af2bb1f723a390909c36e19b07225e5307507cf3712f49cc5d071c",
            "metrics": "5116ebd418b2e31c64c43345ec74423f5d9d563cf44e109a0eb95d08e113eae2",
            "stats": "6ccaf62844028626f1960b040d8129904008bc8fa82b3095e2077cf994103385",
        }
        for key, expected in expected_hashes.items():
            self.assertEqual(ref.array_sha(self.one[1]["expected"][key]), expected, key)

    def test_one_step_rejects_every_output_corruption(self):
        oracle = self.one[3]
        for key in oracle["expected"]:
            with self.subTest(field=key):
                capture = {name: value.copy() for name, value in oracle["expected"].items()}
                capture[key].flat[0] += 1
                with self.assertRaises((ValueError, AssertionError)):
                    ref.validate_one_update(capture, self.frozen, ref.THREE_ROWS,
                                            input_echo=self.frozen.inputs, oracle=oracle)

    def test_one_step_rejects_unused_negative_zero_and_metadata_expansion(self):
        oracle = self.one[3]
        capture = {key: value.copy() for key, value in oracle["expected"].items()}
        capture["p_trace"][0, 127, 0] = np.float32(-0.0)
        with self.assertRaisesRegex(ValueError, "bitwise mismatch"):
            ref.validate_one_update(capture, self.frozen, ref.THREE_ROWS, input_echo=self.frozen.inputs, oracle=oracle)
        capture = dict(oracle["expected"])
        capture["metrics"] = np.tile(capture["metrics"], (3, 1))
        with self.assertRaises(ValueError):
            ref.validate_one_update(capture, self.frozen, ref.THREE_ROWS, input_echo=self.frozen.inputs, oracle=oracle)

    def test_full_common_settings_and_unchanged_chemistry(self):
        for layout in (ref.ONE_ROW, ref.THREE_ROWS):
            oracle = self.full[layout.rows_per_pe]
            self.assertEqual(oracle["result"].stats.tolist(), [46, 45, 46, 0, 0, 0, 6, 7])
            result = ref.validate_full(full_fixture(self.frozen, layout, oracle), self.frozen, layout,
                                       input_echo=self.frozen.inputs, oracle=oracle)
            self.assertEqual(result["status"], "validated")
            self.assertTrue(result["diagnostics_oracle_compared"])
            self.assertEqual(result["settings"], ref.FULL_SETTINGS)

    def test_full_rejects_wrong_settings_and_diagnostics(self):
        oracle = self.full[3]
        capture = full_fixture(self.frozen, ref.THREE_ROWS, oracle)
        wrong = {**oracle, "settings": {**oracle["settings"], "rtol": 1e-5}}
        with self.assertRaisesRegex(ValueError, "settings"):
            ref.validate_full(capture, self.frozen, ref.THREE_ROWS, input_echo=self.frozen.inputs, oracle=wrong)
        capture["diagnostics"][:, 0] += 1
        with self.assertRaisesRegex(ValueError, "diagnostics"):
            ref.validate_full(capture, self.frozen, ref.THREE_ROWS, input_echo=self.frozen.inputs, oracle=oracle)

    def test_full_rejects_gather_corruption_and_one_update_status(self):
        oracle = self.full[1]
        for key in ("gathered_p", "status_words", "path_audit", "active_trace", "q", "metrics"):
            with self.subTest(field=key):
                capture = full_fixture(self.frozen, ref.ONE_ROW, oracle)
                capture[key].flat[0] += 1
                with self.assertRaises((ValueError, AssertionError)):
                    ref.validate_full(capture, self.frozen, ref.ONE_ROW, input_echo=self.frozen.inputs, oracle=oracle)

    def test_full_diagnostic_snapshot_qualifies_against_frozen_r1_device(self):
        oracle = ref._solve_reference_at(self.frozen, ref.ONE_ROW, 1e-5)
        path = Path(__file__).resolve().parents[2] / "zero_fill_v1/evidence-complete-v1/captures/2-allbuffers/raw.npz"
        self.assertEqual(ref.sha(path), "59e3069c4040cb370ab539f509c420dc9e4f46c1fb2f66b3f0a7dd822d0acc06")
        with np.load(path, allow_pickle=False) as archive:
            diagnostics = archive["diagnostics"].copy()
            self.assertEqual(diagnostics.tobytes(), ref._physical(oracle["expected_diagnostics"], ref.ONE_ROW).tobytes())
            self.assertEqual(archive["x"].tobytes(), oracle["result"].auxiliary.tobytes())
            self.assertEqual(archive["p_trace"][:, :43].copy().tobytes(), oracle["p_trace"].tobytes())


if __name__ == "__main__":
    unittest.main()
