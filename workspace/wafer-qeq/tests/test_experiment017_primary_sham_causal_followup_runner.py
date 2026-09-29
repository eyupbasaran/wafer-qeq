"""Outcome-free tests for the bounded Experiment 017 causal runner."""

from __future__ import annotations

import ast
import copy
import json
import os
from pathlib import Path
from types import SimpleNamespace
from typing import Any

import pytest

from tools import (
    certify_experiment017_masked_neighborhood_v1 as masked_certifier,
)
from tools import experiment017_masked_contract_v1 as masked_contract
from tools import (
    run_experiment017_primary_sham_causal_followups as runner,
)


ROOT = Path(__file__).resolve().parents[1]
RUNNER_PATH = ROOT / "tools" / "run_experiment017_primary_sham_causal_followups.py"


@pytest.fixture(scope="module")
def context() -> dict[str, Any]:
    return runner.load_causal_context()


def _failed_outcome(message: str) -> dict[str, Any]:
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
            "fixed-tree-context-reconstruction": "passed",
            "fixed-tree-exhaustive-solve": "failed",
            "fixed-tree-optimality-and-verification": "not-attempted",
            "structural-prediction-check": "not-attempted",
        },
        "status": "failed",
    }


def _closure() -> dict[str, Any]:
    environment = {
        "environment_sha256": "1" * 64,
        "schema": "test-environment",
    }
    return {
        "closure_sha256": "2" * 64,
        "closure_sha256_scope": "test-only",
        "file_count": 0,
        "files": [],
        "runtime_environment": environment,
    }


def _masked_readiness() -> dict[str, Any]:
    return {
        "receipt_file_sha256": "3" * 64,
        "record": {
            "adapter": {"cell_count": runner.CELL_COUNTS[runner.DESIGN_M]},
            "execution_census": {
                "masked_cells_executed": 0,
                "optimizer_calls": 0,
                "solver_calls": 0,
            },
            "gate_identity": {"sha256": "4" * 64},
            "source_binding": {"source_binding_sha256": "5" * 64},
        },
        "record_sha256": "6" * 64,
        "status": "masked-execution-preflight-ready-outcomes-unobserved",
    }


def _synthetic_masked_cell() -> dict[str, Any]:
    return {
        "arm_id": "A2",
        "capacity_factor": 2,
        "cell_sha256": "7" * 64,
        "confirmatory_core_member": True,
        "masked_condition": "main-A0",
        "masked_context_sha256": "8" * 64,
        "member_id": "synthetic-member",
        "ordinal": 0,
        "parameters": {"synthetic": 1},
        "payload_words": 32,
        "production_resolution_stratum": "synthetic-resolution",
        "registry_ordinal": 0,
    }


def _synthetic_spec_record(
    cell: dict[str, Any],
    closure: dict[str, Any],
    gate_identity_sha256: str,
) -> dict[str, Any]:
    role0_tree = {
        "edges": [[1, 0]],
        "root_pe": 1,
        "terminal_pes": [0, 1],
        "value_id": 0,
    }
    role1_tree = {
        "edges": [[2, 0]],
        "root_pe": 2,
        "terminal_pes": [0, 2],
        "value_id": 1,
    }
    return {
        "candidate_neighborhood": {
            "candidate_order": list(masked_contract.candidate_order(cell["arm_id"])),
            "candidate_policy": masked_contract.CANDIDATE_POLICY,
            "family_ids": {
                "role0": masked_contract.ROLE0_FAMILY_ID,
                "role1": masked_contract.ROLE1_FAMILY_ID,
            },
            "selection_rule": masked_contract.SELECTION_RULE,
            "state_order": list(masked_contract.STATE_ORDER),
        },
        "condition": cell["masked_condition"],
        "development_scope_sha256": "9" * 64,
        "execution_source_closure_sha256": closure["closure_sha256"],
        "fixed_tree_gate_limits": {
            "max_epoch_action_combinations": 1,
            "max_events": 1,
            "max_layer_states": 1,
            "max_slot_subsets_per_state": 1,
        },
        "gate_identity_sha256": gate_identity_sha256,
        "initial_abstract_profile_sha256": "a" * 64,
        "initial_fixed_tree_sha256": "b" * 64,
        "initial_schedule_sha256": "c" * 64,
        "masked_context_sha256": cell["masked_context_sha256"],
        "masked_plan_sha256": runner.MASKED_PLAN_SHA256,
        "max_candidate_solves": 320,
        "max_descent_steps": 8,
        "move_arm": cell["arm_id"],
        "plan_cell_sha256": cell["cell_sha256"],
        "protocol_file_sha256": runner.PROTOCOL_FILE_SHA256,
        "protocol_sha256": runner.PROTOCOL_SHA256,
        "role0_target_tree": role0_tree,
        "role0_target_tree_sha256": runner.sha256_record(role0_tree),
        "role1_target_tree": role1_tree,
        "role1_target_tree_sha256": runner.sha256_record(role1_tree),
        "schema": masked_contract.SPEC_SCHEMA,
        "version": masked_contract.SCHEMA_VERSION,
        "workload_sha256": "f" * 64,
    }


