"""Synthetic-only tests for the independent Experiment 017 masked certifier.

These tests never import or invoke the causal runner and never execute a
frozen Protocol M cell.  The tiny 3x3 cases exercise the same neutral
contract, production gate, producer, and independent direct-solver replay.
"""

from __future__ import annotations

import ast
from dataclasses import replace
import hashlib
import itertools
import json
from pathlib import Path

import pytest

from tools.certify_experiment017_masked_neighborhood_v1 import (
    Experiment017MaskedCertificate,
    Experiment017MaskedCertificationError,
    certificate_record,
    certificate_sha256,
    certify_experiment017_masked_result,
)
from tools.experiment017_masked_contract_v1 import (
    Experiment017MaskedContractError,
    Experiment017MaskedResult,
    Experiment017MaskedSpec,
    MaskedFixedTreeGateLimits,
    MaskedGateAudit,
    MaskedGateEvent,
    canonical_json_bytes,
    fixed_tree_sha256,
    gate_audit_sha256,
    gate_event_sha256,
    gate_limits_record,
    masked_result_record,
    masked_spec_sha256,
    request_for_state,
    tree_sha256,
)
from tools.experiment017_masked_exact_gate_v1 import (
    Experiment017ExactMaskedGate,
    exact_gate_identity_sha256,
)
from tools.experiment017_masked_optimizer_v1 import (
    optimize_experiment017_masked,
)
from waferqeq_compiler.ir import (
    AbstractProfile,
    MeshSpec,
    MulticastTree,
    ScheduleIR,
    ValueDemand,
    WorkloadIR,
    abstract_profile_sha256,
    schedule_sha256,
    workload_sha256,
)
from waferqeq_compiler.lexicographic_fixed_tree import (
    FixedTreeExhaustiveOptions,
    solve_fixed_tree_lexicographic_exhaustive,
)


def _digest(label: str) -> str:
    return hashlib.sha256(label.encode("ascii")).hexdigest()


def _parts() -> tuple[
    AbstractProfile,
    WorkloadIR,
    MulticastTree,
    MulticastTree,
    MulticastTree,
    MulticastTree,
    MulticastTree,
]:
    profile = AbstractProfile(
        profile_id="experiment017-masked-certifier-synthetic",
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
        label="experiment017-masked-certifier-synthetic",
        provenance=(("cohort", "development"),),
    )
    short0 = MulticastTree(0, 6, (0, 6), ((3, 0), (6, 3)))
    initial1 = MulticastTree(
        1,
        8,
        (0, 8),
        ((3, 0), (6, 3), (7, 6), (8, 7)),
    )
    long0 = MulticastTree(
        0,
        6,
        (0, 6),
        ((3, 0), (4, 3), (6, 7), (7, 4)),
    )
    alternate1 = MulticastTree(
        1,
        8,
        (0, 8),
        ((3, 0), (4, 3), (5, 4), (8, 5)),
    )
    long1 = MulticastTree(
        1,
        8,
        (0, 8),
        (
            (1, 0),
            (2, 1),
            (3, 4),
            (4, 5),
            (5, 2),
            (6, 3),
            (7, 6),
            (8, 7),
        ),
    )
    return profile, workload, short0, initial1, long0, alternate1, long1


def _limits(*, max_events: int = 16) -> MaskedFixedTreeGateLimits:
    return MaskedFixedTreeGateLimits(
        max_epoch_action_combinations=100,
        max_events=max_events,
        max_layer_states=100,
        max_slot_subsets_per_state=100,
    )


def _solve_initial(
    workload: WorkloadIR,
    trees: tuple[MulticastTree, MulticastTree],
    profile: AbstractProfile,
    limits: MaskedFixedTreeGateLimits,
) -> ScheduleIR:
    solved = solve_fixed_tree_lexicographic_exhaustive(
        workload,
        trees,
        profile,
        options=FixedTreeExhaustiveOptions(**gate_limits_record(limits)),
    )
    assert solved.status == "optimal"
    assert solved.schedule is not None
    return solved.schedule


