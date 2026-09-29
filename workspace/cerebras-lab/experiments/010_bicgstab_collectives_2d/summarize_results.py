#!/usr/bin/env python3

"""Summarize and validate matched Experiment 010 backend records."""

from __future__ import annotations

import argparse
import csv
import hashlib
import json
import math
import re
import struct
from pathlib import Path


FLOAT_FIELDS = {
    "collective_probe_expected": r"^collective_probe_expected = (.+)$",
    "collective_probe_min": r"^collective_probe_min = (.+)$",
    "collective_probe_max": r"^collective_probe_max = (.+)$",
    "recursive_residual_squared": r"^recursive_residual_squared = (.+)$",
    "recursive_residual_l2": r"^recursive_residual_l2 = (.+)$",
    "recursive_relative_residual_l2": r"^recursive_relative_residual_l2 = (.+)$",
    "fresh_residual_l2": r"^fresh_residual_l2 = (.+)$",
    "fresh_relative_residual_l2": r"^fresh_relative_residual_l2 = (.+)$",
    "fresh_residual_linf": r"^fresh_residual_linf = (.+)$",
    "relative_backward_error": r"^relative_backward_error = (.+)$",
    "float64_solution_error_linf": r"^float64_solution_error_linf = (.+)$",
    "host_wse_linf_discrepancy": r"^host_wse_linf_discrepancy = (.+)$",
    "device_runtime_us": r"^time_send = (.+) us$",
}


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser()
    parser.add_argument("--experiment-dir", required=True, type=Path)
    return parser.parse_args()


def one(pattern: str, text: str, label: str) -> str:
    values = re.findall(pattern, text, flags=re.MULTILINE)
    if len(values) != 1:
        raise ValueError(f"expected one {label}, found {len(values)}")
    return values[0]


def parse_record(path: Path) -> dict[str, object]:
    metadata = json.loads((path / "metadata.json").read_text(encoding="utf-8"))
    text = (path / "run.log").read_text(encoding="utf-8", errors="replace")
    row: dict[str, object] = dict(metadata)
    row["success_count"] = len(re.findall(r"^SUCCESS!$", text, re.MULTILINE))
    row["collective_probe_pass"] = (
        one(r"^collective_probe_pass = (True|False)$", text, "probe status")
        == "True"
    )
    row["iterations"] = int(one(r"^wse_iterations = ([0-9]+)$", text, "iterations"))
    row["device_cycles"] = int(
        one(r"^cycles_send = ([0-9]+) cycles$", text, "device cycles")
    )
    row["solution_sha256"] = one(
        r"^solution_sha256 = ([0-9a-f]{64})$", text, "solution SHA-256"
    )
    for field, pattern in FLOAT_FIELDS.items():
        row[field] = float(one(pattern, text, field))
    row["timed_reductions"] = 1 + 5 * int(row["iterations"])
    row["timed_spmvs"] = 1 + 2 * int(row["iterations"])
    row["timed_vector_update_passes"] = 6 * int(row["iterations"])
    return row


def solution(path: Path) -> list[float]:
    raw = (path / "solution.f32le").read_bytes()
    if len(raw) % 4:
        raise ValueError(f"invalid float32 solution byte count: {len(raw)}")
    return [value[0] for value in struct.iter_unpack("<f", raw)]


def fmt(value: object) -> str:
    if isinstance(value, float):
        return f"{value:.9g}"
    return str(value)


def write_csv(path: Path, fields: list[str], rows: list[dict[str, object]]) -> None:
    with path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=fields, extrasaction="ignore")
        writer.writeheader()
        writer.writerows(rows)


