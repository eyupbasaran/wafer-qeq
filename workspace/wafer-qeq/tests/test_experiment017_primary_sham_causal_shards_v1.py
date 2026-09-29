"""Adversarial tests for the outcome-free Experiment 017 shard validator."""

from __future__ import annotations

import ast
import copy
from pathlib import Path
from typing import Any

import pytest

from tools import verify_experiment017_primary_sham_causal_shards_v1 as validator


@pytest.fixture(scope="module")
def catalog() -> validator.FrozenCellCatalog:
    return validator.load_frozen_cell_catalog()


def _closure(tag: str = "fixture") -> dict[str, Any]:
    files = [
        {
            "byte_count": len(tag),
            "path": f"tests/{tag}.txt",
            "sha256": validator.sha256_record({"tag": tag}),
        }
    ]
    runtime = {
        "implementation": "synthetic-test-only",
        "platform": "outcome-free",
        "version": 1,
    }
    payload = {"files": files, "runtime_environment": runtime}
    return {
        "closure_sha256": validator.sha256_record(payload),
        "closure_sha256_scope": (
            "sha256-of-canonical-causal-execution-source-files-and-"
            "runtime-environment-v1"
        ),
        "file_count": len(files),
        "files": files,
        "runtime_environment": runtime,
    }


def _failure(phase: str) -> dict[str, str]:
    return {
        "exception_message": "deterministic synthetic retained failure",
        "exception_type": "builtins.RuntimeError",
        "phase": phase,
    }


def _restricted_retained_failure() -> dict[str, Any]:
    stages = {stage: "not-attempted" for stage in validator.S_STAGE_ORDER}
    stages[validator.S_STAGE_ORDER[0]] = "passed"
    stages[validator.S_STAGE_ORDER[1]] = "passed"
    stages[validator.S_STAGE_ORDER[2]] = "failed"
    return {
        "all_stages_passed": False,
        "cap_status": None,
        "failures": [_failure(validator.S_STAGE_ORDER[2])],
        "fixed_tree_result": None,
        "fixed_tree_result_sha256": None,
        "objective": None,
        "objective_sha256": None,
        "schedule": None,
        "schedule_sha256": None,
        "stage_statuses": stages,
        "status": "failed",
    }


def _legacy_retained_failure() -> dict[str, Any]:
    stages = {stage: "not-attempted" for stage in validator.OPTIMIZER_STAGE_ORDER}
    stages[validator.OPTIMIZER_STAGE_ORDER[0]] = "passed"
    stages[validator.OPTIMIZER_STAGE_ORDER[1]] = "passed"
    stages[validator.OPTIMIZER_STAGE_ORDER[2]] = "failed"
    return {
        "all_stages_passed": False,
        "certificate": None,
        "certificate_record_sha256": None,
        "device_structural_lowering": None,
        "failures": [_failure(validator.OPTIMIZER_STAGE_ORDER[2])],
        "final_schedule": None,
        "final_schedule_sha256": None,
        "optimizer": None,
        "stage_statuses": stages,
        "status": "failed",
    }


def _masked_retained_failure(
    *,
    cell: dict[str, Any],
    closure: dict[str, Any],
) -> dict[str, Any]:
    stages = {stage: "not-attempted" for stage in validator.M_STAGE_ORDER}
    stages[validator.M_STAGE_ORDER[0]] = "passed"
    stages[validator.M_STAGE_ORDER[1]] = "passed"
    stages[validator.M_STAGE_ORDER[2]] = "failed"
    spec = validator._masked_spec_from_cell(
        cell,
        execution_source_closure_sha256=closure["closure_sha256"],
        gate_identity_sha256=validator.MASKED_GATE_IDENTITY_SHA256,
    )
    optimizer = {
        "budget_censored": False,
        "candidate_attempt_count": None,
        "candidate_solve_count": None,
        "censor_reason": None,
        "descent_step_count": None,
        "final_state": None,
        "gate_audit_sha256": None,
        "gate_identity_sha256": validator.MASKED_GATE_IDENTITY_SHA256,
        "masked_spec": spec,
        "masked_spec_sha256": validator.sha256_record(spec),
        "result": None,
        "result_sha256": None,
        "stop_reason": None,
        "trial_disposition_counts": None,
        "trial_solver_status_counts": None,
    }
    return {
        "all_stages_passed": False,
        "certificate": None,
        "certificate_record_sha256": None,
        "device_structural_lowering": None,
        "failures": [_failure(validator.M_STAGE_ORDER[2])],
        "final_schedule": None,
        "final_schedule_sha256": None,
        "optimizer": optimizer,
        "stage_statuses": stages,
        "status": "failed",
    }


