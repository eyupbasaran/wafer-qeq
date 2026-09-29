"""Outcome-free tests for the Experiment 017 causal follow-up protocol."""

from __future__ import annotations

import ast
from collections import Counter
import hashlib
import json
from pathlib import Path
from typing import Any

import pytest

from tools import (
    build_experiment017_primary_sham_causal_followup_protocol_v1 as builder,
)
from tools import (
    verify_experiment017_primary_sham_causal_followup_protocol_v1 as verifier,
)


ROOT = Path(__file__).resolve().parents[1]
EXPERIMENT = ROOT / "experiments" / "017_a2_critical_pair_development"
PROTOCOL_PATH = EXPERIMENT / "primary_sham_causal_followup_protocol_v1.json"
RECEIPT_PATH = (
    EXPERIMENT
    / "primary_sham_causal_followup_protocol_verification_v1.json"
)
BUILDER_PATH = (
    ROOT
    / "tools"
    / "build_experiment017_primary_sham_causal_followup_protocol_v1.py"
)
VERIFIER_PATH = (
    ROOT
    / "tools"
    / "verify_experiment017_primary_sham_causal_followup_protocol_v1.py"
)

PROTOCOL_FILE_SHA256 = (
    "709cebf2c09dbc6ed1770775a640d672033b561e1d6a959b2ff25d382ec1c203"
)
PROTOCOL_SHA256 = (
    "53056253217f70bc31e3141ab705bdaaafcac7ecefe96d549e3bf3458944b34e"
)
RESTRICTED_PLAN_SHA256 = (
    "7fd15b808fbd3e1faa9c3735a49a33d67046b3e0c41b7d247fb1fd39b6e1a9f3"
)
MASKED_PLAN_SHA256 = (
    "fa5f65e4025f6f628b69c4aead0e170b44dd0dc19ecc9c9f8b6d51cac862a251"
)
COMPARATOR_PLAN_SHA256 = (
    "1ed6774128e70a6f1d1ed776e31156dd3d7ab5f0f39291c8a8f653972d3c57ab"
)
VERIFICATION_RECEIPT_FILE_SHA256 = (
    "f511cedccd7fd45a62c2b6f76d65dc8f52e66d4304b2199e1bd428508d883d9b"
)
BUILDER_SOURCE_SHA256 = (
    "be82fce7d1078a222176080a5619a4344cfdce209461eff1adf3bd6f5a09946e"
)
VERIFIER_SOURCE_SHA256 = (
    "25ad8486ed5fae4b61c33b848c2b5df4066975952baf1e1f0197f9feeca0bad7"
)
PRIOR_SENTINEL_ORDINALS = [0, 1, 78, 79, 146, 147, 204, 205]


def _sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


@pytest.fixture(scope="module")
def envelope() -> dict[str, Any]:
    return json.loads(PROTOCOL_PATH.read_text(encoding="ascii"))


@pytest.fixture(scope="module")
def protocol(envelope: dict[str, Any]) -> dict[str, Any]:
    return envelope["protocol"]


def test_frozen_protocol_and_verification_receipt_digests(
    envelope: dict[str, Any],
) -> None:
    assert _sha256(PROTOCOL_PATH) == PROTOCOL_FILE_SHA256
    assert envelope["protocol_sha256"] == PROTOCOL_SHA256
    assert builder.sha256_record(envelope["protocol"]) == PROTOCOL_SHA256
    assert verifier.PROTOCOL_FILE_SHA256 == PROTOCOL_FILE_SHA256
    assert verifier.PROTOCOL_SHA256 == PROTOCOL_SHA256
    assert verifier.RESTRICTED_PLAN_SHA256 == RESTRICTED_PLAN_SHA256
    assert verifier.MASKED_PLAN_SHA256 == MASKED_PLAN_SHA256
    assert verifier.COMPARATOR_PLAN_SHA256 == COMPARATOR_PLAN_SHA256
    assert _sha256(RECEIPT_PATH) == VERIFICATION_RECEIPT_FILE_SHA256
    assert _sha256(BUILDER_PATH) == BUILDER_SOURCE_SHA256
    assert _sha256(VERIFIER_PATH) == VERIFIER_SOURCE_SHA256


def test_builder_reconstructs_exact_protocol_without_optimizer(
    tmp_path: Path,
) -> None:
    rebuilt = builder.build_protocol()
    rebuilt_bytes = builder.canonical_json_bytes(rebuilt) + b"\n"
    assert rebuilt_bytes == PROTOCOL_PATH.read_bytes()
    temporary = tmp_path / "protocol.json"
    assert builder.write_protocol(temporary) == rebuilt
    assert temporary.read_bytes() == rebuilt_bytes
    assert builder.write_protocol(temporary) == rebuilt


