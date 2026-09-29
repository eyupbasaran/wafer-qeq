#!/usr/bin/env python3

"""Static validation for the staged SDK BiCGStab experiment."""

from __future__ import annotations

import argparse
import csv
from pathlib import Path


def parse_args() -> argparse.Namespace:
  parser = argparse.ArgumentParser()
  parser.add_argument("--example-dir", required=True, type=Path)
  parser.add_argument("--cases", required=True, type=Path)
  parser.add_argument("--driver", default="run.py")
  parser.add_argument("--minimum-cases", type=int, default=2)
  parser.add_argument("--require-nonsquare", action="store_true")
  parser.add_argument("--require-nonsymmetric", action="store_true")
  return parser.parse_args()


def require_text(path: Path, snippets: tuple[str, ...]) -> None:
  if not path.is_file():
    raise SystemExit(f"Missing required file: {path}")
  text = path.read_text(encoding="utf-8")
  for snippet in snippets:
    if snippet not in text:
      raise SystemExit(f"Expected {snippet!r} in {path}")


def validate_cases(path: Path, minimum_cases: int, require_nonsquare: bool) -> int:
  if not path.is_file():
    raise SystemExit(f"Missing cases file: {path}")
  if minimum_cases <= 0:
    raise SystemExit("minimum_cases must be positive")

  expected_fields = [
    "case_id",
    "height",
    "width",
    "pe_length",
    "z_dim",
    "max_iterations",
    "channels",
  ]
  count = 0
  has_nonsquare = False
  case_ids: set[str] = set()
  with path.open(encoding="utf-8", newline="") as stream:
    reader = csv.DictReader(stream, delimiter="\t")
    if reader.fieldnames != expected_fields:
      raise SystemExit(
        f"Unexpected cases header {reader.fieldnames}; expected {expected_fields}"
      )
    for line_number, row in enumerate(reader, start=2):
      case_id = row["case_id"]
      if not case_id or case_id in case_ids:
        raise SystemExit(f"Invalid or duplicate case id on line {line_number}: {case_id!r}")
      case_ids.add(case_id)
      values = {}
      for field in expected_fields[1:]:
        try:
          values[field] = int(row[field])
        except (TypeError, ValueError) as exc:
          raise SystemExit(f"Non-integer {field} on line {line_number}") from exc
        if values[field] <= 0:
          raise SystemExit(f"Non-positive {field} on line {line_number}")
      if values["z_dim"] > values["pe_length"]:
        raise SystemExit(f"z_dim exceeds pe_length on line {line_number}")
      if values["channels"] > 16:
        raise SystemExit(f"channels exceeds 16 on line {line_number}")
      has_nonsquare = has_nonsquare or values["height"] != values["width"]
      count += 1

  if count < minimum_cases:
    raise SystemExit(f"At least {minimum_cases} case(s) are required")
  if require_nonsquare and not has_nonsquare:
    raise SystemExit("At least one non-square PE configuration is required")
  return count


def main() -> None:
  args = parse_args()
  example_dir = args.example_dir.resolve()
  benchmarks_dir = example_dir.parent
  libs_dir = benchmarks_dir / "benchmark-libs"

  if Path(args.driver).name != args.driver or not args.driver.endswith(".py"):
    raise SystemExit(f"Unsafe driver filename: {args.driver!r}")

  driver_snippets = [
    "MemcpyDataType.MEMCPY_32BIT",
    "number of iterations",
    "time_send",
  ]
  if args.require_nonsymmetric:
    driver_snippets.extend(
      (
        "matrix_class = genuinely_nonsymmetric",
        "symmetry_defect_nnz",
        "diagonal_dominance_margin",
        "stencil_profile",
      )
    )

  require_text(
    example_dir / args.driver,
    tuple(driver_snippets),
  )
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

  case_count = validate_cases(
    args.cases.resolve(), args.minimum_cases, args.require_nonsquare
  )
  matrix_label = " genuinely nonsymmetric" if args.require_nonsymmetric else ""
  print(
    f"Static validation passed for {case_count}{matrix_label} case(s) "
    f"using {args.driver} in {example_dir}"
  )


if __name__ == "__main__":
  main()
