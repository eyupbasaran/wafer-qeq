"""Outcome-free fake-gate tests for the Experiment 017 masked producer."""

from __future__ import annotations

from dataclasses import replace
import hashlib
import json

import pytest

from tools.experiment017_masked_contract_v1 import (
    Experiment017MaskedContractError,
    Experiment017MaskedResult,
    Experiment017MaskedSpec,
    GATE_RECEIPT_SCHEMA,
    MaskedFixedTreeGateLimits,
    MaskedGateAudit,
    MaskedGateCandidateSolveCap,
    MaskedGateEvent,
    MaskedGateOutcome,
    ROLE0_FAMILY_ID,
    ROLE1_FAMILY_ID,
    canonical_json_bytes,
    fixed_tree_sha256 as contract_fixed_tree_sha256,
    gate_event_sha256,
    gate_request_sha256,
    masked_result_record,
    masked_result_sha256,
    masked_spec_record,
    masked_spec_sha256,
    schedule_sha256,
    tree_sha256,
)
from tools.experiment017_masked_optimizer_v1 import (
    Experiment017MaskedOptimizerError,
    optimize_experiment017_masked,
)
from waferqeq_compiler.a2_objective import A2Objective, objective_sha256
from waferqeq_compiler.exact_fixed_tree import (
    fixed_tree_sha256 as upstream_fixed_tree_sha256,
)
from waferqeq_compiler.ir import (
    AbstractProfile,
    MeshSpec,
    MulticastTree,
    ScheduleIR,
    ValueDemand,
    WorkloadIR,
    abstract_profile_sha256,
    schedule_record,
    workload_sha256,
)


def _digest(label: str) -> str:
    return hashlib.sha256(label.encode("ascii")).hexdigest()


def _fixture() -> tuple[
    ScheduleIR,
    Experiment017MaskedSpec,
    dict[str, tuple[int, int, int, int, int]],
]:
    profile = AbstractProfile(
        profile_id="experiment017-masked-fake-gate",
        slots_per_epoch=1,
        max_batch_words=2,
        max_outgoing_batches_per_pe_slot=1,
        max_incoming_batches_per_pe_slot=1,
        max_resident_words_per_pe=4,
        resource_capacities=(
            ("receiver:recv0", 1),
            ("sender:send0", 1),
        ),
    )
    workload = WorkloadIR(
        mesh=MeshSpec(3, 3),
        demands=(
            ValueDemand(0, 6, (0, 6), 1),
            ValueDemand(1, 8, (0, 8), 1),
        ),
        label="experiment017-masked-fake-gate",
        provenance=(("cohort", "development"),),
    )
    i0 = MulticastTree(0, 6, (0, 6), ((3, 0), (6, 3)))
    i1 = MulticastTree(
        1,
        8,
        (0, 8),
        ((3, 0), (6, 3), (7, 6), (8, 7)),
    )
    x0 = MulticastTree(
        0,
        6,
        (0, 6),
        ((3, 0), (4, 3), (6, 7), (7, 4)),
    )
    a1 = MulticastTree(
        1,
        8,
        (0, 8),
        ((3, 0), (4, 3), (5, 4), (8, 5)),
    )
    initial = ScheduleIR(
        workload=workload,
        trees=(i0, i1),
        batches=(),
        abstract_profile_sha256=abstract_profile_sha256(profile),
        algorithm="experiment017-masked-fake-gate",
    )
    spec = Experiment017MaskedSpec(
        condition="main-A0",
        move_arm="A2",
        protocol_file_sha256=_digest("protocol-file"),
        protocol_sha256=_digest("protocol"),
        masked_plan_sha256=_digest("masked-plan"),
        plan_cell_sha256=_digest("plan-cell"),
        masked_context_sha256=_digest("masked-context"),
        execution_source_closure_sha256=_digest("source-closure"),
        gate_identity_sha256=_digest("fake-gate"),
        workload_sha256=workload_sha256(workload),
        initial_schedule_sha256=schedule_sha256(initial),
        initial_fixed_tree_sha256=upstream_fixed_tree_sha256(
            workload,
            initial.trees,
        ),
        initial_abstract_profile_sha256=abstract_profile_sha256(profile),
        development_scope_sha256=_digest("development-scope"),
        role0_target_tree=x0,
        role0_target_tree_sha256=tree_sha256(x0),
        role1_target_tree=a1,
        role1_target_tree_sha256=tree_sha256(a1),
        max_candidate_solves=8,
        max_descent_steps=8,
        fixed_tree_gate_limits=MaskedFixedTreeGateLimits(
            max_epoch_action_combinations=100,
            max_events=16,
            max_layer_states=100,
            max_slot_subsets_per_state=100,
        ),
    )
    metrics = {
        "II": (9, 20, 2, 40, 20),
        "X0I1": (9, 18, 2, 40, 20),
        "I0A1": (9, 19, 2, 40, 20),
        "X0A1": (9, 16, 2, 40, 20),
    }
    return initial, spec, metrics


