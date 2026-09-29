#!/usr/bin/env python3

"""Summarize paired CG/BiCGStab SPD scaling records.

The raw record is authoritative.  This module deliberately keeps parsing
separate from strict validation so that a partially failed experiment can
still produce a useful diagnostic summary.  ``validate_results.py`` rebuilds
these rows from the logs and checks the emitted CSV and Markdown byte-for-byte
at the logical table level.
"""

from __future__ import annotations

import argparse
import csv
import json
import math
import re
from collections import defaultdict
from pathlib import Path
from typing import Any, Iterable


FLOAT = r"[-+]?(?:\d+(?:\.\d*)?|\.\d+)(?:[eE][-+]?\d+)?"
SOLVERS = ("cg", "bicgstab")
SOLVER_ORDER = {solver: index for index, solver in enumerate(SOLVERS)}


SOLVER_FIELDS = [
  "case_id",
  "pair_id",
  "solver",
  "run_id",
  "pe_grid",
  "height",
  "width",
  "pe_count",
  "pe_length",
  "z_dim",
  "matrix_rows",
  "matrix_cols",
  "matrix_nnz",
  "matrix_symmetry_exact",
  "cholesky_spd",
  "matrix_spd_verified",
  "min_eigenvalue_f64",
  "max_eigenvalue_f64",
  "condition_2_spd_f64",
  "problem_fingerprint_schema",
  "problem_fingerprint_sha256",
  "max_iterations",
  "wse_iterations",
  "convergence",
  "eps",
  "rhs_l2",
  "tol",
  "tol_squared",
  "initial_recursive_residual_squared",
  "final_recursive_residual_squared",
  "recursive_residual_l2",
  "recursive_relative_residual_l2",
  "fresh_residual_l2",
  "fresh_relative_residual_l2",
  "fresh_residual_linf",
  "matrix_linf",
  "solution_linf",
  "rhs_linf",
  "relative_backward_error",
  "float64_solution_error_linf",
  "host_wse_linf_discrepancy",
  "total_spmvs",
  "total_global_reductions",
  "total_vector_update_passes",
  "device_cycles",
  "device_runtime_us",
  "compile_seconds",
  "run_wall_seconds",
  "total_wall_seconds",
  "compile_exit_code",
  "run_exit_code",
  "exit_code",
  "sdk_success",
  "log",
]


PAIRED_FIELDS = [
  "case_id",
  "pair_id",
  "pe_grid",
  "pe_count",
  "z_dim",
  "matrix_rows",
  "matrix_nnz",
  "problem_fingerprint_sha256",
  "fingerprint_match",
  "spd_diagnostics_match",
  "cg_iterations",
  "bicgstab_iterations",
  "cg_total_spmvs",
  "bicgstab_total_spmvs",
  "spmvs_avoided_by_cg",
  "cg_total_global_reductions",
  "bicgstab_total_global_reductions",
  "global_reductions_avoided_by_cg",
  "cg_total_vector_update_passes",
  "bicgstab_total_vector_update_passes",
  "vector_update_passes_avoided_by_cg",
  "cg_device_cycles",
  "bicgstab_device_cycles",
  "cg_over_bicgstab_cycle_ratio",
  "bicgstab_over_cg_cycle_speedup",
  "cg_cycle_savings_fraction",
  "cg_device_runtime_us",
  "bicgstab_device_runtime_us",
  "cg_over_bicgstab_runtime_ratio",
  "bicgstab_over_cg_runtime_speedup",
  "cg_runtime_savings_fraction",
  "cg_recursive_relative_residual_l2",
  "bicgstab_recursive_relative_residual_l2",
  "cg_fresh_relative_residual_l2",
  "bicgstab_fresh_relative_residual_l2",
  "cg_relative_backward_error",
  "bicgstab_relative_backward_error",
  "pair_success",
]