def _spec(
    *,
    initial: ScheduleIR,
    profile: AbstractProfile,
    role0_target: MulticastTree,
    role1_target: MulticastTree,
    limits: MaskedFixedTreeGateLimits,
    max_candidate_solves: int = 8,
) -> Experiment017MaskedSpec:
    return Experiment017MaskedSpec(
        condition="main-A0",
        move_arm="A2",
        protocol_file_sha256=_digest("protocol-file"),
        protocol_sha256=_digest("protocol"),
        masked_plan_sha256=_digest("masked-plan"),
        plan_cell_sha256=_digest("plan-cell"),
        masked_context_sha256=_digest("masked-context"),
        execution_source_closure_sha256=_digest("source-closure"),
        gate_identity_sha256=exact_gate_identity_sha256(),
        workload_sha256=workload_sha256(initial.workload),
        initial_schedule_sha256=schedule_sha256(initial),
        initial_fixed_tree_sha256=fixed_tree_sha256(
            initial.workload,
            initial.trees,
        ),
        initial_abstract_profile_sha256=abstract_profile_sha256(profile),
        development_scope_sha256=_digest("development-scope"),
        role0_target_tree=role0_target,
        role0_target_tree_sha256=tree_sha256(role0_target),
        role1_target_tree=role1_target,
        role1_target_tree_sha256=tree_sha256(role1_target),
        max_candidate_solves=max_candidate_solves,
        max_descent_steps=8,
        fixed_tree_gate_limits=limits,
    )


def _produce(
    initial: ScheduleIR,
    profile: AbstractProfile,
    spec: Experiment017MaskedSpec,
) -> Experiment017MaskedResult:
    gate = Experiment017ExactMaskedGate(
        initial_schedule=initial,
        profile=profile,
        spec=spec,
    )
    return optimize_experiment017_masked(initial, spec=spec, gate=gate)


def _certify(
    result: Experiment017MaskedResult,
    profile: AbstractProfile,
) -> Experiment017MaskedCertificate:
    return certify_experiment017_masked_result(
        result,
        profile=profile,
        expected_spec_sha256=masked_spec_sha256(result.spec),
        expected_execution_source_closure_sha256=(
            result.spec.execution_source_closure_sha256
        ),
        expected_gate_identity_sha256=exact_gate_identity_sha256(),
    )


@pytest.fixture(scope="module")
def clean_case() -> tuple[AbstractProfile, Experiment017MaskedResult]:
    profile, workload, short0, initial1, long0, alternate1, _long1 = _parts()
    limits = _limits()
    initial = _solve_initial(workload, (short0, initial1), profile, limits)
    spec = _spec(
        initial=initial,
        profile=profile,
        role0_target=long0,
        role1_target=alternate1,
        limits=limits,
    )
    return profile, _produce(initial, profile, spec)


@pytest.fixture(scope="module")
def cache_case() -> tuple[AbstractProfile, Experiment017MaskedResult]:
    profile, workload, short0, initial1, long0, alternate1, _long1 = _parts()
    limits = _limits()
    initial = _solve_initial(workload, (long0, initial1), profile, limits)
    spec = _spec(
        initial=initial,
        profile=profile,
        role0_target=short0,
        role1_target=alternate1,
        limits=limits,
    )
    return profile, _produce(initial, profile, spec)


@pytest.fixture(scope="module")
def a1_case() -> tuple[AbstractProfile, Experiment017MaskedResult]:
    profile, workload, short0, initial1, long0, alternate1, _long1 = _parts()
    limits = _limits()
    initial = _solve_initial(workload, (long0, initial1), profile, limits)
    spec = replace(
        _spec(
            initial=initial,
            profile=profile,
            role0_target=short0,
            role1_target=alternate1,
            limits=limits,
        ),
        move_arm="A1",
    )
    return profile, _produce(initial, profile, spec)


@pytest.fixture(scope="module")
def candidate_cap_case(
    clean_case: tuple[AbstractProfile, Experiment017MaskedResult],
) -> tuple[AbstractProfile, Experiment017MaskedResult]:
    profile, result = clean_case
    spec = replace(result.spec, max_candidate_solves=3)
    return profile, _produce(result.initial_schedule, profile, spec)


@pytest.fixture(scope="module")
def descent_cap_case(
    cache_case: tuple[AbstractProfile, Experiment017MaskedResult],
) -> tuple[AbstractProfile, Experiment017MaskedResult]:
    profile, result = cache_case
    spec = replace(result.spec, max_descent_steps=1)
    return profile, _produce(result.initial_schedule, profile, spec)


