#!/usr/bin/env python3

"""Create the controlled SPD-comparison CG driver from the official SDK driver.

The generated file keeps the SDK's Python orchestration and all CSL kernels.  It
only makes the initial vector and stencil match the two BiCGStab baseline cases,
disambiguates device iteration messages, and adds auditable diagnostics.
"""

from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path


IMPORT_SOURCE = """import os
import random
import subprocess
"""


IMPORT_REPLACEMENT = """import hashlib
import os
import random
import struct
import subprocess
"""


X0_SOURCE = """  np.random.seed(2)
  x = np.arange(height * width * zDim).reshape(height, width, zDim).astype(np.float32) + 100

  x_1d = hwl_2_oned_colmajor(height, width, zDim, x, np.float32)
  nrm2_x = np.linalg.norm(x_1d.ravel(), 2)
  # |x0|_2 = 1
  x_1d = x_1d / nrm2_x
  x = x / nrm2_x
"""


X0_REPLACEMENT = """  np.random.seed(2)
  # Match the official BiCGStab baseline: deterministic all-zero initial guess.
  x = np.zeros((height, width, pe_length), dtype=np.float32)
  x_1d = hwl_2_oned_colmajor(height, width, zDim, x, np.float32)
  print(f\"x0_l2 = {np.linalg.norm(x_1d.ravel(), 2)}\")
"""


CENTER_SOURCE = "      stencil_coeff[(i, j, 6)] = 6  # center\n"
CENTER_REPLACEMENT = "      stencil_coeff[(i, j, 6)] = 6 + j  # center\n"


HELPER_MARKER = "\n\ndef make_u48(words):\n"


FINGERPRINT_HELPERS = r'''

def _fingerprint_array(digest, name, value, dtype):
  """Append one explicitly typed, shaped array to the canonical digest."""
  canonical_dtype = np.dtype(dtype).newbyteorder("<")
  array = np.ascontiguousarray(np.asarray(value, dtype=canonical_dtype))
  digest.update(name.encode("utf-8") + b"\0")
  digest.update(array.dtype.str.encode("ascii") + b"\0")
  digest.update(struct.pack("<I", array.ndim))
  for dimension in array.shape:
    digest.update(struct.pack("<Q", dimension))
  digest.update(array.tobytes(order="C"))


def problem_fingerprint(A_csr, b_1d, x0_1d):
  """Hash canonical sorted COO(A), b, and x0 for reproducibility."""
  canonical = A_csr.copy()
  canonical.sum_duplicates()
  canonical.sort_indices()
  coo = canonical.tocoo(copy=False)
  order = np.lexsort((coo.col, coo.row))

  digest = hashlib.sha256()
  digest.update(b"cg-spd-problem-v1\0")
  _fingerprint_array(digest, "matrix_shape", canonical.shape, "<i8")
  _fingerprint_array(digest, "A_row", coo.row[order], "<i8")
  _fingerprint_array(digest, "A_col", coo.col[order], "<i8")
  _fingerprint_array(digest, "A_value", coo.data[order], "<f4")
  _fingerprint_array(digest, "b", np.ravel(b_1d), "<f4")
  _fingerprint_array(digest, "x0", np.ravel(x0_1d), "<f4")
  return digest.hexdigest()
'''


SYMMETRY_MARKER = (
  '  assert np.linalg.norm(A_csr.data - A_csc.data, np.inf) == 0, '
  '"A must be symmetric"\n'
)


