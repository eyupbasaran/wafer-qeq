"""Offline packing tests. No SDK, chemistry loader, SpMV, or solve is invoked."""

from __future__ import annotations

import hashlib
import json
from pathlib import Path
import unittest

import numpy as np

from packing import (
    Layout, ONE_ROW, THREE_ROWS, flatten_sdk_col_major, local_buffer,
    pack_ell_inputs, pack_pe_times, pack_rows, pack_trace,
    unflatten_sdk_col_major, unpack_ell_inputs, unpack_pe_times,
    unpack_rows, unpack_trace, validate_identity_ownership,
)


PACKAGE = Path(__file__).resolve().parents[1] / "package-v1"
DATA = "repo/data/generated/lammps-reaxff-cho105-exact-v1/"
PREPROCESS = "repo/experiments/006_cho105_sparse_wse/preprocess.py"
REFERENCE = "repo/experiments/006_cho105_sparse_wse/m1_reference.py"
PINS = {
    "package_manifest.json": "24a8868c8548d1b1c855fc9884ffeff6e45ea4db399503e6a4214385bc793155",
    PREPROCESS: "88c9d4178134f383194f70e7e80e939ba6d100bed5ae808507924f45eb6431f0",
    REFERENCE: "52cec33835a1c6c6b7ebe6104579e2e7be3506b684a8f0926ab1205bba2181dc",
    DATA + "manifest.json": "2e39c85718e8e5ce04aca92c3b80147a6d16f76b3bf7956e844ec5b93605d42b",
    DATA + "arrays.npz": "1303dd841cb78e24ce14300e4df5a538e0df7814da482f3f78cc1ebfe507ef83",
    DATA + "source-evidence.npz": "9f11bf576310804b3456802f37249a2e504bcb299e47447d96686a48f0d6df74",
}


def load_frozen_inputs() -> tuple[dict, np.ndarray]:
    """Reproduce only frozen input assembly and FP32 conversion, not its oracles."""
    for relative, expected in PINS.items():
        observed = hashlib.sha256((PACKAGE / relative).read_bytes()).hexdigest()
        if observed != expected:
            raise ValueError(f"frozen source hash mismatch: {relative}")
    manifest = json.loads((PACKAGE / "package_manifest.json").read_text(encoding="utf-8"))
    inventory = {item["path"]: item for item in manifest["files"]}
    for relative, expected in PINS.items():
        if relative != "package_manifest.json":
            if inventory[relative]["sha256"] != expected:
                raise ValueError(f"package inventory hash mismatch: {relative}")
            if inventory[relative]["bytes"] != (PACKAGE / relative).stat().st_size:
                raise ValueError(f"package inventory size mismatch: {relative}")
    metadata = json.loads((PACKAGE / DATA / "manifest.json").read_text(encoding="utf-8"))
    if metadata["payload_sha256"] != PINS[DATA + "arrays.npz"]:
        raise ValueError("dataset payload hash mismatch")
    if metadata["atom_count"] != 105 or metadata["frame_count"] != 16:
        raise ValueError("unexpected dataset dimensions")

    with np.load(PACKAGE / DATA / "arrays.npz", allow_pickle=False) as data:
        hessian = data["hessian"][0].copy()
        atom_ids = data["atom_ids"].copy()
    with np.load(PACKAGE / DATA / "source-evidence.npz", allow_pickle=False) as data:
        needed = ("edge_offsets", "edge_tag_i", "edge_tag_j", "edge_value", "source_eta",
                  "source_s_start", "wafer_t_start", "source_b_s", "source_b_t", "atom_ids")
        source = {key: data[key].copy() for key in needed}
    if not np.array_equal(atom_ids, np.arange(1, 106)) or not np.array_equal(atom_ids, source["atom_ids"]):
        raise ValueError("unexpected atom identity/order")

    # Matches source input assembly: union columns, sorted slots, frame-0
    # source edge sums, doubled self-edge terms. No prepare_frame() call.
    neighbors = [set() for _ in range(105)]
    for a, b in zip(source["edge_tag_i"], source["edge_tag_j"]):
        i, j = int(a) - 1, int(b) - 1
        if i != j:
            neighbors[i].add(j)
            neighbors[j].add(i)
    frame_values, self_diagonal = {}, {}
    for edge in range(int(source["edge_offsets"][0]), int(source["edge_offsets"][1])):
        i, j = int(source["edge_tag_i"][edge]), int(source["edge_tag_j"][edge])
        value = float(source["edge_value"][edge])
        if i == j:
            self_diagonal[i] = self_diagonal.get(i, 0.0) + 2.0 * value
        else:
            frame_values[(i, j)] = frame_values.get((i, j), 0.0) + value
    diag = np.zeros(105, dtype=np.float32)
    lengths = np.zeros(105, dtype=np.uint32)
    columns = np.zeros((105, 66), dtype=np.uint32)
    values = np.zeros((105, 66), dtype=np.float32)
    for i in range(105):
        diag[i] = np.float32(source["source_eta"][0, i] + self_diagonal.get(i + 1, 0.0))
        ordered = sorted(neighbors[i])
        lengths[i] = len(ordered)
        columns[i, :len(ordered)] = ordered
        for slot, j in enumerate(ordered):
            values[i, slot] = np.float32(frame_values.get(tuple(sorted((i + 1, j + 1))), 0.0))
    rhs = np.column_stack((source["source_b_s"][0], -source["source_b_t"][0])).astype(np.float32)
    initial = np.column_stack((source["source_s_start"][0], source["wafer_t_start"][0])).astype(np.float32)
    return {"diag": diag, "row_length": lengths, "columns": columns,
            "values": values, "rhs": rhs, "initial_x": initial}, hessian


class PackingTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.inputs, cls.hessian = load_frozen_inputs()

    def assertBitsEqual(self, actual, expected):
        self.assertEqual(actual.shape, expected.shape)
        self.assertEqual(actual.dtype, expected.dtype)
        self.assertEqual(actual.tobytes(order="C"), expected.tobytes(order="C"))

    def test_frozen_input_structure_and_signed_zero(self):
        inputs = self.inputs
        self.assertEqual(int(inputs["row_length"].sum()), 4148)
        self.assertEqual(int(inputs["row_length"].max()), 66)
        reconstructed = np.zeros((105, 105), dtype=np.float32)
        np.fill_diagonal(reconstructed, inputs["diag"])
        active_zeros = 0
        for i in range(105):
            end = int(inputs["row_length"][i])
            reconstructed[i, inputs["columns"][i, :end]] = inputs["values"][i, :end]
            active_zeros += int(np.count_nonzero(inputs["values"][i, :end] == 0))
        self.assertBitsEqual(reconstructed, self.hessian.astype(np.float32))
        self.assertEqual(active_zeros, 14)
        self.assertTrue(np.all(inputs["initial_x"] == 0))
        self.assertTrue(np.any(inputs["initial_x"].view(np.uint32) == 0x80000000))

    def test_all_frozen_fields_roundtrip_both_layouts(self):
        for layout in (ONE_ROW, THREE_ROWS):
            with self.subTest(layout=layout):
                packed = pack_ell_inputs(self.inputs, layout)
                restored = unpack_ell_inputs(packed, layout)
                for name, original in self.inputs.items():
                    self.assertBitsEqual(restored[name], original)
                    self.assertEqual(packed[name].shape[:3], layout.ownership_shape)
                    self.assertFalse(np.shares_memory(original, packed[name]))
                    buffer = local_buffer(packed[name], layout)
                    wire = flatten_sdk_col_major(buffer, layout)
                    recovered = unflatten_sdk_col_major(wire, layout, buffer.shape[2])
                    self.assertBitsEqual(recovered, buffer)
                    self.assertBitsEqual(unpack_rows(recovered.reshape(packed[name].shape), layout), original)

    def test_input_fixture_matches_qualified_capture_inputs(self):
        analysis_path = Path(__file__).resolve().parents[1] / "zero_fill_v1/analysis-v1/analysis.json"
        self.assertEqual(hashlib.sha256(analysis_path.read_bytes()).hexdigest(),
                         "d86067983d1184de70256a0eaf589ead89be8327590080b9922a2853caeaa7f4")
        analysis = json.loads(analysis_path.read_text(encoding="utf-8"))
        self.assertEqual(analysis["status"], "validated")
        expected = analysis["provenance"]["inputs"]
        for name, values in self.inputs.items():
            with self.subTest(field=name):
                self.assertEqual(hashlib.sha256(values.tobytes()).hexdigest(), expected[name + "_sha256"])

    def test_ownership_formula_and_invalid_ownership(self):
        layout = THREE_ROWS
        ids = layout.row_ids()
        validate_identity_ownership(ids, layout)
        for y in range(layout.height):
            for x in range(layout.width):
                for l in range(layout.rows_per_pe):
                    self.assertEqual(ids[y, x, l], 3 * (7 * y + x) + l)
        duplicate = ids.copy()
        duplicate[0, 0, 1] = 0
        out_of_range = ids.copy()
        out_of_range[0, 0, 0] = 105
        reordered = ids.copy()
        reordered[0, 0, :2] = reordered[0, 0, :2][::-1]
        for bad in (duplicate, out_of_range, reordered, ids.reshape(35, 3), ids.astype(float)):
            with self.subTest(shape=bad.shape, dtype=bad.dtype):
                with self.assertRaises(ValueError):
                    validate_identity_ownership(bad, layout)
                with self.assertRaises(ValueError):
                    pack_rows(self.inputs["diag"], layout, row_ids=bad)

    def test_layout_rejects_nondivisible_or_invalid_dimensions(self):
        for kwargs in ({"rows_per_pe": 2}, {"width": 8}, {"height": 0},
                       {"nrows": 0}, {"rows_per_pe": True}, {"width": 7.0}):
            with self.subTest(kwargs=kwargs), self.assertRaises(ValueError):
                Layout(**kwargs)

    def test_row_roundtrip_keeps_float_bits_and_noncontiguous_input(self):
        bits = np.arange(210, dtype=np.uint32).reshape(105, 2)
        bits[:3] = [[0, 0x80000000], [0x7fc00001, 0x7fc12345], [0x7f800000, 0xff800000]]
        values = bits.view(np.float32)[:, ::-1]
        self.assertFalse(values.flags.c_contiguous)
        for layout in (ONE_ROW, THREE_ROWS):
            self.assertBitsEqual(unpack_rows(pack_rows(values, layout), layout), values)

    def test_trace_event_localrow_rhs_order_and_roundtrip(self):
        trace = np.arange(105 * 128 * 2, dtype=np.uint32).reshape(105, 128, 2)
        for layout in (ONE_ROW, THREE_ROWS):
            packed = pack_trace(trace, layout)
            buffer = local_buffer(packed, layout)
            for pe in range(layout.npe):
                y, x = divmod(pe, layout.width)
                for event in (0, 1, 41, 127):
                    for l in range(layout.rows_per_pe):
                        for rhs in range(2):
                            offset = (event * layout.rows_per_pe + l) * 2 + rhs
                            row = pe * layout.rows_per_pe + l
                            self.assertEqual(buffer[y, x, offset], trace[row, event, rhs])
            self.assertBitsEqual(unpack_trace(packed, layout), trace)
            wire = flatten_sdk_col_major(buffer, layout)
            recovered = unflatten_sdk_col_major(wire, layout, buffer.shape[2]).reshape(packed.shape)
            self.assertBitsEqual(unpack_trace(recovered, layout), trace)

    def test_pe_times_remain_pe_records(self):
        layout = THREE_ROWS
        times = np.arange(35 * 128 * 6, dtype=np.uint16).reshape(35, 128, 6)
        packed = pack_pe_times(times, layout)
        self.assertEqual(packed.shape, (5, 7, 128, 6))
        self.assertEqual(packed.nbytes, times.nbytes)
        self.assertBitsEqual(unpack_pe_times(packed, layout), times)
        with self.assertRaises(ValueError):
            pack_pe_times(np.repeat(times, 3, axis=0), layout)

    def test_sdk_wire_order_has_independent_expected_sequence(self):
        for layout in (ONE_ROW, THREE_ROWS):
            buffer = np.arange(layout.npe * 6, dtype=np.uint32).reshape(layout.height, layout.width, 6)
            expected = np.array([buffer[y, x, lane] for lane in range(6)
                                 for x in range(layout.width) for y in range(layout.height)], dtype=np.uint32)
            self.assertBitsEqual(flatten_sdk_col_major(buffer, layout), expected)
        source = (PACKAGE / PREPROCESS).read_text(encoding="utf-8")
        self.assertIn('np.ascontiguousarray(array.reshape(-1, order="F"))', source)
        self.assertIn('reshape((height, width, local_length), order="F")', source)

    def test_invalid_row_trace_time_and_wire_shapes(self):
        layout = THREE_ROWS
        calls = (
            lambda: pack_rows(np.zeros((104, 2)), layout),
            lambda: pack_rows(np.zeros((105, 0)), layout),
            lambda: pack_rows(np.array([object()] * 105), layout),
            lambda: unpack_rows(np.zeros((5, 7, 2)), layout),
            lambda: pack_trace(np.zeros((105, 128, 1)), layout),
            lambda: unpack_trace(np.zeros((5, 7, 3, 128, 2)), layout),
            lambda: pack_pe_times(np.zeros((35, 128, 6), dtype=np.uint32), layout),
            lambda: unpack_pe_times(np.zeros((5, 7, 3, 128, 6), dtype=np.uint16), layout),
            lambda: flatten_sdk_col_major(np.zeros((5, 7, 3, 2)), layout),
            lambda: unflatten_sdk_col_major(np.zeros(211), layout, 6),
            lambda: unflatten_sdk_col_major(np.zeros((35, 6)), layout, 6),
        )
        for index, call in enumerate(calls):
            with self.subTest(index=index), self.assertRaises(ValueError):
                call()

    def test_invalid_ell_shape_dtype_range_and_fields(self):
        mutations = (
            ("diag", np.zeros((105, 1), dtype=np.float32)),
            ("diag", np.zeros(105, dtype=np.float64)),
            ("rhs", np.zeros((105, 3), dtype=np.float32)),
            ("values", np.zeros((105, 65), dtype=np.float32)),
            ("row_length", np.full(105, 67, dtype=np.uint32)),
            ("columns", np.full((105, 66), 105, dtype=np.uint32)),
        )
        for name, value in mutations:
            bad = dict(self.inputs)
            bad[name] = value
            with self.subTest(name=name, shape=value.shape), self.assertRaises(ValueError):
                pack_ell_inputs(bad, THREE_ROWS)
        with self.assertRaises(ValueError):
            pack_ell_inputs({k: v for k, v in self.inputs.items() if k != "rhs"}, THREE_ROWS)
        with self.assertRaises(ValueError):
            unpack_ell_inputs({}, THREE_ROWS)


if __name__ == "__main__":
    unittest.main(verbosity=2)
