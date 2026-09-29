#!/usr/bin/env python3

"""Independently reconstruct and verify the controlled A/b/x0 contract.

This intentionally avoids importing either SDK solver driver.  It recreates
the documented seven-point stencil and column-major host layout, then applies
the canonical cg-spd-problem-v1 hash definition.
"""

from __future__ import annotations

import argparse
import csv
import hashlib
import json
import struct
from pathlib import Path
from typing import Any, Iterable


FIELDS = (
  "case_id",
  "height",
  "width",
  "pe_length",
  "z_dim",
  "max_iterations",
  "channels",
)


def parse_args() -> argparse.Namespace:
  parser = argparse.ArgumentParser()
  parser.add_argument("--cases", required=True, type=Path)
  parser.add_argument("--verify", type=Path)
  return parser.parse_args()


def fingerprint_array(
    digest: Any, name: str, values: Iterable[int | float], dtype: str
) -> None:
  items = list(values)
  if dtype == "<i8":
    payload = struct.pack(f"<{len(items)}q", *items)
  elif dtype == "<f4":
    payload = struct.pack(f"<{len(items)}f", *items)
  else:
    raise ValueError(f"Unsupported canonical dtype: {dtype}")
  digest.update(name.encode("utf-8") + b"\0")
  digest.update(dtype.encode("ascii") + b"\0")
  digest.update(struct.pack("<I", 1))
  digest.update(struct.pack("<Q", len(items)))
  digest.update(payload)


def col_major(h: int, w: int, z: int, height: int, width: int) -> int:
  return h + w * height + z * height * width


def reconstruct(case: dict[str, int | str]) -> dict[str, Any]:
  height = int(case["height"])
  width = int(case["width"])
  length = int(case["z_dim"])
  order = height * width * length

  rows: list[int] = []
  columns: list[int] = []
  values: list[float] = []
  for h in range(height):
    for w in range(width):
      for z in range(length):
        center = col_major(h, w, z, height, width)
        entries = [(center, float(6 + w))]
        if w > 0:
          entries.append((col_major(h, w - 1, z, height, width), -1.0))
        if w < width - 1:
          entries.append((col_major(h, w + 1, z, height, width), -1.0))
        if h > 0:
          entries.append((col_major(h - 1, w, z, height, width), -1.0))
        if h < height - 1:
          entries.append((col_major(h + 1, w, z, height, width), -1.0))
        if z > 0:
          entries.append((col_major(h, w, z - 1, height, width), -1.0))
        if z < length - 1:
          entries.append((col_major(h, w, z + 1, height, width), -1.0))
        for column, value in entries:
          rows.append(center)
          columns.append(column)
          values.append(value)

  sorted_entries = sorted(zip(rows, columns, values), key=lambda item: (item[0], item[1]))
  sorted_rows = [item[0] for item in sorted_entries]
  sorted_columns = [item[1] for item in sorted_entries]
  sorted_values = [item[2] for item in sorted_entries]

  # The SDK first creates b in C-order HWL layout, then serializes it by
  # looping z, PE column, PE row.  Values remain exactly representable in f32.
  b = [
    float((h * width + w) * length + z + 1)
    for z in range(length)
    for w in range(width)
    for h in range(height)
  ]
  x0 = [0.0] * order

  digest = hashlib.sha256()
  digest.update(b"cg-spd-problem-v1\0")
  fingerprint_array(digest, "matrix_shape", (order, order), "<i8")
  fingerprint_array(digest, "A_row", sorted_rows, "<i8")
  fingerprint_array(digest, "A_col", sorted_columns, "<i8")
  fingerprint_array(digest, "A_value", sorted_values, "<f4")
  fingerprint_array(digest, "b", b, "<f4")
  fingerprint_array(digest, "x0", x0, "<f4")

  return {
    "case_id": str(case["case_id"]),
    "height": height,
    "width": width,
    "pe_length": int(case["pe_length"]),
    "z_dim": length,
    "matrix_order": order,
    "matrix_nnz": len(values),
    "problem_fingerprint_sha256": digest.hexdigest(),
  }


def read_cases(path: Path) -> list[dict[str, int | str]]:
  with path.open(encoding="utf-8", newline="") as stream:
    reader = csv.DictReader(stream, delimiter="\t")
    if tuple(reader.fieldnames or ()) != FIELDS:
      raise SystemExit(f"Unexpected cases header: {reader.fieldnames}")
    cases: list[dict[str, int | str]] = []
    for row in reader:
      parsed: dict[str, int | str] = {"case_id": row["case_id"]}
      for field in FIELDS[1:]:
        parsed[field] = int(row[field])
      if parsed["pe_length"] != parsed["z_dim"]:
        raise SystemExit(f"pe_length must equal z_dim for {parsed['case_id']}")
      cases.append(parsed)
  return cases


def main() -> None:
  args = parse_args()
  records = [reconstruct(case) for case in read_cases(args.cases.resolve())]
  computed = {
    "schema_version": 1,
    "profile": "bicgstab_sdk_baseline_fixed_4x6_scaling",
    "fingerprint_schema": "cg-spd-problem-v1",
    "records": records,
  }
  if args.verify is not None:
    expected = json.loads(args.verify.resolve().read_text(encoding="utf-8"))
    expected_subset = {
      "schema_version": expected.get("schema_version"),
      "profile": expected.get("profile"),
      "fingerprint_schema": expected.get("fingerprint_schema"),
      "records": expected.get("records"),
    }
    if computed != expected_subset:
      raise SystemExit("Input contract reconstruction does not match the pinned contract")
    print(f"Verified {len(records)} independently reconstructed input records.")
  else:
    print(json.dumps(computed, indent=2))


if __name__ == "__main__":
  main()