def _rebuild_sequence(
    result: Experiment017MaskedResult,
    source_indices: tuple[int, ...],
    *,
    final_disposition: str | None = None,
) -> Experiment017MaskedResult:
    """Build a contract-valid reordered/missing/extra raw transcript."""

    cache = {}
    events = []
    trials = []
    for new_index, source_index in enumerate(source_indices):
        source_trial = result.trials[source_index]
        request_digest = source_trial.outcome.request_sha256
        solver_invoked = request_digest not in cache
        if solver_invoked:
            cache[request_digest] = source_trial.outcome
        else:
            assert cache[request_digest] == source_trial.outcome
        event = MaskedGateEvent(
            event_index=new_index,
            request=source_trial.request,
            outcome=source_trial.outcome,
            solver_invoked=solver_invoked,
        )
        events.append(event)
        disposition = source_trial.disposition
        if final_disposition is not None and new_index == len(source_indices) - 1:
            disposition = final_disposition
        trials.append(
            replace(
                source_trial,
                attempt_index=new_index,
                solver_invoked=solver_invoked,
                gate_event_index=new_index,
                gate_event_sha256=gate_event_sha256(event),
                disposition=disposition,
            )
        )
    audit = MaskedGateAudit(
        spec_sha256=masked_spec_sha256(result.spec),
        max_candidate_solves=result.spec.max_candidate_solves,
        events=tuple(events),
        cap_request=None,
        candidate_solve_count=len(cache),
    )
    return replace(
        result,
        trials=tuple(trials),
        gate_audit=audit,
        candidate_solve_count=len(cache),
        gate_audit_sha256=gate_audit_sha256(audit),
    )


def _replace_event_outcome(
    result: Experiment017MaskedResult,
    event_index: int,
    outcome,
) -> Experiment017MaskedResult:
    event = replace(result.gate_events[event_index], outcome=outcome)
    events = list(result.gate_events)
    events[event_index] = event
    trial = replace(
        result.trials[event_index],
        outcome=outcome,
        gate_event_sha256=gate_event_sha256(event),
    )
    trials = list(result.trials)
    trials[event_index] = trial
    audit = replace(result.gate_audit, events=tuple(events))
    return replace(
        result,
        trials=tuple(trials),
        gate_audit=audit,
        gate_audit_sha256=gate_audit_sha256(audit),
    )


def test_clean_exact_result_certifies_with_full_stable_evidence(
    clean_case: tuple[AbstractProfile, Experiment017MaskedResult],
) -> None:
    profile, result = clean_case
    certificate = _certify(result, profile)

    assert certificate.exact_gate_outcomes_replayed is True
    assert certificate.gate_cache_cap_and_call_audit_replayed is True
    assert certificate.candidate_sequence_replayed is True
    assert certificate.strict_selection_and_termination_replayed is True
    assert certificate.evidence_eligible is False
    assert certificate_sha256(certificate) == certificate_sha256(certificate)
    assert certificate_record(certificate)["claim_boundary"] == {
        "evidence_eligible": False,
        "fabric_or_wse3_execution_certified": False,
        "global_optimality_certified": False,
        "masked_four_state_execution_only": True,
    }

    record = masked_result_record(result)
    for trial, trial_record in zip(result.trials, record["trials"], strict=True):
        assert trial.outcome.solver_result_record_bytes
        assert trial.outcome.gate_receipt_record_bytes
        assert trial_record["gate_outcome"]["solver_result_record"]
        assert trial_record["gate_outcome"]["gate_receipt_record"]
        assert trial_record["gate_outcome"]["schedule"]