def test_neutral_fixed_tree_digest_matches_upstream() -> None:
    initial, _spec, _metrics = _fixture()
    assert contract_fixed_tree_sha256(
        initial.workload,
        initial.trees,
    ) == upstream_fixed_tree_sha256(initial.workload, initial.trees)


class _FakeGate:
    def __init__(
        self,
        initial: ScheduleIR,
        spec: Experiment017MaskedSpec,
        metrics: dict[str, tuple[int, int, int, int, int]],
    ) -> None:
        self.initial = initial
        self.spec = spec
        self.metrics = metrics
        self.calls = []
        self._cache: dict[str, MaskedGateOutcome] = {}
        self._events: list[MaskedGateEvent] = []
        self._cap_request = None

    def _outcome(
        self,
        request,
        *,
        status: str,
        schedule: ScheduleIR | None,
        objective: A2Objective | None,
    ) -> MaskedGateOutcome:
        solver_record = {
            "capped_reason": ("outcome-free-fake-cap" if status == "capped" else None),
            "claim_boundary": {
                "abstract_profile_only": True,
                "fixed_workload_and_trees": True,
            },
            "expanded_layer_state_count": 0,
            "explored_layer_state_count": 1,
            "frontier_state_counts": [1],
            "full_fixed_tree_a2_objective_oracle": True,
            "generated_epoch_action_combination_count": 0,
            "inputs": {
                "abstract_profile_sha256": (self.initial.abstract_profile_sha256),
                "trees_sha256": request.fixed_tree_sha256,
                "workload_sha256": workload_sha256(self.initial.workload),
            },
            "objective": "outcome-free-fake-fixed-tree-a2",
            "optimal_batch_count": (
                objective.launched_batches if objective is not None else None
            ),
            "optimal_epoch_count": (
                objective.occupied_epochs if objective is not None else None
            ),
            "optimal_maximum_directed_link_batches": (
                objective.maximum_directed_link_batches
                if objective is not None
                else None
            ),
            "proof_method": "outcome-free-fake-gate",
            "schedule_sha256": (
                schedule_sha256(schedule) if schedule is not None else None
            ),
            "scope": "outcome-free-fake-gate",
            "status": status,
            "witness_selection": "outcome-free-fake-gate",
        }
        solver_record_bytes = canonical_json_bytes(solver_record)
        solver_digest = hashlib.sha256(solver_record_bytes).hexdigest()
        receipt_record = {
            "gate_identity_sha256": self.spec.gate_identity_sha256,
            "objective_sha256": (
                objective_sha256(objective) if objective is not None else None
            ),
            "request_sha256": gate_request_sha256(request),
            "schedule_sha256": (
                schedule_sha256(schedule) if schedule is not None else None
            ),
            "schema": GATE_RECEIPT_SCHEMA,
            "solver_result_sha256": solver_digest,
            "spec_sha256": request.spec_sha256,
            "status": status,
            "version": 1,
        }
        receipt_record_bytes = canonical_json_bytes(receipt_record)
        return MaskedGateOutcome(
            request_sha256=gate_request_sha256(request),
            status=status,
            solver_result_record_bytes=solver_record_bytes,
            solver_result_sha256=solver_digest,
            gate_receipt_record_bytes=receipt_record_bytes,
            gate_receipt_sha256=(hashlib.sha256(receipt_record_bytes).hexdigest()),
            schedule=schedule,
            objective=objective,
        )

    def _solve(self, request) -> MaskedGateOutcome:
        schedule = ScheduleIR(
            workload=self.initial.workload,
            trees=request.candidate_trees,
            batches=(),
            abstract_profile_sha256=(self.initial.abstract_profile_sha256),
            algorithm="experiment017-masked-fake-gate",
        )
        fields = self.metrics[request.state_id]
        objective = A2Objective(
            occupied_epochs=fields[0],
            launched_batches=fields[1],
            maximum_directed_link_batches=fields[2],
            payload_word_hops=fields[3],
            transit_resident_words=fields[4],
            canonical_state_bytes=(f"fake-state::{request.state_id}".encode("ascii")),
        )
        return self._outcome(
            request,
            status="optimal",
            schedule=schedule,
            objective=objective,
        )

    def evaluate(self, request):
        if self._cap_request is not None:
            raise AssertionError("fake gate called after bound cap request")
        self.calls.append(request)
        request_digest = gate_request_sha256(request)
        cached = self._cache.get(request_digest)
        solver_invoked = cached is None
        if cached is None:
            if len(self._cache) >= self.spec.max_candidate_solves:
                self._cap_request = request
                raise MaskedGateCandidateSolveCap(request_digest)
            cached = self._solve(request)
            self._cache[request_digest] = cached
        event = MaskedGateEvent(
            event_index=len(self._events),
            request=request,
            outcome=cached,
            solver_invoked=solver_invoked,
        )
        self._events.append(event)
        return event

    def snapshot(self) -> MaskedGateAudit:
        return MaskedGateAudit(
            spec_sha256=masked_spec_sha256(self.spec),
            max_candidate_solves=self.spec.max_candidate_solves,
            events=tuple(self._events),
            cap_request=self._cap_request,
            candidate_solve_count=len(self._cache),
        )


