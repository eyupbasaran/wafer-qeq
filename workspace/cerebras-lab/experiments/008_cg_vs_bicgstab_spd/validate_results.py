#!/usr/bin/env python3

"""Strict validation for controlled CG-on-SPD simulator records."""

from __future__ import annotations

import argparse
import csv
import json
import math
import re
from pathlib import Path
from typing import Any

from summarize_results import FLOAT, parse_log


EXPECTED = {
  "square_5x5_z5": {
    "config": (5, 5, 5, 5, 20, 1),
    "rows": 125,
    "nnz": 725,
    "fingerprint": "09a433e704f007cb836dc4daf9a9bb8a28956a6f7cbbed58f22c8d0279b84b33",
    "lambda_min": 1.789740839281669,
    "lambda_max": 14.210259160718346,
    "condition": 7.939841818898082,
  },
  "rectangle_4x6_z8": {
    "config": (4, 6, 8, 8, 20, 1),
    "rows": 192,
    "nnz": 1136,
    "fingerprint": "1b3e947792d5b38873b4e2492fac7f0427e27499a589e781a8f54d3e5f89cf57",
    "lambda_min": 1.7563875897916574,
    "lambda_max": 15.243612410208343,
    "condition": 8.678957024523578,
  },
}


def parse_args() -> argparse.Namespace:
  parser = argparse.ArgumentParser()
  parser.add_argument("--results-dir", required=True, type=Path)
  parser.add_argument("--cases", required=True, type=Path)
  parser.add_argument("--summary", required=True, type=Path)
  parser.add_argument("--minimum-cases", type=int, default=2)
  parser.add_argument("--require-nonsquare", action="store_true")
  return parser.parse_args()


def read_cases(path: Path) -> dict[str, tuple[int, int, int, int, int, int]]:
  fields = [
    "case_id",
    "height",
    "width",
    "pe_length",
    "z_dim",
    "max_iterations",
    "channels",
  ]
  cases: dict[str, tuple[int, int, int, int, int, int]] = {}
  with path.open(encoding="utf-8", newline="") as stream:
    reader = csv.DictReader(stream, delimiter="\t")
    if reader.fieldnames != fields:
      raise SystemExit(f"Unexpected cases header: {reader.fieldnames}")
    for row in reader:
      case_id = row["case_id"]
      if not case_id or case_id in cases:
        raise SystemExit(f"Invalid or duplicate case id: {case_id!r}")
      try:
        values = tuple(int(row[field]) for field in fields[1:])
      except (TypeError, ValueError) as exc:
        raise SystemExit(f"Invalid case parameters for {case_id}") from exc
      if any(value <= 0 for value in values):
        raise SystemExit(f"Non-positive case parameter for {case_id}")
      if values[2] != values[3]:
        raise SystemExit(f"Comparison requires pe_length == z_dim for {case_id}")
      cases[case_id] = values
  return cases


def one(pattern: str, text: str, label: str, cast: Any = float) -> Any:
  matches = re.findall(pattern, text, flags=re.MULTILINE)
  if len(matches) != 1:
    raise AssertionError(f"Expected one {label}, found {len(matches)}")
  return cast(matches[0])


def scalar(path: Path, cast: Any) -> Any:
  return cast(path.read_text(encoding="utf-8").strip())


def close(actual: float, expected: float, label: str, *, rel: float = 1e-7,
          abs_: float = 1e-9) -> None:
  if not math.isclose(actual, expected, rel_tol=rel, abs_tol=abs_):
    raise AssertionError(f"{label}: {actual} != {expected}")


def require_finite_nonnegative(value: float, label: str) -> None:
  if not math.isfinite(value) or value < 0:
    raise AssertionError(f"{label} is invalid: {value}")


