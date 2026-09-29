#!/usr/bin/env python3

"""Create a dedicated nonsymmetric driver from the staged SDK run.py."""

from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path


COEFFICIENT_SOURCE = """  stencil_coeff = np.zeros((height, width, 7), dtype=np.float32)
  for i in range(height):
    for j in range(width):
      stencil_coeff[(i, j, 0)] = -1  # west
      stencil_coeff[(i, j, 1)] = -1  # east
      stencil_coeff[(i, j, 2)] = -1  # south
      stencil_coeff[(i, j, 3)] = -1  # north
      stencil_coeff[(i, j, 4)] = -1  # bottom
      stencil_coeff[(i, j, 5)] = -1  # top
      stencil_coeff[(i, j, 6)] = 6 + j  # center
"""


COEFFICIENT_REPLACEMENT = """  stencil_coeff = np.zeros((height, width, 7), dtype=np.float32)
  for i in range(height):
    for j in range(width):
      stencil_coeff[(i, j, 0)] = -0.75  # west
      stencil_coeff[(i, j, 1)] = -1.25  # east
      stencil_coeff[(i, j, 2)] = -1  # south
      stencil_coeff[(i, j, 3)] = -1  # north
      stencil_coeff[(i, j, 4)] = -1  # bottom
      stencil_coeff[(i, j, 5)] = -1  # top
      stencil_coeff[(i, j, 6)] = 6 + j  # center
  print("stencil_profile = west:-0.75,east:-1.25,south:-1,north:-1,bottom:-1,top:-1,center:6+j")
"""


MATRIX_MARKER = '  print(f"Load matrix A, {nrows}-by-{ncols} with {nnz} nonzeros")\n'


MATRIX_DIAGNOSTICS = """

  # This controlled perturbation is genuinely nonsymmetric, while its
  # symmetric part is exactly the original SDK matrix with west=east=-1.
  symmetry_defect = (A_csr - A_csr.transpose()).tocsr()
  symmetry_defect.eliminate_zeros()
  symmetry_defect_nnz = symmetry_defect.nnz
  symmetry_defect_max = (
      float(np.max(np.abs(symmetry_defect.data))) if symmetry_defect_nnz else 0.0
  )
  symmetry_defect_inf = float(sparse_LA.norm(symmetry_defect, np.inf))
  symmetry_defect_fro = float(
      np.linalg.norm(symmetry_defect.data.astype(np.float64), 2)
  )
  matrix_fro = float(np.linalg.norm(A_csr.data.astype(np.float64), 2))
  relative_symmetry_defect_fro = symmetry_defect_fro / matrix_fro

  abs_A = abs(A_csr)
  diagonal_abs = np.abs(A_csr.diagonal())
  off_diagonal_row_sum = np.asarray(abs_A.sum(axis=1)).ravel() - diagonal_abs
  diagonal_dominance_margin = float(
      np.min(diagonal_abs - off_diagonal_row_sum)
  )

  baseline_coeff = stencil_coeff.copy()
  baseline_coeff[:, :, 0] = -1
  baseline_coeff[:, :, 1] = -1
  baseline_csr = csr_7_pt_stencil(baseline_coeff, height, width, zDim)
  symmetric_part = ((A_csr + A_csr.transpose()) * np.float32(0.5)).tocsr()
  symmetric_part_difference = (symmetric_part - baseline_csr).tocsr()
  symmetric_part_difference.eliminate_zeros()
  symmetric_part_baseline_max = (
      float(np.max(np.abs(symmetric_part_difference.data)))
      if symmetric_part_difference.nnz else 0.0
  )

  print("matrix_class = genuinely_nonsymmetric")
  print(f"symmetry_defect_nnz = {symmetry_defect_nnz}")
  print(f"symmetry_defect_max = {symmetry_defect_max}")
  print(f"symmetry_defect_inf = {symmetry_defect_inf}")
  print(f"symmetry_defect_fro = {symmetry_defect_fro}")
  print(f"relative_symmetry_defect_fro = {relative_symmetry_defect_fro}")
  print(f"diagonal_dominance_margin = {diagonal_dominance_margin}")
  print(f"symmetric_part_baseline_max = {symmetric_part_baseline_max}")

  assert symmetry_defect_nnz > 0, "matrix unexpectedly symmetric"
  assert symmetry_defect_inf > 1.0e-3, "symmetry defect is too small"
  assert relative_symmetry_defect_fro > 1.0e-3, "relative symmetry defect is too small"
  assert diagonal_dominance_margin > 0, "matrix is not strictly diagonally dominant"
  assert symmetric_part_baseline_max <= 1.0e-6, "symmetric part changed from baseline"
"""