def _outcome(
    design_id: str,
    *,
    cell: dict[str, Any],
    closure: dict[str, Any],
) -> dict[str, Any]:
    if design_id == validator.DESIGN_S:
        return _restricted_retained_failure()
    if design_id == validator.DESIGN_M:
        return _masked_retained_failure(cell=cell, closure=closure)
    return _legacy_retained_failure()


def _envelope(
    catalog: validator.FrozenCellCatalog,
    design_id: str,
    ordinal: int,
    *,
    closure: dict[str, Any] | None = None,
) -> dict[str, Any]:
    execution_closure = copy.deepcopy(closure if closure is not None else _closure())
    cell = catalog.expected_cell(design_id, ordinal)
    record = {
        "claim_boundary": copy.deepcopy(validator.CLAIM_BOUNDARY),
        "design_id": design_id,
        "execution_plan_sha256": catalog.plan_sha256s[design_id],
        "execution_source_closure": execution_closure,
        "matrix_complete": False,
        "outcome": _outcome(design_id, cell=cell, closure=execution_closure),
        "pair_custody": copy.deepcopy(validator.PAIR_CUSTODY),
        "plan_cell": cell,
        "plan_cell_sha256": catalog.cell_sha256s[design_id][ordinal],
        "protocol_design_key": validator.PROTOCOL_DESIGN_KEY[design_id],
        "protocol_file_sha256": validator.PROTOCOL_FILE_SHA256,
        "protocol_sha256": validator.PROTOCOL_SHA256,
        "protocol_verification_file_sha256": (validator.PROTOCOL_RECEIPT_FILE_SHA256),
        "schema": validator.SHARD_SCHEMA,
        "self_hash_security_scope": "integrity-not-authenticity-v1",
        "version": 1,
    }
    return {
        "record": record,
        "record_sha256": validator.sha256_record(record),
        "record_sha256_scope": ("sha256-of-canonical-ascii-json-of-record-field-v1"),
    }


def _rehash(envelope: dict[str, Any]) -> bytes:
    envelope["record_sha256"] = validator.sha256_record(envelope["record"])
    return validator.canonical_json_bytes(envelope) + b"\n"


@pytest.mark.parametrize("design_id", validator.DESIGN_ORDER)
def test_synthetic_runner_shaped_retained_failures_validate(
    catalog: validator.FrozenCellCatalog,
    design_id: str,
) -> None:
    closure = _closure(design_id[:1])
    envelope = _envelope(catalog, design_id, 0, closure=closure)
    raw = validator.canonical_json_bytes(envelope) + b"\n"

    observed = validator.validate_shard_bytes(
        raw,
        design_id=design_id,
        ordinal=0,
        expected_execution_source_closure=closure,
        catalog=catalog,
    )

    assert observed == envelope


def test_frozen_catalog_has_exact_ordered_denominators(
    catalog: validator.FrozenCellCatalog,
) -> None:
    assert tuple(catalog.cell_sha256s) == validator.DESIGN_ORDER
    assert [len(catalog.cell_sha256s[item]) for item in validator.DESIGN_ORDER] == [
        1120,
        1120,
        560,
        560,
    ]
    for design_id in validator.DESIGN_ORDER:
        assert catalog.expected_cell(design_id, 0)["ordinal"] == 0
        assert catalog.expected_cell(design_id, 1)["ordinal"] == 1
        assert catalog.expected_cell(design_id, 0) != catalog.expected_cell(
            design_id, 1
        )