def test_production_gate_cache_and_certifier_replay_every_call(
    cache_case: tuple[AbstractProfile, Experiment017MaskedResult],
) -> None:
    profile, result = cache_case

    assert [trial.identity.to_state for trial in result.trials] == [
        "II",
        "X0I1",
        "I0A1",
        "X0A1",
        "X0A1",
    ]
    assert [trial.solver_invoked for trial in result.trials] == [
        True,
        True,
        True,
        True,
        False,
    ]
    assert result.trials[3].request == result.trials[4].request
    assert result.trials[3].outcome == result.trials[4].outcome
    assert result.candidate_solve_count == 4
    assert _certify(result, profile).trial_count == 5

    gate = Experiment017ExactMaskedGate(
        initial_schedule=result.initial_schedule,
        profile=profile,
        spec=result.spec,
    )
    request = request_for_state(
        initial_schedule=result.initial_schedule,
        spec=result.spec,
        exact_state_id="II",
    )
    first = gate.evaluate(request)
    second = gate.evaluate(request)
    audit = gate.snapshot()
    assert (first.event_index, second.event_index) == (0, 1)
    assert (first.solver_invoked, second.solver_invoked) == (True, False)
    assert first.outcome == second.outcome
    assert audit.candidate_solve_count == 1
    assert len(audit.events) == 2


def test_a1_sequential_only_search_certifies_without_direct_joint_move(
    a1_case: tuple[AbstractProfile, Experiment017MaskedResult],
) -> None:
    profile, result = a1_case
    certificate = _certify(result, profile)

    assert certificate.trial_count == len(result.trials)
    assert all(trial.identity.phase != "two-value-reroute" for trial in result.trials)
    assert [trial.identity.to_state for trial in result.trials] == [
        "II",
        "X0I1",
        "I0A1",
        "X0A1",
    ]
    assert result.trials[-1].identity.from_state == "X0I1"


def test_candidate_and_fixed_tree_caps_certify_without_false_descent() -> None:
    profile, workload, short0, initial1, long0, alternate1, long1 = _parts()

    candidate_limits = _limits()
    candidate_initial = _solve_initial(
        workload,
        (short0, initial1),
        profile,
        candidate_limits,
    )
    candidate_spec = _spec(
        initial=candidate_initial,
        profile=profile,
        role0_target=long0,
        role1_target=alternate1,
        limits=candidate_limits,
        max_candidate_solves=3,
    )
    candidate_result = _produce(candidate_initial, profile, candidate_spec)
    assert candidate_result.stop_reason == "candidate-solve-cap"
    assert candidate_result.final_state == "II"
    assert candidate_result.descent_steps == ()
    assert candidate_result.cap_request is not None
    assert candidate_result.cap_request.state_id == "X0A1"
    assert [trial.disposition for trial in candidate_result.trials] == [
        "duplicate-state",
        "cap-incomplete-group",
        "cap-incomplete-group",
    ]
    assert _certify(candidate_result, profile).stop_reason == "candidate-solve-cap"

    solver_limits = _limits(max_events=8)
    solver_initial = _solve_initial(
        workload,
        (short0, initial1),
        profile,
        solver_limits,
    )
    solver_spec = _spec(
        initial=solver_initial,
        profile=profile,
        role0_target=long0,
        role1_target=long1,
        limits=solver_limits,
    )
    solver_result = _produce(solver_initial, profile, solver_spec)
    assert solver_result.stop_reason == "fixed-tree-solver-cap"
    assert solver_result.final_state == "II"
    assert solver_result.descent_steps == ()
    assert [trial.outcome.status for trial in solver_result.trials] == [
        "optimal",
        "optimal",
        "capped",
    ]
    assert [trial.disposition for trial in solver_result.trials] == [
        "duplicate-state",
        "fixed-tree-solver-cap-incomplete-group",
        "solver-capped",
    ]
    assert _certify(solver_result, profile).stop_reason == "fixed-tree-solver-cap"


def test_certifier_rejects_accepted_step_and_selection_mutations(
    cache_case: tuple[AbstractProfile, Experiment017MaskedResult],
) -> None:
    profile, result = cache_case
    assert len(result.descent_steps) == 1

    wrong_step = replace(
        result,
        descent_steps=(replace(result.descent_steps[0], accepted_attempt_index=2),),
    )
    Experiment017MaskedResult.__post_init__(wrong_step)
    with pytest.raises(
        Experiment017MaskedCertificationError,
        match="descent step differs",
    ):
        _certify(wrong_step, profile)

    trials = list(result.trials)
    trials[1] = replace(trials[1], disposition="dominated")
    trials[2] = replace(trials[2], disposition="accepted")
    wrong_selection = replace(result, trials=tuple(trials))
    Experiment017MaskedResult.__post_init__(wrong_selection)
    with pytest.raises(
        Experiment017MaskedCertificationError,
        match="disposition differs",
    ):
        _certify(wrong_selection, profile)


