#!/usr/bin/env python3
"""Independent exact certifier for Experiment 017 Protocol M.

This module deliberately imports the neutral masked contract but does not
import the masked producer, causal runner, protocol builder, A2 joint
optimizer, or production gate.  It reconstructs the monotone four-state
search, reruns every unique request directly through the neutral exhaustive
solver, rebuilds cache/cap/call semantics, and requires the raw producer result
to equal that replay position by position.

The module performs no file access and exposes no command-line execution path.
It is intended to be source-bound by the causal runner before any frozen
Protocol M cell is executed.
"""

from __future__ import annotations

from dataclasses import InitVar, dataclass
from typing import Final

from tools.experiment017_masked_contract_v1 import (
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
    candidate_identity_record,
    canonical_json_bytes,
    fixed_tree_sha256,
    gate_audit_sha256,
    gate_event_sha256,
    gate_limits_record,
    gate_request_sha256,
    masked_result_sha256,
    masked_spec_sha256,
    request_for_state,
    sha256_record,
    state_bits,
    state_id,
)
from waferqeq_compiler.a2_objective import (
    A2Objective,
    evaluate_a2_objective,
    objective_sha256,
)
from waferqeq_compiler.ir import (
    AbstractProfile,
    ScheduleIR,
    abstract_profile_sha256,
    schedule_sha256,
    workload_sha256,
)
from waferqeq_compiler.lexicographic_fixed_tree import (
    FixedTreeExhaustiveOptions,
    exhaustive_lexicographic_result_record,
    exhaustive_lexicographic_result_sha256,
    solve_fixed_tree_lexicographic_exhaustive,
)


SCHEMA_VERSION: Final = 1
GATE_RECEIPT_SCHEMA: Final = "waferqeq.experiment017-exact-masked-gate-receipt"
CERTIFICATE_SCHEMA: Final = (
    "waferqeq.experiment017-exact-masked-independent-certificate"
)
SEQUENCE_SCHEMA: Final = "waferqeq.experiment017-exact-masked-certified-sequence"
_CERTIFICATE_MINT_TOKEN: Final = object()


class Experiment017MaskedCertificationError(ValueError):
    """Raised when exact masked execution cannot be independently certified."""


def _require_sha256(name: str, value: object) -> str:
    if (
        type(value) is not str
        or len(value) != 64
        or any(character not in "0123456789abcdef" for character in value)
    ):
        raise Experiment017MaskedCertificationError(
            f"{name} must be a lowercase SHA-256 digest"
        )
    return value


def _independent_gate_receipt_record(
    *,
    spec: Experiment017MaskedSpec,
    request: MaskedGateRequest,
    expected_gate_identity_sha256: str,
    solver_result_sha256: str,
    status: str,
    schedule: ScheduleIR | None,
    objective: A2Objective | None,
) -> dict[str, object]:
    """Reconstruct the production receipt without importing its gate."""

    return {
        "gate_identity_sha256": _require_sha256(
            "expected_gate_identity_sha256",
            expected_gate_identity_sha256,
        ),
        "objective_sha256": (
            objective_sha256(objective) if objective is not None else None
        ),
        "request_sha256": gate_request_sha256(request),
        "schedule_sha256": (
            schedule_sha256(schedule) if schedule is not None else None
        ),
        "schema": GATE_RECEIPT_SCHEMA,
        "solver_result_sha256": _require_sha256(
            "solver_result_sha256",
            solver_result_sha256,
        ),
        "spec_sha256": masked_spec_sha256(spec),
        "status": status,
        "version": SCHEMA_VERSION,
    }


