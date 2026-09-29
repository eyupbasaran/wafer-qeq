"""Preserve host-only R1/R3 numerical qualification with unchanged limits.

FP64 reconstructions are diagnostic counterfactuals. They do not replace the
FP32 candidate or relax any acceptance limit. No device/runtime is invoked.
"""
from __future__ import annotations

import argparse
from dataclasses import asdict
from datetime import datetime, timezone
import json
from pathlib import Path

import numpy as np

import reference as ref


def evaluate(frozen, problem, exact, q, lagrange):
    """Same metric formulas as pinned M1.validate_candidate, without a threshold override."""
    m1 = frozen.m1
    stationarity = problem.hessian @ q + problem.electronegativity + lagrange
    scale = (float(np.linalg.norm(problem.hessian, ord=np.inf)) * float(np.linalg.norm(q, ord=np.inf))
             + float(np.linalg.norm(problem.electronegativity, ord=np.inf)) + abs(lagrange))
    delta = q - exact.charges
    source = frozen.prepared.trajectory.frames[frozen.prepared.frame_index].source_charges
    metrics = {
        "charge_max_error_vs_rounded_kkt": float(np.max(np.abs(delta))),
        "charge_rmse_vs_rounded_kkt": float(np.sqrt(np.mean(delta * delta))),
        "charge_max_error_vs_source": float(np.max(np.abs(q - source))),
        "neutrality_error": abs(float(np.sum(q) - problem.total_charge)),
        "stationarity_inf": float(np.linalg.norm(stationarity, ord=np.inf)),
        "scaled_kkt_backward_error": float(np.linalg.norm(stationarity, ord=np.inf)) / max(scale, np.finfo(np.float64).tiny),
        "energy_error_vs_rounded_kkt": abs(m1.energy(problem, q) - m1.energy(problem, exact.charges)),
        "dipole_error_vs_rounded_kkt": float(np.linalg.norm(delta @ problem.positions)),
    }
    return metrics, stationarity, scale


