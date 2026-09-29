"""Bounded CPU-only feasibility diagnostics; no accelerator or source-engine run.

Existing CHO105 only. Geometry and iteration counts are not timing predictions.
All output is exclusively created beside this new script. Imported project
modules are read-only, with bytecode disabled by the invocation.
"""
from __future__ import annotations

import hashlib
import json
import sys
from pathlib import Path

import numpy as np
from scipy.sparse import csr_matrix
from scipy.sparse.csgraph import reverse_cuthill_mckee

ROOT = Path(__file__).resolve().parents[2]
OUT = Path(__file__).resolve().parent
DATA = ROOT / "wafer-qeq/data/generated/lammps-reaxff-cho105-exact-v1"
sys.dont_write_bytecode = True
sys.path.insert(0, str(ROOT / "wafer-qeq/src"))
from waferqeq.chemistry import load_chemistry_trajectory
from waferqeq.direct import solve_kkt
from waferqeq.pcg import solve_dual_pcg


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def edge_set(a):
    return set(map(tuple, np.argwhere(np.triu(a != 0, 1))))


def rcb_order(x, indices=None):
    if indices is None:
        indices = np.arange(len(x))
    if len(indices) <= 1:
        return indices
    axis = int(np.argmax(np.ptp(x[indices], axis=0)))
    indices = indices[np.lexsort((indices, x[indices, axis]))]
    half = len(indices) // 2
    return np.concatenate((rcb_order(x, indices[:half]), rcb_order(x, indices[half:])))


