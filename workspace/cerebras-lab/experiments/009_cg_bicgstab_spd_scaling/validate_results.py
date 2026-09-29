#!/usr/bin/env python3

"""Strict validation for paired CG/BiCGStab fixed-grid SPD scaling runs."""

from __future__ import annotations

import argparse
import csv
import json
import math
import re
from pathlib import Path
from typing import Any

from summarize_results import (
  FLOAT,
  PAIRED_FIELDS,
  SOLVER_FIELDS,
  SOLVERS,
  collect_rows,
  history,
  render_paired_markdown,
  render_solver_markdown,
)


EXPECTED_Z = (4, 8, 16, 32)
EXPECTED_HEIGHT = 4
EXPECTED_WIDTH = 6
EXPECTED_PE_COUNT = EXPECTED_HEIGHT * EXPECTED_WIDTH
EXPECTED_MAX_ITERATIONS = 20
EXPECTED_CHANNELS = 1
EXPECTED_EPS = 1.0e-3
EXPECTED_Z8_FINGERPRINT = (
  "1b3e947792d5b38873b4e2492fac7f0427e27499a589e781a8f54d3e5f89cf57"
)
SAFE_ID = re.compile(r"[A-Za-z0-9_.-]+")
HEX64 = re.compile(r"[0-9a-f]{64}")


def parse_args() -> argparse.Namespace:
  script_dir = Path(__file__).resolve().parent
  default_results = script_dir / "results"
  parser = argparse.ArgumentParser()
  parser.add_argument("--results-dir", type=Path, default=default_results)
  parser.add_argument("--cases", type=Path, default=script_dir / "cases.tsv")
  parser.add_argument(
    "--input-contract", type=Path, default=script_dir / "input_contract.json"
  )
  parser.add_argument(
    "--solver-summary", type=Path, default=default_results / "solver_summary.csv"
  )
  parser.add_argument(
    "--solver-markdown",
    type=Path,
    default=default_results / "solver_summary.md",
  )
  parser.add_argument(
    "--paired-summary", type=Path, default=default_results / "paired_summary.csv"
  )
  parser.add_argument(
    "--paired-markdown",
    type=Path,
    default=default_results / "paired_summary.md",
  )
  return parser.parse_args()


def fail(message: str) -> None:
  raise AssertionError(message)


def require(condition: bool, message: str) -> None:
  if not condition:
    fail(message)


def close(
  actual: float,
  expected: float,
  label: str,
  *,
  rel: float = 1.0e-7,
  abs_: float = 1.0e-9,
) -> None:
  if not math.isclose(actual, expected, rel_tol=rel, abs_tol=abs_):
    fail(f"{label}: {actual} != {expected}")


def finite_nonnegative(value: Any, label: str) -> float:
  try:
    converted = float(value)
  except (TypeError, ValueError) as exc:
    raise AssertionError(f"{label} is missing or nonnumeric: {value!r}") from exc
  if not math.isfinite(converted) or converted < 0:
    fail(f"{label} is invalid: {converted}")
  return converted


def exactly_one(
  pattern: str, text: str, label: str, cast: Any = float
) -> Any:
  found = re.findall(pattern, text, flags=re.MULTILINE)
  if len(found) != 1:
    fail(f"expected exactly one {label}, found {len(found)}")
  return cast(found[0])


def scalar(path: Path, cast: Any) -> Any:
  if not path.is_file():
    fail(f"missing scalar record: {path}")
  try:
    return cast(path.read_text(encoding="utf-8").strip())
  except (OSError, TypeError, ValueError) as exc:
    raise AssertionError(f"invalid scalar record: {path}") from exc


