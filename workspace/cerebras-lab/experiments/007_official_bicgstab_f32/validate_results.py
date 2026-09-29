#!/usr/bin/env python3

"""Independently validate BiCGStab result records against their raw logs."""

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
  parser.add_argument("--cases", required=True, type=Path)
  parser.add_argument("--summary", required=True, type=Path)
  parser.add_argument("--minimum-cases", type=int, default=1)
  parser.add_argument("--require-nonsquare", action="store_true")
  parser.add_argument("--require-nonsymmetric", action="store_true")
  return parser.parse_args()


def matches(pattern: str, text: str) -> list[str]:
  return re.findall(pattern, text, flags=re.MULTILINE)


def require_one(pattern: str, text: str, label: str, cast: Any = float) -> Any:
  values = matches(pattern, text)
  if len(values) != 1:
    raise ValueError(f"expected one {label}, found {len(values)}")
  return cast(values[0])


def require_finite_nonnegative(value: float, label: str) -> None:
  if not math.isfinite(value) or value < 0:
    raise ValueError(f"{label} must be finite and nonnegative; got {value}")


def close(actual: float, expected: float, label: str) -> None:
  if not math.isclose(actual, expected, rel_tol=2e-7, abs_tol=1e-9):
    raise ValueError(f"{label} mismatch: {actual} != {expected}")


def read_cases(
  path: Path, minimum_cases: int, require_nonsquare: bool
) -> dict[str, dict[str, int]]:
  if minimum_cases <= 0:
    raise ValueError("minimum_cases must be positive")
  cases: dict[str, dict[str, int]] = {}
  with path.open(encoding="utf-8", newline="") as stream:
    for row in csv.DictReader(stream, delimiter="\t"):
      case_id = row.pop("case_id")
      cases[case_id] = {key: int(value) for key, value in row.items()}
  if len(cases) < minimum_cases:
    raise ValueError(f"at least {minimum_cases} configured case(s) are required")
  if require_nonsquare and not any(
    case["height"] != case["width"] for case in cases.values()
  ):
    raise ValueError("at least one non-square PE configuration is required")
  return cases


def read_summary(path: Path) -> dict[tuple[str, str], dict[str, str]]:
  with path.open(encoding="utf-8", newline="") as stream:
    rows = list(csv.DictReader(stream))
  keyed = {(row["case_id"], row["run_id"]): row for row in rows}
  if len(keyed) != len(rows):
    raise ValueError("summary contains duplicate case/run keys")
  return keyed


