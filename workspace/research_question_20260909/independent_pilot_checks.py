"""Bounded audit of host-screening evidence; no device or remote execution."""
import hashlib
import importlib.util
import json
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


class CountedMatrix(np.ndarray):
    def __new__(cls, data):
        obj = np.asarray(data).view(cls)
        obj.calls = []
        return obj

    def __array_finalize__(self, obj):
        self.calls = getattr(obj, "calls", None)

    def __matmul__(self, other):
        self.calls.append((tuple(self.shape), tuple(other.shape)))
        return np.asarray(self) @ np.asarray(other)


def main():
    script = HERE / "polynomial_pilot.py"
    evidence = HERE / "polynomial_results_v2.json"
    before = {p.name: digest(p) for p in (script, evidence)}
    spec = importlib.util.spec_from_file_location("polynomial_screening", script)
    pilot = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(pilot)
    results = json.loads(evidence.read_text())
    assert results["script_sha256"] == before[script.name]
    with np.load(pilot.DATA / "arrays.npz", allow_pickle=False) as data:
        h = data["hessian"].copy()
    assert digest(pilot.DATA / "arrays.npz") == results["input_sha256"]

    # Independent expected trajectory from the diagonalized error polynomial,
    # with nonzero initial guesses and nontrivial Jacobi normalization.
    rng = np.random.default_rng(6911)
    checked_states = 0
    largest_error = 0.0
    actual_count_cases = []
    for n in (3, 5, 8, 11):
        r = rng.normal(size=(n, n))
        a = r.T @ r + .8 * np.eye(n)
        b = rng.normal(size=(n, 2))
        x0 = rng.normal(size=(n, 2))
        root = np.sqrt(np.diag(a))
        s = a / root[:, None] / root[None, :]
        ev, v = np.linalg.eigh(s)
        lo, hi = .99 * ev[0], 1.01 * ev[-1]
        _, info = pilot.cheby(a, b, x0, (lo, hi), 0., cap=20, states=True)
        ys = root[:, None] * np.linalg.solve(a, b)
        e0 = root[:, None] * x0 - ys
        middle, rad = (hi+lo)/2, (hi-lo)/2
        for k, got in enumerate(info["states"]):
            coeff = np.zeros(k+1)
            coeff[k] = 1
            f = np.polynomial.chebyshev.chebval((middle-ev)/rad, coeff)
            f /= np.polynomial.chebyshev.chebval(middle/rad, coeff)
            expected = ys + v @ (f[:, None] * (v.T @ e0))
            err = float(np.max(np.abs(np.asarray(got)-expected)))
            largest_error = max(largest_error, err)
            np.testing.assert_allclose(got, expected, atol=2e-12, rtol=2e-12)
            checked_states += 1
        for method, refresh in (("pcg", None), ("pcg", 8), ("cheby", None)):
            counted = CountedMatrix(a)
            if method == "pcg":
                _, out = pilot.pcg(counted, b, x0, 5e-6, refresh)
            else:
                _, out = pilot.cheby(counted, b, x0, (lo, hi), 5e-6)
            actual = len(counted.calls)
            assert out["paired_matvecs"] == actual
            actual_count_cases.append({"n": n, "method": method,
                                       "refresh": refresh, "actual": actual,
                                       "reported": out["paired_matvecs"]})

    frame_records = 0
    for o in results["outcomes"]:
        fs = o["frames"]
        assert o["sum_rounds"] == sum(f["rounds"] for f in fs)
        assert o["sum_paired_matvecs"] == sum(f["paired_matvecs"] for f in fs)
        assert o["steady_frames4_15_rounds"] == sum(f["rounds"] for f in fs[4:])
        assert o["steady_frames4_15_paired_matvecs"] == sum(f["paired_matvecs"] for f in fs[4:])
        assert o["fresh_gate_failures"] == [f["frame"] for f in fs if not f["fresh_fp64_aux_gate"]]
        assert o["kkt_gate_failures"] == [f["frame"] for f in fs if not f["screening_kkt_5e_6_gate"]]
        for f in fs:
            if o["method"].startswith("pcg"):
                assert f["paired_matvecs"] == f["rounds"] + f["fresh_residual_checks"]
            elif f["status"] != "invalid_interval":
                assert f["paired_matvecs"] == f["rounds"] + 1
            frame_records += 1

    spectral_audits = []
    for dtype in (np.float64, np.float32):
        ss = []
        for a in h.astype(dtype):
            invroot = dtype(1) / np.sqrt(np.diag(a))
            ss.append(invroot[:, None] * a * invroot[None, :])
        asym = max(float(np.max(np.abs(s-s.T))) for s in ss)
        e0 = np.linalg.eigvalsh(ss[0].astype(np.float64))
        for frame, s in enumerate(ss):
            delta = np.max(np.sum(np.abs(s.astype(np.float64)-ss[0].astype(np.float64)), axis=1))
            rec = next(t for t in results["spectral"] if t["dtype"] == np.dtype(dtype).name and t["frame"] == frame)
            np.testing.assert_allclose(rec["delta_from_zero_inf_norm"], delta, atol=1e-14)
            np.testing.assert_allclose(rec["causal_lower"], .999*e0[0]-delta, atol=1e-14)
            np.testing.assert_allclose(rec["causal_upper"], 1.001*e0[-1]+delta, atol=1e-14)
        failing = [r["frame"] for r in results["spectral"] if r["dtype"] == np.dtype(dtype).name and r["causal_lower"] <= 0]
        spectral_audits.append({"dtype": np.dtype(dtype).name,
                                "max_scaled_matrix_asymmetry": asym,
                                "first_nonpositive_causal_lower": min(failing)})

    selected = {o["method"]: o for o in results["outcomes"] if o["dtype"] == "float32" and o["start"] == "native_four_history"}
    report = {"status": "PASS_WITH_CAVEATS", "inputs": before,
              "polynomial_state_checks": checked_states,
              "max_error_against_independent_polynomial": largest_error,
              "instrumented_matvec_count_cases": actual_count_cases,
              "aggregate_frame_records_checked": frame_records,
              "spectral_recalculations": spectral_audits,
              "fp32_predictor_key_counts": {k: {s: o[s] for s in ("sum_paired_matvecs", "steady_frames4_15_paired_matvecs", "fresh_gate_failures", "kkt_gate_failures")} for k,o in selected.items()},
              "caveats": ["Host operation/numerical screening only; no cycle/performance result.",
                          "Scaled FP32 matrix is only approximately symmetric; eigvalsh and endpoint padding are not a formal certificate.",
                          "Each solver uses its own history; zero-padded startup and frames4..15 must both be reported.",
                          "Invalid causal frames skip work and enter unqualified predictor values into history; zero counts are failures, not speedups.",
                          "Final charge reconstruction and norm diagnostics are host FP64, not the device arithmetic path."]}
    assert before == {p.name: digest(p) for p in (script, evidence)}
    out = HERE / "independent_pilot_checks_v1.json"
    serialized = json.dumps(report, indent=2, allow_nan=False)
    with out.open("x", encoding="utf-8") as f:
        f.write(serialized + "\n")
    print(serialized)


if __name__ == "__main__":
    main()
