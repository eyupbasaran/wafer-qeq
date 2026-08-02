"""Tools-only exact masked producer for Experiment 017.

The producer searches the four preregistered activation states and delegates
each unique fixed-tree evaluation to an injected gate.  It imports neither an
exact solver nor a certifier.  Legacy tree generation, route synthesis, and
activation reversion are absent by construction.
"""

from __future__ import annotations

from dataclasses import dataclass

from waferqeq_compiler.ir import ScheduleIR, schedule_sha256, workload_sha256
from waferqeq_compiler.verify import verify_multicast_trees

from tools.experiment017_masked_contract_v1 import (
    Experiment017MaskedGate,
    Experiment017MaskedResult,
    Experiment017MaskedSpec,
    MaskedCandidateIdentity,
    MaskedDescentStep,
    MaskedGateAudit,
    MaskedGateCandidateSolveCap,
    MaskedGateEvent,
    MaskedGateOutcome,
    MaskedGateRequest,
    MaskedTrial,
    ROLE0_FAMILY_ID,
    ROLE1_FAMILY_ID,
    gate_audit_sha256,
    gate_event_sha256,
    gate_request_sha256,
    masked_spec_sha256,
    request_for_state,
    state_bits,
    state_id,
    trees_for_state,
)


class Experiment017MaskedOptimizerError(ValueError):
    """Raised when the exact masked producer fails closed."""


@dataclass(frozen=True, slots=True)
class _Draft:
    identity: MaskedCandidateIdentity
    request: MaskedGateRequest
    outcome: MaskedGateOutcome
    solver_invoked: bool
    gate_event_index: int
    gate_event_sha256: str
    duplicate_state: bool


def _candidate_identities(
    current_state: str,
    *,
    move_arm: str,
) -> tuple[MaskedCandidateIdentity, ...]:
    """Enumerate role0, role1, then optional joint target activation."""

    role0_active, role1_active = state_bits(current_state)
    identities = []
    if not role0_active:
        identities.append(
            MaskedCandidateIdentity(
                from_state=current_state,
                to_state=state_id(True, role1_active),
                phase="one-value-reroute",
                family_id=ROLE0_FAMILY_ID,
            )
        )
    if not role1_active:
        identities.append(
            MaskedCandidateIdentity(
                from_state=current_state,
                to_state=state_id(role0_active, True),
                phase="one-value-reroute",
                family_id=ROLE1_FAMILY_ID,
            )
        )
    if move_arm == "A2" and not role0_active and not role1_active:
        identities.append(
            MaskedCandidateIdentity(
                from_state=current_state,
                to_state="X0A1",
                phase="two-value-reroute",
                family_id=ROLE0_FAMILY_ID,
                secondary_family_id=ROLE1_FAMILY_ID,
            )
        )
    elif move_arm != "A1":
        if move_arm != "A2":
            raise Experiment017MaskedOptimizerError("move arm must be exact A1 or A2")
    return tuple(identities)


def _validate_initial_context(
    initial_schedule: ScheduleIR,
    spec: Experiment017MaskedSpec,
) -> None:
    if type(initial_schedule) is not ScheduleIR:
        raise TypeError("initial_schedule must be exactly ScheduleIR")
    if type(spec) is not Experiment017MaskedSpec:
        raise TypeError("spec must be exactly Experiment017MaskedSpec")
    ScheduleIR.__post_init__(initial_schedule)
    Experiment017MaskedSpec.__post_init__(spec)
    if (
        schedule_sha256(initial_schedule) != spec.initial_schedule_sha256
        or workload_sha256(initial_schedule.workload) != spec.workload_sha256
        or initial_schedule.abstract_profile_sha256
        != spec.initial_abstract_profile_sha256
        or len(initial_schedule.workload.demands) != 2
        or len(initial_schedule.trees) != 2
    ):
        raise Experiment017MaskedOptimizerError(
            "initial schedule differs from source-bound exact masked spec"
        )
    initial_request = request_for_state(
        initial_schedule=initial_schedule,
        spec=spec,
        exact_state_id="II",
    )
    if initial_request.fixed_tree_sha256 != spec.initial_fixed_tree_sha256:
        raise Experiment017MaskedOptimizerError(
            "initial fixed-tree digest differs from exact masked spec"
        )
    if (
        spec.role0_target_tree == initial_schedule.trees[0]
        or spec.role1_target_tree == initial_schedule.trees[1]
    ):
        raise Experiment017MaskedOptimizerError(
            "masked target activation aliases its initial tree"
        )
    for exact_state in ("X0I1", "I0A1", "X0A1"):
        verify_multicast_trees(
            initial_schedule.workload,
            trees_for_state(
                initial_trees=initial_schedule.trees,
                spec=spec,
                exact_state_id=exact_state,
            ),
        )


