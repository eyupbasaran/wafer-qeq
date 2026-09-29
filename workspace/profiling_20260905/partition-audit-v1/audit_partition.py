"""Graph-only CHO105 partition audit; no solve, SDK, network, or VM execution.

Run from any directory: python -B audit_partition.py
The two output files are created exclusively and are never overwritten.
"""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path
import platform

import numpy as np
import scipy
from scipy.sparse import csr_matrix
from scipy.sparse.csgraph import reverse_cuthill_mckee


HERE = Path(__file__).resolve().parent
PACKAGE = HERE.parent / "package-v1"
DATAREL = "repo/data/generated/lammps-reaxff-cho105-exact-v1/"
SOURCE = "repo/experiments/006_cho105_sparse_wse/preprocess.py"
PINNED = {
    "package_manifest.json": "24a8868c8548d1b1c855fc9884ffeff6e45ea4db399503e6a4214385bc793155",
    SOURCE: "88c9d4178134f383194f70e7e80e939ba6d100bed5ae808507924f45eb6431f0",
    DATAREL + "manifest.json": "2e39c85718e8e5ce04aca92c3b80147a6d16f76b3bf7956e844ec5b93605d42b",
    DATAREL + "arrays.npz": "1303dd841cb78e24ce14300e4df5a538e0df7814da482f3f78cc1ebfe507ef83",
    DATAREL + "source-evidence.npz": "9f11bf576310804b3456802f37249a2e504bcb299e47447d96686a48f0d6df74",
}


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def summary(values):
    a = np.asarray(values, dtype=np.int64)
    return {"sum": int(a.sum()), "min": int(a.min()), "max": int(a.max()),
            "mean": float(a.mean()), "per_pe": a.tolist()}