MATRIX_DIAGNOSTICS = r'''

  nrows, ncols = A_csr.shape
  nnz = A_csr.nnz
  print(f"Load matrix A, {nrows}-by-{ncols} with {nnz} nonzeros")
  print(f"matrix_order = {nrows}")
  print(f"matrix_nnz = {nnz}")

  # The comparison cases are deliberately small, so use dense float64
  # eigensolvers and Cholesky rather than an approximate sparse eigenpair.
  A_dense_f64 = A_csr.toarray().astype(np.float64, copy=False)
  matrix_symmetry_exact = bool(np.array_equal(A_dense_f64, A_dense_f64.T))
  eigenvalues_f64 = np.linalg.eigvalsh(A_dense_f64)
  min_eigenvalue_f64 = float(eigenvalues_f64[0])
  max_eigenvalue_f64 = float(eigenvalues_f64[-1])
  try:
    np.linalg.cholesky(A_dense_f64)
    cholesky_spd = True
  except np.linalg.LinAlgError:
    cholesky_spd = False
  matrix_spd_verified = (
      matrix_symmetry_exact and cholesky_spd and min_eigenvalue_f64 > 0.0
  )
  condition_2_spd_f64 = max_eigenvalue_f64 / min_eigenvalue_f64
  fingerprint = problem_fingerprint(A_csr, b_1d, x_1d)

  print("matrix_class = symmetric_positive_definite")
  print(f"matrix_symmetry_exact = {matrix_symmetry_exact}")
  print(f"cholesky_spd = {cholesky_spd}")
  print(f"matrix_spd_verified = {matrix_spd_verified}")
  print(f"min_eigenvalue_f64 = {min_eigenvalue_f64}")
  print(f"max_eigenvalue_f64 = {max_eigenvalue_f64}")
  print(f"condition_2_spd_f64 = {condition_2_spd_f64}")
  print("problem_fingerprint_schema = cg-spd-problem-v1")
  print(f"problem_fingerprint_sha256 = {fingerprint}")

  assert matrix_spd_verified, "comparison matrix must be exactly symmetric and SPD"
'''


HOST_FINAL_SOURCE = '  print(f"[host] after CG, rho = {rho}, k = {k}")\n'
HOST_FINAL_REPLACEMENT = '  print(f"[CG-HOST] final: rho = {rho}, k = {k}")\n'


END_SOURCE = r'''  nrm2_xf = np.linalg.norm(xf_wse_1d.ravel(), 2)
  print(f"|xf|_2 = {nrm2_xf}")

  z = xf_1d.ravel() - xf_wse_1d.ravel()
  nrm_z = np.linalg.norm(z, np.inf)
  print(f"|xf_ref - xf_wse| = {nrm_z}")
  np.testing.assert_allclose(xf_1d.ravel(), xf_wse_1d.ravel(), 1.0e-5)
  print("\nSUCCESS!")

  vals, _ = eigs(A_csr, k=1, which="SM")
  min_eig = abs(vals[0])
  vals, _ = eigs(A_csr, k=1, which="LM")
  max_eig = abs(vals[0])
  print(f"min(eig) = {min_eig}")
  print(f"max(eig) = {max_eig}")
  print(f"cond(A) = {max_eig/min_eig}")
'''


