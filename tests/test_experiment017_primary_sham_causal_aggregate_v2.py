"""Synthetic, non-executing tests for privacy-safe causal aggregation v2."""

from __future__ import annotations

import copy
from pathlib import Path
from typing import Any

import pytest

from tools import aggregate_experiment017_primary_sham_causal_followups_v2 as aggregate
from tools import run_experiment017_primary_sham_causal_followups_v2 as runner


def _known_private_source_paths() -> frozenset[str]:
    return frozenset(
        {
            "docs/hardware/" + "EXPERIMENT017_SIMULATOR_TO_WSE3_LADDER_2026-07-27.md",
            "docs/paper/"
            + "EXPERIMENT017_PRIMARY_SHAM_CAUSAL_FOLLOWUP_ROADMAP_V1_"
            + "2026-07-27.md",
            "experiments/009_exact_schedule_oracle/evidence/"
            + "m4-fixed-tree-19/controller.json",
            "experiments/017_a2_critical_pair_development/"
            + "hardware_contract_closure_plan_"
            + "v1.json",
            "experiments/017_a2_critical_pair_development/"
            + "primary_sham_causal_followup_protocol_"
            + "v1.json",
            "tools/build_experiment017_primary_sham_causal_followup_protocol_"
            + "v1.py",
            "tools/verify_experiment017_primary_sham_causal_followup_protocol_"
            + "v1.py",
        }
    )


def _closure(digit: str = "1") -> dict[str, Any]:
    files = [
        {
            "byte_count": 6012,
            "path": runner.DISCLOSURE_RELATIVE_PATH.as_posix(),
            "sha256": runner.DISCLOSURE_FILE_SHA256,
        },
        {
            "byte_count": 1,
            "path": "synthetic/source.py",
            "sha256": digit * 64,
        },
    ]
    environment = {"schema": "synthetic-environment", "version": 2}
    payload = {"files": files, "runtime_environment": environment}
    return {
        "closure_sha256": runner.sha256_record(payload),
        "closure_sha256_scope": (
            "sha256-of-canonical-causal-execution-source-files-and-"
            "runtime-environment-v2"
        ),
        "file_count": 2,
        "files": files,
        "runtime_environment": environment,
    }


def _failed_outcome(message: str = "retained-synthetic-failure") -> dict[str, Any]:
    return {
        "all_stages_passed": False,
        "failures": [
            {
                "exception_message": message,
                "exception_type": "builtins.RuntimeError",
                "phase": "fixed-tree-exhaustive-solve",
            }
        ],
        "stage_statuses": {
            "registered-input-reconstruction": "passed",
            "fixed-tree-exhaustive-solve": "failed",
        },
        "status": "failed",
    }


def _item(
    ordinal: int,
    *,
    status: str = "completed",
    censored: bool = False,
    scientific_tuple: list[int] | None = None,
) -> dict[str, Any]:
    return {
        "all_stages_passed": status == "completed" and not censored,
        "arm_id": "A1",
        "capacity_id": "p",
        "censor": {
            "candidate_solve_count": 5,
            "censor_reason": "candidate-solve-cap" if censored else None,
            "censored": censored,
            "stop_reason": ("candidate-solve-cap" if censored else "local-optimum"),
        },
        "confirmatory_core_member": ordinal % 3 == 0,
        "failures": (
            []
            if status != "failed"
            else [
                {
                    "exception_message": "retained",
                    "exception_type": "builtins.RuntimeError",
                    "phase": "synthetic-phase",
                }
            ]
        ),
        "filename": f"synthetic-{ordinal:04d}.json",
        "final_schedule_record_sha256": "a" * 64,
        "final_schedule_tree_bytes_sha256": "b" * 64,
        "legacy_alias_exact_negative_control_expected": False,
        "masked_condition": None,
        "member_id": f"member-{ordinal // 16:03d}",
        "ordinal": ordinal,
        "ordered_trial_tree_objective_disposition_sha256": "c" * 64,
        "outcome_record_sha256": "d" * 64,
        "outcome_status": status,
        "parameters": {"a": 1, "b": 1, "c": 2},
        "payload_words": 1,
        "plan_cell_sha256": "e" * 64,
        "production_resolution_stratum": "explicit-retained",
        "record_sha256": "f" * 64,
        "scientific_tuple": scientific_tuple,
        "sham_state": None,
        "shard_file_sha256": "0" * 64,
        "stage_statuses": {"synthetic-stage": "passed"},
    }


def _completed_restricted_outcome(
    scientific_tuple: list[int],
) -> dict[str, Any]:
    objective = {
        field: value
        for field, value in zip(runner.SCIENTIFIC_FIELDS, scientific_tuple, strict=True)
    }
    return {
        "all_stages_passed": True,
        "cap_status": {
            "capped": False,
            "capped_reason": None,
            "solver_status": "optimal",
        },
        "failures": [],
        "objective": objective,
        "objective_sha256": runner.sha256_record(objective),
        "schedule": {"synthetic": "retained-schedule"},
        "schedule_sha256": "a" * 64,
        "stage_statuses": {"synthetic-stage": "passed"},
        "status": "completed",
    }


