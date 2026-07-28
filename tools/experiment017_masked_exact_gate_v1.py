#!/usr/bin/env python3
"""Production exact fixed-tree gate for Experiment 017 Protocol M.

The gate owns solver invocation, request caching, candidate-solve-cap
admission, and one immutable event for every admitted call.  It contains no
candidate enumeration, descent, selection, certification, file access, or
command-line path.  The independent certifier deliberately does not import
this module.
"""

from __future__ import annotations

from typing import Final

from tools.experiment017_masked_contract_v1 import (
    Experiment017MaskedSpec,
    MaskedGateAudit,
    MaskedGateCandidateSolveCap,
    MaskedGateEvent,
    MaskedGateOutcome,
    MaskedGateRequest,
    canonical_json_bytes,
    fixed_tree_sha256,
    gate_limits_record,
    gate_request_sha256,
    masked_spec_sha256,
    request_for_state,
    sha256_record,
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
GATE_IDENTITY_SCHEMA: Final = (
    "waferqeq.experiment017-exact-masked-independent-gate-identity"
)
GATE_RECEIPT_SCHEMA: Final = "waferqeq.experiment017-exact-masked-gate-receipt"


class Experiment017MaskedExactGateError(ValueError):
    """Raised when the production exact gate fails closed."""


def exact_gate_identity_record() -> dict[str, object]:
    return {
        "cache_key": "canonical-masked-gate-request-sha256-v1",
        "candidate_solve_cap": (
            "first-unseen-request-is-bound-and-rejected-at-exact-cap-v1"
        ),
        "event_policy": "one-contiguous-event-per-admitted-call-v1",
        "fixed_tree_solver": (
            "waferqeq_compiler.lexicographic_fixed_tree."
            "solve_fixed_tree_lexicographic_exhaustive"
        ),
        "objective_replay": ("waferqeq_compiler.a2_objective.evaluate_a2_objective"),
        "schema": GATE_IDENTITY_SCHEMA,
        "version": SCHEMA_VERSION,
    }


def exact_gate_identity_sha256() -> str:
    return sha256_record(exact_gate_identity_record())


def _gate_receipt_record(
    *,
    spec: Experiment017MaskedSpec,
    request: MaskedGateRequest,
    solver_result_sha256: str,
    status: str,
    schedule: ScheduleIR | None,
    objective: A2Objective | None,
) -> dict[str, object]:
    return {
        "gate_identity_sha256": exact_gate_identity_sha256(),
        "objective_sha256": (
            objective_sha256(objective) if objective is not None else None
        ),
        "request_sha256": gate_request_sha256(request),
        "schedule_sha256": (
            schedule_sha256(schedule) if schedule is not None else None
        ),
        "schema": GATE_RECEIPT_SCHEMA,
        "solver_result_sha256": solver_result_sha256,
        "spec_sha256": masked_spec_sha256(spec),
        "status": status,
        "version": SCHEMA_VERSION,
    }


class Experiment017ExactMaskedGate:
    """Exact solver/cache/cap owner injected into the masked producer."""

    def __init__(
        self,
        *,
        initial_schedule: ScheduleIR,
        profile: AbstractProfile,
        spec: Experiment017MaskedSpec,
    ) -> None:
        if type(initial_schedule) is not ScheduleIR:
            raise TypeError("initial_schedule must be exactly ScheduleIR")
        if type(profile) is not AbstractProfile:
            raise TypeError("profile must be exactly AbstractProfile")
        if type(spec) is not Experiment017MaskedSpec:
            raise TypeError("spec must be exactly Experiment017MaskedSpec")
        ScheduleIR.__post_init__(initial_schedule)
        AbstractProfile.__post_init__(profile)
        Experiment017MaskedSpec.__post_init__(spec)
        if spec.gate_identity_sha256 != exact_gate_identity_sha256():
            raise Experiment017MaskedExactGateError(
                "masked spec is bound to a different exact gate identity"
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
            raise Experiment017MaskedExactGateError(
                "exact gate context differs from the source-bound spec"
            )
        self._initial_schedule = initial_schedule
        self._profile = profile
        self._spec = spec
        self._options = FixedTreeExhaustiveOptions(
            **gate_limits_record(spec.fixed_tree_gate_limits)
        )
        self._cache: dict[str, MaskedGateOutcome] = {}
        self._events: list[MaskedGateEvent] = []
        self._cap_request: MaskedGateRequest | None = None

    def _validate_request(self, request: MaskedGateRequest) -> None:
        if type(request) is not MaskedGateRequest:
            raise TypeError("request must be exactly MaskedGateRequest")
        MaskedGateRequest.__post_init__(request)
        expected = request_for_state(
            initial_schedule=self._initial_schedule,
            spec=self._spec,
            exact_state_id=request.state_id,
        )
        if request != expected:
            raise Experiment017MaskedExactGateError(
                "request is not the exact source-bound activation state"
            )

    def _solve(self, request: MaskedGateRequest) -> MaskedGateOutcome:
        solved = solve_fixed_tree_lexicographic_exhaustive(
            self._initial_schedule.workload,
            request.candidate_trees,
            self._profile,
            options=self._options,
        )
        solver_record = exhaustive_lexicographic_result_record(solved)
        solver_record_bytes = canonical_json_bytes(solver_record)
        solver_digest = exhaustive_lexicographic_result_sha256(solved)
        schedule = solved.schedule
        objective = (
            evaluate_a2_objective(
                schedule,
                profile=self._profile,
            ).objective
            if schedule is not None
            else None
        )
        if solved.status == "optimal" and (
            schedule is None
            or objective is None
            or schedule.workload != self._initial_schedule.workload
            or schedule.trees != request.candidate_trees
        ):
            raise Experiment017MaskedExactGateError(
                "exact solver changed the fixed workload or trees"
            )
        receipt = _gate_receipt_record(
            spec=self._spec,
            request=request,
            solver_result_sha256=solver_digest,
            status=solved.status,
            schedule=schedule,
            objective=objective,
        )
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

    def evaluate(self, request: MaskedGateRequest) -> MaskedGateEvent:
        self._validate_request(request)
        if self._cap_request is not None:
            raise Experiment017MaskedExactGateError(
                "gate received a call after binding its cap request"
            )
        request_digest = gate_request_sha256(request)
        outcome = self._cache.get(request_digest)
        solver_invoked = outcome is None
        if solver_invoked:
            if len(self._cache) >= self._spec.max_candidate_solves:
                self._cap_request = request
                raise MaskedGateCandidateSolveCap(request_digest)
            outcome = self._solve(request)
            self._cache[request_digest] = outcome
        assert outcome is not None
        event = MaskedGateEvent(
            event_index=len(self._events),
            request=request,
            outcome=outcome,
            solver_invoked=solver_invoked,
        )
        self._events.append(event)
        return event

    def snapshot(self) -> MaskedGateAudit:
        return MaskedGateAudit(
            spec_sha256=masked_spec_sha256(self._spec),
            max_candidate_solves=self._spec.max_candidate_solves,
            events=tuple(self._events),
            cap_request=self._cap_request,
            candidate_solve_count=len(self._cache),
        )


__all__ = [
    "Experiment017ExactMaskedGate",
    "Experiment017MaskedExactGateError",
    "exact_gate_identity_record",
    "exact_gate_identity_sha256",
]