def validate_run(
  log_path: Path,
  configured: dict[str, dict[str, int]],
  summaries: dict[tuple[str, str], dict[str, str]],
  require_nonsymmetric: bool,
) -> dict[str, Any]:
  run_dir = log_path.parent
  metadata = json.loads((run_dir / "metadata.json").read_text(encoding="utf-8"))
  text = log_path.read_text(encoding="utf-8", errors="strict")
  case_id = metadata["case_id"]
  run_id = metadata["run_id"]
  key = (case_id, run_id)

  if run_dir.name != run_id or run_dir.parent.name != case_id:
    raise ValueError(f"directory/metadata provenance mismatch for {case_id}/{run_id}")
  driver = metadata.get("driver")
  if (
    metadata.get("architecture") != "wse3"
    or not isinstance(driver, str)
    or Path(driver).name != driver
    or not driver.endswith(".py")
  ):
    raise ValueError(f"unexpected architecture or unsafe driver for {case_id}")
  if require_nonsymmetric:
    if driver != "run_nonsymmetric.py":
      raise ValueError(f"nonsymmetric case used unexpected driver {driver!r}")
    if metadata.get("matrix_class") != "genuinely_nonsymmetric":
      raise ValueError(f"nonsymmetric matrix-class metadata missing for {case_id}")
  elif driver != "run.py":
    raise ValueError(f"default case used unexpected driver {driver!r}")

  if case_id not in configured:
    raise ValueError(f"unknown case {case_id}")
  case = configured[case_id]
  for field in ("height", "width", "pe_length", "z_dim", "max_iterations", "channels"):
    if metadata[field] != case[field]:
      raise ValueError(f"{field} metadata/config mismatch for {case_id}")

  expected_order = case["height"] * case["width"] * case["z_dim"]
  if metadata["matrix_order"] != expected_order:
    raise ValueError(f"matrix_order mismatch for {case_id}")
  if metadata["pe_count"] != case["height"] * case["width"]:
    raise ValueError(f"pe_count mismatch for {case_id}")

  command = (run_dir / "command.txt").read_text(encoding="utf-8")
  for argument in (
    f"./bicgstab/{driver}",
    f'-m={case["height"]}',
    f'-n={case["width"]}',
    f'--zDim={case["z_dim"]}',
    f'--max-ite={case["max_iterations"]}',
    "--arch=wse3",
    "--run-only",
  ):
    if argument not in command:
      raise ValueError(f"missing {argument!r} in recorded command for {case_id}")

  if "Compilation successful" not in text:
    raise ValueError(f"missing compiler success marker for {case_id}")
  if text.count("SUCCESS!") != 1:
    raise ValueError(f"expected one SDK SUCCESS marker for {case_id}")
  if re.search(r"(?i)\b(?:nan|[-+]?inf(?:inity)?)\b", text):
    raise ValueError(f"NaN or infinity marker found for {case_id}")

  exit_code = int((run_dir / "exit_code.txt").read_text(encoding="utf-8").strip())
  if exit_code != 0:
    raise ValueError(f"nonzero SDK exit code {exit_code} for {case_id}")

  matrix = re.search(r"Load matrix A, (\d+)-by-(\d+) with (\d+) nonzeros", text)
  if matrix is None:
    raise ValueError(f"missing matrix record for {case_id}")
  rows, cols, nnz = (int(value) for value in matrix.groups())
  if rows != expected_order or cols != expected_order or nnz <= 0:
    raise ValueError(f"invalid matrix dimensions/nonzeros for {case_id}")
  condition_2 = require_one(rf"^cond\(A\) = ({FLOAT})$", text, "condition number")
  if not math.isfinite(condition_2) or condition_2 <= 0:
    raise ValueError(f"invalid condition number for {case_id}")

  matrix_class = None
  stencil_profile = None
  symmetry_defect_nnz = None
  symmetry_defect_max = None
  symmetry_defect_inf = None
  symmetry_defect_fro = None
  relative_symmetry_defect_fro = None
  diagonal_dominance_margin = None
  symmetric_part_baseline_max = None
  if require_nonsymmetric:
    matrix_class = require_one(
      r"^matrix_class = (.+)$", text, "matrix class", str
    )
    if matrix_class != "genuinely_nonsymmetric":
      raise ValueError(f"unexpected matrix class {matrix_class!r} for {case_id}")
    stencil_profile = require_one(
      r"^stencil_profile = (.+)$", text, "stencil profile", str
    )
    symmetry_defect_nnz = require_one(
      r"^symmetry_defect_nnz = (\d+)$", text, "symmetry-defect nnz", int
    )
    symmetry_defect_max = require_one(
      rf"^symmetry_defect_max = ({FLOAT})$", text, "maximum symmetry defect"
    )
    symmetry_defect_inf = require_one(
      rf"^symmetry_defect_inf = ({FLOAT})$", text, "L-infinity symmetry defect"
    )
    symmetry_defect_fro = require_one(
      rf"^symmetry_defect_fro = ({FLOAT})$", text, "Frobenius symmetry defect"
    )
    relative_symmetry_defect_fro = require_one(
      rf"^relative_symmetry_defect_fro = ({FLOAT})$",
      text,
      "relative Frobenius symmetry defect",
    )
    diagonal_dominance_margin = require_one(
      rf"^diagonal_dominance_margin = ({FLOAT})$",
      text,
      "diagonal-dominance margin",
    )
    symmetric_part_baseline_max = require_one(
      rf"^symmetric_part_baseline_max = ({FLOAT})$",
      text,
      "symmetric-part baseline difference",
    )
    if symmetry_defect_nnz <= 0:
      raise ValueError(f"matrix has no asymmetric entries for {case_id}")
    for label, value in (
      ("maximum symmetry defect", symmetry_defect_max),
      ("L-infinity symmetry defect", symmetry_defect_inf),
      ("Frobenius symmetry defect", symmetry_defect_fro),
      ("relative Frobenius symmetry defect", relative_symmetry_defect_fro),
      ("diagonal-dominance margin", diagonal_dominance_margin),
    ):
      if not math.isfinite(value) or value <= 1e-3:
        raise ValueError(f"{label} is not materially positive for {case_id}")
    if not math.isfinite(symmetric_part_baseline_max) or symmetric_part_baseline_max > 1e-6:
      raise ValueError(f"symmetric part changed from the baseline for {case_id}")

  tol = require_one(rf"^tol = ({FLOAT})$", text, "tolerance")
  b_norms = matches(rf"^\|b\| = ({FLOAT})$", text)
  if len(b_norms) < 1:
    raise ValueError(f"missing right-hand-side norm for {case_id}")
  b_l2 = float(b_norms[0])

  device_iterations = matches(rf"^\[BiCGSTAB\] iter (\d+): xi = ({FLOAT})$", text)
  if not device_iterations:
    raise ValueError(f"missing device iteration history for {case_id}")
  iteration_numbers = [int(item[0]) for item in device_iterations]
  if iteration_numbers != list(range(iteration_numbers[-1] + 1)):
    raise ValueError(f"non-contiguous device iteration history for {case_id}")
  iterations = require_one(r"^number of iterations = (\d+)$", text, "iteration count", int)
  if iterations != iteration_numbers[-1] or iterations > case["max_iterations"]:
    raise ValueError(f"iteration-count mismatch for {case_id}")

  final_xi = float(device_iterations[-1][1])
  require_finite_nonnegative(final_xi, "final xi")
  if final_xi > tol * tol:
    raise ValueError(f"convergence test failed for {case_id}: {final_xi} > {tol * tol}")
  if iterations > 0 and float(device_iterations[-2][1]) <= tol * tol:
    raise ValueError(f"solver continued past its first converged iteration for {case_id}")

  recursive_l2 = require_one(
    rf"^\|b - A\*xf\|_2 = ({FLOAT})$", text, "recursive residual norm"
  )
  close(recursive_l2, math.sqrt(final_xi), "sqrt(xi)")
  relative_recursive_l2 = recursive_l2 / b_l2

  recomputed_l2 = None
  recomputed_relative_l2 = None
  float64_solution_error_linf = None
  if require_nonsymmetric:
    recomputed_l2 = require_one(
      rf"^recomputed_residual_l2 = ({FLOAT})$",
      text,
      "recomputed L2 residual",
    )
    recomputed_relative_l2 = require_one(
      rf"^recomputed_relative_residual_l2 = ({FLOAT})$",
      text,
      "recomputed relative L2 residual",
    )
    close(
      recomputed_relative_l2,
      recomputed_l2 / b_l2,
      "recomputed relative L2 residual",
    )
    float64_solution_error_linf = require_one(
      rf"^float64_solution_error_linf = ({FLOAT})$",
      text,
      "float64-reference solution error",
    )
    if recomputed_relative_l2 > 1.0e-3:
      raise ValueError(f"freshly recomputed relative residual is too large for {case_id}")

  recomputed_linf = require_one(
    rf"^\|b - A\*xf\| = ({FLOAT})$", text, "recomputed L-infinity residual"
  )
  backward_error = require_one(
    rf"^\|b-A\*x\|/\(\|A\|\*\|x\|\+\|b\|\) = ({FLOAT})$",
    text,
    "relative backward error",
  )
  discrepancy = require_one(
    rf"^\|xf_ref - xf_wse\| = ({FLOAT})$", text, "host/WSE discrepancy"
  )
  cycles = require_one(r"^cycles_send = (\d+) cycles$", text, "device cycles", int)
  runtime_us = require_one(rf"^time_send = ({FLOAT}) us$", text, "device runtime")
  wall_seconds = float((run_dir / "wall_seconds.txt").read_text(encoding="utf-8").strip())

  for label, value in (
    ("recursive residual", recursive_l2),
    ("relative recursive residual", relative_recursive_l2),
    ("recomputed residual", recomputed_linf),
    ("backward error", backward_error),
    ("host/WSE discrepancy", discrepancy),
    ("device runtime", runtime_us),
    ("wall time", wall_seconds),
  ):
    require_finite_nonnegative(value, label)
  if require_nonsymmetric:
    for label, value in (
      ("recomputed L2 residual", recomputed_l2),
      ("recomputed relative L2 residual", recomputed_relative_l2),
      ("float64-reference solution error", float64_solution_error_linf),
    ):
      require_finite_nonnegative(value, label)
  if cycles <= 0 or runtime_us <= 0 or wall_seconds <= 0:
    raise ValueError(f"nonpositive timing value for {case_id}")
  close(cycles / runtime_us, 850.0, "device clock cycles per microsecond")

  if key not in summaries:
    raise ValueError(f"missing summary row for {case_id}/{run_id}")
  summary = summaries[key]
  expected_strings = {
    "pe_grid": f'{case["height"]}x{case["width"]}',
    "pe_count": str(metadata["pe_count"]),
    "z_dim": str(case["z_dim"]),
    "matrix_rows": str(rows),
    "matrix_cols": str(cols),
    "matrix_nnz": str(nnz),
    "max_iterations": str(case["max_iterations"]),
    "iterations": str(iterations),
    "convergence": "converged",
    "exit_code": "0",
    "sdk_success": "True",
  }
  if require_nonsymmetric:
    expected_strings["matrix_class"] = matrix_class
    expected_strings["stencil_profile"] = stencil_profile
  for field, expected in expected_strings.items():
    if summary[field] != expected:
      raise ValueError(f"summary {field} mismatch for {case_id}")

  expected_floats = {
    "condition_2": condition_2,
    "final_xi": final_xi,
    "recursive_residual_l2": recursive_l2,
    "recursive_relative_residual_l2": relative_recursive_l2,
    "recomputed_residual_linf": recomputed_linf,
    "relative_backward_error": backward_error,
    "host_wse_linf_discrepancy": discrepancy,
    "device_runtime_us": runtime_us,
    "wall_seconds": wall_seconds,
  }
  if require_nonsymmetric:
    expected_floats.update(
      {
        "symmetry_defect_max": symmetry_defect_max,
        "symmetry_defect_inf": symmetry_defect_inf,
        "symmetry_defect_fro": symmetry_defect_fro,
        "relative_symmetry_defect_fro": relative_symmetry_defect_fro,
        "diagonal_dominance_margin": diagonal_dominance_margin,
        "symmetric_part_baseline_max": symmetric_part_baseline_max,
        "recomputed_residual_l2": recomputed_l2,
        "recomputed_relative_residual_l2": recomputed_relative_l2,
        "float64_solution_error_linf": float64_solution_error_linf,
      }
    )
  for field, expected in expected_floats.items():
    close(float(summary[field]), expected, f"summary {field}")
  if int(summary["device_cycles"]) != cycles:
    raise ValueError(f"summary device_cycles mismatch for {case_id}")
  if require_nonsymmetric and int(summary["symmetry_defect_nnz"]) != symmetry_defect_nnz:
    raise ValueError(f"summary symmetry_defect_nnz mismatch for {case_id}")

  results_dir_name = log_path.parent.parent.parent.name
  expected_suffix = f"/{results_dir_name}/{case_id}/{run_id}/run.log"
  if not summary["log"].replace("\\", "/").endswith(expected_suffix):
    raise ValueError(f"summary log provenance mismatch for {case_id}")

  return {
    "case_id": case_id,
    "run_id": run_id,
    "iterations": iterations,
    "final_xi": final_xi,
    "relative_recursive_l2": relative_recursive_l2,
    "backward_error": backward_error,
    "device_runtime_us": runtime_us,
    "wall_seconds": wall_seconds,
    "symmetry_defect_inf": symmetry_defect_inf,
    "recomputed_relative_l2": recomputed_relative_l2,
    "float64_solution_error_linf": float64_solution_error_linf,
  }


