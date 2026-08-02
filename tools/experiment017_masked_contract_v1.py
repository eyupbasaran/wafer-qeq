"""Neutral contract for the Experiment 017 exact masked optimizer.

The contract owns immutable inputs, gate requests and responses, and the
producer transcript.  It deliberately does not import the A2 joint optimizer,
an exact solver, or a certifier.  A producer and an independent certifier may
therefore share byte-level schemas without sharing search logic.
"""

from __future__ import annotations

from dataclasses import dataclass
import hashlib
import json
from typing import Final, Protocol, runtime_checkable

from waferqeq_compiler.a2_objective import (
    A2Objective,
    objective_record,
    objective_sha256,
)
from waferqeq_compiler.ir import (
    MulticastTree,
    ScheduleIR,
    WorkloadIR,
    schedule_record,
    schedule_sha256,
    workload_sha256,
)


SCHEMA_VERSION: Final = 1
SPEC_SCHEMA: Final = "waferqeq.experiment017-exact-masked-spec"
GATE_REQUEST_SCHEMA: Final = "waferqeq.experiment017-exact-masked-gate-request"
GATE_OUTCOME_SCHEMA: Final = "waferqeq.experiment017-exact-masked-gate-outcome"
GATE_RECEIPT_SCHEMA: Final = "waferqeq.experiment017-exact-masked-gate-receipt"
GATE_EVENT_SCHEMA: Final = "waferqeq.experiment017-exact-masked-gate-event"
RESULT_SCHEMA: Final = "waferqeq.experiment017-exact-masked-result"

STATE_ORDER: Final = ("II", "X0I1", "I0A1", "X0A1")
CONDITIONS: Final = ("main-A0", "sham-S0")
MOVE_ARMS: Final = ("A1", "A2")
ROLE0_FAMILY_ID: Final = "experiment017-masked-role0-intervention-v1"
ROLE1_FAMILY_ID: Final = "experiment017-masked-role1-common-a1-v1"
CANDIDATE_POLICY: Final = "exact-fixed-target-activation-no-legacy-no-reversion-v1"
SELECTION_RULE: Final = "complete-group-best-strict-a2-selection-tuple-v1"
STOP_REASONS: Final = (
    "candidate-solve-cap",
    "candidate-portfolio-local-optimum",
    "descent-step-cap",
    "fixed-tree-solver-cap",
)
GATE_STATUSES: Final = ("optimal", "capped", "infeasible")
OPTIMAL_DISPOSITIONS: Final = (
    "accepted",
    "cap-incomplete-group",
    "dominated",
    "duplicate-state",
    "fixed-tree-solver-cap-incomplete-group",
    "not-improving",
)

_STATE_BITS: Final = {
    "II": (False, False),
    "X0I1": (True, False),
    "I0A1": (False, True),
    "X0A1": (True, True),
}


class Experiment017MaskedContractError(ValueError):
    """Raised when an exact masked contract object fails closed."""


class MaskedGateCandidateSolveCap(Experiment017MaskedContractError):
    """Raised after a gate binds the first unseen request at its cap."""

    def __init__(self, request_sha256: str) -> None:
        self.request_sha256 = _require_sha256("cap request_sha256", request_sha256)
        super().__init__(
            "exact masked gate reached its candidate-solve cap at "
            f"{self.request_sha256}"
        )


def canonical_json_bytes(value: object) -> bytes:
    """Encode canonical ASCII JSON used by every contract digest."""

    try:
        return json.dumps(
            value,
            allow_nan=False,
            ensure_ascii=True,
            separators=(",", ":"),
            sort_keys=True,
        ).encode("ascii")
    except (TypeError, ValueError) as error:
        raise Experiment017MaskedContractError(
            "contract value is not canonical JSON"
        ) from error


def sha256_record(value: object) -> str:
    return hashlib.sha256(canonical_json_bytes(value)).hexdigest()


def _require_canonical_record(
    name: str,
    value: object,
) -> dict[str, object]:
    if type(value) is not dict:
        raise TypeError(f"{name} must be exactly dict")
    canonical_json_bytes(value)

    def validate_json_tree(node: object, path: str) -> None:
        if node is None or type(node) in (bool, int, str):
            return
        if type(node) is list:
            for index, item in enumerate(node):
                validate_json_tree(item, f"{path}[{index}]")
            return
        if type(node) is dict:
            for key, item in node.items():
                if type(key) is not str:
                    raise Experiment017MaskedContractError(
                        f"{path} contains a non-string key"
                    )
                validate_json_tree(item, f"{path}.{key}")
            return
        raise Experiment017MaskedContractError(
            f"{path} contains a non-canonical JSON value"
        )

    validate_json_tree(value, name)
    return value


def _decode_canonical_record_bytes(
    name: str,
    value: object,
) -> dict[str, object]:
    if type(value) is not bytes:
        raise TypeError(f"{name} must be exactly bytes")
    try:
        encoded = value.decode("ascii")
    except UnicodeDecodeError as error:
        raise Experiment017MaskedContractError(
            f"{name} must contain ASCII JSON"
        ) from error

    def reject_duplicate_keys(
        pairs: list[tuple[str, object]],
    ) -> dict[str, object]:
        decoded: dict[str, object] = {}
        for key, item in pairs:
            if key in decoded:
                raise Experiment017MaskedContractError(
                    f"{name} contains a duplicate JSON key"
                )
            decoded[key] = item
        return decoded

    def reject_nonfinite_constant(token: str) -> object:
        raise Experiment017MaskedContractError(
            f"{name} contains non-finite JSON constant {token}"
        )

    try:
        decoded = json.loads(
            encoded,
            object_pairs_hook=reject_duplicate_keys,
            parse_constant=reject_nonfinite_constant,
        )
    except json.JSONDecodeError as error:
        raise Experiment017MaskedContractError(f"{name} is not valid JSON") from error
    record = _require_canonical_record(name, decoded)
    if canonical_json_bytes(record) != value:
        raise Experiment017MaskedContractError(
            f"{name} is not exact canonical ASCII JSON"
        )
    return record


