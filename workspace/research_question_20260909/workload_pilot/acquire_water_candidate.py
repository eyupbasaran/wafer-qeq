"""Acquire four small pinned public files and inspect structure; no MD/QEq run."""
from __future__ import annotations
import collections
import datetime
import hashlib
import json
import re
from pathlib import Path
import urllib.request

import numpy as np
from scipy.spatial import cKDTree

HERE = Path(__file__).resolve().parent
OUT = HERE / "acquisition_candidates" / "water3000-c4fe7a5b"
COMMIT = "c4fe7a5bcf91f6b1ee634b1f79c55d671fa0badf"
BASE = f"https://raw.githubusercontent.com/lammps/lammps/{COMMIT}/"
PATHS = ("examples/reaxff/water/data.water", "examples/reaxff/water/in.water.qeq",
         "examples/reaxff/water/qeq_ff.water", "LICENSE")

def main():
    OUT.mkdir(parents=True, exist_ok=False)
    assets = []
    for path in PATHS:
        url = BASE + path
        with urllib.request.urlopen(url, timeout=30) as response:
            payload = response.read(10 * 1024 * 1024 + 1)
        assert len(payload) <= 10 * 1024 * 1024
        target = OUT / Path(path).name
        with target.open("xb") as stream:
            stream.write(payload)
        assets.append({"source_url": url, "upstream_path": path, "local_file": target.name,
                       "bytes": len(payload), "sha256": hashlib.sha256(payload).hexdigest()})
    text = (OUT / "data.water").read_text()
    declared = int(re.search(r"(?m)^\s*(\d+) atoms\s*$", text)[1])
    bounds = []
    for axis in "xyz":
        match = re.search(rf"(?m)^\s*(\S+)\s+(\S+)\s+{axis}lo {axis}hi\s*$", text)
        bounds.append([float(match[1]), float(match[2])])
    raw = text.split("Atoms # charge", 1)[1]
    rows = [line.split() for line in raw.splitlines() if line.strip()]
    assert len(rows) == declared == 3000 and all(len(r) == 9 for r in rows)
    ids = [int(r[0]) for r in rows]
    types = [int(r[1]) for r in rows]
    assert len(set(ids)) == declared and set(ids) == set(range(1, declared + 1))
    composition = collections.Counter(types)
    assert composition == {1: 1000, 2: 2000}
    positions = np.array([[float(v) for v in r[3:6]] for r in rows])
    bounds = np.array(bounds)
    sides = bounds[:, 1] - bounds[:, 0]
    positions = (positions - bounds[:, 0]) % sides
    assert np.isfinite(positions).all() and np.all(sides > 20)
    pairs = cKDTree(positions, boxsize=sides).query_pairs(10., output_type="ndarray")
    counts = np.bincount(pairs.flatten(), minlength=declared)
    record = {
        "schema": "qeq-candidate-acquisition-metadata-v1", "source_commit": COMMIT,
        "captured_at_utc": datetime.datetime.now(datetime.timezone.utc).isoformat(),
        "source_files": assets,
        "structure": {"declared_atoms": declared, "actual_atom_records": len(rows),
                      "unique_ids": len(set(ids)), "composition": {"O": 1000, "H": 2000},
                      "box_lengths_angstrom": sides.tolist(),
                      "initial_charge_sum": sum(float(r[2]) for r in rows)},
        "geometry_only_diagnostic": {
            "cutoff_angstrom": 10., "undirected_pairs": len(pairs),
            "mean_neighbors": float(np.mean(counts)), "max_neighbors": int(max(counts)),
            "matrix_density_if_all_radius_pairs_are_used": float((2 * len(pairs) + declared) / declared ** 2),
            "dense_fp64_hessian_bytes_per_frame": 8 * declared ** 2,
            "full_two_vector_fp32_replication_bytes_per_PE": 8 * declared,
            "claim_boundary": "Distance graph only; no exact LAMMPS Hessian export, SPD certificate, charge solution, MD or simulator run."
        },
        "compatibility": {"input_uses_reaxff": True, "input_uses_qeq_reaxff": True,
                          "type_mapping": {"1": "O", "2": "H"},
                          "cutoffs_angstrom": [0., 10.], "source_qeq_tolerance": 1e-6,
                          "source_qeq_max_iterations": 400, "temperature_K": 300.,
                          "timestep_fs": .5, "example_steps": 20,
                          "existing_exporter_targets_same_source_commit": True},
        "licensing": {"repository_license_captured": "GPLv2 LICENSE", "force_field_has_citation_header": True,
                      "item_level_redistribution_review": "unresolved; no separate per-item permission asserted",
                      "sharing_policy": "private candidate cache; publish recipe/hashes, not payload, pending review"},
        "state": "downloaded-source-candidate-only; no qualified QEq export",
    }
    with (OUT / "acquisition_metadata_v1.json").open("x") as stream:
        json.dump(record, stream, indent=2, allow_nan=False)
        stream.write("\n")
    print(json.dumps(record, indent=2))

if __name__ == "__main__":
    main()
