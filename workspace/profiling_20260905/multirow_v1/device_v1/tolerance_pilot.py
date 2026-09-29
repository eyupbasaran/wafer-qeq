"""Exactly four host-only cases: rtols 5e-6/1e-6 crossed with R1/R3.

This exploratory pilot preserves the frozen inputs, atol, iteration cap,
refresh interval, total charge, and chemistry limits. It changes only the
requested rtol and the declared local/mesh grouping in a private host module.
It performs no device action and makes no timing or novelty claim.
"""
from __future__ import annotations

import argparse
from dataclasses import asdict
from datetime import datetime, timezone
import json
from pathlib import Path

import numpy as np

import reference as ref
from host_numerics import evaluate

RTOLS = (5.0e-6, 1.0e-6)
REF_SHA256 = "90e73ef943d58913d31264661f6aba34fee23508256b3a5c51980b1f7399be9b"
EVALUATOR_SHA256 = "eb767b8a642d3669dacb7757916865ffe04523fb9eb058eae70f7cccfe1a4830"


def _partial_state(error):
    """Retain numerical state from a failed frozen solve; never retry it."""
    output, scalar_state = {}, {}
    traceback = error.__traceback__
    while traceback is not None:
        if traceback.tb_frame.f_code.co_name == "solve_ordered_f32":
            values = traceback.tb_frame.f_locals
            for name, value in values.items():
                if isinstance(value, np.ndarray) and value.dtype.kind in "buif":
                    output[name] = value.copy()
            for name in ("iteration", "synchronized_iterations", "lagrange"):
                if name in values:
                    value = values[name]
                    scalar_state[name] = value.item() if isinstance(value, np.generic) else value
        traceback = traceback.tb_next
    return output, scalar_state