RESIDUAL_MARKER = "  r = b_1d - A_csr.dot(xf_wse_1d)\n"


RESIDUAL_DIAGNOSTICS = """  recomputed_residual_l2 = float(np.linalg.norm(r, 2))
  recomputed_relative_residual_l2 = recomputed_residual_l2 / float(
      np.linalg.norm(b_1d.ravel(), 2)
  )
  print(f"recomputed_residual_l2 = {recomputed_residual_l2}")
  print(f"recomputed_relative_residual_l2 = {recomputed_relative_residual_l2}")
  if nrows < 1000:
    exact_x_f64 = np.linalg.solve(
        np.asarray(A, dtype=np.float64), b_1d.ravel().astype(np.float64)
    )
    float64_solution_error_linf = float(
        np.linalg.norm(exact_x_f64 - xf_wse_1d.ravel().astype(np.float64), np.inf)
    )
    print(f"float64_solution_error_linf = {float64_solution_error_linf}")
"""


def parse_args() -> argparse.Namespace:
  parser = argparse.ArgumentParser()
  parser.add_argument("--source", required=True, type=Path)
  parser.add_argument("--output", required=True, type=Path)
  parser.add_argument("--manifest", required=True, type=Path)
  return parser.parse_args()


def sha256(path: Path) -> str:
  return hashlib.sha256(path.read_bytes()).hexdigest()


def replace_once(text: str, old: str, new: str, label: str) -> str:
  count = text.count(old)
  if count != 1:
    raise SystemExit(f"Expected exactly one {label} marker, found {count}")
  return text.replace(old, new, 1)


def main() -> None:
  args = parse_args()
  source = args.source.resolve()
  output = args.output.resolve()
  manifest = args.manifest.resolve()
  if not source.is_file():
    raise SystemExit(f"Source driver not found: {source}")
  if source == output:
    raise SystemExit("Refusing to overwrite the official staged driver")

  text = source.read_text(encoding="utf-8")
  text = replace_once(
    text, COEFFICIENT_SOURCE, COEFFICIENT_REPLACEMENT, "coefficient block"
  )
  text = replace_once(
    text, MATRIX_MARKER, MATRIX_MARKER + MATRIX_DIAGNOSTICS, "matrix diagnostic"
  )
  text = replace_once(
    text,
    RESIDUAL_MARKER,
    RESIDUAL_MARKER + RESIDUAL_DIAGNOSTICS,
    "residual diagnostic",
  )

  output.parent.mkdir(parents=True, exist_ok=True)
  output.write_text(text, encoding="utf-8", newline="\n")
  manifest.parent.mkdir(parents=True, exist_ok=True)
  record = {
    "patch_version": 1,
    "source": str(source),
    "source_sha256": sha256(source),
    "output": str(output),
    "output_sha256": sha256(output),
    "matrix_class": "genuinely_nonsymmetric",
    "coefficient_order": [
      "west",
      "east",
      "south",
      "north",
      "bottom",
      "top",
      "center",
    ],
    "coefficient_profile": [-0.75, -1.25, -1.0, -1.0, -1.0, -1.0, "6+j"],
    "design_note": "The symmetric part exactly matches the original SDK matrix.",
  }
  manifest.write_text(json.dumps(record, indent=2) + "\n", encoding="utf-8")
  print(f"Created nonsymmetric driver: {output}")
  print(f"Source SHA-256: {record['source_sha256']}")
  print(f"Output SHA-256: {record['output_sha256']}")


if __name__ == "__main__":
  main()