def test_wrong_frozen_cell_is_rejected_after_canonical_rehash(
    catalog: validator.FrozenCellCatalog,
) -> None:
    envelope = _envelope(catalog, validator.DESIGN_S, 0)
    envelope["record"]["plan_cell"] = catalog.expected_cell(validator.DESIGN_S, 1)
    envelope["record"]["plan_cell_sha256"] = catalog.cell_sha256s[validator.DESIGN_S][1]

    with pytest.raises(validator.CausalShardValidationError):
        validator.validate_shard_bytes(
            _rehash(envelope),
            design_id=validator.DESIGN_S,
            ordinal=0,
            catalog=catalog,
        )


def test_empty_stage_map_is_rejected_even_when_outer_hash_is_recomputed(
    catalog: validator.FrozenCellCatalog,
) -> None:
    envelope = _envelope(catalog, validator.DESIGN_S, 0)
    envelope["record"]["outcome"]["stage_statuses"] = {}

    with pytest.raises(validator.CausalShardValidationError):
        validator.validate_shard_bytes(
            _rehash(envelope),
            design_id=validator.DESIGN_S,
            ordinal=0,
            catalog=catalog,
        )


def test_arbitrary_s_tuple_and_claimed_completion_are_rejected(
    catalog: validator.FrozenCellCatalog,
) -> None:
    envelope = _envelope(catalog, validator.DESIGN_S, 0)
    outcome = envelope["record"]["outcome"]
    arbitrary = {
        "canonical_state_hex": "00",
        "canonical_state_sha256": validator.sha256_bytes(b"\x00"),
        "launched_batches": 999,
        "maximum_directed_link_batches": 999,
        "occupied_epochs": 999,
        "payload_word_hops": 999,
        "schema": "waferqeq.a2-objective",
        "transit_resident_words": 999,
        "version": 1,
    }
    outcome["objective"] = arbitrary
    outcome["objective_sha256"] = validator.sha256_record(arbitrary)
    outcome["failures"] = []
    outcome["stage_statuses"] = {stage: "passed" for stage in validator.S_STAGE_ORDER}
    outcome["all_stages_passed"] = True
    outcome["status"] = "completed"

    with pytest.raises(validator.CausalShardValidationError):
        validator.validate_shard_bytes(
            _rehash(envelope),
            design_id=validator.DESIGN_S,
            ordinal=0,
            catalog=catalog,
        )


@pytest.mark.parametrize(
    "design_id",
    [validator.DESIGN_L, validator.DESIGN_L_NEW_SHAM],
)
def test_missing_l_result_certificate_and_lowering_are_not_completion(
    catalog: validator.FrozenCellCatalog,
    design_id: str,
) -> None:
    envelope = _envelope(catalog, design_id, 0)
    outcome = envelope["record"]["outcome"]
    outcome["failures"] = []
    outcome["stage_statuses"] = {
        stage: "passed" for stage in validator.OPTIMIZER_STAGE_ORDER
    }
    outcome["all_stages_passed"] = True
    outcome["status"] = "completed"

    with pytest.raises(validator.CausalShardValidationError):
        validator.validate_shard_bytes(
            _rehash(envelope),
            design_id=design_id,
            ordinal=0,
            catalog=catalog,
        )


def test_malformed_m_spec_is_rejected_after_all_available_rehashes(
    catalog: validator.FrozenCellCatalog,
) -> None:
    envelope = _envelope(catalog, validator.DESIGN_M, 0)
    optimizer = envelope["record"]["outcome"]["optimizer"]
    spec = optimizer["masked_spec"]
    spec["condition"] = "sham-S0" if spec["condition"] == "main-A0" else "main-A0"
    optimizer["masked_spec_sha256"] = validator.sha256_record(spec)

    with pytest.raises(validator.CausalShardValidationError):
        validator.validate_shard_bytes(
            _rehash(envelope),
            design_id=validator.DESIGN_M,
            ordinal=0,
            catalog=catalog,
        )