def read_cases(path: Path) -> dict[str, dict[str, int]]:
  fields = [
    "case_id",
    "height",
    "width",
    "pe_length",
    "z_dim",
    "max_iterations",
    "channels",
  ]
  if not path.is_file():
    fail(f"missing cases table: {path}")
  result: dict[str, dict[str, int]] = {}
  with path.open(encoding="utf-8", newline="") as stream:
    reader = csv.DictReader(stream, delimiter="\t")
    require(reader.fieldnames == fields, f"unexpected cases header: {reader.fieldnames}")
    for line, row in enumerate(reader, start=2):
      case_id = row["case_id"]
      require(bool(SAFE_ID.fullmatch(case_id or "")), f"unsafe case id on line {line}")
      require(case_id not in result, f"duplicate case id: {case_id}")
      try:
        values = {field: int(row[field]) for field in fields[1:]}
      except (TypeError, ValueError) as exc:
        raise AssertionError(f"invalid case integer on line {line}") from exc
      z_dim = values["z_dim"]
      require(values["height"] == EXPECTED_HEIGHT, f"{case_id}: height must be 4")
      require(values["width"] == EXPECTED_WIDTH, f"{case_id}: width must be 6")
      require(values["pe_length"] == z_dim, f"{case_id}: pe_length must equal z")
      require(z_dim in EXPECTED_Z, f"{case_id}: unexpected z={z_dim}")
      require(
        values["max_iterations"] == EXPECTED_MAX_ITERATIONS,
        f"{case_id}: max_iterations must be {EXPECTED_MAX_ITERATIONS}",
      )
      require(values["channels"] == EXPECTED_CHANNELS, f"{case_id}: channels must be 1")
      require(
        re.search(rf"(?:^|[_-])z{z_dim}$", case_id) is not None,
        f"{case_id}: case id does not identify z={z_dim}",
      )
      result[case_id] = values
  require(len(result) == 4, f"expected four cases, found {len(result)}")
  require(
    sorted(values["z_dim"] for values in result.values()) == list(EXPECTED_Z),
    "case table must contain z={4,8,16,32} exactly once",
  )
  return result


def read_contract(path: Path, cases: dict[str, dict[str, int]]) -> dict[str, dict[str, Any]]:
  if not path.is_file():
    fail(f"missing input contract: {path}")
  try:
    contract = json.loads(path.read_text(encoding="utf-8"))
  except (OSError, json.JSONDecodeError) as exc:
    raise AssertionError(f"invalid input contract: {path}") from exc
  require(contract.get("schema_version") == 1, "unexpected contract schema")
  require(
    contract.get("fingerprint_schema") == "cg-spd-problem-v1",
    "unexpected fingerprint schema",
  )
  require(
    contract.get("max_iterations") == EXPECTED_MAX_ITERATIONS,
    "contract max_iterations mismatch",
  )
  require(contract.get("relative_tolerance") == EXPECTED_EPS, "contract tolerance mismatch")
  records = contract.get("records")
  require(isinstance(records, list) and len(records) == 4, "contract must contain four records")
  result: dict[str, dict[str, Any]] = {}
  for record in records:
    require(isinstance(record, dict), "contract record is not an object")
    case_id = record.get("case_id")
    require(case_id in cases, f"contract contains unconfigured case: {case_id!r}")
    require(case_id not in result, f"duplicate contract case: {case_id}")
    config = cases[case_id]
    for field in ("height", "width", "pe_length", "z_dim"):
      require(record.get(field) == config[field], f"{case_id}: contract {field} mismatch")
    expected_n = EXPECTED_PE_COUNT * config["z_dim"]
    expected_nnz = 148 * config["z_dim"] - 48
    require(record.get("matrix_order") == expected_n, f"{case_id}: contract N mismatch")
    require(record.get("matrix_nnz") == expected_nnz, f"{case_id}: contract nnz mismatch")
    fingerprint = record.get("problem_fingerprint_sha256")
    require(
      isinstance(fingerprint, str) and HEX64.fullmatch(fingerprint) is not None,
      f"{case_id}: invalid contract fingerprint",
    )
    if config["z_dim"] == 8:
      require(
        fingerprint == EXPECTED_Z8_FINGERPRINT,
        "z=8 contract fingerprint does not match the proven experiment-008 value",
      )
    result[case_id] = record
  require(set(result) == set(cases), "contract/case table case set mismatch")
  require(
    len({record["problem_fingerprint_sha256"] for record in result.values()}) == 4,
    "each scaling case must have a distinct input fingerprint",
  )
  return result


def load_metadata(run_dir: Path) -> dict[str, Any]:
  path = run_dir / "metadata.json"
  if not path.is_file():
    fail(f"missing metadata: {path}")
  try:
    value = json.loads(path.read_text(encoding="utf-8"))
  except (OSError, json.JSONDecodeError) as exc:
    raise AssertionError(f"invalid metadata: {path}") from exc
  require(isinstance(value, dict), f"metadata is not an object: {path}")
  return value