def _validate_replay_context(
    *,
    initial_schedule: ScheduleIR,
    profile: AbstractProfile,
    spec: Experiment017MaskedSpec,
    expected_gate_identity_sha256: str,
) -> None:
    if spec.gate_identity_sha256 != _require_sha256(
        "expected_gate_identity_sha256",
        expected_gate_identity_sha256,
    ):
        raise Experiment017MaskedCertificationError(
            "masked spec is bound to a different externally expected gate"
        )
    if (
        schedule_sha256(initial_schedule) != spec.initial_schedule_sha256
        or workload_sha256(initial_schedule.workload) != spec.workload_sha256
        or abstract_profile_sha256(profile) != spec.initial_abstract_profile_sha256
        or initial_schedule.abstract_profile_sha256
        != spec.initial_abstract_profile_sha256
        or fixed_tree_sha256(
            initial_schedule.workload,
            initial_schedule.trees,
        )
        != spec.initial_fixed_tree_sha256
    ):
        raise Experiment017MaskedCertificationError(
            "independent replay context differs from the source-bound spec"
        )


def _replay_unique_request_directly(
    *,
    initial_schedule: ScheduleIR,
    profile: AbstractProfile,
    spec: Experiment017MaskedSpec,
    request: MaskedGateRequest,
    expected_gate_identity_sha256: str,
    options: FixedTreeExhaustiveOptions,
) -> MaskedGateOutcome:
    """Rerun one unique request without importing or calling the gate."""

    expected_request = request_for_state(
        initial_schedule=initial_schedule,
        spec=spec,
        exact_state_id=request.state_id,
    )
    if request != expected_request:
        raise Experiment017MaskedCertificationError(
            "raw request is not the exact source-bound activation state"
        )
    solved = solve_fixed_tree_lexicographic_exhaustive(
        initial_schedule.workload,
        request.candidate_trees,
        profile,
        options=options,
    )
    solver_record = exhaustive_lexicographic_result_record(solved)
    solver_digest = exhaustive_lexicographic_result_sha256(solved)
    if sha256_record(solver_record) != solver_digest:
        raise Experiment017MaskedCertificationError(
            "independent exhaustive-result record digest changed"
        )
    schedule = solved.schedule
    objective = (
        evaluate_a2_objective(
            schedule,
            profile=profile,
        ).objective
        if schedule is not None
        else None
    )
    if solved.status == "optimal" and (
        schedule is None
        or objective is None
        or schedule.workload != initial_schedule.workload
        or schedule.trees != request.candidate_trees
    ):
        raise Experiment017MaskedCertificationError(
            "independent solver changed the fixed workload or trees"
        )
    receipt = _independent_gate_receipt_record(
        spec=spec,
        request=request,
        expected_gate_identity_sha256=expected_gate_identity_sha256,
        solver_result_sha256=solver_digest,
        status=solved.status,
        schedule=schedule,
        objective=objective,
    )
    solver_record_bytes = canonical_json_bytes(solver_record)
    receipt_bytes = canonical_json_bytes(receipt)
    return MaskedGateOutcome(
        request_sha256=gate_request_sha256(request),
        status=solved.status,
        solver_result_record_bytes=solver_record_bytes,
        solver_result_sha256=solver_digest,
        gate_receipt_record_bytes=receipt_bytes,
        gate_receipt_sha256=sha256_record(receipt),
        schedule=schedule,
        objective=objective,
    )


def _expected_identities(
    current_state: str,
    *,
    move_arm: str,
) -> tuple[MaskedCandidateIdentity, ...]:
    """Independently enumerate monotone role0, role1, then joint activation."""

    role0_active, role1_active = state_bits(current_state)
    identities: list[MaskedCandidateIdentity] = []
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
                from_state="II",
                to_state="X0A1",
                phase="two-value-reroute",
                family_id=ROLE0_FAMILY_ID,
                secondary_family_id=ROLE1_FAMILY_ID,
            )
        )
    elif move_arm not in {"A1", "A2"}:
        raise Experiment017MaskedCertificationError(
            "masked move arm must be exact A1 or A2"
        )
    return tuple(identities)