def _require_sha256(name: str, value: object) -> str:
    if (
        type(value) is not str
        or len(value) != 64
        or any(character not in "0123456789abcdef" for character in value)
    ):
        raise Experiment017MaskedContractError(
            f"{name} must be a lowercase SHA-256 digest"
        )
    return value


def _require_positive(name: str, value: object) -> int:
    if type(value) is not int or value <= 0:
        raise Experiment017MaskedContractError(f"{name} must be a positive integer")
    return value


def tree_record(tree: MulticastTree) -> dict[str, object]:
    if type(tree) is not MulticastTree:
        raise TypeError("tree must be exactly a MulticastTree")
    MulticastTree.__post_init__(tree)
    return {
        "edges": [list(edge) for edge in tree.edges],
        "root_pe": tree.root_pe,
        "terminal_pes": list(tree.terminal_pes),
        "value_id": tree.value_id,
    }


def tree_sha256(tree: MulticastTree) -> str:
    return sha256_record(tree_record(tree))


def fixed_tree_sha256(
    workload: WorkloadIR,
    trees: tuple[MulticastTree, ...],
) -> str:
    """Digest fixed trees without importing the exact-solver module."""

    if type(workload) is not WorkloadIR:
        raise TypeError("workload must be exactly WorkloadIR")
    WorkloadIR.__post_init__(workload)
    if (
        type(trees) is not tuple
        or not trees
        or not all(type(tree) is MulticastTree for tree in trees)
    ):
        raise TypeError("trees must be a nonempty MulticastTree tuple")
    return sha256_record(
        {
            "schema": "waferqeq.fixed-multicast-trees",
            "trees": [tree_record(tree) for tree in trees],
            "version": 1,
            "workload_sha256": workload_sha256(workload),
        }
    )


def state_bits(state_id: str) -> tuple[bool, bool]:
    try:
        return _STATE_BITS[state_id]
    except (KeyError, TypeError) as error:
        raise Experiment017MaskedContractError(
            "unknown exact masked activation state"
        ) from error


def state_id(role0_active: bool, role1_active: bool) -> str:
    if type(role0_active) is not bool or type(role1_active) is not bool:
        raise TypeError("activation bits must be exactly bool")
    for name, bits in _STATE_BITS.items():
        if bits == (role0_active, role1_active):
            return name
    raise AssertionError("complete two-bit state map is inconsistent")


@dataclass(frozen=True, slots=True)
class MaskedFixedTreeGateLimits:
    """Exact fixed-tree gate limits retained without importing a solver."""

    max_epoch_action_combinations: int
    max_events: int
    max_layer_states: int
    max_slot_subsets_per_state: int

    def __post_init__(self) -> None:
        for name in (
            "max_epoch_action_combinations",
            "max_events",
            "max_layer_states",
            "max_slot_subsets_per_state",
        ):
            _require_positive(name, getattr(self, name))


def gate_limits_record(
    limits: MaskedFixedTreeGateLimits,
) -> dict[str, int]:
    if type(limits) is not MaskedFixedTreeGateLimits:
        raise TypeError("limits must be exactly MaskedFixedTreeGateLimits")
    MaskedFixedTreeGateLimits.__post_init__(limits)
    return {
        "max_epoch_action_combinations": (limits.max_epoch_action_combinations),
        "max_events": limits.max_events,
        "max_layer_states": limits.max_layer_states,
        "max_slot_subsets_per_state": (limits.max_slot_subsets_per_state),
    }


@dataclass(frozen=True, slots=True)
class Experiment017MaskedSpec:
    """One source-bound exact A0-or-S0 versus common-A1 search contract."""

    condition: str
    move_arm: str
    protocol_file_sha256: str
    protocol_sha256: str
    masked_plan_sha256: str
    plan_cell_sha256: str
    masked_context_sha256: str
    execution_source_closure_sha256: str
    gate_identity_sha256: str
    workload_sha256: str
    initial_schedule_sha256: str
    initial_fixed_tree_sha256: str
    initial_abstract_profile_sha256: str
    development_scope_sha256: str
    role0_target_tree: MulticastTree
    role0_target_tree_sha256: str
    role1_target_tree: MulticastTree
    role1_target_tree_sha256: str
    max_candidate_solves: int
    max_descent_steps: int
    fixed_tree_gate_limits: MaskedFixedTreeGateLimits

    def __post_init__(self) -> None:
        if type(self.condition) is not str or self.condition not in CONDITIONS:
            raise Experiment017MaskedContractError(
                "condition must be exact main-A0 or sham-S0"
            )
        if type(self.move_arm) is not str or self.move_arm not in MOVE_ARMS:
            raise Experiment017MaskedContractError("move_arm must be exact A1 or A2")
        for name in (
            "protocol_file_sha256",
            "protocol_sha256",
            "masked_plan_sha256",
            "plan_cell_sha256",
            "masked_context_sha256",
            "execution_source_closure_sha256",
            "gate_identity_sha256",
            "workload_sha256",
            "initial_schedule_sha256",
            "initial_fixed_tree_sha256",
            "initial_abstract_profile_sha256",
            "development_scope_sha256",
            "role0_target_tree_sha256",
            "role1_target_tree_sha256",
        ):
            _require_sha256(name, getattr(self, name))
        if (
            type(self.role0_target_tree) is not MulticastTree
            or type(self.role1_target_tree) is not MulticastTree
        ):
            raise TypeError("target trees must be exactly MulticastTree values")
        MulticastTree.__post_init__(self.role0_target_tree)
        MulticastTree.__post_init__(self.role1_target_tree)
        if self.role0_target_tree.value_id != 0 or self.role1_target_tree.value_id != 1:
            raise Experiment017MaskedContractError(
                "target trees must bind role 0 to value 0 and role 1 to value 1"
            )
        if (
            tree_sha256(self.role0_target_tree) != self.role0_target_tree_sha256
            or tree_sha256(self.role1_target_tree) != self.role1_target_tree_sha256
        ):
            raise Experiment017MaskedContractError(
                "target tree differs from its retained digest"
            )
        _require_positive("max_candidate_solves", self.max_candidate_solves)
        _require_positive("max_descent_steps", self.max_descent_steps)
        if type(self.fixed_tree_gate_limits) is not MaskedFixedTreeGateLimits:
            raise TypeError("fixed_tree_gate_limits must be MaskedFixedTreeGateLimits")
        MaskedFixedTreeGateLimits.__post_init__(self.fixed_tree_gate_limits)