def _coherent_masked_outcome(
    cell: dict[str, Any],
    closure: dict[str, Any],
    *,
    stop_reason: str = masked_contract.STOP_REASONS[1],
) -> dict[str, Any]:
    if stop_reason not in {
        "candidate-solve-cap",
        masked_contract.STOP_REASONS[1],
    }:
        raise ValueError("synthetic resume fixture supports local or candidate cap")
    gate_identity = runner.exact_gate_identity_sha256()
    spec = _synthetic_spec_record(cell, closure, gate_identity)
    initial_trees = [
        {
            "edges": [[3, 0]],
            "root_pe": 3,
            "terminal_pes": [0, 3],
            "value_id": 0,
        },
        {
            "edges": [[4, 0]],
            "root_pe": 4,
            "terminal_pes": [0, 4],
            "value_id": 1,
        },
    ]
    workload = {
        "demands": [],
        "kind": "workload",
        "label": "synthetic-masked-resume",
        "mesh": {"height": 1, "width": 5},
        "provenance": {},
        "schema": "waferqeq.workload",
        "version": 1,
    }
    spec["workload_sha256"] = runner.sha256_record(workload)
    initial_schedule = {
        "abstract_profile_sha256": spec["initial_abstract_profile_sha256"],
        "algorithm": "synthetic-exact-fixed-tree",
        "batches": [],
        "kind": "schedule",
        "provenance": {},
        "schema": "waferqeq.schedule-ir",
        "trees": initial_trees,
        "version": 1,
        "workload": workload,
        "workload_sha256": spec["workload_sha256"],
    }
    spec["initial_schedule_sha256"] = runner.sha256_record(initial_schedule)
    spec["initial_fixed_tree_sha256"] = runner.sha256_record(
        {
            "schema": "waferqeq.fixed-multicast-trees",
            "trees": initial_trees,
            "version": 1,
            "workload_sha256": spec["workload_sha256"],
        }
    )
    spec["max_candidate_solves"] = 2
    spec["max_descent_steps"] = 1
    spec_sha256 = runner.sha256_record(spec)

    initial_state_bytes = b"synthetic-initial-state"
    initial_objective = {
        "canonical_state_hex": initial_state_bytes.hex(),
        "canonical_state_sha256": runner.sha256_bytes(initial_state_bytes),
        "launched_batches": 1,
        "maximum_directed_link_batches": 1,
        "occupied_epochs": 1,
        "payload_word_hops": 1,
        "schema": "waferqeq.a2-objective",
        "transit_resident_words": 1,
        "version": 1,
    }

    def fixed_tree_digest(trees: list[dict[str, Any]]) -> str:
        return runner.sha256_record(
            {
                "schema": "waferqeq.fixed-multicast-trees",
                "trees": trees,
                "version": 1,
                "workload_sha256": spec["workload_sha256"],
            }
        )

    def request_record(
        state_id: str,
        trees: list[dict[str, Any]],
    ) -> dict[str, Any]:
        return {
            "candidate_trees": trees,
            "fixed_tree_sha256": fixed_tree_digest(trees),
            "schema": masked_contract.GATE_REQUEST_SCHEMA,
            "spec_sha256": spec_sha256,
            "state_id": state_id,
            "version": masked_contract.SCHEMA_VERSION,
        }

    def outcome_record(
        request: dict[str, Any],
        *,
        status: str,
        schedule: dict[str, Any] | None,
        objective: dict[str, Any] | None,
    ) -> dict[str, Any]:
        request_sha256 = runner.sha256_record(request)
        schedule_sha256 = (
            runner.sha256_record(schedule) if schedule is not None else None
        )
        objective_sha256 = (
            runner.sha256_record(objective) if objective is not None else None
        )
        optimal = status == "optimal"
        solver_result = {
            "capped_reason": None,
            "claim_boundary": {"synthetic_only": True},
            "expanded_layer_state_count": 0,
            "explored_layer_state_count": 0,
            "frontier_state_counts": [0],
            "full_fixed_tree_a2_objective_oracle": True,
            "generated_epoch_action_combination_count": 0,
            "inputs": {
                "abstract_profile_sha256": spec["initial_abstract_profile_sha256"],
                "trees_sha256": request["fixed_tree_sha256"],
                "workload_sha256": spec["workload_sha256"],
            },
            "objective": objective,
            "optimal_batch_count": 1 if optimal else None,
            "optimal_epoch_count": 1 if optimal else None,
            "optimal_maximum_directed_link_batches": 1 if optimal else None,
            "proof_method": "synthetic-exact-record-shape",
            "schedule_sha256": schedule_sha256,
            "scope": "synthetic-outcome-free-test",
            "status": status,
            "witness_selection": {"synthetic": True},
        }
        solver_result_sha256 = runner.sha256_record(solver_result)
        gate_receipt = {
            "gate_identity_sha256": gate_identity,
            "objective_sha256": objective_sha256,
            "request_sha256": request_sha256,
            "schedule_sha256": schedule_sha256,
            "schema": masked_contract.GATE_RECEIPT_SCHEMA,
            "solver_result_sha256": solver_result_sha256,
            "spec_sha256": spec_sha256,
            "status": status,
            "version": masked_contract.SCHEMA_VERSION,
        }
        return {
            "gate_receipt_record": gate_receipt,
            "gate_receipt_sha256": runner.sha256_record(gate_receipt),
            "objective": objective,
            "objective_sha256": objective_sha256,
            "request_sha256": request_sha256,
            "schedule": schedule,
            "schedule_sha256": schedule_sha256,
            "schema": masked_contract.GATE_OUTCOME_SCHEMA,
            "solver_result_record": solver_result,
            "solver_result_sha256": solver_result_sha256,
            "status": status,
            "version": masked_contract.SCHEMA_VERSION,
        }

    trials: list[dict[str, Any]] = []
    events: list[dict[str, Any]] = []
    certified_sequence: list[dict[str, Any]] = []

    def append_trial(
        *,
        request: dict[str, Any],
        outcome: dict[str, Any],
        identity: dict[str, Any],
        disposition: str,
    ) -> None:
        index = len(trials)
        request_sha256 = runner.sha256_record(request)
        outcome_sha256 = runner.sha256_record(outcome)
        event = {
            "event_index": index,
            "outcome": outcome,
            "outcome_sha256": outcome_sha256,
            "request": request,
            "request_sha256": request_sha256,
            "schema": masked_contract.GATE_EVENT_SCHEMA,
            "solver_invoked": True,
            "version": masked_contract.SCHEMA_VERSION,
        }
        event_sha256 = runner.sha256_record(event)
        events.append(event)
        trials.append(
            {
                "attempt_index": index,
                "disposition": disposition,
                "gate_event_index": index,
                "gate_event_sha256": event_sha256,
                "gate_outcome": outcome,
                "gate_outcome_sha256": outcome_sha256,
                "gate_request": request,
                "gate_request_sha256": request_sha256,
                "identity": identity,
                "iteration": 0,
                "solver_invoked": True,
            }
        )
        certified_sequence.append(
            {
                "attempt_index": index,
                "gate_event_sha256": event_sha256,
                "identity": identity,
                "request_sha256": request_sha256,
            }
        )

    incumbent_request = request_record("II", initial_trees)
    incumbent_outcome = outcome_record(
        incumbent_request,
        status="optimal",
        schedule=initial_schedule,
        objective=initial_objective,
    )
    append_trial(
        request=incumbent_request,
        outcome=incumbent_outcome,
        identity={
            "family_id": "incumbent",
            "from_state": "II",
            "phase": "incumbent-repack",
            "secondary_family_id": None,
            "to_state": "II",
        },
        disposition="duplicate-state",
    )

    role0_request = request_record(
        "X0I1",
        [spec["role0_target_tree"], initial_trees[1]],
    )
    role0_outcome = outcome_record(
        role0_request,
        status="infeasible",
        schedule=None,
        objective=None,
    )
    append_trial(
        request=role0_request,
        outcome=role0_outcome,
        identity={
            "family_id": masked_contract.ROLE0_FAMILY_ID,
            "from_state": "II",
            "phase": "one-value-reroute",
            "secondary_family_id": None,
            "to_state": "X0I1",
        },
        disposition="solver-infeasible",
    )

    cap_request = None
    cap_request_sha256 = None
    if stop_reason == "candidate-solve-cap":
        cap_request = request_record(
            "I0A1",
            [initial_trees[0], spec["role1_target_tree"]],
        )
        cap_request_sha256 = runner.sha256_record(cap_request)
    audit = {
        "candidate_solve_count": 2,
        "cap_request": cap_request,
        "cap_request_sha256": cap_request_sha256,
        "events": events,
        "max_candidate_solves": spec["max_candidate_solves"],
        "schema": "waferqeq.experiment017-exact-masked-gate-audit",
        "spec_sha256": spec_sha256,
        "version": masked_contract.SCHEMA_VERSION,
    }
    audit_sha256 = runner.sha256_record(audit)
    result = {
        "candidate_solve_count": 2,
        "claim_boundary": {
            "candidate_policy": masked_contract.CANDIDATE_POLICY,
            "evidence_eligible": False,
            "global_optimality_claimed": False,
            "legacy_candidate_generation_used": False,
            "route_synthesis_used": False,
        },
        "descent_steps": [],
        "final_objective": initial_objective,
        "final_schedule_sha256": spec["initial_schedule_sha256"],
        "final_state": "II",
        "gate_audit": audit,
        "gate_audit_sha256": audit_sha256,
        "initial_objective": initial_objective,
        "initial_schedule_sha256": spec["initial_schedule_sha256"],
        "schema": masked_contract.RESULT_SCHEMA,
        "spec": spec,
        "spec_sha256": spec_sha256,
        "stop_reason": stop_reason,
        "trials": trials,
        "version": masked_contract.SCHEMA_VERSION,
    }
    result_sha256 = runner.sha256_record(result)
    certified_sequence_sha256 = runner.sha256_record(
        {
            "schema": masked_certifier.SEQUENCE_SCHEMA,
            "spec_sha256": spec_sha256,
            "trials": certified_sequence,
            "version": masked_contract.SCHEMA_VERSION,
        }
    )
    certificate = {
        "candidate_solve_count": 2,
        "certified_sequence_sha256": certified_sequence_sha256,
        "checks": {
            "candidate_sequence_replayed": True,
            "exact_gate_outcomes_replayed": True,
            "gate_cache_cap_and_call_audit_replayed": True,
            "strict_selection_and_termination_replayed": True,
        },
        "claim_boundary": {
            "evidence_eligible": False,
            "fabric_or_wse3_execution_certified": False,
            "global_optimality_certified": False,
            "masked_four_state_execution_only": True,
        },
        "descent_step_count": 0,
        "execution_source_closure_sha256": closure["closure_sha256"],
        "final_state": "II",
        "gate_audit_sha256": audit_sha256,
        "gate_identity_sha256": gate_identity,
        "result_sha256": result_sha256,
        "schema": masked_certifier.CERTIFICATE_SCHEMA,
        "spec_sha256": spec_sha256,
        "stop_reason": stop_reason,
        "trial_count": 2,
        "version": masked_certifier.SCHEMA_VERSION,
    }
    censored = stop_reason in runner.MASKED_CENSOR_REASONS
    stages = {stage: "passed" for stage in runner.M_STAGE_ORDER}
    disposition_counts = {"duplicate-state": 1, "solver-infeasible": 1}
    solver_status_counts = {"infeasible": 1, "optimal": 1}
    return {
        "all_stages_passed": True,
        "certificate": certificate,
        "certificate_record_sha256": runner.sha256_record(certificate),
        "device_structural_lowering": {
            "device_schedule": {"synthetic_device": True},
            "device_schedule_sha256": runner.sha256_record({"synthetic_device": True}),
            "support_nonclaims": ["synthetic-only"],
            "support_scope": (
                runner.primary.synthetic_device.DEVELOPMENT_SYNTHETIC_DEVICE_SCOPE
            ),
            "verification_report": {"synthetic_verification": True},
        },
        "failures": [],
        "final_schedule": initial_schedule,
        "final_schedule_sha256": spec["initial_schedule_sha256"],
        "optimizer": {
            "budget_censored": censored,
            "candidate_attempt_count": 2,
            "candidate_solve_count": 2,
            "censor_reason": stop_reason if censored else None,
            "descent_step_count": 0,
            "final_state": "II",
            "gate_audit_sha256": audit_sha256,
            "gate_identity_sha256": gate_identity,
            "masked_spec": spec,
            "masked_spec_sha256": spec_sha256,
            "result": result,
            "result_sha256": result_sha256,
            "stop_reason": stop_reason,
            "trial_disposition_counts": disposition_counts,
            "trial_solver_status_counts": solver_status_counts,
        },
        "stage_statuses": stages,
        "status": "censored" if censored else "completed",
    }


