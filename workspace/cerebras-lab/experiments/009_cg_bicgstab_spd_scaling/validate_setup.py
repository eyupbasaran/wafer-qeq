#!/usr/bin/env python3

"""Strict static validation for the matched CG/BiCGStab scaling setup."""

from __future__ import annotations

import argparse
import ast
import csv
import hashlib
import importlib.util
import json
import os
import sys
from pathlib import Path
from types import ModuleType
from typing import Any, Iterable


CASE_FIELDS = (
  "case_id",
  "height",
  "width",
  "pe_length",
  "z_dim",
  "max_iterations",
  "channels",
)

EXPECTED_CASES = (
  ("fixed_4x6_z4", 4, 6, 4, 4, 20, 1),
  ("fixed_4x6_z8", 4, 6, 8, 8, 20, 1),
  ("fixed_4x6_z16", 4, 6, 16, 16, 20, 1),
  ("fixed_4x6_z32", 4, 6, 32, 32, 20, 1),
)

SUPPORTED_SOURCE_SHA256 = {
  "cg": {
    "21f89e85c7f26006e951a54f1d492919445bac678faf0b034be62915e77162be",
  },
  "bicgstab": {
    "9f98441e5e6201b599359212321d5e8399e4926a944e8fe151e763080a0d59a3",
    "8eb3410ebb0be477b514a1a2b3c9cb170a1c9ac3aee7966807da01651d8d4557",
  },
}

EXPECTED_FINGERPRINT_COMPONENTS = [
  "matrix_shape:<i8",
  "A_row:<i8",
  "A_col:<i8",
  "A_value:<f4",
  "b:<f4",
  "x0:<f4",
]

EXPECTED_CONTRACT_VALUES: dict[str, Any] = {
  "schema_version": 1,
  "profile": "bicgstab_sdk_baseline_fixed_4x6_scaling",
  "fingerprint_schema": "cg-spd-problem-v1",
  "numeric_type": "float32",
  "matrix": {
    "stencil": "seven_point",
    "off_diagonal_coefficients": [-1, -1, -1, -1, -1, -1],
    "center_coefficient": "6 + PE column index j",
    "boundary_condition": "zero outside the finite 3D domain",
    "class": "symmetric_positive_definite",
  },
  "rhs": (
    "reshape(arange(height*width*pe_length), "
    "(height,width,pe_length)) + 1, transferred in SDK column-major HWL order"
  ),
  "initial_guess": "all-zero float32 vector",
  "relative_tolerance": 0.001,
  "max_iterations": 20,
  "architecture": "wse3",
  "channels": 1,
  "block_size": 2,
  "fabric_offsets": [4, 1],
  "fabric_dimensions": [13, 6],
  "width_west_buffer": 0,
  "width_east_buffer": 0,
  "device_clock_mhz": 850,
}

COMMON_GENERATED_MARKERS = (
  "def problem_fingerprint(A_csr, b_1d, x0_1d):",
  "x = np.zeros((height, width, pe_length), dtype=np.float32)",
  "stencil_coeff[(i, j, 6)] = 6 + j  # center",
  "assert b_1d.size == nrows and x_1d.size == nrows",
  "assert np.count_nonzero(x_1d) == 0",
  "matrix_spd_verified",
  "problem_fingerprint_schema = cg-spd-problem-v1",
  "problem_fingerprint_sha256 = {fingerprint}",
  "wse_iterations = {k}",
  "recursive_residual_squared",
  "fresh_relative_residual_l2",
  "relative_backward_error",
  "float64_solution_error_linf",
  "host_wse_linf_discrepancy",
  'assert fresh_relative_residual_l2 <= eps, "fresh relative residual is too large"',
)


def parse_args() -> argparse.Namespace:
  parser = argparse.ArgumentParser()
  parser.add_argument("--worktree", required=True, type=Path)
  parser.add_argument("--source-root", required=True, type=Path)
  parser.add_argument("--cases", required=True, type=Path)
  parser.add_argument("--contract", required=True, type=Path)
  parser.add_argument("--driver-manifest", required=True, type=Path)
  return parser.parse_args()


