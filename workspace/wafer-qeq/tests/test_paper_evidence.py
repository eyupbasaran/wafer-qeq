from __future__ import annotations

import hashlib
import json
import tarfile
from pathlib import Path

import pytest


ROOT = Path(__file__).resolve().parents[1]
PAPER_DIR = ROOT / "docs" / "paper"
MATRIX_PATH = PAPER_DIR / "claim-evidence-matrix-v1.json"
ARCHIVE_PATH = (
    ROOT
    / "evidence"
    / "gate-e"
    / "campaign-v4"
    / "m3-geometry-batching-campaign-v4-final-a13b264c1878.tar.gz"
)
ARCHIVE_SHA256 = "d0f4f741c5fe6071ff7b55e1bd2544248d423a0fcc95976aa755a9e4839e297f"
GATE_E_ARTIFACT_REASON = "external content-addressed Gate E archive is not installed"
# Skip only genuine absence. A file-system object or broken symlink at the
# path is malformed installed state and must reach fail-closed validation.
GATE_E_ARCHIVE_ABSENT = not ARCHIVE_PATH.exists() and not ARCHIVE_PATH.is_symlink()
RESULT_MEMBER = "m3-geometry-batching-campaign-v4/result.json"
VERIFICATION_MEMBER = (
    "m3-geometry-batching-campaign-v4/"
    "postrun-validator-correction/campaign-verification.json"
)
CORRECTION_PATH = (
    ROOT
    / "post_run_corrections"
    / "m3_geometry_batching_campaign_v4"
    / "validator_correction.json"
)
CORRECTION_SHA256 = "f6aa1f1fab53f0e78a9ca1427e583bdfe92b2e74442e9acebdf8045a4a7d67a8"


def _sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


@pytest.fixture(scope="module")
def matrix() -> dict[str, object]:
    return json.loads(MATRIX_PATH.read_text(encoding="utf-8"))


@pytest.fixture(scope="module")
def sealed_records() -> tuple[dict[str, object], dict[str, object]]:
    if GATE_E_ARCHIVE_ABSENT:
        pytest.skip(GATE_E_ARTIFACT_REASON)
    assert _sha256(ARCHIVE_PATH) == ARCHIVE_SHA256
    with tarfile.open(ARCHIVE_PATH, mode="r:gz") as archive:
        result_stream = archive.extractfile(RESULT_MEMBER)
        verification_stream = archive.extractfile(VERIFICATION_MEMBER)
        assert result_stream is not None
        assert verification_stream is not None
        return json.load(result_stream), json.load(verification_stream)


@pytest.mark.artifact_required
@pytest.mark.skipif(GATE_E_ARCHIVE_ABSENT, reason=GATE_E_ARTIFACT_REASON)
def test_claim_matrix_binds_exact_sealed_archive(matrix) -> None:
    anchor = matrix["authoritative_archive"]
    assert anchor == {
        "path": (
            "evidence/gate-e/campaign-v4/"
            "m3-geometry-batching-campaign-v4-final-a13b264c1878.tar.gz"
        ),
        "sha256": ARCHIVE_SHA256,
        "result_member": RESULT_MEMBER,
        "manifest_member": "m3-geometry-batching-campaign-v4/ARTIFACTS.sha256",
        "verification_member": VERIFICATION_MEMBER,
    }
    assert _sha256(ARCHIVE_PATH) == ARCHIVE_SHA256


@pytest.mark.artifact_required
def test_sealed_campaign_primary_and_scope(sealed_records) -> None:
    result, verification = sealed_records
    assert result["status"] == "passed"
    assert result["correctness_and_provenance_status"] == "passed"
    assert result["target"] == "wse3-fabric-simulator"
    assert result["dataset_id"] == "lammps-reaxff-cho105-exact-v1"
    assert result["source_timestep"] == 0
    assert result["n_atoms"] == 105
    assert result["geometry_count"] == 6
    assert result["retained_arm_invocation_count"] == 54
    assert verification["status"] == "verification-passed"

    primary = result["primary"]
    assert primary["definition"] == "D_worst=max_r median_b[(G_B-G_S)/K_r]"
    assert primary["support_rule"] == "D_worst < 0"
    assert primary["D_worst_cycles_per_implemented_gather"] == -335.0
    assert primary["worst_geometry"] == "r2"
    assert primary["all_six_geometries_timing_eligible"] is True
    assert primary["universal_finite_grid_benefit_supported"] is True
    assert primary["outcome"] == "supported_all_six_geometries"


@pytest.mark.artifact_required
def test_every_geometry_supports_batched_vs_split_but_not_control(
    sealed_records,
) -> None:
    result, _ = sealed_records
    expected_rectangles = {
        "r1": [3, 35],
        "r2": [35, 3],
        "r3": [5, 21],
        "r4": [21, 5],
        "r5": [7, 15],
        "r6": [15, 7],
    }
    assert set(result["geometries"]) == set(expected_rectangles)

    for geometry_id, rectangle in expected_rectangles.items():
        geometry = result["geometries"][geometry_id]
        assert geometry["rectangle"] == rectangle
        assert geometry["eligible_for_campaign_primary"] is True
        assert geometry["batching_benefits_geometry"] is True
        assert geometry["batched_minus_split_cycles_per_gather"] < 0
        assert (
            geometry["sum_gather_envelope_cycles"]["median_deltas"][
                "batched_minus_control"
            ]
            > 0
        )
        assert (
            geometry["full_solve_cycles"]["median_deltas"]["batched_minus_control"] > 0
        )
        assert geometry["traffic"]["exact_arms_payload_word_hops_identical"] is True


def test_claim_matrix_does_not_promote_planned_claims(matrix) -> None:
    claims = {claim["claim_id"]: claim for claim in matrix["claims"]}
    assert claims["E-BATCH-001"]["status"] == "supported"
    assert claims["E-TRAFFIC-001"]["status"] == "supported"
    assert claims["E-CORR-001"]["status"] == "supported_with_mandatory_disclosure"
    assert claims["F-SPARSE-001"]["status"] == "unproven_planned"
    assert claims["F-MODEL-001"]["status"] == "unproven_planned"
    assert claims["H-WSE3-001"]["status"] == "unproven_no_hardware_access"
    assert claims["F-SPARSE-001"]["primary_artifact"] is None
    assert claims["F-MODEL-001"]["primary_artifact"] is None
    assert claims["H-WSE3-001"]["primary_artifact"] is None


@pytest.mark.artifact_required
def test_post_run_validator_correction_is_bound_and_non_scientific(
    sealed_records, matrix
) -> None:
    result, _ = sealed_records
    assert _sha256(CORRECTION_PATH) == CORRECTION_SHA256

    correction = result["post_run_validator_correction"]
    assert correction["correction_record_sha256"] == CORRECTION_SHA256
    assert correction["corrected_expectation_ids"] == [
        "compile-parameter-json-scalar-types",
        "compile-layout-argv-repository-relative-path",
    ]
    policy = correction["recovery_policy"]
    assert policy["validator_expectations_changed"] is True
    for key in (
        "analysis_branch_changed",
        "compiler_output_modified",
        "hypothesis_or_support_rule_changed",
        "per_geometry_results_modified",
        "per_geometry_verifications_modified",
        "raw_measurement_evidence_modified",
        "retained_invocations_rerun",
    ):
        assert policy[key] is False

    claims = {claim["claim_id"]: claim for claim in matrix["claims"]}
    assert claims["E-CORR-001"]["artifact_sha256"] == CORRECTION_SHA256
