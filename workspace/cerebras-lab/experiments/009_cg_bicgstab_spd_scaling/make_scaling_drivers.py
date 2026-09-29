#!/usr/bin/env python3

"""Derive matched, instrumented CG and BiCGStab scaling drivers.

Only the official Python drivers are transformed.  The experiment stages the
official CSL source trees separately and this tool never edits those kernels.
Supported SDK source bytes are SHA-256 guarded in addition to strict anchors.
"""

from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path


SUPPORTED_SOURCE_SHA256 = {
  "cg": {
    # SDK 2.10.0 WSE-3 installation used for experiment 008.
    "21f89e85c7f26006e951a54f1d492919445bac678faf0b034be62915e77162be",
  },
  "bicgstab": {
    # SDK 2.10.0 installed example and the matching public snapshot variant.
    "9f98441e5e6201b599359212321d5e8399e4926a944e8fe151e763080a0d59a3",
    "8eb3410ebb0be477b514a1a2b3c9cb170a1c9ac3aee7966807da01651d8d4557",
  },
}


CG_IMPORT_SOURCE = """import os
import random
import subprocess
"""


BICGSTAB_IMPORT_SOURCE = """import math
import os
import random
import subprocess
"""


CG_IMPORT_REPLACEMENT = """import contextlib
import hashlib
import io
import os
import random
import struct
import subprocess
"""


BICGSTAB_IMPORT_REPLACEMENT = """import contextlib
import hashlib
import io
import math
import os
import random
import struct
import subprocess
"""


CG_X0_SOURCE = """  np.random.seed(2)
  x = np.arange(height * width * zDim).reshape(height, width, zDim).astype(np.float32) + 100

  x_1d = hwl_2_oned_colmajor(height, width, zDim, x, np.float32)
  nrm2_x = np.linalg.norm(x_1d.ravel(), 2)
  # |x0|_2 = 1
  x_1d = x_1d / nrm2_x
  x = x / nrm2_x
"""


CG_X0_REPLACEMENT = """  np.random.seed(2)
  # Controlled comparison input: identical zero x0 for CG and BiCGStab.
  x = np.zeros((height, width, pe_length), dtype=np.float32)
  x_1d = hwl_2_oned_colmajor(height, width, zDim, x, np.float32)
"""


BICGSTAB_X0_ANCHOR = """  np.random.seed(2)
  x = np.zeros((height, width, pe_length), dtype=np.float32)
  #x = (np.arange(height * width * zDim).reshape(height, width, zDim).astype(np.float32) + 100)

  x_1d = hwl_2_oned_colmajor(height, width, zDim, x, np.float32)
  nrm2_x = np.linalg.norm(x_1d.ravel(), 2)
  # |x0|_2 = 1
  if nrm2_x > 0:
    x_1d = x_1d / nrm2_x
    x = x / nrm2_x
"""


CG_CENTER_SOURCE = "      stencil_coeff[(i, j, 6)] = 6  # center\n"
SHARED_CENTER = "      stencil_coeff[(i, j, 6)] = 6 + j  # center\n"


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


CG_MATRIX_SOURCE = r'''  A_csr = csr_7_pt_stencil(stencil_coeff, height, width, zDim)

  # check if A is symmetric or not
  A_csc = A_csr.tocsc(copy=True)
  A_csc = A_csc.sorted_indices().astype(np.float32)
  assert np.linalg.norm(A_csr.indptr - A_csc.indptr, np.inf) == 0, "A must be symmetric"
  assert np.linalg.norm(A_csr.indices - A_csc.indices, np.inf) == 0, "A must be symmetric"
  assert np.linalg.norm(A_csr.data - A_csc.data, np.inf) == 0, "A must be symmetric"
'''


