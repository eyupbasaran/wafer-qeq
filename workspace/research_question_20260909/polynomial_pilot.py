"""Local screening of polynomial epochs, not WSE timing or new algorithm evidence.

Run with -B. Outputs are exclusive; existing inputs and evidence are not edited.
First-kind Chebyshev recurrence is checked against its scalar error polynomial.
Dense eigensolves are feasibility oracles, not deployable spectral certificates.
"""
from __future__ import annotations

import hashlib
import json
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
HERE = Path(__file__).resolve().parent
DATA = ROOT / "wafer-qeq/data/generated/lammps-reaxff-cho105-exact-v1"


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def predictor(history, n, dtype):
    zero = np.zeros((n, 2), dtype=dtype)
    h = [history[-1-j] if j < len(history) else zero for j in range(4)]
    x = zero.copy()
    x[:, 0] = 4 * (h[0][:, 0] + h[2][:, 0]) - (6 * h[1][:, 0] + h[3][:, 0])
    x[:, 1] = h[2][:, 1] + 3 * (h[0][:, 1] - h[1][:, 1])
    return x


def norms(x):
    # The local screening uses FP64 norm accumulation for stopping. This must
    # not be represented as a qualified FP32 device convergence policy.
    return np.linalg.norm(np.asarray(x, dtype=np.float64), axis=0)


def pcg(a, b, x, rtol, refresh, cap=1000):
    dtype = a.dtype.type
    x = x.copy()
    r = b - a @ x
    matvec = 1
    inv = dtype(1) / np.diag(a)
    z = inv[:, None] * r
    p = z.copy()
    rho = np.sum(r * z, axis=0)
    target = rtol * norms(b)
    converged = norms(r) <= target
    rounds = 0
    fresh_checks = 1
    for k in range(1, cap + 1):
        active = ~converged
        if not np.any(active):
            break
        p[:, ~active] = 0
        ap = a @ p
        matvec += 1
        den = np.sum(p * ap, axis=0)
        if np.any(den[active] <= 0) or not np.all(np.isfinite(den)):
            return x, {"status": "breakdown", "rounds": rounds, "paired_matvecs": matvec}
        alpha = np.zeros(2, dtype=dtype)
        alpha[active] = rho[active] / den[active]
        x[:, active] += p[:, active] * alpha[active]
        r[:, active] -= ap[:, active] * alpha[active]
        rounds = k
        candidate = active & (norms(r) <= target)
        replaced = candidate.copy()
        if refresh is not None and k % refresh == 0:
            replaced |= active
        if np.any(replaced):
            true_r = b - a @ x
            matvec += 1
            fresh_checks += 1
            r[:, replaced] = true_r[:, replaced]
        converged |= active & (norms(r) <= target)
        if np.all(converged):
            break
        z = inv[:, None] * r
        rho_new = np.sum(r * z, axis=0)
        cont = ~converged & ~replaced
        restart = ~converged & replaced
        beta = np.zeros(2, dtype=dtype)
        beta[cont] = rho_new[cont] / rho[cont]
        p[:, cont] = z[:, cont] + p[:, cont] * beta[cont]
        p[:, restart] = z[:, restart]
        rho = rho_new
    return x, {"status": "converged" if np.all(converged) else "cap",
               "rounds": rounds, "paired_matvecs": matvec,
               "fresh_residual_checks": fresh_checks,
               "check_policy": "recursive norm each update; true residual before acceptance"}


def cheby(a, b, x, interval, rtol, check_every=8, cap=1000, states=False):
    dtype = a.dtype.type
    low, high = interval
    if not 0 < low <= high:
        return x.copy(), {"status": "invalid_interval", "rounds": 0, "paired_matvecs": 0}
    invroot = dtype(1) / np.sqrt(np.diag(a))
    s = invroot[:, None] * a * invroot[None, :]
    scaled_b = invroot[:, None] * b
    y = x / invroot[:, None]
    yprev = y.copy()
    r = scaled_b - s @ y
    target = rtol * norms(b)
    # Transform the residual back to the original physical auxiliary equations.
    def passed(rr):
        return np.all(norms(rr / invroot[:, None]) <= target)
    matvec, checks = 1, 1
    out_states = [y.copy()]
    if passed(r):
        return x.copy(), {"status": "converged", "rounds": 0,
                          "paired_matvecs": matvec, "global_check_events": checks}
    theta = dtype((high + low) / 2)
    radius = dtype((high - low) / 2)
    rho_old = radius / theta
    status = "cap"
    for k in range(1, cap + 1):
        if k == 1 or radius == 0:
            ynew = y + r / theta
        else:
            sigma = theta / radius
            rho = dtype(1) / (dtype(2) * sigma - rho_old)
            ynew = y + (rho * rho_old) * (y - yprev) + (dtype(2) * rho / radius) * r
            rho_old = rho
        yprev, y = y, ynew
        r = scaled_b - s @ y
        matvec += 1
        if states:
            out_states.append(y.copy())
        if not np.all(np.isfinite(y)):
            status = "nonfinite"
            break
        if k % check_every == 0 or k == cap:
            checks += 1
            if passed(r):
                status = "converged"
                break
    info = {"status": status, "rounds": k, "paired_matvecs": matvec,
            "global_check_events": checks, "interval": list(map(float, interval))}
    if states:
        info["states"] = out_states
    return invroot[:, None] * y, info


