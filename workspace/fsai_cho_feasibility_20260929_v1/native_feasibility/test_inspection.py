"""Synthetic sparse-index tests only; no actual CHO factor/source/solver read."""
import importlib.util
from pathlib import Path
import unittest

import numpy as np

HERE = Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location("e2_factor_inspection", HERE / "inspect_saved_factor.py")
m = importlib.util.module_from_spec(spec)
spec.loader.exec_module(m)


def synthetic_saved_arrays(extra_value=None):
    # Synthetic literal structure, NOT an FSAI builder or a numerical action.
    columns, values, ptr = [], [], [0]
    for row in range(105):
        if row == 3 and extra_value is not None:
            columns.append(0)
            values.append(extra_value)
        columns.append(row)
        values.append(1.0)
        ptr.append(len(columns))
    return (np.asarray(values, dtype=np.float32), np.asarray(columns, dtype=np.int32),
            np.asarray(ptr, dtype=np.int32))


class SyntheticIndexTests(unittest.TestCase):
    def test_identity_no_remote_need(self):
        rows = m.check_csr(*synthetic_saved_arrays(), lower=True)
        result = m.demand(rows)
        self.assertEqual(result["distinct_remote_input_words"], 0)
        self.assertEqual(result["serial_proposal_phases"], 0)

    def test_one_edge_and_exact_transpose_bits(self):
        arrays = synthetic_saved_arrays(np.float32(-0.125))
        rows = m.check_csr(*arrays, lower=True)
        trans = m.transpose_saved(*arrays)
        trows = m.check_csr(*trans, lower=False)
        g, gt = m.demand(rows), m.demand(trows)
        self.assertEqual([(x["source"], x["destination"]) for x in g["directed_pair_serial_proposal"]], [(0, 1)])
        self.assertEqual([(x["source"], x["destination"]) for x in gt["directed_pair_serial_proposal"]], [(1, 0)])
        self.assertEqual(g["minimal_data_payload_bytes"], 4)
        self.assertEqual(g["full_owner_chunk_plus_one_tag_bytes"], 16)
        self.assertEqual(sorted(arrays[0].view(np.uint32)), sorted(trans[0].view(np.uint32)))

    def test_stored_zero_not_silently_pruned(self):
        arrays = synthetic_saved_arrays(np.float32(-0.0))
        rows = m.check_csr(*arrays, lower=True)
        self.assertEqual(m.demand(rows)["distinct_remote_input_words"], 1)
        self.assertEqual(int(m.transpose_saved(*arrays)[0].view(np.uint32)[1]), 0x80000000)

    def test_invalid_coefficient_rejected(self):
        arrays = synthetic_saved_arrays()
        arrays[0][0] = np.nan
        with self.assertRaisesRegex(ValueError, "Finite"):
            m.check_csr(*arrays, lower=True)

    def test_missing_diagonal_rejected(self):
        arrays = synthetic_saved_arrays()
        arrays[1][3] = 1
        with self.assertRaisesRegex(ValueError, "diagonal"):
            m.check_csr(*arrays, lower=True)

    def test_bad_offsets_rejected(self):
        arrays = synthetic_saved_arrays()
        arrays[2][10] = 2
        with self.assertRaisesRegex(ValueError, "Monotonic"):
            m.check_csr(*arrays, lower=True)

    def test_wrong_shape_rejected(self):
        a, i, p = synthetic_saved_arrays()
        with self.assertRaisesRegex(ValueError, "CHO105"):
            m.check_csr(a, i, p[:-1], lower=True)


if __name__ == "__main__":
    unittest.main()