def candidate_order(move_arm: str) -> tuple[str, ...]:
    if move_arm == "A1":
        terminal = "joint-move-disabled"
    elif move_arm == "A2":
        terminal = f"{ROLE0_FAMILY_ID}-plus-{ROLE1_FAMILY_ID}"
    else:
        raise Experiment017MaskedContractError("move_arm must be exact A1 or A2")
    return (
        "incumbent-II-repack",
        ROLE0_FAMILY_ID,
        ROLE1_FAMILY_ID,
        terminal,
    )


def masked_spec_record(
    spec: Experiment017MaskedSpec,
) -> dict[str, object]:
    if type(spec) is not Experiment017MaskedSpec:
        raise TypeError("spec must be exactly Experiment017MaskedSpec")
    Experiment017MaskedSpec.__post_init__(spec)
    return {
        "candidate_neighborhood": {
            "candidate_order": list(candidate_order(spec.move_arm)),
            "candidate_policy": CANDIDATE_POLICY,
            "family_ids": {
                "role0": ROLE0_FAMILY_ID,
                "role1": ROLE1_FAMILY_ID,
            },
            "selection_rule": SELECTION_RULE,
            "state_order": list(STATE_ORDER),
        },
        "condition": spec.condition,
        "development_scope_sha256": spec.development_scope_sha256,
        "execution_source_closure_sha256": (spec.execution_source_closure_sha256),
        "fixed_tree_gate_limits": gate_limits_record(spec.fixed_tree_gate_limits),
        "gate_identity_sha256": spec.gate_identity_sha256,
        "initial_abstract_profile_sha256": (spec.initial_abstract_profile_sha256),
        "initial_fixed_tree_sha256": spec.initial_fixed_tree_sha256,
        "initial_schedule_sha256": spec.initial_schedule_sha256,
        "masked_context_sha256": spec.masked_context_sha256,
        "masked_plan_sha256": spec.masked_plan_sha256,
        "max_candidate_solves": spec.max_candidate_solves,
        "max_descent_steps": spec.max_descent_steps,
        "move_arm": spec.move_arm,
        "plan_cell_sha256": spec.plan_cell_sha256,
        "protocol_file_sha256": spec.protocol_file_sha256,
        "protocol_sha256": spec.protocol_sha256,
        "role0_target_tree": tree_record(spec.role0_target_tree),
        "role0_target_tree_sha256": spec.role0_target_tree_sha256,
        "role1_target_tree": tree_record(spec.role1_target_tree),
        "role1_target_tree_sha256": spec.role1_target_tree_sha256,
        "schema": SPEC_SCHEMA,
        "version": SCHEMA_VERSION,
        "workload_sha256": spec.workload_sha256,
    }


def masked_spec_sha256(spec: Experiment017MaskedSpec) -> str:
    return sha256_record(masked_spec_record(spec))


def trees_for_state(
    *,
    initial_trees: tuple[MulticastTree, ...],
    spec: Experiment017MaskedSpec,
    exact_state_id: str,
) -> tuple[MulticastTree, ...]:
    """Return one of the four fixed activation states without synthesis."""

    if (
        type(initial_trees) is not tuple
        or len(initial_trees) != 2
        or not all(type(tree) is MulticastTree for tree in initial_trees)
    ):
        raise Experiment017MaskedContractError(
            "initial_trees must contain exact value-0 and value-1 trees"
        )
    if tuple(tree.value_id for tree in initial_trees) != (0, 1):
        raise Experiment017MaskedContractError(
            "initial trees are not aligned with values 0 and 1"
        )
    role0_active, role1_active = state_bits(exact_state_id)
    return (
        spec.role0_target_tree if role0_active else initial_trees[0],
        spec.role1_target_tree if role1_active else initial_trees[1],
    )


@dataclass(frozen=True, slots=True)
class MaskedCandidateIdentity:
    """One monotone activation from the current four-state incumbent."""

    from_state: str
    to_state: str
    phase: str
    family_id: str
    secondary_family_id: str | None = None

    def __post_init__(self) -> None:
        before = state_bits(self.from_state)
        after = state_bits(self.to_state)
        if any(old and not new for old, new in zip(before, after, strict=True)):
            raise Experiment017MaskedContractError(
                "masked candidate identity cannot revert an activation"
            )
        changed = tuple(
            index
            for index, (old, new) in enumerate(zip(before, after, strict=True))
            if old != new
        )
        if self.phase == "incumbent-repack":
            valid = (
                self.from_state == "II"
                and self.to_state == "II"
                and changed == ()
                and self.family_id == "incumbent"
                and self.secondary_family_id is None
            )
        elif self.phase == "one-value-reroute":
            expected_family = ROLE0_FAMILY_ID if changed == (0,) else ROLE1_FAMILY_ID
            valid = (
                changed in {(0,), (1,)}
                and self.family_id == expected_family
                and self.secondary_family_id is None
            )
        elif self.phase == "two-value-reroute":
            valid = (
                changed == (0, 1)
                and before == (False, False)
                and self.family_id == ROLE0_FAMILY_ID
                and self.secondary_family_id == ROLE1_FAMILY_ID
            )
        else:
            valid = False
        if not valid:
            raise Experiment017MaskedContractError(
                "masked candidate identity violates exact activation semantics"
            )


