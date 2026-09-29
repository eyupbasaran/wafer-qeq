#!/usr/bin/env python3
"""Build an auditable matched-case CG versus BiCGStab comparison.

The script consumes the frozen summary CSVs from experiments 007 and 008,
checks that the two recorded cases are compatible, derives implementation work
counts, and writes tidy solver-level and paired-case CSV files.

It intentionally does not rank host wall time: the two experiments retained
different wall-timing field layouts.  ``device_runtime_us`` and
``device_cycles`` are the common timing metrics.
"""

from __future__ import annotations

import argparse
import csv
import json
import math
from pathlib import Path
from typing import Any


HERE = Path(__file__).resolve().parent
DEFAULT_CG = (
    HERE
    / "fresh-cg-results-13.60.206.210-20260720"
    / "results"
    / "summary.csv"
)
DEFAULT_BICGSTAB = (
    HERE.parent
    / "007_official_bicgstab_f32"
    / "fresh-results-13.60.206.210-20260720"
    / "results"
    / "summary.csv"
)

CASE_ORDER = ("square_5x5_z5", "rectangle_4x6_z8")
EXPECTED_RUNS = {
    "square_5x5_z5": {
        "cg": "20260720T120537Z",
        "bicgstab": "20260720T093009Z",
        "fingerprint": "09a433e704f007cb836dc4daf9a9bb8a28956a6f7cbbed58f22c8d0279b84b33",
    },
    "rectangle_4x6_z8": {
        "cg": "20260720T120556Z",
        "bicgstab": "20260720T093031Z",
        "fingerprint": "1b3e947792d5b38873b4e2492fac7f0427e27499a589e781a8f54d3e5f89cf57",
    },
}


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--cg", type=Path, default=DEFAULT_CG)
    parser.add_argument("--bicgstab", type=Path, default=DEFAULT_BICGSTAB)
    parser.add_argument("--output-dir", type=Path, default=HERE / "comparison")
    return parser.parse_args()


def read_rows(path: Path) -> dict[str, dict[str, str]]:
    if not path.is_file():
        raise SystemExit(f"missing input: {path}")
    with path.open(newline="", encoding="utf-8") as handle:
        rows = list(csv.DictReader(handle))
    by_case = {row["case_id"]: row for row in rows}
    if len(by_case) != len(rows):
        raise SystemExit(f"duplicate case_id in {path}")
    return by_case


def as_int(row: dict[str, str], key: str) -> int:
    return int(row[key])


def as_float(row: dict[str, str], key: str) -> float:
    return float(row[key])


def require(condition: bool, message: str) -> None:
    if not condition:
        raise SystemExit(message)


def validate_pair(case_id: str, cg: dict[str, str], bicg: dict[str, str]) -> None:
    expected = EXPECTED_RUNS[case_id]
    require(cg["run_id"] == expected["cg"], f"{case_id}: unexpected CG run")
    require(
        bicg["run_id"] == expected["bicgstab"],
        f"{case_id}: unexpected BiCGStab run",
    )
    require(cg["solver"] == "cg", f"{case_id}: solver is not CG")
    require(cg["convergence"] == "converged", f"{case_id}: CG did not converge")
    require(
        bicg["convergence"] == "converged",
        f"{case_id}: BiCGStab did not converge",
    )
    require(cg["sdk_success"] == "True", f"{case_id}: CG SDK failure")
    require(bicg["sdk_success"] == "True", f"{case_id}: BiCGStab SDK failure")
    require(cg["exit_code"] == "0", f"{case_id}: CG nonzero exit")
    require(bicg["exit_code"] == "0", f"{case_id}: BiCGStab nonzero exit")

    shared_fields = (
        "pe_grid",
        "pe_count",
        "z_dim",
        "matrix_rows",
        "matrix_cols",
        "matrix_nnz",
        "max_iterations",
    )
    for field in shared_fields:
        require(
            cg[field] == bicg[field],
            f"{case_id}: incompatible {field}: CG={cg[field]}, BiCGStab={bicg[field]}",
        )

    require(cg["matrix_spd_verified"] == "True", f"{case_id}: CG matrix not verified SPD")
    require(
        cg["problem_fingerprint_sha256"] == expected["fingerprint"],
        f"{case_id}: unexpected problem fingerprint",
    )
    require(
        cg["metadata_fingerprint_matches"] == "True",
        f"{case_id}: CG metadata fingerprint mismatch",
    )
    require(
        math.isclose(
            as_float(cg, "condition_2_spd_f64"),
            as_float(bicg, "condition_2"),
            rel_tol=1e-6,
            abs_tol=1e-6,
        ),
        f"{case_id}: condition-number mismatch",
    )