BICGSTAB_MATRIX_SOURCE = r'''  A_csr = csr_7_pt_stencil(stencil_coeff, height, width, zDim)
  [nrows, ncols] = A_csr.shape
  nnz = A_csr.nnz
  print(f"Load matrix A, {nrows}-by-{ncols} with {nnz} nonzeros")

  if nrows < 1000:
    A = A_csr.todense()
    # s is singular value in descending order
    _, s, _ = np.linalg.svd(A, full_matrices=False)
    min_svd = min(s)
    max_svd = max(s)
    print(f"min(svd) = {min_svd}")
    print(f"max(svd) = {max_svd}")
    print(f"cond(A) = {max_svd/min_svd}")
'''


MATRIX_REPLACEMENT = r'''  A_csr = csr_7_pt_stencil(stencil_coeff, height, width, zDim)
  nrows, ncols = A_csr.shape
  nnz = A_csr.nnz
  assert nrows == ncols, "matrix must be square"
  assert b_1d.size == nrows and x_1d.size == nrows, "A, b, and x0 sizes differ"
  assert np.count_nonzero(x_1d) == 0, "comparison x0 must be exactly zero"

  # Scaling cases remain bounded so exact dense float64 diagnostics and the
  # float64 reference solve are practical and directly comparable.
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

  print(f"Load matrix A, {nrows}-by-{ncols} with {nnz} nonzeros")
  print(f"matrix_order = {nrows}")
  print(f"matrix_nnz = {nnz}")
  print("matrix_class = symmetric_positive_definite")
  print(f"matrix_symmetry_exact = {matrix_symmetry_exact}")
  print(f"cholesky_spd = {cholesky_spd}")
  print(f"matrix_spd_verified = {matrix_spd_verified}")
  print(f"min_eigenvalue_f64 = {min_eigenvalue_f64}")
  print(f"max_eigenvalue_f64 = {max_eigenvalue_f64}")
  print(f"condition_2_spd_f64 = {condition_2_spd_f64}")
  print(f"x0_l2 = {np.linalg.norm(x_1d.ravel(), 2)}")
  print("problem_fingerprint_schema = cg-spd-problem-v1")
  print(f"problem_fingerprint_sha256 = {fingerprint}")
  assert matrix_spd_verified, "comparison matrix must be exactly symmetric and SPD"
'''


CG_HOST_SOURCE = r'''  xf_1d, rho, k = conjugateGradient(A_csr, x_1d, b_1d, max_ite, tol)
  print(f"[host] after CG, rho = {rho}, k = {k}")
'''


CG_HOST_REPLACEMENT = r'''  host_history = io.StringIO()
  with contextlib.redirect_stdout(host_history):
    xf_1d, rho, k = conjugateGradient(A_csr, x_1d, b_1d, max_ite, tol)
  for host_line in host_history.getvalue().splitlines():
    if host_line.startswith("[CG]"):
      host_line = "[CG-HOST]" + host_line[len("[CG]"):]
    print(host_line)
  print(f"[CG-HOST] final: rho = {rho}, k = {k}")
'''


BICGSTAB_HOST_SOURCE = r'''  xf_1d, xi, k = bicgstab(A_csr, x_1d, b_1d, max_ite, tol)
  print(f"[host] after BiCGSTAB, xi = {xi}, k = {k}")
'''


BICGSTAB_HOST_REPLACEMENT = r'''  host_history = io.StringIO()
  with contextlib.redirect_stdout(host_history):
    xf_1d, xi, k = bicgstab(A_csr, x_1d, b_1d, max_ite, tol)
  for host_line in host_history.getvalue().splitlines():
    if host_line.startswith("[bicgstab]"):
      host_line = "[BICGSTAB-HOST]" + host_line[len("[bicgstab]"):]
    print(host_line)
  print(f"[BICGSTAB-HOST] final: xi = {xi}, k = {k}")
'''