def candidate_identity_record(
    identity: MaskedCandidateIdentity,
) -> dict[str, object]:
    if type(identity) is not MaskedCandidateIdentity:
        raise TypeError("identity must be exactly MaskedCandidateIdentity")
    MaskedCandidateIdentity.__post_init__(identity)
    return {
        "family_id": identity.family_id,
        "from_state": identity.from_state,
        "phase": identity.phase,
        "secondary_family_id": identity.secondary_family_id,
        "to_state": identity.to_state,
    }


@dataclass(frozen=True, slots=True)
class MaskedGateRequest:
    """An iteration-independent exact fixed-tree query."""

    spec_sha256: str
    state_id: str
    candidate_trees: tuple[MulticastTree, ...]
    fixed_tree_sha256: str

    def __post_init__(self) -> None:
        _require_sha256("spec_sha256", self.spec_sha256)
        state_bits(self.state_id)
        if (
            type(self.candidate_trees) is not tuple
            or len(self.candidate_trees) != 2
            or not all(type(tree) is MulticastTree for tree in self.candidate_trees)
        ):
            raise Experiment017MaskedContractError(
                "gate request must contain exactly two multicast trees"
            )
        if tuple(tree.value_id for tree in self.candidate_trees) != (0, 1):
            raise Experiment017MaskedContractError(
                "gate request trees are not aligned with values 0 and 1"
            )
        _require_sha256("fixed_tree_sha256", self.fixed_tree_sha256)


def gate_request_record(
    request: MaskedGateRequest,
) -> dict[str, object]:
    if type(request) is not MaskedGateRequest:
        raise TypeError("request must be exactly MaskedGateRequest")
    MaskedGateRequest.__post_init__(request)
    return {
        "candidate_trees": [tree_record(tree) for tree in request.candidate_trees],
        "fixed_tree_sha256": request.fixed_tree_sha256,
        "schema": GATE_REQUEST_SCHEMA,
        "spec_sha256": request.spec_sha256,
        "state_id": request.state_id,
        "version": SCHEMA_VERSION,
    }


def gate_request_sha256(request: MaskedGateRequest) -> str:
    return sha256_record(gate_request_record(request))


@dataclass(frozen=True, slots=True)
class MaskedGateOutcome:
    """One immutable gate response with full replayable solver evidence."""

    request_sha256: str
    status: str
    solver_result_record_bytes: bytes
    solver_result_sha256: str
    gate_receipt_record_bytes: bytes
    gate_receipt_sha256: str
    schedule: ScheduleIR | None
    objective: A2Objective | None

    def __post_init__(self) -> None:
        _require_sha256("request_sha256", self.request_sha256)
        if type(self.status) is not str or self.status not in GATE_STATUSES:
            raise Experiment017MaskedContractError(
                "gate status must be optimal, capped, or infeasible"
            )
        solver_record = _decode_canonical_record_bytes(
            "solver_result_record_bytes",
            self.solver_result_record_bytes,
        )
        receipt = _decode_canonical_record_bytes(
            "gate_receipt_record_bytes",
            self.gate_receipt_record_bytes,
        )
        _require_sha256("solver_result_sha256", self.solver_result_sha256)
        _require_sha256("gate_receipt_sha256", self.gate_receipt_sha256)
        if (
            hashlib.sha256(self.solver_result_record_bytes).hexdigest()
            != self.solver_result_sha256
        ):
            raise Experiment017MaskedContractError(
                "solver-result bytes digest differs from retained hash"
            )
        if (
            hashlib.sha256(self.gate_receipt_record_bytes).hexdigest()
            != self.gate_receipt_sha256
        ):
            raise Experiment017MaskedContractError(
                "gate-receipt bytes digest differs from retained hash"
            )
        expected_receipt_keys = {
            "gate_identity_sha256",
            "objective_sha256",
            "request_sha256",
            "schedule_sha256",
            "schema",
            "solver_result_sha256",
            "spec_sha256",
            "status",
            "version",
        }
        if set(receipt) != expected_receipt_keys:
            raise Experiment017MaskedContractError(
                "gate receipt has an unexpected exact key set"
            )
        if (
            type(receipt["schema"]) is not str
            or receipt["schema"] != GATE_RECEIPT_SCHEMA
            or type(receipt["version"]) is not int
            or receipt["version"] != SCHEMA_VERSION
        ):
            raise Experiment017MaskedContractError(
                "gate receipt schema or version changed"
            )
        _require_sha256(
            "receipt gate_identity_sha256",
            receipt["gate_identity_sha256"],
        )
        _require_sha256("receipt spec_sha256", receipt["spec_sha256"])
        if self.status == "optimal":
            if (
                type(self.schedule) is not ScheduleIR
                or type(self.objective) is not A2Objective
            ):
                raise Experiment017MaskedContractError(
                    "optimal gate outcome requires exact schedule and objective"
                )
            ScheduleIR.__post_init__(self.schedule)
            A2Objective.__post_init__(self.objective)
        elif self.schedule is not None or self.objective is not None:
            raise Experiment017MaskedContractError(
                "nonoptimal gate outcome cannot retain schedule or objective"
            )
        expected_schedule_sha256 = (
            schedule_sha256(self.schedule) if self.schedule is not None else None
        )
        expected_objective_sha256 = (
            objective_sha256(self.objective) if self.objective is not None else None
        )
        if (
            receipt["request_sha256"] != self.request_sha256
            or receipt["solver_result_sha256"] != self.solver_result_sha256
            or receipt["status"] != self.status
            or receipt["schedule_sha256"] != expected_schedule_sha256
            or receipt["objective_sha256"] != expected_objective_sha256
            or solver_record.get("status") != self.status
            or solver_record.get("schedule_sha256") != expected_schedule_sha256
        ):
            raise Experiment017MaskedContractError(
                "gate receipt differs from its retained outcome"
            )