END_REPLACEMENT = r'''  nrm2_xf = np.linalg.norm(xf_wse_1d.ravel(), 2)
  print(f"|xf|_2 = {nrm2_xf}")
  print(f"wse_iterations = {k}")

  recursive_residual_l2 = float(np.sqrt(float(rho)))
  recursive_relative_residual_l2 = recursive_residual_l2 / float(nrm_b)
  print(f"recursive_residual_l2 = {recursive_residual_l2}")
  print(f"recursive_relative_residual_l2 = {recursive_relative_residual_l2}")

  # Recompute b-Ax from the returned WSE vector; do not trust recursive rho
  # as the sole accuracy measure.
  b_f64 = b_1d.ravel().astype(np.float64)
  x_wse_f64 = xf_wse_1d.ravel().astype(np.float64)
  fresh_residual_f64 = b_f64 - A_dense_f64.dot(x_wse_f64)
  fresh_residual_l2 = float(np.linalg.norm(fresh_residual_f64, 2))
  fresh_relative_residual_l2 = fresh_residual_l2 / float(np.linalg.norm(b_f64, 2))
  fresh_residual_linf = float(np.linalg.norm(fresh_residual_f64, np.inf))
  solution_linf = float(np.linalg.norm(x_wse_f64, np.inf))
  rhs_linf = float(np.linalg.norm(b_f64, np.inf))
  matrix_linf = float(np.linalg.norm(A_dense_f64, np.inf))
  relative_backward_error = fresh_residual_linf / (
      matrix_linf * solution_linf + rhs_linf
  )
  exact_x_f64 = np.linalg.solve(A_dense_f64, b_f64)
  float64_solution_error_linf = float(
      np.linalg.norm(exact_x_f64 - x_wse_f64, np.inf)
  )

  print(f"fresh_residual_l2 = {fresh_residual_l2}")
  print(f"fresh_relative_residual_l2 = {fresh_relative_residual_l2}")
  print(f"fresh_residual_linf = {fresh_residual_linf}")
  print(f"matrix_linf = {matrix_linf}")
  print(f"solution_linf = {solution_linf}")
  print(f"rhs_linf = {rhs_linf}")
  print(f"relative_backward_error = {relative_backward_error}")
  print(f"float64_solution_error_linf = {float64_solution_error_linf}")

  z = xf_1d.ravel() - xf_wse_1d.ravel()
  nrm_z = np.linalg.norm(z, np.inf)
  print(f"host_wse_linf_discrepancy = {nrm_z}")
  np.testing.assert_allclose(xf_1d.ravel(), xf_wse_1d.ravel(), 1.0e-5)
  assert fresh_relative_residual_l2 <= eps, "fresh relative residual is too large"
  print("\nSUCCESS!")
'''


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
    raise SystemExit("Refusing to overwrite the official SDK CG driver")

  text = source.read_text(encoding="utf-8")
  text = replace_once(text, IMPORT_SOURCE, IMPORT_REPLACEMENT, "import block")
  text = replace_once(text, X0_SOURCE, X0_REPLACEMENT, "initial-guess block")
  text = replace_once(text, CENTER_SOURCE, CENTER_REPLACEMENT, "center coefficient")
  text = replace_once(
    text,
    HELPER_MARKER,
    FINGERPRINT_HELPERS + HELPER_MARKER,
    "fingerprint-helper insertion",
  )
  text = replace_once(
    text,
    SYMMETRY_MARKER,
    SYMMETRY_MARKER + MATRIX_DIAGNOSTICS,
    "matrix-diagnostic insertion",
  )
  text = replace_once(
    text, HOST_FINAL_SOURCE, HOST_FINAL_REPLACEMENT, "host-final label"
  )
  if text.count('print(f"[CG] iter {k}: rho = {rho}")') != 2:
    raise SystemExit("Expected exactly two device [CG] iteration print sites")
  text = text.replace(
    'print(f"[CG] iter {k}: rho = {rho}")',
    'print(f"[CG-WSE] iter {k}: rho = {rho}")',
  )
  text = replace_once(text, END_SOURCE, END_REPLACEMENT, "result block")

  output.parent.mkdir(parents=True, exist_ok=True)
  output.write_text(text, encoding="utf-8", newline="\n")
  manifest.parent.mkdir(parents=True, exist_ok=True)
  record = {
    "patch_version": 1,
    "source": str(source),
    "source_sha256": sha256(source),
    "output": str(output),
    "output_sha256": sha256(output),
    "solver": "cg",
    "matrix_class": "symmetric_positive_definite",
    "controlled_changes": [
      "x0 is the all-zero float32 vector",
      "center stencil coefficient is 6+j",
      "device iteration label is [CG-WSE]",
      "host final label is [CG-HOST]",
      "matrix, fingerprint, residual, solution, and timing diagnostics are added",
    ],
    "problem_fingerprint_schema": {
      "version": "cg-spd-problem-v1",
      "hash": "sha256",
      "components": [
        "matrix_shape:<i8",
        "A_row:<i8",
        "A_col:<i8",
        "A_value:<f4",
        "b:<f4",
        "x0:<f4",
      ],
      "matrix_representation": "COO entries lexicographically sorted by (row,col)",
    },
    "kernel_policy": "Official SDK CSL sources are staged unchanged; this tool writes only a Python driver.",
  }
  manifest.write_text(json.dumps(record, indent=2) + "\n", encoding="utf-8")
  print(f"Created controlled CG comparison driver: {output}")
  print(f"Source SHA-256: {record['source_sha256']}")
  print(f"Output SHA-256: {record['output_sha256']}")


if __name__ == "__main__":
  main()