def validate_commands(run_dir: Path, metadata: dict[str, Any]) -> None:
  for name in ("command.txt", "compile_command.txt", "run_command.txt"):
    require((run_dir / name).is_file(), f"missing command record: {run_dir / name}")
  combined = (run_dir / "command.txt").read_text(encoding="utf-8")
  compile_text = (run_dir / "compile_command.txt").read_text(encoding="utf-8")
  run_text = (run_dir / "run_command.txt").read_text(encoding="utf-8")
  combined = combined.replace("\\,", ",")
  compile_text = compile_text.replace("\\,", ",")
  run_text = run_text.replace("\\,", ",")
  solver = metadata["solver"]
  example = "conjugate-gradient" if solver == "cg" else "bicgstab"
  driver = metadata["driver"]
  height = metadata["height"]
  width = metadata["width"]
  length = metadata["pe_length"]
  z_dim = metadata["z_dim"]
  maximum = metadata["max_iterations"]
  channels = metadata["channels"]
  compile_required = (
    f"cslc ./{example}/src/layout.csl",
    "--arch=wse3",
    "--fabric-dims=13,6",
    "--fabric-offsets=4,1",
    f"--params=width:{width},height:{height},MAX_ZDIM:{length}",
    "--params=BLOCK_SIZE:2",
    f"--channels={channels}",
    "--width-west-buf=0",
    "--width-east-buf=0",
  )
  run_required = (
    f"cs_python ./{example}/{driver}",
    f"-m={height}",
    f"-n={width}",
    f"-k={length}",
    f"--zDim={z_dim}",
    f"--max-ite={maximum}",
    f"--channels={channels}",
    "--blockSize=2",
    "--width-west-buf=0",
    "--width-east-buf=0",
    "--arch=wse3",
    "--run-only",
  )
  for snippet in compile_required:
    require(snippet in compile_text, f"{run_dir}: compile command missing {snippet!r}")
    require(snippet in combined, f"{run_dir}: combined command missing {snippet!r}")
  for snippet in run_required:
    require(snippet in run_text, f"{run_dir}: run command missing {snippet!r}")
    require(snippet in combined, f"{run_dir}: combined command missing {snippet!r}")


def validate_metadata(
  run_dir: Path,
  metadata: dict[str, Any],
  case_id: str,
  pair_id: str,
  solver: str,
  config: dict[str, int],
) -> None:
  require(metadata.get("case_id") == case_id, f"{run_dir}: metadata case mismatch")
  require(metadata.get("pair_id") == pair_id, f"{run_dir}: metadata pair mismatch")
  normalized_solver = str(metadata.get("solver", "")).lower().replace("-", "")
  require(normalized_solver == solver, f"{run_dir}: metadata solver mismatch")
  metadata["solver"] = normalized_solver
  expected = {
    "height": EXPECTED_HEIGHT,
    "width": EXPECTED_WIDTH,
    "pe_count": EXPECTED_PE_COUNT,
    "pe_length": config["pe_length"],
    "z_dim": config["z_dim"],
    "matrix_order": EXPECTED_PE_COUNT * config["z_dim"],
    "max_iterations": EXPECTED_MAX_ITERATIONS,
    "channels": EXPECTED_CHANNELS,
    "architecture": "wse3",
  }
  for field, expected_value in expected.items():
    require(
      metadata.get(field) == expected_value,
      f"{run_dir}: metadata {field}={metadata.get(field)!r}, expected {expected_value!r}",
    )
  for field, expected_value in (
    ("block_size", 2),
    ("fabric_width", 13),
    ("fabric_height", 6),
    ("fabric_offset_x", 4),
    ("fabric_offset_y", 1),
    ("width_west_buf", 0),
    ("width_east_buf", 0),
  ):
    if field in metadata:
      require(metadata[field] == expected_value, f"{run_dir}: metadata {field} mismatch")
  driver = metadata.get("driver")
  require(
    isinstance(driver, str)
    and Path(driver).name == driver
    and driver == "run_spd_scaling.py",
    f"{run_dir}: unexpected driver {driver!r}",
  )
  if "driver_kind" in metadata:
    require(metadata["driver_kind"] == "host_driven", f"{run_dir}: driver kind mismatch")
  if "matrix_class" in metadata:
    require(
      metadata["matrix_class"] in ("spd", "symmetric_positive_definite"),
      f"{run_dir}: matrix class mismatch",
    )
  require(
    metadata.get("timing_scope")
    == "device_tic_before_initial_residual_through_toc_after_convergence_loop_with_per_iteration_scalar_d2h",
    f"{run_dir}: timing scope mismatch",
  )
  require(metadata.get("device_clock_mhz") == 850, f"{run_dir}: device clock mismatch")
  require(
    metadata.get("expected_problem_fingerprint_sha256") is not None,
    f"{run_dir}: expected fingerprint is missing from metadata",
  )
  for key, value in metadata.items():
    if key.endswith("_sha256") and value is not None:
      require(
        isinstance(value, str) and HEX64.fullmatch(value) is not None,
        f"{run_dir}: malformed provenance hash {key}",
      )