def gate_outcome_record(
    outcome: MaskedGateOutcome,
) -> dict[str, object]:
    if type(outcome) is not MaskedGateOutcome:
        raise TypeError("outcome must be exactly MaskedGateOutcome")
    MaskedGateOutcome.__post_init__(outcome)
    return {
        "gate_receipt_record": _decode_canonical_record_bytes(
            "gate_receipt_record_bytes",
            outcome.gate_receipt_record_bytes,
        ),
        "gate_receipt_sha256": outcome.gate_receipt_sha256,
        "objective": (
            objective_record(outcome.objective)
            if outcome.objective is not None
            else None
        ),
        "objective_sha256": (
            objective_sha256(outcome.objective)
            if outcome.objective is not None
            else None
        ),
        "request_sha256": outcome.request_sha256,
        "schedule": (
            schedule_record(outcome.schedule) if outcome.schedule is not None else None
        ),
        "schedule_sha256": (
            schedule_sha256(outcome.schedule) if outcome.schedule is not None else None
        ),
        "schema": GATE_OUTCOME_SCHEMA,
        "solver_result_record": _decode_canonical_record_bytes(
            "solver_result_record_bytes",
            outcome.solver_result_record_bytes,
        ),
        "solver_result_sha256": outcome.solver_result_sha256,
        "status": outcome.status,
        "version": SCHEMA_VERSION,
    }


def gate_outcome_sha256(outcome: MaskedGateOutcome) -> str:
    return sha256_record(gate_outcome_record(outcome))


@runtime_checkable
class Experiment017MaskedGate(Protocol):
    """Injected owner of fixed-tree solving, caching, cap, and call audit."""

    def evaluate(self, request: MaskedGateRequest) -> MaskedGateEvent:
        """Return one event per admitted call, including cache replays."""

    def snapshot(self) -> MaskedGateAudit:
        """Return every event and the first cap-blocked request, if any."""


@dataclass(frozen=True, slots=True)
class MaskedGateEvent:
    """One admitted gate call and whether it invoked a new solve."""

    event_index: int
    request: MaskedGateRequest
    outcome: MaskedGateOutcome
    solver_invoked: bool

    def __post_init__(self) -> None:
        if type(self.event_index) is not int or self.event_index < 0:
            raise Experiment017MaskedContractError(
                "event_index must be a nonnegative integer"
            )
        if (
            type(self.request) is not MaskedGateRequest
            or type(self.outcome) is not MaskedGateOutcome
        ):
            raise TypeError("gate event request and outcome types changed")
        MaskedGateRequest.__post_init__(self.request)
        MaskedGateOutcome.__post_init__(self.outcome)
        if self.outcome.request_sha256 != gate_request_sha256(self.request):
            raise Experiment017MaskedContractError(
                "gate outcome is bound to a different request"
            )
        solver_record = _decode_canonical_record_bytes(
            "solver_result_record_bytes",
            self.outcome.solver_result_record_bytes,
        )
        receipt = _decode_canonical_record_bytes(
            "gate_receipt_record_bytes",
            self.outcome.gate_receipt_record_bytes,
        )
        solver_inputs = solver_record.get("inputs")
        expected_schedule_sha256 = (
            schedule_sha256(self.outcome.schedule)
            if self.outcome.schedule is not None
            else None
        )
        if (
            receipt["spec_sha256"] != self.request.spec_sha256
            or type(solver_inputs) is not dict
            or solver_inputs.get("trees_sha256") != self.request.fixed_tree_sha256
            or solver_record.get("status") != self.outcome.status
            or solver_record.get("schedule_sha256") != expected_schedule_sha256
        ):
            raise Experiment017MaskedContractError(
                "solver evidence or gate receipt differs from its request"
            )
        if type(self.solver_invoked) is not bool:
            raise TypeError("solver_invoked must be exactly bool")


def gate_event_record(event: MaskedGateEvent) -> dict[str, object]:
    if type(event) is not MaskedGateEvent:
        raise TypeError("event must be exactly MaskedGateEvent")
    MaskedGateEvent.__post_init__(event)
    return {
        "event_index": event.event_index,
        "outcome": gate_outcome_record(event.outcome),
        "outcome_sha256": gate_outcome_sha256(event.outcome),
        "request": gate_request_record(event.request),
        "request_sha256": gate_request_sha256(event.request),
        "schema": GATE_EVENT_SCHEMA,
        "solver_invoked": event.solver_invoked,
        "version": SCHEMA_VERSION,
    }


def gate_event_sha256(event: MaskedGateEvent) -> str:
    return sha256_record(gate_event_record(event))