def test_all_stages_passed_is_derived_not_trusted(
    catalog: validator.FrozenCellCatalog,
) -> None:
    envelope = _envelope(catalog, validator.DESIGN_S, 0)
    envelope["record"]["outcome"]["all_stages_passed"] = True

    with pytest.raises(validator.CausalShardValidationError):
        validator.validate_shard_bytes(
            _rehash(envelope),
            design_id=validator.DESIGN_S,
            ordinal=0,
            catalog=catalog,
        )


def test_execution_closure_must_match_campaign_closure(
    catalog: validator.FrozenCellCatalog,
) -> None:
    shard_closure = _closure("shard")
    expected_closure = _closure("campaign")
    envelope = _envelope(
        catalog,
        validator.DESIGN_L,
        0,
        closure=shard_closure,
    )

    with pytest.raises(validator.CausalShardValidationError):
        validator.validate_shard_bytes(
            validator.canonical_json_bytes(envelope) + b"\n",
            design_id=validator.DESIGN_L,
            ordinal=0,
            expected_execution_source_closure=expected_closure,
            catalog=catalog,
        )


def test_bytes_api_rejects_noncanonical_or_missing_lf(
    catalog: validator.FrozenCellCatalog,
) -> None:
    envelope = _envelope(catalog, validator.DESIGN_S, 0)
    canonical = validator.canonical_json_bytes(envelope)
    with pytest.raises(validator.CausalShardValidationError):
        validator.validate_shard_bytes(
            canonical,
            design_id=validator.DESIGN_S,
            ordinal=0,
            catalog=catalog,
        )
    with pytest.raises(validator.CausalShardValidationError):
        validator.validate_shard_bytes(
            canonical + b"\r\n",
            design_id=validator.DESIGN_S,
            ordinal=0,
            catalog=catalog,
        )


def test_validator_imports_only_python_standard_library() -> None:
    source_path = Path(validator.__file__)
    tree = ast.parse(source_path.read_text(encoding="utf-8"))
    imports: set[str] = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            imports.update(alias.name.split(".", 1)[0] for alias in node.names)
        elif isinstance(node, ast.ImportFrom) and node.module is not None:
            imports.add(node.module.split(".", 1)[0])
    assert imports <= {
        "__future__",
        "collections",
        "dataclasses",
        "hashlib",
        "json",
        "pathlib",
        "stat",
        "types",
        "typing",
    }


def _schedule_fixture(
    profile: dict[str, Any],
    *,
    width: int,
    height: int,
    terminals: list[int],
    edges: list[list[int]],
    epochs: list[int],
) -> dict[str, Any]:
    workload = {
        "demands": [
            {
                "payload_words": 1,
                "source_pe": 0,
                "terminal_pes": terminals,
                "value_id": 0,
            }
        ],
        "kind": "workload",
        "label": "standalone-validator-adversarial-fixture",
        "mesh": {"height": height, "width": width},
        "provenance": {"fixture": True},
        "schema": "waferqeq.wse-multicast-workload",
        "version": 1,
    }
    tree = {
        "edges": edges,
        "root_pe": 0,
        "terminal_pes": terminals,
        "value_id": 0,
    }
    batches = [
        {
            "epoch": epoch,
            "receiver_pe": receiver,
            "receive_resource": "recv0",
            "sender_pe": sender,
            "send_resource": "send0",
            "slot": 0,
            "value_ids": [0],
        }
        for (sender, receiver), epoch in zip(edges, epochs, strict=True)
    ]
    return {
        "abstract_profile_sha256": validator.sha256_record(profile),
        "algorithm": "standalone-validator-adversarial-fixture-v1",
        "batches": batches,
        "kind": "schedule",
        "provenance": {"fixture": True},
        "schema": "waferqeq.wse-multicast-schedule",
        "trees": [tree],
        "version": 1,
        "workload": workload,
        "workload_sha256": validator.sha256_record(workload),
    }