def fail(message: str) -> None:
  raise SystemExit(message)


def require_file(path: Path, label: str) -> Path:
  try:
    resolved = path.resolve(strict=True)
  except OSError as exc:
    fail(f"Missing {label}: {path} ({exc})")
  if not resolved.is_file():
    fail(f"Expected {label} to be a file: {resolved}")
  return resolved


def require_dir(path: Path, label: str) -> Path:
  try:
    resolved = path.resolve(strict=True)
  except OSError as exc:
    fail(f"Missing {label}: {path} ({exc})")
  if not resolved.is_dir():
    fail(f"Expected {label} to be a directory: {resolved}")
  return resolved


def sha256(path: Path) -> str:
  digest = hashlib.sha256()
  with path.open("rb") as stream:
    for chunk in iter(lambda: stream.read(1024 * 1024), b""):
      digest.update(chunk)
  return digest.hexdigest()


def load_module(path: Path, name: str) -> ModuleType:
  module_path = require_file(path, name)
  spec = importlib.util.spec_from_file_location(name, module_path)
  if spec is None or spec.loader is None:
    fail(f"Could not load {name} from {module_path}")
  module = importlib.util.module_from_spec(spec)
  sys.modules[name] = module
  try:
    spec.loader.exec_module(module)
  except Exception as exc:  # pragma: no cover - surfaced as a setup failure
    fail(f"Could not import {name}: {exc}")
  return module


def read_exact_cases(path: Path) -> list[dict[str, int | str]]:
  cases_path = require_file(path, "cases table")
  observed: list[tuple[str, int, int, int, int, int, int]] = []
  rows: list[dict[str, int | str]] = []
  with cases_path.open(encoding="utf-8", newline="") as stream:
    reader = csv.DictReader(stream, delimiter="\t")
    if tuple(reader.fieldnames or ()) != CASE_FIELDS:
      fail(
        f"Unexpected cases header {reader.fieldnames}; expected {list(CASE_FIELDS)}"
      )
    for line_number, row in enumerate(reader, start=2):
      case_id = row.get("case_id", "")
      if not case_id:
        fail(f"Missing case_id on cases line {line_number}")
      try:
        values = tuple(int(row[field]) for field in CASE_FIELDS[1:])
      except (KeyError, TypeError, ValueError) as exc:
        fail(f"Invalid integer on cases line {line_number}: {exc}")
      if any(value <= 0 for value in values):
        fail(f"Non-positive parameter on cases line {line_number}")
      record = (case_id, *values)
      observed.append(record)
      rows.append(
        {
          "case_id": case_id,
          **dict(zip(CASE_FIELDS[1:], values, strict=True)),
        }
      )
  if tuple(observed) != EXPECTED_CASES:
    fail(
      "Cases must be exactly the ordered fixed 4x6 scaling set "
      "z=pe_length={4,8,16,32}, max_iterations=20, channels=1"
    )
  return rows


def validate_contract(
    contract_path: Path,
    cases_path: Path,
    independent_contract: ModuleType,
) -> None:
  path = require_file(contract_path, "input contract")
  try:
    contract = json.loads(path.read_text(encoding="utf-8"))
  except (OSError, UnicodeError, json.JSONDecodeError) as exc:
    fail(f"Invalid input contract {path}: {exc}")
  if not isinstance(contract, dict):
    fail("Input contract must be a JSON object")

  for key, expected in EXPECTED_CONTRACT_VALUES.items():
    if contract.get(key) != expected:
      fail(f"Input contract field {key!r} differs from the pinned scaling contract")

  try:
    reconstructed_cases = independent_contract.read_cases(cases_path)
    reconstructed_records = [
      independent_contract.reconstruct(case) for case in reconstructed_cases
    ]
  except (AttributeError, OSError, TypeError, ValueError, SystemExit) as exc:
    fail(f"Independent input-contract reconstruction failed: {exc}")

  computed_subset = {
    "schema_version": 1,
    "profile": "bicgstab_sdk_baseline_fixed_4x6_scaling",
    "fingerprint_schema": "cg-spd-problem-v1",
    "records": reconstructed_records,
  }
  expected_subset = {
    "schema_version": contract.get("schema_version"),
    "profile": contract.get("profile"),
    "fingerprint_schema": contract.get("fingerprint_schema"),
    "records": contract.get("records"),
  }
  if computed_subset != expected_subset:
    fail("Input contract records do not match independent reconstruction")