def main():
    manifest = json.loads((DATA / "manifest.json").read_text())
    assert digest(DATA / "arrays.npz") == manifest["payload_sha256"]
    assert digest(DATA / "source-evidence.npz") == manifest["source_evidence"]["payload_sha256"]
    trajectory = load_chemistry_trajectory(DATA)
    a = dict(np.load(DATA / "arrays.npz", allow_pickle=False))
    src = dict(np.load(DATA / "source-evidence.npz", allow_pickle=False))
    hs, xs = a["hessian"], a["positions"]
    nf, n, _ = hs.shape
    assert (nf, n) == (16, 105)
    assert np.array_equal(a["source_timestep"], np.arange(16))
    assert np.all(a["pbc"]) and np.array_equal(a["cell"], np.tile(np.eye(3) * 25, (nf, 1, 1)))
    assert np.all(hs == hs.transpose(0, 2, 1)) and np.all(np.isfinite(hs))
    assert len(np.unique(a["atom_ids"])) == n
    for h in hs:
        np.linalg.cholesky(h)
    sets = [edge_set(h) for h in hs]
    union = set.union(*sets)
    common = set.intersection(*sets)
    geometry, skin_data = [], []
    distances = []
    for frame in range(nf):
        delta = xs[frame, :, None, :] - xs[frame, None, :, :]
        delta -= np.rint(delta / 25) * 25
        dist = np.linalg.norm(delta, axis=2)
        distances.append(dist)
        geo = set(map(tuple, np.argwhere(np.triu(dist < 10, 1))))
        assert geo == sets[frame], (frame, len(geo ^ sets[frame]))
        change = xs[frame] - xs[0]
        change -= np.rint(change / 25) * 25
        geometry.append({
            "frame": frame,
            "edges": len(sets[frame]),
            "added_from_previous": len(sets[frame] - sets[frame - 1]) if frame else 0,
            "removed_from_previous": len(sets[frame - 1] - sets[frame]) if frame else 0,
            "previous_edge_jaccard": len(sets[frame] & sets[frame - 1]) / len(sets[frame] | sets[frame - 1]) if frame else 1.,
            "new_edges_not_in_frame_zero": len(sets[frame] - sets[0]),
            "max_minimum_image_displacement_from_zero_angstrom": float(np.max(np.linalg.norm(change, axis=1))),
            "h_relative_frobenius_change_from_zero": float(np.linalg.norm(hs[frame] - hs[0]) / np.linalg.norm(hs[0])),
        })
    for skin in (0., 0.1, 0.25, 0.5, 1., 2.):
        envelope = set(map(tuple, np.argwhere(np.triu(distances[0] < 10 + skin, 1))))
        assert sets[0].issubset(envelope)
        skin_data.append({
            "skin_angstrom": skin,
            "frame_zero_envelope_edges": len(envelope),
            "extra_vs_frame_zero_edges_fraction": len(envelope) / len(sets[0]) - 1,
            "missing_edges_by_frame": [len(e - envelope) for e in sets],
            "half_skin_displacement_certificate_by_frame": [
                g["max_minimum_image_displacement_from_zero_angstrom"] <= skin / 2 for g in geometry
            ],
        })
    # Reordering is fixed from frame zero; these are structural controls, not a
    # partition algorithm comparison or a proxy for simulator cycles.
    orders = {
        "identity": np.arange(n),
        "rcm_frame_zero": reverse_cuthill_mckee(csr_matrix(hs[0] != 0), symmetric_mode=True),
        "recursive_coordinate_bisection_frame_zero": rcb_order(xs[0]),
    }
    partitions = []
    for rows in (1, 3, 7, 15):
        p = n // rows
        for name, order in orders.items():
            owners = np.empty(n, dtype=int)
            owners[order] = np.arange(n) // rows
            local_nnz = 0
            halo = [set() for _ in range(p)]
            peer = [set() for _ in range(p)]
            for i, j in np.argwhere(hs[0] != 0):
                pi, pj = owners[i], owners[j]
                if pi == pj:
                    local_nnz += 1
                else:
                    halo[pi].add(int(j))
                    peer[pi].add(int(pj))
            partitions.append({
                "rows_per_partition": rows, "partitions": p, "ordering": name,
                "local_input_nnz": local_nnz,
                "local_input_nnz_fraction": local_nnz / np.count_nonzero(hs[0]),
                "unique_remote_input_copies": sum(map(len, halo)),
                "max_remote_inputs_per_partition": max(map(len, halo)),
                "remote_source_partitions_mean": float(np.mean(list(map(len, peer)))),
                "remote_source_partitions_max": max(map(len, peer)),
                "full_replication_remote_input_copies": n * (p - 1),
            })
    # Bounded iteration-count probe using existing CPU FP64 Jacobi PCG.
    # Each method owns its history. Source LAMMPS solutions never seed it.
    # Native recurrence is linear, so the same formula is valid for sign-flipped t.
    oracles = [solve_kkt(f.problem) for f in trajectory.frames]
    solves = []
    for rtol in (5e-6, 1e-10):
        for method in ("cold", "previous_candidate", "linear_candidate", "native_four_history_candidate"):
            history = []
            frames = []
            for i, frame in enumerate(trajectory.frames):
                init = np.zeros((n, 2))
                if method == "previous_candidate" and history:
                    init = history[-1].copy()
                elif method == "linear_candidate" and len(history) >= 2:
                    init = 2 * history[-1] - history[-2]
                elif method == "linear_candidate" and history:
                    init = history[-1].copy()
                elif method == "native_four_history_candidate":
                    h = [history[-1 - j] if j < len(history) else np.zeros((n, 2)) for j in range(4)]
                    init[:, 0] = 4 * (h[0][:, 0] + h[2][:, 0]) - (6 * h[1][:, 0] + h[3][:, 0])
                    init[:, 1] = h[2][:, 1] + 3 * (h[0][:, 1] - h[1][:, 1])
                sol = solve_dual_pcg(frame.problem, initial_auxiliary=init, rtol=rtol,
                                     atol=0., max_iterations=1000,
                                     residual_replacement_interval=8)
                history.append(sol.auxiliary.copy())
                b = np.column_stack((-frame.problem.electronegativity, np.ones(n)))
                residual = np.linalg.norm(b - hs[i] @ sol.auxiliary, axis=0) / np.linalg.norm(b, axis=0)
                assert np.max(residual) <= rtol * (1 + 1e-7)
                q = sol.charges
                stationarity = hs[i] @ q + frame.problem.electronegativity + sol.lagrange_multiplier
                scale = np.linalg.norm(hs[i], np.inf) * np.linalg.norm(q, np.inf) + np.linalg.norm(frame.problem.electronegativity, np.inf) + abs(sol.lagrange_multiplier)
                frames.append({
                    "frame": i, "iterations_s_t": list(sol.iterations),
                    "dual_update_rounds": max(sol.iterations),
                    "max_true_relative_auxiliary_residual": float(max(residual)),
                    "charge_max_error_vs_independent_kkt": float(np.max(abs(q - oracles[i].charges))),
                    "charge_conservation_abs": float(abs(np.sum(q) - frame.problem.total_charge)),
                    "scaled_kkt_backward_error": float(np.linalg.norm(stationarity, np.inf) / scale),
                })
            solves.append({
                "method": method, "rtol": rtol,
                "total_dual_update_rounds": sum(x["dual_update_rounds"] for x in frames),
                "post_initial_four_frames_dual_update_rounds": sum(x["dual_update_rounds"] for x in frames[4:]),
                "total_rhs_updates": sum(sum(x["iterations_s_t"]) for x in frames),
                "max_charge_error_vs_kkt": max(x["charge_max_error_vs_independent_kkt"] for x in frames),
                "max_scaled_kkt_backward_error": max(x["scaled_kkt_backward_error"] for x in frames),
                "frames": frames,
            })
    result = {
        "schema": "qeq-research-feasibility-local-cpu-v1",
        "claims": "Structural and FP64 iteration feasibility diagnostics only; no speedup, physical timing, production chemistry or novelty claim.",
        "sources": {str(p.relative_to(ROOT)): {"bytes": p.stat().st_size, "sha256": digest(p)} for p in (
            DATA / "arrays.npz", DATA / "source-evidence.npz", DATA / "manifest.json",
            ROOT / "wafer-qeq/src/waferqeq/pcg.py", ROOT / "wafer-qeq/src/waferqeq/direct.py",
            ROOT / "waferqeq-lammps-export/experiments/001_cho105_export/in.trajectory",
            Path(__file__).resolve())},
        "units": {"time_span_femtoseconds": 3.75, "frame_stride_femtoseconds": .25},
        "quality_checks": ["Exact frozen payload hashes", "105 unique IDs", "16 consecutive frames", "Finite symmetric H", "FP64 Cholesky all frames", "fixed periodic 25 A cell", "minimum-image distance graph exactly equals all 16 matrix graphs", "all pilot auxiliary residuals independently recomputed", "charge errors versus independent full KKT solve"],
        "graph": {"union_edges": len(union), "intersection_edges": len(common), "union_not_in_frame_zero": len(union - sets[0]), "frames": geometry},
        "causal_frame_zero_skin_envelopes": skin_data,
        "partition_controls": partitions,
        "fp64_solver_iteration_pilot": solves,
        "source_lammps_matvecs_s": src["matvecs_s"].tolist(),
        "source_lammps_matvecs_t": src["matvecs_t"].tolist(),
        "limitations": [
            "One small CHO source, 16 highly correlated frames over only 3.75 fs; no independent workload or scaling claim.",
            "Skin choices are exploratory; displacement certification uses fixed-cell minimum-image geometry and observed frames only, not continuously observed trajectories.",
            "Recursive coordinate bisection ignores periodic seam placement and is a simple structural control, not a tuned partitioner.",
            "CPU FP64 iteration counts do not predict FP32 simulator cycles; initialization, dot products, refreshes, preconditioner and communication costs are unmeasured.",
            "Existing PCG residual replacement every 8 restarts the active direction. Native LAMMPS counts use different tolerance and solver policy and are not a matched speed comparison.",
            "Previous and polynomial starts are established methods. Candidate-generated histories avoid source-solution leakage but do not imply novelty.",
            "Local existing data's redistribution is pending review; no new external dataset was downloaded."
        ],
    }
    with (OUT / "pilot_results_v1.json").open("x", encoding="utf-8") as f:
        json.dump(result, f, indent=2, allow_nan=False)
        f.write("\n")
    print(json.dumps({"graph": {k: v for k, v in result["graph"].items() if k != "frames"},
                      "max_displacement_A": max(g["max_minimum_image_displacement_from_zero_angstrom"] for g in geometry),
                      "skins": skin_data,
                      "solves": [{k: v for k, v in s.items() if k != "frames"} for s in solves]}, indent=2))


if __name__ == "__main__":
    main()