def _legacy_neighborhood(cell: dict[str, Any]) -> dict[str, Any]:
    context = cell["legacy_main_context"]
    max_values = context["max_values_per_move"]
    phases = ["incumbent-repack", "one-value-reroute"]
    if max_values == 2:
        phases.append("two-value-reroute")
    record = {
        "candidate_order": validator.CANDIDATE_NEIGHBORHOOD_ORDER,
        "max_values_per_move": max_values,
        "phase_order": phases,
        "schema": validator.CANDIDATE_NEIGHBORHOOD_SCHEMA,
        "selection_rule": validator.CANDIDATE_SELECTION_RULE,
        "tree_candidate_family_order": list(validator.TREE_CANDIDATE_FAMILIES),
        "version": 1,
    }
    assert validator.sha256_record(record) == context[
        "legacy_candidate_neighborhood_sha256"
    ]
    return record


def _minimal_legacy_result(
    cell: dict[str, Any],
    schedule: dict[str, Any],
    *,
    solver_result_sha256: str,
    bridge_from_frozen_initial: bool,
) -> dict[str, Any]:
    context = cell["legacy_main_context"]
    neighborhood = _legacy_neighborhood(cell)
    final_objective = validator._objective_from_schedule(schedule)
    initial_objective = copy.deepcopy(final_objective)
    disposition = "duplicate-state"
    steps: list[dict[str, Any]] = []
    if bridge_from_frozen_initial:
        initial_objective["occupied_epochs"] += 1
        disposition = "accepted"
    schedule_digest = validator.sha256_record(schedule)
    trial = {
        "attempt_index": 0,
        "candidate_identity": {
            "families": [] if not bridge_from_frozen_initial else ["fixture-family"],
            "value_ids": [] if not bridge_from_frozen_initial else [0],
        },
        "candidate_trees": schedule["trees"],
        "disposition": disposition,
        "family": "incumbent" if not bridge_from_frozen_initial else "fixture-family",
        "iteration": 0 if not bridge_from_frozen_initial else 1,
        "objective": final_objective,
        "phase": (
            "incumbent-repack"
            if not bridge_from_frozen_initial
            else "one-value-reroute"
        ),
        "schedule_sha256": schedule_digest,
        "secondary_family": None,
        "secondary_value_id": None,
        "solver_invoked": True,
        "solver_result_sha256": solver_result_sha256,
        "solver_status": "optimal",
        "trees_sha256": validator._fixed_tree_sha256(
            schedule["workload"], schedule["trees"]
        ),
        "value_id": None if not bridge_from_frozen_initial else 0,
    }
    if bridge_from_frozen_initial:
        steps.append(
            {
                "accepted_attempt_index": 0,
                "after_objective": final_objective,
                "after_schedule_sha256": schedule_digest,
                "before_objective": initial_objective,
                "before_schedule_sha256": context["initial_schedule_sha256"],
                "iteration": 1,
            }
        )
    return {
        "candidate_neighborhood": neighborhood,
        "candidate_neighborhood_sha256": validator.sha256_record(neighborhood),
        "candidate_solve_count": 1,
        "claim_boundary": {
            "all_pair_local_optimality": False,
            "all_tree_local_optimality": False,
            "deterministic_fixed_portfolio_only": True,
            "global_joint_optimality": False,
            "one_value_portfolio_is_exact_prefix": True,
            "two_value_cartesian_neighborhood": (
                context["max_values_per_move"] == 2
            ),
        },
        "descent_steps": steps,
        "development_scope_sha256": context["development_scope_sha256"],
        "evidence_eligible": False,
        "final_objective": final_objective,
        "final_schedule_sha256": schedule_digest,
        "hard_caps": {
            "candidate_solve_cap": context["max_candidate_solves"],
            "fixed_tree_exhaustive": dict(validator.FIXED_TREE_LIMITS),
            "max_values_per_move": context["max_values_per_move"],
            "strict_descent_step_cap": context["max_descent_steps"],
        },
        "initial_objective": initial_objective,
        "initial_schedule_sha256": context["initial_schedule_sha256"],
        "scope": validator.A2_DEVELOPMENT_SCOPE,
        "stop_reason": "candidate-portfolio-local-optimum",
        "trials": [trial],
    }