@pytest.mark.parametrize("field_name", ["final_schedule", "final_objective"])
def test_certifier_rejects_final_schedule_or_objective_drift(
    cache_case: tuple[AbstractProfile, Experiment017MaskedResult],
    field_name: str,
) -> None:
    profile, result = cache_case
    drifted = replace(
        result,
        **{
            field_name: (
                result.initial_schedule
                if field_name == "final_schedule"
                else result.initial_objective
            )
        },
    )
    Experiment017MaskedResult.__post_init__(drifted)
    with pytest.raises(
        Experiment017MaskedCertificationError,
        match="final state or termination differs",
    ):
        _certify(drifted, profile)


def test_certifier_rejects_contract_valid_stop_reason_drift(
    descent_cap_case: tuple[AbstractProfile, Experiment017MaskedResult],
) -> None:
    profile, result = descent_cap_case
    assert result.stop_reason == "descent-step-cap"

    drifted = replace(result, stop_reason="candidate-portfolio-local-optimum")
    Experiment017MaskedResult.__post_init__(drifted)
    with pytest.raises(
        Experiment017MaskedCertificationError,
        match="final state or termination differs",
    ):
        _certify(drifted, profile)


def test_cap_boundary_and_count_drift_fail_closed(
    candidate_cap_case: tuple[AbstractProfile, Experiment017MaskedResult],
) -> None:
    profile, result = candidate_cap_case
    assert result.cap_request is not None

    wrong_cap_request = replace(result.cap_request, state_id="X0I1")
    wrong_audit = replace(result.gate_audit, cap_request=wrong_cap_request)
    wrong_boundary = replace(
        result,
        gate_audit=wrong_audit,
        gate_audit_sha256=gate_audit_sha256(wrong_audit),
    )
    Experiment017MaskedResult.__post_init__(wrong_boundary)
    with pytest.raises(
        Experiment017MaskedCertificationError,
        match="cache/cap/call audit differs",
    ):
        _certify(wrong_boundary, profile)

    with pytest.raises(
        Experiment017MaskedContractError,
        match="solve count differs",
    ):
        replace(
            result.gate_audit,
            candidate_solve_count=result.candidate_solve_count - 1,
        )


def test_contract_rejects_noncanonical_and_duplicate_json_evidence(
    clean_case: tuple[AbstractProfile, Experiment017MaskedResult],
) -> None:
    _profile, result = clean_case
    outcome = result.trials[0].outcome

    with pytest.raises(
        Experiment017MaskedContractError,
        match="not exact canonical ASCII JSON",
    ):
        replace(
            outcome,
            solver_result_record_bytes=outcome.solver_result_record_bytes + b" ",
        )

    duplicate = b'{"status":"optimal","status":"optimal"}'
    with pytest.raises(
        Experiment017MaskedContractError,
        match="duplicate JSON key",
    ):
        replace(
            outcome,
            solver_result_record_bytes=duplicate,
            solver_result_sha256=hashlib.sha256(duplicate).hexdigest(),
        )


def test_certifier_rejects_contract_valid_solver_evidence_drift(
    clean_case: tuple[AbstractProfile, Experiment017MaskedResult],
) -> None:
    profile, result = clean_case
    outcome = result.trials[0].outcome
    solver_record = json.loads(outcome.solver_result_record_bytes.decode("ascii"))
    solver_record["proof_method"] = "adversarial-but-contract-valid-drift"
    solver_bytes = canonical_json_bytes(solver_record)
    solver_digest = hashlib.sha256(solver_bytes).hexdigest()
    receipt = json.loads(outcome.gate_receipt_record_bytes.decode("ascii"))
    receipt["solver_result_sha256"] = solver_digest
    receipt_bytes = canonical_json_bytes(receipt)
    drifted_outcome = replace(
        outcome,
        solver_result_record_bytes=solver_bytes,
        solver_result_sha256=solver_digest,
        gate_receipt_record_bytes=receipt_bytes,
        gate_receipt_sha256=hashlib.sha256(receipt_bytes).hexdigest(),
    )
    drifted = _replace_event_outcome(result, 0, drifted_outcome)
    Experiment017MaskedResult.__post_init__(drifted)

    with pytest.raises(
        Experiment017MaskedCertificationError,
        match="exact positional replay",
    ):
        _certify(drifted, profile)