def relative_file_map(root: Path, suffix: str | None = None) -> dict[str, str]:
  result: dict[str, str] = {}
  for path in sorted(root.rglob("*")):
    if path.is_symlink():
      if suffix is None or path.name.endswith(suffix):
        result[path.relative_to(root).as_posix()] = (
          "symlink:" + os.readlink(path)
        )
    elif path.is_file() and (suffix is None or path.name.endswith(suffix)):
      result[path.relative_to(root).as_posix()] = "file:" + sha256(path)
  return result


def compare_tree(
    staged: Path,
    source: Path,
    label: str,
    suffix: str | None = None,
) -> None:
  staged_root = require_dir(staged, f"staged {label}")
  source_tree = require_dir(source, f"source {label}")
  staged_map = relative_file_map(staged_root, suffix)
  source_map = relative_file_map(source_tree, suffix)
  if not source_map:
    fail(f"Source {label} has no files to compare: {source_tree}")
  if staged_map != source_map:
    missing = sorted(set(source_map) - set(staged_map))
    extra = sorted(set(staged_map) - set(source_map))
    changed = sorted(
      key
      for key in set(source_map) & set(staged_map)
      if source_map[key] != staged_map[key]
    )
    details = []
    if missing:
      details.append(f"missing={missing[:3]}")
    if extra:
      details.append(f"extra={extra[:3]}")
    if changed:
      details.append(f"changed={changed[:3]}")
    fail(f"Staged {label} differs from SDK source ({'; '.join(details)})")


def resolve_manifest_path(value: Any, manifest_path: Path, field: str) -> Path:
  if not isinstance(value, str) or not value:
    fail(f"Driver manifest {field} must be a non-empty path string")
  candidate = Path(value)
  if not candidate.is_absolute():
    candidate = manifest_path.parent / candidate
  return require_file(candidate, f"driver manifest {field}")


def require_markers(path: Path, text: str, markers: Iterable[str]) -> None:
  for marker in markers:
    if marker not in text:
      fail(f"Generated driver {path} is missing marker {marker!r}")


def assignment_value(tree: ast.AST, name: str, path: Path) -> str:
  matches: list[ast.AST] = []
  for node in ast.walk(tree):
    if isinstance(node, ast.Assign):
      for target in node.targets:
        if isinstance(target, ast.Name) and target.id == name:
          matches.append(node.value)
    elif isinstance(node, ast.AnnAssign):
      if isinstance(node.target, ast.Name) and node.target.id == name:
        matches.append(node.value)
  if len(matches) != 1:
    fail(f"Expected exactly one assignment to {name!r} in {path}, found {len(matches)}")
  return ast.dump(matches[0], include_attributes=False)


def validate_success_tail(path: Path, text: str, tree: ast.Module) -> None:
  if text.count("SUCCESS!") != 1 or text.count('print("\\nSUCCESS!")') != 1:
    fail(f"Generated driver {path} must contain exactly one canonical SUCCESS marker")
  main_functions = [
    node
    for node in tree.body
    if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef))
    and node.name == "main"
  ]
  if len(main_functions) != 1 or not main_functions[0].body:
    fail(f"Generated driver {path} must contain exactly one non-empty main()")
  final_statement = main_functions[0].body[-1]
  valid = (
    isinstance(final_statement, ast.Expr)
    and isinstance(final_statement.value, ast.Call)
    and isinstance(final_statement.value.func, ast.Name)
    and final_statement.value.func.id == "print"
    and len(final_statement.value.args) == 1
    and isinstance(final_statement.value.args[0], ast.Constant)
    and final_statement.value.args[0].value == "\nSUCCESS!"
  )
  if not valid:
    fail(f"Canonical SUCCESS print is not the final statement of main() in {path}")