def partition_metrics(h, permutation, pes):
    """Own equal contiguous rows of H'[i,j] = H[permutation[i], permutation[j]]."""
    n = len(h)
    assert n % pes == 0
    assert sorted(permutation.tolist()) == list(range(n))
    rows_per_pe = n // pes
    reordered = h[np.ix_(permutation, permutation)]
    inverse = np.argsort(permutation)
    # Reorder and inverse-reorder the matrix and index vector, without a solve.
    assert np.array_equal(reordered[np.ix_(inverse, inverse)], h)
    assert np.array_equal(permutation[inverse], np.arange(n))
    mask = reordered != 0
    offdiag = mask.copy()
    np.fill_diagonal(offdiag, False)
    owner = np.arange(n) // rows_per_pe
    same_owner = owner[:, None] == owner[None, :]
    cross = offdiag & ~same_owner
    local_offdiag = offdiag & same_owner
    remote_x = []
    neighbor_pes = []
    local_nnz = []
    total_nnz = []
    boundary_rows = []
    for pe in range(pes):
        rows = slice(pe * rows_per_pe, (pe + 1) * rows_per_pe)
        remote_columns = np.flatnonzero(cross[rows].any(axis=0))
        remote_x.append(len(remote_columns))
        neighbor_pes.append(len(np.unique(owner[remote_columns])))
        local_nnz.append(int((mask & same_owner)[rows].sum()))
        total_nnz.append(int(mask[rows].sum()))
        boundary_rows.append(int(cross[rows].any(axis=1).sum()))
    offdiag_count = int(offdiag.sum())
    cross_count = int(cross.sum())
    local_count = int(local_offdiag.sum())
    assert cross_count + local_count == offdiag_count
    assert cross_count % 2 == 0
    assert sum(local_nnz) + cross_count == int(mask.sum())
    assert sum(remote_x) <= cross_count
    if pes == n:
        assert local_count == 0
        assert remote_x == neighbor_pes
        assert sum(remote_x) == offdiag_count
    return {
        "pes": pes, "rows_per_pe": rows_per_pe,
        "h_nnz_including_diagonal": int(mask.sum()),
        "h_diagonal_nnz": int(np.diag(mask).sum()),
        "h_offdiagonal_directed_nnz": offdiag_count,
        "cross_partition_directed_nnz": cross_count,
        "cross_partition_directed_nnz_fraction_of_offdiagonal": cross_count / offdiag_count,
        "cross_partition_directed_nnz_fraction_of_all_nnz": cross_count / int(mask.sum()),
        "local_offdiagonal_nnz": local_count,
        "local_offdiagonal_nnz_fraction_of_offdiagonal": local_count / offdiag_count,
        "unique_remote_x_entries_per_pe": summary(remote_x),
        "remote_x_owner_destination_pairs": int(sum(remote_x)),
        "remote_payload_words_two_rhs_if_each_needed_value_sent_once_per_destination": 2 * int(sum(remote_x)),
        "neighbor_pe_count": summary(neighbor_pes),
        "local_nnz_including_diagonal_per_pe": summary(local_nnz),
        "local_nnz_load_imbalance_max_over_mean": max(local_nnz) / float(np.mean(local_nnz)),
        "all_owned_row_nnz_per_pe": summary(total_nnz),
        "owned_row_nnz_load_imbalance_max_over_mean": max(total_nnz) / float(np.mean(total_nnz)),
        "boundary_rows_per_pe": summary(boundary_rows),
        "permuted_row_index_to_original_zero_based_row": permutation.tolist(),
        "original_zero_based_row_to_pe": (inverse // rows_per_pe).tolist(),
    }


def main(output_prefix):
    json_path = HERE / (output_prefix + ".json")
    md_path = HERE / (output_prefix + ".md")
    if json_path.exists() or md_path.exists():
        raise FileExistsError("Refusing to overwrite existing audit evidence")
    verified = []
    for relative, expected in PINNED.items():
        p = PACKAGE / relative
        observed = digest(p)
        if observed != expected:
            raise ValueError(f"Frozen input hash mismatch: {relative}")
        verified.append({"path": relative, "bytes": p.stat().st_size, "sha256": observed})
    package_manifest = json.loads((PACKAGE / "package_manifest.json").read_text())
    package_lookup = {item["path"]: item for item in package_manifest["files"]}
    for relative, expected in PINNED.items():
        if relative != "package_manifest.json":
            assert package_lookup[relative]["sha256"] == expected
            assert package_lookup[relative]["bytes"] == (PACKAGE / relative).stat().st_size
    dataset_manifest = json.loads((PACKAGE / DATAREL / "manifest.json").read_text())
    assert dataset_manifest["payload_sha256"] == PINNED[DATAREL + "arrays.npz"]
    assert dataset_manifest["atom_count"] == 105 and dataset_manifest["frame_count"] == 16
    # Deliberately do not call prepare_frame/load_chemistry_trajectory: their
    # validation includes a KKT solve, outside this graph-only audit's scope.
    with np.load(PACKAGE / DATAREL / "arrays.npz", allow_pickle=False) as data:
        h = data["hessian"][0].copy()
        atom_ids = data["atom_ids"].copy()
        assert np.array_equal(data["source_timestep"], np.arange(16))
    with np.load(PACKAGE / DATAREL / "source-evidence.npz", allow_pickle=False) as data:
        offsets = data["edge_offsets"].copy()
        edge_i = data["edge_tag_i"].copy()
        edge_j = data["edge_tag_j"].copy()
        edge_values = data["edge_value"].copy()
        eta = data["source_eta"][0].copy()
        assert np.array_equal(data["atom_ids"], atom_ids)
        assert np.array_equal(data["source_timestep"], np.arange(16))
    assert np.array_equal(atom_ids, np.arange(1, 106))
    assert h.shape == (105, 105) and np.isfinite(h).all()
    assert np.array_equal(h, h.T)
    # Same edge accumulation and doubled self-edge convention as preprocess.py.
    reconstructed = np.diag(eta.copy())
    frame_edges = set()
    union_edges = set()
    for index in range(len(edge_i)):
        i, j = int(edge_i[index]) - 1, int(edge_j[index]) - 1
        assert 0 <= i < 105 and 0 <= j < 105
        if i != j:
            union_edges.add(tuple(sorted((i, j))))
        if int(offsets[0]) <= index < int(offsets[1]):
            value = float(edge_values[index])
            if i == j:
                reconstructed[i, i] += 2 * value
            else:
                reconstructed[i, j] += value
                reconstructed[j, i] += value
                frame_edges.add(tuple(sorted((i, j))))
    assert np.array_equal(reconstructed, h)
    np.testing.assert_allclose(reconstructed.astype(np.float32).astype(np.float64), h,
                               rtol=5e-8, atol=5e-7)
    graph = h != 0
    np.fill_diagonal(graph, False)
    assert np.array_equal(graph, graph.T)
    assert len(frame_edges) == 2067 and len(union_edges) == 2074
    assert int(graph.sum()) == 4134
    assert len(frame_edges - union_edges) == 0
    assert {(int(i), int(j)) for i, j in zip(*np.where(np.triu(graph, 1)))} == frame_edges
    identity = np.arange(105, dtype=np.int64)
    rcm = reverse_cuthill_mckee(csr_matrix(graph), symmetric_mode=True).astype(np.int64)
    results = []
    for name, permutation in (("identity", identity), ("symmetric_rcm", rcm)):
        for pes in (105, 35, 21, 15, 7):
            results.append({"ordering": name, **partition_metrics(h, permutation, pes)})
    # Edge metrics and locality at one row per PE must be permutation invariant.
    for name in ("cross_partition_directed_nnz", "remote_x_owner_destination_pairs"):
        assert results[0][name] == results[5][name] == 4134
    payload = {
        "schema": "cho105-graph-partition-audit-v1", "source_timestep": 0,
        "status": "validated_graph_metrics_only",
        "input_hashes": verified,
        "script_sha256": digest(Path(__file__).resolve()),
        "versions": {"python": platform.python_version(), "numpy": np.__version__, "scipy": scipy.__version__},
        "verified": {"symmetric_h_exact": True, "source_evidence_reconstruction_exact": True,
                     "frame0_undirected_edges": 2067, "union16_undirected_edges": 2074,
                     "frame0_offdiagonal_directed_nnz": 4134, "h_diagonal_nnz": 105,
                     "h_total_nnz": 4239, "union_slots_zero_in_frame0": 14,
                     "permutation_matrix_and_index_roundtrip": True},
        "definitions": {
            "ownership": "Equal contiguous blocks after symmetric row and column reordering; all 105 rows retained.",
            "symmetric_reordering": "H_prime = Pi H Pi^T; x_prime = Pi x and b_prime = Pi b; original x = Pi^T x_prime. perm[new] = old.",
            "cross_partition_fraction": "Directed nonzero off-diagonal entries whose row and column have different owners, divided by all directed off-diagonal nnz (4134).",
            "remote_x": "Distinct remote vector indices needed by one PE, counted once within that PE; summed across destinations. This is a halo payload proxy, not routed words or messages.",
            "neighbor_pe_count": "Distinct owners of the remote x indices required by a PE; logical destinations/sources, not physical mesh neighbors.",
            "local_nnz": "Nonzeros in owned rows whose vector index has the same owner, including the diagonal.",
            "local_nnz_imbalance": "Maximum local nnz over mean local nnz. Also reports total owned row nnz imbalance to avoid conflating locality with total arithmetic load.",
        },
        "caveats": [
            "These are graph-only metrics for frame zero, not measured cycles, speedups, energy, messages, or congestion.",
            "RCM reduces bandwidth heuristically; it is not an optimized graph/hypergraph partitioner and has no communication-volume guarantee.",
            "The existing M3 implementation replicates complete vectors. Lower halo demand helps only a newly implemented communication scheme.",
            "Reducing PE count increases rows and arithmetic per PE and changes concurrency. No best runtime layout can be selected here.",
            "This audit omits mesh placement, routes, injection/receive scheduling, buffering, synchronization, memory limits, and packing overhead.",
            "Frame-zero nonzero graph excludes 14 union-ELL offdiagonal slots with zero value. The compiled M3 schedule spans the 16-frame union.",
            "Reordered floating-point accumulation can alter rounding and PCG trajectories; a future implementation requires full numerical validation.",
        ],
        "results": results,
    }
    lines = ["# CHO105 frame-zero partition audit", "",
             "Validated graph metrics; no SDK invocation, scientific solve, VM operation, or timing experiment.", "",
             "The frozen matrix has 105 diagonal and 4,134 directed off-diagonal nonzeros (2,067 undirected edges). The 16-frame union has 2,074 edges. These are different graphs.", "",
             "Equal contiguous row blocks are compared before and after symmetric reverse Cuthill–McKee ordering. RCM is a bandwidth heuristic, not an optimized graph partitioner.", "",
             "| Order | PEs | Rows/PE | Remote offdiag % | Remote x sum | Remote x max | Remote x mean | Neighbor PEs mean/max | Local offdiag % | Local nnz max/mean |",
             "|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|"]
    for row in results:
        remote = row["unique_remote_x_entries_per_pe"]
        neighbors = row["neighbor_pe_count"]
        lines.append(f'| {row["ordering"]} | {row["pes"]} | {row["rows_per_pe"]} | {100*row["cross_partition_directed_nnz_fraction_of_offdiagonal"]:.2f} | {remote["sum"]} | {remote["max"]} | {remote["mean"]:.2f} | {neighbors["mean"]:.2f}/{neighbors["max"]} | {100*row["local_offdiagonal_nnz_fraction_of_offdiagonal"]:.2f} | {row["local_nnz_load_imbalance_max_over_mean"]:.3f} |')
    lines += ["", "## Definitions", ""]
    lines += [f'- **{key}**: {value}' for key, value in payload["definitions"].items()]
    lines += ["", "## Required caveats", ""] + [f'- {x}' for x in payload["caveats"]]
    lines += ["", "## Verification and reproducibility", "",
              "All three dataset files, the original preprocessing source, and the package manifest were SHA-256 verified. Source-edge reconstruction equals the stored Hessian exactly. Symmetry, frame and union counts, permutation round trips, and nnz accounting passed. The original preprocessing entry point was not executed because its chemistry loader runs a KKT solve.", "",
              "The JSON contains all per-PE arrays, both direction mappings, metric definitions, exact source hashes, and library versions.", "",
              "Run `python -B audit_partition.py --output-prefix audit-v2` for a fresh no-clobber audit. Existing outputs are never overwritten.", ""]
    with json_path.open("x", encoding="utf-8") as stream:
        json.dump(payload, stream, indent=2, sort_keys=True)
        stream.write("\n")
    with md_path.open("x", encoding="utf-8") as stream:
        stream.write("\n".join(lines))
    print(json.dumps({"status": payload["status"], "json": str(json_path), "markdown": str(md_path)}))


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--output-prefix", default="audit-v1")
    args = parser.parse_args()
    if not args.output_prefix or any(c not in "abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789-_" for c in args.output_prefix):
        raise ValueError("output-prefix must be an ASCII filename stem")
    main(args.output_prefix)