def validate_status_and_wall(run_dir: Path, metadata: dict[str, Any]) -> None:
  compile_exit = scalar(run_dir / "compile_exit_code.txt", int)
  run_exit = scalar(run_dir / "run_exit_code.txt", int)
  exit_code = scalar(run_dir / "exit_code.txt", int)
  require((compile_exit, run_exit, exit_code) == (0, 0, 0), f"{run_dir}: nonzero status")
  for field, value in (
    ("compile_exit_code", compile_exit),
    ("run_exit_code", run_exit),
    ("exit_code", exit_code),
  ):
    if field in metadata:
      require(metadata[field] == value, f"{run_dir}: metadata {field} mismatch")
  compile_seconds = finite_nonnegative(
    scalar(run_dir / "compile_seconds.txt", float), f"{run_dir}: compile seconds"
  )
  run_seconds = finite_nonnegative(
    scalar(run_dir / "run_wall_seconds.txt", float), f"{run_dir}: run seconds"
  )
  total_seconds = finite_nonnegative(
    scalar(run_dir / "total_wall_seconds.txt", float), f"{run_dir}: total seconds"
  )
  require(compile_seconds > 0 and run_seconds > 0 and total_seconds > 0, f"{run_dir}: zero wall field")
  close(
    total_seconds,
    compile_seconds + run_seconds,
    f"{run_dir}: total wall",
    rel=0.02,
    abs_=0.1,
  )
  for field, value in (
    ("compile_seconds", compile_seconds),
    ("run_wall_seconds", run_seconds),
    ("total_wall_seconds", total_seconds),
  ):
    if field in metadata:
      close(float(metadata[field]), value, f"{run_dir}: metadata {field}")


def validate_history(
  text: str,
  solver: str,
  tol_squared: float,
  maximum: int,
  rhs_l2: float,
  label: str,
) -> dict[str, Any]:
  wse = history(text, solver, "WSE")
  host = history(text, solver, "HOST")
  require(bool(wse), f"{label}: missing WSE history")
  require(bool(host), f"{label}: missing host history")
  for location, values in (("WSE", wse), ("host", host)):
    require(
      [index for index, _ in values] == list(range(len(values))),
      f"{label}: noncontiguous {location} history",
    )
    for _, value in values:
      finite_nonnegative(value, f"{label}: {location} residual scalar")

  iterations = exactly_one(r"^wse_iterations = (\d+)$", text, "WSE iterations", int)
  require(iterations == wse[-1][0], f"{label}: WSE iteration count mismatch")
  require(len(wse) == iterations + 1, f"{label}: WSE history length mismatch")
  require(iterations < maximum, f"{label}: solver reached iteration cap")
  require(
    all(value > tol_squared for _, value in wse[:-1]),
    f"{label}: WSE convergence occurred before final iteration",
  )
  require(wse[-1][1] <= tol_squared, f"{label}: final WSE residual exceeds tol^2")
  close(wse[0][1], rhs_l2 * rhs_l2, f"{label}: initial WSE residual", rel=3e-6, abs_=0.01)

  scalar_name = "rho" if solver == "cg" else "xi"
  prefix = "CG" if solver == "cg" else "BICGSTAB"
  final_match = re.findall(
    rf"^\[{prefix}-HOST\] final: {scalar_name} = ({FLOAT}), k = (\d+)$",
    text,
    flags=re.MULTILINE,
  )
  require(len(final_match) == 1, f"{label}: missing unique host-final record")
  host_final_scalar = float(final_match[0][0])
  host_iterations = int(final_match[0][1])
  require(host_iterations == host[-1][0] == iterations, f"{label}: host/WSE iteration mismatch")
  require(len(host) == len(wse), f"{label}: host/WSE history length mismatch")
  for (host_i, host_value), (wse_i, wse_value) in zip(host, wse):
    require(host_i == wse_i, f"{label}: host/WSE index mismatch")
    close(host_value, wse_value, f"{label}: host/WSE scalar iter {host_i}", rel=5e-4, abs_=1e-3)
  close(host_final_scalar, wse[-1][1], f"{label}: host/WSE final scalar", rel=5e-4, abs_=1e-3)
  return {"iterations": iterations, "initial": wse[0][1], "final": wse[-1][1]}