class _CappedFakeGate(_FakeGate):
    def __init__(
        self,
        initial: ScheduleIR,
        spec: Experiment017MaskedSpec,
        metrics: dict[str, tuple[int, int, int, int, int]],
        *,
        capped_state: str,
    ) -> None:
        super().__init__(initial, spec, metrics)
        self.capped_state = capped_state

    def _solve(self, request) -> MaskedGateOutcome:
        if request.state_id != self.capped_state:
            return super()._solve(request)
        return self._outcome(
            request,
            status="capped",
            schedule=None,
            objective=None,
        )


def test_a2_exact_order_joint_selection_and_immutable_audit() -> None:
    initial, spec, metrics = _fixture()
    gate = _FakeGate(initial, spec, metrics)
    result = optimize_experiment017_masked(
        initial,
        spec=spec,
        gate=gate,
    )

    assert isinstance(result, Experiment017MaskedResult)
    assert [request.state_id for request in gate.calls] == [
        "II",
        "X0I1",
        "I0A1",
        "X0A1",
    ]
    assert [trial.identity.to_state for trial in result.trials] == [
        "II",
        "X0I1",
        "I0A1",
        "X0A1",
    ]
    assert [trial.identity.family_id for trial in result.trials[1:]] == [
        ROLE0_FAMILY_ID,
        ROLE1_FAMILY_ID,
        ROLE0_FAMILY_ID,
    ]
    assert result.trials[3].identity.secondary_family_id == ROLE1_FAMILY_ID
    assert [trial.disposition for trial in result.trials] == [
        "duplicate-state",
        "dominated",
        "dominated",
        "accepted",
    ]
    assert result.final_state == "X0A1"
    assert result.stop_reason == "candidate-portfolio-local-optimum"
    assert result.candidate_solve_count == 4
    assert len(result.gate_events) == 4
    assert result.gate_audit_sha256
    assert all(
        trial.gate_event_sha256
        == gate_event_sha256(result.gate_events[trial.gate_event_index])
        for trial in result.trials
    )
    record = masked_result_record(result)
    first_outcome_record = record["trials"][0]["gate_outcome"]
    assert first_outcome_record["schedule"] == schedule_record(
        result.trials[0].outcome.schedule
    )
    assert first_outcome_record["solver_result_record"]
    assert first_outcome_record["gate_receipt_record"]
    assert record["claim_boundary"] == {
        "candidate_policy": ("exact-fixed-target-activation-no-legacy-no-reversion-v1"),
        "evidence_eligible": False,
        "global_optimality_claimed": False,
        "legacy_candidate_generation_used": False,
        "route_synthesis_used": False,
    }
    assert masked_result_sha256(result) == masked_result_sha256(result)