def work_counts(solver: str, iterations: int) -> tuple[int, int, int]:
    """Return total SpMVs, full-rectangle reductions, vector-update passes."""
    if solver == "CG":
        return 1 + iterations, 1 + 2 * iterations, 3 * iterations
    if solver == "BiCGStab":
        return 1 + 2 * iterations, 1 + 5 * iterations, 6 * iterations
    raise ValueError(f"unknown solver: {solver}")


def solver_row(case_id: str, solver: str, row: dict[str, str]) -> dict[str, Any]:
    iterations_key = "wse_iterations" if solver == "CG" else "iterations"
    iterations = as_int(row, iterations_key)
    spmvs, reductions, vector_updates = work_counts(solver, iterations)
    if solver == "CG":
        recursive_rel_l2 = as_float(row, "recursive_relative_residual_l2")
        residual_linf = as_float(row, "fresh_residual_linf")
        wall_seconds = as_float(row, "total_wall_seconds")
        condition_2 = as_float(row, "condition_2_spd_f64")
        fingerprint = row["problem_fingerprint_sha256"]
        reconstructed_fingerprint = EXPECTED_RUNS[case_id]["fingerprint"]
    else:
        recursive_rel_l2 = as_float(row, "recursive_relative_residual_l2")
        residual_linf = as_float(row, "recomputed_residual_linf")
        wall_seconds = as_float(row, "wall_seconds")
        condition_2 = as_float(row, "condition_2")
        # The older BiCGStab record did not store a fingerprint.  Keep the
        # archival field null and record the independent reconstruction in a
        # separate machine-readable field.
        fingerprint = None
        reconstructed_fingerprint = EXPECTED_RUNS[case_id]["fingerprint"]

    case_label = (
        f'{row["pe_grid"]} PEs, N={int(row["matrix_rows"]):,}'
    )
    return {
        "case_id": case_id,
        "case_label": case_label,
        "solver": solver,
        "run_id": row["run_id"],
        "pe_grid": row["pe_grid"],
        "pe_count": as_int(row, "pe_count"),
        "z_dim": as_int(row, "z_dim"),
        "matrix_rows": as_int(row, "matrix_rows"),
        "matrix_cols": as_int(row, "matrix_cols"),
        "matrix_nnz": as_int(row, "matrix_nnz"),
        "condition_2": condition_2,
        "iterations": iterations,
        "total_spmvs": spmvs,
        "total_global_reductions": reductions,
        "total_vector_update_passes": vector_updates,
        "recursive_relative_residual_l2": recursive_rel_l2,
        "fresh_or_recomputed_residual_linf": residual_linf,
        "relative_backward_error": as_float(row, "relative_backward_error"),
        "host_wse_linf_discrepancy": as_float(row, "host_wse_linf_discrepancy"),
        "device_cycles": as_int(row, "device_cycles"),
        "device_runtime_us": as_float(row, "device_runtime_us"),
        "recorded_wall_seconds": wall_seconds,
        "wall_scope": (
            "compile+run fields summed"
            if solver == "CG"
            else "historical combined wall field"
        ),
        "problem_fingerprint_sha256": fingerprint,
        "reconstructed_problem_fingerprint_sha256": reconstructed_fingerprint,
        "fingerprint_evidence": (
            "stored and verified in run metadata"
            if solver == "CG"
            else "independently reconstructed; not stored in legacy run"
        ),
        "sample_count": 1,
    }