def parse_and_compile(path: Path, text: str) -> ast.Module:
  try:
    tree = ast.parse(text, filename=str(path))
    compile(text, str(path), "exec", dont_inherit=True)
  except (SyntaxError, ValueError, TypeError) as exc:
    fail(f"Generated driver is not Python-compilable: {path}: {exc}")
  return tree


def validate_manifest_and_drivers(
    manifest_path: Path,
    worktree: Path,
    source_root: Path,
    generator: ModuleType,
) -> None:
  path = require_file(manifest_path, "scaling driver manifest")
  try:
    manifest = json.loads(path.read_text(encoding="utf-8"))
  except (OSError, UnicodeError, json.JSONDecodeError) as exc:
    fail(f"Invalid driver manifest {path}: {exc}")
  if not isinstance(manifest, dict):
    fail("Driver manifest must be a JSON object")
  if manifest.get("patch_version") != 1:
    fail("Driver manifest patch_version must be 1")
  if manifest.get("problem_fingerprint_schema") != "cg-spd-problem-v1":
    fail("Driver manifest fingerprint schema changed")
  if manifest.get("matrix_class") != "symmetric_positive_definite":
    fail("Driver manifest matrix class changed")
  if manifest.get("fingerprint_components") != EXPECTED_FINGERPRINT_COMPONENTS:
    fail("Driver manifest fingerprint components changed")

  try:
    generator_locks = {
      solver: set(values)
      for solver, values in generator.SUPPORTED_SOURCE_SHA256.items()
    }
  except (AttributeError, TypeError) as exc:
    fail(f"Scaling-driver generator source locks are invalid: {exc}")
  if generator_locks != SUPPORTED_SOURCE_SHA256:
    fail("Scaling-driver generator source locks differ from validator locks")

  records = manifest.get("drivers")
  if not isinstance(records, dict) or set(records) != {"cg", "bicgstab"}:
    fail("Driver manifest must contain exactly CG and BiCGStab records")

  solver_dirs = {
    "cg": "conjugate-gradient",
    "bicgstab": "bicgstab",
  }
  transform_functions = {
    "cg": "transform_cg",
    "bicgstab": "transform_bicgstab",
  }
  source_trees: dict[str, ast.Module] = {}
  generated_trees: dict[str, ast.Module] = {}
  generated_paths: dict[str, Path] = {}

  for solver, directory in solver_dirs.items():
    record = records[solver]
    if not isinstance(record, dict):
      fail(f"Driver manifest record for {solver} must be an object")
    expected_staged_source = (worktree / directory / "run.py").resolve()
    expected_sdk_source = (source_root / directory / "run.py").resolve()
    staged_source = resolve_manifest_path(
      record.get("source"), path, f"drivers.{solver}.source"
    )
    if staged_source != expected_staged_source:
      fail(f"Manifest source for {solver} is not the staged official run.py")
    sdk_source = require_file(expected_sdk_source, f"SDK {solver} run.py")
    if staged_source.read_bytes() != sdk_source.read_bytes():
      fail(f"Staged stock {solver} run.py differs byte-for-byte from SDK source")

    source_digest = sha256(staged_source)
    if source_digest not in SUPPORTED_SOURCE_SHA256[solver]:
      fail(f"Unsupported locked {solver} source SHA-256: {source_digest}")
    if record.get("source_sha256") != source_digest:
      fail(f"Manifest source SHA-256 mismatch for {solver}")

    generated = resolve_manifest_path(
      record.get("output"), path, f"drivers.{solver}.output"
    )
    if generated.parent.resolve() != (worktree / directory).resolve():
      fail(f"Generated {solver} driver is outside its staged solver directory")
    if generated.name == "run.py" or generated.suffix != ".py":
      fail(f"Unsafe generated {solver} driver name: {generated.name}")
    generated_digest = sha256(generated)
    if record.get("output_sha256") != generated_digest:
      fail(f"Manifest generated SHA-256 mismatch for {solver}")

    try:
      stock_text = staged_source.read_text(encoding="utf-8")
      generated_text = generated.read_text(encoding="utf-8")
      transform = getattr(generator, transform_functions[solver])
      expected_text = transform(stock_text)
    except (AttributeError, OSError, UnicodeError, ValueError) as exc:
      fail(f"Could not independently regenerate {solver} driver: {exc}")
    if generated_text != expected_text:
      fail(f"Generated {solver} driver differs from the guarded transformation")

    require_markers(generated, generated_text, COMMON_GENERATED_MARKERS)
    if solver == "cg":
      require_markers(
        generated,
        generated_text,
        ('[CG-HOST]', '[CG-WSE] iter {k}: rho = {rho}'),
      )
    else:
      require_markers(
        generated,
        generated_text,
        ('[BICGSTAB-HOST]', '[BICGSTAB-WSE] iter {k}: xi = {xi}'),
      )

    source_tree = parse_and_compile(staged_source, stock_text)
    generated_tree = parse_and_compile(generated, generated_text)
    validate_success_tail(generated, generated_text, generated_tree)
    for variable in ("b", "b_1d"):
      if assignment_value(source_tree, variable, staged_source) != assignment_value(
          generated_tree, variable, generated
      ):
        fail(f"Generated {solver} driver changed stock {variable} construction")

    source_trees[solver] = source_tree
    generated_trees[solver] = generated_tree
    generated_paths[solver] = generated

  for variable in ("b", "b_1d"):
    cg_value = assignment_value(
      generated_trees["cg"], variable, generated_paths["cg"]
    )
    bicg_value = assignment_value(
      generated_trees["bicgstab"], variable, generated_paths["bicgstab"]
    )
    if cg_value != bicg_value:
      fail(f"Generated CG and BiCGStab drivers disagree on {variable} construction")