def test_a1_disables_direct_joint_then_activates_role1() -> None:
    initial, base_spec, metrics = _fixture()
    spec = replace(base_spec, move_arm="A1")
    gate = _FakeGate(initial, spec, metrics)
    result = optimize_experiment017_masked(
        initial,
        spec=spec,
        gate=gate,
    )

    assert [request.state_id for request in gate.calls] == [
        "II",
        "X0I1",
        "I0A1",
        "X0A1",
    ]
    assert [step.after_state for step in result.descent_steps] == [
        "X0I1",
        "X0A1",
    ]
    assert all(trial.identity.phase != "two-value-reroute" for trial in result.trials)
    assert result.final_state == "X0A1"


def test_candidate_solve_cap_retains_prefix_and_all_gate_events() -> None:
    initial, base_spec, metrics = _fixture()
    spec = replace(base_spec, max_candidate_solves=3)
    gate = _FakeGate(initial, spec, metrics)
    result = optimize_experiment017_masked(
        initial,
        spec=spec,
        gate=gate,
    )

    assert [request.state_id for request in gate.calls] == [
        "II",
        "X0I1",
        "I0A1",
        "X0A1",
    ]
    assert result.cap_request is not None
    assert result.cap_request.state_id == "X0A1"
    assert result.candidate_solve_count == 3
    assert result.stop_reason == "candidate-solve-cap"
    assert [trial.identity.to_state for trial in result.trials] == [
        "II",
        "X0I1",
        "I0A1",
    ]
    assert result.final_state == "II"
    assert result.descent_steps == ()
    assert [trial.disposition for trial in result.trials[1:]] == [
        "cap-incomplete-group",
        "cap-incomplete-group",
    ]
    assert len(result.gate_events) == 3


def test_fixed_tree_solver_cap_right_censors_group_without_descent() -> None:
    initial, spec, metrics = _fixture()
    gate = _CappedFakeGate(
        initial,
        spec,
        metrics,
        capped_state="I0A1",
    )
    result = optimize_experiment017_masked(
        initial,
        spec=spec,
        gate=gate,
    )

    assert [request.state_id for request in gate.calls] == [
        "II",
        "X0I1",
        "I0A1",
    ]
    assert result.stop_reason == "fixed-tree-solver-cap"
    assert result.cap_request is None
    assert result.candidate_solve_count == 3
    assert result.final_state == "II"
    assert result.final_schedule == result.initial_schedule
    assert result.final_objective == result.initial_objective
    assert result.descent_steps == ()
    assert [trial.disposition for trial in result.trials] == [
        "duplicate-state",
        "fixed-tree-solver-cap-incomplete-group",
        "solver-capped",
    ]
    assert len(result.gate_events) == len(result.trials) == 3


def test_full_outcome_records_rehash_and_bind_to_request() -> None:
    initial, spec, metrics = _fixture()
    result = optimize_experiment017_masked(
        initial,
        spec=spec,
        gate=_FakeGate(initial, spec, metrics),
    )
    event = result.gate_events[0]
    outcome = event.outcome
    with pytest.raises(
        Experiment017MaskedContractError,
        match="not exact canonical ASCII JSON",
    ):
        replace(
            outcome,
            solver_result_record_bytes=(outcome.solver_result_record_bytes + b" "),
        )

    duplicate_key_bytes = b'{"inputs":{},"inputs":{}}'
    with pytest.raises(
        Experiment017MaskedContractError,
        match="duplicate JSON key",
    ):
        replace(
            outcome,
            solver_result_record_bytes=duplicate_key_bytes,
            solver_result_sha256=(hashlib.sha256(duplicate_key_bytes).hexdigest()),
        )

    wrong_version_receipt = json.loads(
        outcome.gate_receipt_record_bytes.decode("ascii")
    )
    wrong_version_receipt["version"] = True
    wrong_version_bytes = canonical_json_bytes(wrong_version_receipt)
    with pytest.raises(
        Experiment017MaskedContractError,
        match="schema or version changed",
    ):
        replace(
            outcome,
            gate_receipt_record_bytes=wrong_version_bytes,
            gate_receipt_sha256=(hashlib.sha256(wrong_version_bytes).hexdigest()),
        )

    wrong_receipt = json.loads(outcome.gate_receipt_record_bytes.decode("ascii"))
    wrong_receipt["spec_sha256"] = _digest("wrong-spec")
    wrong_receipt_bytes = canonical_json_bytes(wrong_receipt)
    rebound_outcome = replace(
        outcome,
        gate_receipt_record_bytes=wrong_receipt_bytes,
        gate_receipt_sha256=(hashlib.sha256(wrong_receipt_bytes).hexdigest()),
    )
    with pytest.raises(
        Experiment017MaskedContractError,
        match="solver evidence or gate receipt differs",
    ):
        replace(event, outcome=rebound_outcome)


