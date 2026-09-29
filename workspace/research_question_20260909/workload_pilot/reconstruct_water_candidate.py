"""Sparse CPU reconstruction pilot, validated against exact CHO exports first.

Water output is NOT an exact LAMMPS export or a qualified production workload.
No MD, accelerator, source-engine execution, or diagonal modification.
"""
from __future__ import annotations
import hashlib
import json
from pathlib import Path
import re
import sys
import time
import urllib.request

import numpy as np
from scipy.spatial import cKDTree
from scipy.sparse import coo_matrix, diags, save_npz
from scipy.sparse.linalg import LinearOperator, eigsh

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
WATER = HERE / "acquisition_candidates/water3000-c4fe7a5b"
OUT = HERE / "water3000_reconstruction_v1"
CHO = ROOT / "wafer-qeq/data/generated/lammps-reaxff-cho105-exact-v1"
COMMIT = "c4fe7a5bcf91f6b1ee634b1f79c55d671fa0badf"
sys.dont_write_bytecode = True
sys.path.insert(0, str(ROOT / "wafer-qeq/src"))
from waferqeq.reaxff_qeq import taper_coefficients, evaluate_taper


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def reconstruct(x, sides, eta, gamma):
    assert np.all(sides > 20)  # Unique image inside 10 A cutoff for this pilot.
    xyz = np.mod(x, sides)
    pairs = cKDTree(xyz, boxsize=sides).query_pairs(10., output_type="ndarray")
    i, j = pairs.T
    dx = xyz[j] - xyz[i]
    dx -= np.rint(dx / sides) * sides
    distance = np.linalg.norm(dx, axis=1)
    assert np.min(distance) > 1e-12
    values = evaluate_taper(distance, taper_coefficients(0., 10.)) * 14.4 / (
        distance * distance * distance + (gamma[i] * gamma[j]) ** -1.5
    ) ** (1. / 3.)
    n = len(x)
    h = coo_matrix((np.concatenate((values, values, eta)),
                    (np.concatenate((i, j, np.arange(n))),
                     np.concatenate((j, i, np.arange(n))))), shape=(n, n)).tocsr()
    h.eliminate_zeros()
    return h, distance