@pytest.fixture(scope="module")
def frozen_l_initial_schedule(
    catalog: validator.FrozenCellCatalog,
) -> tuple[dict[str, Any], dict[str, Any], Any, Any]:
    # Production reconstruction is used only to obtain an authentic frozen
    # schedule fixture. The validator itself remains stdlib-only and imports no
    # runner, solver, or optimizer module.
    from tools import run_experiment017_primary_sham_causal_followups as runner

    cell = catalog.expected_cell(validator.DESIGN_L, 0)
    registered = {
        item["member_id"]: item
        for item in runner.primary.base.CONTRACT.REGISTRY["members"]
    }[cell["member_id"]]
    profile, solved, _objective = runner.primary.base._solve_initial(
        registered,
        payload_words=cell["payload_words"],
        capacity_factor=cell["capacity_factor"],
    )
    assert solved.status == "optimal" and solved.schedule is not None
    schedule = runner.schedule_record(solved.schedule)
    assert validator.sha256_record(schedule) == cell["legacy_main_context"][
        "initial_schedule_sha256"
    ]
    validator._validate_schedule_record(
        schedule,
        expected_sha256=validator.sha256_record(schedule),
        expected_profile=validator._abstract_profile_record_from_cell(cell),
        context="authentic frozen L fixture",
    )
    return cell, schedule, profile, solved.schedule


def test_self_rehashed_capped_s_result_cannot_substitute_profile(
    catalog: validator.FrozenCellCatalog,
) -> None:
    cell = catalog.expected_cell(validator.DESIGN_S, 0)
    envelope = _envelope(catalog, validator.DESIGN_S, 0)
    forged_profile = validator._abstract_profile_record_from_cell(cell)
    forged_profile["profile_id"] += "-forged"
    result = {
        "capped_reason": "synthetic cap",
        "claim_boundary": copy.deepcopy(validator._FIXED_CLAIM_BOUNDARY),
        "expanded_layer_state_count": 0,
        "explored_layer_state_count": 0,
        "frontier_state_counts": [],
        "full_fixed_tree_a2_objective_oracle": True,
        "generated_epoch_action_combination_count": 0,
        "inputs": {
            "abstract_profile_sha256": validator.sha256_record(forged_profile),
            "trees_sha256": cell["sham_fixed_tree_sha256"],
            "workload_sha256": cell["workload_sha256"],
        },
        "objective": (
            "min-epochs-then-total-batches-then-maximum-directed-link-batches-"
            "then-exact-semantic-state-bytes-v1"
        ),
        "optimal_batch_count": None,
        "optimal_epoch_count": None,
        "optimal_maximum_directed_link_batches": None,
        "proof_method": (
            "complete-layered-fixed-tree-event-and-directed-link-vector-"
            "dynamic-programming-v2"
        ),
        "schedule_sha256": None,
        "scope": (
            "complete-fixed-tree-event-state-enumeration-under-abstract-profile-v1"
        ),
        "status": "capped",
        "witness_selection": (
            "minimum-total-batches-then-minimum-maximum-directed-link-batches-"
            "then-exact-a2-semantic-state-bytes-v2"
        ),
    }
    outcome = envelope["record"]["outcome"]
    outcome.update(
        {
            "all_stages_passed": False,
            "cap_status": {
                "capped": True,
                "capped_reason": "synthetic cap",
                "solver_status": "capped",
            },
            "failures": [_failure(validator.S_STAGE_ORDER[3])],
            "fixed_tree_result": result,
            "fixed_tree_result_sha256": validator.sha256_record(result),
            "objective": None,
            "objective_sha256": None,
            "schedule": None,
            "schedule_sha256": None,
            "stage_statuses": {
                validator.S_STAGE_ORDER[0]: "passed",
                validator.S_STAGE_ORDER[1]: "passed",
                validator.S_STAGE_ORDER[2]: "passed",
                validator.S_STAGE_ORDER[3]: "failed",
                validator.S_STAGE_ORDER[4]: "not-attempted",
            },
            "status": "censored",
        }
    )

    with pytest.raises(validator.CausalShardValidationError):
        validator.validate_shard_bytes(
            _rehash(envelope),
            design_id=validator.DESIGN_S,
            ordinal=0,
            catalog=catalog,
        )