@dataclass(frozen=True, slots=True)
class MaskedGateAudit:
    """Gate-owned immutable transcript, cache proof, and cap boundary."""

    spec_sha256: str
    max_candidate_solves: int
    events: tuple[MaskedGateEvent, ...]
    cap_request: MaskedGateRequest | None
    candidate_solve_count: int

    def __post_init__(self) -> None:
        _require_sha256("spec_sha256", self.spec_sha256)
        _require_positive("max_candidate_solves", self.max_candidate_solves)
        if type(self.events) is not tuple or not all(
            type(event) is MaskedGateEvent for event in self.events
        ):
            raise TypeError("events must be a tuple of MaskedGateEvent values")
        for event in self.events:
            MaskedGateEvent.__post_init__(event)
        if tuple(event.event_index for event in self.events) != tuple(
            range(len(self.events))
        ):
            raise Experiment017MaskedContractError(
                "gate event indices are not contiguous from zero"
            )
        seen: dict[str, MaskedGateOutcome] = {}
        invoked_count = 0
        for event in self.events:
            if event.request.spec_sha256 != self.spec_sha256:
                raise Experiment017MaskedContractError(
                    "gate event belongs to a different masked spec"
                )
            request_digest = gate_request_sha256(event.request)
            expected_invoked = request_digest not in seen
            if event.solver_invoked is not expected_invoked:
                raise Experiment017MaskedContractError(
                    "gate cache invocation differs from first request"
                )
            if expected_invoked:
                seen[request_digest] = event.outcome
                invoked_count += 1
            elif seen[request_digest] != event.outcome:
                raise Experiment017MaskedContractError(
                    "gate cache replay changed the retained outcome"
                )
        if (
            type(self.candidate_solve_count) is not int
            or self.candidate_solve_count != invoked_count
            or invoked_count > self.max_candidate_solves
        ):
            raise Experiment017MaskedContractError(
                "gate solve count differs from invocation transcript/cap"
            )
        if self.cap_request is None:
            return
        if type(self.cap_request) is not MaskedGateRequest:
            raise TypeError("cap_request must be MaskedGateRequest or None")
        MaskedGateRequest.__post_init__(self.cap_request)
        cap_digest = gate_request_sha256(self.cap_request)
        if (
            self.cap_request.spec_sha256 != self.spec_sha256
            or cap_digest in seen
            or invoked_count != self.max_candidate_solves
        ):
            raise Experiment017MaskedContractError(
                "cap request is not the first unseen request at the exact cap"
            )


def gate_audit_record(audit: MaskedGateAudit) -> dict[str, object]:
    if type(audit) is not MaskedGateAudit:
        raise TypeError("audit must be exactly MaskedGateAudit")
    MaskedGateAudit.__post_init__(audit)
    return {
        "candidate_solve_count": audit.candidate_solve_count,
        "cap_request": (
            gate_request_record(audit.cap_request)
            if audit.cap_request is not None
            else None
        ),
        "cap_request_sha256": (
            gate_request_sha256(audit.cap_request)
            if audit.cap_request is not None
            else None
        ),
        "events": [gate_event_record(event) for event in audit.events],
        "max_candidate_solves": audit.max_candidate_solves,
        "schema": "waferqeq.experiment017-exact-masked-gate-audit",
        "spec_sha256": audit.spec_sha256,
        "version": SCHEMA_VERSION,
    }


def gate_audit_sha256(audit: MaskedGateAudit) -> str:
    return sha256_record(gate_audit_record(audit))


@dataclass(frozen=True, slots=True)
class MaskedTrial:
    """One attempted activation, including cache and gate provenance."""

    attempt_index: int
    iteration: int
    identity: MaskedCandidateIdentity
    request: MaskedGateRequest
    outcome: MaskedGateOutcome
    solver_invoked: bool
    gate_event_index: int
    gate_event_sha256: str
    disposition: str

    def __post_init__(self) -> None:
        for name in ("attempt_index", "iteration", "gate_event_index"):
            value = getattr(self, name)
            if type(value) is not int or value < 0:
                raise Experiment017MaskedContractError(
                    f"{name} must be a nonnegative integer"
                )
        if (
            type(self.identity) is not MaskedCandidateIdentity
            or type(self.request) is not MaskedGateRequest
            or type(self.outcome) is not MaskedGateOutcome
        ):
            raise TypeError("masked trial retained an invalid contract type")
        MaskedCandidateIdentity.__post_init__(self.identity)
        MaskedGateRequest.__post_init__(self.request)
        MaskedGateOutcome.__post_init__(self.outcome)
        if self.request.state_id != self.identity.to_state:
            raise Experiment017MaskedContractError(
                "trial identity and gate-request state differ"
            )
        if self.outcome.request_sha256 != gate_request_sha256(self.request):
            raise Experiment017MaskedContractError(
                "trial outcome is bound to a different request"
            )
        if type(self.solver_invoked) is not bool:
            raise TypeError("solver_invoked must be exactly bool")
        _require_sha256("gate_event_sha256", self.gate_event_sha256)
        if type(self.disposition) is not str:
            raise TypeError("disposition must be exactly str")
        if self.outcome.status == "optimal":
            if self.disposition not in OPTIMAL_DISPOSITIONS:
                raise Experiment017MaskedContractError(
                    "optimal trial has an invalid disposition"
                )
        elif self.disposition != f"solver-{self.outcome.status}":
            raise Experiment017MaskedContractError(
                "nonoptimal trial disposition differs from gate status"
            )


def masked_trial_record(trial: MaskedTrial) -> dict[str, object]:
    if type(trial) is not MaskedTrial:
        raise TypeError("trial must be exactly MaskedTrial")
    MaskedTrial.__post_init__(trial)
    return {
        "attempt_index": trial.attempt_index,
        "disposition": trial.disposition,
        "gate_event_index": trial.gate_event_index,
        "gate_event_sha256": trial.gate_event_sha256,
        "gate_outcome": gate_outcome_record(trial.outcome),
        "gate_outcome_sha256": gate_outcome_sha256(trial.outcome),
        "gate_request": gate_request_record(trial.request),
        "gate_request_sha256": gate_request_sha256(trial.request),
        "identity": candidate_identity_record(trial.identity),
        "iteration": trial.iteration,
        "solver_invoked": trial.solver_invoked,
    }