def build_report(package_root=None):
    frozen = ref.load_frozen_inputs(package_root)
    m1 = frozen.m1
    problem = m1.rounded_problem(frozen.prepared, total_charge=0.0)
    exact = m1.solve_kkt(problem)
    limits = asdict(m1.M1GateLimits())
    rhs64 = frozen.inputs["rhs"].astype(np.float64)
    report = {
        "schema": "qeq-multirow-host-numerics-v1",
        "created_utc": datetime.now(timezone.utc).isoformat(),
        "scope": "Host-only predictions at the unchanged current tolerances; no device execution or performance claim.",
        "settings": {"rtol": float(np.float32(ref.RTOL)), "atol": float(np.float32(ref.ATOL)),
                     "max_iterations": ref.MAX_ITERATIONS, "replace_interval": ref.REPLACE_INTERVAL,
                     "total_charge": 0.0},
        "limits": limits, "layouts": {},
        "provenance": {"reference_sha256": ref.sha(Path(ref.__file__)),
                       "host_numerics_sha256": ref.sha(Path(__file__)),
                       "packing_sha256": ref.PACKING_SHA256, "frozen_source_pins": ref.SOURCE_PINS,
                       "input_hashes": frozen.input_hashes, "source_frame_sha256": ref.SOURCE_FRAME_SHA256},
        "counterfactual_policy": "FP64 q/lambda reconstruction is diagnostic only; acceptance always uses the unmodified FP32 candidate and unchanged M1 limits.",
    }
    arrays = {"rounded_kkt_q": exact.charges.copy(),
              "rounded_kkt_lambda": np.asarray(exact.lagrange_multiplier, np.float64)}
    for layout in (ref.ONE_ROW, ref.THREE_ROWS):
        oracle = ref.solve_reference(frozen, layout)
        result = oracle["result"]
        x = result.auxiliary.astype(np.float64)
        q = result.charges.astype(np.float64)
        lagrange = float(result.lagrange_multiplier)
        metrics, stationarity, scale = evaluate(frozen, problem, exact, q, lagrange)
        failed = {key: {"observed": metrics[key], "limit": limit, "ratio": metrics[key] / limit}
                  for key, limit in limits.items() if not np.isfinite(metrics[key]) or metrics[key] > limit}
        # Independently execute the unchanged authoritative acceptance function.
        try:
            gate_report = m1.validate_candidate(frozen.prepared, result.charges, lagrange, total_charge=0.0)
        except m1.M1ReferenceError as error:
            ref.require(bool(failed), "Authoritative chemistry gate failed without a reported failed metric")
            acceptance = {"status": "failed", "error": str(error)}
        else:
            ref.require(not failed and asdict(gate_report) == metrics, "Independent metric formulas differ from the source validator")
            acceptance = {"status": "passed"}
        residual64 = rhs64 - problem.hessian @ x
        lambda64 = float(np.sum(x[:, 0]) / np.sum(x[:, 1]))
        q64_at_lambda32 = x[:, 0] - lagrange * x[:, 1]
        q64_at_lambda64 = x[:, 0] - lambda64 * x[:, 1]
        diagnostic32, stationarity32, _ = evaluate(frozen, problem, exact, q64_at_lambda32, lagrange)
        diagnostic64, _, _ = evaluate(frozen, problem, exact, q64_at_lambda64, lambda64)
        r_s = residual64[:, 0]
        lambda_r_t = lagrange * residual64[:, 1]
        linear_part = -r_s + lambda_r_t
        q_rounding_part = problem.hessian @ (q - q64_at_lambda32)
        worst = int(np.argmax(np.abs(stationarity)))
        key = f"R{layout.rows_per_pe}"
        report["layouts"][key] = {
            "layout": asdict(layout), "stats": result.stats.tolist(), "metrics": metrics,
            "acceptance": acceptance, "failed_gates": failed,
            "fresh_residual2_ordered_fp32": list(result.fresh_residual2),
            "threshold2_ordered_fp32": list(result.threshold2),
            "fresh_residual_gate_passed": bool(np.all(np.asarray(result.fresh_residual2) <= result.threshold2)),
            "true_fp64_aux_residual2": np.sum(residual64 * residual64, axis=0).tolist(),
            "lambda_fp32": lagrange, "lambda_from_same_x_fp64_sums": lambda64,
            "lambda_difference": lambda64 - lagrange,
            "lambda_vs_fp64_kkt": lagrange - float(exact.lagrange_multiplier),
            "worst_stationarity_row": worst, "signed_worst_stationarity": float(stationarity[worst]),
            "backward_scale": scale,
            "diagnostic_only_fp64_charge_reconstruction": {
                "same_x_lambda32": diagnostic32, "same_x_lambda64": diagnostic64},
            "stationarity_decomposition": {
                "r_s_inf": float(np.max(np.abs(r_s))), "lambda_r_t_inf": float(np.max(np.abs(lambda_r_t))),
                "linear_residual_contribution_inf": float(np.max(np.abs(linear_part))),
                "charge_rounding_contribution_inf": float(np.max(np.abs(q_rounding_part))),
                "fp64_identity_error_inf": float(np.max(np.abs(stationarity32 - linear_part))),
                "full_decomposition_error_inf": float(np.max(np.abs(stationarity - linear_part - q_rounding_part))),
                "at_worst_row": {"minus_r_s": -float(r_s[worst]), "lambda_r_t": float(lambda_r_t[worst]),
                                 "charge_rounding": float(q_rounding_part[worst])}},
        }
        prefix = key.lower() + "_"
        saved = {"x": result.auxiliary, "q": result.charges, "metrics": result.metrics, "stats": result.stats,
                 "p_trace": oracle["p_trace"], "ap_trace": oracle["ap_trace"],
                 "final_residual": oracle["final_state"]["residual"], "final_z": oracle["final_state"]["z"],
                 "host_return_direction": oracle["final_state"]["p"], "final_Ap": oracle["final_state"]["ap"],
                 "true_fp64_aux_residual": residual64, "stationarity_fp32_candidate": stationarity,
                 "q_fp64_same_lambda": q64_at_lambda32, "q_fp64_fp64_lambda": q64_at_lambda64,
                 "stationarity_linear_residual_part": linear_part, "stationarity_charge_rounding_part": q_rounding_part}
        arrays.update({prefix + name: value.copy() for name, value in saved.items()})
    report["all_layouts_full_science_qualified"] = all(v["acceptance"]["status"] == "passed" for v in report["layouts"].values())
    report["status"] = "all-layouts-qualified" if report["all_layouts_full_science_qualified"] else "full-science-gate-failed"
    return report, arrays


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--package-root", type=Path)
    parser.add_argument("--output-prefix", type=Path, default=Path(__file__).with_name("host-numerics-v1"))
    args = parser.parse_args()
    prefix = args.output_prefix.absolute()
    json_path, npz_path = prefix.with_suffix(".json"), prefix.with_suffix(".npz")
    ref.require(not json_path.exists() and not npz_path.exists(), "Output exists; host evidence is exclusive")
    report, arrays = build_report(args.package_root)
    with npz_path.open("xb") as stream:
        np.savez_compressed(stream, **arrays)
    report["arrays"] = {name: {"shape": list(value.shape), "dtype": value.dtype.name, "sha256": ref.array_sha(value)}
                        for name, value in arrays.items()}
    report["npz_sha256"] = ref.sha(npz_path)
    with json_path.open("x", encoding="utf-8") as stream:
        json.dump(report, stream, indent=2, sort_keys=True)
        stream.write("\n")
    print(json.dumps({"status": report["status"], "json": str(json_path), "json_sha256": ref.sha(json_path),
                      "npz": str(npz_path), "npz_sha256": report["npz_sha256"],
                      "acceptance": {key: value["acceptance"] for key, value in report["layouts"].items()}}, indent=2))


if __name__ == "__main__":
    main()