def _analytical_proof_envelope(
    *,
    ordinal: int,
    scientific_tuple: list[int],
    input_shard_record_sha256: str,
    plan_cell_sha256: str,
    execution_source_closure_sha256: str = "1" * 64,
    execution_plan_sha256: str = "2" * 64,
    protocol_file_sha256: str = "3" * 64,
    protocol_sha256: str = "4" * 64,
    schedule_sha256: str = "5" * 64,
    workload_sha256: str = "6" * 64,
    fixed_tree_sha256: str = "7" * 64,
) -> dict[str, Any]:
    observed = dict(zip(runner.SCIENTIFIC_FIELDS, scientific_tuple, strict=True))
    batch_count = observed["launched_batches"]
    link_count = observed["maximum_directed_link_batches"]
    assert batch_count >= link_count > 0
    minimum_counts = [link_count] + [1] * (batch_count - link_count)
    edges = [
        {
            "directed_edge": [2 * edge_id, 2 * edge_id + 1],
            "minimum_batch_count": minimum_count,
            "total_payload_words": minimum_count,
            "value_ids": [0],
        }
        for edge_id, minimum_count in enumerate(minimum_counts)
    ]
    record = {
        "abstract_profile_sha256": "8" * 64,
        "analytical_edge_batch_lower_bounds": edges,
        "analytical_lower_bounds": {
            "launched_batches": observed["launched_batches"],
            "maximum_directed_link_batches": observed["maximum_directed_link_batches"],
            "occupied_epochs": observed["occupied_epochs"],
        },
        "checks": dict(aggregate.ANALYTICAL_PROOF_CHECKS),
        "claim_boundary": dict(aggregate.optimality_certifier.CLAIM_BOUNDARY),
        "design_id": runner.DESIGN_S,
        "execution_plan_sha256": execution_plan_sha256,
        "execution_source_closure_sha256": execution_source_closure_sha256,
        "fixed_objective_terms": {
            "payload_word_hops": observed["payload_word_hops"],
            "transit_resident_words": observed["transit_resident_words"],
        },
        "fixed_tree_sha256": fixed_tree_sha256,
        "input_shard_record_sha256": input_shard_record_sha256,
        "observed_scientific_tuple": observed,
        "ordinal": ordinal,
        "plan_cell_sha256": plan_cell_sha256,
        "proof_method": (
            "independent-fixed-tree-depth-edge-payload-and-fixed-term-"
            "analytical-lower-bounds-v1"
        ),
        "protocol_file_sha256": protocol_file_sha256,
        "protocol_sha256": protocol_sha256,
        "schedule_sha256": schedule_sha256,
        "schema": aggregate.optimality_certifier.PROOF_SCHEMA,
        "status": "fixed-tree-five-field-scientific-optimality-certified",
        "version": aggregate.optimality_certifier.PROOF_VERSION,
        "workload_sha256": workload_sha256,
    }
    return {
        "record": record,
        "record_sha256": aggregate.optimality_certifier.proof_record_sha256(record),
        "record_sha256_scope": aggregate.optimality_certifier.PROOF_SCOPE,
    }


def _retain_analytical_proof(item: dict[str, Any]) -> None:
    proof = _analytical_proof_envelope(
        ordinal=item["ordinal"],
        scientific_tuple=item["scientific_tuple"],
        input_shard_record_sha256=item["record_sha256"],
        plan_cell_sha256=item["plan_cell_sha256"],
    )
    item["restricted_fixed_state_analytical_proof_envelope"] = proof
    item["restricted_fixed_state_analytical_proof_record_sha256"] = proof[
        "record_sha256"
    ]


def _rebind_analytical_proof(item: dict[str, Any]) -> None:
    proof = item["restricted_fixed_state_analytical_proof_envelope"]
    proof["record_sha256"] = aggregate.optimality_certifier.proof_record_sha256(
        proof["record"]
    )
    item["restricted_fixed_state_analytical_proof_record_sha256"] = proof[
        "record_sha256"
    ]


def _passing_strata() -> dict[str, Any]:
    return {"exact_registered_denominators_match": True}


def _expanded_parent_values(counts: list[tuple[int, int]]) -> list[int]:
    return [value for value, count in counts for _ in range(count)]