def test_certifier_rejects_receipt_only_drift_with_recomputed_hashes(
    clean_case: tuple[AbstractProfile, Experiment017MaskedResult],
) -> None:
    profile, result = clean_case
    outcome = result.trials[0].outcome
    receipt = json.loads(outcome.gate_receipt_record_bytes.decode("ascii"))
    receipt["gate_identity_sha256"] = _digest("adversarial-gate-identity")
    receipt_bytes = canonical_json_bytes(receipt)
    drifted_outcome = replace(
        outcome,
        gate_receipt_record_bytes=receipt_bytes,
        gate_receipt_sha256=hashlib.sha256(receipt_bytes).hexdigest(),
    )
    drifted = _replace_event_outcome(result, 0, drifted_outcome)
    Experiment017MaskedResult.__post_init__(drifted)

    with pytest.raises(
        Experiment017MaskedCertificationError,
        match="exact positional replay",
    ):
        _certify(drifted, profile)


@pytest.mark.parametrize("drift_kind", ["tree", "label", "protocol-source"])
def test_external_spec_binding_rejects_direct_contract_valid_drift(
    clean_case: tuple[AbstractProfile, Experiment017MaskedResult],
    drift_kind: str,
) -> None:
    profile, baseline = clean_case
    spec = baseline.spec
    if drift_kind == "tree":
        alternate_role0 = MulticastTree(
            0,
            6,
            (0, 6),
            ((1, 0), (4, 1), (6, 7), (7, 4)),
        )
        spec = replace(
            spec,
            role0_target_tree=alternate_role0,
            role0_target_tree_sha256=tree_sha256(alternate_role0),
        )
    elif drift_kind == "label":
        spec = replace(spec, condition="sham-S0")
    else:
        spec = replace(
            spec,
            protocol_file_sha256=_digest("adversarial-protocol-file"),
        )
    drifted = _produce(baseline.initial_schedule, profile, spec)
    Experiment017MaskedResult.__post_init__(drifted)

    with pytest.raises(
        Experiment017MaskedCertificationError,
        match="externally expected source bindings",
    ):
        certify_experiment017_masked_result(
            drifted,
            profile=profile,
            expected_spec_sha256=masked_spec_sha256(baseline.spec),
            expected_execution_source_closure_sha256=(
                baseline.spec.execution_source_closure_sha256
            ),
            expected_gate_identity_sha256=exact_gate_identity_sha256(),
        )


@pytest.mark.parametrize(
    "permutation",
    [
        permutation
        for permutation in itertools.permutations((1, 2, 3))
        if permutation != (1, 2, 3)
    ],
)
def test_certifier_rejects_every_nonidentity_first_group_permutation(
    clean_case: tuple[AbstractProfile, Experiment017MaskedResult],
    permutation: tuple[int, int, int],
) -> None:
    profile, result = clean_case
    reordered = _rebuild_sequence(result, (0, *permutation))
    Experiment017MaskedResult.__post_init__(reordered)
    with pytest.raises(Experiment017MaskedCertificationError):
        _certify(reordered, profile)


@pytest.mark.parametrize(
    ("source_indices", "final_disposition"),
    [
        ((0, 1, 3), None),
        ((0, 1, 2, 3, 3), "duplicate-state"),
    ],
)
def test_certifier_rejects_missing_or_extra_candidate(
    clean_case: tuple[AbstractProfile, Experiment017MaskedResult],
    source_indices: tuple[int, ...],
    final_disposition: str | None,
) -> None:
    profile, result = clean_case
    mutated = _rebuild_sequence(
        result,
        source_indices,
        final_disposition=final_disposition,
    )
    Experiment017MaskedResult.__post_init__(mutated)
    with pytest.raises(Experiment017MaskedCertificationError):
        _certify(mutated, profile)