def test_cache_replay_is_an_event_but_not_a_new_solve() -> None:

    initial, base_spec, metrics = _fixture()
    metrics = {
        **metrics,
        "X0I1": (9, 15, 2, 40, 20),
        "I0A1": (9, 19, 2, 40, 20),
        "X0A1": (9, 16, 2, 40, 20),
    }
    spec = replace(base_spec, move_arm="A2")
    gate = _FakeGate(initial, spec, metrics)
    result = optimize_experiment017_masked(
        initial,
        spec=spec,
        gate=gate,
    )

    assert [request.state_id for request in gate.calls] == [
        "II",
        "X0I1",
        "I0A1",
        "X0A1",
        "X0A1",
    ]
    joint_trials = [
        trial for trial in result.trials if trial.identity.to_state == "X0A1"
    ]
    assert len(joint_trials) == 2
    assert joint_trials[0].solver_invoked is True
    assert joint_trials[1].solver_invoked is False
    assert joint_trials[0].gate_event_index != joint_trials[1].gate_event_index
    assert joint_trials[0].request == joint_trials[1].request
    assert joint_trials[0].outcome == joint_trials[1].outcome
    assert len(result.gate_events) == len(result.trials) == 5
    assert result.candidate_solve_count == 4


def test_main_and_sham_specs_keep_identical_generic_family_ids() -> None:
    _initial, main, _metrics = _fixture()
    sham = replace(
        main,
        condition="sham-S0",
        plan_cell_sha256=_digest("sham-cell"),
        masked_context_sha256=_digest("sham-context"),
    )
    main_record = masked_spec_record(main)
    sham_record = masked_spec_record(sham)
    assert (
        main_record["candidate_neighborhood"] == sham_record["candidate_neighborhood"]
    )
    assert main_record["condition"] == "main-A0"
    assert sham_record["condition"] == "sham-S0"


def test_contract_and_producer_fail_closed_on_context_or_gate_drift() -> None:
    initial, spec, metrics = _fixture()
    with pytest.raises(
        Experiment017MaskedContractError,
        match="target tree differs",
    ):
        replace(spec, role0_target_tree_sha256=_digest("wrong"))

    drifted = replace(
        initial,
        algorithm="experiment017-masked-drift",
    )
    with pytest.raises(
        Experiment017MaskedOptimizerError,
        match="initial schedule differs",
    ):
        optimize_experiment017_masked(
            drifted,
            spec=spec,
            gate=_FakeGate(drifted, spec, metrics),
        )

    class WrongRequestGate(_FakeGate):
        def evaluate(self, request):
            event = super().evaluate(request)
            wrong_request = replace(request, state_id="X0I1")
            wrong_request_sha256 = gate_request_sha256(wrong_request)
            wrong_receipt = json.loads(
                event.outcome.gate_receipt_record_bytes.decode("ascii")
            )
            wrong_receipt["request_sha256"] = wrong_request_sha256
            wrong_receipt_bytes = canonical_json_bytes(wrong_receipt)
            wrong_outcome = replace(
                event.outcome,
                request_sha256=wrong_request_sha256,
                gate_receipt_record_bytes=wrong_receipt_bytes,
                gate_receipt_sha256=hashlib.sha256(wrong_receipt_bytes).hexdigest(),
            )
            return replace(
                event,
                request=wrong_request,
                outcome=wrong_outcome,
            )

    with pytest.raises(
        Experiment017MaskedOptimizerError,
        match="event index or request differs",
    ):
        optimize_experiment017_masked(
            initial,
            spec=spec,
            gate=WrongRequestGate(initial, spec, metrics),
        )