def validate_record(
  log_path: Path,
  results_dir: Path,
  cases: dict[str, dict[str, int]],
  contract: dict[str, dict[str, Any]],
) -> dict[str, Any]:
  relative = log_path.resolve().relative_to(results_dir.resolve())
  require(len(relative.parts) == 4, f"unexpected result depth: {relative}")
  case_id, pair_id, solver, filename = relative.parts
  require(filename == "run.log", f"unexpected result filename: {filename}")
  require(case_id in cases, f"unconfigured result case: {case_id}")
  require(bool(SAFE_ID.fullmatch(pair_id)), f"unsafe pair id: {pair_id}")
  require(solver in SOLVERS, f"unexpected solver directory: {solver}")
  run_dir = log_path.parent
  metadata = load_metadata(run_dir)
  config = cases[case_id]
  validate_metadata(run_dir, metadata, case_id, pair_id, solver, config)
  validate_commands(run_dir, metadata)
  validate_status_and_wall(run_dir, metadata)

  text = log_path.read_text(encoding="utf-8", errors="replace")
  require(text.count("SUCCESS!") == 1, f"{run_dir}: expected one final SUCCESS marker")
  require(
    re.search(r"(?<![A-Za-z0-9_])(?:nan|inf)(?![A-Za-z0-9_])", text, re.I)
    is None,
    f"{run_dir}: log contains NaN or infinity",
  )
  require("breakdown" not in text.lower(), f"{run_dir}: solver breakdown reported")
  config_match = re.findall(
    r"^width=(\d+), height=(\d+), pe_length=(\d+), zDim=(\d+), blockSize=(\d+)$",
    text,
    flags=re.MULTILINE,
  )
  require(len(config_match) == 1, f"{run_dir}: missing unique printed configuration")
  require(
    tuple(map(int, config_match[0]))
    == (EXPECTED_WIDTH, EXPECTED_HEIGHT, config["pe_length"], config["z_dim"], 2),
    f"{run_dir}: printed configuration mismatch",
  )

  expected_n = EXPECTED_PE_COUNT * config["z_dim"]
  expected_nnz = 148 * config["z_dim"] - 48
  matrix = re.findall(
    r"^Load matrix A, (\d+)-by-(\d+) with (\d+) nonzeros$",
    text,
    flags=re.MULTILINE,
  )
  require(len(matrix) == 1, f"{run_dir}: missing unique matrix record")
  rows, cols, nnz = map(int, matrix[0])
  require((rows, cols, nnz) == (expected_n, expected_n, expected_nnz), f"{run_dir}: matrix mismatch")
  require(
    exactly_one(r"^matrix_order = (\d+)$", text, "matrix order", int) == expected_n,
    f"{run_dir}: matrix_order mismatch",
  )
  require(
    exactly_one(r"^matrix_nnz = (\d+)$", text, "matrix nnz", int) == expected_nnz,
    f"{run_dir}: matrix_nnz mismatch",
  )
  require(
    exactly_one(r"^matrix_class = (.+)$", text, "matrix class", str)
    == "symmetric_positive_definite",
    f"{run_dir}: matrix class mismatch",
  )
  for field in ("matrix_symmetry_exact", "cholesky_spd", "matrix_spd_verified"):
    require(
      exactly_one(rf"^{field} = (True|False)$", text, field, str) == "True",
      f"{run_dir}: {field} is false",
    )
  eigen_min = finite_nonnegative(
    exactly_one(rf"^min_eigenvalue_f64 = ({FLOAT})$", text, "minimum eigenvalue"),
    f"{run_dir}: minimum eigenvalue",
  )
  eigen_max = finite_nonnegative(
    exactly_one(rf"^max_eigenvalue_f64 = ({FLOAT})$", text, "maximum eigenvalue"),
    f"{run_dir}: maximum eigenvalue",
  )
  condition = finite_nonnegative(
    exactly_one(rf"^condition_2_spd_f64 = ({FLOAT})$", text, "condition number"),
    f"{run_dir}: condition number",
  )
  require(eigen_min > 0 and eigen_max >= eigen_min, f"{run_dir}: invalid SPD spectrum")
  close(condition, eigen_max / eigen_min, f"{run_dir}: condition number", rel=2e-12, abs_=1e-12)
  require(
    exactly_one(rf"^x0_l2 = ({FLOAT})$", text, "x0 norm") == 0.0,
    f"{run_dir}: x0 is not zero",
  )

  schema = exactly_one(
    r"^problem_fingerprint_schema = (.+)$", text, "fingerprint schema", str
  )
  require(schema == "cg-spd-problem-v1", f"{run_dir}: fingerprint schema mismatch")
  fingerprint = exactly_one(
    r"^problem_fingerprint_sha256 = ([0-9a-f]{64})$", text, "fingerprint", str
  )
  require(
    fingerprint == contract[case_id]["problem_fingerprint_sha256"],
    f"{run_dir}: fingerprint differs from input contract",
  )
  if config["z_dim"] == 8:
    require(fingerprint == EXPECTED_Z8_FINGERPRINT, f"{run_dir}: z=8 regression fingerprint mismatch")
  require(
    metadata.get("problem_fingerprint_sha256") == fingerprint,
    f"{run_dir}: metadata/log fingerprint mismatch",
  )
  require(
    metadata.get("expected_problem_fingerprint_sha256") == fingerprint,
    f"{run_dir}: expected/observed metadata fingerprint mismatch",
  )

  eps = exactly_one(rf"^eps = ({FLOAT})$", text, "epsilon")
  rhs_l2 = exactly_one(rf"^\|b\| = ({FLOAT})$", text, "RHS L2")
  tol = exactly_one(rf"^tol = ({FLOAT})$", text, "tolerance")
  close(eps, EXPECTED_EPS, f"{run_dir}: epsilon", rel=0, abs_=0)
  close(tol, eps * rhs_l2, f"{run_dir}: tolerance", rel=3e-7, abs_=1e-7)
  tol_squared = tol * tol
  history_values = validate_history(
    text, solver, tol_squared, EXPECTED_MAX_ITERATIONS, rhs_l2, str(run_dir)
  )
  recursive_squared = exactly_one(
    rf"^recursive_residual_squared = ({FLOAT})$", text, "recursive squared residual"
  )
  recursive_l2 = exactly_one(
    rf"^recursive_residual_l2 = ({FLOAT})$", text, "recursive L2"
  )
  recursive_relative = exactly_one(
    rf"^recursive_relative_residual_l2 = ({FLOAT})$",
    text,
    "recursive relative L2",
  )
  close(recursive_squared, history_values["final"], f"{run_dir}: final recursive scalar", rel=2e-7)
  close(recursive_l2, math.sqrt(recursive_squared), f"{run_dir}: recursive L2", rel=2e-7)
  close(recursive_relative, recursive_l2 / rhs_l2, f"{run_dir}: recursive relative L2", rel=3e-7)

  fresh_l2 = finite_nonnegative(
    exactly_one(rf"^fresh_residual_l2 = ({FLOAT})$", text, "fresh L2"),
    f"{run_dir}: fresh L2",
  )
  fresh_relative = finite_nonnegative(
    exactly_one(rf"^fresh_relative_residual_l2 = ({FLOAT})$", text, "fresh relative L2"),
    f"{run_dir}: fresh relative L2",
  )
  fresh_linf = finite_nonnegative(
    exactly_one(rf"^fresh_residual_linf = ({FLOAT})$", text, "fresh Linf"),
    f"{run_dir}: fresh Linf",
  )
  matrix_linf = finite_nonnegative(
    exactly_one(rf"^matrix_linf = ({FLOAT})$", text, "matrix Linf"),
    f"{run_dir}: matrix Linf",
  )
  solution_linf = finite_nonnegative(
    exactly_one(rf"^solution_linf = ({FLOAT})$", text, "solution Linf"),
    f"{run_dir}: solution Linf",
  )
  rhs_linf = finite_nonnegative(
    exactly_one(rf"^rhs_linf = ({FLOAT})$", text, "RHS Linf"),
    f"{run_dir}: RHS Linf",
  )
  backward = finite_nonnegative(
    exactly_one(rf"^relative_backward_error = ({FLOAT})$", text, "backward error"),
    f"{run_dir}: backward error",
  )
  exact_error = finite_nonnegative(
    exactly_one(
      rf"^float64_solution_error_linf = ({FLOAT})$", text, "float64 solution error"
    ),
    f"{run_dir}: float64 solution error",
  )
  discrepancy = finite_nonnegative(
    exactly_one(
      rf"^host_wse_linf_discrepancy = ({FLOAT})$", text, "host/WSE discrepancy"
    ),
    f"{run_dir}: host/WSE discrepancy",
  )
  close(fresh_relative, fresh_l2 / rhs_l2, f"{run_dir}: fresh relative L2", rel=3e-7, abs_=2e-9)
  denominator = matrix_linf * solution_linf + rhs_linf
  require(denominator > 0, f"{run_dir}: invalid backward-error denominator")
  close(backward, fresh_linf / denominator, f"{run_dir}: backward error", rel=3e-7, abs_=2e-10)
  require(fresh_relative <= EXPECTED_EPS, f"{run_dir}: fresh relative residual exceeds 1e-3")
  require(backward <= EXPECTED_EPS, f"{run_dir}: backward error exceeds 1e-3")
  require(discrepancy <= 2.0e-4, f"{run_dir}: host/WSE discrepancy exceeds 2e-4")
  require(exact_error >= 0, f"{run_dir}: invalid exact-solution error")

  cycles = exactly_one(r"^cycles_send = (\d+) cycles$", text, "device cycles", int)
  runtime_us = exactly_one(rf"^time_send = ({FLOAT}) us$", text, "device runtime")
  require(cycles > 0 and runtime_us > 0, f"{run_dir}: nonpositive device timing")
  close(runtime_us, cycles / 850.0, f"{run_dir}: cycles/850", rel=1e-12, abs_=1e-12)

  return {
    "case_id": case_id,
    "pair_id": pair_id,
    "solver": solver,
    "z_dim": config["z_dim"],
    "matrix_rows": rows,
    "matrix_nnz": nnz,
    "fingerprint": fingerprint,
    "eigen_min": eigen_min,
    "eigen_max": eigen_max,
    "condition": condition,
    "rhs_l2": rhs_l2,
    "tol": tol,
    "iterations": history_values["iterations"],
    "cycles": cycles,
    "runtime_us": runtime_us,
    "fresh_relative": fresh_relative,
    "backward": backward,
    "execution_position": metadata.get("execution_position"),
  }


