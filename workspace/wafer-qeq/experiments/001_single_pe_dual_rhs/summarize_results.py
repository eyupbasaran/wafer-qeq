#!/usr/bin/env python3
"""Collect RESULT_JSON records from an experiment-001 run directory."""

from __future__ import annotations

import csv
import json
import sys
from pathlib import Path


def main() -> int:
    if len(sys.argv) != 2:
        raise SystemExit("usage: summarize_results.py RESULTS_DIR")
    results_dir = Path(sys.argv[1])
    records: list[dict[str, object]] = []
    for log_path in sorted(results_dir.glob("*.log")):
        for line in log_path.read_text(encoding="utf-8", errors="replace").splitlines():
            if line.startswith("RESULT_JSON: "):
                record = json.loads(line.removeprefix("RESULT_JSON: "))
                record["log"] = log_path.name
                records.append(record)

    if not records:
        print("no RESULT_JSON records found", file=sys.stderr)
        return 1

    scalar_columns = [
        "log",
        "case",
        "n",
        "condition_number_rounded",
        "estimated_static_data_bytes",
        "rtol",
        "atol",
        "max_iterations",
        "replace_interval",
        "initial",
        "global_iterations",
        "rhs_status",
        "q_status",
        "replacement_counts",
        "fresh_residual_norms_host",
        "device_final_squared_residual_gap",
        "outputs_finite",
        "charge_residual_host",
        "stationarity_inf_host",
        "scaled_kkt_backward_error_host",
        "charge_max_error_vs_rounded_oracle",
        "charge_rmse_vs_rounded_oracle",
        "charge_max_error_vs_original_oracle",
        "charge_rmse_vs_original_oracle",
        "energy_abs_error_vs_rounded_oracle",
        "energy_error_per_atom_vs_rounded_oracle",
        "simulator_cycles",
    ]
    csv_path = results_dir / "summary.csv"
    with csv_path.open("w", newline="", encoding="utf-8") as stream:
        writer = csv.DictWriter(stream, fieldnames=scalar_columns)
        writer.writeheader()
        for record in records:
            row = {}
            for column in scalar_columns:
                value = record.get(column)
                row[column] = json.dumps(value) if isinstance(value, list) else value
            writer.writerow(row)

    markdown_path = results_dir / "summary.md"
    with markdown_path.open("w", encoding="utf-8") as stream:
        stream.write("# Experiment 001 summary\n\n")
        stream.write(
            "| Case | N | RHS status | q status | Iterations | Max charge error | "
            "Fresh residuals | Simulator cycles |\n"
        )
        stream.write("|---|---:|---|---|---:|---:|---|---:|\n")
        for record in records:
            charge_error = record.get("charge_max_error_vs_rounded_oracle")
            charge_error_text = (
                f"{charge_error:.6e}" if isinstance(charge_error, (int, float)) else "n/a"
            )
            stream.write(
                f"| {record['case']} | {record['n']} | {record['rhs_status']} | "
                f"{record['q_status']} | {record['global_iterations']} | "
                f"{charge_error_text} | "
                f"{record['fresh_residual_norms_host']} | "
                f"{record['simulator_cycles']} |\n"
            )
    print(f"wrote {csv_path} and {markdown_path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