def _install_masked_body_fakes(
    monkeypatch: pytest.MonkeyPatch,
    cell: dict[str, Any],
    closure: dict[str, Any],
    *,
    stop_reason: str = masked_contract.STOP_REASONS[1],
    solver_status: str = "infeasible",
    adapter_error: Exception | None = None,
    context_drift: bool = False,
    solver_error: Exception | None = None,
    certificate_drift: bool = False,
) -> list[str]:
    calls: list[str] = []
    gate_identity = "0" * 64
    spec_record = _synthetic_spec_record(cell, closure, gate_identity)
    spec = SimpleNamespace(**spec_record)
    registered = {
        "confirmatory_core_member": cell["confirmatory_core_member"],
        "member_id": cell["member_id"],
        "parameters": cell["parameters"],
    }
    member = {
        "confirmatory_core_member": cell["confirmatory_core_member"],
        "expected_resolution_class": cell["production_resolution_stratum"],
        "member_id": cell["member_id"],
        "parameters": cell["parameters"],
        "registry_ordinal": cell["registry_ordinal"],
    }
    payload = {
        "payload_words": cell["payload_words"],
        "workload_sha256": spec.workload_sha256,
    }
    resolution = {
        "capacity_factor": cell["capacity_factor"],
        "initial_fixed_ii": {
            "abstract_profile_sha256": spec.initial_abstract_profile_sha256,
            "development_scope_sha256": spec.development_scope_sha256,
            "fixed_tree_sha256": spec.initial_fixed_tree_sha256,
            "initial_schedule_sha256": spec.initial_schedule_sha256,
        },
    }
    arm = {"arm_id": cell["arm_id"]}
    trees = {
        "A0": spec.role0_target_tree,
        "A1": spec.role1_target_tree,
        "I0": {"tree": "I0"},
        "I1": {"tree": "I1"},
        "S0": spec.role0_target_tree,
    }
    workload = SimpleNamespace(mesh="synthetic-mesh")
    initial_schedule = SimpleNamespace(
        trees=(trees["I0"], trees["I1"]),
        workload=workload,
    )
    profile = SimpleNamespace(name="synthetic-profile")
    final_schedule = SimpleNamespace(workload=workload)
    disposition = (
        f"solver-{solver_status}" if solver_status != "optimal" else "not-improving"
    )
    result = SimpleNamespace(
        candidate_solve_count=1,
        descent_steps=(),
        final_schedule=final_schedule,
        final_state="II",
        gate_audit_sha256="1" * 64,
        stop_reason=stop_reason,
        trials=(
            SimpleNamespace(
                disposition=disposition,
                outcome=SimpleNamespace(status=solver_status),
            ),
        ),
    )
    result_record = {"synthetic": True, "stop_reason": stop_reason}
    result_digest = runner.sha256_record(result_record)
    certificate_record = {
        "synthetic": True,
        "stop_reason": stop_reason,
    }
    certificate_digest = runner.sha256_record(certificate_record)
    certificate = SimpleNamespace(
        execution_source_closure_sha256=closure["closure_sha256"],
        gate_identity_sha256=gate_identity,
        result_sha256=("f" * 64 if certificate_drift else result_digest),
        spec_sha256=runner.sha256_record(spec_record),
    )

    monkeypatch.setattr(
        runner.primary.base,
        "CONTRACT",
        SimpleNamespace(REGISTRY={"members": [registered]}),
    )
    monkeypatch.setattr(
        runner.primary,
        "_selected_context",
        lambda _manifest, _cell: (member, payload, resolution, arm),
    )

    def fake_adapter(**_kwargs: object) -> object:
        calls.append("adapter")
        if adapter_error is not None:
            raise adapter_error
        return spec

    monkeypatch.setattr(runner, "adapt_frozen_masked_cell", fake_adapter)
    monkeypatch.setattr(
        runner,
        "_verify_runtime_masked_spec_against_preflight",
        lambda **_kwargs: calls.append("preflight-template"),
    )
    monkeypatch.setattr(runner, "exact_gate_identity_sha256", lambda: gate_identity)
    monkeypatch.setattr(runner, "masked_spec_record", lambda _spec: spec_record)
    monkeypatch.setattr(
        runner,
        "masked_spec_sha256",
        lambda _spec: runner.sha256_record(spec_record),
    )
    monkeypatch.setattr(runner, "_member_tree_records", lambda _member: trees)
    monkeypatch.setattr(runner, "masked_tree_record", lambda tree: tree)
    monkeypatch.setattr(
        runner.primary.base,
        "_solve_initial",
        lambda *_args, **_kwargs: (
            profile,
            SimpleNamespace(schedule=initial_schedule, status="optimal"),
            None,
        ),
    )
    monkeypatch.setattr(
        runner.primary.base,
        "_development_scope",
        lambda *_args: SimpleNamespace(scope_sha256=spec.development_scope_sha256),
    )
    monkeypatch.setattr(
        runner,
        "abstract_profile_sha256",
        lambda _profile: (
            "f" * 64 if context_drift else spec.initial_abstract_profile_sha256
        ),
    )
    monkeypatch.setattr(
        runner,
        "fixed_tree_sha256",
        lambda *_args: spec.initial_fixed_tree_sha256,
    )
    monkeypatch.setattr(
        runner,
        "schedule_sha256",
        lambda schedule: (
            spec.initial_schedule_sha256 if schedule is initial_schedule else "2" * 64
        ),
    )
    monkeypatch.setattr(
        runner,
        "workload_sha256",
        lambda _workload: spec.workload_sha256,
    )
    monkeypatch.setattr(
        runner,
        "Experiment017ExactMaskedGate",
        lambda **_kwargs: SimpleNamespace(name="synthetic-gate"),
    )

    def fake_optimizer(*_args: object, **_kwargs: object) -> object:
        calls.append("masked-producer")
        if solver_error is not None:
            raise solver_error
        return result

    monkeypatch.setattr(runner, "optimize_experiment017_masked", fake_optimizer)
    monkeypatch.setattr(runner, "masked_result_record", lambda _result: result_record)
    monkeypatch.setattr(runner, "masked_result_sha256", lambda _result: result_digest)
    monkeypatch.setattr(
        runner,
        "schedule_record",
        lambda _schedule: {"synthetic_schedule": True},
    )

    def fake_certifier(*_args: object, **_kwargs: object) -> object:
        calls.append("independent-certifier")
        return certificate

    monkeypatch.setattr(
        runner,
        "certify_experiment017_masked_result",
        fake_certifier,
    )
    monkeypatch.setattr(
        runner,
        "masked_certificate_record",
        lambda _certificate: certificate_record,
    )
    monkeypatch.setattr(
        runner,
        "masked_certificate_sha256",
        lambda _certificate: certificate_digest,
    )
    scope = runner.primary.synthetic_device.DEVELOPMENT_SYNTHETIC_DEVICE_SCOPE
    support = SimpleNamespace(
        device_profile=SimpleNamespace(name="synthetic-device-profile"),
        evidence_eligible=False,
        image_contract=SimpleNamespace(name="synthetic-image-contract"),
        lowering_plan=SimpleNamespace(name="synthetic-lowering-plan"),
        nonclaims=("synthetic-only",),
        scope=scope,
    )
    monkeypatch.setattr(
        runner.primary.synthetic_device,
        "build_development_synthetic_device_support",
        lambda _mesh: support,
    )
    monkeypatch.setattr(
        runner.primary,
        "lower_schedule_structure",
        lambda *_args, **_kwargs: SimpleNamespace(name="synthetic-device"),
    )
    monkeypatch.setattr(
        runner.primary,
        "device_schedule_record",
        lambda _device: {"synthetic_device": True},
    )
    monkeypatch.setattr(
        runner.primary,
        "device_schedule_sha256",
        lambda _device: "3" * 64,
    )
    report = SimpleNamespace(
        compiler_receipt_verified=False,
        image_binding_verified=False,
        scope=scope,
        simulator_launch_eligible=False,
    )
    monkeypatch.setattr(
        runner.primary,
        "verify_device_schedule",
        lambda *_args, **_kwargs: report,
    )
    monkeypatch.setattr(
        runner.primary,
        "_plain",
        lambda value: {"scope": value.scope},
    )
    return calls


