"""Independent tiny dense reference checks; no dense real-water matrix or solves."""
import contextlib
import io
import json
import math
from pathlib import Path
import tempfile
import unittest

import numpy as np
from scipy import sparse

import count_partitions as cp


def example():
    a = np.diag(np.arange(8.) + 10.)
    for i, j, value in ((0, 1, 1.), (0, 3, 2.), (0, 7, 3.), (1, 4, .5),
                        (2, 3, .8), (2, 6, 1.2), (3, 5, 1.3), (4, 7, .9), (5, 6, 2.)):
        a[i, j] = a[j, i] = value
    return a


def dense_reference(a, permutation, k):
    n = len(a)
    b = a[np.ix_(permutation, permutation)]
    owners = n // k
    halos, outgoing = [], [[] for _ in range(n)]
    records = []
    for owner in range(owners):
        owned = set(range(owner * k, (owner + 1) * k))
        local = remote = 0
        halo = set()
        row_lengths = []
        for i in sorted(owned):
            row_length = 0
            for j in range(n):
                if b[i, j] != 0:
                    row_length += 1
                    if j in owned:
                        local += 1
                    else:
                        remote += 1
                        halo.add(j)
            row_lengths.append(row_length)
        halo = sorted(halo)
        halos.append(halo)
        for slot, word in enumerate(halo, start=k):
            outgoing[word].append((owner, slot))
        records.append({"local_nnz": local, "remote_nnz": remote, "total_nnz": local + remote,
                        "halo_inputs": len(halo), "source_peers": len({word // k for word in halo}),
                        "row_nnz": row_lengths})
    for owner, record in enumerate(records):
        items = [entry for word in range(owner * k, (owner + 1) * k) for entry in outgoing[word]]
        record.update(outbound_deliveries=len(items), outbound_peers=len({item[0] for item in items}),
                      local_word_destination_counts=[len(outgoing[word]) for word in range(owner * k, (owner + 1) * k)])
    return records, halos, outgoing


def reference_strength(a, k):
    unused = set(range(len(a)))
    result = []
    while unused:
        chosen = [min(unused)]
        unused.remove(chosen[0])
        while len(chosen) < k:
            scores = {j: sum(abs(a[i, j]) / math.sqrt(a[i, i] * a[j, j]) for i in chosen) for j in unused}
            best = min(unused, key=lambda j: (-scores[j], j))
            chosen.append(best)
            unused.remove(best)
        result.extend(chosen)
    return np.asarray(result)


class PartitionTests(unittest.TestCase):
    def test_counts_against_dense_reference(self):
        a = example()
        for k in (1, 2, 4, 8):
            for p in (np.arange(8), np.arange(7, -1, -1), np.array([0, 2, 4, 6, 1, 3, 5, 7])):
                with self.subTest(k=k, p=p.tolist()):
                    actual, arrays = cp.count_partition(sparse.csr_matrix(a), p, k)
                    expected, halos, outgoing = dense_reference(a, p, k)
                    for owner, reference in enumerate(expected):
                        record = actual["per_owner"][owner]
                        for key, value in reference.items():
                            self.assertEqual(record[key], value, (owner, key))
                        begin, end = arrays["halo_offsets_by_owner"][owner:owner + 2]
                        np.testing.assert_array_equal(arrays["halo_columns_permuted"][begin:end], halos[owner])
                    for word, entries in enumerate(outgoing):
                        begin, end = arrays["send_offsets_by_word"][word:word + 2]
                        actual_entries = list(zip(arrays["send_destination_owner"][begin:end].tolist(),
                                                  arrays["send_destination_combined_slot"][begin:end].tolist()))
                        self.assertEqual(actual_entries, entries)
                    self.assertEqual(actual["global"]["total_halo_inputs"], actual["global"]["total_outbound_deliveries"])
                    self.assertEqual(actual["global"]["total_nnz"], int(np.count_nonzero(a)))

    def test_combined_maxima_are_actual_owner_sums(self):
        actual, _ = cp.count_partition(sparse.csr_matrix(example()), np.arange(8), 2)
        for record in actual["per_owner"]:
            nnz, h, d = record["total_nnz"], record["halo_inputs"], record["outbound_deliveries"]
            csr = 4 * nnz + ((2 * nnz + 3) // 4) * 4 + 12
            send = 2 * (((2 * d + 3) // 4) * 4) + 12
            self.assertEqual(record["csr_matrix_bytes"], csr)
            self.assertEqual(record["send_schedule_metadata_bytes"], send)
            self.assertEqual(record["triangular_factor_bytes"], 12)
            self.assertEqual(record["partial_matrix_halo_factor_bytes"], csr + 8 * h + 12)
            self.assertEqual(record["partial_with_proposed_send_metadata_bytes"], csr + 8 * h + 12 + send)
        for key in ("partial_matrix_halo_factor_bytes", "partial_with_proposed_send_metadata_bytes"):
            self.assertEqual(actual["global"]["max_" + key], max(row[key] for row in actual["per_owner"]))

    def test_delivery_is_scalar_not_two_rhs(self):
        a = np.array([[2., 1.], [1., 3.]])
        actual, _ = cp.count_partition(sparse.csr_matrix(a), np.arange(2), 1)
        for record in actual["per_owner"]:
            self.assertEqual(record["halo_inputs"], 1)
            self.assertEqual(record["outbound_deliveries"], 1)
            self.assertEqual(record["retained_two_rhs_halo_words"], 2)

    def test_unique_input_is_not_remote_nnz(self):
        a = np.eye(4)
        a[0, 2] = a[1, 2] = a[2, 0] = a[2, 1] = 1.
        record, _ = cp.count_partition(sparse.csr_matrix(a), np.arange(4), 2)
        self.assertEqual(record["per_owner"][0]["remote_nnz"], 2)
        self.assertEqual(record["per_owner"][0]["halo_inputs"], 1)

    def test_padding_contracts(self):
        a = sparse.csr_matrix(example())
        actual, _ = cp.count_partition(a, np.arange(8), 2)
        lengths = np.diff(a.indptr)
        for i, record in enumerate(actual["per_owner"]):
            self.assertEqual(record["ell_entries_global_pad"], 2 * int(max(lengths)))
            self.assertEqual(record["ell_entries_local_row_pad"], 2 * int(max(lengths[2 * i:2 * i + 2])))
            self.assertEqual(record["flat_owner_entries_global_pad"], int(max(lengths.reshape(-1, 2).sum(axis=1))))

    def test_strength_matches_independent_dense_algorithm(self):
        a = example()
        for k in (1, 2, 4, 8):
            np.testing.assert_array_equal(cp.strength_permutation(sparse.csr_matrix(a), k), reference_strength(a, k))

    def test_strength_ties_and_exact_coverage(self):
        a = sparse.eye(12, format="csr")
        for k in (3, 6, 12):
            p = cp.strength_permutation(a, k)
            np.testing.assert_array_equal(p, np.arange(12))
            np.testing.assert_array_equal(np.sort(p), np.arange(12))

    def test_morton_matches_scalar_bit_interleave(self):
        x = np.array([[0., 0., 0.], [.75, 0., 0.], [0., .75, 0.], [0., 0., .75],
                      [.125, .5, .875], [.125, .5, .875], [1.125, -.5, .875]])
        def key(position):
            q = [min(int(math.floor((v % 1.) * 8)), 7) for v in position]
            return sum(((q[axis] >> bit) & 1) << (3 * bit + axis) for bit in range(3) for axis in range(3))
        expected = sorted(range(len(x)), key=lambda i: (key(x[i]), i))
        np.testing.assert_array_equal(cp.morton_permutation(x, np.eye(3), np.zeros(3), bits=3), expected)

    def test_invalid_partitions(self):
        for p, k in ((np.array([0, 0, 2, 3]), 2), (np.array([-1, 1, 2, 3]), 2),
                     (np.array([0, 1, 2, 4]), 2), (np.arange(4.), 2),
                     (np.arange(4), 3), (np.arange(4), 0), (np.arange(3), 1)):
            with self.subTest(p=p, k=k), self.assertRaises(ValueError):
                cp.require_partition(p, 4, k)

    def test_negative_diagonal_strength_rejected(self):
        with self.assertRaises(ValueError):
            cp.strength_permutation(sparse.diags([1., -1.], format="csr"), 1)

    def test_explicit_zero_and_nonfinite_rejected(self):
        for values in ([1., 0.], [1., float("nan")]):
            matrix = sparse.csr_matrix((values, [0, 1], [0, 1, 2]), shape=(2, 2))
            with self.assertRaises(ValueError):
                cp.count_partition(matrix, np.arange(2), 1)

    def test_nonsquare_rejected(self):
        with self.assertRaises(ValueError):
            cp.count_partition(sparse.csr_matrix(np.ones((2, 3))), np.arange(2), 1)

    def test_duplicate_csr_entries_rejected(self):
        a = sparse.csr_matrix(([1., 2., 3.], [0, 0, 1], [0, 2, 3]), shape=(2, 2))
        with self.assertRaises(ValueError):
            cp.count_partition(a, np.arange(2), 1)

    def test_alignment(self):
        self.assertEqual([cp.align4(x) for x in range(9)], [0, 4, 4, 4, 4, 8, 8, 8, 8])
        for value in (-1, 2.5):
            with self.assertRaises(ValueError):
                cp.align4(value)

    def test_existing_output_and_failure_preservation(self):
        root = Path(tempfile.mkdtemp(prefix="count-tests-", dir=Path(__file__).resolve().parent))
        with self.assertRaises(FileExistsError):
            cp.main(["--source-dir", str(root / "missing"), "--output-dir", str(root)])
        with contextlib.redirect_stdout(io.StringIO()):
            status = cp.main(["--source-dir", str(root / "missing"), "--output-dir", str(root / "failure")])
        self.assertEqual(status, 2)
        record = json.loads((root / "failure" / "counts.json").read_text())
        self.assertEqual(record["status"], "FAIL")
        self.assertEqual(record["exception"]["type"], "FileNotFoundError")


if __name__ == "__main__":
    unittest.main(verbosity=2)