def validate_command(command: str, metadata: dict[str, Any]) -> None:
  # bash printf %q escapes commas even though they are not semantic separators
  # inside these option values. Normalize only that representation detail.
  command = command.replace("\\,", ",")
  height = metadata["height"]
  width = metadata["width"]
  pe_length = metadata["pe_length"]
  z_dim = metadata["z_dim"]
  maximum = metadata["max_iterations"]
  channels = metadata["channels"]
  required = (
    "cslc ./conjugate-gradient/src/layout.csl",
    "cs_python ./conjugate-gradient/run_spd_comparison.py",
    "--arch=wse3",
    f"--fabric-dims={width + 7},{height + 2}",
    "--fabric-offsets=4,1",
    f"--params=width:{width},height:{height},MAX_ZDIM:{pe_length}",
    f"-m={height}",
    f"-n={width}",
    f"-k={pe_length}",
    f"--zDim={z_dim}",
    f"--max-ite={maximum}",
    f"--channels={channels}",
    "--run-only",
  )
  for snippet in required:
    if snippet not in command:
      raise AssertionError(f"Command is missing {snippet!r}")


def validate_record(log_path: Path, case_config: tuple[int, ...]) -> dict[str, Any]:
  run_dir = log_path.parent
  text = log_path.read_text(encoding="utf-8", errors="replace")
  metadata = json.loads((run_dir / "metadata.json").read_text(encoding="utf-8"))
  case_id = metadata.get("case_id")
  if case_id not in EXPECTED:
    raise AssertionError(f"Unknown controlled case: {case_id!r}")
  expectation = EXPECTED[case_id]
  height, width, pe_length, z_dim, maximum, channels = case_config

  if log_path.parts[-3] != case_id or log_path.parts[-2] != metadata.get("run_id"):
    raise AssertionError("Result path does not match metadata case/run ids")
  if not re.fullmatch(r"\d{8}T\d{6}Z", metadata["run_id"]):
    raise AssertionError(f"Unsafe run id: {metadata['run_id']!r}")
  expected_metadata = {
    "solver": "cg",
    "driver": "run_spd_comparison.py",
    "driver_kind": "host_driven",
    "height": height,
    "width": width,
    "pe_count": height * width,
    "pe_length": pe_length,
    "z_dim": z_dim,
    "matrix_order": height * width * z_dim,
    "max_iterations": maximum,
    "channels": channels,
    "block_size": 2,
    "fabric_width": width + 7,
    "fabric_height": height + 2,
    "fabric_offset_x": 4,
    "fabric_offset_y": 1,
    "width_west_buf": 0,
    "width_east_buf": 0,
    "architecture": "wse3",
    "matrix_class": "spd",
    "problem_profile": "bicgstab_sdk_baseline",
  }
  for key, expected_value in expected_metadata.items():
    if metadata.get(key) != expected_value:
      raise AssertionError(
        f"{case_id} metadata {key}: {metadata.get(key)!r} != {expected_value!r}"
      )
  if metadata.get("problem_fingerprint_sha256") != expectation["fingerprint"]:
    raise AssertionError(f"{case_id} metadata fingerprint mismatch")
  for key in (
    "source_driver_sha256",
    "generated_driver_sha256",
    "driver_manifest_sha256",
  ):
    if not re.fullmatch(r"[0-9a-f]{64}", str(metadata.get(key, ""))):
      raise AssertionError(f"Invalid {key} in {case_id} metadata")

  compile_exit = scalar(run_dir / "compile_exit_code.txt", int)
  run_exit = scalar(run_dir / "run_exit_code.txt", int)
  exit_code = scalar(run_dir / "exit_code.txt", int)
  if (compile_exit, run_exit, exit_code) != (0, 0, 0):
    raise AssertionError(
      f"{case_id} nonzero exit status: {(compile_exit, run_exit, exit_code)}"
    )
  if (
      metadata.get("compile_exit_code"),
      metadata.get("run_exit_code"),
      metadata.get("exit_code"),
  ) != (0, 0, 0):
    raise AssertionError(f"{case_id} metadata exit status mismatch")

  compile_seconds = scalar(run_dir / "compile_seconds.txt", float)
  run_wall_seconds = scalar(run_dir / "run_wall_seconds.txt", float)
  total_wall_seconds = scalar(run_dir / "total_wall_seconds.txt", float)
  for value, label in (
    (compile_seconds, "compile_seconds"),
    (run_wall_seconds, "run_wall_seconds"),
    (total_wall_seconds, "total_wall_seconds"),
  ):
    if not math.isfinite(value) or value <= 0:
      raise AssertionError(f"{case_id} invalid {label}: {value}")
    close(value, float(metadata[label]), f"{case_id} metadata {label}")
  close(
    total_wall_seconds,
    compile_seconds + run_wall_seconds,
    f"{case_id} total timing",
    rel=0.02,
    abs_=0.05,
  )

  validate_command((run_dir / "command.txt").read_text(encoding="utf-8"), metadata)
  if text.count("SUCCESS!") != 1:
    raise AssertionError(f"{case_id} does not contain exactly one SDK success marker")
  if re.search(r"(?<![A-Za-z0-9_])(?:nan|inf)(?![A-Za-z0-9_])", text, re.I):
    raise AssertionError(f"{case_id} log contains NaN or infinity")

  config_match = re.search(
    r"^width=(\d+), height=(\d+), pe_length=(\d+), zDim=(\d+), blockSize=(\d+)$",
    text,
    flags=re.MULTILINE,
  )
  if not config_match or tuple(map(int, config_match.groups())) != (
      width, height, pe_length, z_dim, 2
  ):
    raise AssertionError(f"{case_id} printed configuration mismatch")
  x0_l2 = one(rf"^x0_l2 = ({FLOAT})$", text, "x0 norm")
  if x0_l2 != 0:
    raise AssertionError(f"{case_id} initial guess is not zero")

  matrix = re.findall(
    r"^Load matrix A, (\d+)-by-(\d+) with (\d+) nonzeros$", text,
    flags=re.MULTILINE,
  )
  if len(matrix) != 1:
    raise AssertionError(f"{case_id} matrix line count is {len(matrix)}")
  rows, cols, nnz = map(int, matrix[0])
  if (rows, cols, nnz) != (
      expectation["rows"], expectation["rows"], expectation["nnz"]
  ):
    raise AssertionError(f"{case_id} matrix shape/nonzero mismatch")
  for label in ("matrix_symmetry_exact", "cholesky_spd", "matrix_spd_verified"):
    if one(rf"^{label} = (True|False)$", text, label, str) != "True":
      raise AssertionError(f"{case_id} failed {label}")
  if one(r"^matrix_class = (.+)$", text, "matrix class", str) != \
      "symmetric_positive_definite":
    raise AssertionError(f"{case_id} matrix class mismatch")
  if one(r"^problem_fingerprint_schema = (.+)$", text, "fingerprint schema", str) \
      != "cg-spd-problem-v1":
    raise AssertionError(f"{case_id} fingerprint schema mismatch")
  fingerprint = one(
    r"^problem_fingerprint_sha256 = ([0-9a-f]{64})$", text,
    "problem fingerprint", str
  )
  if fingerprint != expectation["fingerprint"]:
    raise AssertionError(f"{case_id} problem fingerprint mismatch: {fingerprint}")

  for label, expected_value in (
    ("min_eigenvalue_f64", expectation["lambda_min"]),
    ("max_eigenvalue_f64", expectation["lambda_max"]),
    ("condition_2_spd_f64", expectation["condition"]),
  ):
    value = one(rf"^{label} = ({FLOAT})$", text, label)
    close(value, expected_value, f"{case_id} {label}", rel=1e-10, abs_=1e-12)

  eps = one(rf"^eps = ({FLOAT})$", text, "epsilon")
  tol = one(rf"^tol = ({FLOAT})$", text, "tolerance")
  b_l2 = one(rf"^\|b\| = ({FLOAT})$", text, "rhs L2 norm")
  close(eps, 1e-3, f"{case_id} epsilon", rel=0, abs_=0)
  close(tol, eps * b_l2, f"{case_id} tolerance", rel=2e-7, abs_=1e-8)
  tol_squared = tol * tol

  host_history = [
    (int(index), float(rho)) for index, rho in re.findall(
      rf"^\[CG\] iter (\d+): rho = ({FLOAT})$", text, flags=re.MULTILINE
    )
  ]
  device_history = [
    (int(index), float(rho)) for index, rho in re.findall(
      rf"^\[CG-WSE\] iter (\d+): rho = ({FLOAT})$", text,
      flags=re.MULTILINE,
    )
  ]
  if not host_history or not device_history:
    raise AssertionError(f"{case_id} missing host or WSE iteration history")
  for label, history in (("host", host_history), ("WSE", device_history)):
    indices = [index for index, _ in history]
    if indices != list(range(len(history))):
      raise AssertionError(f"{case_id} noncontiguous {label} iterations: {indices}")
    if any(not math.isfinite(rho) or rho < 0 for _, rho in history):
      raise AssertionError(f"{case_id} invalid {label} rho history")
  wse_iterations = one(r"^wse_iterations = (\d+)$", text, "WSE count", int)
  if wse_iterations != device_history[-1][0] or len(device_history) != wse_iterations + 1:
    raise AssertionError(f"{case_id} WSE iteration count mismatch")
  if wse_iterations >= maximum:
    raise AssertionError(f"{case_id} reached the maximum iteration limit")
  if any(rho <= tol_squared for _, rho in device_history[:-1]):
    raise AssertionError(f"{case_id} WSE convergence occurred before final iteration")
  if device_history[-1][1] > tol_squared:
    raise AssertionError(f"{case_id} final WSE rho exceeds tol^2")
  close(
    device_history[0][1], b_l2 * b_l2, f"{case_id} initial rho",
    rel=2e-6, abs_=1e-3,
  )

  recursive_l2 = one(
    rf"^recursive_residual_l2 = ({FLOAT})$", text, "recursive residual"
  )
  recursive_relative = one(
    rf"^recursive_relative_residual_l2 = ({FLOAT})$", text,
    "recursive relative residual",
  )
  close(
    recursive_l2, math.sqrt(device_history[-1][1]),
    f"{case_id} recursive sqrt", rel=2e-7, abs_=1e-8,
  )
  close(
    recursive_relative, recursive_l2 / b_l2,
    f"{case_id} recursive relative residual", rel=2e-7, abs_=1e-10,
  )

  fresh_l2 = one(rf"^fresh_residual_l2 = ({FLOAT})$", text, "fresh L2")
  fresh_relative = one(
    rf"^fresh_relative_residual_l2 = ({FLOAT})$", text, "fresh relative L2"
  )
  fresh_linf = one(
    rf"^fresh_residual_linf = ({FLOAT})$", text, "fresh Linf"
  )
  matrix_linf = one(rf"^matrix_linf = ({FLOAT})$", text, "matrix Linf")
  solution_linf = one(rf"^solution_linf = ({FLOAT})$", text, "solution Linf")
  rhs_linf = one(rf"^rhs_linf = ({FLOAT})$", text, "rhs Linf")
  backward = one(
    rf"^relative_backward_error = ({FLOAT})$", text, "backward error"
  )
  exact_error = one(
    rf"^float64_solution_error_linf = ({FLOAT})$", text, "solution error"
  )
  discrepancy = one(
    rf"^host_wse_linf_discrepancy = ({FLOAT})$", text, "host/WSE discrepancy"
  )
  for value, label in (
    (fresh_l2, "fresh L2"),
    (fresh_relative, "fresh relative L2"),
    (fresh_linf, "fresh Linf"),
    (backward, "backward error"),
    (exact_error, "solution error"),
    (discrepancy, "host/WSE discrepancy"),
  ):
    require_finite_nonnegative(value, f"{case_id} {label}")
  close(
    fresh_relative, fresh_l2 / b_l2, f"{case_id} fresh relative residual",
    rel=2e-6, abs_=2e-9,
  )
  close(
    backward,
    fresh_linf / (matrix_linf * solution_linf + rhs_linf),
    f"{case_id} backward error", rel=2e-7, abs_=1e-10,
  )
  if fresh_relative > 1e-3:
    raise AssertionError(f"{case_id} fresh relative residual exceeds 1e-3")
  if backward > 1e-3:
    raise AssertionError(f"{case_id} backward error exceeds 1e-3")
  if discrepancy > 2e-4:
    raise AssertionError(f"{case_id} host/WSE discrepancy is unexpectedly large")

  cycles = one(r"^cycles_send = (\d+) cycles$", text, "device cycles", int)
  runtime_us = one(rf"^time_send = ({FLOAT}) us$", text, "device runtime")
  if cycles <= 0 or runtime_us <= 0:
    raise AssertionError(f"{case_id} invalid device timing")
  close(runtime_us, cycles / 850.0, f"{case_id} cycle conversion", rel=1e-12)

  row = parse_log(log_path)
  if row["convergence"] != "converged" or not row["sdk_success"]:
    raise AssertionError(f"{case_id} summarized status is not successful")
  print(
    f"{case_id}: CG converged in {wse_iterations} iterations; "
    f"rho={device_history[-1][1]:.9g}; fresh_relative_L2={fresh_relative:.9g}; "
    f"backward_error={backward:.9g}; device_us={runtime_us:.9g}; "
    f"total_wall_s={total_wall_seconds:.6f}"
  )
  return row


