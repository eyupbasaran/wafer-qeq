#!/usr/bin/env python3

"""Build the canonical portable technical-report artifact for experiment 009."""

from __future__ import annotations

import csv
import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any


HERE = Path(__file__).resolve().parent
FROZEN = HERE / "final-scaling-results-13.60.206.210-20260720"
SOLVER_CSV = FROZEN / "results" / "solver_summary.csv"
PAIRED_CSV = FROZEN / "results" / "paired_summary.csv"
SOURCE_SQL = HERE / "scaling_source.sql"
OUTPUT = HERE / "report" / "artifact.json"
TITLE = "Fixed-Grid Scaling of CG and BiCGStab on WSE-3"


def read_rows(path: Path) -> list[dict[str, str]]:
  with path.open(encoding="utf-8", newline="") as stream:
    return list(csv.DictReader(stream))


def integer(row: dict[str, str], field: str) -> int:
  return int(row[field])


def number(row: dict[str, str], field: str) -> float:
  return float(row[field])


def truth(row: dict[str, str], field: str) -> bool:
  value = row[field].strip().lower()
  if value not in {"true", "false"}:
    raise ValueError(f"Invalid Boolean {field}={row[field]!r}")
  return value == "true"


def main() -> None:
  generated_at = (
    datetime.now(timezone.utc).replace(microsecond=0).isoformat()
    .replace("+00:00", "Z")
  )
  raw_solver = read_rows(SOLVER_CSV)
  raw_pairs = read_rows(PAIRED_CSV)
  if len(raw_solver) != 8 or len(raw_pairs) != 4:
    raise SystemExit("Expected eight solver rows and four paired rows")

  solver_rows: list[dict[str, Any]] = []
  for row in raw_solver:
    solver = "CG" if row["solver"] == "cg" else "BiCGStab"
    z_dim = integer(row, "z_dim")
    matrix_order = integer(row, "matrix_rows")
    solver_rows.append(
      {
        "case_id": row["case_id"],
        "pair_id": row["pair_id"],
        "solver": solver,
        "pe_grid": row["pe_grid"],
        "pe_count": integer(row, "pe_count"),
        "z_dim": z_dim,
        "z_label": f"z={z_dim} (N={matrix_order})",
        "matrix_order": matrix_order,
        "matrix_nnz": integer(row, "matrix_nnz"),
        "condition_2": number(row, "condition_2_spd_f64"),
        "iterations": integer(row, "wse_iterations"),
        "total_spmvs": integer(row, "total_spmvs"),
        "total_global_reductions": integer(row, "total_global_reductions"),
        "total_vector_update_passes": integer(
          row, "total_vector_update_passes"
        ),
        "device_cycles": integer(row, "device_cycles"),
        "device_runtime_us": number(row, "device_runtime_us"),
        "recursive_relative_residual_l2": number(
          row, "recursive_relative_residual_l2"
        ),
        "fresh_relative_residual_l2": number(
          row, "fresh_relative_residual_l2"
        ),
        "relative_backward_error": number(row, "relative_backward_error"),
        "host_wse_linf_discrepancy": number(
          row, "host_wse_linf_discrepancy"
        ),
        "compile_seconds": number(row, "compile_seconds"),
        "run_wall_seconds": number(row, "run_wall_seconds"),
        "total_wall_seconds": number(row, "total_wall_seconds"),
        "problem_fingerprint_sha256": row[
          "problem_fingerprint_sha256"
        ],
        "sample_count": 1,
        "solver_case_label": f"z={z_dim}, {solver}",
        "fresh_relative_display": (
          f'{number(row, "fresh_relative_residual_l2"):.6e}'
        ),
        "backward_error_display": (
          f'{number(row, "relative_backward_error"):.6e}'
        ),
        "host_wse_display": (
          f'{number(row, "host_wse_linf_discrepancy"):.6e}'
        ),
        "success": truth(row, "sdk_success"),
      }
    )
  solver_rows.sort(key=lambda item: (item["z_dim"], item["solver"] != "CG"))

  condition_by_z = {
    row["z_dim"]: row["condition_2"]
    for row in solver_rows
    if row["solver"] == "CG"
  }
  pair_rows: list[dict[str, Any]] = []
  for row in raw_pairs:
    z_dim = integer(row, "z_dim")
    matrix_order = integer(row, "matrix_rows")
    savings = number(row, "cg_cycle_savings_fraction")
    pair_rows.append(
      {
        "case_id": row["case_id"],
        "pair_id": row["pair_id"],
        "pe_grid": row["pe_grid"],
        "pe_count": integer(row, "pe_count"),
        "z_dim": z_dim,
        "z_label": f"z={z_dim} (N={matrix_order})",
        "matrix_order": matrix_order,
        "matrix_nnz": integer(row, "matrix_nnz"),
        "condition_2": condition_by_z[z_dim],
        "cg_iterations": integer(row, "cg_iterations"),
        "bicgstab_iterations": integer(row, "bicgstab_iterations"),
        "cg_total_spmvs": integer(row, "cg_total_spmvs"),
        "bicgstab_total_spmvs": integer(row, "bicgstab_total_spmvs"),
        "cg_total_global_reductions": integer(
          row, "cg_total_global_reductions"
        ),
        "bicgstab_total_global_reductions": integer(
          row, "bicgstab_total_global_reductions"
        ),
        "cg_total_vector_update_passes": integer(
          row, "cg_total_vector_update_passes"
        ),
        "bicgstab_total_vector_update_passes": integer(
          row, "bicgstab_total_vector_update_passes"
        ),
        "cg_device_cycles": integer(row, "cg_device_cycles"),
        "bicgstab_device_cycles": integer(row, "bicgstab_device_cycles"),
        "cycle_gap": integer(row, "bicgstab_device_cycles")
        - integer(row, "cg_device_cycles"),
        "cg_cycle_savings_fraction": savings,
        "cg_cycle_savings_percent": 100.0 * savings,
        "bicgstab_over_cg_cycle_ratio": number(
          row, "bicgstab_over_cg_cycle_speedup"
        ),
        "cg_fresh_relative_residual_l2": number(
          row, "cg_fresh_relative_residual_l2"
        ),
        "bicgstab_fresh_relative_residual_l2": number(
          row, "bicgstab_fresh_relative_residual_l2"
        ),
        "cg_relative_backward_error": number(
          row, "cg_relative_backward_error"
        ),
        "bicgstab_relative_backward_error": number(
          row, "bicgstab_relative_backward_error"
        ),
        "problem_fingerprint_sha256": row[
          "problem_fingerprint_sha256"
        ],
        "sample_count_per_solver": 1,
        "iterations_display": (
          f'{integer(row, "cg_iterations")} / '
          f'{integer(row, "bicgstab_iterations")}'
        ),
        "spmvs_display": (
          f'{integer(row, "cg_total_spmvs")} / '
          f'{integer(row, "bicgstab_total_spmvs")}'
        ),
        "reductions_display": (
          f'{integer(row, "cg_total_global_reductions")} / '
          f'{integer(row, "bicgstab_total_global_reductions")}'
        ),
        "cycles_display": (
          f'{integer(row, "cg_device_cycles"):,} / '
          f'{integer(row, "bicgstab_device_cycles"):,}'
        ),
        "savings_display": f"{100.0 * savings:.1f}%",
        "condition_display": f"{condition_by_z[z_dim]:.3f}",
        "pair_success": truth(row, "pair_success"),
      }
    )
  pair_rows.sort(key=lambda item: item["z_dim"])

  if not all(row["success"] for row in solver_rows):
    raise SystemExit("A solver row is not successful")
  if not all(row["pair_success"] for row in pair_rows):
    raise SystemExit("A paired row is not successful")
  if any(row["fresh_relative_residual_l2"] > 1.0e-3 for row in solver_rows):
    raise SystemExit("A fresh relative residual exceeds 1e-3")

  savings_percent = [row["cg_cycle_savings_percent"] for row in pair_rows]
  cg_rows = [row for row in solver_rows if row["solver"] == "CG"]
  bicg_rows = [row for row in solver_rows if row["solver"] == "BiCGStab"]
  cg_growth = cg_rows[-1]["device_cycles"] / cg_rows[0]["device_cycles"]
  bicg_growth = (
    bicg_rows[-1]["device_cycles"] / bicg_rows[0]["device_cycles"]
  )
  max_fresh = max(row["fresh_relative_residual_l2"] for row in solver_rows)
  max_discrepancy = max(row["host_wse_linf_discrepancy"] for row in solver_rows)

  sql = SOURCE_SQL.read_text(encoding="utf-8")
  evidence_source = {
    "id": "scaling_evidence",
    "label": "Validated experiment-009 solver and paired summaries",
    "path": (
      "experiments/009_cg_bicgstab_spd_scaling/"
      "final-scaling-results-13.60.206.210-20260720/results/paired_summary.csv"
    ),
    "query": {
      "engine": "DuckDB",
      "language": "sql",
      "id": "fixed-grid-cg-bicgstab-scaling-v1",
      "sql": sql,
      "description": (
        "Reproducible DuckDB reference query, supplied but not executed by "
        "this report generator. The generator reads the strict-validator-approved "
        "CSV summaries directly with Python's csv module."
      ),
      "tables_used": [
        (
          "experiments/009_cg_bicgstab_spd_scaling/"
          "final-scaling-results-13.60.206.210-20260720/"
          "results/solver_summary.csv"
        ),
        (
          "experiments/009_cg_bicgstab_spd_scaling/"
          "final-scaling-results-13.60.206.210-20260720/"
          "results/paired_summary.csv"
        ),
      ],
      "filters": [
        "Exactly one successful matched CG/BiCGStab pair at each z in {4,8,16,32}.",
        "PE grid fixed at 4x6, pe_length=z_dim, max_iterations=20, channels=1.",
        "Only records with exit status zero, one final SUCCESS marker, verified SPD diagnostics, and matching pinned fingerprints are included.",
        "No averaging, interpolation, or sampling; one simulator observation per solver and z value.",
      ],
      "metric_definitions": [
        "Device runtime in microseconds equals device cycles divided by the 850 MHz reference clock; it is not an independent measurement.",
        "CG total SpMVs = 1+k, solver-region dot-product reductions = 1+2k, and vector-update passes = 3k.",
        "BiCGStab total SpMVs = 1+2k, solver-region dot-product reductions = 1+5k, and vector-update passes = 6k.",
        "Every listed reduction denotes one logical allreduce over the complete 4x6 PE rectangle.",
        "The listed reduction totals exclude one additional full-grid f_sync allreduce executed before f_tic and outside the measured device region.",
        "CG cycle savings = 1 - CG device cycles / BiCGStab device cycles within a matched pair.",
        "Fresh relative residual L2 = ||b-Ax||2 / ||b||2, recomputed in float64 on the returned float32 solution.",
        "Relative backward error = ||b-Ax||inf / (||A||inf ||x||inf + ||b||inf).",
      ],
    },
  }
  implementation_source = {
    "id": "implementation_evidence",
    "label": "Guarded SDK 2.10.0 solver and collective sources",
    "path": (
      "experiments/009_cg_bicgstab_spd_scaling/"
      "final-scaling-results-13.60.206.210-20260720/worktree/"
      "benchmarks/conjugate-gradient/run_spd_scaling.py"
    ),
    "query": {
      "description": (
        "Hash-guarded generated Python drivers plus byte-identical official "
        "CG, BiCGStab, seven-point stencil, and full-rectangle allreduce CSL sources."
      ),
      "tables_used": [
        "benchmarks/conjugate-gradient/run_spd_scaling.py",
        "benchmarks/bicgstab/run_spd_scaling.py",
        "benchmarks/conjugate-gradient/src/kernel_cg.csl",
        "benchmarks/bicgstab/src/kernel.csl",
        "benchmarks/benchmark-libs/allreduce/pe.csl",
        "benchmarks/benchmark-libs/allreduce/layout.csl",
        "benchmarks/benchmark-libs/stencil_3d_7pts/wse3/pe.csl",
      ],
    },
  }
  archive_source = {
    "id": "evidence_archive",
    "label": "Checksummed compact experiment-009 evidence archive",
    "path": (
      "experiments/009_cg_bicgstab_spd_scaling/"
      "009-cg-bicgstab-spd-scaling-evidence-20260720T135025Z.tar.gz"
    ),
    "query": {
      "description": (
        "SHA-256 81d3578dbf6f93e7241c74d4c22d2c160456afa02f15ca8141a2303624c8972a. "
        "Contains source, commands, logs, metadata, summaries, compiled ELFs, "
        "and validation evidence. Multi-GiB raw stream0 traces remain on the remote host."
      )
    },
  }
  validation_source = {
    "id": "validation_evidence",
    "label": "Persisted local strict-validation and checksum record",
    "path": (
      "experiments/009_cg_bicgstab_spd_scaling/"
      "report/VALIDATION_RECORD.md"
    ),
    "query": {
      "description": (
        "Records the exact local validator command and successful eight-run/four-pair "
        "result, the independently recomputed compact-archive SHA-256, and the "
        "portable report verification receipt."
      ),
      "tables_used": [
        "validate_results.py",
        "results/solver_summary.csv",
        "results/paired_summary.csv",
        "009-cg-bicgstab-spd-scaling-evidence-20260720T135025Z.tar.gz",
        "report/verification_receipt.json",
      ],
    },
  }

  manifest = {
    "version": 1,
    "surface": "report",
    "title": TITLE,
    "description": (
      "A controlled technical report on local-length scaling for matched f32 "
      "CG and BiCGStab SDK examples at a fixed 4x6 PE grid."
    ),
    "generatedAt": generated_at,
    "cards": [],
    "charts": [
      {
        "id": "device_cycles_chart",
        "title": "Measured device cycles by solver and local z length",
        "subtitle": (
          "Fixed 4x6 PE grid; one WSE-3 simulator observation per solver and z; lower is better"
        ),
        "type": "bar",
        "dataset": "solver_results",
        "sourceId": "scaling_evidence",
        "question": (
          "How does the measured device region change as local z grows for each solver?"
        ),
        "intent": "comparison",
        "rationale": (
          "Grouped bars compare eight discrete observations without implying a "
          "time-series trend or an estimated continuous scaling law."
        ),
        "encodings": {
          "x": {
            "field": "z_label",
            "type": "nominal",
            "label": "Local z length and matrix order",
          },
          "y": {
            "field": "device_cycles",
            "type": "quantitative",
            "label": "Device cycles",
            "unit": "cycles",
          },
          "color": {
            "field": "solver",
            "type": "nominal",
            "label": "Solver",
          },
          "label": {
            "field": "device_cycles",
            "type": "quantitative",
            "format": "number",
          },
          "tooltip": [
            {"field": "iterations", "type": "quantitative", "label": "Iterations"},
            {"field": "total_spmvs", "type": "quantitative", "label": "SpMVs"},
            {
              "field": "total_global_reductions",
              "type": "quantitative",
              "label": "Solver-region reductions",
            },
            {
              "field": "fresh_relative_residual_l2",
              "type": "quantitative",
              "label": "Fresh relative residual L2",
            },
            {"field": "sample_count", "type": "quantitative", "label": "Runs"},
          ],
        },
        "xAxisTitle": "Local z length (matrix order N=24z)",
        "yAxisTitle": "Device cycles",
        "valueFormat": "number",
        "unit": "cycles",
        "layout": "full",
      }
    ],
    "tables": [
      {
        "id": "paired_work_table",
        "title": "Paired iteration, work, and cycle results",
        "subtitle": (
          "CG / BiCGStab values; totals include initial residual construction; "
          "reductions exclude pre-timer f_sync; one run per cell"
        ),
        "dataset": "paired_results",
        "sourceId": "scaling_evidence",
        "density": "spacious",
        "layout": "full",
        "defaultSort": {"field": "z_dim", "direction": "asc"},
        "columns": [
          {
            "field": "z_dim",
            "label": "Local z",
            "type": "number",
            "align": "right",
          },
          {
            "field": "matrix_order",
            "label": "Matrix N",
            "type": "number",
            "align": "right",
          },
          {
            "field": "condition_display",
            "label": "Condition κ2",
            "type": "text",
            "align": "right",
          },
          {
            "field": "iterations_display",
            "label": "Iterations",
            "type": "text",
            "align": "right",
          },
          {
            "field": "spmvs_display",
            "label": "SpMVs",
            "type": "text",
            "align": "right",
          },
          {
            "field": "reductions_display",
            "label": "Solver reductions",
            "type": "text",
            "align": "right",
          },
          {
            "field": "cycles_display",
            "label": "Cycles",
            "type": "text",
            "align": "right",
          },
          {
            "field": "savings_display",
            "label": "CG savings",
            "type": "text",
            "align": "right",
          },
        ],
      },
      {
        "id": "accuracy_table",
        "title": "Fresh residual and agreement checks",
        "subtitle": (
          "All values are post-solve checks; target fresh relative L2 is at most 1e-3"
        ),
        "dataset": "solver_results",
        "sourceId": "scaling_evidence",
        "density": "compact",
        "layout": "full",
        "defaultSort": {"field": "solver_case_label", "direction": "asc"},
        "columns": [
          {
            "field": "solver_case_label",
            "label": "Case and solver",
            "type": "text",
          },
          {
            "field": "fresh_relative_display",
            "label": "Fresh relative L2",
            "type": "text",
            "align": "right",
          },
          {
            "field": "backward_error_display",
            "label": "Backward error",
            "type": "text",
            "align": "right",
          },
          {
            "field": "host_wse_display",
            "label": "Host/WSE L-inf gap",
            "type": "text",
            "align": "right",
          },
        ],
      },
    ],
    "sources": [
      evidence_source,
      implementation_source,
      archive_source,
      validation_source,
    ],
    "blocks": [
      {"id": "report_title", "type": "markdown", "body": f"# {TITLE}"},
      {
        "id": "technical_summary",
        "type": "markdown",
        "sourceId": "scaling_evidence",
        "body": (
          "## Technical summary\n\n"
          "CG used fewer device cycles in **all four matched pairs**. Its savings "
          f"ranged from **{min(savings_percent):.1f}% to {max(savings_percent):.1f}%**: "
          "about 23% at z=4 and z=8, then about 16% at z=16 and z=32. "
          "BiCGStab stayed at 6 iterations; CG moved from 9 to 10 at z=16. "
          "Every run converged before the 20-iteration cap, matched its pinned "
          "A/b/x0 fingerprint, and passed fresh residual, SPD, timing, and host/WSE checks. "
          "These are descriptive results from one deterministic simulator observation per cell, "
          "not a variance estimate or physical-wafer benchmark."
        ),
      },
      {
        "id": "cycles_interpretation",
        "type": "markdown",
        "sourceId": "scaling_evidence",
        "body": (
          "## CG stayed faster, while the extra tenth iteration narrowed its margin\n\n"
          "At z=4 and z=8, CG completed 9 iterations and used 47,561 and 59,180 cycles; "
          "BiCGStab completed 6 iterations and used 61,970 and 77,222. At z=16 and z=32, "
          "CG needed one additional iteration, so its percentage advantage stepped down even "
          "though it remained faster. Read each bar as the complete SDK host-driven device timer "
          "region for one solver/problem pair; lower is better."
        ),
      },
      {"id": "cycles_chart", "type": "chart", "chartId": "device_cycles_chart"},
      {
        "id": "scaling_interpretation",
        "type": "markdown",
        "sourceId": "scaling_evidence",
        "body": (
          "## Fixed costs are being amortized as local z grows\n\n"
          f"Increasing N eightfold, from 96 to 768, increased cycles by **{cg_growth:.2f}x** "
          f"for CG and **{bicg_growth:.2f}x** for BiCGStab, not 8x. For BiCGStab, whose "
          "iteration count stayed fixed, the added cycles across successive z doublings were "
          "15,252, 30,501, and 61,003—almost exact doubling. That pattern is consistent with "
          "a fixed per-solve component plus local-z work that grows approximately linearly in "
          "this narrow range. It is not a general complexity fit: four points and one observation "
          "per point are insufficient for an inferential scaling law."
        ),
      },
      {
        "id": "work_interpretation",
        "type": "markdown",
        "sourceId": "scaling_evidence",
        "body": (
          "## Work counts explain why fewer BiCGStab iterations did not win\n\n"
          "At z=4 and z=8, CG used 10 SpMVs and 19 solver-region full-rectangle "
          "dot-product reductions versus "
          "BiCGStab's 13 and 31. After CG moved to 10 iterations, its totals became 11 SpMVs "
          "and 21 such reductions—still below BiCGStab's unchanged 13 and 31. "
          "The counts exclude one full-grid f_sync allreduce before f_tic, outside the timer. "
          "A BiCGStab iteration "
          "is substantially heavier, so iteration count alone is the wrong performance proxy."
        ),
      },
      {"id": "paired_work", "type": "table", "tableId": "paired_work_table"},
      {
        "id": "scope_definitions",
        "type": "markdown",
        "sourceId": "implementation_evidence",
        "body": (
          "## What was held fixed—and what z changes\n\n"
          "All cases use 24 PEs arranged as a 4x6 rectangle, f32 arithmetic, WSE-3, one memcpy "
          "channel, block size 2, the same seven-point stencil, zero x0, deterministic right-hand "
          "side, and relative tolerance 1e-3. Only z=pe_length changes, so N=24z. Every listed scalar "
          "dot-product reduction is one logical allreduce across the entire 4x6 rectangle: row "
          "and column traffic are phases of that full-grid collective, not independent row-only "
          "or column-only answers. Both drivers also use one full-grid f_sync allreduce before "
          "f_tic; it is intentionally outside the listed solver-region counts and device timer. "
          "This study therefore measures local-length/problem-size "
          "scaling, not PE-count or topology scaling."
        ),
      },
      {
        "id": "accuracy_interpretation",
        "type": "markdown",
        "sourceId": "scaling_evidence",
        "body": (
          "## All numerical checks stayed inside the common target\n\n"
          f"The largest freshly recomputed relative L2 residual was **{max_fresh:.3e}**, "
          "below 1e-3. Relative backward errors also stayed below 3.22e-4, and the largest "
          f"host/WSE solution discrepancy was **{max_discrepancy:.3e}** in L-infinity norm. "
          "Residual size varies because each method crosses a discrete stopping threshold; "
          "a smaller terminal residual in one row is not evidence of a generally more accurate solver."
        ),
      },
      {"id": "accuracy_evidence", "type": "table", "tableId": "accuracy_table"},
      {
        "id": "methodology",
        "type": "markdown",
        "sourceId": "implementation_evidence",
        "body": (
          "## Paired hashes and unchanged kernels make the comparison auditable\n\n"
          "The harness stages the two official SDK examples, verifies their source hashes, "
          "and generates matched diagnostic Python drivers with strict anchor checks. The "
          "official CSL solver, stencil, and allreduce sources remain byte-for-byte unchanged. "
          "Each pair records commands, split compile/run timing, metadata, driver and source hashes, "
          "and one canonical SHA-256 over matrix A, b, and x0. A pair is rejected unless both "
          "solvers emit the same precomputed fingerprint. Solver order alternates by case."
        ),
      },
      {
        "id": "robustness",
        "type": "markdown",
        "sourceId": "validation_evidence",
        "body": (
          "## Validation reconstructed every claim from raw records\n\n"
          "The final validator required exactly eight successful solver records, one pair per z, "
          "first-threshold convergence, matching spectra and fingerprints, finite fresh residuals, "
          "consistent work formulas, positive timing, and device microseconds equal to cycles/850. "
          "The downloaded evidence archive matched its remote SHA-256 and passed the same validator "
          "again on the local machine."
        ),
      },
      {
        "id": "limitations",
        "type": "markdown",
        "sourceId": "scaling_evidence",
        "body": (
          "## What this study does not establish\n\n"
          "There is one simulator observation per cell, so the report does not estimate noise or "
          "confidence intervals. Device microseconds are cycles divided by 850 MHz, not independent "
          "evidence. The timer begins after the f_sync allreduce and includes post-tic solver "
          "initialization/initial-residual work, the iterative schedule, launches, and "
          "per-iteration scalar transfers; it is not isolated kernel throughput. Dense host-side "
          "eigenvalue and solution checks occur outside the device timer and make wall time unsuitable "
          "for solver ranking. The matrix condition number also rises from 7.425 to 9.335 as z grows, "
          "so the sweep changes both local size and the finite-domain spectrum."
        ),
      },
      {
        "id": "next_steps",
        "type": "markdown",
        "body": (
          "## Recommended next experiments\n\n"
          "1. Repeat each compiled run-only cell at least three times before making host-wall variability claims.\n"
          "2. Run separate PE-count sweeps: hold global N fixed for strong scaling, and hold local z fixed for weak scaling; compare collective-route cost.\n"
          "3. Compare 4x6 and 6x4 plus more extreme aspect ratios under a width-neutral matrix profile.\n"
          "4. Sweep conditioning or add preconditioners while preserving paired fingerprints.\n"
          "5. Repeat on physical hardware before drawing deployment-level latency conclusions."
        ),
      },
      {
        "id": "further_questions",
        "type": "markdown",
        "body": (
          "## Further questions\n\n"
          "Does the CG advantage persist once communication dominates at larger PE counts? "
          "Where does CG gain another iteration as z or condition number grows? How much of the "
          "fixed cycle component comes from full-rectangle allreduces versus host-driven launch and "
          "scalar-transfer overhead? A device-resident convergence loop would isolate that boundary."
        ),
      },
    ],
  }

  artifact = {
    "surface": "report",
    "manifest": manifest,
    "snapshot": {
      "version": 1,
      "generatedAt": generated_at,
      "status": "ready",
      "datasets": {
        "solver_results": solver_rows,
        "paired_results": pair_rows,
      },
    },
    "sources": [
      evidence_source,
      implementation_source,
      archive_source,
      validation_source,
    ],
  }

  OUTPUT.parent.mkdir(parents=True, exist_ok=True)
  OUTPUT.write_text(
    json.dumps(artifact, indent=2, ensure_ascii=False) + "\n",
    encoding="utf-8",
  )
  print(f"Wrote {OUTPUT}")
  print(
    "Report checks: "
    f"{len(solver_rows)} solver rows, {len(pair_rows)} pairs, "
    f"CG savings {min(savings_percent):.3f}%..{max(savings_percent):.3f}%"
  )


if __name__ == "__main__":
  main()