@dataclass(frozen=True, slots=True)
class MaskedDescentStep:
    """One strict accepted transition retained for independent replay."""

    iteration: int
    accepted_attempt_index: int
    before_state: str
    after_state: str
    before_schedule_sha256: str
    after_schedule_sha256: str
    before_objective: A2Objective
    after_objective: A2Objective

    def __post_init__(self) -> None:
        for name in ("iteration", "accepted_attempt_index"):
            value = getattr(self, name)
            if type(value) is not int or value < 0:
                raise Experiment017MaskedContractError(
                    f"{name} must be a nonnegative integer"
                )
        before_bits = state_bits(self.before_state)
        after_bits = state_bits(self.after_state)
        if (
            any(
                old and not new
                for old, new in zip(before_bits, after_bits, strict=True)
            )
            or before_bits == after_bits
        ):
            raise Experiment017MaskedContractError(
                "descent step is not a strict target activation"
            )
        _require_sha256("before_schedule_sha256", self.before_schedule_sha256)
        _require_sha256("after_schedule_sha256", self.after_schedule_sha256)
        if (
            type(self.before_objective) is not A2Objective
            or type(self.after_objective) is not A2Objective
        ):
            raise TypeError("descent objectives must be exactly A2Objective")
        A2Objective.__post_init__(self.before_objective)
        A2Objective.__post_init__(self.after_objective)
        if not (
            self.after_objective.selection_tuple < self.before_objective.selection_tuple
        ):
            raise Experiment017MaskedContractError(
                "accepted masked transition is not strict objective descent"
            )


def descent_step_record(step: MaskedDescentStep) -> dict[str, object]:
    if type(step) is not MaskedDescentStep:
        raise TypeError("step must be exactly MaskedDescentStep")
    MaskedDescentStep.__post_init__(step)
    return {
        "accepted_attempt_index": step.accepted_attempt_index,
        "after_objective": objective_record(step.after_objective),
        "after_schedule_sha256": step.after_schedule_sha256,
        "after_state": step.after_state,
        "before_objective": objective_record(step.before_objective),
        "before_schedule_sha256": step.before_schedule_sha256,
        "before_state": step.before_state,
        "iteration": step.iteration,
    }


@dataclass(frozen=True, slots=True)
class Experiment017MaskedResult:
    """Complete producer transcript bound to the gate-owned audit."""

    spec: Experiment017MaskedSpec
    initial_schedule: ScheduleIR
    initial_objective: A2Objective
    final_schedule: ScheduleIR
    final_objective: A2Objective
    final_state: str
    trials: tuple[MaskedTrial, ...]
    descent_steps: tuple[MaskedDescentStep, ...]
    gate_audit: MaskedGateAudit
    candidate_solve_count: int
    stop_reason: str
    gate_audit_sha256: str
    evidence_eligible: bool = False
    global_optimality_claimed: bool = False

    @property
    def gate_events(self) -> tuple[MaskedGateEvent, ...]:
        return self.gate_audit.events

    @property
    def cap_request(self) -> MaskedGateRequest | None:
        return self.gate_audit.cap_request

    def __post_init__(self) -> None:
        if type(self.spec) is not Experiment017MaskedSpec:
            raise TypeError("result spec must be Experiment017MaskedSpec")
        Experiment017MaskedSpec.__post_init__(self.spec)
        if (
            type(self.initial_schedule) is not ScheduleIR
            or type(self.final_schedule) is not ScheduleIR
            or type(self.initial_objective) is not A2Objective
            or type(self.final_objective) is not A2Objective
        ):
            raise TypeError("result schedules or objectives changed type")
        ScheduleIR.__post_init__(self.initial_schedule)
        ScheduleIR.__post_init__(self.final_schedule)
        A2Objective.__post_init__(self.initial_objective)
        A2Objective.__post_init__(self.final_objective)
        state_bits(self.final_state)
        if (
            type(self.trials) is not tuple
            or not self.trials
            or not all(type(trial) is MaskedTrial for trial in self.trials)
        ):
            raise TypeError("trials must be a nonempty MaskedTrial tuple")
        if type(self.descent_steps) is not tuple or not all(
            type(step) is MaskedDescentStep for step in self.descent_steps
        ):
            raise TypeError("descent_steps must be a MaskedDescentStep tuple")
        if type(self.gate_audit) is not MaskedGateAudit:
            raise TypeError("gate_audit must be exactly MaskedGateAudit")
        MaskedGateAudit.__post_init__(self.gate_audit)
        for trial in self.trials:
            MaskedTrial.__post_init__(trial)
        for step in self.descent_steps:
            MaskedDescentStep.__post_init__(step)
        if tuple(trial.attempt_index for trial in self.trials) != tuple(
            range(len(self.trials))
        ):
            raise Experiment017MaskedContractError(
                "trial attempt indices are not contiguous from zero"
            )
        if (
            self.gate_audit.spec_sha256 != masked_spec_sha256(self.spec)
            or self.gate_audit.max_candidate_solves != self.spec.max_candidate_solves
            or len(self.gate_audit.events) != len(self.trials)
        ):
            raise Experiment017MaskedContractError(
                "gate audit differs from result spec or trial denominator"
            )
        for trial, event in zip(self.trials, self.gate_audit.events, strict=True):
            if (
                trial.attempt_index != event.event_index
                or trial.gate_event_index != event.event_index
                or trial.gate_event_sha256 != gate_event_sha256(event)
                or trial.request != event.request
                or trial.outcome != event.outcome
                or trial.solver_invoked is not event.solver_invoked
            ):
                raise Experiment017MaskedContractError(
                    "trial is not the exact one-to-one gate event"
                )
        if (
            type(self.candidate_solve_count) is not int
            or self.candidate_solve_count != self.gate_audit.candidate_solve_count
        ):
            raise Experiment017MaskedContractError(
                "candidate solve count differs from gate-owned audit"
            )
        if len(self.descent_steps) > self.spec.max_descent_steps:
            raise Experiment017MaskedContractError(
                "descent-step count exceeds its retained cap"
            )
        if self.stop_reason not in STOP_REASONS:
            raise Experiment017MaskedContractError("unknown exact masked stop reason")
        if (self.stop_reason == "candidate-solve-cap") is (
            self.gate_audit.cap_request is None
        ):
            raise Experiment017MaskedContractError(
                "candidate-solve-cap differs from gate cap request"
            )
        if self.stop_reason == "fixed-tree-solver-cap":
            capped_indices = tuple(
                index
                for index, trial in enumerate(self.trials)
                if trial.outcome.status == "capped"
            )
            if capped_indices != (len(self.trials) - 1,):
                raise Experiment017MaskedContractError(
                    "fixed-tree-solver-cap must end at the first capped trial"
                )
            capped_iteration = self.trials[-1].iteration
            if any(
                step.iteration == capped_iteration for step in self.descent_steps
            ) or any(
                trial.iteration == capped_iteration
                and trial.outcome.status == "optimal"
                and trial.disposition != "fixed-tree-solver-cap-incomplete-group"
                for trial in self.trials
            ):
                raise Experiment017MaskedContractError(
                    "solver-capped incomplete group retained a descent claim"
                )
        elif any(trial.outcome.status == "capped" for trial in self.trials):
            raise Experiment017MaskedContractError(
                "capped gate outcome requires fixed-tree-solver-cap"
            )
        if (
            self.stop_reason == "descent-step-cap"
            and len(self.descent_steps) != self.spec.max_descent_steps
        ):
            raise Experiment017MaskedContractError(
                "descent-step-cap does not equal retained cap"
            )
        _require_sha256("gate_audit_sha256", self.gate_audit_sha256)
        if self.gate_audit_sha256 != gate_audit_sha256(self.gate_audit):
            raise Experiment017MaskedContractError(
                "gate audit digest differs from gate-owned transcript"
            )
        if (
            schedule_sha256(self.initial_schedule) != self.spec.initial_schedule_sha256
            or workload_sha256(self.initial_schedule.workload)
            != self.spec.workload_sha256
            or self.final_schedule.workload != self.initial_schedule.workload
        ):
            raise Experiment017MaskedContractError(
                "result schedule binding differs from exact masked spec"
            )
        if self.evidence_eligible is not False:
            raise Experiment017MaskedContractError(
                "local masked producer result cannot be evidence eligible"
            )
        if self.global_optimality_claimed is not False:
            raise Experiment017MaskedContractError(
                "four-state producer cannot claim global optimality"
            )