def validate_summary(summary: Path, expected_rows: list[dict[str, Any]]) -> None:
  with summary.open(encoding="utf-8", newline="") as stream:
    reader = csv.DictReader(stream)
    rows = list(reader)
    fieldnames = reader.fieldnames
  expected_fields = list(expected_rows[0]) if expected_rows else []
  if fieldnames != expected_fields:
    raise AssertionError("Summary CSV fields do not match summarizer output")
  if len(rows) != len(expected_rows):
    raise AssertionError("Summary CSV row count does not match raw logs")
  actual_by_key = {(row["case_id"], row["run_id"]): row for row in rows}
  for expected in expected_rows:
    key = (str(expected["case_id"]), str(expected["run_id"]))
    if key not in actual_by_key:
      raise AssertionError(f"Summary is missing {key}")
    actual = actual_by_key[key]
    for field, expected_value in expected.items():
      actual_value = actual[field]
      if expected_value is None:
        if actual_value != "":
          raise AssertionError(f"Summary {key} {field} should be empty")
      elif isinstance(expected_value, bool):
        if actual_value != str(expected_value):
          raise AssertionError(f"Summary {key} {field} boolean mismatch")
      elif isinstance(expected_value, int):
        if int(actual_value) != expected_value:
          raise AssertionError(f"Summary {key} {field} integer mismatch")
      elif isinstance(expected_value, float):
        close(
          float(actual_value), expected_value, f"Summary {key} {field}",
          rel=1e-12, abs_=1e-15,
        )
      elif field == "log":
        if Path(actual_value).parts[-3:] != Path(str(expected_value)).parts[-3:]:
          raise AssertionError(f"Summary {key} log path mismatch")
      elif actual_value != str(expected_value):
        raise AssertionError(f"Summary {key} {field} mismatch")


