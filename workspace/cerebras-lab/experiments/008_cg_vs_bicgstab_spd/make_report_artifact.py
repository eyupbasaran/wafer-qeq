#!/usr/bin/env python3
"""Create the canonical portable-report artifact from reviewed comparison data."""

from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path


HERE = Path(__file__).resolve().parent
COMPARISON = HERE / "comparison" / "comparison.json"
SOURCE_SQL = HERE / "comparison_source.sql"
OUTPUT = HERE / "comparison" / "report" / "artifact.json"
TITLE = "CG vs BiCGStab on Matched SPD Cases"


def main() -> None:
    generated_at = (
        datetime.now(timezone.utc)
        .replace(microsecond=0)
        .isoformat()
        .replace("+00:00", "Z")
    )
    comparison = json.loads(COMPARISON.read_text(encoding="utf-8"))
    solver_rows = comparison["solver_results"]
    pair_rows = comparison["paired_results"]
    sql = SOURCE_SQL.read_text(encoding="utf-8")

    # Compact display fields keep exact lookup tables readable in the report's
    # deliberately narrow technical-reading column.  Original numeric fields
    # remain in every snapshot row for source inspection and reuse.
    for row in solver_rows:
        row["case_solver_label"] = f'{row["case_label"]} - {row["solver"]}'
        row["recursive_rel_l2_display"] = (
            f'{row["recursive_relative_residual_l2"]:.6e}'
        )
        row["residual_linf_display"] = (
            f'{row["fresh_or_recomputed_residual_linf"]:.6g}'
        )
        row["backward_error_display"] = f'{row["relative_backward_error"]:.6e}'
    for row in pair_rows:
        row["iterations_cg_bicgstab"] = (
            f'{row["cg_iterations"]} / {row["bicgstab_iterations"]}'
        )
        row["spmvs_cg_bicgstab"] = (
            f'{row["cg_total_spmvs"]} / {row["bicgstab_total_spmvs"]}'
        )
        row["reductions_cg_bicgstab"] = (
            f'{row["cg_total_global_reductions"]} / '
            f'{row["bicgstab_total_global_reductions"]}'
        )
        row["device_us_cg_bicgstab"] = (
            f'{row["cg_device_runtime_us"]:.3f} / '
            f'{row["bicgstab_device_runtime_us"]:.3f}'
        )

    source = {
        "id": "comparison_evidence",
        "label": "Frozen matched-run comparison",
        "path": "experiments/008_cg_vs_bicgstab_spd/comparison_source.sql",
        "query": {
            "engine": "DuckDB",
            "language": "sql",
            "id": "cg-vs-bicgstab-spd-comparison-v1",
            "executed_at": generated_at,
            "sql": sql,
            "description": (
                "Reads the reviewed solver-level CSV produced by compare_solvers.py. "
                "That script validates the frozen CG and BiCGStab summary records and "
                "derives implementation work counts and paired timing ratios."
            ),
            "tables_used": [
                "experiments/008_cg_vs_bicgstab_spd/fresh-cg-results-13.60.206.210-20260720/results/summary.csv",
                "experiments/007_official_bicgstab_f32/fresh-results-13.60.206.210-20260720/results/summary.csv",
                "experiments/008_cg_vs_bicgstab_spd/comparison/solver_results.csv",
            ],
            "filters": [
                "Cases restricted to square_5x5_z5 and rectangle_4x6_z8.",
                "CG run IDs: 20260720T120537Z and 20260720T120556Z.",
                "BiCGStab run IDs: 20260720T093009Z and 20260720T093031Z.",
                "Only successful, converged SDK 2.10.0 WSE-3 simulator runs are included.",
                "Exactly one observation per solver and case; no averaging or sampling.",
            ],
            "metric_definitions": [
                "CG total SpMVs = 1 + k; BiCGStab total SpMVs = 1 + 2k, including initial residual construction.",
                "CG full-rectangle reductions = 1 + 2k; BiCGStab full-rectangle reductions = 1 + 5k.",
                "CG vector-update passes = 3k; BiCGStab vector-update passes = 6k.",
                "CG device-time savings fraction = 1 - CG device microseconds / BiCGStab device microseconds.",
                "Recursive relative L2 = recursive residual L2 / right-hand-side L2.",
                "Relative backward error = residual infinity norm / (matrix infinity norm * solution infinity norm + right-hand-side infinity norm).",
                "Recorded wall seconds reproduce each experiment's archival field; the differently partitioned fields are not used to rank solvers.",
            ],
        },
    }

    implementation_source = {
        "id": "implementation_evidence",
        "label": "Official SDK kernels and generated matched CG driver",
        "path": "experiments/008_cg_vs_bicgstab_spd/fresh-cg-results-13.60.206.210-20260720/worktree/benchmarks/conjugate-gradient/src/kernel_cg.csl",
        "query": {
            "description": (
                "Official SDK 2.10.0 Conjugate Gradient, 3-D seven-point stencil, "
                "and 2-D allreduce sources, plus the hash-guarded matched host driver."
            ),
            "tables_used": [
                "benchmarks/conjugate-gradient/src/kernel_cg.csl",
                "benchmarks/benchmark-libs/allreduce/pe.csl",
                "benchmarks/benchmark-libs/allreduce/layout.csl",
                "benchmarks/benchmark-libs/stencil_3d_7pts/wse3/pe.csl",
                "benchmarks/conjugate-gradient/run_spd_comparison.py",
            ],
        },
    }

    archive_source = {
        "id": "evidence_archive",
        "label": "Compact CG evidence archive",
        "path": "experiments/008_cg_vs_bicgstab_spd/cg-comparison-evidence-20260720T120537Z-120556Z.tar.gz",
        "query": {
            "description": (
                "Compact archive of source, commands, logs, metadata, summaries, and "
                "validation outputs for the two CG simulator runs. Large trace stream0 "
                "files remain on the remote host and are intentionally excluded."
            )
        },
    }

    manifest = {
        "version": 1,
        "surface": "report",
        "title": TITLE,
        "description": (
            "A controlled, source-backed comparison of the SDK f32 CG and BiCGStab "
            "implementations on two symmetric positive-definite systems."
        ),
        "generatedAt": generated_at,
        "cards": [],
        "charts": [
            {
                "id": "device_time_chart",
                "title": "Measured device time by solver and case",
                "subtitle": (
                    "One WSE-3 simulator observation per solver/case; host-driven measured region, microseconds"
                ),
                "type": "bar",
                "dataset": "solver_results",
                "sourceId": "comparison_evidence",
                "question": (
                    "Which solver used less measured device time on each matched SPD case?"
                ),
                "intent": "comparison",
                "rationale": (
                    "Grouped bars expose the four discrete same-unit observations without "
                    "implying a trend or statistical distribution."
                ),
                "encodings": {
                    "x": {
                        "field": "case_label",
                        "type": "nominal",
                        "label": "Matched SPD case",
                    },
                    "y": {
                        "field": "device_runtime_us",
                        "type": "quantitative",
                        "label": "Device time",
                        "unit": "microseconds",
                    },
                    "color": {
                        "field": "solver",
                        "type": "nominal",
                        "label": "Solver",
                    },
                    "label": {
                        "field": "device_runtime_us",
                        "type": "quantitative",
                        "format": "number",
                    },
                    "tooltip": [
                        {"field": "iterations", "type": "quantitative", "label": "Iterations"},
                        {"field": "total_spmvs", "type": "quantitative", "label": "Total SpMVs"},
                        {
                            "field": "total_global_reductions",
                            "type": "quantitative",
                            "label": "Full-grid reductions",
                        },
                        {"field": "device_cycles", "type": "quantitative", "label": "Device cycles"},
                        {"field": "sample_count", "type": "quantitative", "label": "Runs"},
                    ],
                },
                "xAxisTitle": "Matched SPD case",
                "yAxisTitle": "Device time (microseconds)",
                "valueFormat": "number",
                "unit": "microseconds",
                "layout": "full",
            }
        ],
        "tables": [
            {
                "id": "work_table",
                "title": "Iteration and work comparison",
                "subtitle": "Totals include initial residual construction; one run per cell",
                "dataset": "paired_results",
                "sourceId": "comparison_evidence",
                "density": "compact",
                "layout": "full",
                "defaultSort": {"field": "case_label", "direction": "asc"},
                "columns": [
                    {"field": "case_label", "label": "Case", "type": "text"},
                    {"field": "iterations_cg_bicgstab", "label": "Iter. CG / BiCG", "type": "text", "align": "right"},
                    {"field": "spmvs_cg_bicgstab", "label": "SpMV CG / BiCG", "type": "text", "align": "right"},
                    {"field": "reductions_cg_bicgstab", "label": "Reductions CG / BiCG", "type": "text", "align": "right"},
                ],
            },
            {
                "id": "accuracy_table",
                "title": "Convergence and residual checks",
                "subtitle": (
                    "Recursive L2 supports the common stopping test; L-infinity and backward error are recomputed checks"
                ),
                "dataset": "solver_results",
                "sourceId": "comparison_evidence",
                "density": "compact",
                "layout": "full",
                "defaultSort": {"field": "case_solver_label", "direction": "asc"},
                "columns": [
                    {"field": "case_solver_label", "label": "Case and solver", "type": "text"},
                    {
                        "field": "recursive_rel_l2_display",
                        "label": "Recursive rel. L2",
                        "type": "text",
                        "align": "right",
                    },
                    {
                        "field": "residual_linf_display",
                        "label": "Fresh/recomputed L-inf",
                        "type": "text",
                        "align": "right",
                    },
                    {
                        "field": "backward_error_display",
                        "label": "Backward error",
                        "type": "text",
                        "align": "right",
                    },
                ],
            },
        ],
        "sources": [source, implementation_source, archive_source],
        "blocks": [
            {"id": "report_title", "type": "markdown", "body": f"# {TITLE}"},
            {
                "id": "executive_summary",
                "type": "markdown",
                "sourceId": "comparison_evidence",
                "body": (
                    "## Executive Summary\n\n"
                    "CG converged in **9 iterations** on both matched SPD systems, while "
                    "BiCGStab converged in **6**. Iteration count alone reverses the practical "
                    "conclusion: CG used **10 SpMVs and 19 full-rectangle reductions**, versus "
                    "BiCGStab's **13 SpMVs and 31 reductions**. The measured device region was "
                    "**62.429 vs 81.439 microseconds** on the 5x5 case and **69.619 vs 90.849 "
                    "microseconds** on the 4x6 case—CG was **23.342%** and **23.369%** lower, "
                    "respectively. For these SPD cases and these SDK implementations, CG is the "
                    "better default; this does not extend to nonsymmetric matrices."
                ),
            },
            {"id": "device_time_visual", "type": "chart", "chartId": "device_time_chart"},
            {
                "id": "work_interpretation",
                "type": "markdown",
                "sourceId": "comparison_evidence",
                "body": (
                    "## Work, not iteration count, explains the result\n\n"
                    "A CG iteration is cheaper. In the measured implementations it performs one "
                    "SpMV, two global reductions, and three vector-update passes. A BiCGStab "
                    "iteration performs two SpMVs, five global reductions, and six vector-update "
                    "passes. Including initialization, the completed CG solves therefore avoided "
                    "**3 SpMVs (23.077%)** and **12 reductions (38.710%)** per case despite taking "
                    "50% more iterations. Here, a global reduction spans the full 2-D PE rectangle: "
                    "the collective reduces across one PE dimension and then the other, rather "
                    "than producing independent row-only or column-only answers."
                ),
            },
            {"id": "work_evidence", "type": "table", "tableId": "work_table"},
            {
                "id": "accuracy_interpretation",
                "type": "markdown",
                "sourceId": "comparison_evidence",
                "body": (
                    "## Both solvers met the same convergence criterion\n\n"
                    "Both stopped when the recursive squared residual satisfied "
                    "**||r||2^2 <= (1e-3 ||b||2)^2**. BiCGStab happened to cross the threshold "
                    "farther and ended with smaller terminal residuals in these two runs. That is "
                    "threshold overshoot, not evidence that BiCGStab is intrinsically more "
                    "accurate. Compare recursive relative L2 between solvers; the archived "
                    "BiCGStab result did not freshly recompute L2. Fresh/recomputed L-infinity "
                    "residuals and relative backward errors provide the common post-solve checks."
                ),
            },
            {"id": "accuracy_evidence", "type": "table", "tableId": "accuracy_table"},
            {
                "id": "methodology",
                "type": "markdown",
                "sourceId": "comparison_evidence",
                "body": (
                    "## Controlled methodology\n\n"
                    "The comparison holds fixed f32 arithmetic, SDK 2.10.0, WSE-3 simulation, "
                    "matrix generator, right-hand side, zero initial guess, stopping tolerance, "
                    "20-iteration cap, PE rectangle, local z length, stencil code, allreduce code, "
                    "and host-driven timing pattern. The stock CG host example was not directly "
                    "comparable, so a hash-guarded generated driver changed only its initial guess "
                    "and center coefficient; official CSL kernels remained unchanged. CG stored "
                    "and verified exact A/b/x0 fingerprints. The older BiCGStab logs did not store "
                    "fingerprints, so identity is supported by an independent reconstruction plus "
                    "matching dimensions, nonzeros, spectrum, initial residual, tolerance, and SDK generator."
                ),
            },
            {
                "id": "limitations",
                "type": "markdown",
                "sourceId": "comparison_evidence",
                "body": (
                    "## Limitations\n\n"
                    "This is **one simulator observation per solver and case**, not a distribution "
                    "and not physical-wafer performance. Device microseconds are derived from the "
                    "same cycle counts and reference clock, so they are two presentations of one "
                    "measurement. The measured region includes the host-driven solver schedule, "
                    "including per-iteration launches and residual-scalar transfers; it is not pure "
                    "kernel throughput. Recorded wall fields are preserved for reproducibility but "
                    "not ranked because the archived experiments partition compile/run timing differently."
                ),
            },
            {
                "id": "recommendation",
                "type": "markdown",
                "body": (
                    "## Recommendation and next experiment\n\n"
                    "Use CG when the operator is demonstrably symmetric positive definite; its "
                    "short recurrence and lower collective count are the natural fit. Retain "
                    "BiCGStab for nonsymmetric or otherwise non-CG-compatible systems. Next, sweep "
                    "larger PE grids and condition numbers, add repeated host-wall measurements, "
                    "and test preconditioned variants. On physical hardware, record both device "
                    "cycles and end-to-end latency before making deployment claims."
                ),
            },
            {
                "id": "source_notes",
                "type": "markdown",
                "body": (
                    "## Source notes\n\n"
                    "`compare_solvers.py` generates the reviewed datasets from the frozen "
                    "experiment 007 and 008 summary CSVs; `make_report_artifact.py` creates this "
                    "report snapshot. Exact commands, logs, metadata, source "
                    "hashes, and validation outputs are retained in the experiment directories "
                    "and compact evidence archive. The chart deliberately shows only device time; "
                    "a wall-time chart was omitted because the archival wall fields are not "
                    "identically partitioned."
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
        "sources": [source, implementation_source, archive_source],
    }

    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    OUTPUT.write_text(json.dumps(artifact, indent=2) + "\n", encoding="utf-8")
    print(OUTPUT)


if __name__ == "__main__":
    main()