def _registered_strata_index(*, repeat_per_parent: int) -> list[dict[str, Any]]:
    if repeat_per_parent not in {8, 16}:
        raise ValueError("synthetic strata repeat must be 8 or 16")
    a_values = _expanded_parent_values([(1, 30), (2, 20), (3, 12), (4, 6), (5, 2)])
    b_values = _expanded_parent_values(
        [
            (1, 15),
            (2, 15),
            (3, 10),
            (4, 10),
            (5, 6),
            (6, 6),
            (7, 3),
            (8, 3),
            (9, 1),
            (10, 1),
        ]
    )
    c_values = _expanded_parent_values([(2, 30), (3, 20), (4, 12), (5, 6), (6, 2)])
    index = []
    ordinal = 0
    for parent in range(70):
        turn_label = "main(A0,A1,I0,I1)=1,1,1,1|sham(A0,A1,I0,I1)=" + (
            "2,1,1,1" if parent < 30 else "3,1,1,1"
        )
        boundary_label = f"{turn_label}|parent={parent:02d}"
        for replicate in range(repeat_per_parent):
            item = _item(ordinal)
            item.update(
                {
                    "boundary_edge_count_stratum": boundary_label,
                    "boundary_edge_geometry_record_sha256": f"{parent:064x}",
                    "capacity_id": "p" if replicate % 2 == 0 else "2p",
                    "confirmatory_core_member": parent < 24,
                    "member_id": f"synthetic-member-{parent:02d}",
                    "parameters": {
                        "a": a_values[parent],
                        "b": b_values[parent],
                        "c": c_values[parent],
                    },
                    "path_turn_count_stratum": turn_label,
                    "payload_words": 1 if (replicate // 2) % 2 == 0 else 2,
                    "production_resolution_stratum": (
                        "explicit-retained" if parent < 50 else "legacy-alias"
                    ),
                }
            )
            index.append(item)
            ordinal += 1
    return index


def test_synthetic_canonical_shard_requires_and_retains_analytical_proof(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    root = tmp_path / "campaign"
    shards = root / "shards"
    shards.mkdir(parents=True)
    closure = _closure()
    scientific_tuple = [2, 2, 1, 4, 2]
    cell = {
        "arm_id": "fixed-state",
        "capacity_id": "p",
        "cell_sha256": "2" * 64,
        "confirmatory_core_member": False,
        "member_id": "synthetic-member",
        "ordinal": 0,
        "parameters": {"a": 1, "b": 1, "c": 2},
        "payload_words": 1,
        "production_resolution_stratum": "explicit-retained",
        "sham_state": "II",
    }
    envelope = runner._shard_envelope(
        design_id=runner.DESIGN_S,
        plan_sha256=runner.PLAN_SHA256[runner.DESIGN_S],
        cell=cell,
        execution_closure=closure,
        outcome=_completed_restricted_outcome(scientific_tuple),
    )
    raw = runner.canonical_json_bytes(envelope) + b"\n"
    monkeypatch.setattr(
        aggregate,
        "_validate_shard_bytes",
        lambda observed_raw, **_kwargs: envelope,
    )
    synthetic_catalog = object()
    certified_calls = []

    def certify(
        observed_envelope: object,
        **kwargs: object,
    ) -> dict[str, Any]:
        assert observed_envelope is envelope
        assert kwargs == {
            "catalog": synthetic_catalog,
            "expected_execution_source_closure": closure,
            "ordinal": 0,
        }
        certified_calls.append(kwargs)
        record = envelope["record"]
        outcome = record["outcome"]
        return _analytical_proof_envelope(
            ordinal=0,
            scientific_tuple=scientific_tuple,
            input_shard_record_sha256=envelope["record_sha256"],
            plan_cell_sha256=record["plan_cell_sha256"],
            execution_source_closure_sha256=closure["closure_sha256"],
            execution_plan_sha256=record["execution_plan_sha256"],
            protocol_file_sha256=record["protocol_file_sha256"],
            protocol_sha256=record["protocol_sha256"],
            schedule_sha256=outcome["schedule_sha256"],
        )

    monkeypatch.setattr(
        aggregate.optimality_certifier,
        "certify_validated_s_envelope",
        certify,
    )
    filename = "s-restricted-fixed-state-outcome-0000.json"
    (shards / filename).write_bytes(raw)
    snapshot = {
        "binding_map": {
            0: {
                "file_sha256": runner.sha256_bytes(raw),
                "ordinal": 0,
                "record_sha256": envelope["record_sha256"],
            }
        },
        "completed_ordinals": [0],
        "execution_source_closure": closure,
        "root": root,
    }
    observed = aggregate._read_verified_index(
        snapshot,
        runner.DESIGN_S,
        plan={"cells": [cell]},
        catalog=synthetic_catalog,
    )
    assert len(certified_calls) == 1
    assert len(observed) == 1
    assert observed[0]["ordinal"] == 0
    assert observed[0]["record_sha256"] == envelope["record_sha256"]
    assert observed[0]["shard_file_sha256"] == runner.sha256_bytes(raw)
    proof = observed[0]["restricted_fixed_state_analytical_proof_envelope"]
    assert (
        observed[0]["restricted_fixed_state_analytical_proof_record_sha256"]
        == (proof["record_sha256"])
    )


def test_exact_inventory_rejects_missing_extra_and_symlink(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    root = tmp_path / "campaign"
    shards = root / "shards"
    shards.mkdir(parents=True)
    expected = [0, 1]
    for ordinal in expected:
        (shards / f"s-restricted-fixed-state-outcome-{ordinal:04d}.json").write_text(
            "{}", encoding="ascii"
        )
    assert len(aggregate._exact_shard_paths(root, runner.DESIGN_S, expected)) == 2
    (shards / "notes.txt").write_text("foreign", encoding="ascii")
    with pytest.raises(aggregate.CausalAggregateError):
        aggregate._exact_shard_paths(root, runner.DESIGN_S, expected)
    (shards / "notes.txt").unlink()
    (shards / "s-restricted-fixed-state-outcome-0001.json").unlink()
    with pytest.raises(aggregate.CausalAggregateError):
        aggregate._exact_shard_paths(root, runner.DESIGN_S, expected)
    target = shards / "target.json"
    target.write_text("{}", encoding="ascii")
    link = shards / "s-restricted-fixed-state-outcome-0001.json"
    try:
        link.symlink_to(target)
    except OSError:
        link.write_text("{}", encoding="ascii")
        original_is_symlink = Path.is_symlink
        monkeypatch.setattr(
            Path,
            "is_symlink",
            lambda self: self == link or original_is_symlink(self),
        )
    target.unlink()
    with pytest.raises(aggregate.CausalAggregateError):
        aggregate._exact_shard_paths(root, runner.DESIGN_S, expected)


def test_every_failure_and_censor_remains_in_exact_counts() -> None:
    index = [
        _item(0, status="failed"),
        _item(1, status="censored", censored=True),
        _item(2, scientific_tuple=[1, 2, 3, 4, 5]),
    ]
    counts = aggregate._build_counts(index)
    assert counts["outcome_status"] == {
        "censored": 1,
        "completed": 1,
        "failed": 1,
    }
    assert counts["censored"] == {"false": 2, "true": 1}
    assert counts["total_failure_records"] == 1
    assert sum(counts["all_stages_passed"].values()) == 3


def test_g4_reports_exact_registered_strata_including_boundary_edges() -> None:
    index = _registered_strata_index(repeat_per_parent=16)
    strata = aggregate._prespecified_strata(index)
    assert strata["exact_registered_denominators_match"] is True
    assert set(strata["observed_stratum_denominators"]) == {
        "a",
        "a_source_edge_scope",
        "b_parameter",
        "boundary_edge_count_stratum",
        "c",
        "capacity_id",
        "confirmatory_core_member",
        "path_turn_count_stratum",
        "payload_words",
        "production_resolution_stratum",
    }
    assert strata["observed_parent_denominators"] == {
        "all70": 70,
        "confirmatory_core24": 24,
    }
    boundary = strata["observed_stratum_denominators"]["boundary_edge_count_stratum"]
    assert len(boundary) == 70
    assert set(boundary.values()) == {16}
    assert all("main(A0,A1,I0,I1)=" in label for label in boundary)
    assert len(strata["boundary_edge_stratum_geometry_record_sha256"]) == 70
    turns = strata["observed_stratum_denominators"]["path_turn_count_stratum"]
    assert turns == {
        "main(A0,A1,I0,I1)=1,1,1,1|sham(A0,A1,I0,I1)=2,1,1,1": 480,
        "main(A0,A1,I0,I1)=1,1,1,1|sham(A0,A1,I0,I1)=3,1,1,1": 640,
    }
    assert len(strata["path_turn_stratum_parent_bindings"]) == 70
    assert (
        runner.sha256_record(strata["path_turn_stratum_parent_bindings"])
        == (strata["path_turn_stratum_parent_bindings_sha256"])
    )

    substituted_index = copy.deepcopy(index)
    for item in substituted_index:
        item["path_turn_count_stratum"] = f"b={item['parameters']['b']}"
    with pytest.raises(aggregate.CausalAggregateError, match="path-turn"):
        aggregate._prespecified_strata(substituted_index)

    index[0]["production_resolution_stratum"] = "post-outcome-substitute"
    drifted = aggregate._prespecified_strata(index)
    assert drifted["exact_registered_denominators_match"] is False


def test_g4_reports_l_campaigns_as_exact_560_plus_560_without_pooling() -> None:
    legacy_index = _registered_strata_index(repeat_per_parent=8)
    sham_index = copy.deepcopy(legacy_index)
    strata = aggregate._strata_by_campaign(
        runner.DESIGN_L,
        legacy_index,
        sham_index,
    )
    assert strata["exact_registered_denominators_match"] is True
    assert strata["pooling_performed"] is False
    assert strata["registered_campaign_cell_denominators"] == {
        "legacy_only": 560,
        "matched_new_sham": 560,
    }
    assert all(
        campaign_strata["all70_registered_scope"]["denominator"] == 560
        for campaign_strata in strata["campaigns_reported_separately"].values()
    )


def test_aggregate_inventory_enforces_campaign_entry_and_byte_budgets(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    root = tmp_path / "campaign"
    shards = root / "shards"
    shards.mkdir(parents=True)
    for ordinal in (0, 1):
        (shards / f"s-restricted-fixed-state-outcome-{ordinal:04d}.json").write_text(
            "{}", encoding="ascii"
        )
    monkeypatch.setattr(aggregate, "MAX_CAMPAIGN_SHARD_ENTRIES", 1)
    with pytest.raises(aggregate.CausalAggregateError, match="entry budget"):
        aggregate._exact_shard_paths(root, runner.DESIGN_S, [0, 1])
    monkeypatch.setattr(aggregate, "MAX_CAMPAIGN_SHARD_ENTRIES", 1120)
    monkeypatch.setattr(aggregate, "MAX_CAMPAIGN_TOTAL_SHARD_BYTES", 1)
    (shards / "s-restricted-fixed-state-outcome-0001.json").unlink()
    with pytest.raises(aggregate.CausalAggregateError, match="byte budget"):
        aggregate._exact_shard_paths(root, runner.DESIGN_S, [0])


def _restricted_index(*, retain_failure: bool = True) -> list[dict[str, Any]]:
    result = []
    for ordinal in range(1120):
        group = ordinal // 4
        state_index = ordinal % 4
        capacity = "p" if group % 2 == 0 else "2p"
        batches = [10, 10, 10, 10] if capacity == "p" else [10, 11, 11, 10]
        main_batches = [10, 10, 10, 10] if capacity == "p" else [10, 11, 11, 8]
        item = _item(
            ordinal,
            scientific_tuple=[9, batches[state_index], 1, 2, 3],
        )
        item.update(
            {
                "capacity_id": capacity,
                "member_id": f"member-{group // 4:03d}",
                "payload_words": 1 + ((group // 2) % 2),
                "sham_state": runner.STATE_ORDER[state_index],
                "structural_main_prediction_tuple": [
                    9,
                    main_batches[state_index],
                    1,
                    2,
                    3,
                ],
                "structural_sham_prediction_tuple": [
                    9,
                    batches[state_index],
                    1,
                    2,
                    3,
                ],
            }
        )
        result.append(item)
    if retain_failure:
        result[0]["all_stages_passed"] = False
        result[0]["outcome_status"] = "failed"
        result[0]["failures"] = [{"phase": "retained", "exception_type": "X"}]
    for item in result:
        if aggregate._ready(item):
            _retain_analytical_proof(item)
    return result


def test_s_gate_withholds_claim_but_retains_failed_quartet() -> None:
    custody = aggregate._restricted_quartets(_restricted_index())
    gates = aggregate._scientific_gate_status(
        runner.DESIGN_S,
        custody,
        _passing_strata(),
    )
    assert custody["complete_quartet_count"] == 280
    assert custody["estimand_ready_quartet_count"] == 279
    assert gates["gate_pass"]["G1_fixed_state_integrity_all_1120"] is False
    assert (
        gates["gate_pass"]["G2_fixed_state_solver_all_optimal_certified_uncapped"]
        is False
    )
    assert gates["affected_claim_disposition"].startswith("withheld")


def test_s_g2_requires_exact_1120_analytical_certificates() -> None:
    custody = aggregate._restricted_quartets(_restricted_index(retain_failure=False))
    gates = aggregate._scientific_gate_status(
        runner.DESIGN_S,
        custody,
        _passing_strata(),
    )
    assert custody["analytical_certificate_count"] == 1120
    assert custody["analytical_certificate_denominator"] == 1120
    assert custody["analytically_certified_quartet_count"] == 280
    assert all(
        len(quartet["analytical_optimality_proof_envelopes"]) == 4
        and len(quartet["analytical_optimality_proof_record_sha256s"]) == 4
        for quartet in custody["ordered_quartets"]
    )
    assert (
        gates["gate_pass"]["G2_fixed_state_solver_all_optimal_certified_uncapped"]
        is True
    )


@pytest.mark.parametrize(
    "perturbation",
    [
        "missing",
        "malformed",
        "wrong-ordinal",
        "nonattaining",
        "false-check",
    ],
)
def test_s_g2_fails_closed_for_invalid_analytical_proof(
    perturbation: str,
) -> None:
    index = _restricted_index(retain_failure=False)
    item = index[0]
    if perturbation == "missing":
        item.pop("restricted_fixed_state_analytical_proof_envelope")
        item.pop("restricted_fixed_state_analytical_proof_record_sha256")
    elif perturbation == "malformed":
        item["restricted_fixed_state_analytical_proof_envelope"] = {
            "record": "malformed"
        }
        item["restricted_fixed_state_analytical_proof_record_sha256"] = "0" * 64
    elif perturbation == "wrong-ordinal":
        proof = item["restricted_fixed_state_analytical_proof_envelope"]
        proof["record"]["ordinal"] = 1
        _rebind_analytical_proof(item)
    elif perturbation == "nonattaining":
        proof = item["restricted_fixed_state_analytical_proof_envelope"]
        proof["record"]["observed_scientific_tuple"]["launched_batches"] += 1
        _rebind_analytical_proof(item)
    else:
        proof = item["restricted_fixed_state_analytical_proof_envelope"]
        proof["record"]["checks"]["all_five_scientific_fields_attain_exact_bound"] = (
            False
        )
        _rebind_analytical_proof(item)

    custody = aggregate._restricted_quartets(index)
    gates = aggregate._scientific_gate_status(
        runner.DESIGN_S,
        custody,
        _passing_strata(),
    )
    assert custody["estimand_ready_quartet_count"] == 280
    assert custody["analytical_certificate_count"] == 1119
    assert custody["analytically_certified_quartet_count"] == 279
    assert gates["gate_pass"]["G1_fixed_state_integrity_all_1120"] is True
    assert (
        gates["gate_pass"]["G2_fixed_state_solver_all_optimal_certified_uncapped"]
        is False
    )


def test_s_gate_rejects_interaction_preserving_per_cell_drift() -> None:
    index = _restricted_index(retain_failure=False)
    # This leaves the p-capacity quartet interaction at zero, so the old
    # interaction-only gate passed despite all four sealed cell predictions
    # being wrong.
    for ordinal, batches in enumerate((11, 12, 13, 14)):
        index[ordinal]["scientific_tuple"][1] = batches
    custody = aggregate._restricted_quartets(index)
    gates = aggregate._scientific_gate_status(
        runner.DESIGN_S,
        custody,
        _passing_strata(),
    )
    assert custody["ordered_quartets"][0]["launched_batch_interaction"] == 0
    assert custody["frozen_per_cell_prediction_match_count"] == 1116
    assert (
        gates["gate_pass"]["G3_registered_structural_interaction_all_quartets"] is False
    )


def _masked_index(*, retain_censor: bool = True) -> list[dict[str, Any]]:
    result = []
    for ordinal in range(1120):
        pair = ordinal // 2
        condition = "main-A0" if ordinal % 2 == 0 else "sham-S0"
        capacity = "p" if (pair // 2) % 2 == 0 else "2p"
        arm = "A1" if pair % 2 == 0 else "A2"
        if capacity == "p":
            main_tuple = [9, 10, 1, 2, 3]
            sham_tuple = [9, 10, 1, 2, 3]
        elif arm == "A1":
            main_tuple = [9, 12, 1, 2, 3]
            sham_tuple = [9, 12, 1, 2, 3]
        else:
            main_tuple = [9, 10, 1, 2, 3]
            sham_tuple = [9, 12, 1, 2, 3]
        item = _item(
            ordinal,
            scientific_tuple=(main_tuple if condition == "main-A0" else sham_tuple),
        )
        item.update(
            {
                "arm_id": arm,
                "capacity_id": capacity,
                "masked_condition": condition,
                "member_id": f"member-{pair // 8:03d}",
                "payload_words": 1 + ((pair // 4) % 2),
            }
        )
        result.append(item)
    if retain_censor:
        result[1]["all_stages_passed"] = False
        result[1]["censor"]["censored"] = True
        result[1]["censor"]["censor_reason"] = "candidate-solve-cap"
        result[1]["outcome_status"] = "censored"
    return result


def test_m_gate_requires_all_560_uncensored_exact_pairs() -> None:
    custody = aggregate._masked_pairs(_masked_index())
    gates = aggregate._scientific_gate_status(
        runner.DESIGN_M,
        custody,
        _passing_strata(),
    )
    assert custody["complete_pair_count"] == 560
    assert custody["complete_condition_by_arm_quartet_count"] == 280
    assert custody["complete_capacity_contrast_count"] == 140
    assert custody["estimand_ready_pair_count"] == 559
    assert gates["gate_pass"]["G8_exact_masked_route_identity_all_1120"] is True
    assert gates["gate_pass"]["G9_production_main_vs_sham_all_pairs"] is False


def test_m_gate_rejects_pairwise_pass_that_breaks_registered_quartet() -> None:
    index = _masked_index(retain_censor=False)
    # Shift both 2p/A2 conditions together.  Their pairwise -c difference is
    # unchanged, but both within-condition A2-A1 deltas and all three
    # capacity-spanning contrasts are wrong.
    index[6]["scientific_tuple"][1] += 1
    index[7]["scientific_tuple"][1] += 1
    custody = aggregate._masked_pairs(index)
    gates = aggregate._scientific_gate_status(
        runner.DESIGN_M,
        custody,
        _passing_strata(),
    )
    assert custody["frozen_endpoint_policy_match_count"] == 560
    assert custody["frozen_condition_by_arm_policy_match_count"] == 279
    contrast = custody["ordered_capacity_contrasts"][0]
    assert contrast["capacity_modulated_main_A2_minus_A1_batch_interaction"] == -1
    assert contrast["capacity_modulated_sham_A2_minus_A1_batch_interaction"] == 1
    assert contrast["capacity_modulated_main_minus_sham_escape_contrast"] == -2
    assert gates["gate_pass"]["G9_production_main_vs_sham_all_pairs"] is False


def _legacy_fixture() -> tuple[
    list[dict[str, Any]],
    list[dict[str, Any]],
    dict[str, Any],
    dict[str, Any],
]:
    legacy_index = []
    sham_index = []
    legacy_cells = []
    sham_cells = []
    for ordinal in range(560):
        legacy = _item(ordinal, scientific_tuple=[9, 10, 1, 2, 3])
        sham = copy.deepcopy(legacy)
        member_id = f"member-{ordinal // 8:03d}"
        arm = "A1" if ordinal % 2 == 0 else "A2"
        capacity = "p" if (ordinal // 2) % 2 == 0 else "2p"
        payload = 1 + ((ordinal // 4) % 2)
        for item in (legacy, sham):
            item.update(
                {
                    "arm_id": arm,
                    "capacity_id": capacity,
                    "member_id": member_id,
                    "payload_words": payload,
                }
            )
        legacy_index.append(legacy)
        sham_index.append(sham)
        counterpart_sha = f"{ordinal:064x}"
        selected_sha = f"{ordinal + 560:064x}"
        alias = ordinal < 160
        legacy_cells.append(
            {
                "legacy_alias_exact_negative_control_expected": alias,
                "matched_sham_enabled_ordinal": ordinal,
                "matched_sham_enabled_plan_cell_sha256": counterpart_sha,
                "matched_sham_enabled_selected_context_sha256": selected_sha,
            }
        )
        sham_cells.append(
            {
                "plan_cell_sha256": counterpart_sha,
                "selected_context_sha256": selected_sha,
            }
        )
    return (
        legacy_index,
        sham_index,
        {"cells": legacy_cells},
        {"cells": sham_cells},
    )


def test_l_alias_gate_audits_exact_160_pairs_field_by_field() -> None:
    legacy, sham, legacy_plan, sham_plan = _legacy_fixture()
    custody = aggregate._legacy_pairs(
        legacy,
        sham,
        legacy_plan=legacy_plan,
        sham_plan=sham_plan,
    )
    assert custody["alias_expected_pair_count"] == 160
    assert custody["alias_gate_match_count"] == 160
    assert custody["raw_envelope_or_certificate_bytes_compared_for_alias_gate"] is False
    gates = aggregate._scientific_gate_status(
        runner.DESIGN_L,
        custody,
        _passing_strata(),
    )
    assert gates["gate_pass"]["G7_all_160_legacy_alias_negative_controls"] is True
    sham[3]["ordered_trial_tree_objective_disposition_sha256"] = "9" * 64
    custody = aggregate._legacy_pairs(
        legacy,
        sham,
        legacy_plan=legacy_plan,
        sham_plan=sham_plan,
    )
    assert custody["alias_gate_match_count"] == 159


def test_l_alias_gate_rejects_equal_missing_evidence() -> None:
    legacy, sham, legacy_plan, sham_plan = _legacy_fixture()
    for item in (legacy[0], sham[0]):
        item["censor"]["candidate_solve_count"] = None
        item["final_schedule_record_sha256"] = None
        item["final_schedule_tree_bytes_sha256"] = None
        item["ordered_trial_tree_objective_disposition_sha256"] = None
    custody = aggregate._legacy_pairs(
        legacy,
        sham,
        legacy_plan=legacy_plan,
        sham_plan=sham_plan,
    )
    gates = aggregate._scientific_gate_status(
        runner.DESIGN_L,
        custody,
        _passing_strata(),
    )
    assert custody["alias_expected_pair_count"] == 160
    assert custody["alias_evidence_complete_pair_count"] == 159
    assert custody["alias_gate_match_count"] == 159
    assert gates["gate_pass"]["G7_all_160_legacy_alias_negative_controls"] is False


def test_l_descent_step_cap_is_censoring_for_g6_and_g7() -> None:
    censor = aggregate._censor_record(
        {
            "optimizer": {
                "budget_censored": False,
                "candidate_solve_count": 5,
                "stop_reason": "descent-step-cap",
            },
            "status": "completed",
        }
    )
    assert censor == {
        "candidate_solve_count": 5,
        "censor_reason": "descent-step-cap",
        "censored": True,
        "stop_reason": "descent-step-cap",
    }
    legacy, sham, legacy_plan, sham_plan = _legacy_fixture()
    legacy[0]["censor"] = censor
    sham[0]["censor"] = copy.deepcopy(censor)
    custody = aggregate._legacy_pairs(
        legacy,
        sham,
        legacy_plan=legacy_plan,
        sham_plan=sham_plan,
    )
    gates = aggregate._scientific_gate_status(
        runner.DESIGN_L,
        custody,
        _passing_strata(),
    )
    assert custody["estimand_ready_pair_count"] == 559
    assert custody["alias_gate_match_count"] == 159
    assert gates["gate_pass"]["G5_same_closure_matched_optimizer_comparator"] is True
    assert gates["gate_pass"]["G6_candidate_augmentation_all_pairs_uncensored"] is False
    assert gates["gate_pass"]["G7_all_160_legacy_alias_negative_controls"] is False


def test_l_retained_capped_fixed_tree_trial_is_censoring() -> None:
    censor = aggregate._censor_record(
        {
            "optimizer": {
                "budget_censored": False,
                "candidate_solve_count": 2,
                "result": {
                    "trials": [
                        {"solver_status": "optimal"},
                        {"solver_status": "capped"},
                    ]
                },
                "stop_reason": "local-optimum",
            },
            "status": "completed",
        }
    )
    assert censor == {
        "candidate_solve_count": 2,
        "censor_reason": "retained-fixed-tree-trial-capped",
        "censored": True,
        "stop_reason": "local-optimum",
    }


def _fake_aggregate(design_id: str, closure: dict[str, Any]) -> dict[str, Any]:
    record = {
        "campaign_a_privacy_custody": aggregate.PRIVACY_CUSTODY_BOUNDARY,
        "design_id": design_id,
        "exact_cell_denominator": 1120,
        "execution_source_closure": closure,
        "frozen_gate_status": {"all_frozen_gates_passed": False},
        "frozen_plan_sha256": aggregate.FROZEN_PLAN_SHA256,
        "protocol_sha256": runner.PROTOCOL_SHA256,
        "protocol_version": 2,
        "registered_new_execution_cell_denominator": 3360,
        "schema": aggregate.AGGREGATE_SCHEMA,
        "shard_schema": runner.SHARD_SCHEMA,
        "shard_version": 2,
        "version": aggregate.AGGREGATE_VERSION,
    }
    return {
        "record": record,
        "record_sha256": runner.sha256_record(record),
        "record_sha256_scope": aggregate.ENVELOPE_SCOPE,
    }


def test_bundle_requires_fixed_s_m_l_order_and_never_pools() -> None:
    closure = _closure()
    ordered = [
        _fake_aggregate(design, closure) for design in aggregate.SCIENTIFIC_DESIGNS
    ]
    bundle = aggregate._bundle_record_from_aggregates(
        ordered,
        aggregator_source_bytes=b"synthetic-aggregate-source",
    )
    assert bundle["exact_new_execution_cell_denominator"] == 3360
    assert bundle["report_order"] == list(aggregate.SCIENTIFIC_DESIGNS)
    assert bundle["pooling_performed"] is False
    assert bundle["pooled_estimand"] is None
    with pytest.raises(aggregate.CausalAggregateError):
        aggregate._bundle_record_from_aggregates(
            ordered[:2],
            aggregator_source_bytes=b"synthetic",
        )
    with pytest.raises(aggregate.CausalAggregateError):
        aggregate._bundle_record_from_aggregates(
            [ordered[1], ordered[0], ordered[2]],
            aggregator_source_bytes=b"synthetic",
        )
    substituted = copy.deepcopy(ordered)
    substituted[2] = copy.deepcopy(substituted[1])
    with pytest.raises(aggregate.CausalAggregateError):
        aggregate._bundle_record_from_aggregates(
            substituted,
            aggregator_source_bytes=b"synthetic",
        )
    closure_drift = copy.deepcopy(ordered)
    closure_drift[2] = _fake_aggregate(
        aggregate.SCIENTIFIC_DESIGNS[2],
        _closure("2"),
    )
    with pytest.raises(
        aggregate.CausalAggregateError, match="one exact source closure"
    ):
        aggregate._bundle_record_from_aggregates(
            closure_drift,
            aggregator_source_bytes=b"synthetic",
        )


def test_aggregate_source_has_no_execution_call() -> None:
    source = aggregate.AGGREGATOR_PATH.read_text(encoding="utf-8")
    assert "runner.run_ordinals(" not in source
    assert "runner._execute_design_cell(" not in source
    assert "runner._validate_resume(" not in source
    assert "shard_validator.validate_shard_bytes(" in source
    forbidden = (
        "primary_sham_causal_followup_protocol_" + "v1.json",
        "primary_sham_causal_followup_protocol_verification_" + "v1.json",
        "experiment017-primary-sham-local-windows-campaign-a-" + "v1",
        "aggregate_experiment017_primary_sham_causal_followups as",
        "AppData" + "/Local/Temp",
    )
    assert all(item not in source for item in forbidden)


def test_v2_protocol_four_plans_and_3360_cell_census_are_exact(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    aggregate._assert_privacy_v2_contract()
    assert aggregate.AGGREGATE_VERSION == 2
    assert aggregate.FROZEN_PROTOCOL_FILE_SHA256 == runner.PROTOCOL_FILE_SHA256
    assert aggregate.FROZEN_PROTOCOL_SHA256 == runner.PROTOCOL_SHA256
    assert aggregate.FROZEN_PLAN_SHA256 == runner.PLAN_SHA256
    assert aggregate.FROZEN_CELL_COUNTS == {
        runner.DESIGN_S: 1120,
        runner.DESIGN_M: 1120,
        runner.DESIGN_L: 560,
        runner.DESIGN_L_NEW_SHAM: 560,
    }
    assert sum(aggregate.FROZEN_CELL_COUNTS.values()) == 3360
    monkeypatch.setattr(runner, "VERSION", 1)
    with pytest.raises(
        aggregate.CausalAggregateError,
        match="privacy-v2 protocol, plan, or census changed",
    ):
        aggregate._assert_privacy_v2_contract()


def test_v2_plan_order_duplicate_and_hash_tampering_fail_closed(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    design = runner.DESIGN_S
    cells = [{"ordinal": ordinal} for ordinal in range(1120)]
    plan = {
        "cells": cells,
        "plan_sha256": aggregate.FROZEN_PLAN_SHA256[design],
    }
    monkeypatch.setattr(runner, "_mode_plan", lambda _context, _design: plan)
    assert aggregate._plan_for({}, design) is plan
    duplicate = copy.deepcopy(plan)
    duplicate["cells"][1]["ordinal"] = 0
    monkeypatch.setattr(runner, "_mode_plan", lambda _context, _design: duplicate)
    with pytest.raises(aggregate.CausalAggregateError, match="identity or order"):
        aggregate._plan_for({}, design)
    tampered = copy.deepcopy(plan)
    tampered["plan_sha256"] = "0" * 64
    monkeypatch.setattr(runner, "_mode_plan", lambda _context, _design: tampered)
    with pytest.raises(aggregate.CausalAggregateError, match="identity or order"):
        aggregate._plan_for({}, design)


def test_v2_closure_requires_only_the_sanitized_disclosure_boundary() -> None:
    closure = _closure()
    assert aggregate._validate_closure(closure) == closure
    files = closure["files"]
    with pytest.raises(aggregate.CausalAggregateError, match="unique sanitized"):
        aggregate._validate_privacy_safe_source_paths(files[1:])
    duplicated = [files[0], files[0], files[1]]
    with pytest.raises(aggregate.CausalAggregateError, match="unique sanitized"):
        aggregate._validate_privacy_safe_source_paths(duplicated)
    tampered = copy.deepcopy(files)
    tampered[0]["sha256"] = "0" * 64
    with pytest.raises(aggregate.CausalAggregateError, match="binding changed"):
        aggregate._validate_privacy_safe_source_paths(tampered)
    diagnostic = copy.deepcopy(files)
    diagnostic[1]["path"] = "diagnostics/" + "private-campaign-a/raw.json"
    with pytest.raises(aggregate.CausalAggregateError, match="private"):
        aggregate._validate_privacy_safe_source_paths(diagnostic)
    absolute = copy.deepcopy(files)
    absolute[1]["path"] = "C:/" + "Users/owner/private.json"
    with pytest.raises(aggregate.CausalAggregateError, match="private"):
        aggregate._validate_privacy_safe_source_paths(absolute)
    private_protocol = copy.deepcopy(files)
    private_protocol[1]["path"] = (
        "experiments/017_a2_critical_pair_development/"
        "primary_sham_causal_followup_protocol_" + "v1.json"
    )
    with pytest.raises(aggregate.CausalAggregateError, match="private"):
        aggregate._validate_privacy_safe_source_paths(private_protocol)
    expected_private = _known_private_source_paths()
    assert aggregate.KNOWN_PRIVATE_SOURCE_PATHS == expected_private
    for path in sorted(expected_private):
        mutated = copy.deepcopy(files)
        mutated[1]["path"] = path
        with pytest.raises(aggregate.CausalAggregateError, match="private"):
            aggregate._validate_privacy_safe_source_paths(mutated)


def test_v2_shard_version_and_wall_time_fields_fail_closed(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    record = {
        "execution_plan_sha256": aggregate.FROZEN_PLAN_SHA256[runner.DESIGN_S],
        "outcome": {"status": "completed"},
        "protocol_file_sha256": aggregate.FROZEN_PROTOCOL_FILE_SHA256,
        "protocol_sha256": aggregate.FROZEN_PROTOCOL_SHA256,
        "schema": runner.SHARD_SCHEMA,
        "version": 1,
    }
    envelope = {"record": record}
    monkeypatch.setattr(
        aggregate.shard_validator,
        "validate_shard_bytes",
        lambda *_args, **_kwargs: envelope,
    )
    with pytest.raises(aggregate.CausalAggregateError, match="privacy-v2 binding"):
        aggregate._validate_shard_bytes(
            b"synthetic",
            design_id=runner.DESIGN_S,
            ordinal=0,
            execution_closure=_closure(),
            catalog=object(),
        )
    record["version"] = 2
    record["outcome"]["wall_time_seconds"] = 1.0
    with pytest.raises(aggregate.CausalAggregateError, match="timing evidence"):
        aggregate._validate_shard_bytes(
            b"synthetic",
            design_id=runner.DESIGN_S,
            ordinal=0,
            execution_closure=_closure(),
            catalog=object(),
        )
    assert (
        aggregate.PRIVACY_CUSTODY_BOUNDARY["prior_campaign_a_wall_time_eligible"]
        is False
    )
    assert (
        aggregate.CLAIM_BOUNDARY["scientific_wall_time_or_throughput_eligible"] is False
    )
    with pytest.raises(aggregate.CausalAggregateError, match="timing evidence"):
        aggregate._reject_outcome_timing_evidence(
            {"failure": "elapsed_seconds=1.0"},
            context="synthetic failure ledger",
        )