def test_independent_verifier_matches_frozen_receipt() -> None:
    observed = verifier.verify_protocol()
    expected = json.loads(RECEIPT_PATH.read_text(encoding="ascii"))
    assert observed == expected
    record = observed["record"]
    assert record["checks"]["no_optimizer_or_solver_executed"] is True
    assert record["restricted"] == {"cell_count": 1120, "quartet_count": 280}
    assert record["masked"] == {"cell_count": 1120, "matched_pair_count": 560}
    assert record["comparator"] == {
        "alias_negative_control_cell_count": 160,
        "cell_count": 560,
        "prior_retained_sentinel_cell_count": 8,
        "prior_unretained_diagnostic_cell_count": 1,
    }


def _imported_modules(path: Path) -> set[str]:
    tree = ast.parse(path.read_text(encoding="utf-8"), filename=str(path))
    result = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            result.update(alias.name for alias in node.names)
        elif isinstance(node, ast.ImportFrom):
            result.add(node.module or "")
    return result


def test_builder_and_verifier_have_no_optimizer_import_or_execution_boundary() -> None:
    allowed_roots = {
        "__future__",
        "argparse",
        "collections",
        "hashlib",
        "json",
        "os",
        "pathlib",
        "re",
        "tempfile",
        "typing",
    }
    for path in (BUILDER_PATH, VERIFIER_PATH):
        roots = {name.split(".", 1)[0] for name in _imported_modules(path)}
        assert roots <= allowed_roots
        source = path.read_text(encoding="utf-8")
        assert "subprocess" not in source
        assert "waferqeq_compiler" not in source
    verifier_source = VERIFIER_PATH.read_text(encoding="utf-8")
    assert "build_experiment017_primary_sham_causal_followup" not in (
        verifier_source
    )


def test_restricted_plan_exact_order_and_closed_form_interactions(
    protocol: dict[str, Any],
) -> None:
    plan = protocol["designs"]["restricted_four_state_sham"]
    cells = plan["cells"]
    assert plan["cell_count"] == 1120
    assert plan["state_order"] == ["II", "S0I1", "I0A1", "S0A1"]
    assert plan["plan_sha256"] == RESTRICTED_PLAN_SHA256
    assert [cell["ordinal"] for cell in cells] == list(range(1120))
    for cell in cells:
        expected = (
            16 * cell["member_index"]
            + 8 * cell["payload_index"]
            + 4 * cell["capacity_index"]
            + cell["state_index"]
        )
        assert cell["ordinal"] == expected
        assert cell["sham_state"] == plan["state_order"][cell["state_index"]]
    for offset in range(0, len(cells), 4):
        quartet = cells[offset : offset + 4]
        a = quartet[0]["parameters"]["a"]
        c = quartet[0]["parameters"]["c"]
        capacity = quartet[0]["capacity_factor"]
        sham_batches = [
            item["structural_sham_prediction"]["launched_batches"]
            for item in quartet
        ]
        main_batches = [
            item["structural_main_prediction"]["launched_batches"]
            for item in quartet
        ]
        sham_interaction = (
            sham_batches[3]
            + sham_batches[0]
            - sham_batches[1]
            - sham_batches[2]
        )
        main_interaction = (
            main_batches[3]
            + main_batches[0]
            - main_batches[1]
            - main_batches[2]
        )
        if capacity == 1:
            assert sham_interaction == 0
            assert main_interaction == 0
        else:
            assert sham_interaction == -2 * a
            assert main_interaction == -(2 * a + c)
            assert main_interaction - sham_interaction == -c


def test_legacy_comparator_is_augmentation_not_route_replacement(
    protocol: dict[str, Any],
) -> None:
    plan = protocol["designs"]["legacy_main_optimizer_comparator"]
    cells = plan["cells"]
    assert plan["cell_count"] == 560
    assert plan["plan_sha256"] == COMPARATOR_PLAN_SHA256
    assert [cell["ordinal"] for cell in cells] == list(range(560))
    for cell in cells:
        expected = (
            8 * cell["member_index"]
            + 4 * cell["payload_index"]
            + 2 * cell["capacity_index"]
            + cell["arm_index"]
        )
        assert cell["ordinal"] == expected
        assert cell["matched_sham_enabled_ordinal"] == expected
    assert Counter(
        item["prior_unretained_diagnostic_execution"] for item in cells
    ) == {False: 559, True: 1}
    retained = [
        item["ordinal"]
        for item in cells
        if item["prior_retained_sham_enabled_sentinel_shard"]
    ]
    assert retained == PRIOR_SENTINEL_ORDINALS
    aliases = [
        item
        for item in cells
        if item["legacy_alias_exact_negative_control_expected"]
    ]
    assert len(aliases) == 160
    assert {item["parameters"]["a"] for item in aliases} == {2}
    identification = protocol["identification"][
        "legacy_main_optimizer_comparator"
    ]
    assert "append the exact" in identification["identified_intervention"]
    assert "pure main-route versus sham-route replacement" in (
        identification["not_identified"]
    )