def test_exact_protocol_and_four_execution_mode_bindings(
    context: dict[str, Any],
) -> None:
    envelope = context["protocol_envelope"]
    assert envelope["protocol_sha256"] == runner.PROTOCOL_SHA256
    assert runner.sha256_record(envelope["protocol"]) == runner.PROTOCOL_SHA256
    assert runner.sha256_bytes(runner.PROTOCOL_PATH.read_bytes()) == (
        runner.PROTOCOL_FILE_SHA256
    )
    plans = {
        design_id: runner._mode_plan(context, design_id)
        for design_id in runner.DESIGN_ORDER
    }
    assert {
        design_id: plan["cell_count"] for design_id, plan in plans.items()
    } == runner.CELL_COUNTS
    assert {
        design_id: plan["plan_sha256"] for design_id, plan in plans.items()
    } == runner.PLAN_SHA256
    assert [cell["ordinal"] for cell in plans[runner.DESIGN_S]["cells"]] == (
        list(range(1120))
    )
    assert [cell["ordinal"] for cell in plans[runner.DESIGN_M]["cells"]] == (
        list(range(1120))
    )
    assert [cell["ordinal"] for cell in plans[runner.DESIGN_L]["cells"]] == (
        list(range(560))
    )
    assert [
        cell["ordinal"] for cell in plans[runner.DESIGN_L_NEW_SHAM]["cells"]
    ] == list(range(560))