def paired_row(case_id: str, cg: dict[str, Any], bicg: dict[str, Any]) -> dict[str, Any]:
    ratio = cg["device_runtime_us"] / bicg["device_runtime_us"]
    return {
        "case_id": case_id,
        "case_label": cg["case_label"],
        "pe_grid": cg["pe_grid"],
        "matrix_rows": cg["matrix_rows"],
        "matrix_nnz": cg["matrix_nnz"],
        "condition_2": cg["condition_2"],
        "cg_iterations": cg["iterations"],
        "bicgstab_iterations": bicg["iterations"],
        "cg_total_spmvs": cg["total_spmvs"],
        "bicgstab_total_spmvs": bicg["total_spmvs"],
        "spmvs_avoided_by_cg": bicg["total_spmvs"] - cg["total_spmvs"],
        "cg_total_global_reductions": cg["total_global_reductions"],
        "bicgstab_total_global_reductions": bicg["total_global_reductions"],
        "global_reductions_avoided_by_cg": (
            bicg["total_global_reductions"] - cg["total_global_reductions"]
        ),
        "cg_device_cycles": cg["device_cycles"],
        "bicgstab_device_cycles": bicg["device_cycles"],
        "cg_device_runtime_us": cg["device_runtime_us"],
        "bicgstab_device_runtime_us": bicg["device_runtime_us"],
        "cg_over_bicgstab_device_ratio": ratio,
        "cg_device_time_savings_fraction": 1.0 - ratio,
        "cg_recursive_relative_residual_l2": cg["recursive_relative_residual_l2"],
        "bicgstab_recursive_relative_residual_l2": bicg[
            "recursive_relative_residual_l2"
        ],
        "cg_fresh_residual_linf": cg["fresh_or_recomputed_residual_linf"],
        "bicgstab_recomputed_residual_linf": bicg[
            "fresh_or_recomputed_residual_linf"
        ],
        "cg_relative_backward_error": cg["relative_backward_error"],
        "bicgstab_relative_backward_error": bicg["relative_backward_error"],
        "cg_recorded_wall_seconds": cg["recorded_wall_seconds"],
        "bicgstab_recorded_wall_seconds": bicg["recorded_wall_seconds"],
        "problem_fingerprint_sha256": cg["problem_fingerprint_sha256"],
        "sample_count_per_solver": 1,
    }


def write_csv(path: Path, rows: list[dict[str, Any]]) -> None:
    with path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)


def main() -> None:
    args = parse_args()
    cg_rows = read_rows(args.cg.resolve())
    bicg_rows = read_rows(args.bicgstab.resolve())
    require(set(cg_rows) == set(CASE_ORDER), "CG summary does not contain the expected cases")
    require(
        set(bicg_rows) == set(CASE_ORDER),
        "BiCGStab summary does not contain the expected cases",
    )

    long_rows: list[dict[str, Any]] = []
    pair_rows: list[dict[str, Any]] = []
    for case_id in CASE_ORDER:
        validate_pair(case_id, cg_rows[case_id], bicg_rows[case_id])
        cg = solver_row(case_id, "CG", cg_rows[case_id])
        bicg = solver_row(case_id, "BiCGStab", bicg_rows[case_id])
        long_rows.extend((cg, bicg))
        pair_rows.append(paired_row(case_id, cg, bicg))

    args.output_dir.mkdir(parents=True, exist_ok=True)
    write_csv(args.output_dir / "solver_results.csv", long_rows)
    write_csv(args.output_dir / "paired_results.csv", pair_rows)
    with (args.output_dir / "comparison.json").open("w", encoding="utf-8") as handle:
        json.dump(
            {
                "schema": "cg-vs-bicgstab-spd-comparison-v1",
                "inputs": {
                    "cg": args.cg.resolve().as_posix(),
                    "bicgstab": args.bicgstab.resolve().as_posix(),
                },
                "solver_results": long_rows,
                "paired_results": pair_rows,
                "notes": [
                    "One simulator observation per case and solver.",
                    "Device timing is the common timing basis; recorded wall fields are not ranked.",
                    "BiCGStab L2 is recursive sqrt(xi), not a fresh L2 recomputation.",
                    "Fresh/recomputed L-infinity and relative backward error are comparable accuracy checks.",
                    "BiCGStab fingerprints were reconstructed independently because the legacy records did not store them.",
                ],
            },
            handle,
            indent=2,
        )
        handle.write("\n")

    for row in pair_rows:
        print(
            f'{row["case_id"]}: CG {row["cg_iterations"]} iterations, '
            f'BiCGStab {row["bicgstab_iterations"]}; '
            f'CG device time {row["cg_device_runtime_us"]:.6f} us vs '
            f'{row["bicgstab_device_runtime_us"]:.6f} us '
            f'({100.0 * row["cg_device_time_savings_fraction"]:.3f}% lower)'
        )


if __name__ == "__main__":
    main()
