#!/usr/bin/env python3

"""Extract convergence, accuracy, and timing metrics from SDK run logs."""

from __future__ import annotations

import argparse
import csv
import json
import math
import re
from pathlib import Path
from typing import Any


FLOAT = r"[-+]?(?:\d+(?:\.\d*)?|\.\d+)(?:[eE][-+]?\d+)?"


def parse_args() -> argparse.Namespace:
  parser = argparse.ArgumentParser()
  parser.add_argument("--results-dir", required=True, type=Path)
  parser.add_argument("--csv", required=True, type=Path)
  parser.add_argument("--markdown", required=True, type=Path)
  return parser.parse_args()


def last_match(pattern: str, text: str, cast: Any = float) -> Any:
  values = re.findall(pattern, text, flags=re.MULTILINE)
  if not values:
    return None
  return cast(values[-1])


def first_match(pattern: str, text: str, cast: Any = float) -> Any:
  values = re.findall(pattern, text, flags=re.MULTILINE)
  if not values:
    return None
  return cast(values[0])


def read_scalar(path: Path, cast: Any) -> Any:
  try:
    return cast(path.read_text(encoding="utf-8").strip())
  except (FileNotFoundError, ValueError):
    return None


def parse_log(log_path: Path) -> dict[str, Any]:
  text = log_path.read_text(encoding="utf-8", errors="replace")
  metadata_path = log_path.with_name("metadata.json")
  metadata = json.loads(metadata_path.read_text(encoding="utf-8"))

  matrix_match = re.search(
    r"Load matrix A, (\d+)-by-(\d+) with (\d+) nonzeros", text
  )
  device_iterations = re.findall(
    rf"\[BiCGSTAB\] iter (\d+): xi = ({FLOAT})", text
  )
  final_iteration = int(device_iterations[-1][0]) if device_iterations else None
  final_xi = float(device_iterations[-1][1]) if device_iterations else None
  tol = last_match(rf"^tol = ({FLOAT})$", text)
  # The driver later prints another quantity using the same ``|b|`` label as
  # part of its backward-error calculation.  The first occurrence is the
  # right-hand-side 2-norm used to define the solver tolerance.
  b_l2 = first_match(rf"^\|b\| = ({FLOAT})$", text)
  recursive_residual_l2 = last_match(
    rf"^\|b - A\*xf\|_2 = ({FLOAT})$", text
  )
  recursive_relative_residual_l2 = (
    recursive_residual_l2 / b_l2
    if recursive_residual_l2 is not None and b_l2 not in (None, 0)
    else None
  )
  max_iterations = metadata["max_iterations"]

  if final_xi is None or tol is None:
    convergence = "unknown"
  elif math.isfinite(final_xi) and final_xi <= tol * tol:
    convergence = "converged"
  elif final_iteration is not None and final_iteration >= max_iterations:
    convergence = "max_iterations"
  else:
    convergence = "stopped_before_tolerance"

  exit_code = read_scalar(log_path.with_name("exit_code.txt"), int)
  sdk_success = "SUCCESS!" in text and exit_code == 0

  return {
    "case_id": metadata["case_id"],
    "run_id": metadata["run_id"],
    "pe_grid": f'{metadata["height"]}x{metadata["width"]}',
    "pe_count": metadata["pe_count"],
    "z_dim": metadata["z_dim"],
    "matrix_rows": int(matrix_match.group(1)) if matrix_match else None,
    "matrix_cols": int(matrix_match.group(2)) if matrix_match else None,
    "matrix_nnz": int(matrix_match.group(3)) if matrix_match else None,
    "condition_2": last_match(rf"^cond\(A\) = ({FLOAT})$", text),
    "matrix_class": last_match(r"^matrix_class = (.+)$", text, str)
    or metadata.get("matrix_class"),
    "stencil_profile": last_match(r"^stencil_profile = (.+)$", text, str),
    "symmetry_defect_nnz": last_match(
      r"^symmetry_defect_nnz = (\d+)$", text, int
    ),
    "symmetry_defect_max": last_match(
      rf"^symmetry_defect_max = ({FLOAT})$", text
    ),
    "symmetry_defect_inf": last_match(
      rf"^symmetry_defect_inf = ({FLOAT})$", text
    ),
    "symmetry_defect_fro": last_match(
      rf"^symmetry_defect_fro = ({FLOAT})$", text
    ),
    "relative_symmetry_defect_fro": last_match(
      rf"^relative_symmetry_defect_fro = ({FLOAT})$", text
    ),
    "diagonal_dominance_margin": last_match(
      rf"^diagonal_dominance_margin = ({FLOAT})$", text
    ),
    "symmetric_part_baseline_max": last_match(
      rf"^symmetric_part_baseline_max = ({FLOAT})$", text
    ),
    "max_iterations": max_iterations,
    "iterations": last_match(r"^number of iterations = (\d+)$", text, int),
    "convergence": convergence,
    "final_xi": final_xi,
    "recursive_residual_l2": recursive_residual_l2,
    "recursive_relative_residual_l2": recursive_relative_residual_l2,
    "recomputed_residual_l2": last_match(
      rf"^recomputed_residual_l2 = ({FLOAT})$", text
    ),
    "recomputed_relative_residual_l2": last_match(
      rf"^recomputed_relative_residual_l2 = ({FLOAT})$", text
    ),
    "recomputed_residual_linf": last_match(
      rf"^\|b - A\*xf\| = ({FLOAT})$", text
    ),
    "relative_backward_error": last_match(
      rf"^\|b-A\*x\|/\(\|A\|\*\|x\|\+\|b\|\) = ({FLOAT})$", text
    ),
    "host_wse_linf_discrepancy": last_match(
      rf"^\|xf_ref - xf_wse\| = ({FLOAT})$", text
    ),
    "float64_solution_error_linf": last_match(
      rf"^float64_solution_error_linf = ({FLOAT})$", text
    ),
    "device_cycles": last_match(r"^cycles_send = (\d+) cycles$", text, int),
    "device_runtime_us": last_match(rf"^time_send = ({FLOAT}) us$", text),
    "wall_seconds": read_scalar(log_path.with_name("wall_seconds.txt"), float),
    "exit_code": exit_code,
    "sdk_success": sdk_success,
    "log": str(log_path.resolve()),
  }