def test_recurrence():
    # Unit diagonal SPD with spectrum 0.2,1,1.8. Verify the exact Chebyshev
    # residual/error polynomial, not a second copy of the same recurrence.
    a = np.array([[1., .8, 0.], [.8, 1., 0.], [0., 0., 1.]])
    b = np.column_stack(([1., 2., 3.], [-2., 1., .5]))
    xstar = np.linalg.solve(a, b)
    vals, vecs = np.linalg.eigh(a)
    x, info = cheby(a, b, np.zeros_like(b), (.2, 1.8), 0., cap=12, states=True)
    for k, y in enumerate(info["states"]):
        coeff = np.zeros(k + 1)
        coeff[-1] = 1
        pol = np.polynomial.chebyshev.chebval((1-vals)/.8, coeff)
        denom = np.polynomial.chebyshev.chebval(1/.8, coeff)
        expected = xstar + vecs @ ((pol/denom)[:, None] * (vecs.T @ -xstar))
        np.testing.assert_allclose(y, expected, rtol=1e-12, atol=1e-12)
    diag = np.diag([2., 4., 8.])
    x, info = cheby(diag, b, np.zeros_like(b), (1., 1.), 1e-12, check_every=1)
    np.testing.assert_allclose(diag @ x, b, atol=1e-12)
    assert info["rounds"] == 1
    _, bad = cheby(a, b, np.zeros_like(b), (-.1, 2.), 1e-6)
    assert bad["status"] == "invalid_interval"
    return {"error_polynomial_states_checked": 13, "scalar_operator_checked": True,
            "nonpositive_interval_rejected": True}


def metrics(a, b, x, charge):
    a, b, x = (np.asarray(t, dtype=np.float64) for t in (a, b, x))
    if not np.all(np.isfinite(x)) or np.sum(x[:, 1]) == 0:
        return {"max_true_relative_aux_residual": None,
                "max_charge_error_vs_kkt": None,
                "charge_conservation_abs": None,
                "scaled_kkt_backward_error": None}
    lam = (np.sum(x[:, 0]) - charge) / np.sum(x[:, 1])
    q = x[:, 0] - lam*x[:, 1]
    n = len(a)
    kkt = np.zeros((n+1, n+1))
    kkt[:n, :n] = a
    kkt[n, :n] = 1
    kkt[:n, n] = 1
    reference = np.linalg.solve(kkt, np.r_[b[:, 0], charge])
    grad = a @ q - b[:, 0] + lam
    scale = np.linalg.norm(a, np.inf)*np.linalg.norm(q, np.inf) + np.linalg.norm(b[:, 0], np.inf) + abs(lam)
    return {"max_true_relative_aux_residual": float(np.max(norms(b-a@x)/norms(b))),
            "max_charge_error_vs_kkt": float(np.max(abs(q-reference[:n]))),
            "charge_conservation_abs": float(abs(np.sum(q)-charge)),
            "scaled_kkt_backward_error": float(np.linalg.norm(grad, np.inf)/scale)}