def optimize_experiment017_masked(
    initial_schedule: ScheduleIR,
    *,
    spec: Experiment017MaskedSpec,
    gate: Experiment017MaskedGate,
) -> Experiment017MaskedResult:
    """Run bounded strict descent over the exact four-state intervention."""

    _validate_initial_context(initial_schedule, spec)
    if not isinstance(gate, Experiment017MaskedGate):
        raise TypeError("gate must implement Experiment017MaskedGate")

    spec_digest = masked_spec_sha256(spec)
    returned_events: list[MaskedGateEvent] = []
    trials: list[MaskedTrial] = []
    steps: list[MaskedDescentStep] = []
    bound_cap_request: MaskedGateRequest | None = None

    def evaluate_request(
        request: MaskedGateRequest,
    ) -> tuple[MaskedGateOutcome, bool, int, str]:
        event = gate.evaluate(request)
        if type(event) is not MaskedGateEvent:
            raise Experiment017MaskedOptimizerError(
                "gate returned a non-contract event"
            )
        MaskedGateEvent.__post_init__(event)
        if event.event_index != len(returned_events) or event.request != request:
            raise Experiment017MaskedOptimizerError(
                "gate event index or request differs from the attempted query"
            )
        outcome = event.outcome
        if outcome.schedule is not None and (
            outcome.schedule.workload != initial_schedule.workload
            or outcome.schedule.trees != request.candidate_trees
        ):
            raise Experiment017MaskedOptimizerError(
                "optimal gate outcome changed workload or fixed trees"
            )
        returned_events.append(event)
        return (
            outcome,
            event.solver_invoked,
            event.event_index,
            gate_event_sha256(event),
        )

    def snapshot_gate(
        expected_cap_request: MaskedGateRequest | None,
    ) -> MaskedGateAudit:
        audit = gate.snapshot()
        if type(audit) is not MaskedGateAudit:
            raise Experiment017MaskedOptimizerError(
                "gate snapshot returned a non-contract audit"
            )
        MaskedGateAudit.__post_init__(audit)
        if (
            audit.spec_sha256 != spec_digest
            or audit.max_candidate_solves != spec.max_candidate_solves
            or audit.events != tuple(returned_events)
            or audit.cap_request != expected_cap_request
        ):
            raise Experiment017MaskedOptimizerError(
                "gate snapshot differs from returned events or cap boundary"
            )
        return audit

    initial_request = request_for_state(
        initial_schedule=initial_schedule,
        spec=spec,
        exact_state_id="II",
    )
    if initial_request.spec_sha256 != spec_digest:
        raise AssertionError("masked spec digest changed during request build")
    try:
        initial_evaluation = evaluate_request(initial_request)
    except MaskedGateCandidateSolveCap as error:
        raise Experiment017MaskedOptimizerError(
            "positive candidate cap failed to admit incumbent repack"
        ) from error
    (
        initial_outcome,
        initial_invoked,
        initial_event_index,
        initial_event_digest,
    ) = initial_evaluation
    if (
        initial_outcome.status != "optimal"
        or initial_outcome.schedule is None
        or initial_outcome.objective is None
        or schedule_sha256(initial_outcome.schedule) != spec.initial_schedule_sha256
    ):
        raise Experiment017MaskedOptimizerError(
            "incumbent II gate must reproduce the exact optimal initial schedule"
        )
    initial_identity = MaskedCandidateIdentity(
        from_state="II",
        to_state="II",
        phase="incumbent-repack",
        family_id="incumbent",
    )
    trials.append(
        MaskedTrial(
            attempt_index=0,
            iteration=0,
            identity=initial_identity,
            request=initial_request,
            outcome=initial_outcome,
            solver_invoked=initial_invoked,
            gate_event_index=initial_event_index,
            gate_event_sha256=initial_event_digest,
            disposition="duplicate-state",
        )
    )

    initial_objective = initial_outcome.objective
    incumbent_schedule = initial_outcome.schedule
    incumbent_objective = initial_objective
    incumbent_state = "II"
    seen_states = {initial_objective.canonical_state_bytes}
    stop_reason = "candidate-portfolio-local-optimum"
    iteration = 1

    while True:
        if len(steps) >= spec.max_descent_steps:
            stop_reason = "descent-step-cap"
            break
        drafts: list[_Draft] = []
        solve_cap_reached = False
        fixed_tree_solver_cap_reached = False
        for identity in _candidate_identities(
            incumbent_state,
            move_arm=spec.move_arm,
        ):
            request = request_for_state(
                initial_schedule=initial_schedule,
                spec=spec,
                exact_state_id=identity.to_state,
            )
            try:
                evaluated = evaluate_request(request)
            except MaskedGateCandidateSolveCap as error:
                if error.request_sha256 != gate_request_sha256(request):
                    raise Experiment017MaskedOptimizerError(
                        "gate cap exception binds a different request"
                    ) from error
                bound_cap_request = request
                snapshot_gate(bound_cap_request)
                solve_cap_reached = True
                break
            outcome, invoked, event_index, event_digest = evaluated
            duplicate = (
                outcome.objective is not None
                and outcome.objective.canonical_state_bytes in seen_states
            )
            if outcome.objective is not None and not duplicate:
                seen_states.add(outcome.objective.canonical_state_bytes)
            drafts.append(
                _Draft(
                    identity=identity,
                    request=request,
                    outcome=outcome,
                    solver_invoked=invoked,
                    gate_event_index=event_index,
                    gate_event_sha256=event_digest,
                    duplicate_state=duplicate,
                )
            )
            if outcome.status == "capped":
                fixed_tree_solver_cap_reached = True
                break

        improving = (
            []
            if solve_cap_reached or fixed_tree_solver_cap_reached
            else [
                draft
                for draft in drafts
                if (
                    draft.outcome.objective is not None
                    and not draft.duplicate_state
                    and draft.outcome.objective.selection_tuple
                    < incumbent_objective.selection_tuple
                )
            ]
        )
        selected = min(
            improving,
            key=lambda draft: draft.outcome.objective.selection_tuple,
            default=None,
        )
        selected_attempt_index: int | None = None
        for draft in drafts:
            attempt_index = len(trials)
            outcome = draft.outcome
            if outcome.status != "optimal":
                disposition = f"solver-{outcome.status}"
            elif solve_cap_reached:
                disposition = "cap-incomplete-group"
            elif fixed_tree_solver_cap_reached:
                disposition = "fixed-tree-solver-cap-incomplete-group"
            elif draft.duplicate_state:
                disposition = "duplicate-state"
            elif outcome.objective is None:
                raise AssertionError("optimal gate outcome lost its objective")
            elif (
                outcome.objective.selection_tuple >= incumbent_objective.selection_tuple
            ):
                disposition = "not-improving"
            elif draft is selected:
                disposition = "accepted"
                selected_attempt_index = attempt_index
            else:
                disposition = "dominated"
            trials.append(
                MaskedTrial(
                    attempt_index=attempt_index,
                    iteration=iteration,
                    identity=draft.identity,
                    request=draft.request,
                    outcome=outcome,
                    solver_invoked=draft.solver_invoked,
                    gate_event_index=draft.gate_event_index,
                    gate_event_sha256=draft.gate_event_sha256,
                    disposition=disposition,
                )
            )

        if selected is not None:
            if (
                selected.outcome.schedule is None
                or selected.outcome.objective is None
                or selected_attempt_index is None
            ):
                raise AssertionError(
                    "selected exact activation lacks schedule/objective"
                )
            step = MaskedDescentStep(
                iteration=iteration,
                accepted_attempt_index=selected_attempt_index,
                before_state=incumbent_state,
                after_state=selected.identity.to_state,
                before_schedule_sha256=schedule_sha256(incumbent_schedule),
                after_schedule_sha256=schedule_sha256(selected.outcome.schedule),
                before_objective=incumbent_objective,
                after_objective=selected.outcome.objective,
            )
            steps.append(step)
            incumbent_schedule = selected.outcome.schedule
            incumbent_objective = selected.outcome.objective
            incumbent_state = selected.identity.to_state

        if solve_cap_reached:
            stop_reason = "candidate-solve-cap"
            break
        if fixed_tree_solver_cap_reached:
            stop_reason = "fixed-tree-solver-cap"
            break
        if selected is None:
            stop_reason = "candidate-portfolio-local-optimum"
            break
        iteration += 1

    audit = snapshot_gate(bound_cap_request)
    return Experiment017MaskedResult(
        spec=spec,
        initial_schedule=initial_schedule,
        initial_objective=initial_objective,
        final_schedule=incumbent_schedule,
        final_objective=incumbent_objective,
        final_state=incumbent_state,
        trials=tuple(trials),
        descent_steps=tuple(steps),
        gate_audit=audit,
        candidate_solve_count=audit.candidate_solve_count,
        stop_reason=stop_reason,
        gate_audit_sha256=gate_audit_sha256(audit),
    )


__all__ = [
    "Experiment017MaskedOptimizerError",
    "optimize_experiment017_masked",
]