def test_self_rehashed_l_result_cannot_substitute_workload_or_profile(
    catalog: validator.FrozenCellCatalog,
) -> None:
    cell = catalog.expected_cell(validator.DESIGN_L, 0)
    forged_profile = validator._abstract_profile_record_from_cell(cell)
    forged_profile["profile_id"] += "-foreign"
    schedule = _schedule_fixture(
        forged_profile,
        width=2,
        height=1,
        terminals=[0, 1],
        edges=[[0, 1]],
        epochs=[0],
    )
    result = _minimal_legacy_result(
        cell,
        schedule,
        solver_result_sha256="a" * 64,
        bridge_from_frozen_initial=True,
    )
    envelope = _envelope(catalog, validator.DESIGN_L, 0)
    stages = {
        validator.OPTIMIZER_STAGE_ORDER[0]: "passed",
        validator.OPTIMIZER_STAGE_ORDER[1]: "passed",
        validator.OPTIMIZER_STAGE_ORDER[2]: "passed",
        validator.OPTIMIZER_STAGE_ORDER[3]: "failed",
        validator.OPTIMIZER_STAGE_ORDER[4]: "failed",
        validator.OPTIMIZER_STAGE_ORDER[5]: "not-attempted",
    }
    envelope["record"]["outcome"] = {
        "all_stages_passed": False,
        "certificate": None,
        "certificate_record_sha256": None,
        "device_structural_lowering": None,
        "failures": [
            _failure(validator.OPTIMIZER_STAGE_ORDER[3]),
            _failure(validator.OPTIMIZER_STAGE_ORDER[4]),
        ],
        "final_schedule": schedule,
        "final_schedule_sha256": validator.sha256_record(schedule),
        "optimizer": {
            "budget_censored": False,
            "candidate_attempt_count": 1,
            "candidate_solve_count": 1,
            "result": result,
            "result_sha256": validator.sha256_record(result),
            "stop_reason": "candidate-portfolio-local-optimum",
            "trial_disposition_counts": {"accepted": 1},
            "trial_solver_status_counts": {"optimal": 1},
        },
        "stage_statuses": stages,
        "status": "failed",
    }

    with pytest.raises(validator.CausalShardValidationError):
        validator.validate_shard_bytes(
            _rehash(envelope),
            design_id=validator.DESIGN_L,
            ordinal=0,
            catalog=catalog,
        )


@pytest.mark.parametrize(
    ("width", "height", "terminals", "edges", "epochs"),
    [
        (2, 1, [0, 1], [[0, 2], [2, 1]], [0, 1]),
        (3, 1, [0, 2], [[0, 2]], [0]),
        (3, 1, [0, 2], [[0, 1], [1, 2]], [0, 0]),
        (2, 2, [0, 1, 2], [[0, 1], [0, 2]], [0, 0]),
    ],
    ids=[
        "out-of-mesh-transit",
        "non-neighbor-link",
        "same-epoch-forwarding",
        "sender-resource-capacity-collision",
    ],
)
def test_schedule_semantic_counterexamples_are_rejected(
    catalog: validator.FrozenCellCatalog,
    width: int,
    height: int,
    terminals: list[int],
    edges: list[list[int]],
    epochs: list[int],
) -> None:
    profile = validator._abstract_profile_record_from_cell(
        catalog.expected_cell(validator.DESIGN_S, 0)
    )
    schedule = _schedule_fixture(
        profile,
        width=width,
        height=height,
        terminals=terminals,
        edges=edges,
        epochs=epochs,
    )
    with pytest.raises(validator.CausalShardValidationError):
        validator._validate_schedule_record(
            schedule,
            expected_sha256=validator.sha256_record(schedule),
            expected_profile=profile,
            context="semantic counterexample",
        )