def parse_args() -> argparse.Namespace:
  script_dir = Path(__file__).resolve().parent
  default_results = script_dir / "results"
  parser = argparse.ArgumentParser()
  parser.add_argument("--results-dir", type=Path, default=default_results)
  parser.add_argument(
    "--solver-csv", type=Path, default=default_results / "solver_summary.csv"
  )
  parser.add_argument(
    "--solver-markdown",
    type=Path,
    default=default_results / "solver_summary.md",
  )
  parser.add_argument(
    "--paired-csv", type=Path, default=default_results / "paired_summary.csv"
  )
  parser.add_argument(
    "--paired-markdown",
    type=Path,
    default=default_results / "paired_summary.md",
  )
  return parser.parse_args()


def normalize_solver(value: Any) -> str | None:
  if value is None:
    return None
  normalized = str(value).strip().lower().replace("-", "")
  if normalized == "cg":
    return "cg"
  if normalized == "bicgstab":
    return "bicgstab"
  return str(value).strip().lower()


def matches(pattern: str, text: str) -> list[tuple[str, ...] | str]:
  return re.findall(pattern, text, flags=re.MULTILINE)


def first(pattern: str, text: str, cast: Any = float) -> Any:
  found = matches(pattern, text)
  if not found:
    return None
  value = found[0]
  if isinstance(value, tuple):
    value = value[0]
  try:
    return cast(value)
  except (TypeError, ValueError):
    return None


def last(pattern: str, text: str, cast: Any = float) -> Any:
  found = matches(pattern, text)
  if not found:
    return None
  value = found[-1]
  if isinstance(value, tuple):
    value = value[0]
  try:
    return cast(value)
  except (TypeError, ValueError):
    return None


def read_scalar(path: Path, cast: Any) -> Any:
  try:
    return cast(path.read_text(encoding="utf-8").strip())
  except (OSError, TypeError, ValueError):
    return None


def parse_bool(value: Any) -> bool | None:
  if value is None:
    return None
  if value is True or str(value) == "True":
    return True
  if value is False or str(value) == "False":
    return False
  return None


def history(text: str, solver: str, location: str) -> list[tuple[int, float]]:
  if solver == "cg":
    pattern = rf"^\[CG-{location}\] iter (\d+): rho = ({FLOAT})"
  else:
    pattern = rf"^\[BICGSTAB-{location}\] iter (\d+): xi = ({FLOAT})"
  return [(int(index), float(value)) for index, value in matches(pattern, text)]


def work_counts(solver: str, iterations: int | None) -> tuple[int | None, ...]:
  if iterations is None:
    return None, None, None
  if solver == "cg":
    return 1 + iterations, 1 + 2 * iterations, 3 * iterations
  if solver == "bicgstab":
    return 1 + 2 * iterations, 1 + 5 * iterations, 6 * iterations
  return None, None, None