@dataclass(frozen=True, slots=True)
class Experiment017MaskedCertificate:
    """Outcome-bound certificate minted only after complete independent replay."""

    result_sha256: str
    spec_sha256: str
    execution_source_closure_sha256: str
    gate_identity_sha256: str
    gate_audit_sha256: str
    certified_sequence_sha256: str
    trial_count: int
    candidate_solve_count: int
    descent_step_count: int
    final_state: str
    stop_reason: str
    exact_gate_outcomes_replayed: bool
    gate_cache_cap_and_call_audit_replayed: bool
    candidate_sequence_replayed: bool
    strict_selection_and_termination_replayed: bool
    evidence_eligible: bool
    _mint_token: InitVar[object]

    def __post_init__(self, _mint_token: object) -> None:
        if _mint_token is not _CERTIFICATE_MINT_TOKEN:
            raise TypeError(
                "Experiment017MaskedCertificate can only be minted by the "
                "independent masked certifier"
            )
        for name in (
            "result_sha256",
            "spec_sha256",
            "execution_source_closure_sha256",
            "gate_identity_sha256",
            "gate_audit_sha256",
            "certified_sequence_sha256",
        ):
            _require_sha256(name, getattr(self, name))
        for name in (
            "trial_count",
            "candidate_solve_count",
            "descent_step_count",
        ):
            value = getattr(self, name)
            if type(value) is not int or value < 0:
                raise Experiment017MaskedCertificationError(
                    f"{name} must be a nonnegative integer"
                )
        state_bits(self.final_state)
        if type(self.stop_reason) is not str:
            raise TypeError("stop_reason must be exactly str")
        for name in (
            "exact_gate_outcomes_replayed",
            "gate_cache_cap_and_call_audit_replayed",
            "candidate_sequence_replayed",
            "strict_selection_and_termination_replayed",
        ):
            if getattr(self, name) is not True:
                raise Experiment017MaskedCertificationError(
                    f"{name} must be independently true"
                )
        if self.evidence_eligible is not False:
            raise Experiment017MaskedCertificationError(
                "local masked certificate cannot be evidence eligible"
            )


def certificate_record(
    certificate: Experiment017MaskedCertificate,
) -> dict[str, object]:
    if type(certificate) is not Experiment017MaskedCertificate:
        raise TypeError("certificate must be exactly Experiment017MaskedCertificate")
    return {
        "candidate_solve_count": certificate.candidate_solve_count,
        "certified_sequence_sha256": certificate.certified_sequence_sha256,
        "checks": {
            "candidate_sequence_replayed": (certificate.candidate_sequence_replayed),
            "exact_gate_outcomes_replayed": (certificate.exact_gate_outcomes_replayed),
            "gate_cache_cap_and_call_audit_replayed": (
                certificate.gate_cache_cap_and_call_audit_replayed
            ),
            "strict_selection_and_termination_replayed": (
                certificate.strict_selection_and_termination_replayed
            ),
        },
        "claim_boundary": {
            "evidence_eligible": certificate.evidence_eligible,
            "fabric_or_wse3_execution_certified": False,
            "global_optimality_certified": False,
            "masked_four_state_execution_only": True,
        },
        "descent_step_count": certificate.descent_step_count,
        "execution_source_closure_sha256": (
            certificate.execution_source_closure_sha256
        ),
        "final_state": certificate.final_state,
        "gate_audit_sha256": certificate.gate_audit_sha256,
        "gate_identity_sha256": certificate.gate_identity_sha256,
        "result_sha256": certificate.result_sha256,
        "schema": CERTIFICATE_SCHEMA,
        "spec_sha256": certificate.spec_sha256,
        "stop_reason": certificate.stop_reason,
        "trial_count": certificate.trial_count,
        "version": SCHEMA_VERSION,
    }


def certificate_sha256(
    certificate: Experiment017MaskedCertificate,
) -> str:
    return sha256_record(certificate_record(certificate))


def _assert_trial_event(
    *,
    trial: MaskedTrial,
    observed_event: MaskedGateEvent,
    replay_event: MaskedGateEvent,
    identity: MaskedCandidateIdentity,
    attempt_index: int,
    iteration: int,
) -> None:
    if (
        trial.attempt_index != attempt_index
        or trial.iteration != iteration
        or trial.identity != identity
        or trial.request != replay_event.request
        or trial.outcome != replay_event.outcome
        or trial.solver_invoked is not replay_event.solver_invoked
        or trial.gate_event_index != replay_event.event_index
        or trial.gate_event_sha256 != gate_event_sha256(replay_event)
        or observed_event != replay_event
    ):
        raise Experiment017MaskedCertificationError(
            "masked trial/event differs from exact positional replay at "
            f"attempt {attempt_index}"
        )


