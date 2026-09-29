"""Contract tests for the prospective Experiment 017 baseline correction."""

from __future__ import annotations

from pathlib import Path
import re


ROOT = Path(__file__).resolve().parents[1]
DOCUMENT = (
    ROOT
    / "docs"
    / "reproducibility"
    / "EXPERIMENT017_CPU_GPU_BASELINE_AND_COHORT_CORRECTION_V1_2026-07-28.md"
)
REQUIRED_ARMS = {
    "REF64",
    "CPU-PROD",
    "GPU-PROD",
    "CPU-SAME",
    "GPU-SAME",
    "WSE-C",
    "WSE-P",
    "WSE-G",
    "WSE-A",
}


def _text() -> str:
    return DOCUMENT.read_text(encoding="utf-8")


def _flat(text: str) -> str:
    """Normalize Markdown line wrapping while preserving prose tokens."""
    return " ".join(text.split())


def _table_arms(text: str) -> set[str]:
    return {
        match.group("arm")
        for match in re.finditer(
            r"^\| `(?P<arm>[A-Z0-9-]+)` \|",
            text,
            flags=re.MULTILINE,
        )
    }


def test_status_is_outcome_free_inactive_and_fail_closed() -> None:
    text = _text()
    prose = _flat(text)
    assert (
        "Status: **prospective, outcome-free, owner-review-pending, "
        "and inactive**."
    ) in prose
    assert "RED: no eligible CPU or GPU timing evidence exists" in prose
    assert "authorizes no execution, acquisition, upload, external message" in prose
    assert "authorize validation or blind execution" in prose
    assert "report a performance result" in prose


def test_exact_required_arm_universe_and_omission_proof() -> None:
    text = _text()
    assert _table_arms(text) == REQUIRED_ARMS
    assert "`CPU-SAME` may be omitted only if `CPU-PROD` proves" in text
    assert (
        "`GPU-SAME` has the identical rule relative to `GPU-PROD`"
        in text
    )
    omission = text.split("### Allowed same-arm omission proof", 1)[1]
    omission = omission.split("## Numerical contracts", 1)[0]
    for requirement in (
        "exact canonical operator",
        "`P32-isolation`",
        "same fused two-RHS recurrence",
        "independently replayed iteration",
        "no extra method-specific preprocessing",
        "source, build, compiler",
        "pre-validation independent review receipt",
    ):
        assert requirement in omission
    assert "cannot be chosen after validation or blind results" in omission


def test_p32_and_p64_profiles_are_separate_and_quality_gated() -> None:
    text = _text()
    assert "### `P32-isolation`" in text
    assert "### `P64-production`" in text
    p32 = text.split("### `P32-isolation`", 1)[1]
    p32 = _flat(p32.split("### `P64-production`", 1)[0])
    for required in (
        "exact canonical FP32",
        "FP32 state and operator storage",
        "Jacobi preconditioning",
        "replacement interval",
        "maximum 128 iterations",
        "`rtol=1e-5`",
        "`atol=1e-7`",
        "prefreeze candidates",
    ):
        assert required in p32

    p64 = text.split("### `P64-production`", 1)[1]
    p64 = _flat(p64.split("### Common external quality gate", 1)[0])
    assert "FP64 production semantics" in p64
    assert "time-to-validated-solution" in p64
    assert "not an identical-arithmetic comparison" in p64

    quality = text.split("### Common external quality gate", 1)[1]
    quality = _flat(quality.split("## Timing contracts", 1)[0])
    for endpoint in (
        "residuals for both S and T",
        "total-charge error",
        "KKT stationarity",
        "charge error against `REF64`",
        "QEq energy error",
        "nonfinite",
    ):
        assert endpoint in quality
    assert "Thresholds remain null" in quality


def test_timing_boundaries_charge_complete_work_and_both_horizons() -> None:
    text = _text()
    resident = text.split("### `resident-complete-solve`", 1)[1]
    resident = _flat(resident.split("### `operational-complete-QEq`", 1)[0])
    assert "Begin after" in resident
    assert "both S and T solves" in resident
    assert "final charge reconstruction" in resident
    assert "final synchronization" in resident
    assert "may not be called operational or end-to-end QEq" in resident

    operational = text.split("### `operational-complete-QEq`", 1)[1]
    operational = _flat(
        operational.split(
            "### Charged, excluded, and separately reported work",
            1,
        )[0]
    )
    assert "Begin with the next canonical frame's positions" in operational
    for charged in (
        "neighbor and QEq-operator construction",
        "preconditioner construction",
        "schedule selection",
        "failed candidate",
        "per-frame transfers",
        "`resident-complete-solve`",
        "validated charges and status",
    ):
        assert charged in operational

    accounting = text.split(
        "### Charged, excluded, and separately reported work",
        1,
    )[1]
    accounting = _flat(
        accounting.split("## Cohort contradiction closure", 1)[0]
    )
    for excluded in (
        "Executable compilation",
        "program load",
        "one-time force-field parsing",
        "archival file I/O",
    ):
        assert excluded in accounting
    assert "`H16`" in accounting
    assert "`H64`" in accounting
    assert "Both horizons are mandatory" in accounting
    assert "tested on `H64`" in accounting
    assert "No Fabric Simulator host wall time" in accounting