def display(value: Any) -> str:
  if value is None:
    return ""
  if isinstance(value, bool):
    return "yes" if value else "no"
  if isinstance(value, float):
    return f"{value:.9g}"
  return str(value)


def main() -> None:
  args = parse_args()
  logs = sorted(args.results_dir.resolve().glob("*/*/run.log"))
  rows = [parse_log(path) for path in logs]

  args.csv.parent.mkdir(parents=True, exist_ok=True)
  args.markdown.parent.mkdir(parents=True, exist_ok=True)

  fields = list(rows[0]) if rows else [
    "case_id",
    "run_id",
    "pe_grid",
    "convergence",
    "iterations",
    "recursive_residual_l2",
    "relative_backward_error",
    "device_runtime_us",
    "wall_seconds",
    "sdk_success",
    "log",
  ]
  with args.csv.open("w", encoding="utf-8", newline="") as stream:
    writer = csv.DictWriter(stream, fieldnames=fields)
    writer.writeheader()
    writer.writerows(rows)

  selected = [
    "case_id",
    "run_id",
    "pe_grid",
    "matrix_rows",
    "matrix_nnz",
    "condition_2",
    "matrix_class",
    "symmetry_defect_inf",
    "relative_symmetry_defect_fro",
    "diagonal_dominance_margin",
    "iterations",
    "convergence",
    "final_xi",
    "recursive_residual_l2",
    "recursive_relative_residual_l2",
    "recomputed_residual_l2",
    "recomputed_relative_residual_l2",
    "recomputed_residual_linf",
    "relative_backward_error",
    "host_wse_linf_discrepancy",
    "float64_solution_error_linf",
    "device_cycles",
    "device_runtime_us",
    "wall_seconds",
    "sdk_success",
  ]
  with args.markdown.open("w", encoding="utf-8", newline="") as stream:
    stream.write("# BiCGStab results\n\n")
    if not rows:
      stream.write("No simulator runs found.\n")
    else:
      stream.write("| " + " | ".join(selected) + " |\n")
      stream.write("|" + "|".join("---" for _ in selected) + "|\n")
      for row in rows:
        stream.write("| " + " | ".join(display(row[field]) for field in selected) + " |\n")

  print(f"Summarized {len(rows)} run(s) in {args.markdown}")


if __name__ == "__main__":
  main()