def test_certifier_rejects_disposition_final_state_and_external_binding_drift(
    clean_case: tuple[AbstractProfile, Experiment017MaskedResult],
) -> None:
    profile, result = clean_case
    trials = list(result.trials)
    trials[1] = replace(trials[1], disposition="dominated")
    wrong_disposition = replace(result, trials=tuple(trials))
    Experiment017MaskedResult.__post_init__(wrong_disposition)
    with pytest.raises(
        Experiment017MaskedCertificationError,
        match="disposition differs",
    ):
        _certify(wrong_disposition, profile)

    wrong_final_state = replace(result, final_state="X0I1")
    Experiment017MaskedResult.__post_init__(wrong_final_state)
    with pytest.raises(
        Experiment017MaskedCertificationError,
        match="final state or termination differs",
    ):
        _certify(wrong_final_state, profile)

    with pytest.raises(
        Experiment017MaskedCertificationError,
        match="externally expected source bindings",
    ):
        certify_experiment017_masked_result(
            result,
            profile=profile,
            expected_spec_sha256=_digest("wrong-spec"),
            expected_execution_source_closure_sha256=(
                result.spec.execution_source_closure_sha256
            ),
            expected_gate_identity_sha256=exact_gate_identity_sha256(),
        )


def test_cache_invocation_mutation_fails_closed_in_neutral_contract(
    cache_case: tuple[AbstractProfile, Experiment017MaskedResult],
) -> None:
    _profile, result = cache_case
    events = list(result.gate_events)
    events[-1] = replace(events[-1], solver_invoked=True)
    with pytest.raises(
        Experiment017MaskedContractError,
        match="cache invocation differs",
    ):
        replace(result.gate_audit, events=tuple(events))


def test_certificate_cannot_be_constructed_without_private_mint() -> None:
    with pytest.raises(TypeError, match="only be minted"):
        Experiment017MaskedCertificate(
            result_sha256=_digest("result"),
            spec_sha256=_digest("spec"),
            execution_source_closure_sha256=_digest("closure"),
            gate_identity_sha256=_digest("gate"),
            gate_audit_sha256=_digest("audit"),
            certified_sequence_sha256=_digest("sequence"),
            trial_count=1,
            candidate_solve_count=1,
            descent_step_count=0,
            final_state="II",
            stop_reason="candidate-portfolio-local-optimum",
            exact_gate_outcomes_replayed=True,
            gate_cache_cap_and_call_audit_replayed=True,
            candidate_sequence_replayed=True,
            strict_selection_and_termination_replayed=True,
            evidence_eligible=False,
            _mint_token=object(),
        )


def _imports(path: Path) -> set[str]:
    parsed = ast.parse(path.read_text(encoding="utf-8"))
    modules = set()
    for node in ast.walk(parsed):
        if isinstance(node, ast.Import):
            modules.update(alias.name for alias in node.names)
        elif isinstance(node, ast.ImportFrom) and node.module is not None:
            modules.add(node.module)
    return modules


def test_static_independence_boundaries() -> None:
    root = Path(__file__).resolve().parents[1]
    certifier = root / "tools" / "certify_experiment017_masked_neighborhood_v1.py"
    producer = root / "tools" / "experiment017_masked_optimizer_v1.py"
    gate = root / "tools" / "experiment017_masked_exact_gate_v1.py"

    certifier_imports = _imports(certifier)
    producer_imports = _imports(producer)
    gate_imports = _imports(gate)

    assert not any(
        banned in module
        for module in certifier_imports
        for banned in (
            "experiment017_masked_optimizer",
            "experiment017_masked_exact_gate",
            "run_experiment017_primary_sham_causal_followups",
            "build_experiment017_primary_sham_causal_followup_protocol",
            "a2_joint_optimizer",
        )
    )
    assert not any(
        banned in module
        for module in producer_imports
        for banned in (
            "lexicographic_fixed_tree",
            "experiment017_masked_exact_gate",
            "certify_experiment017",
        )
    )
    assert not any(
        banned in module
        for module in gate_imports
        for banned in (
            "experiment017_masked_optimizer",
            "certify_experiment017",
            "run_experiment017_primary_sham_causal_followups",
            "build_experiment017_primary_sham_causal_followup_protocol",
            "a2_joint_optimizer",
        )
    )

    certifier_tree = ast.parse(certifier.read_text(encoding="utf-8"))
    assert not any(
        isinstance(node, ast.Call)
        and isinstance(node.func, ast.Attribute)
        and node.func.attr == "evaluate"
        for node in ast.walk(certifier_tree)
    )