def main() -> None:
  args = parse_args()
  cases = read_cases(
    args.cases.resolve(), args.minimum_cases, args.require_nonsquare
  )
  summaries = read_summary(args.summary.resolve())
  logs = sorted(args.results_dir.resolve().glob("*/*/run.log"))
  if not logs:
    raise SystemExit("No run logs found")

  validated = []
  errors = []
  for log_path in logs:
    try:
      validated.append(
        validate_run(log_path, cases, summaries, args.require_nonsymmetric)
      )
    except (KeyError, OSError, ValueError, json.JSONDecodeError) as exc:
      errors.append(f"{log_path}: {exc}")

  observed_cases = {row["case_id"] for row in validated}
  if observed_cases != set(cases):
    errors.append(
      f"validated case set {sorted(observed_cases)} does not match configured cases {sorted(cases)}"
    )
  if len(summaries) != len(logs):
    errors.append(f"summary has {len(summaries)} rows but {len(logs)} logs exist")

  if errors:
    for error in errors:
      print(f"ERROR: {error}")
    raise SystemExit(1)

  for row in sorted(validated, key=lambda item: item["case_id"]):
    asymmetry = ""
    if row["symmetry_defect_inf"] is not None:
      asymmetry = f'; ||A-A^T||_inf={row["symmetry_defect_inf"]:.9g}'
    print(
      f'{row["case_id"]}: converged in {row["iterations"]} iterations; '
      f'xi={row["final_xi"]:.9g}; relative_recursive_L2='
      f'{row["relative_recursive_l2"]:.9g}; backward_error='
      f'{row["backward_error"]:.9g}; device_us={row["device_runtime_us"]:.9g}; '
      f'wall_s={row["wall_seconds"]:.6f}{asymmetry}'
    )
  print(f"Validated {len(validated)} run(s) across {len(observed_cases)} configured cases.")


if __name__ == "__main__":
  main()