def main() -> None:
  args = parse_args()
  worktree = require_dir(args.worktree, "staged benchmarks worktree")
  source_root = require_dir(args.source_root, "SDK benchmarks source root")
  cases_path = require_file(args.cases, "cases table")
  contract_path = require_file(args.contract, "input contract")
  manifest_path = require_file(args.driver_manifest, "scaling driver manifest")

  read_exact_cases(cases_path)
  script_dir = Path(__file__).resolve().parent
  independent_contract = load_module(
    script_dir / "compute_input_contract.py", "scaling_compute_input_contract"
  )
  generator = load_module(
    script_dir / "make_scaling_drivers.py", "scaling_make_drivers"
  )
  validate_contract(contract_path, cases_path, independent_contract)

  compare_tree(
    worktree / "conjugate-gradient" / "src",
    source_root / "conjugate-gradient" / "src",
    "CG CSL source",
    suffix=".csl",
  )
  compare_tree(
    worktree / "bicgstab" / "src",
    source_root / "bicgstab" / "src",
    "BiCGStab CSL source",
    suffix=".csl",
  )
  for library in ("allreduce", "stencil_3d_7pts"):
    compare_tree(
      worktree / "benchmark-libs" / library,
      source_root / "benchmark-libs" / library,
      f"benchmark-libs/{library}",
    )

  validate_manifest_and_drivers(
    manifest_path, worktree, source_root, generator
  )
  print(
    "Static setup validation passed: 4 fixed-grid cases, 2 matched generated "
    "drivers, and unchanged official CSL/shared library sources."
  )


if __name__ == "__main__":
  main()