def main() -> None:
  args = parse_args()
  if args.minimum_cases <= 0:
    raise SystemExit("minimum_cases must be positive")
  cases = read_cases(args.cases.resolve())
  if cases != {name: item["config"] for name, item in EXPECTED.items()}:
    raise SystemExit("Configured cases differ from the frozen SPD comparison")
  if len(cases) < args.minimum_cases:
    raise SystemExit(f"At least {args.minimum_cases} configured cases are required")
  if args.require_nonsquare and not any(h != w for h, w, *_ in cases.values()):
    raise SystemExit("At least one non-square PE rectangle is required")

  logs = sorted(args.results_dir.resolve().glob("*/*/run.log"))
  if not logs:
    raise SystemExit("No timestamped CG run logs found")
  rows: list[dict[str, Any]] = []
  seen_cases: set[str] = set()
  for log in logs:
    try:
      metadata = json.loads((log.parent / "metadata.json").read_text(encoding="utf-8"))
      case_id = metadata["case_id"]
      if case_id not in cases:
        raise AssertionError(f"Unconfigured result case: {case_id}")
      rows.append(validate_record(log, cases[case_id]))
      seen_cases.add(case_id)
    except (AssertionError, KeyError, OSError, ValueError, json.JSONDecodeError) as exc:
      raise SystemExit(f"Validation failed for {log}: {exc}") from exc
  if seen_cases != set(cases):
    raise SystemExit(f"Missing results for configured cases: {set(cases) - seen_cases}")
  try:
    validate_summary(args.summary.resolve(), rows)
  except (AssertionError, OSError, ValueError) as exc:
    raise SystemExit(f"Summary validation failed: {exc}") from exc
  print(f"Validated {len(rows)} CG run(s) across {len(seen_cases)} cases.")


if __name__ == "__main__":
  main()
