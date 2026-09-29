#!/usr/bin/env python3

"""Summarize immutable, timestamped CG simulator records."""

from __future__ import annotations

import argparse
import csv
import hashlib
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
  return cast(values[-1]) if values else None


def first_match(pattern: str, text: str, cast: Any = float) -> Any:
  values = re.findall(pattern, text, flags=re.MULTILINE)
  return cast(values[0]) if values else None


def read_scalar(path: Path, cast: Any) -> Any:
  try:
    return cast(path.read_text(encoding="utf-8").strip())
  except (FileNotFoundError, ValueError):
    return None


def file_sha256(path: Path) -> str | None:
  try:
    return hashlib.sha256(path.read_bytes()).hexdigest()
  except FileNotFoundError:
    return None


def parse_bool(value: str | None) -> bool | None:
  if value == "True":
    return True
  if value == "False":
    return False
  return None


def parse_log(log_path: Path) -> dict[str, Any]:
  text = log_path.read_text(encoding="utf-8", errors="replace")
  metadata_path = log_path.with_name("metadata.json")
  command_path = log_path.with_name("command.txt")
  metadata = json.loads(metadata_path.read_text(encoding="utf-8"))

  matrix = re.search(
    r"^Load matrix A, (\d+)-by-(\d+) with (\d+) nonzeros$",
    text,
    flags=re.MULTILINE,
  )
  host_history = re.findall(
    rf"^\[(?:CG|CG-HOST)\] iter (\d+): rho = ({FLOAT})$",
    text,
    flags=re.MULTILINE,
  )
  device_history = re.findall(
    rf"^\[CG-WSE\] iter (\d+): rho = ({FLOAT})$",
    text,
    flags=re.MULTILINE,
  )
  final_iteration = int(device_history[-1][0]) if device_history else None
  final_rho = float(device_history[-1][1]) if device_history else None
  tol = last_match(rf"^tol = ({FLOAT})$", text)
  max_iterations = metadata.get("max_iterations")

  if final_rho is None or tol is None:
    convergence = "unknown"
  elif math.isfinite(final_rho) and final_rho <= tol * tol:
    convergence = "converged"
  elif final_iteration is not None and max_iterations is not None and final_iteration >= max_iterations:
    convergence = "max_iterations"
  else:
    convergence = "stopped_before_tolerance"

  exit_code = read_scalar(log_path.with_name("exit_code.txt"), int)
  sdk_success = text.count("SUCCESS!") == 1 and exit_code == 0
  fingerprint = last_match(
    r"^problem_fingerprint_sha256 = ([0-9a-f]{64})$", text, str
  )
  metadata_fingerprint = metadata.get("problem_fingerprint_sha256")

  return {
    "case_id": metadata.get("case_id"),
    "run_id": metadata.get("run_id"),
    "solver": metadata.get("solver", "cg"),
    "driver": metadata.get("driver"),
    "architecture": metadata.get("architecture"),
    "pe_grid": f'{metadata.get("height")}x{metadata.get("width")}',
    "height": metadata.get("height"),
    "width": metadata.get("width"),
    "pe_count": metadata.get("pe_count"),
    "pe_length": metadata.get("pe_length"),
    "z_dim": metadata.get("z_dim"),
    "channels": metadata.get("channels"),
    "matrix_rows": int(matrix.group(1)) if matrix else None,
    "matrix_cols": int(matrix.group(2)) if matrix else None,
    "matrix_nnz": int(matrix.group(3)) if matrix else None,
    "matrix_class": last_match(r"^matrix_class = (.+)$", text, str),
    "matrix_symmetry_exact": parse_bool(
      last_match(r"^matrix_symmetry_exact = (True|False)$", text, str)
    ),
    "cholesky_spd": parse_bool(
      last_match(r"^cholesky_spd = (True|False)$", text, str)
    ),
    "matrix_spd_verified": parse_bool(
      last_match(r"^matrix_spd_verified = (True|False)$", text, str)
    ),
    "min_eigenvalue_f64": last_match(
      rf"^min_eigenvalue_f64 = ({FLOAT})$", text
    ),
    "max_eigenvalue_f64": last_match(
      rf"^max_eigenvalue_f64 = ({FLOAT})$", text
    ),
    "condition_2_spd_f64": last_match(
      rf"^condition_2_spd_f64 = ({FLOAT})$", text
    ),
    "problem_fingerprint_schema": last_match(
      r"^problem_fingerprint_schema = (.+)$", text, str
    ),
    "problem_fingerprint_sha256": fingerprint,
    "metadata_fingerprint_matches": fingerprint == metadata_fingerprint,
    "max_iterations": max_iterations,
    "host_iterations": int(host_history[-1][0]) if host_history else None,
    "wse_iterations": last_match(r"^wse_iterations = (\d+)$", text, int),
    "convergence": convergence,
    "tol": tol,
    "tol_squared": tol * tol if tol is not None else None,
    "initial_rho": float(device_history[0][1]) if device_history else None,
    "final_rho": final_rho,
    "recursive_residual_l2": last_match(
      rf"^recursive_residual_l2 = ({FLOAT})$", text
    ),
    "recursive_relative_residual_l2": last_match(
      rf"^recursive_relative_residual_l2 = ({FLOAT})$", text
    ),
    "fresh_residual_l2": last_match(
      rf"^fresh_residual_l2 = ({FLOAT})$", text
    ),
    "fresh_relative_residual_l2": last_match(
      rf"^fresh_relative_residual_l2 = ({FLOAT})$", text
    ),
    "fresh_residual_linf": last_match(
      rf"^fresh_residual_linf = ({FLOAT})$", text
    ),
    "matrix_linf": last_match(rf"^matrix_linf = ({FLOAT})$", text),
    "solution_linf": last_match(rf"^solution_linf = ({FLOAT})$", text),
    "rhs_linf": last_match(rf"^rhs_linf = ({FLOAT})$", text),
    "relative_backward_error": last_match(
      rf"^relative_backward_error = ({FLOAT})$", text
    ),
    "float64_solution_error_linf": last_match(
      rf"^float64_solution_error_linf = ({FLOAT})$", text
    ),
    "host_wse_linf_discrepancy": last_match(
      rf"^host_wse_linf_discrepancy = ({FLOAT})$", text
    ),
    "device_cycles": last_match(r"^cycles_send = (\d+) cycles$", text, int),
    "device_runtime_us": last_match(rf"^time_send = ({FLOAT}) us$", text),
    "compile_seconds": read_scalar(
      log_path.with_name("compile_seconds.txt"), float
    ),
    "run_wall_seconds": read_scalar(
      log_path.with_name("run_wall_seconds.txt"), float
    ),
    "total_wall_seconds": read_scalar(
      log_path.with_name("total_wall_seconds.txt"), float
    ),
    "exit_code": exit_code,
    "sdk_success": sdk_success,
    "source_driver_sha256": metadata.get("source_driver_sha256"),
    "generated_driver_sha256": metadata.get("generated_driver_sha256"),
    "driver_manifest_sha256": metadata.get("driver_manifest_sha256"),
    "log_sha256": file_sha256(log_path),
    "metadata_sha256": file_sha256(metadata_path),
    "command_sha256": file_sha256(command_path),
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
    "solver",
    "pe_grid",
    "wse_iterations",
    "convergence",
    "fresh_relative_residual_l2",
    "device_runtime_us",
    "total_wall_seconds",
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
    "condition_2_spd_f64",
    "problem_fingerprint_sha256",
    "wse_iterations",
    "convergence",
    "final_rho",
    "recursive_relative_residual_l2",
    "fresh_relative_residual_l2",
    "fresh_residual_linf",
    "relative_backward_error",
    "float64_solution_error_linf",
    "host_wse_linf_discrepancy",
    "device_cycles",
    "device_runtime_us",
    "compile_seconds",
    "run_wall_seconds",
    "total_wall_seconds",
    "sdk_success",
  ]
  with args.markdown.open("w", encoding="utf-8", newline="") as stream:
    stream.write("# CG results on the shared SPD cases\n\n")
    if not rows:
      stream.write("No timestamped simulator runs found.\n")
    else:
      stream.write("| " + " | ".join(selected) + " |\n")
      stream.write("|" + "|".join("---" for _ in selected) + "|\n")
      for row in rows:
        stream.write(
          "| " + " | ".join(display(row[field]) for field in selected) + " |\n"
        )

  print(f"Summarized {len(rows)} timestamped run(s) in {args.markdown}")


if __name__ == "__main__":
  main()