def parse_log(log_path: Path) -> dict[str, Any]:
  run_dir = log_path.parent
  try:
    metadata = json.loads(
      (run_dir / "metadata.json").read_text(encoding="utf-8")
    )
  except (OSError, json.JSONDecodeError):
    metadata = {}
  text = log_path.read_text(encoding="utf-8", errors="replace")
  solver = normalize_solver(metadata.get("solver"))
  if solver not in SOLVERS:
    solver = normalize_solver(run_dir.name)

  wse_history = history(text, solver, "WSE") if solver in SOLVERS else []
  iterations = last(r"^wse_iterations = (\d+)$", text, int)
  if iterations is None and wse_history:
    iterations = wse_history[-1][0]
  initial_squared = wse_history[0][1] if wse_history else None
  final_squared = last(
    rf"^recursive_residual_squared = ({FLOAT})$", text, float
  )
  if final_squared is None and wse_history:
    final_squared = wse_history[-1][1]

  eps = first(rf"^eps = ({FLOAT})$", text, float)
  rhs_l2 = first(rf"^\|b\| = ({FLOAT})$", text, float)
  tol = first(rf"^tol = ({FLOAT})$", text, float)
  tol_squared = tol * tol if tol is not None else None
  maximum = metadata.get("max_iterations")
  convergence = "unknown"
  if final_squared is not None and tol_squared is not None:
    if math.isfinite(final_squared) and final_squared <= tol_squared:
      convergence = "converged"
    elif iterations is not None and maximum is not None and iterations >= maximum:
      convergence = "max_iterations"
    else:
      convergence = "not_converged"

  matrix = matches(
    r"^Load matrix A, (\d+)-by-(\d+) with (\d+) nonzeros$", text
  )
  matrix_rows = matrix[-1][0] if matrix else metadata.get("matrix_order")
  matrix_cols = matrix[-1][1] if matrix else metadata.get("matrix_order")
  matrix_nnz = matrix[-1][2] if matrix else None
  try:
    matrix_rows = int(matrix_rows) if matrix_rows is not None else None
    matrix_cols = int(matrix_cols) if matrix_cols is not None else None
    matrix_nnz = int(matrix_nnz) if matrix_nnz is not None else None
  except (TypeError, ValueError):
    matrix_rows = matrix_cols = matrix_nnz = None

  spmvs, reductions, updates = work_counts(solver, iterations)
  compile_exit = read_scalar(run_dir / "compile_exit_code.txt", int)
  run_exit = read_scalar(run_dir / "run_exit_code.txt", int)
  exit_code = read_scalar(run_dir / "exit_code.txt", int)
  sdk_success = text.count("SUCCESS!") == 1 and exit_code == 0

  height = metadata.get("height")
  width = metadata.get("width")
  return {
    "case_id": metadata.get("case_id"),
    "pair_id": metadata.get("pair_id"),
    "solver": solver,
    "run_id": metadata.get("run_id"),
    "pe_grid": f"{height}x{width}" if height is not None and width is not None else None,
    "height": height,
    "width": width,
    "pe_count": metadata.get("pe_count"),
    "pe_length": metadata.get("pe_length"),
    "z_dim": metadata.get("z_dim"),
    "matrix_rows": matrix_rows,
    "matrix_cols": matrix_cols,
    "matrix_nnz": matrix_nnz,
    "matrix_symmetry_exact": parse_bool(
      last(r"^matrix_symmetry_exact = (True|False)$", text, str)
    ),
    "cholesky_spd": parse_bool(
      last(r"^cholesky_spd = (True|False)$", text, str)
    ),
    "matrix_spd_verified": parse_bool(
      last(r"^matrix_spd_verified = (True|False)$", text, str)
    ),
    "min_eigenvalue_f64": last(
      rf"^min_eigenvalue_f64 = ({FLOAT})$", text, float
    ),
    "max_eigenvalue_f64": last(
      rf"^max_eigenvalue_f64 = ({FLOAT})$", text, float
    ),
    "condition_2_spd_f64": last(
      rf"^condition_2_spd_f64 = ({FLOAT})$", text, float
    ),
    "problem_fingerprint_schema": last(
      r"^problem_fingerprint_schema = (.+)$", text, str
    ),
    "problem_fingerprint_sha256": last(
      r"^problem_fingerprint_sha256 = ([0-9a-f]{64})$", text, str
    ),
    "max_iterations": maximum,
    "wse_iterations": iterations,
    "convergence": convergence,
    "eps": eps,
    "rhs_l2": rhs_l2,
    "tol": tol,
    "tol_squared": tol_squared,
    "initial_recursive_residual_squared": initial_squared,
    "final_recursive_residual_squared": final_squared,
    "recursive_residual_l2": last(
      rf"^recursive_residual_l2 = ({FLOAT})$", text, float
    ),
    "recursive_relative_residual_l2": last(
      rf"^recursive_relative_residual_l2 = ({FLOAT})$", text, float
    ),
    "fresh_residual_l2": last(
      rf"^fresh_residual_l2 = ({FLOAT})$", text, float
    ),
    "fresh_relative_residual_l2": last(
      rf"^fresh_relative_residual_l2 = ({FLOAT})$", text, float
    ),
    "fresh_residual_linf": last(
      rf"^fresh_residual_linf = ({FLOAT})$", text, float
    ),
    "matrix_linf": last(rf"^matrix_linf = ({FLOAT})$", text, float),
    "solution_linf": last(rf"^solution_linf = ({FLOAT})$", text, float),
    "rhs_linf": last(rf"^rhs_linf = ({FLOAT})$", text, float),
    "relative_backward_error": last(
      rf"^relative_backward_error = ({FLOAT})$", text, float
    ),
    "float64_solution_error_linf": last(
      rf"^float64_solution_error_linf = ({FLOAT})$", text, float
    ),
    "host_wse_linf_discrepancy": last(
      rf"^host_wse_linf_discrepancy = ({FLOAT})$", text, float
    ),
    "total_spmvs": spmvs,
    "total_global_reductions": reductions,
    "total_vector_update_passes": updates,
    "device_cycles": last(r"^cycles_send = (\d+) cycles$", text, int),
    "device_runtime_us": last(rf"^time_send = ({FLOAT}) us$", text, float),
    "compile_seconds": read_scalar(run_dir / "compile_seconds.txt", float),
    "run_wall_seconds": read_scalar(run_dir / "run_wall_seconds.txt", float),
    "total_wall_seconds": read_scalar(run_dir / "total_wall_seconds.txt", float),
    "compile_exit_code": compile_exit,
    "run_exit_code": run_exit,
    "exit_code": exit_code,
    "sdk_success": sdk_success,
    # Keep provenance portable across the remote host, evidence archives, and
    # local validation.  The result layout is fixed at case/pair/solver/log.
    "log": "/".join(log_path.parts[-4:]),
  }


