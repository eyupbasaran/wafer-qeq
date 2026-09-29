#!/usr/bin/env python3

"""Static validation for the staged controlled CG comparison."""

from __future__ import annotations

import argparse
import csv
from pathlib import Path


EXPECTED_CASES = {
  "square_5x5_z5": (5, 5, 5, 5, 20, 1),
  "rectangle_4x6_z8": (4, 6, 8, 8, 20, 1),
}


def parse_args() -> argparse.Namespace:
  parser = argparse.ArgumentParser()
  parser.add_argument("--example-dir", required=True, type=Path)
  parser.add_argument("--cases", required=True, type=Path)
  parser.add_argument("--driver", default="run_spd_comparison.py")
  parser.add_argument("--minimum-cases", type=int, default=2)
  parser.add_argument("--require-nonsquare", action="store_true")
  return parser.parse_args()


def require_text(path: Path, snippets: tuple[str, ...]) -> str:
  if not path.is_file():
    raise SystemExit(f"Missing required file: {path}")
  text = path.read_text(encoding="utf-8")
  for snippet in snippets:
    if snippet not in text:
      raise SystemExit(f"Expected {snippet!r} in {path}")
  return text


def validate_cases(path: Path, minimum_cases: int, require_nonsquare: bool) -> int:
  expected_fields = [
    "case_id",
    "height",
    "width",
    "pe_length",
    "z_dim",
    "max_iterations",
    "channels",
  ]
  if not path.is_file():
    raise SystemExit(f"Missing cases file: {path}")
  if minimum_cases <= 0:
    raise SystemExit("minimum_cases must be positive")

  seen: dict[str, tuple[int, int, int, int, int, int]] = {}
  has_nonsquare = False
  with path.open(encoding="utf-8", newline="") as stream:
    reader = csv.DictReader(stream, delimiter="\t")
    if reader.fieldnames != expected_fields:
      raise SystemExit(
        f"Unexpected cases header {reader.fieldnames}; expected {expected_fields}"
      )
    for line_number, row in enumerate(reader, start=2):
      case_id = row["case_id"]
      if not case_id or case_id in seen:
        raise SystemExit(f"Invalid or duplicate case id on line {line_number}")
      try:
        values = tuple(int(row[field]) for field in expected_fields[1:])
      except (TypeError, ValueError) as exc:
        raise SystemExit(f"Invalid integer on line {line_number}") from exc
      if any(value <= 0 for value in values):
        raise SystemExit(f"Non-positive parameter on line {line_number}")
      height, width, pe_length, z_dim, _, channels = values
      if z_dim != pe_length:
        raise SystemExit(
          f"Comparison requires z_dim == pe_length on line {line_number}"
        )
      if channels > 16:
        raise SystemExit(f"channels exceeds 16 on line {line_number}")
      has_nonsquare = has_nonsquare or height != width
      seen[case_id] = values

  if len(seen) < minimum_cases:
    raise SystemExit(f"At least {minimum_cases} cases are required")
  if require_nonsquare and not has_nonsquare:
    raise SystemExit("At least one non-square PE rectangle is required")
  if seen != EXPECTED_CASES:
    raise SystemExit(f"Case table differs from controlled baseline: {seen}")
  return len(seen)


def main() -> None:
  args = parse_args()
  example_dir = args.example_dir.resolve()
  benchmarks_dir = example_dir.parent
  libs_dir = benchmarks_dir / "benchmark-libs"

  if Path(args.driver).name != args.driver or not args.driver.endswith(".py"):
    raise SystemExit(f"Unsafe driver filename: {args.driver!r}")

  official = require_text(
    example_dir / "run.py",
    (
      "x = np.arange(height * width * zDim)",
      "stencil_coeff[(i, j, 6)] = 6  # center",
      "from cg import conjugateGradient",
    ),
  )
  derived = require_text(
    example_dir / args.driver,
    (
      "x = np.zeros((height, width, pe_length), dtype=np.float32)",
      "stencil_coeff[(i, j, 6)] = 6 + j  # center",
      "problem_fingerprint_sha256",
      "matrix_spd_verified",
      'print(f"[CG-WSE] iter {k}: rho = {rho}")',
      "wse_iterations",
      "fresh_relative_residual_l2",
      "relative_backward_error",
      "float64_solution_error_linf",
    ),
  )
  if official == derived:
    raise SystemExit("Derived driver unexpectedly equals the official source")

  require_text(
    example_dir / "src" / "kernel.csl",
    ("stencil_mod.spmv", "blas_lib.dot", "reduce_mod.allreduce", "@fmacs"),
  )
  require_text(
    libs_dir / "allreduce" / "pe.csl",
    ("STATE_ROW_REDUCE", "STATE_COL_REDUCE", "STATE_BCAST"),
  )
  require_text(
    libs_dir / "allreduce" / "layout.csl",
    (".width = width", ".height = height"),
  )
  require_text(
    libs_dir / "stencil_3d_7pts" / "pe.csl",
    ("fn spmv",),
  )

  count = validate_cases(
    args.cases.resolve(), args.minimum_cases, args.require_nonsquare
  )
  print(
    f"Static validation passed for {count} controlled CG case(s) using "
    f"{args.driver} in {example_dir}"
  )


if __name__ == "__main__":
  main()