def certify_experiment017_masked_result(
    result: Experiment017MaskedResult,
    *,
    profile: AbstractProfile,
    expected_spec_sha256: str,
    expected_execution_source_closure_sha256: str,
    expected_gate_identity_sha256: str,
) -> Experiment017MaskedCertificate:
    """Certify raw producer result and gate audit by full independent replay."""

    if type(result) is not Experiment017MaskedResult:
        raise TypeError("result must be exactly Experiment017MaskedResult")
    if type(profile) is not AbstractProfile:
        raise TypeError("profile must be exactly AbstractProfile")
    Experiment017MaskedResult.__post_init__(result)
    AbstractProfile.__post_init__(profile)
    expected_spec_digest = _require_sha256(
        "expected_spec_sha256",
        expected_spec_sha256,
    )
    expected_closure = _require_sha256(
        "expected_execution_source_closure_sha256",
        expected_execution_source_closure_sha256,
    )
    expected_gate_identity = _require_sha256(
        "expected_gate_identity_sha256",
        expected_gate_identity_sha256,
    )
    spec = result.spec
    spec_digest = masked_spec_sha256(spec)
    if (
        spec_digest != expected_spec_digest
        or spec.execution_source_closure_sha256 != expected_closure
        or spec.gate_identity_sha256 != expected_gate_identity
    ):
        raise Experiment017MaskedCertificationError(
            "masked result differs from externally expected source bindings"
        )
    _validate_replay_context(
        initial_schedule=result.initial_schedule,
        profile=profile,
        spec=spec,
        expected_gate_identity_sha256=expected_gate_identity,
    )
    replay_options = FixedTreeExhaustiveOptions(
        **gate_limits_record(spec.fixed_tree_gate_limits)
    )
    replay_cache: dict[str, MaskedGateOutcome] = {}
    replay_events: list[MaskedGateEvent] = []
    replay_cap_request: MaskedGateRequest | None = None
    trial_cursor = 0
    step_cursor = 0
    sequence: list[dict[str, object]] = []

    def consume(
        identity: MaskedCandidateIdentity,
        *,
        iteration: int,
    ) -> tuple[MaskedTrial, MaskedGateEvent]:
        nonlocal replay_cap_request, trial_cursor
        request = request_for_state(
            initial_schedule=result.initial_schedule,
            spec=spec,
            exact_state_id=identity.to_state,
        )
        if replay_cap_request is not None:
            raise Experiment017MaskedCertificationError(
                "independent replay continued after its cap request"
            )
        request_digest = gate_request_sha256(request)
        replay_outcome = replay_cache.get(request_digest)
        solver_invoked = replay_outcome is None
        if solver_invoked:
            if len(replay_cache) >= spec.max_candidate_solves:
                replay_cap_request = request
                raise MaskedGateCandidateSolveCap(request_digest)
            replay_outcome = _replay_unique_request_directly(
                initial_schedule=result.initial_schedule,
                profile=profile,
                spec=spec,
                request=request,
                expected_gate_identity_sha256=expected_gate_identity,
                options=replay_options,
            )
            replay_cache[request_digest] = replay_outcome
        assert replay_outcome is not None
        replay_event = MaskedGateEvent(
            event_index=len(replay_events),
            request=request,
            outcome=replay_outcome,
            solver_invoked=solver_invoked,
        )
        replay_events.append(replay_event)
        if trial_cursor >= len(result.trials) or trial_cursor >= len(
            result.gate_events
        ):
            raise Experiment017MaskedCertificationError(
                "result or gate audit is missing an expected admitted call"
            )
        trial = result.trials[trial_cursor]
        observed_event = result.gate_events[trial_cursor]
        _assert_trial_event(
            trial=trial,
            observed_event=observed_event,
            replay_event=replay_event,
            identity=identity,
            attempt_index=trial_cursor,
            iteration=iteration,
        )
        sequence.append(
            {
                "attempt_index": trial_cursor,
                "gate_event_sha256": gate_event_sha256(replay_event),
                "identity": candidate_identity_record(identity),
                "request_sha256": gate_request_sha256(request),
            }
        )
        trial_cursor += 1
        return trial, replay_event

    initial_identity = MaskedCandidateIdentity(
        from_state="II",
        to_state="II",
        phase="incumbent-repack",
        family_id="incumbent",
    )
    initial_trial, initial_event = consume(initial_identity, iteration=0)
    initial_outcome = initial_event.outcome
    if (
        initial_trial.disposition != "duplicate-state"
        or not initial_event.solver_invoked
        or initial_outcome.status != "optimal"
        or initial_outcome.schedule != result.initial_schedule
        or initial_outcome.objective != result.initial_objective
        or initial_outcome.objective is None
    ):
        raise Experiment017MaskedCertificationError(
            "initial II repack differs from independent exact replay"
        )

    incumbent_state = "II"
    incumbent_schedule = result.initial_schedule
    incumbent_objective = result.initial_objective
    seen_states = {incumbent_objective.canonical_state_bytes}
    expected_stop_reason = "candidate-portfolio-local-optimum"
    iteration = 1

    while True:
        if step_cursor >= spec.max_descent_steps:
            expected_stop_reason = "descent-step-cap"
            break
        drafts: list[tuple[MaskedTrial, MaskedGateEvent, bool]] = []
        cap_reached = False
        fixed_tree_solver_cap_reached = False
        for identity in _expected_identities(
            incumbent_state,
            move_arm=spec.move_arm,
        ):
            request = request_for_state(
                initial_schedule=result.initial_schedule,
                spec=spec,
                exact_state_id=identity.to_state,
            )
            try:
                trial, event = consume(identity, iteration=iteration)
            except MaskedGateCandidateSolveCap as error:
                if error.request_sha256 != gate_request_sha256(request):
                    raise Experiment017MaskedCertificationError(
                        "replayed solve cap bound a different request"
                    ) from error
                cap_reached = True
                break
            objective = event.outcome.objective
            duplicate = (
                objective is not None and objective.canonical_state_bytes in seen_states
            )
            if objective is not None and not duplicate:
                seen_states.add(objective.canonical_state_bytes)
            drafts.append((trial, event, duplicate))
            if event.outcome.status == "capped":
                fixed_tree_solver_cap_reached = True
                break

        improving = (
            []
            if cap_reached or fixed_tree_solver_cap_reached
            else [
                index
                for index, (_trial, event, duplicate) in enumerate(drafts)
                if (
                    event.outcome.objective is not None
                    and not duplicate
                    and event.outcome.objective.selection_tuple
                    < incumbent_objective.selection_tuple
                )
            ]
        )
        selected_index = (
            min(
                improving,
                key=lambda index: drafts[index][1].outcome.objective.selection_tuple,
            )
            if improving
            else None
        )
        selected_attempt: int | None = None
        selected_event: MaskedGateEvent | None = None
        selected_identity: MaskedCandidateIdentity | None = None
        for local_index, (trial, event, duplicate) in enumerate(drafts):
            objective = event.outcome.objective
            if event.outcome.status != "optimal":
                expected_disposition = f"solver-{event.outcome.status}"
            elif cap_reached:
                expected_disposition = "cap-incomplete-group"
            elif fixed_tree_solver_cap_reached:
                expected_disposition = "fixed-tree-solver-cap-incomplete-group"
            elif duplicate:
                expected_disposition = "duplicate-state"
            elif objective is None:
                raise Experiment017MaskedCertificationError(
                    "optimal replayed candidate lacks an objective"
                )
            elif objective.selection_tuple >= incumbent_objective.selection_tuple:
                expected_disposition = "not-improving"
            elif local_index == selected_index:
                expected_disposition = "accepted"
                selected_attempt = trial.attempt_index
                selected_event = event
                selected_identity = trial.identity
            else:
                expected_disposition = "dominated"
            if trial.disposition != expected_disposition:
                raise Experiment017MaskedCertificationError(
                    "candidate disposition differs from independent strict "
                    f"selection at attempt {trial.attempt_index}"
                )

        if selected_index is not None:
            if (
                selected_attempt is None
                or selected_event is None
                or selected_identity is None
                or selected_event.outcome.schedule is None
                or selected_event.outcome.objective is None
            ):
                raise Experiment017MaskedCertificationError(
                    "selected replay candidate lacks complete custody"
                )
            expected_step = MaskedDescentStep(
                iteration=iteration,
                accepted_attempt_index=selected_attempt,
                before_state=incumbent_state,
                after_state=selected_identity.to_state,
                before_schedule_sha256=schedule_sha256(incumbent_schedule),
                after_schedule_sha256=schedule_sha256(selected_event.outcome.schedule),
                before_objective=incumbent_objective,
                after_objective=selected_event.outcome.objective,
            )
            if (
                step_cursor >= len(result.descent_steps)
                or result.descent_steps[step_cursor] != expected_step
            ):
                raise Experiment017MaskedCertificationError(
                    "descent step differs from independently selected candidate"
                )
            step_cursor += 1
            incumbent_state = selected_identity.to_state
            incumbent_schedule = selected_event.outcome.schedule
            incumbent_objective = selected_event.outcome.objective

        if cap_reached:
            expected_stop_reason = "candidate-solve-cap"
            break
        if fixed_tree_solver_cap_reached:
            expected_stop_reason = "fixed-tree-solver-cap"
            break
        if selected_index is None:
            expected_stop_reason = "candidate-portfolio-local-optimum"
            break
        iteration += 1

    replay_audit = MaskedGateAudit(
        spec_sha256=spec_digest,
        max_candidate_solves=spec.max_candidate_solves,
        events=tuple(replay_events),
        cap_request=replay_cap_request,
        candidate_solve_count=len(replay_cache),
    )
    if (
        trial_cursor != len(result.trials)
        or trial_cursor != len(result.gate_events)
        or step_cursor != len(result.descent_steps)
    ):
        raise Experiment017MaskedCertificationError(
            "masked result contains extra, duplicate, or trailing candidates"
        )
    if result.gate_audit != replay_audit:
        raise Experiment017MaskedCertificationError(
            "gate-owned cache/cap/call audit differs from exact replay"
        )
    if (
        result.stop_reason != expected_stop_reason
        or result.final_state != incumbent_state
        or result.final_schedule != incumbent_schedule
        or result.final_objective != incumbent_objective
        or result.candidate_solve_count != replay_audit.candidate_solve_count
        or result.gate_audit_sha256 != gate_audit_sha256(replay_audit)
    ):
        raise Experiment017MaskedCertificationError(
            "masked final state or termination differs from independent replay"
        )

    sequence_digest = sha256_record(
        {
            "schema": SEQUENCE_SCHEMA,
            "spec_sha256": spec_digest,
            "trials": sequence,
            "version": SCHEMA_VERSION,
        }
    )
    return Experiment017MaskedCertificate(
        result_sha256=masked_result_sha256(result),
        spec_sha256=spec_digest,
        execution_source_closure_sha256=expected_closure,
        gate_identity_sha256=expected_gate_identity,
        gate_audit_sha256=gate_audit_sha256(replay_audit),
        certified_sequence_sha256=sequence_digest,
        trial_count=len(result.trials),
        candidate_solve_count=result.candidate_solve_count,
        descent_step_count=len(result.descent_steps),
        final_state=result.final_state,
        stop_reason=result.stop_reason,
        exact_gate_outcomes_replayed=True,
        gate_cache_cap_and_call_audit_replayed=True,
        candidate_sequence_replayed=True,
        strict_selection_and_termination_replayed=True,
        evidence_eligible=False,
        _mint_token=_CERTIFICATE_MINT_TOKEN,
    )


__all__ = [
    "CERTIFICATE_SCHEMA",
    "Experiment017MaskedCertificate",
    "Experiment017MaskedCertificationError",
    "certificate_record",
    "certificate_sha256",
    "certify_experiment017_masked_result",
]
