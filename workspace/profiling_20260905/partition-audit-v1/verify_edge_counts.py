"""Independent read-only check from the source undirected edge list."""
import json
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
audit = json.loads((HERE / "audit-v1.json").read_text())
source = HERE.parent / "package-v1/repo/data/generated/lammps-reaxff-cho105-exact-v1/source-evidence.npz"
with np.load(source, allow_pickle=False) as evidence:
    stop = int(evidence["edge_offsets"][1])
    pairs = {(int(i) - 1, int(j) - 1) for i, j in
             zip(evidence["edge_tag_i"][:stop], evidence["edge_tag_j"][:stop]) if i != j}
assert len(pairs) == 2067
for row in audit["results"]:
    owner = row["original_zero_based_row_to_pe"]
    remote = [set() for _ in range(row["pes"])]
    neighbors = [set() for _ in range(row["pes"])]
    local = [row["rows_per_pe"] for _ in range(row["pes"])]
    cut = 0
    for i, j in pairs:
        a, b = owner[i], owner[j]
        if a != b:
            cut += 2
            remote[a].add(j)
            remote[b].add(i)
            neighbors[a].add(b)
            neighbors[b].add(a)
        else:
            local[a] += 2
    assert cut == row["cross_partition_directed_nnz"]
    assert [len(values) for values in remote] == row["unique_remote_x_entries_per_pe"]["per_pe"]
    assert [len(values) for values in neighbors] == row["neighbor_pe_count"]["per_pe"]
    assert local == row["local_nnz_including_diagonal_per_pe"]["per_pe"]
    print(row["ordering"], row["pes"], "independent source-edge accounting passed")
