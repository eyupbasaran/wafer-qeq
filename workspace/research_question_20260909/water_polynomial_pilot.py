"""Provisional water3000 CSR host screening; no source-engine/device execution."""
from __future__ import annotations
import hashlib
import json
from pathlib import Path
import numpy as np
from scipy.sparse import load_npz, diags
from scipy.sparse.linalg import cg, LinearOperator

HERE = Path(__file__).resolve().parent
DATA = HERE / "workload_pilot/water3000_reconstruction_v1"


def digest(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()


def main():
    apath, vpath = DATA/"candidate_hessian_csr.npz", DATA/"candidate_vectors.npz"
    assert digest(apath) == "12b1c99034b8e9a6129cb8883f0bcc491c13878320d6df505b3aea21ff5d35bc"
    assert digest(vpath) == "53430ceb36604096cf7e85a0fc4bdbb6882074c550eabc59554f5c56b469ab91"
    a64 = load_npz(apath)
    with np.load(vpath, allow_pickle=False) as f:
        b64 = np.column_stack((f["b_s"], f["b_t"]))
    results = []
    # These endpoints deliberately enclose the observed Ritz estimates with
    # 5% padding. They are provisional, not a rigorous eigenvalue enclosure.
    low, high = .24511747*.95, 14.01483429*1.05
    for dtype in (np.float64, np.float32):
        a, b = a64.astype(dtype), b64.astype(dtype)
        invroot = dtype(1)/np.sqrt(a.diagonal())
        s = (diags(invroot) @ a @ diags(invroot)).tocsr()
        rhs = invroot[:, None]*b
        for rtol in ((5e-6, 1e-10) if dtype == np.float64 else (5e-6,)):
            xs, counts, iterations, statuses = [], [], [], []
            for j in range(2):
                count = [0]
                steps = [0]
                def multiply(x):
                    count[0] += 1
                    return a @ x
                def callback(x):
                    steps[0] += 1
                op = LinearOperator(a.shape, matvec=multiply, dtype=dtype)
                pre = LinearOperator(a.shape, matvec=lambda x: x/a.diagonal(), dtype=dtype)
                x, status = cg(op, b[:, j], M=pre, rtol=rtol, atol=0., maxiter=1000, callback=callback)
                xs.append(x)
                counts.append(count[0])
                iterations.append(steps[0])
                statuses.append(int(status))
            x = np.column_stack(xs)
            true = np.linalg.norm(b.astype(np.float64)-a.astype(np.float64)@x.astype(np.float64), axis=0)/np.linalg.norm(b.astype(np.float64), axis=0)
            results.append({"dtype": np.dtype(dtype).name, "rtol": rtol,
                            "method": "scipy_jacobi_cg", "iterations_s_t": iterations,
                            "operator_calls_s_t": counts, "status_s_t": statuses,
                            "fresh_relative_residual_s_t": true.tolist(),
                            "independent_true_residual_gate": bool(np.all(true<=rtol))})
            y = np.zeros_like(b)
            yprev = y.copy()
            r = rhs.copy()
            theta, radius = dtype((high+low)/2), dtype((high-low)/2)
            rho_old = radius/theta
            checks, products = 0, 0
            reached = False
            for k in range(1, 1001):
                if k == 1:
                    new = y+r/theta
                else:
                    rho = dtype(1)/(dtype(2)*theta/radius-rho_old)
                    new = y+(rho*rho_old)*(y-yprev)+(dtype(2)*rho/radius)*r
                    rho_old = rho
                yprev, y = y, new
                r = rhs-s@y
                products += 1
                if k % 8 == 0:
                    checks += 1
                    residual = np.linalg.norm((r/invroot[:, None]).astype(np.float64), axis=0)/np.linalg.norm(b.astype(np.float64), axis=0)
                    if np.all(residual <= rtol):
                        reached = True
                        break
            x = invroot[:, None]*y
            true = np.linalg.norm(b.astype(np.float64)-a.astype(np.float64)@x.astype(np.float64), axis=0)/np.linalg.norm(b.astype(np.float64), axis=0)
            results.append({"dtype": np.dtype(dtype).name, "rtol": rtol,
                            "method": "chebyshev_padded_ritz_check8", "rounds": k,
                            "paired_operator_calls": products, "global_check_events": checks,
                            "reported_converged": reached, "fresh_relative_residual_s_t": true.tolist(),
                            "independent_true_residual_gate": bool(np.all(true<=rtol))})
    result = {"schema": "water3000-polynomial-screening-v1", "a_sha256": digest(apath),
              "vectors_sha256": digest(vpath), "script_sha256": digest(Path(__file__)),
              "interval_estimate_padded_not_certified": [low, high], "results": results,
              "limitations": ["Reconstructed candidate, not an exact LAMMPS export or MD trajectory.",
                  "Single cold-start input; no temporal prediction or time-to-solution result.",
                  "Ritz estimates padded 5% are not proven bounds or a deployable endpoint estimator.",
                  "SciPy CG checks a recursive residual; failures against fresh residual are retained.",
                  "CPU sparse FP32 ordering differs from WSE; stopping norms are accumulated in FP64.",
                  "No compiler, simulator, routing, physical-hardware or energy measurement.",
                  "Separate CG RHS counts and paired polynomial counts are work ledgers, not timing ratios."]}
    content = json.dumps(result, indent=2, allow_nan=False)
    with (HERE/"water_polynomial_results_v1.json").open("x", encoding="utf-8") as f:
        f.write(content+"\n")
    print(content)


if __name__ == "__main__":
    main()