def write_backend_markdown(path: Path, rows: list[dict[str, object]]) -> None:
    lines = [
        "# Backend records",
        "",
        "| Case | Backend | Iter | Cycles | Runtime (us) | Fresh rel. residual | Backward error | Probe |",
        "|---|---|---:|---:|---:|---:|---:|---|",
    ]
    for row in rows:
        lines.append(
            "| {case_id} | {backend} | {iterations} | {device_cycles} | "
            "{device_runtime_us:.3f} | {fresh_relative_residual_l2:.3e} | "
            "{relative_backward_error:.3e} | {collective_probe_pass} |".format(**row)
        )
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def write_pair_markdown(path: Path, rows: list[dict[str, object]]) -> None:
    lines = [
        "# Paired collective-backend comparison",
        "",
        "A speedup above 1 means `collectives_2d` was faster. All ratios use device cycles.",
        "",
        "| Case | Iter | SDK cycles | collectives_2d cycles | c2d / SDK | SDK / c2d speedup | Cross-solution L∞ | Valid |",
        "|---|---:|---:|---:|---:|---:|---:|---|",
    ]
    for row in rows:
        lines.append(
            "| {case_id} | {sdk_iterations} | {sdk_device_cycles} | "
            "{collectives_2d_device_cycles} | "
            "{collectives_2d_over_sdk_cycle_ratio:.4f} | "
            "{sdk_over_collectives_2d_speedup:.4f} | "
            "{cross_backend_solution_linf:.3e} | "
            "{backend_speed_comparison_valid} |".format(**row)
        )
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def main() -> None:
    args = parse_args()
    root = args.experiment_dir.resolve()
    results = root / "results"
    contract = json.loads(
        (root / "input_problem_contract.json").read_text(encoding="utf-8")
    )
    expected = {row["case_id"]: row for row in contract["records"]}

    records: list[dict[str, object]] = []
    record_paths: dict[tuple[str, str], Path] = {}
    errors: list[str] = []
    for metadata_path in sorted(results.glob("*/*/*/metadata.json")):
        backend_path = metadata_path.parent
        backend = backend_path.name
        if backend not in {"sdk_allreduce", "collectives_2d"}:
            continue
        try:
            row = parse_record(backend_path)
        except (OSError, ValueError, json.JSONDecodeError) as exc:
            errors.append(f"{backend_path}: {exc}")
            continue
        key = (str(row["case_id"]), str(row["backend"]))
        if key in record_paths:
            errors.append(f"duplicate successful-record key: {key}")
        record_paths[key] = backend_path
        records.append(row)

    records.sort(key=lambda row: (int(row["z_dim"]), str(row["backend"])))
    for case_id in expected:
        for backend in ("sdk_allreduce", "collectives_2d"):
            if (case_id, backend) not in record_paths:
                errors.append(f"missing record: {case_id}/{backend}")

    for row in records:
        label = f"{row['case_id']}/{row['backend']}"
        oracle = expected.get(str(row["case_id"]))
        if oracle is None:
            errors.append(f"unexpected case: {label}")
            continue
        checks = {
            "exit code": int(row["exit_code"]) == 0,
            "one SUCCESS": int(row["success_count"]) == 1,
            "fingerprint": row["problem_fingerprint_sha256"]
            == oracle["problem_fingerprint_sha256"],
            "matrix order": int(row["matrix_order"]) == int(oracle["matrix_order"]),
            "probe pass": bool(row["collective_probe_pass"]),
            "probe expected": float(row["collective_probe_expected"]) == 300.0,
            "probe min": float(row["collective_probe_min"]) == 300.0,
            "probe max": float(row["collective_probe_max"]) == 300.0,
            "converged": int(row["iterations"]) < int(row["max_iterations"]),
            "fresh residual": float(row["fresh_relative_residual_l2"]) <= 1e-3,
            "backward error": float(row["relative_backward_error"]) <= 1e-3,
            "host/WSE discrepancy": float(row["host_wse_linf_discrepancy"]) <= 2e-4,
            "positive cycles": int(row["device_cycles"]) > 0,
            "runtime/cycles": math.isclose(
                float(row["device_runtime_us"]),
                int(row["device_cycles"]) / 850.0,
                rel_tol=1e-9,
                abs_tol=1e-9,
            ),
        }
        for name, passed in checks.items():
            if not passed:
                errors.append(f"{label}: failed {name}")

    pairs: list[dict[str, object]] = []
    by_key = {(str(row["case_id"]), str(row["backend"])): row for row in records}
    for case_id, oracle in sorted(expected.items(), key=lambda item: item[1]["z_dim"]):
        sdk = by_key.get((case_id, "sdk_allreduce"))
        c2d = by_key.get((case_id, "collectives_2d"))
        if sdk is None or c2d is None:
            continue
        sdk_path = record_paths[(case_id, "sdk_allreduce")]
        c2d_path = record_paths[(case_id, "collectives_2d")]
        sdk_solution = solution(sdk_path)
        c2d_solution = solution(c2d_path)
        if len(sdk_solution) != len(c2d_solution):
            cross_linf = math.inf
        else:
            cross_linf = max(
                (abs(left - right) for left, right in zip(sdk_solution, c2d_solution)),
                default=0.0,
            )
        equal_iterations = int(sdk["iterations"]) == int(c2d["iterations"])
        equal_work = equal_iterations and all(
            int(sdk[field]) == int(c2d[field])
            for field in (
                "timed_reductions",
                "timed_spmvs",
                "timed_vector_update_passes",
            )
        )
        numerical = (
            float(sdk["fresh_relative_residual_l2"]) <= 1e-3
            and float(c2d["fresh_relative_residual_l2"]) <= 1e-3
            and cross_linf <= 4e-4
        )
        speed_valid = equal_work and numerical
        if not speed_valid:
            errors.append(f"{case_id}: speed-attribution gate failed")
        sdk_cycles = int(sdk["device_cycles"])
        c2d_cycles = int(c2d["device_cycles"])
        pairs.append(
            {
                "case_id": case_id,
                "z_dim": int(oracle["z_dim"]),
                "matrix_order": int(oracle["matrix_order"]),
                "sdk_iterations": int(sdk["iterations"]),
                "collectives_2d_iterations": int(c2d["iterations"]),
                "equal_iteration_count": equal_iterations,
                "equal_work": equal_work,
                "timed_reductions": int(sdk["timed_reductions"]),
                "timed_spmvs": int(sdk["timed_spmvs"]),
                "timed_vector_update_passes": int(
                    sdk["timed_vector_update_passes"]
                ),
                "sdk_device_cycles": sdk_cycles,
                "collectives_2d_device_cycles": c2d_cycles,
                "collectives_2d_over_sdk_cycle_ratio": c2d_cycles / sdk_cycles,
                "sdk_over_collectives_2d_speedup": sdk_cycles / c2d_cycles,
                "collectives_2d_cycle_savings_fraction": 1.0
                - c2d_cycles / sdk_cycles,
                "cross_backend_solution_linf": cross_linf,
                "both_numerically_valid": numerical,
                "backend_speed_comparison_valid": speed_valid,
                "sdk_solution_sha256": sdk["solution_sha256"],
                "collectives_2d_solution_sha256": c2d["solution_sha256"],
            }
        )

    backend_fields = [
        "case_id", "backend", "z_dim", "matrix_order", "iterations",
        "timed_reductions", "timed_spmvs", "timed_vector_update_passes",
        "device_cycles", "device_runtime_us", "fresh_residual_l2",
        "fresh_relative_residual_l2", "relative_backward_error",
        "host_wse_linf_discrepancy", "collective_probe_min",
        "collective_probe_max", "collective_probe_pass", "solution_sha256",
        "compile_seconds", "run_wall_seconds", "problem_fingerprint_sha256",
    ]
    pair_fields = list(pairs[0].keys()) if pairs else []
    write_csv(results / "backend_summary.csv", backend_fields, records)
    write_csv(results / "paired_summary.csv", pair_fields, pairs)
    write_backend_markdown(results / "backend_summary.md", records)
    write_pair_markdown(results / "paired_summary.md", pairs)

    receipt = {
        "experiment_id": "010_bicgstab_collectives_2d",
        "valid": not errors,
        "record_count": len(records),
        "pair_count": len(pairs),
        "errors": errors,
        "backend_summary_sha256": hashlib.sha256(
            (results / "backend_summary.csv").read_bytes()
        ).hexdigest(),
        "paired_summary_sha256": hashlib.sha256(
            (results / "paired_summary.csv").read_bytes()
        ).hexdigest(),
    }
    (results / "validation.json").write_text(
        json.dumps(receipt, indent=2) + "\n", encoding="utf-8"
    )
    if errors:
        raise SystemExit("validation failed:\n- " + "\n- ".join(errors))
    print(f"Validated {len(records)} backend records and {len(pairs)} pairs.")


if __name__ == "__main__":
    main()