def test_empty_provenance_device_lowering_is_rejected(
    frozen_l_initial_schedule: tuple[dict[str, Any], dict[str, Any], Any, Any],
) -> None:
    _cell, schedule, _profile, _schedule_ir = frozen_l_initial_schedule
    operation_ids: list[str] = []
    device = {
        "active_operation_ids": operation_ids,
        "active_set_policy_id": "all-active-v1",
        "active_set_sha256": validator._operation_set_sha256(
            "all-active-v1", operation_ids
        ),
        "backend_algorithm": "structural-uniform-route-fixture-v1",
        "descriptor_layout_version": "opaque-32-byte-fixture-v0",
        "device_profile_sha256": "0" * 64,
        "envelope_operation_ids": operation_ids,
        "envelope_policy_id": "exact-operation-ledger-v1",
        "envelope_sha256": validator._operation_set_sha256(
            "exact-operation-ledger-v1", operation_ids
        ),
        "image_contract_sha256": "1" * 64,
        "kind": "device-schedule",
        "logical_schedule_sha256": validator.sha256_record(schedule),
        "operations": [],
        "provenance_digests": [],
        "schema": "waferqeq.wse-device-schedule",
        "storage_allocations": [],
        "terminal_slots": [],
        "version": 2,
        "workload_sha256": schedule["workload_sha256"],
    }
    lowering = {
        "device_schedule": device,
        "device_schedule_sha256": validator.sha256_record(device),
        "support_nonclaims": copy.deepcopy(
            validator.DEVELOPMENT_SYNTHETIC_DEVICE_NONCLAIMS
        ),
        "support_scope": validator.DEVELOPMENT_SYNTHETIC_DEVICE_SCOPE,
        "verification_report": None,
    }
    with pytest.raises(validator.CausalShardValidationError):
        validator._validate_device_structural_lowering(
            lowering,
            logical_schedule=schedule,
            expected_provenance={"execution-source-closure": "2" * 64},
            context="forged empty device lowering",
        )


def test_legacy_solver_digest_is_explicitly_custody_only(
    frozen_l_initial_schedule: tuple[dict[str, Any], dict[str, Any], Any, Any],
) -> None:
    cell, schedule, _profile, _schedule_ir = frozen_l_initial_schedule
    opaque_digest = "f" * 64
    result = _minimal_legacy_result(
        cell,
        schedule,
        solver_result_sha256=opaque_digest,
        bridge_from_frozen_initial=False,
    )

    validated, dispositions, statuses = validator._validate_legacy_result(
        result,
        design_id=validator.DESIGN_L,
        cell=cell,
        final_schedule=schedule,
        expected_sha256=validator.sha256_record(result),
    )

    assert validated["trials"][0]["solver_result_sha256"] == opaque_digest
    assert dispositions == {"duplicate-state": 1}
    assert statuses == {"optimal": 1}


def test_masked_candidate_identity_order_is_exact() -> None:
    assert validator._masked_expected_identities("II", move_arm="A1") == [
        {
            "family_id": validator.MASKED_ROLE0_FAMILY_ID,
            "from_state": "II",
            "phase": "one-value-reroute",
            "secondary_family_id": None,
            "to_state": "X0I1",
        },
        {
            "family_id": validator.MASKED_ROLE1_FAMILY_ID,
            "from_state": "II",
            "phase": "one-value-reroute",
            "secondary_family_id": None,
            "to_state": "I0A1",
        },
    ]
    assert validator._masked_expected_identities("II", move_arm="A2")[-1] == {
        "family_id": validator.MASKED_ROLE0_FAMILY_ID,
        "from_state": "II",
        "phase": "two-value-reroute",
        "secondary_family_id": validator.MASKED_ROLE1_FAMILY_ID,
        "to_state": "X0A1",
    }
    assert validator._masked_expected_identities("X0I1", move_arm="A2") == [
        {
            "family_id": validator.MASKED_ROLE1_FAMILY_ID,
            "from_state": "X0I1",
            "phase": "one-value-reroute",
            "secondary_family_id": None,
            "to_state": "X0A1",
        }
    ]