def validate_pairs(records: list[dict[str, Any]], cases: dict[str, dict[str, int]]) -> None:
  require(len(records) == 8, f"expected eight solver records, found {len(records)}")
  grouped: dict[tuple[str, str], list[dict[str, Any]]] = {}
  for record in records:
    grouped.setdefault((record["case_id"], record["pair_id"]), []).append(record)
  require(len(grouped) == 4, f"expected four pairs, found {len(grouped)}")
  require({case for case, _ in grouped} == set(cases), "result case set mismatch")
  for case_id in cases:
    case_groups = [group for (case, _), group in grouped.items() if case == case_id]
    require(len(case_groups) == 1, f"{case_id}: expected exactly one pair")
    group = case_groups[0]
    require(len(group) == 2, f"{case_id}: pair does not contain two records")
    by_solver = {record["solver"]: record for record in group}
    require(set(by_solver) == set(SOLVERS), f"{case_id}: pair solver set mismatch")
    cg = by_solver["cg"]
    bicgstab = by_solver["bicgstab"]
    positions = {cg["execution_position"], bicgstab["execution_position"]}
    require(positions == {1, 2}, f"{case_id}: execution positions must be 1 and 2")
    for field in ("z_dim", "matrix_rows", "matrix_nnz", "fingerprint"):
      require(cg[field] == bicgstab[field], f"{case_id}: paired {field} mismatch")
    for field in ("eigen_min", "eigen_max", "condition", "rhs_l2", "tol"):
      close(cg[field], bicgstab[field], f"{case_id}: paired {field}", rel=1e-12, abs_=1e-12)

  # Select one record per case explicitly; record traversal order is not assumed.
  one_per_case = []
  for z_dim in EXPECTED_Z:
    matches_for_z = [record for record in records if record["z_dim"] == z_dim]
    require(len(matches_for_z) == 2, f"z={z_dim}: expected two solver records")
    one_per_case.append(matches_for_z[0])
  orders = [record["matrix_rows"] for record in one_per_case]
  require(
    all(left < right for left, right in zip(orders, orders[1:])),
    f"matrix order is not strictly monotonic with z: {orders}",
  )