def main():
    OUT.mkdir(exist_ok=False)
    # Preserve the precise primary source inspected for the formula and field
    # positions. GPL notices remain intact; this cache is not redistributed.
    primary = []
    for name in ("fix_qeq_reaxff.cpp", "reaxff_ffield.cpp", "pair_reaxff.cpp"):
        url = f"https://raw.githubusercontent.com/lammps/lammps/{COMMIT}/src/REAXFF/{name}"
        with urllib.request.urlopen(url, timeout=30) as response:
            payload = response.read(2 * 1024 * 1024 + 1)
        assert len(payload) < 2 * 1024 * 1024
        target = OUT / name
        with target.open("xb") as stream:
            stream.write(payload)
        primary.append({"file": name, "url": url, "bytes": len(payload), "sha256": sha(target)})
    acquisition = json.loads((WATER / "acquisition_metadata_v1.json").read_text())
    for entry in acquisition["source_files"]:
        assert sha(WATER / entry["local_file"]) == entry["sha256"]
    a = dict(np.load(CHO / "arrays.npz", allow_pickle=False))
    s = dict(np.load(CHO / "source-evidence.npz", allow_pickle=False))
    m = json.loads((CHO / "manifest.json").read_text())
    assert sha(CHO / "arrays.npz") == m["payload_sha256"]
    assert sha(CHO / "source-evidence.npz") == m["source_evidence"]["payload_sha256"]
    errors = []
    for f in range(16):
        h, _ = reconstruct(a["positions"][f], np.diag(a["cell"][f]),
                           s["source_eta"][f], s["source_gamma"][f])
        dense = h.toarray()
        assert np.array_equal(dense != 0, a["hessian"][f] != 0)
        error = np.max(abs(dense - a["hessian"][f]))
        assert error < 1e-11, (f, error)
        errors.append(float(error))
    data = (WATER / "data.water").read_text()
    rows = [r.split() for r in data.split("Atoms # charge", 1)[1].splitlines() if r.strip()]
    rows.sort(key=lambda r: int(r[0]))
    ids = np.array([int(r[0]) for r in rows])
    types = np.array([int(r[1]) for r in rows])
    x = np.array([[float(v) for v in r[3:6]] for r in rows])
    sides = np.array(acquisition["structure"]["box_lengths_angstrom"])
    ff_lines = (WATER / "qeq_ff.water").read_text().splitlines()
    parameters = {}
    for k, line in enumerate(ff_lines):
        match = re.match(r"^\s*([A-Z][a-z]?)\s+", line)
        if match:
            first = line.split()
            second = ff_lines[k + 1].split()
            assert len(first) == 9 and len(second) == 8
            parameters[match[1]] = {"gamma": float(first[6]), "chi": float(second[5]),
                                    "eta_effective": 2 * float(second[6])}
    mapping = {1: "O", 2: "H"}
    chi = np.array([parameters[mapping[t]]["chi"] for t in types])
    eta = np.array([parameters[mapping[t]]["eta_effective"] for t in types])
    gamma = np.array([parameters[mapping[t]]["gamma"] for t in types])
    h, distances = reconstruct(x, sides, eta, gamma)
    assert h.shape == (3000, 3000) and np.isfinite(h.data).all()
    assert (h - h.T).nnz == 0 and np.all(h.diagonal() == eta)
    d_inv_sqrt = 1 / np.sqrt(eta)
    normalized = diags(d_inv_sqrt) @ h @ diags(d_inv_sqrt)
    started = time.monotonic()
    mv_count = [0]
    def mv(vector):
        mv_count[0] += 1
        if mv_count[0] > 12000 or time.monotonic() - started > 120:
            raise RuntimeError("bounded spectral pilot budget exhausted")
        return normalized @ vector
    op = LinearOperator(normalized.shape, matvec=mv, dtype=np.float64)
    eigen = []
    for which in ("SA", "LA"):
        vals, vecs = eigsh(op, k=1, which=which, tol=1e-8, maxiter=300,
                           ncv=40, v0=np.random.default_rng(20260909).normal(size=3000))
        residual = np.linalg.norm(normalized @ vecs[:, 0] - vals[0] * vecs[:, 0])
        eigen.append({"which": which, "estimate": float(vals[0]), "ritz_residual_l2": float(residual)})
    gersh_radius = np.asarray(abs(normalized).sum(axis=1)).ravel() - normalized.diagonal()
    record = {
        "schema": "water3000-qeq-reconstruction-candidate-v1",
        "state": "candidate reconstructed matrix, NOT exact LAMMPS source export",
        "primary_source_files": primary,
        "source_input_metadata_sha256": sha(WATER / "acquisition_metadata_v1.json"),
        "script_sha256": sha(Path(__file__).resolve()),
        "formula_helper_sha256": sha(ROOT / "wafer-qeq/src/waferqeq/reaxff_qeq.py"),
        "cho_reference": {"arrays_sha256": sha(CHO / "arrays.npz"),
                          "source_evidence_sha256": sha(CHO / "source-evidence.npz"),
                          "frames": 16, "max_entry_absolute_error_by_frame": errors,
                          "all_sparsity_patterns_exact": True},
        "parameters_by_symbol": parameters, "type_mapping": mapping,
        "matrix": {"n": 3000, "nnz": h.nnz, "density": h.nnz / 3000 ** 2,
                   "minimum_pair_distance_angstrom": float(min(distances)),
                   "maximum_row_nnz": int(max(np.diff(h.indptr))),
                   "mean_row_nnz": h.nnz / 3000,
                   "csr_bytes": h.data.nbytes + h.indices.nbytes + h.indptr.nbytes,
                   "no_diagonal_modification": True},
        "normalized_spectrum_estimates": eigen,
        "normalized_condition_estimate": eigen[1]["estimate"] / eigen[0]["estimate"],
        "gershgorin_lower_bound": float(min(1 - gersh_radius)),
        "gershgorin_upper_bound": float(max(1 + gersh_radius)),
        "eigenvalue_matvecs": mv_count[0],
        "spectrum_interpretation": "Positive approximate smallest algebraic Ritz value supports SPD feasibility but is not a complete SPD or extremal-bound certificate. Ritz residuals are reported; missed modes and source export mismatch remain possible.",
        "unperformed": ["LAMMPS initialization/MD/exact export", "nonperturbation regression on water", "source convergence check", "scientific accuracy validation", "FP32/device execution", "production chemistry or dataset redistribution approval"],
    }
    save_npz(OUT / "candidate_hessian_csr.npz", h)
    np.savez(OUT / "candidate_vectors.npz", atom_ids=ids, atom_types=types, positions=x,
             cell=np.diag(sides), chi=chi, diagonal=eta, total_charge=np.array(0.),
             b_s=-chi, b_t=np.ones(3000))
    record["output_files"] = {p.name: {"bytes": p.stat().st_size, "sha256": sha(p)} for p in (
        OUT / "candidate_hessian_csr.npz", OUT / "candidate_vectors.npz")}
    with (OUT / "reconstruction_metadata_v1.json").open("x") as stream:
        json.dump(record, stream, indent=2, allow_nan=False)
        stream.write("\n")
    print(json.dumps(record, indent=2))

if __name__ == "__main__":
    main()