def test_masked_plan_is_exact_same_code_A0_vs_S0_intervention(
    protocol: dict[str, Any],
) -> None:
    plan = protocol["designs"]["masked_main_vs_sham_optimizer_intervention"]
    cells = plan["cells"]
    assert plan["cell_count"] == 1120
    assert plan["condition_order"] == ["main-A0", "sham-S0"]
    assert plan["plan_sha256"] == MASKED_PLAN_SHA256
    assert [cell["ordinal"] for cell in cells] == list(range(1120))
    for cell in cells:
        expected = (
            16 * cell["member_index"]
            + 8 * cell["payload_index"]
            + 4 * cell["capacity_index"]
            + 2 * cell["arm_index"]
            + cell["condition_index"]
        )
        assert cell["ordinal"] == expected
    for offset in range(0, len(cells), 2):
        main, sham = cells[offset : offset + 2]
        assert main["masked_condition"] == "main-A0"
        assert sham["masked_condition"] == "sham-S0"
        assert main["masked_context"]["role1_common_A1_tree"] == (
            sham["masked_context"]["role1_common_A1_tree"]
        )
        main_context = dict(main["masked_context"])
        sham_context = dict(sham["masked_context"])
        for context in (main_context, sham_context):
            context.pop("candidate_order")
            context.pop("masked_condition")
            context.pop("role0_candidate_tree")
            context.pop("role0_candidate_tree_sha256")
        assert main_context == sham_context
    identification = protocol["identification"][
        "masked_main_vs_sham_optimizer_intervention"
    ]
    assert identification[
        "required_for_any_production_optimizer_main_vs_sham_claim"
    ] is True
    assert "sole route-level intervention" in (
        identification["condition_difference"]
    )


def test_estimands_caps_and_failure_policy_are_frozen(
    protocol: dict[str, Any],
) -> None:
    predictions = protocol["predictions_and_estimands"]
    assert predictions["at_capacity_p"] == {
        "main_interaction": "0",
        "main_minus_sham_interaction": "0",
        "sham_interaction": "0",
    }
    assert predictions["at_capacity_2p"]["sham_interaction"] == "-2a"
    assert predictions["at_capacity_2p"]["main_interaction"] == "-(2a+c)"
    assert predictions["at_capacity_2p"]["main_minus_sham_interaction"] == "-c"
    masked = predictions["masked_optimizer_predictions"]
    assert masked["capacity_p"]["A2_main_vs_sham_scientific_relation"] == (
        "equal"
    )
    assert masked["capacity_2p"]["A2_main_minus_sham_batch_difference"] == (
        "-c"
    )
    assert masked["capacity_modulated_main_minus_sham_escape_contrast"] == (
        "-c"
    )
    failure = protocol["failure_and_cap_policy"]
    assert failure["candidate_solve_cap"] == 320
    assert failure["candidate_solve_cap_is_right_censoring"] is True
    assert failure["candidate_solve_cap_is_local_optimum"] is False
    assert failure["success_filtering_allowed"] is False
    assert failure["partial_quartet_or_pair_inference_allowed"] is False


def test_campaign_a_custody_and_overlap_are_explicitly_bound(
    protocol: dict[str, Any],
) -> None:
    custody = protocol["custody_disclosure"]
    assert custody["known_prior_sham_enabled_cell_execution_count"] == 9
    assert custody["known_prior_sham_enabled_unique_ordinal_count"] == 8
    assert custody["known_prior_sham_enabled_unique_ordinals"] == (
        PRIOR_SENTINEL_ORDINALS
    )
    assert custody["prior_unretained_diagnostic"] == {
        "execution_count": 1,
        "ordinal": 0,
        "shard_written": False,
    }
    campaign = custody["prior_retained_campaign_a"]
    assert campaign["selected_ordinals"] == PRIOR_SENTINEL_ORDINALS
    assert campaign["terminal_shard_count"] == 8
    assert campaign[
        "scientific_outcome_values_inspected_before_protocol_freeze"
    ] is False
    assert campaign[
        "eligible_for_future_same_source_paired_causal_claim"
    ] is False
    deviation = campaign["concurrent_process_deviation"]
    assert deviation["unrelated_pytest_pid"] == 29784
    assert deviation["sentinel_execution_claimed_uncontended"] is False
    assert deviation["administrative_timing_eligible"] is False
    assert deviation["wall_time_or_throughput_claim_allowed"] is False
    assert deviation[
        "scientific_exact_counter_shards_eligible_under_current_local_non_evidence_policy"
    ] is True
    assert custody["restricted_sham_fixed_state_outcome_count_before_freeze"] == 0
    assert custody["masked_main_vs_sham_outcome_count_before_freeze"] == 0
    assert custody["legacy_only_comparator_outcome_count_before_freeze"] == 0


def test_protocol_tampering_fails_external_digest_pin(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    envelope: dict[str, Any],
) -> None:
    tampered = json.loads(json.dumps(envelope))
    tampered["protocol"]["status"] = "tampered"
    tampered["protocol_sha256"] = verifier.sha256_record(
        tampered["protocol"]
    )
    path = tmp_path / "tampered.json"
    path.write_bytes(verifier.canonical_json_bytes(tampered) + b"\n")
    monkeypatch.setattr(verifier, "PROTOCOL_PATH", path)
    with pytest.raises(
        verifier.ProtocolVerificationError,
        match="file digest changed",
    ):
        verifier.verify_protocol()