def validate_pair_manifests(
  results_dir: Path,
  records: list[dict[str, Any]],
  cases: dict[str, dict[str, int]],
  contract: dict[str, dict[str, Any]],
) -> None:
  grouped: dict[tuple[str, str], dict[str, dict[str, Any]]] = {}
  for record in records:
    grouped.setdefault((record["case_id"], record["pair_id"]), {})[
      record["solver"]
    ] = record
  for (case_id, pair_id), by_solver in grouped.items():
    pair_dir = results_dir / case_id / pair_id
    pair_path = pair_dir / "pair.json"
    require(pair_path.is_file(), f"missing pair manifest: {pair_path}")
    try:
      pair = json.loads(pair_path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
      raise AssertionError(f"invalid pair manifest: {pair_path}") from exc
    config = cases[case_id]
    expected_fingerprint = contract[case_id]["problem_fingerprint_sha256"]
    expected = {
      "case_id": case_id,
      "pair_id": pair_id,
      "height": EXPECTED_HEIGHT,
      "width": EXPECTED_WIDTH,
      "pe_length": config["pe_length"],
      "z_dim": config["z_dim"],
      "max_iterations": EXPECTED_MAX_ITERATIONS,
      "channels": EXPECTED_CHANNELS,
      "expected_problem_fingerprint_sha256": expected_fingerprint,
      "cg_problem_fingerprint_sha256": expected_fingerprint,
      "bicgstab_problem_fingerprint_sha256": expected_fingerprint,
      "cg_exit_code": 0,
      "bicgstab_exit_code": 0,
      "pair_exit_code": 0,
    }
    for field, expected_value in expected.items():
      require(
        pair.get(field) == expected_value,
        f"{pair_path}: {field}={pair.get(field)!r}, expected {expected_value!r}",
      )
    order = pair.get("execution_order")
    require(
      isinstance(order, list) and len(order) == 2 and set(order) == set(SOLVERS),
      f"{pair_path}: invalid execution order",
    )
    for position, solver in enumerate(order, start=1):
      require(
        by_solver[solver]["execution_position"] == position,
        f"{pair_path}: execution position does not match solver metadata",
      )
    pair_wall = finite_nonnegative(pair.get("pair_wall_seconds"), f"{pair_path}: pair wall")
    require(pair_wall > 0, f"{pair_path}: pair wall must be positive")
    require(
      scalar(pair_dir / "pair_exit_code.txt", int) == 0,
      f"{pair_path}: nonzero pair status file",
    )


def compare_csv(path: Path, fields: list[str], expected: list[dict[str, Any]]) -> None:
  if not path.is_file():
    fail(f"missing summary CSV: {path}")
  with path.open(encoding="utf-8", newline="") as stream:
    reader = csv.DictReader(stream)
    actual = list(reader)
    require(reader.fieldnames == fields, f"{path}: summary field mismatch")
  require(len(actual) == len(expected), f"{path}: summary row-count mismatch")
  for index, (actual_row, expected_row) in enumerate(zip(actual, expected), start=2):
    for field in fields:
      expected_value = expected_row[field]
      expected_text = "" if expected_value is None else str(expected_value)
      require(
        actual_row[field] == expected_text,
        f"{path}:{index} {field}: {actual_row[field]!r} != {expected_text!r}",
      )


def compare_markdown(path: Path, expected: str) -> None:
  if not path.is_file():
    fail(f"missing summary Markdown: {path}")
  actual = path.read_text(encoding="utf-8")
  require(actual == expected, f"Markdown summary does not reconstruct exactly: {path}")


def main() -> None:
  args = parse_args()
  try:
    cases = read_cases(args.cases.resolve())
    contract = read_contract(args.input_contract.resolve(), cases)
    results_dir = args.results_dir.resolve()
    require(results_dir.is_dir(), f"results directory not found: {results_dir}")
    logs = sorted(results_dir.glob("*/*/*/run.log"))
    require(len(logs) == 8, f"expected exactly eight run.log records, found {len(logs)}")
    validated = [
      validate_record(log, results_dir, cases, contract) for log in logs
    ]
    validate_pairs(validated, cases)
    validate_pair_manifests(results_dir, validated, cases, contract)

    solver_rows, paired_rows = collect_rows(results_dir)
    require(len(solver_rows) == 8, "summarizer did not reconstruct eight solver rows")
    require(len(paired_rows) == 4, "summarizer did not reconstruct four paired rows")
    require(all(row["sdk_success"] for row in solver_rows), "solver summary contains failure")
    require(all(row["pair_success"] for row in paired_rows), "paired summary contains invalid pair")
    require(
      [row["matrix_rows"] for row in paired_rows]
      == sorted(row["matrix_rows"] for row in paired_rows),
      "paired summary is not monotonic in matrix order",
    )
    compare_csv(args.solver_summary.resolve(), SOLVER_FIELDS, solver_rows)
    compare_csv(args.paired_summary.resolve(), PAIRED_FIELDS, paired_rows)
    compare_markdown(
      args.solver_markdown.resolve(), render_solver_markdown(solver_rows)
    )
    compare_markdown(
      args.paired_markdown.resolve(), render_paired_markdown(paired_rows)
    )
  except (AssertionError, KeyError, OSError, TypeError, ValueError) as exc:
    raise SystemExit(f"Validation failed: {exc}") from exc

  print(
    "Validated 8 successful solver records: exactly one matched CG/BiCGStab "
    "pair for each z in {4,8,16,32}."
  )
  for row in paired_rows:
    print(
      f"{row['case_id']}: N={row['matrix_rows']}, "
      f"iterations(CG/BiCGStab)={row['cg_iterations']}/{row['bicgstab_iterations']}, "
      f"cycles(CG/BiCGStab)={row['cg_device_cycles']}/{row['bicgstab_device_cycles']}, "
      f"CG/BiCGStab={row['cg_over_bicgstab_cycle_ratio']:.6f}"
    )


if __name__ == "__main__":
  main()