CG_END_SOURCE = r'''  nrm2_xf = np.linalg.norm(xf_wse_1d.ravel(), 2)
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


BICGSTAB_END_SOURCE = r'''  nrm2_xf = np.linalg.norm(xf_wse_1d.ravel(), 2)
  print(f"|xf|_2 = {nrm2_xf}")
  print(f"|b - A*xf|_2 = {math.sqrt(xi)}")
  print(f"number of iterations = {k}")

  z = xf_1d.ravel() - xf_wse_1d.ravel()
  nrm_z = np.linalg.norm(z, np.inf)
  print(f"|xf_ref - xf_wse| = {nrm_z}")
  np.testing.assert_allclose(xf_1d.ravel(), xf_wse_1d.ravel(), 1.0e-5)
  print("\nSUCCESS!")

  print("==== measure the residual b - A*x by |.|_inf")
  # r = b - A*xf
  r = b_1d - A_csr.dot(xf_wse_1d)
  nrm_r = np.linalg.norm(r, np.inf)
  nrm_b = np.linalg.norm(b_1d, np.inf)
  nrm_x = np.linalg.norm(xf_wse_1d, np.inf)
  nrm_A = sparse_LA.norm(A_csr, np.inf)
  print(f"|xf| = {nrm_x}")
  print(f"|b| = {nrm_b}")
  print(f"|A| = {nrm_A}")
  print(f"|b - A*xf| = {nrm_r}")
  rel_err = nrm_r / (nrm_A * nrm_x + nrm_b)
  print(f"|b-A*x|/(|A|*|x|+|b|) = {rel_err}")
  # only check the relative error if max_ite is big enough
  # i.e. BiCGSTAB converges before reaching max_ite
  if k < max_ite:
    assert eps > rel_err, "relative error is too large"
'''


def result_replacement(recursive_squared: str) -> str:
  return f'''  nrm2_xf = np.linalg.norm(xf_wse_1d.ravel(), 2)
  print(f"|xf|_2 = {{nrm2_xf}}")
  print(f"wse_iterations = {{k}}")

  recursive_residual_squared = float({recursive_squared})
  recursive_residual_l2 = float(np.sqrt(recursive_residual_squared))
  recursive_relative_residual_l2 = recursive_residual_l2 / float(nrm_b)
  print(f"recursive_residual_squared = {{recursive_residual_squared}}")
  print(f"recursive_residual_l2 = {{recursive_residual_l2}}")
  print(f"recursive_relative_residual_l2 = {{recursive_relative_residual_l2}}")

  b_f64 = b_1d.ravel().astype(np.float64)
  x_wse_f64 = xf_wse_1d.ravel().astype(np.float64)
  fresh_residual_f64 = b_f64 - A_dense_f64.dot(x_wse_f64)
  fresh_residual_l2 = float(np.linalg.norm(fresh_residual_f64, 2))
  fresh_relative_residual_l2 = fresh_residual_l2 / float(np.linalg.norm(b_f64, 2))
  fresh_residual_linf = float(np.linalg.norm(fresh_residual_f64, np.inf))
  matrix_linf = float(np.linalg.norm(A_dense_f64, np.inf))
  solution_linf = float(np.linalg.norm(x_wse_f64, np.inf))
  rhs_linf = float(np.linalg.norm(b_f64, np.inf))
  relative_backward_error = fresh_residual_linf / (
      matrix_linf * solution_linf + rhs_linf
  )
  exact_x_f64 = np.linalg.solve(A_dense_f64, b_f64)
  float64_solution_error_linf = float(
      np.linalg.norm(exact_x_f64 - x_wse_f64, np.inf)
  )
  host_wse_linf_discrepancy = float(
      np.linalg.norm(xf_1d.ravel() - xf_wse_1d.ravel(), np.inf)
  )

  print(f"fresh_residual_l2 = {{fresh_residual_l2}}")
  print(f"fresh_relative_residual_l2 = {{fresh_relative_residual_l2}}")
  print(f"fresh_residual_linf = {{fresh_residual_linf}}")
  print(f"matrix_linf = {{matrix_linf}}")
  print(f"solution_linf = {{solution_linf}}")
  print(f"rhs_linf = {{rhs_linf}}")
  print(f"relative_backward_error = {{relative_backward_error}}")
  print(f"float64_solution_error_linf = {{float64_solution_error_linf}}")
  print(f"host_wse_linf_discrepancy = {{host_wse_linf_discrepancy}}")

  np.testing.assert_allclose(xf_1d.ravel(), xf_wse_1d.ravel(), 1.0e-5)
  assert fresh_relative_residual_l2 <= eps, "fresh relative residual is too large"
  print("\\nSUCCESS!")