def test_dry_plan_exposes_masked_readiness_without_calling_any_executor(
    context: dict[str, Any],
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    def forbidden(*_args: object, **_kwargs: object) -> object:
        raise AssertionError("dry plan attempted outcome execution")

    monkeypatch.setattr(runner, "_execute_design_cell", forbidden)
    readiness = _masked_readiness()
    summary = runner.dry_plan_summary(context, _closure(), readiness)
    assert summary["status"] == "causal-followup-dry-plan-verified"
    modes = {item["design_id"]: item for item in summary["execution_modes"]}
    assert modes[runner.DESIGN_S]["execution_status"] == "implemented"
    assert modes[runner.DESIGN_L]["execution_status"] == "implemented"
    assert (
        modes[runner.DESIGN_L_NEW_SHAM]["execution_status"]
        == "implemented-new-execution-only"
    )
    assert modes[runner.DESIGN_M]["execution_status"] == (
        "implemented-source-bound-outcome-blind-preflight-required"
    )
    assert summary["masked_execution_readiness"] == {
        "execution_census": readiness["record"]["execution_census"],
        "gate_identity_sha256": readiness["record"]["gate_identity"]["sha256"],
        "outcomes_observed": False,
        "receipt_file_sha256": readiness["receipt_file_sha256"],
        "record_sha256": readiness["record_sha256"],
        "source_binding_sha256": readiness["record"]["source_binding"][
            "source_binding_sha256"
        ],
        "status": readiness["status"],
        "validated_spec_template_count": runner.CELL_COUNTS[runner.DESIGN_M],
    }
    assert summary["claim_boundary"]["evidence_eligible"] is False
    assert (
        summary["claim_boundary"]["scientific_wall_time_or_throughput_eligible"]
        is False
    )


def test_selector_has_no_unbounded_or_full_plan_path() -> None:
    assert runner._select_ordinals(
        ordinal=5,
        start_ordinal=None,
        end_ordinal=None,
        cell_count=560,
    ) == (5,)
    assert runner._select_ordinals(
        ordinal=None,
        start_ordinal=8,
        end_ordinal=23,
        cell_count=560,
    ) == tuple(range(8, 24))
    with pytest.raises(
        runner.CausalFollowupRunnerError,
        match="1-16",
    ):
        runner._select_ordinals(
            ordinal=None,
            start_ordinal=0,
            end_ordinal=16,
            cell_count=560,
        )
    with pytest.raises(
        runner.CausalFollowupRunnerError,
        match="requires --ordinal",
    ):
        runner._select_ordinals(
            ordinal=None,
            start_ordinal=None,
            end_ordinal=None,
            cell_count=560,
        )
    parsed = runner._argument_parser().parse_args(
        [
            "run",
            "--design-id",
            runner.DESIGN_S,
            "--output-dir",
            "unused",
        ]
    )
    assert parsed.ordinal is None
    assert parsed.start_ordinal is None
    assert parsed.end_ordinal is None


def test_masked_missing_receipt_fails_before_output_or_execution(
    context: dict[str, Any],
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    calls = 0

    def forbidden(*_args: object, **_kwargs: object) -> object:
        nonlocal calls
        calls += 1
        raise AssertionError("M executor was called")

    monkeypatch.setattr(runner, "_execute_design_cell", forbidden)
    monkeypatch.setattr(
        runner,
        "MASKED_PREFLIGHT_RECEIPT_PATH",
        tmp_path / "absent-preflight.json",
    )
    output = tmp_path / "must-not-exist"
    with pytest.raises(runner.CausalFollowupRunnerError):
        runner.run_ordinals(
            context,
            runner.DESIGN_M,
            (0,),
            output_dir=output,
        )
    assert calls == 0
    assert not output.exists()


def test_masked_tampered_receipt_fails_before_output_or_execution(
    context: dict[str, Any],
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    calls = 0

    def forbidden(*_args: object, **_kwargs: object) -> object:
        nonlocal calls
        calls += 1
        raise AssertionError("M executor was called")

    tampered = tmp_path / "tampered-preflight.json"
    tampered.write_bytes(b'{"record":{}}\n')
    monkeypatch.setattr(runner, "_execute_design_cell", forbidden)
    monkeypatch.setattr(runner, "MASKED_PREFLIGHT_RECEIPT_PATH", tampered)
    output = tmp_path / "must-not-exist"
    with pytest.raises(
        runner.CausalFollowupRunnerError,
        match="masked execution preflight envelope fields differ",
    ):
        runner.run_ordinals(
            context,
            runner.DESIGN_M,
            (0,),
            output_dir=output,
        )
    assert calls == 0
    assert not output.exists()


def test_masked_source_drift_fails_before_output_or_execution(
    context: dict[str, Any],
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    calls = 0

    def forbidden(*_args: object, **_kwargs: object) -> object:
        nonlocal calls
        calls += 1
        raise AssertionError("M executor was called")

    def source_drift(*_args: object, **_kwargs: object) -> object:
        raise runner.CausalFollowupRunnerError(
            "runtime source snapshot differs from masked preflight binding"
        )

    monkeypatch.setattr(runner, "verify_masked_execution_preflight", _masked_readiness)
    monkeypatch.setattr(runner, "snapshot_execution_sources", source_drift)
    monkeypatch.setattr(runner, "_execute_design_cell", forbidden)
    output = tmp_path / "must-not-exist"
    with pytest.raises(
        runner.CausalFollowupRunnerError,
        match="source snapshot differs",
    ):
        runner.run_ordinals(
            context,
            runner.DESIGN_M,
            (0,),
            output_dir=output,
        )
    assert calls == 0
    assert not output.exists()


@pytest.mark.parametrize(
    "drift_field",
    ["ordinal", "plan_cell_sha256", "spec_template_sha256"],
)
def test_masked_runtime_spec_rejects_per_ordinal_template_drift(
    drift_field: str,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    ordinal = 7
    cell = _synthetic_masked_cell()
    cell["ordinal"] = ordinal
    spec_record = _synthetic_spec_record(
        cell,
        _closure(),
        runner.exact_gate_identity_sha256(),
    )
    normalized = dict(spec_record)
    normalized.pop("execution_source_closure_sha256")
    selected = {
        "ordinal": ordinal,
        "plan_cell_sha256": spec_record["plan_cell_sha256"],
        "spec_template_sha256": runner.sha256_record(normalized),
    }
    templates = [
        {
            "ordinal": index,
            "plan_cell_sha256": "0" * 64,
            "spec_template_sha256": "0" * 64,
        }
        for index in range(ordinal + 1)
    ]
    templates[ordinal] = selected
    envelope = {
        "record": {
            "adapter": {"ordered_spec_template_hashes": templates},
        }
    }
    monkeypatch.setattr(runner, "masked_spec_record", lambda _spec: spec_record)
    monkeypatch.setattr(
        runner,
        "_load_masked_preflight_receipt",
        lambda: (b"synthetic-outcome-blind-receipt", envelope),
    )
    runner._verify_runtime_masked_spec_against_preflight(
        spec=object(),
        ordinal=ordinal,
    )

    selected[drift_field] = ordinal - 1 if drift_field == "ordinal" else "f" * 64
    with pytest.raises(
        runner.CausalFollowupRunnerError,
        match="runtime masked spec differs from its outcome-blind template",
    ):
        runner._verify_runtime_masked_spec_against_preflight(
            spec=object(),
            ordinal=ordinal,
        )


def test_masked_dispatch_targets_only_masked_executor(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    manifest = {"synthetic_manifest": True}
    cell = _synthetic_masked_cell()
    closure = _closure()
    sentinel = {"status": "synthetic-dispatch"}
    observed: list[tuple[object, object, object]] = []

    def fake_masked(
        passed_manifest: object,
        passed_cell: object,
        passed_closure: object,
    ) -> dict[str, str]:
        observed.append((passed_manifest, passed_cell, passed_closure))
        return sentinel

    monkeypatch.setattr(runner, "_execute_masked_cell", fake_masked)
    assert (
        runner._execute_design_cell(
            {"manifest_envelope": {"manifest": manifest}},
            runner.DESIGN_M,
            cell,
            closure,
        )
        is sentinel
    )
    assert observed == [(manifest, cell, closure)]


@pytest.mark.parametrize(
    ("failure_mode", "message"),
    [
        ("adapter", "registration/spec/preflight"),
        ("initial-context", "initial-context"),
        ("certificate", "independent-certificate"),
    ],
)
def test_masked_body_binding_drift_is_campaign_fatal(
    failure_mode: str,
    message: str,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    cell = _synthetic_masked_cell()
    closure = _closure()
    _install_masked_body_fakes(
        monkeypatch,
        cell,
        closure,
        adapter_error=(
            ValueError("synthetic adapter drift") if failure_mode == "adapter" else None
        ),
        context_drift=failure_mode == "initial-context",
        certificate_drift=failure_mode == "certificate",
    )
    with pytest.raises(
        runner.CausalFollowupRunnerError,
        match=f"campaign-fatal masked {message}",
    ):
        runner._execute_masked_cell_body({}, cell, closure)


def test_masked_body_retains_only_fixed_tree_milp_failure(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    cell = _synthetic_masked_cell()
    closure = _closure()
    calls = _install_masked_body_fakes(
        monkeypatch,
        cell,
        closure,
        solver_error=runner.primary.FixedTreeMilpError(
            "synthetic fixed-tree solver failure"
        ),
    )
    outcome = runner._execute_masked_cell_body({}, cell, closure)
    assert outcome["status"] == "failed"
    assert outcome["all_stages_passed"] is False
    assert outcome["optimizer"]["result"] is None
    assert outcome["stage_statuses"] == {
        runner.M_STAGE_ORDER[0]: "passed",
        runner.M_STAGE_ORDER[1]: "passed",
        runner.M_STAGE_ORDER[2]: "failed",
        runner.M_STAGE_ORDER[3]: "not-attempted",
        runner.M_STAGE_ORDER[4]: "not-attempted",
        runner.M_STAGE_ORDER[5]: "not-attempted",
    }
    assert outcome["failures"] == [
        {
            "exception_message": "synthetic fixed-tree solver failure",
            "exception_type": ("waferqeq_compiler.exact_fixed_tree.FixedTreeMilpError"),
            "phase": runner.M_STAGE_ORDER[2],
        }
    ]
    assert calls[-1] == "masked-producer"
    assert "independent-certifier" not in calls


@pytest.mark.parametrize(
    "unexpected",
    [
        RuntimeError("unexpected masked producer runtime failure"),
        TypeError("unexpected masked producer type failure"),
    ],
)
def test_masked_body_unexpected_producer_exception_is_campaign_fatal(
    unexpected: Exception,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    cell = _synthetic_masked_cell()
    closure = _closure()
    _install_masked_body_fakes(
        monkeypatch,
        cell,
        closure,
        solver_error=unexpected,
    )
    with pytest.raises(
        runner.CausalFollowupRunnerError,
        match="campaign-fatal masked",
    ):
        runner._execute_masked_cell_body({}, cell, closure)


@pytest.mark.parametrize(
    ("stop_reason", "solver_status", "expected_status"),
    [
        ("candidate-solve-cap", "optimal", "censored"),
        ("descent-step-cap", "optimal", "censored"),
        ("fixed-tree-solver-cap", "capped", "censored"),
        (masked_contract.STOP_REASONS[1], "infeasible", "completed"),
    ],
)
def test_masked_body_completed_and_censored_policy_is_exact(
    stop_reason: str,
    solver_status: str,
    expected_status: str,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    cell = _synthetic_masked_cell()
    closure = _closure()
    calls = _install_masked_body_fakes(
        monkeypatch,
        cell,
        closure,
        stop_reason=stop_reason,
        solver_status=solver_status,
    )
    outcome = runner._execute_masked_cell_body({}, cell, closure)
    assert outcome["status"] == expected_status
    assert outcome["all_stages_passed"] is True
    assert set(outcome["stage_statuses"].values()) == {"passed"}
    assert outcome["failures"] == []
    assert outcome["optimizer"]["stop_reason"] == stop_reason
    assert outcome["optimizer"]["budget_censored"] is (expected_status == "censored")
    assert outcome["optimizer"]["censor_reason"] == (
        stop_reason if expected_status == "censored" else None
    )
    assert outcome["optimizer"]["trial_solver_status_counts"] == {solver_status: 1}
    if solver_status == "infeasible":
        assert outcome["optimizer"]["trial_disposition_counts"] == {
            "solver-infeasible": 1
        }
    assert calls.index("masked-producer") < calls.index("independent-certifier")


def test_new_sham_counterpart_never_reuses_prior_sentinel_shards(
    context: dict[str, Any],
) -> None:
    comparator = runner._mode_plan(context, runner.DESIGN_L)
    current = runner._mode_plan(context, runner.DESIGN_L_NEW_SHAM)
    flagged = [
        cell["ordinal"]
        for cell in comparator["cells"]
        if cell["prior_retained_sham_enabled_sentinel_shard"]
    ]
    assert flagged == [0, 1, 78, 79, 146, 147, 204, 205]
    for cell in comparator["cells"]:
        matched = current["cells"][cell["ordinal"]]
        assert (
            cell["matched_sham_enabled_plan_cell_sha256"]
            == (matched["plan_cell_sha256"])
        )
    assert (
        runner.PAIR_CUSTODY[
            "prior_campaign_a_shards_eligible_as_future_same_source_pairs"
        ]
        is False
    )
    assert (
        runner.PAIR_CUSTODY["prior_campaign_a_shards_read_or_reused_by_this_runner"]
        is False
    )
    assert (
        runner.PAIR_CUSTODY[
            "matched_counterpart_must_be_newly_executed_under_this_exact_closure"
        ]
        is True
    )


def test_strict_json_rejects_duplicate_float_noncanonical_and_deep() -> None:
    with pytest.raises(
        runner.CausalFollowupRunnerError,
        match="duplicate JSON object key",
    ):
        runner._parse_canonical(b'{"a":1,"a":2}\n', trailing_lf=True)
    with pytest.raises(
        runner.CausalFollowupRunnerError,
        match="floating-point",
    ):
        runner._parse_canonical(b'{"a":1.0}\n', trailing_lf=True)
    with pytest.raises(
        runner.CausalFollowupRunnerError,
        match="exact canonical JSON",
    ):
        runner._parse_canonical(b'{ "a":1}\n', trailing_lf=True)
    deep = b'{"a":' * 98 + b"0" + b"}" * 98 + b"\n"
    with pytest.raises(
        runner.CausalFollowupRunnerError,
        match="depth budget",
    ):
        runner._parse_canonical(deep, trailing_lf=True)


def test_no_clobber_resume_requires_fresh_exact_replay(
    context: dict[str, Any],
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    closure = _closure()
    message = "retained synthetic failure"
    call_count = 0

    def fake_snapshot(
        _masked_preflight: object = None,
    ) -> tuple[dict[str, Any], dict[Path, bytes]]:
        return closure, {}

    def unchanged(
        _snapshot: object,
        _environment: object,
    ) -> None:
        return None

    def fake_execute(
        _context: object,
        _design_id: object,
        _cell: object,
        _execution_closure: object,
    ) -> dict[str, Any]:
        nonlocal call_count
        call_count += 1
        return _failed_outcome(message)

    monkeypatch.setattr(runner, "verify_masked_execution_preflight", _masked_readiness)
    monkeypatch.setattr(runner, "snapshot_execution_sources", fake_snapshot)
    monkeypatch.setattr(
        runner,
        "_assert_execution_context_unchanged",
        unchanged,
    )
    monkeypatch.setattr(runner, "_execute_design_cell", fake_execute)
    first = runner.run_ordinals(
        context,
        runner.DESIGN_S,
        (0,),
        output_dir=tmp_path,
    )
    second = runner.run_ordinals(
        context,
        runner.DESIGN_S,
        (0,),
        output_dir=tmp_path,
    )
    assert call_count == 2
    assert first[0]["publication"] == "written"
    assert second[0]["publication"] == "resumed"
    path = Path(second[0]["path"])
    envelope = json.loads(path.read_text(encoding="ascii"))
    assert envelope["record_sha256"] == runner.sha256_record(envelope["record"])
    assert envelope["record"]["pair_custody"] == runner.PAIR_CUSTODY

    message = "different freshly replayed failure"
    with pytest.raises(
        runner.CausalFollowupRunnerError,
        match="freshly replayed outcome",
    ):
        runner.run_ordinals(
            context,
            runner.DESIGN_S,
            (0,),
            output_dir=tmp_path,
        )
    assert call_count == 3


def _masked_resume_bytes(
    cell: dict[str, Any],
    closure: dict[str, Any],
    outcome: dict[str, Any],
) -> bytes:
    envelope = runner._shard_envelope(
        design_id=runner.DESIGN_M,
        plan_sha256=runner.MASKED_PLAN_SHA256,
        cell=cell,
        execution_closure=closure,
        outcome=outcome,
    )
    return runner.canonical_json_bytes(envelope) + b"\n"


def _install_synthetic_masked_preflight(
    monkeypatch: pytest.MonkeyPatch,
    *,
    ordinal: int,
    spec_record: dict[str, Any],
) -> list[dict[str, Any]]:
    normalized = dict(spec_record)
    normalized.pop("execution_source_closure_sha256")
    templates = [
        {
            "ordinal": index,
            "plan_cell_sha256": "0" * 64,
            "spec_template_sha256": "0" * 64,
        }
        for index in range(ordinal + 1)
    ]
    templates[ordinal] = {
        "ordinal": ordinal,
        "plan_cell_sha256": normalized["plan_cell_sha256"],
        "spec_template_sha256": runner.sha256_record(normalized),
    }
    envelope = {
        "record": {
            "adapter": {"ordered_spec_template_hashes": templates},
        }
    }
    synthetic_spec = object()
    adapter_calls: list[dict[str, Any]] = []

    def fake_adapter(**kwargs: Any) -> object:
        adapter_calls.append(kwargs)
        return synthetic_spec

    monkeypatch.setattr(runner, "adapt_frozen_masked_cell", fake_adapter)
    monkeypatch.setattr(
        runner,
        "masked_spec_record",
        lambda _spec: spec_record,
    )
    monkeypatch.setattr(
        runner,
        "_load_masked_preflight_receipt",
        lambda: (b"synthetic-outcome-blind-receipt", envelope),
    )
    return adapter_calls


def test_masked_resume_freshly_reconstructs_exact_spec(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    cell = _synthetic_masked_cell()
    closure = _closure()
    outcome = _coherent_masked_outcome(cell, closure)
    adapter_calls = _install_synthetic_masked_preflight(
        monkeypatch,
        ordinal=cell["ordinal"],
        spec_record=outcome["optimizer"]["masked_spec"],
    )
    runner._validate_resume(
        _masked_resume_bytes(cell, closure, outcome),
        design_id=runner.DESIGN_M,
        plan_sha256=runner.MASKED_PLAN_SHA256,
        cell=cell,
        execution_closure=closure,
    )
    assert adapter_calls == [
        {
            "cell": dict(cell),
            "execution_source_closure_sha256": closure["closure_sha256"],
            "gate_identity_sha256": runner.exact_gate_identity_sha256(),
            "masked_plan_sha256": runner.MASKED_PLAN_SHA256,
            "protocol_file_sha256": runner.PROTOCOL_FILE_SHA256,
            "protocol_sha256": runner.PROTOCOL_SHA256,
        }
    ]


@pytest.mark.parametrize(
    ("stop_reason", "expected_status"),
    [
        (masked_contract.STOP_REASONS[1], "completed"),
        ("candidate-solve-cap", "censored"),
    ],
)
def test_masked_resume_accepts_only_coherent_completed_or_censored_outcome(
    stop_reason: str,
    expected_status: str,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    cell = _synthetic_masked_cell()
    closure = _closure()
    outcome = _coherent_masked_outcome(
        cell,
        closure,
        stop_reason=stop_reason,
    )
    _install_synthetic_masked_preflight(
        monkeypatch,
        ordinal=cell["ordinal"],
        spec_record=outcome["optimizer"]["masked_spec"],
    )
    raw = _masked_resume_bytes(cell, closure, outcome)
    validated = runner._validate_resume(
        raw,
        design_id=runner.DESIGN_M,
        plan_sha256=runner.MASKED_PLAN_SHA256,
        cell=cell,
        execution_closure=closure,
    )
    assert validated["record"]["outcome"]["status"] == expected_status


@pytest.mark.parametrize(
    "stop_reason",
    [masked_contract.STOP_REASONS[1], "candidate-solve-cap"],
)
def test_masked_completed_or_censored_resume_requires_terminal_stages(
    stop_reason: str,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    cell = _synthetic_masked_cell()
    closure = _closure()
    outcome = _coherent_masked_outcome(
        cell,
        closure,
        stop_reason=stop_reason,
    )
    _install_synthetic_masked_preflight(
        monkeypatch,
        ordinal=cell["ordinal"],
        spec_record=outcome["optimizer"]["masked_spec"],
    )
    outcome["all_stages_passed"] = False
    outcome["device_structural_lowering"] = None
    outcome["stage_statuses"][runner.M_STAGE_ORDER[4]] = "not-attempted"
    outcome["stage_statuses"][runner.M_STAGE_ORDER[5]] = "not-attempted"
    with pytest.raises(
        runner.CausalFollowupRunnerError,
        match="masked resume pipeline-stage coherence changed",
    ):
        runner._validate_resume(
            _masked_resume_bytes(cell, closure, outcome),
            design_id=runner.DESIGN_M,
            plan_sha256=runner.MASKED_PLAN_SHA256,
            cell=cell,
            execution_closure=closure,
        )


@pytest.mark.parametrize("illegal_successor", ["passed", "failed"])
def test_masked_failed_resume_requires_all_successors_not_attempted(
    illegal_successor: str,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    cell = _synthetic_masked_cell()
    closure = _closure()
    outcome = _coherent_masked_outcome(cell, closure)
    _install_synthetic_masked_preflight(
        monkeypatch,
        ordinal=cell["ordinal"],
        spec_record=outcome["optimizer"]["masked_spec"],
    )
    failed_stage = runner.M_STAGE_ORDER[4]
    outcome["all_stages_passed"] = False
    outcome["device_structural_lowering"] = None
    outcome["failures"] = [
        {
            "exception_message": "sanctioned synthetic lowering failure",
            "exception_type": "builtins.RuntimeError",
            "phase": failed_stage,
        }
    ]
    outcome["stage_statuses"][failed_stage] = "failed"
    outcome["stage_statuses"][runner.M_STAGE_ORDER[5]] = "not-attempted"
    outcome["status"] = "failed"
    runner._validate_resume(
        _masked_resume_bytes(cell, closure, outcome),
        design_id=runner.DESIGN_M,
        plan_sha256=runner.MASKED_PLAN_SHA256,
        cell=cell,
        execution_closure=closure,
    )

    outcome["stage_statuses"][runner.M_STAGE_ORDER[5]] = illegal_successor
    with pytest.raises(
        runner.CausalFollowupRunnerError,
        match="masked resume",
    ):
        runner._validate_resume(
            _masked_resume_bytes(cell, closure, outcome),
            design_id=runner.DESIGN_M,
            plan_sha256=runner.MASKED_PLAN_SHA256,
            cell=cell,
            execution_closure=closure,
        )


def test_masked_resume_rejects_inner_mutations_after_outer_rehash(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    cell = _synthetic_masked_cell()
    closure = _closure()
    outcome = _coherent_masked_outcome(cell, closure)
    _install_synthetic_masked_preflight(
        monkeypatch,
        ordinal=cell["ordinal"],
        spec_record=outcome["optimizer"]["masked_spec"],
    )
    baseline = json.loads(_masked_resume_bytes(cell, closure, outcome))

    def unknown_outcome_field(envelope: dict[str, Any]) -> None:
        envelope["record"]["outcome"]["unexpected"] = True

    def spec_binding_drift(envelope: dict[str, Any]) -> None:
        envelope["record"]["outcome"]["optimizer"]["masked_spec"]["condition"] = (
            "sham-S0"
        )

    def trial_event_drift(envelope: dict[str, Any]) -> None:
        envelope["record"]["outcome"]["optimizer"]["result"]["trials"][0][
            "gate_event_index"
        ] = 1

    def certificate_binding_drift(envelope: dict[str, Any]) -> None:
        certificate = envelope["record"]["outcome"]["certificate"]
        certificate["execution_source_closure_sha256"] = "e" * 64
        envelope["record"]["outcome"]["certificate_record_sha256"] = (
            runner.sha256_record(certificate)
        )

    def final_schedule_drift(envelope: dict[str, Any]) -> None:
        envelope["record"]["outcome"]["final_schedule"]["unexpected"] = True

    def completed_status_drift(envelope: dict[str, Any]) -> None:
        envelope["record"]["outcome"]["status"] = "censored"

    mutations = [
        ("unknown-outcome-field", unknown_outcome_field),
        ("spec-binding", spec_binding_drift),
        ("trial-event-custody", trial_event_drift),
        ("certificate-binding", certificate_binding_drift),
        ("final-schedule", final_schedule_drift),
        ("status-policy", completed_status_drift),
    ]
    for label, mutate in mutations:
        envelope = copy.deepcopy(baseline)
        mutate(envelope)
        envelope["record_sha256"] = runner.sha256_record(envelope["record"])
        raw = runner.canonical_json_bytes(envelope) + b"\n"
        with pytest.raises(
            runner.CausalFollowupRunnerError,
            match="masked resume|runtime masked spec",
        ) as captured:
            runner._validate_resume(
                raw,
                design_id=runner.DESIGN_M,
                plan_sha256=runner.MASKED_PLAN_SHA256,
                cell=cell,
                execution_closure=closure,
            )
        assert label
        assert str(captured.value)


def test_source_runtime_closure_is_complete_and_detects_drift(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    for name, expected in runner.primary.REQUIRED_PROCESS_ENVIRONMENT.items():
        monkeypatch.setenv(name, expected)
    closure, snapshot = runner.snapshot_execution_sources()
    paths = {item["path"] for item in closure["files"]}
    assert {
        "tools/run_experiment017_primary_sham_causal_followups.py",
        "tools/run_experiment017_primary_sham_outcomes.py",
        "tools/certify_experiment017_masked_neighborhood_v1.py",
        "tools/experiment017_masked_contract_v1.py",
        "tools/experiment017_masked_exact_gate_v1.py",
        "tools/experiment017_masked_optimizer_v1.py",
        "tools/experiment017_masked_plan_adapter_v1.py",
        "tools/verify_experiment017_masked_execution_preflight_v1.py",
        "tests/test_experiment017_masked_certifier_v1.py",
        "tests/test_experiment017_masked_optimizer_v1.py",
        "tests/test_experiment017_masked_plan_adapter_v1.py",
        "tests/test_experiment017_primary_sham_causal_followup_runner.py",
        (
            "experiments/017_a2_critical_pair_development/"
            "primary_sham_masked_execution_preflight_v1.json"
        ),
        ("tools/verify_experiment017_primary_sham_causal_followup_protocol_v1.py"),
        (
            "experiments/017_a2_critical_pair_development/"
            "primary_sham_causal_followup_protocol_v1.json"
        ),
        (
            "experiments/017_a2_critical_pair_development/"
            "primary_sham_causal_followup_protocol_verification_v1.json"
        ),
    } <= paths
    environment = closure["runtime_environment"]
    assert environment["scipy_solver_api"] == "scipy.optimize.milp"
    assert environment["deterministic_solver_options"] == {
        "parallel": "off",
        "random_seed": 0,
        "threads": 1,
    }
    assert closure["closure_sha256"] == runner.sha256_record(
        {
            "files": closure["files"],
            "runtime_environment": environment,
        }
    )
    monkeypatch.setattr(
        runner.primary.platform,
        "machine",
        lambda: "forced-runtime-drift",
    )
    with pytest.raises(
        runner.CausalFollowupRunnerError,
        match="runtime environment changed",
    ):
        runner._assert_execution_context_unchanged(snapshot, environment)


def _imported_modules(path: Path) -> set[str]:
    tree = ast.parse(path.read_text(encoding="utf-8"), filename=str(path))
    result = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            result.update(alias.name for alias in node.names)
        elif isinstance(node, ast.ImportFrom):
            result.add(node.module or "")
    return result


def _call_name(node: ast.expr) -> str:
    if isinstance(node, ast.Name):
        return node.id
    if isinstance(node, ast.Attribute):
        prefix = _call_name(node.value)
        return f"{prefix}.{node.attr}" if prefix else node.attr
    return ""


def _function_node(path: Path, name: str) -> ast.FunctionDef:
    tree = ast.parse(path.read_text(encoding="utf-8"), filename=str(path))
    matches = [
        node
        for node in tree.body
        if isinstance(node, ast.FunctionDef) and node.name == name
    ]
    assert len(matches) == 1
    return matches[0]


def test_masked_executor_isolated_from_legacy_optimizer_and_certifier() -> None:
    wrapper = _function_node(RUNNER_PATH, "_execute_masked_cell")
    body = _function_node(RUNNER_PATH, "_execute_masked_cell_body")
    assert len(wrapper.body) == 2
    assert isinstance(wrapper.body[1], ast.With)
    with_node = wrapper.body[1]
    wrapper_calls = {
        _call_name(node.func)
        for node in ast.walk(with_node)
        if isinstance(node, ast.Call)
    }
    assert "primary._deterministic_scipy_milp" in wrapper_calls
    assert "_execute_masked_cell_body" in wrapper_calls

    body_calls = {
        _call_name(node.func) for node in ast.walk(body) if isinstance(node, ast.Call)
    }
    assert {
        "optimize_experiment017_masked",
        "certify_experiment017_masked_result",
    } <= body_calls
    assert {
        "primary.optimize_development_joint_tree_pack_epoch",
        "primary.certify_development_joint_result",
        "_execute_optimizer_cell",
        "_execute_optimizer_cell_body",
    }.isdisjoint(body_calls)


def test_runner_does_not_import_protocol_builder_or_offer_full_mode() -> None:
    imports = _imported_modules(RUNNER_PATH)
    assert not any(
        "build_experiment017_primary_sham_causal_followup" in item for item in imports
    )
    source = RUNNER_PATH.read_text(encoding="utf-8")
    assert "--benchmark" not in source
    assert "--full" not in source
    assert "primary.load_sealed_manifest()" not in source


def test_tests_never_opt_in_to_optimizer_or_call_run_mode() -> None:
    assert os.environ.get("WAFERQEQ_RUN_OPTIMIZER_CELL") != "1"
    source = Path(__file__).read_text(encoding="utf-8")
    forbidden_run_call = "main(" + '["run"'
    assert forbidden_run_call not in source