def finite_close(left: Any, right: Any, *, rel: float = 1e-12) -> bool:
  try:
    return math.isfinite(float(left)) and math.isfinite(float(right)) and math.isclose(
      float(left), float(right), rel_tol=rel, abs_tol=1e-12
    )
  except (TypeError, ValueError):
    return False


def safe_ratio(numerator: Any, denominator: Any) -> float | None:
  try:
    numerator = float(numerator)
    denominator = float(denominator)
  except (TypeError, ValueError):
    return None
  if not math.isfinite(numerator) or not math.isfinite(denominator) or denominator == 0:
    return None
  return numerator / denominator


def paired_row(cg: dict[str, Any], bicgstab: dict[str, Any]) -> dict[str, Any]:
  cycle_ratio = safe_ratio(cg["device_cycles"], bicgstab["device_cycles"])
  cycle_speedup = safe_ratio(bicgstab["device_cycles"], cg["device_cycles"])
  runtime_ratio = safe_ratio(
    cg["device_runtime_us"], bicgstab["device_runtime_us"]
  )
  runtime_speedup = safe_ratio(
    bicgstab["device_runtime_us"], cg["device_runtime_us"]
  )
  fingerprint_match = (
    cg["problem_fingerprint_sha256"] is not None
    and cg["problem_fingerprint_sha256"]
    == bicgstab["problem_fingerprint_sha256"]
  )
  spd_match = all(
    (
      cg[field] == bicgstab[field]
      if isinstance(cg[field], (bool, int, str))
      else finite_close(cg[field], bicgstab[field])
    )
    for field in (
      "matrix_rows",
      "matrix_cols",
      "matrix_nnz",
      "matrix_symmetry_exact",
      "cholesky_spd",
      "matrix_spd_verified",
      "min_eigenvalue_f64",
      "max_eigenvalue_f64",
      "condition_2_spd_f64",
    )
  )
  pair_success = bool(
    cg["sdk_success"]
    and bicgstab["sdk_success"]
    and cg["convergence"] == "converged"
    and bicgstab["convergence"] == "converged"
    and fingerprint_match
    and spd_match
  )
  return {
    "case_id": cg["case_id"],
    "pair_id": cg["pair_id"],
    "pe_grid": cg["pe_grid"],
    "pe_count": cg["pe_count"],
    "z_dim": cg["z_dim"],
    "matrix_rows": cg["matrix_rows"],
    "matrix_nnz": cg["matrix_nnz"],
    "problem_fingerprint_sha256": (
      cg["problem_fingerprint_sha256"] if fingerprint_match else None
    ),
    "fingerprint_match": fingerprint_match,
    "spd_diagnostics_match": spd_match,
    "cg_iterations": cg["wse_iterations"],
    "bicgstab_iterations": bicgstab["wse_iterations"],
    "cg_total_spmvs": cg["total_spmvs"],
    "bicgstab_total_spmvs": bicgstab["total_spmvs"],
    "spmvs_avoided_by_cg": (
      bicgstab["total_spmvs"] - cg["total_spmvs"]
      if cg["total_spmvs"] is not None and bicgstab["total_spmvs"] is not None
      else None
    ),
    "cg_total_global_reductions": cg["total_global_reductions"],
    "bicgstab_total_global_reductions": bicgstab[
      "total_global_reductions"
    ],
    "global_reductions_avoided_by_cg": (
      bicgstab["total_global_reductions"] - cg["total_global_reductions"]
      if cg["total_global_reductions"] is not None
      and bicgstab["total_global_reductions"] is not None
      else None
    ),
    "cg_total_vector_update_passes": cg["total_vector_update_passes"],
    "bicgstab_total_vector_update_passes": bicgstab[
      "total_vector_update_passes"
    ],
    "vector_update_passes_avoided_by_cg": (
      bicgstab["total_vector_update_passes"]
      - cg["total_vector_update_passes"]
      if cg["total_vector_update_passes"] is not None
      and bicgstab["total_vector_update_passes"] is not None
      else None
    ),
    "cg_device_cycles": cg["device_cycles"],
    "bicgstab_device_cycles": bicgstab["device_cycles"],
    "cg_over_bicgstab_cycle_ratio": cycle_ratio,
    "bicgstab_over_cg_cycle_speedup": cycle_speedup,
    "cg_cycle_savings_fraction": (
      1.0 - cycle_ratio if cycle_ratio is not None else None
    ),
    "cg_device_runtime_us": cg["device_runtime_us"],
    "bicgstab_device_runtime_us": bicgstab["device_runtime_us"],
    "cg_over_bicgstab_runtime_ratio": runtime_ratio,
    "bicgstab_over_cg_runtime_speedup": runtime_speedup,
    "cg_runtime_savings_fraction": (
      1.0 - runtime_ratio if runtime_ratio is not None else None
    ),
    "cg_recursive_relative_residual_l2": cg[
      "recursive_relative_residual_l2"
    ],
    "bicgstab_recursive_relative_residual_l2": bicgstab[
      "recursive_relative_residual_l2"
    ],
    "cg_fresh_relative_residual_l2": cg["fresh_relative_residual_l2"],
    "bicgstab_fresh_relative_residual_l2": bicgstab[
      "fresh_relative_residual_l2"
    ],
    "cg_relative_backward_error": cg["relative_backward_error"],
    "bicgstab_relative_backward_error": bicgstab[
      "relative_backward_error"
    ],
    "pair_success": pair_success,
  }