'''


def parse_args() -> argparse.Namespace:
  parser = argparse.ArgumentParser()
  parser.add_argument("--cg-source", required=True, type=Path)
  parser.add_argument("--cg-output", required=True, type=Path)
  parser.add_argument("--bicgstab-source", required=True, type=Path)
  parser.add_argument("--bicgstab-output", required=True, type=Path)
  parser.add_argument("--manifest", required=True, type=Path)
  return parser.parse_args()


def sha256(path: Path) -> str:
  return hashlib.sha256(path.read_bytes()).hexdigest()


def replace_once(text: str, old: str, new: str, label: str) -> str:
  count = text.count(old)
  if count != 1:
    raise ValueError(f"expected exactly one {label} anchor, found {count}")
  return text.replace(old, new, 1)


def require_count(text: str, anchor: str, count: int, label: str) -> None:
  actual = text.count(anchor)
  if actual != count:
    raise ValueError(f"expected exactly {count} {label} anchor(s), found {actual}")


def verify_source(path: Path, solver: str) -> str:
  if not path.is_file():
    raise ValueError(f"{solver} source driver not found: {path}")
  digest = sha256(path)
  if digest not in SUPPORTED_SOURCE_SHA256[solver]:
    supported = ", ".join(sorted(SUPPORTED_SOURCE_SHA256[solver]))
    raise ValueError(
      f"unsupported {solver} source SHA-256 {digest}; expected one of: {supported}"
    )
  return digest


def transform_cg(source: str) -> str:
  text = replace_once(source, CG_IMPORT_SOURCE, CG_IMPORT_REPLACEMENT, "CG imports")
  text = replace_once(text, CG_X0_SOURCE, CG_X0_REPLACEMENT, "CG x0")
  text = replace_once(text, CG_CENTER_SOURCE, SHARED_CENTER, "CG center")
  text = replace_once(
    text, HELPER_MARKER, FINGERPRINT_HELPERS + HELPER_MARKER, "CG helpers"
  )
  text = replace_once(text, CG_MATRIX_SOURCE, MATRIX_REPLACEMENT, "CG matrix")
  text = replace_once(text, CG_HOST_SOURCE, CG_HOST_REPLACEMENT, "CG host call")
  device_anchor = 'print(f"[CG] iter {k}: rho = {rho}")'
  require_count(text, device_anchor, 2, "CG WSE history")
  text = text.replace(device_anchor, 'print(f"[CG-WSE] iter {k}: rho = {rho}")')
  text = replace_once(
    text, CG_END_SOURCE, result_replacement("rho"), "CG result block"
  )
  return text


def transform_bicgstab(source: str) -> str:
  require_count(source, BICGSTAB_X0_ANCHOR, 1, "BiCGStab zero x0")
  require_count(source, SHARED_CENTER, 1, "BiCGStab 6+j center")
  text = replace_once(
    source, BICGSTAB_IMPORT_SOURCE, BICGSTAB_IMPORT_REPLACEMENT, "BiCGStab imports"
  )
  text = replace_once(
    text, HELPER_MARKER, FINGERPRINT_HELPERS + HELPER_MARKER, "BiCGStab helpers"
  )
  text = replace_once(
    text, BICGSTAB_MATRIX_SOURCE, MATRIX_REPLACEMENT, "BiCGStab matrix"
  )
  text = replace_once(
    text, BICGSTAB_HOST_SOURCE, BICGSTAB_HOST_REPLACEMENT, "BiCGStab host call"
  )
  device_anchor = 'print(f"[BiCGSTAB] iter {k}: xi = {xi}")'
  require_count(text, device_anchor, 2, "BiCGStab WSE history")
  text = text.replace(
    device_anchor, 'print(f"[BICGSTAB-WSE] iter {k}: xi = {xi}")'
  )
  text = replace_once(
    text,
    BICGSTAB_END_SOURCE,
    result_replacement("xi"),
    "BiCGStab result block",
  )
  return text


def main() -> None:
  args = parse_args()
  cg_source = args.cg_source.resolve()
  cg_output = args.cg_output.resolve()
  bicgstab_source = args.bicgstab_source.resolve()
  bicgstab_output = args.bicgstab_output.resolve()
  manifest = args.manifest.resolve()

  source_paths = {cg_source, bicgstab_source}
  output_paths = {cg_output, bicgstab_output}
  if len(source_paths) != 2 or len(output_paths) != 2:
    raise SystemExit("CG and BiCGStab source/output paths must be distinct")
  if source_paths & output_paths:
    raise SystemExit("refusing to overwrite either official SDK source driver")

  try:
    cg_source_sha = verify_source(cg_source, "cg")
    bicgstab_source_sha = verify_source(bicgstab_source, "bicgstab")
    cg_text = transform_cg(cg_source.read_text(encoding="utf-8"))
    bicgstab_text = transform_bicgstab(
      bicgstab_source.read_text(encoding="utf-8")
    )
  except (OSError, UnicodeError, ValueError) as exc:
    raise SystemExit(str(exc)) from exc

  cg_output.parent.mkdir(parents=True, exist_ok=True)
  bicgstab_output.parent.mkdir(parents=True, exist_ok=True)
  cg_output.write_text(cg_text, encoding="utf-8", newline="\n")
  bicgstab_output.write_text(bicgstab_text, encoding="utf-8", newline="\n")

  record = {
    "patch_version": 1,
    "problem_fingerprint_schema": "cg-spd-problem-v1",
    "matrix_class": "symmetric_positive_definite",
    "kernel_policy": (
      "Official SDK CSL sources are staged unchanged; only Python run drivers "
      "are generated."
    ),
    "drivers": {
      "cg": {
        "source": str(cg_source),
        "source_sha256": cg_source_sha,
        "output": str(cg_output),
        "output_sha256": sha256(cg_output),
        "controlled_changes": [
          "x0 changed to the all-zero float32 vector",
          "center stencil coefficient changed from 6 to 6+j",
          "host and WSE iteration histories receive distinct labels",
          "matched SPD, fingerprint, residual, error, and discrepancy diagnostics added",
        ],
      },
      "bicgstab": {
        "source": str(bicgstab_source),
        "source_sha256": bicgstab_source_sha,
        "output": str(bicgstab_output),
        "output_sha256": sha256(bicgstab_output),
        "controlled_changes": [
          "existing zero x0 and 6+j stencil are hash/anchor verified and unchanged",
          "host and WSE iteration histories receive distinct labels",
          "matched SPD, fingerprint, residual, error, and discrepancy diagnostics added",
        ],
      },
    },
    "fingerprint_components": [
      "matrix_shape:<i8",
      "A_row:<i8",
      "A_col:<i8",
      "A_value:<f4",
      "b:<f4",
      "x0:<f4",
    ],
  }
  manifest.parent.mkdir(parents=True, exist_ok=True)
  manifest.write_text(json.dumps(record, indent=2) + "\n", encoding="utf-8")

  print(f"Created CG scaling driver: {cg_output}")
  print(f"CG source/output SHA-256: {cg_source_sha} / {record['drivers']['cg']['output_sha256']}")
  print(f"Created BiCGStab scaling driver: {bicgstab_output}")
  print(
    "BiCGStab source/output SHA-256: "
    f"{bicgstab_source_sha} / {record['drivers']['bicgstab']['output_sha256']}"
  )
  print(f"Wrote driver manifest: {manifest}")


if __name__ == "__main__":
  main()