def main():
    tests = test_recurrence()
    path = DATA / "arrays.npz"
    before = sha(path)
    assert before == "1303dd841cb78e24ce14300e4df5a538e0df7814da482f3f78cc1ebfe507ef83"
    with np.load(path, allow_pickle=False) as f:
        hs = f["hessian"].copy()
        chi = f["electronegativity"].copy()
        charges = f["total_charge"].copy()
    assert hs.shape == (16, 105, 105)
    outcomes, spectral = [], []
    for dtype in (np.float64, np.float32):
        rounded_h = hs.astype(dtype)
        scaled = []
        for a in rounded_h:
            invroot = dtype(1) / np.sqrt(np.diag(a))
            scaled.append(invroot[:, None] * a * invroot[None, :])
        # Test uses dense spectral oracles; tiny padding is numerical precaution,
        # not rigorous interval arithmetic or a scalable endpoint method.
        extrema = [np.linalg.eigvalsh(s.astype(np.float64)) for s in scaled]
        deltas = [float(np.max(np.sum(abs(s.astype(np.float64)-scaled[0].astype(np.float64)), axis=1))) for s in scaled]
        for i, (s, ev, delta) in enumerate(zip(scaled, extrema, deltas)):
            radius = np.sum(abs(s.astype(np.float64)), axis=1)-np.diag(s)
            spectral.append({"dtype": np.dtype(dtype).name, "frame": i,
                             "eigen_min_dense_oracle": float(ev[0]),
                             "eigen_max_dense_oracle": float(ev[-1]),
                             "delta_from_zero_inf_norm": delta,
                             "causal_lower": float(extrema[0][0]*.999-delta),
                             "causal_upper": float(extrema[0][-1]*1.001+delta),
                             "gershgorin_lower": float(np.min(np.diag(s)-radius))})
        rtols = (5e-6, 1e-10) if dtype == np.float64 else (5e-6,)
        for rtol in rtols:
            for start in ("cold", "native_four_history"):
                for method in ("pcg_refresh8", "pcg_no_periodic_refresh", "cheby_oracle8", "cheby_causal8"):
                    hist, frames = [], []
                    for i, a in enumerate(rounded_h):
                        b = np.column_stack((-chi[i], np.ones(len(a)))).astype(dtype)
                        init = np.zeros_like(b) if start == "cold" else predictor(hist, len(a), dtype)
                        if method.startswith("pcg"):
                            x, info = pcg(a, b, init, rtol, 8 if method == "pcg_refresh8" else None)
                        else:
                            if method == "cheby_oracle8":
                                interval = (float(extrema[i][0]*.999), float(extrema[i][-1]*1.001))
                            else:
                                interval = (float(extrema[0][0]*.999-deltas[i]), float(extrema[0][-1]*1.001+deltas[i]))
                            x, info = cheby(a, b, init, interval, rtol)
                        hist.append(x.copy())
                        met = metrics(a, b, x, charges[i])
                        frames.append({"frame": i, **info, **met,
                                       "fresh_fp64_aux_gate": met["max_true_relative_aux_residual"] is not None and met["max_true_relative_aux_residual"] <= rtol,
                                       "screening_kkt_5e_6_gate": met["scaled_kkt_backward_error"] is not None and met["scaled_kkt_backward_error"] <= 5e-6})
                    outcomes.append({"dtype": np.dtype(dtype).name, "rtol": rtol,
                                     "start": start, "method": method,
                                     "sum_rounds": sum(f["rounds"] for f in frames),
                                     "sum_paired_matvecs": sum(f["paired_matvecs"] for f in frames),
                                     "steady_frames4_15_rounds": sum(f["rounds"] for f in frames[4:]),
                                     "steady_frames4_15_paired_matvecs": sum(f["paired_matvecs"] for f in frames[4:]),
                                     "all_reported_converged": all(f["status"] == "converged" for f in frames),
                                     "fresh_gate_failures": [f["frame"] for f in frames if not f["fresh_fp64_aux_gate"]],
                                     "kkt_gate_failures": [f["frame"] for f in frames if not f["screening_kkt_5e_6_gate"]],
                                     "frames": frames})
    assert sha(path) == before
    result = {"schema": "polynomial-qeq-host-screening-v2", "tests": tests,
              "input_sha256": before, "script_sha256": sha(Path(__file__)),
              "numpy_version": np.__version__, "spectral": spectral, "outcomes": outcomes,
              "limitations": [
                  "One 105-atom trajectory; dense CPU BLAS differs from WSE arithmetic and routing.",
                  "Dense eigenvalues are feasibility controls, not scalable or formal spectral certificates.",
                  "Initial bounds use frame zero only; drift uses current versus frame-zero H, never future H.",
                  "FP32 host norm accumulation/stopping is FP64; it is not a device convergence implementation.",
                  "No simulator timing, no implementation of an adaptive selection policy, no novelty claim.",
                  "Paired matvec counts include initial and refresh/check applications; operation counts are not elapsed time.",
                  "Charge reconstruction/oracle metrics are FP64 host diagnostics; not final FP32 WSE chemistry qualification.",
                  "Failed stopping/gates are retained; no threshold is relaxed in response to results."]}
    serialized = json.dumps(result, indent=2, allow_nan=False)
    with (HERE / "polynomial_results_v2.json").open("x", encoding="utf-8") as f:
        f.write(serialized + "\n")
    print(json.dumps({"tests": tests, "spectrum_first_last": [spectral[0], spectral[15]],
                      "outcomes": [{k:v for k,v in r.items() if k != "frames"} for r in outcomes]}, indent=2))


if __name__ == "__main__":
    main()