def collect_rows(results_dir: Path) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
  logs = sorted(results_dir.resolve().glob("*/*/*/run.log"))
  solver_rows = [parse_log(log) for log in logs]
  solver_rows.sort(
    key=lambda row: (
      row["matrix_rows"] if row["matrix_rows"] is not None else math.inf,
      str(row["case_id"]),
      str(row["pair_id"]),
      SOLVER_ORDER.get(str(row["solver"]), len(SOLVER_ORDER)),
    )
  )

  grouped: dict[tuple[Any, Any], list[dict[str, Any]]] = defaultdict(list)
  for row in solver_rows:
    grouped[(row["case_id"], row["pair_id"])].append(row)
  paired_rows: list[dict[str, Any]] = []
  for group in grouped.values():
    by_solver = {row["solver"]: row for row in group}
    if len(group) == 2 and set(by_solver) == set(SOLVERS):
      paired_rows.append(paired_row(by_solver["cg"], by_solver["bicgstab"]))
  paired_rows.sort(
    key=lambda row: (
      row["matrix_rows"] if row["matrix_rows"] is not None else math.inf,
      str(row["case_id"]),
      str(row["pair_id"]),
    )
  )
  return solver_rows, paired_rows


def write_csv(path: Path, fields: list[str], rows: Iterable[dict[str, Any]]) -> None:
  path.parent.mkdir(parents=True, exist_ok=True)
  with path.open("w", encoding="utf-8", newline="") as stream:
    writer = csv.DictWriter(stream, fieldnames=fields, extrasaction="raise")
    writer.writeheader()
    writer.writerows(rows)