def build_pilot(package_root=None):
    ref.require(ref.sha(Path(ref.__file__)) == REF_SHA256, "Frozen reference changed")
    ref.require(ref.sha(Path(__file__).with_name("host_numerics.py")) == EVALUATOR_SHA256,
                "Reviewed metric evaluator changed")
    frozen = ref.load_frozen_inputs(package_root)
    m1 = frozen.m1
    problem = m1.rounded_problem(frozen.prepared, total_charge=0.0)
    exact = m1.solve_kkt(problem)
    limits = asdict(m1.M1GateLimits())
    report = {
        "schema": "qeq-multirow-tolerance-pilot-v1", "created_utc": datetime.now(timezone.utc).isoformat(),
        "scope": "Exploratory host-only same-setting pilot; not original qualification, device performance, or novelty evidence.",
        "declared_rtols": list(RTOLS), "case_order": [], "cases": {}, "limits": limits,
        "fixed_settings": {"atol": float(np.float32(1.0e-7)), "max_iterations": 128,
                           "replace_interval": 8, "total_charge": 0.0},
        "additional_rtol_search_performed": False, "automatic_retry": False,
        "provenance": {"reference_sha256": REF_SHA256, "evaluator_sha256": EVALUATOR_SHA256,
                       "pilot_sha256": ref.sha(Path(__file__)), "packing_sha256": ref.PACKING_SHA256,
                       "source_pins": ref.SOURCE_PINS, "input_hashes": frozen.input_hashes,
                       "source_frame_sha256": ref.SOURCE_FRAME_SHA256},
    }
    arrays = {"rounded_kkt_q": exact.charges.copy(),
              "rounded_kkt_lambda": np.asarray(exact.lagrange_multiplier, np.float64)}
    for rtol_index, declared_rtol in enumerate(RTOLS):
        for layout in (ref.ONE_ROW, ref.THREE_ROWS):
            key = f"rtol-{declared_rtol:.0e}-R{layout.rows_per_pe}"
            prefix = f"t{rtol_index}_r{layout.rows_per_pe}_"
            report["case_order"].append(key)
            record = {"declared_rtol": declared_rtol, "rtol_fp32": float(np.float32(declared_rtol)),
                      "layout": asdict(layout), "attempts": 1}
            report["cases"][key] = record
            module = ref._module(frozen.package_root / ref.EXP / "m1_reference.py",
                                 f"tolerance_pilot_t{rtol_index}_r{layout.rows_per_pe}")
            module._mesh_sum = lambda rows, layout=layout: np.float32(ref.row_sum(np.asarray(rows, np.float32), layout))
            try:
                result = module.solve_ordered_f32(
                    frozen.prepared, rtol=float(np.float32(declared_rtol)), atol=float(np.float32(1.0e-7)),
                    max_iterations=128, replace_interval=8, total_charge=0.0)
            except Exception as error:
                partial, scalars = _partial_state(error)
                arrays.update({prefix + "partial_" + name: value for name, value in partial.items()})
                record.update({"status": "host-solve-failed", "error_type": type(error).__name__,
                               "error": str(error), "partial_scalar_state": scalars,
                               "preserved_partial_arrays": sorted(partial), "chemistry_gates_evaluated": False})
                continue
            q = result.charges.astype(np.float64)
            lagrange = float(result.lagrange_multiplier)
            metrics, stationarity, scale = evaluate(frozen, problem, exact, q, lagrange)
            gates = {name: {"observed": metrics[name], "limit": limit,
                            "passed": bool(np.isfinite(metrics[name]) and metrics[name] <= limit),
                            "fraction_of_limit": metrics[name] / limit}
                     for name, limit in limits.items()}
            try:
                accepted = m1.validate_candidate(frozen.prepared, result.charges, lagrange, total_charge=0.0)
            except m1.M1ReferenceError as error:
                ref.require(not all(gate["passed"] for gate in gates.values()), "Unexplained source gate rejection")
                acceptance = {"status": "failed", "error": str(error)}
            else:
                ref.require(asdict(accepted) == metrics and all(gate["passed"] for gate in gates.values()),
                            "Metric/source gate disagreement")
                acceptance = {"status": "passed"}
            fresh2 = np.asarray(result.fresh_residual2)
            threshold2 = np.asarray(result.threshold2)
            fresh_pass = bool(np.all(np.isfinite(fresh2)) and np.all(fresh2 <= threshold2))
            ref.require(fresh_pass, "Frozen solver returned without passing its residual gate")
            x64 = result.auxiliary.astype(np.float64)
            mathematical_residual = frozen.inputs["rhs"].astype(np.float64) - problem.hessian @ x64
            record.update({"status": "qualified-host-candidate" if acceptance["status"] == "passed" else "chemistry-rejected",
                           "stats": result.stats.tolist(), "iterations": list(result.iterations),
                           "synchronized_iterations": result.synchronized_iterations,
                           "replacement_counts": list(result.replacement_counts),
                           "metrics": metrics, "chemistry_gates": gates, "authoritative_acceptance": acceptance,
                           "chemistry_gates_evaluated": True, "fresh_residual_gate_passed": fresh_pass,
                           "fresh_residual2": fresh2.tolist(), "threshold2": threshold2.tolist(),
                           "true_fp64_aux_residual2": np.sum(mathematical_residual**2, axis=0).tolist(),
                           "lambda_fp32": lagrange, "backward_scale": scale,
                           "first_update_anchors": asdict(result.first_update)})
            raw = {"x": result.auxiliary, "q": result.charges, "metrics": result.metrics,
                   "stats": result.stats, "fresh_residual2": fresh2, "threshold2": threshold2,
                   "true_fp64_aux_residual": mathematical_residual, "stationarity": stationarity,
                   "lambda_fp32": np.asarray(result.lagrange_multiplier, np.float32)}
            arrays.update({prefix + name: value.copy() for name, value in raw.items()})
    ref.require(len(report["cases"]) == 4, "Pilot must contain exactly the four declared cases")
    ref.require({key + "_sha256": ref.array_sha(value) for key, value in frozen.inputs.items()} == ref.INPUT_HASHES,
                "A canonical input changed during host evaluation")
    passing = [rtol for rtol in RTOLS if all(
        report["cases"][f"rtol-{rtol:.0e}-R{rows}"]["status"] == "qualified-host-candidate" for rows in (1, 3))]
    report["common_passing_rtols"] = passing
    report["recommendation"] = {
        "rtol": passing[0] if passing else None,
        "basis": ("Least stringent of the two predeclared settings that passes every unchanged scientific gate for both mappings."
                  if passing else "Neither predeclared setting qualifies both mappings; no common setting is recommended."),
        "device_qualification_required": True, "speed_prediction": None,
        "changes_original_qualification": False,
    }
    report["status"] = "pilot-complete"
    return report, arrays


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--package-root", type=Path)
    parser.add_argument("--output-prefix", type=Path, default=Path(__file__).with_name("tolerance-pilot-v1"))
    args = parser.parse_args()
    prefix = args.output_prefix.absolute()
    json_path, npz_path = prefix.with_suffix(".json"), prefix.with_suffix(".npz")
    ref.require(not json_path.exists() and not npz_path.exists(), "Pilot output already exists; overwrite is prohibited")
    report, arrays = build_pilot(args.package_root)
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
                      "cases": {key: {"status": value["status"], "stats": value.get("stats"),
                                      "scaled_kkt_backward_error": value.get("metrics", {}).get("scaled_kkt_backward_error")}
                                for key, value in report["cases"].items()},
                      "recommendation": report["recommendation"]}, indent=2))


if __name__ == "__main__":
    main()