def test_five_seed_conflict_is_closed_at_parent_group_level() -> None:
    text = _text()
    cohort = text.split("## Cohort contradiction closure", 1)[1]
    cohort = _flat(
        cohort.split(
            "## Chemistry producer and performance-baseline version separation",
            1,
        )[0]
    )
    assert "parent group" in cohort
    assert "resampling and generalization unit" in cohort
    assert "Size descendants sharing a parent are paired repeated measures" in cohort
    assert "seed indices 0-1: development" in cohort
    assert "seed indices 2-3: validation" in cohort
    assert "seed indices 4-11: eight blind parent groups" in cohort
    assert "3 regimes x 8 blind parents = 24 independent parent groups" in cohort

    ics = cohort.split("### Minimum ICS tier", 1)[1]
    ics = ics.split("### Credible SC tier", 1)[0]
    assert "two frozen size cells per parent" in ics
    assert "48 blind parent-size sequences" in ics
    assert "768 nested performance frames" in ics
    assert "Two sizes do not support a scaling claim" in ics

    sc = cohort.split("### Credible SC tier", 1)[1]
    assert "at least three prospectively frozen size cells per parent" in sc
    assert "at least 100,000 atoms" in sc
    assert "72 blind parent-size sequences" in sc
    assert "1,152 nested performance frames" in sc
    assert "minimum opportunity to test" in sc
    assert "not proof of scaling" in sc


def test_lammps_producer_and_performance_versions_cannot_be_conflated() -> None:
    text = _text()
    section = text.split(
        "## Chemistry producer and performance-baseline version separation",
        1,
    )[1]
    section = _flat(
        section.split("## Tuning, repetitions, and statistics", 1)[0]
    )
    assert "stable_22Jul2025_update4" in section
    assert "611ca3b7f8525ba802373b04f9e3d632d515f7e3" in section
    assert "does **not** list the" in section
    assert "`matfree` keyword" in section
    assert (
        "`stable_22Jul2025_update4` may not be described as the "
        "matrix-free Kokkos baseline"
    ) in section
    assert "Never regenerate, relabel, or mutate chemistry-producer evidence" in section
    assert "performance-baseline candidate only" in section
    assert "On development parents only" in section
    assert "before validation" in section
    for url in (
        "https://docs.lammps.org/stable/fix_qeq_reaxff.html",
        "https://docs.lammps.org/stable/Speed_kokkos.html",
        "https://docs.lammps.org/fix_qeq_reaxff.html",
        "https://docs.lammps.org/Speed_kokkos.html",
        "https://docs.lammps.org/Build_extras.html",
    ):
        assert url in section


def test_tuning_statistics_and_failures_are_prospective() -> None:
    text = _text()
    section = text.split("## Tuning, repetitions, and statistics", 1)[1]
    section = _flat(
        section.split("## Prospective success and failure gates", 1)[0]
    )
    assert "Only development parent groups may choose" in section
    assert "Validation checks" in section
    assert "cannot select or retune" in section
    assert "30 complete technical blocks" in section
    assert "reduction to 20" in section
    assert "externally sealed before any validation timing" in section
    assert "workload-paired, not falsely described as same-session paired" in section
    assert "100,000 stratified whole-parent PCG64" in section
    assert "seed `20260728`" in section
    assert "Holm correction" in section
    assert "never silently removed, imputed, or replaced" in section
    assert "100% common numerical acceptance" in section


def test_thresholds_are_nonclaims_and_prerequisites_authorize_nothing() -> None:
    text = _text()
    gates = text.split("## Prospective success and failure gates", 1)[1]
    gates = _flat(gates.split("## Owner and external prerequisites", 1)[0])
    assert "thresholds, not observed results" in gates
    assert "at most 0.80" in gates
    assert "at least 1.25" in gates
    assert "at least 80%" in gates
    assert "less than 5%" in gates
    assert "no physical WSE-3 means no CPU/GPU/WSE wall-time speedup" in gates
    assert "minimum ICS tier may never be reinterpreted" in gates

    prerequisites = _flat(
        text.split("## Owner and external prerequisites", 1)[1]
    )
    for required in (
        "real author identity",
        "project license",
        "explicit owner approval",
        "chemistry-domain review",
        "hardware-access records",
        "machine-readable arm",
        "final owner-reviewed activation receipt",
    ):
        assert required in prerequisites
    assert "authorizes no execution, acquisition" in prerequisites


def test_exact_repository_evidence_citations_remain_present() -> None:
    text = _text()
    for citation in (
        "src/waferqeq/pcg.py:23-150",
        "src/waferqeq/direct.py:11-60",
        "experiments/000_cpu_oracle/RESULTS.md:22-47",
        "pyproject.toml:11-26",
        "run_m3_pcg_full_solve.py:37-44",
        "CHEMISTRY_ACQUISITION_AND_QUALIFICATION_2026-07-27.md:70-85",
        "EXPERIMENT017_ACCEPTANCE_SCORECARD_V1_2026-07-27.md:20-30",
        "SIMULATOR_TO_HARDWARE_PROTOCOL_V1.md:24-52",
    ):
        assert citation in text
