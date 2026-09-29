"""Tests for the analytic Experiment 017 zero-edge/local-only controls."""

from __future__ import annotations

from fractions import Fraction
import hashlib
import json
from pathlib import Path
from typing import Any

import pytest

from tools import build_experiment017_zero_edge_local_only_control_v1 as builder
from tools import verify_experiment017_zero_edge_local_only_control_v1 as verifier


ROOT = Path(__file__).resolve().parents[1]
EXPERIMENT = ROOT / "experiments" / "017_a2_critical_pair_development"
MANIFEST_PATH = EXPERIMENT / "zero_edge_local_only_control_manifest_v1.json"
RECEIPT_PATH = (
    EXPERIMENT / "zero_edge_local_only_control_verification_v1.json"
)
BUILDER_PATH = (
    ROOT / "tools" / "build_experiment017_zero_edge_local_only_control_v1.py"
)
VERIFIER_PATH = (
    ROOT / "tools" / "verify_experiment017_zero_edge_local_only_control_v1.py"
)
MANIFEST_FILE_SHA256 = (
    "ca7a1d27f83c4f21c84ed7d6d30bc24b9f72acb7a869d7943d0d75b3b13087ed"
)
MANIFEST_SHA256 = (
    "14ed7e229ac622c19ee3fe7223beeb715ab461b3a80beb8a71544b031942cc74"
)
RECEIPT_FILE_SHA256 = (
    "3312eee91d45f81a232596a1ef48c116a13e110ec1a95fb416e0776e2631f77c"
)
BUILDER_SOURCE_SHA256 = (
    "376de61e099611639571dfeb2c00bd52ca2281b2f1cf65480abbc3c96333ee87"
)
VERIFIER_SOURCE_SHA256 = (
    "561f0e5d30ff344f4dbf88ad16d8c8f949567ecfbdbfc82a95148e9dfec3bc83"
)


def _sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


@pytest.fixture(scope="module")
def envelope() -> dict[str, Any]:
    return json.loads(MANIFEST_PATH.read_text(encoding="ascii"))


@pytest.fixture(scope="module")
def manifest(envelope: dict[str, Any]) -> dict[str, Any]:
    return envelope["manifest"]


def test_exact_artifact_receipt_and_source_identities(
    envelope: dict[str, Any],
) -> None:
    assert _sha256(MANIFEST_PATH) == MANIFEST_FILE_SHA256
    assert envelope["manifest_sha256"] == MANIFEST_SHA256
    assert builder.sha256_record(envelope["manifest"]) == MANIFEST_SHA256
    assert _sha256(RECEIPT_PATH) == RECEIPT_FILE_SHA256
    assert _sha256(BUILDER_PATH) == BUILDER_SOURCE_SHA256
    assert _sha256(VERIFIER_PATH) == VERIFIER_SOURCE_SHA256


def test_builder_and_verifier_reproduce_exact_bytes(tmp_path: Path) -> None:
    rebuilt = builder.build_manifest()
    assert builder.canonical_json_bytes(rebuilt) + b"\n" == (
        MANIFEST_PATH.read_bytes()
    )
    target = tmp_path / "manifest.json"
    assert builder.write_manifest(target) == rebuilt
    assert builder.write_manifest(target) == rebuilt
    observed = verifier.verify()
    assert observed == json.loads(RECEIPT_PATH.read_text(encoding="ascii"))
    receipt = tmp_path / "receipt.json"
    verifier._write_no_clobber(receipt, observed)
    verifier._write_no_clobber(receipt, observed)


def test_complete_three_size_two_arm_population(
    manifest: dict[str, Any],
) -> None:
    assert manifest["arm_order"] == [
        "C-topology-aware",
        "A-collective-baseline",
    ]
    assert [case["atom_count"] for case in manifest["cases"]] == [2, 8, 32]
    records = manifest["compile_records"]
    assert len(records) == 6
    assert [
        (record["case_id"], record["arm_id"]) for record in records
    ] == [
        (case["case_id"], arm)
        for case in manifest["cases"]
        for arm in manifest["arm_order"]
    ]
    assert manifest["complete_population_rule"][
        "all_case_arm_cross_product_records_required"
    ] is True
    assert manifest["complete_population_rule"][
        "deletion_or_replacement_after_outcomes_forbidden"
    ] is True


def _fraction(value: dict[str, int]) -> Fraction:
    return Fraction(value["numerator"], value["denominator"])


def test_every_case_has_exact_zero_charge_kkt_and_energy(
    manifest: dict[str, Any],
) -> None:
    for case in manifest["cases"]:
        size = case["atom_count"]
        chi = case["operator"]["electronegativity"]
        charges = [
            _fraction(value) for value in case["exact_reference"]["charges"]
        ]
        assert sum(charges) == 0
        hq = [
            4 * charges[index] + sum(charges) - charges[index]
            for index in range(size)
        ]
        assert all(
            hq[index] + chi[index] == 0 for index in range(size)
        )
        energy = Fraction(1, 2) * sum(
            charges[index] * hq[index] for index in range(size)
        ) + sum(chi[index] * charges[index] for index in range(size))
        assert energy == _fraction(case["exact_reference"]["energy"])
        assert energy == Fraction(-size, 6)


def test_every_case_is_genuinely_local_and_zero_edge(
    manifest: dict[str, Any],
) -> None:
    for case in manifest["cases"]:
        assert case["logical_mesh"] == {"height": 3, "width": 3}
        assert case["active_participant_pes"] == [4]
        assert set(case["atom_to_pe"]) == {4}
        assert case["directed_communication_edges"] == []
        assert case["prespecified_communication_counters"] == {
            "launched_batches": 0,
            "maximum_directed_link_batches": 0,
            "occupied_communication_epochs": 0,
            "payload_word_hops": 0,
            "transit_resident_words": 0,
        }


def test_compile_records_require_common_engine_and_no_timing(
    manifest: dict[str, Any],
) -> None:
    for record in manifest["compile_records"]:
        assert record["compile_required"] is True
        assert record["correctness_control"] is True
        assert record["same_descriptor_engine_required"] is True
        assert record[
            "scientific_bits_and_stopping_rule_must_match_across_arms"
        ] is True
        assert record["timing_eligible"] is False
        assert record["expected_directed_communication_edge_count"] == 0
        assert record["expected_launched_batch_count"] == 0
    assert manifest["complete_population_rule"][
        "fixture_specific_source_algorithm_allowed"
    ] is False


def test_claim_boundary_is_strictly_preexecution(
    manifest: dict[str, Any],
) -> None:
    assert set(manifest["claim_boundary"].values()) == {False}
    assert manifest["claim_boundary"] == {
        "chemistry_representativeness_claimed": False,
        "compiler_executed": False,
        "fabric_simulator_executed": False,
        "local_compute_cycles_predicted": False,
        "optimizer_or_campaign_outcomes_used": False,
        "physical_wse3_executed": False,
        "timing_or_speed_claimed": False,
    }


def test_verifier_rejects_tampered_manifest(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    value = json.loads(MANIFEST_PATH.read_text(encoding="ascii"))
    value["manifest"]["cases"][0]["directed_communication_edges"] = [[4, 5]]
    target = tmp_path / "tampered.json"
    target.write_bytes(verifier.canonical_json_bytes(value) + b"\n")
    monkeypatch.setattr(verifier, "MANIFEST_PATH", target)
    with pytest.raises(
        verifier.ControlVerificationError,
        match="manifest file digest changed",
    ):
        verifier.verify()