def display(value: Any, digits: int = 6) -> str:
  if value is None:
    return ""
  if isinstance(value, bool):
    return "yes" if value else "no"
  if isinstance(value, float):
    return f"{value:.{digits}g}"
  return str(value)


def render_solver_markdown(rows: list[dict[str, Any]]) -> str:
  lines = [
    "# CG and BiCGStab solver-level scaling summary",
    "",
    "| Case | Pair | Solver | z | N | Iter. | SpMVs | Reductions | Cycles | Device us | Fresh rel. L2 | Backward error | Success |",
    "|---|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---|",
  ]
  for row in rows:
    lines.append(
      "| "
      + " | ".join(
        [
          display(row["case_id"]),
          display(row["pair_id"]),
          display(row["solver"]),
          display(row["z_dim"]),
          display(row["matrix_rows"]),
          display(row["wse_iterations"]),
          display(row["total_spmvs"]),
          display(row["total_global_reductions"]),
          display(row["device_cycles"]),
          display(row["device_runtime_us"]),
          display(row["fresh_relative_residual_l2"]),
          display(row["relative_backward_error"]),
          display(row["sdk_success"]),
        ]
      )
      + " |"
    )
  lines.extend(
    [
      "",
      "Device microseconds are the cycle count divided by the 850 MHz reference clock; they are not an independent timing observation.",
      "",
    ]
  )
  return "\n".join(lines)


def render_paired_markdown(rows: list[dict[str, Any]]) -> str:
  lines = [
    "# Paired CG versus BiCGStab SPD scaling summary",
    "",
    "| Case | Pair | z | N | Iter. CG/BiCG | SpMV CG/BiCG | Reductions CG/BiCG | Cycles CG/BiCG | CG/BiCG cycle ratio | BiCG/CG speedup | Pair valid |",
    "|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---|",
  ]
  for row in rows:
    lines.append(
      "| "
      + " | ".join(
        [
          display(row["case_id"]),
          display(row["pair_id"]),
          display(row["z_dim"]),
          display(row["matrix_rows"]),
          f"{display(row['cg_iterations'])}/{display(row['bicgstab_iterations'])}",
          f"{display(row['cg_total_spmvs'])}/{display(row['bicgstab_total_spmvs'])}",
          f"{display(row['cg_total_global_reductions'])}/{display(row['bicgstab_total_global_reductions'])}",
          f"{display(row['cg_device_cycles'])}/{display(row['bicgstab_device_cycles'])}",
          display(row["cg_over_bicgstab_cycle_ratio"]),
          display(row["bicgstab_over_cg_cycle_speedup"]),
          display(row["pair_success"]),
        ]
      )
      + " |"
    )
  lines.extend(
    [
      "",
      "Each row is one matched simulator pair. Compile and host-wall fields are retained in the solver CSV but are not used to rank solvers.",
      "",
    ]
  )
  return "\n".join(lines)


def main() -> None:
  args = parse_args()
  solver_rows, paired_rows = collect_rows(args.results_dir)
  write_csv(args.solver_csv, SOLVER_FIELDS, solver_rows)
  write_csv(args.paired_csv, PAIRED_FIELDS, paired_rows)
  args.solver_markdown.parent.mkdir(parents=True, exist_ok=True)
  args.solver_markdown.write_text(
    render_solver_markdown(solver_rows), encoding="utf-8", newline="\n"
  )
  args.paired_markdown.parent.mkdir(parents=True, exist_ok=True)
  args.paired_markdown.write_text(
    render_paired_markdown(paired_rows), encoding="utf-8", newline="\n"
  )
  print(
    f"Summarized {len(solver_rows)} solver record(s) and "
    f"{len(paired_rows)} complete pair(s)."
  )
  print(f"Solver summary: {args.solver_csv}")
  print(f"Paired summary: {args.paired_csv}")


if __name__ == "__main__":
  main()