def masked_result_record(
    result: Experiment017MaskedResult,
) -> dict[str, object]:
    if type(result) is not Experiment017MaskedResult:
        raise TypeError("result must be exactly Experiment017MaskedResult")
    Experiment017MaskedResult.__post_init__(result)
    return {
        "candidate_solve_count": result.candidate_solve_count,
        "claim_boundary": {
            "candidate_policy": CANDIDATE_POLICY,
            "evidence_eligible": result.evidence_eligible,
            "global_optimality_claimed": result.global_optimality_claimed,
            "legacy_candidate_generation_used": False,
            "route_synthesis_used": False,
        },
        "descent_steps": [descent_step_record(step) for step in result.descent_steps],
        "final_objective": objective_record(result.final_objective),
        "final_schedule_sha256": schedule_sha256(result.final_schedule),
        "final_state": result.final_state,
        "gate_audit": gate_audit_record(result.gate_audit),
        "gate_audit_sha256": result.gate_audit_sha256,
        "initial_objective": objective_record(result.initial_objective),
        "initial_schedule_sha256": schedule_sha256(result.initial_schedule),
        "schema": RESULT_SCHEMA,
        "spec": masked_spec_record(result.spec),
        "spec_sha256": masked_spec_sha256(result.spec),
        "stop_reason": result.stop_reason,
        "trials": [masked_trial_record(trial) for trial in result.trials],
        "version": SCHEMA_VERSION,
    }


def masked_result_sha256(result: Experiment017MaskedResult) -> str:
    return sha256_record(masked_result_record(result))


def request_for_state(
    *,
    initial_schedule: ScheduleIR,
    spec: Experiment017MaskedSpec,
    exact_state_id: str,
) -> MaskedGateRequest:
    """Construct the exact, cache-stable gate request for one state."""

    if type(initial_schedule) is not ScheduleIR:
        raise TypeError("initial_schedule must be exactly ScheduleIR")
    ScheduleIR.__post_init__(initial_schedule)
    candidate_trees = trees_for_state(
        initial_trees=initial_schedule.trees,
        spec=spec,
        exact_state_id=exact_state_id,
    )
    return MaskedGateRequest(
        spec_sha256=masked_spec_sha256(spec),
        state_id=exact_state_id,
        candidate_trees=candidate_trees,
        fixed_tree_sha256=fixed_tree_sha256(
            initial_schedule.workload,
            candidate_trees,
        ),
    )


__all__ = [
    "CANDIDATE_POLICY",
    "CONDITIONS",
    "Experiment017MaskedContractError",
    "Experiment017MaskedGate",
    "Experiment017MaskedResult",
    "Experiment017MaskedSpec",
    "GATE_STATUSES",
    "MOVE_ARMS",
    "MaskedCandidateIdentity",
    "MaskedDescentStep",
    "MaskedFixedTreeGateLimits",
    "MaskedGateAudit",
    "MaskedGateCandidateSolveCap",
    "MaskedGateEvent",
    "MaskedGateOutcome",
    "MaskedGateRequest",
    "MaskedTrial",
    "ROLE0_FAMILY_ID",
    "ROLE1_FAMILY_ID",
    "SELECTION_RULE",
    "STATE_ORDER",
    "STOP_REASONS",
    "candidate_identity_record",
    "candidate_order",
    "canonical_json_bytes",
    "descent_step_record",
    "fixed_tree_sha256",
    "gate_audit_record",
    "gate_audit_sha256",
    "gate_event_record",
    "gate_event_sha256",
    "gate_limits_record",
    "gate_outcome_record",
    "gate_outcome_sha256",
    "gate_request_record",
    "gate_request_sha256",
    "masked_result_record",
    "masked_result_sha256",
    "masked_spec_record",
    "masked_spec_sha256",
    "masked_trial_record",
    "request_for_state",
    "sha256_record",
    "state_bits",
    "state_id",
    "tree_record",
    "tree_sha256",
    "trees_for_state",
]
