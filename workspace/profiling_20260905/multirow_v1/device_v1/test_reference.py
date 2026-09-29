"""Offline reference tests; synthetic captures are not device evidence."""
from pathlib import Path
import unittest

import numpy as np

import reference as ref


def probe_fixture(frozen, layout):
    result = {("x" if key == "initial_x" else key): value.copy() for key, value in frozen.inputs.items()}
    result["p"] = ref.probe_vectors()
    result["gathered_p"] = ref.gather_expected(result["p"], layout)
    result["ap"] = ref.ordered_spmv(frozen.inputs, result["p"])
    result["probe_dot"] = np.broadcast_to(ref.dot(result["p"], result["ap"], layout), (layout.npe, 2)).copy()
    result["row_ids"] = np.arange(105, dtype=np.uint32)
    result["status_words"] = np.column_stack((np.full(layout.npe, 2, np.uint32),
        np.arange(layout.npe, dtype=np.uint32),
        frozen.inputs["row_length"].reshape(layout.npe, layout.rows_per_pe).sum(axis=1, dtype=np.uint32),
        np.full(layout.npe, 100, np.uint32)))
    return result


class ReferenceTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.frozen = ref.load_frozen_inputs()

    def test_qualified_inputs_and_source_negative_zero(self):
        self.assertEqual(self.frozen.input_hashes, ref.INPUT_HASHES)
        self.assertTrue(np.any(self.frozen.inputs["initial_x"].view(np.uint32) == 0x80000000))
        for layout in (ref.ONE_ROW, ref.THREE_ROWS):
            ref.validate_input_echo(self.frozen.inputs, self.frozen, layout)

    def test_local_fold_order_and_r1_negative_zero_passthrough(self):
        values = np.tile(np.asarray([2**25, -(2**25), 1], np.float32), 35)
        np.testing.assert_array_equal(ref.local_row_sum(values, ref.THREE_ROWS), np.ones(35, np.float32))
        zeros = np.full(105, -0.0, np.float32)
        self.assertEqual(ref.local_row_sum(zeros, ref.ONE_ROW).tobytes(), zeros.tobytes())

    def test_mesh_rightmost_seed_order(self):
        for layout in (ref.ONE_ROW, ref.THREE_ROWS):
            values = np.zeros((layout.height, layout.width), np.float32)
            values[0, -1], values[0, 0], values[0, 1] = 2**25, -(2**25), 1
            self.assertEqual(float(ref.mesh_sum(values.ravel(), layout)), 1.0)

    def test_mesh_bottom_seed_order(self):
        for layout in (ref.ONE_ROW, ref.THREE_ROWS):
            values = np.zeros((layout.height, layout.width), np.float32)
            values[-1, -1], values[0, -1], values[1, -1] = 2**25, -(2**25), 1
            self.assertEqual(float(ref.mesh_sum(values.ravel(), layout)), 1.0)

    def test_r1_mesh_matches_original_reference_bitwise(self):
        random = np.random.default_rng(73).normal(size=105).astype(np.float32)
        self.assertEqual(ref.row_sum(random, ref.ONE_ROW).tobytes(), self.frozen.m1._mesh_sum(random).tobytes())
        self.assertEqual(ref.dot(random, random, ref.ONE_ROW).tobytes(), self.frozen.m1._mesh_dot(random, random).tobytes())

    def test_planar_gather_and_explicit_add_zero_sign(self):
        tags = ref.probe_vectors()
        for layout in (ref.ONE_ROW, ref.THREE_ROWS):
            gathered = ref.gather_expected(tags, layout)
            self.assertEqual(gathered.shape, (layout.npe, 210))
            self.assertEqual(gathered[0, :105].tobytes(), tags[:, 0].copy().tobytes())
            self.assertEqual(gathered[0, 105:].tobytes(), tags[:, 1].copy().tobytes())
            negative = np.full((105, 2), -0.0, np.float32)
            observed = ref.gather_expected(negative, layout)
            self.assertTrue(np.all(observed.view(np.uint32) == 0))
            self.assertTrue(np.all(negative.view(np.uint32) == 0x80000000))

    def test_ordered_spmv_equals_frozen_implementation(self):
        vectors = ref.probe_vectors()
        actual = ref.ordered_spmv(self.frozen.inputs, vectors)
        expected = self.frozen.m1._spmv(self.frozen.prepared, vectors)
        self.assertEqual(actual.tobytes(), expected.tobytes())
        np.testing.assert_allclose(actual, ref.spmv_fp64(self.frozen.inputs, vectors), rtol=5e-5, atol=2e-5)

    def test_valid_synthetic_probes(self):
        for layout in (ref.ONE_ROW, ref.THREE_ROWS):
            result = ref.validate_probe(probe_fixture(self.frozen, layout), self.frozen, layout)
            self.assertEqual(result["status"], "validated")
            self.assertEqual(result["physical_pes"], layout.npe)

    def test_probe_rejects_field_corruption(self):
        for field in ("x", "columns", "p", "gathered_p", "ap", "probe_dot", "row_ids", "status_words"):
            with self.subTest(field=field):
                capture = probe_fixture(self.frozen, ref.THREE_ROWS)
                capture[field].flat[0] += 100
                with self.assertRaises((ValueError, AssertionError)):
                    ref.validate_probe(capture, self.frozen, ref.THREE_ROWS)

    def test_rejects_dtype_and_nonfinite_running_sum(self):
        with self.assertRaises(ValueError):
            ref.mesh_sum(np.zeros(35, np.float64), ref.THREE_ROWS)
        overflow = np.full(105, np.finfo(np.float32).max, np.float32)
        with np.errstate(over="ignore"), self.assertRaises(ValueError):
            ref.local_row_sum(overflow, ref.THREE_ROWS)

    def test_dynamic_host_stopping_and_frozen_r1_capture(self):
        one = ref.solve_reference(self.frozen, ref.ONE_ROW)
        three = ref.solve_reference(self.frozen, ref.THREE_ROWS)
        self.assertEqual(one["result"].stats.tolist(), [43, 41, 43, 0, 0, 0, 6, 7])
        self.assertEqual(three["result"].stats.tolist(), [44, 41, 44, 0, 0, 0, 6, 7])
        path = Path(__file__).resolve().parents[2] / "zero_fill_v1/evidence-complete-v1/captures/2-allbuffers/raw.npz"
        self.assertEqual(ref.sha(path), "59e3069c4040cb370ab539f509c420dc9e4f46c1fb2f66b3f0a7dd822d0acc06")
        with np.load(path, allow_pickle=False) as archive:
            capture = {key: archive[key].copy() for key in archive.files}
        capture["row_ids"] = np.arange(105, dtype=np.uint32)
        result = ref.validate_full(capture, self.frozen, ref.ONE_ROW, input_echo=self.frozen.inputs, oracle=one)
        self.assertEqual(result["status"], "validated")

    def test_r3_host_fails_unchanged_chemistry_and_rejects_fake_pe_metadata(self):
        layout = ref.THREE_ROWS
        oracle = ref.solve_reference(self.frozen, layout)
        out = oracle["result"]
        count = out.synchronized_iterations
        capture = probe_fixture(self.frozen, layout)
        capture["x"], capture["q"] = out.auxiliary.copy(), out.charges.copy()
        capture.update({key: value.copy() for key, value in oracle["final_state"].items()})
        capture["p"] = oracle["p_trace"][:, -1].copy()
        capture["fresh_residual"] = np.subtract(self.frozen.inputs["rhs"], capture["ap"], dtype=np.float32)
        capture["stats"] = np.tile(out.stats, (layout.npe, 1))
        capture["metrics"] = np.tile(out.metrics, (layout.npe, 1))
        capture["diagnostics"] = np.zeros((layout.npe, 12), np.float32)
        capture["path_audit"] = np.tile(np.asarray([0, count, count, 0, 0], np.uint32), (layout.npe, 1))
        capture["active_trace"] = np.zeros((layout.npe, 128), np.uint32)
        for rhs, bit in enumerate((1, 2)):
            capture["active_trace"][:, :int(out.stats[1 + rhs])] |= np.uint32(bit)
        for key in ("p_trace", "ap_trace"):
            capture[key] = np.zeros((105, 128, 2), np.float32)
            capture[key][:, :count] = oracle[key]
        capture["status_words"][:, 0] = 2
        capture["status_words"][:, 3] = 15
        # This is a real host prediction and a required failing scientific gate.
        # Passing the linear tolerance does not permit relaxing the KKT limit.
        with self.assertRaisesRegex(self.frozen.m1.M1ReferenceError, "scaled KKT backward error"):
            ref.validate_full(capture, self.frozen, layout, input_echo=self.frozen.inputs, oracle=oracle)
        capture["active_trace"] = np.zeros((105, 128), np.uint32)
        with self.assertRaises(ValueError):
            ref.validate_full(capture, self.frozen, layout, input_echo=self.frozen.inputs, oracle=oracle)


if __name__ == "__main__":
    unittest.main()
