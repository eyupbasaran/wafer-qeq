"""Outcome-blind adapter from one frozen Experiment 017 M cell to a spec.

This module is deliberately a narrow data-boundary adapter.  It validates the
frozen plan cell and translates its condition-specific A0/S0 labels to the
condition-invariant family identifiers in the neutral masked contract.  It
does not import or invoke a gate, optimizer, solver, certifier, runner, or
protocol builder.
"""

from __future__ import annotations

from typing import Final

from tools.experiment017_masked_contract_v1 import (
    ROLE0_FAMILY_ID,
    ROLE1_FAMILY_ID,
    Experiment017MaskedContractError,
    Experiment017MaskedSpec,
    MaskedFixedTreeGateLimits,
    candidate_order,
    sha256_record,
    tree_record,
    tree_sha256,
)
from waferqeq_compiler.ir import MulticastTree


FROZEN_MASKED_CELL_COUNT: Final = 1_120
FROZEN_MEMBER_COUNT: Final = 70
FROZEN_MAX_CANDIDATE_SOLVES: Final = 320
FROZEN_MAX_DESCENT_STEPS: Final = 8

_CELL_KEYS: Final = frozenset(
    {
        "arm_id",
        "arm_index",
        "capacity_factor",
        "capacity_id",
        "capacity_index",
        "cell_sha256",
        "condition_index",
        "confirmatory_core_member",
        "masked_condition",
        "masked_context",
        "masked_context_sha256",
        "member_id",
        "member_index",
        "ordinal",
        "parameters",
        "payload_index",
        "payload_words",
        "production_resolution_stratum",
        "registry_ordinal",
    }
)
_CONTEXT_KEYS: Final = frozenset(
    {
        "arm_id",
        "candidate_order",
        "capacity_factor",
        "development_scope_sha256",
        "fixed_tree_solver_options",
        "initial_abstract_profile_sha256",
        "initial_fixed_tree_sha256",
        "initial_schedule_sha256",
        "masked_condition",
        "max_candidate_solves",
        "max_descent_steps",
        "max_values_per_move",
        "member_id",
        "role0_candidate_tree",
        "role0_candidate_tree_sha256",
        "role1_common_A1_tree",
        "role1_common_A1_tree_sha256",
        "workload_sha256",
    }
)
_TREE_KEYS: Final = frozenset({"edges", "root_pe", "terminal_pes", "value_id"})
_LIMIT_KEYS: Final = frozenset(
    {
        "max_epoch_action_combinations",
        "max_events",
        "max_layer_states",
        "max_slot_subsets_per_state",
    }
)
_PARAMETER_KEYS: Final = frozenset({"a", "b", "c"})

_ARM_BY_INDEX: Final = ("A1", "A2")
_CONDITION_BY_INDEX: Final = ("main-A0", "sham-S0")
_CAPACITY_BY_INDEX: Final = (("p", 1), ("2p", 2))
_PAYLOAD_WORDS_BY_INDEX: Final = (1, 2)
_MAX_VALUES_BY_ARM: Final = {"A1": 1, "A2": 2}
_PRODUCTION_RESOLUTION_STRATA: Final = {
    "explicit-retained",
    "legacy-alias",
}
_FROZEN_GATE_LIMITS: Final = {
    "max_epoch_action_combinations": 2_000_000,
    "max_events": 16,
    "max_layer_states": 250_000,
    "max_slot_subsets_per_state": 1_000_000,
}


def _fail(message: str) -> None:
    raise Experiment017MaskedContractError(message)


def _require_exact_dict(
    name: str,
    value: object,
    expected_keys: frozenset[str],
) -> dict[str, object]:
    if type(value) is not dict:
        raise TypeError(f"{name} must be exactly dict")
    observed_keys = frozenset(value)
    if observed_keys != expected_keys:
        missing = sorted(expected_keys - observed_keys)
        unexpected = sorted(observed_keys - expected_keys)
        _fail(
            f"{name} has a non-frozen key set; "
            f"missing={missing!r}, unexpected={unexpected!r}"
        )
    return value


def _require_sha256(name: str, value: object) -> str:
    if (
        type(value) is not str
        or len(value) != 64
        or any(character not in "0123456789abcdef" for character in value)
    ):
        _fail(f"{name} must be a lowercase SHA-256 digest")
    return value


def _require_int(name: str, value: object) -> int:
    if type(value) is not int:
        _fail(f"{name} must be exactly int")
    return value


def _require_index(name: str, value: object, size: int) -> int:
    index = _require_int(name, value)
    if not 0 <= index < size:
        _fail(f"{name} is outside the frozen range [0, {size})")
    return index


def _require_exact_value(name: str, value: object, expected: object) -> None:
    if type(value) is not type(expected) or value != expected:
        _fail(f"{name} differs from the frozen value {expected!r}")


def _frozen_candidate_order(
    condition: str,
    move_arm: str,
) -> tuple[str, ...]:
    role0_name = "A0" if condition == "main-A0" else "S0"
    terminal = (
        f"role0-{role0_name}-plus-role1-A1"
        if move_arm == "A2"
        else "joint-move-disabled"
    )
    return (
        "incumbent-II-repack",
        f"role0-{role0_name}",
        "role1-A1",
        terminal,
    )


def _generic_candidate_order(
    *,
    condition: str,
    move_arm: str,
    frozen_order: tuple[str, ...],
) -> tuple[str, ...]:
    role0_name = "A0" if condition == "main-A0" else "S0"
    translations = {
        "incumbent-II-repack": "incumbent-II-repack",
        f"role0-{role0_name}": ROLE0_FAMILY_ID,
        "role1-A1": ROLE1_FAMILY_ID,
        "joint-move-disabled": "joint-move-disabled",
        (
            f"role0-{role0_name}-plus-role1-A1"
        ): f"{ROLE0_FAMILY_ID}-plus-{ROLE1_FAMILY_ID}",
    }
    try:
        generic = tuple(translations[label] for label in frozen_order)
    except KeyError as error:
        _fail(
            "frozen candidate_order contains a label outside the exact "
            "condition-to-family translation"
        )
        raise AssertionError("unreachable") from error
    if generic != candidate_order(move_arm):
        _fail(
            "condition-specific candidate_order does not map to the exact "
            "condition-invariant masked families"
        )
    return generic


def _decode_tree(
    *,
    name: str,
    record: object,
    retained_sha256: object,
    expected_value_id: int,
) -> MulticastTree:
    tree_value = _require_exact_dict(name, record, _TREE_KEYS)
    value_id = _require_int(f"{name}.value_id", tree_value["value_id"])
    root_pe = _require_int(f"{name}.root_pe", tree_value["root_pe"])
    if value_id != expected_value_id:
        _fail(f"{name}.value_id must be exactly {expected_value_id}")

    terminal_record = tree_value["terminal_pes"]
    if type(terminal_record) is not list:
        raise TypeError(f"{name}.terminal_pes must be exactly list")
    terminal_pes = tuple(
        _require_int(f"{name}.terminal_pes[{index}]", pe)
        for index, pe in enumerate(terminal_record)
    )

    edge_record = tree_value["edges"]
    if type(edge_record) is not list:
        raise TypeError(f"{name}.edges must be exactly list")
    edges: list[tuple[int, int]] = []
    for index, edge in enumerate(edge_record):
        if type(edge) is not list or len(edge) != 2:
            raise TypeError(f"{name}.edges[{index}] must be a two-item list")
        edges.append(
            (
                _require_int(f"{name}.edges[{index}][0]", edge[0]),
                _require_int(f"{name}.edges[{index}][1]", edge[1]),
            )
        )

    try:
        tree = MulticastTree(
            value_id=value_id,
            root_pe=root_pe,
            terminal_pes=terminal_pes,
            edges=tuple(edges),
        )
    except (TypeError, ValueError) as error:
        raise Experiment017MaskedContractError(
            f"{name} is not a valid neutral MulticastTree"
        ) from error
    if tree_record(tree) != tree_value:
        _fail(f"{name} does not round-trip as an exact neutral tree record")

    expected_sha256 = _require_sha256(f"{name}_sha256", retained_sha256)
    if (
        sha256_record(tree_value) != expected_sha256
        or tree_sha256(tree) != expected_sha256
    ):
        _fail(f"{name} differs from its retained SHA-256")
    return tree


def _validate_member_metadata(cell: dict[str, object]) -> None:
    member_id = cell["member_id"]
    if type(member_id) is not str or not member_id:
        _fail("member_id must be a nonempty string")
    parameters = _require_exact_dict(
        "parameters",
        cell["parameters"],
        _PARAMETER_KEYS,
    )
    a = _require_int("parameters.a", parameters["a"])
    b = _require_int("parameters.b", parameters["b"])
    c = _require_int("parameters.c", parameters["c"])
    if not (1 <= a <= 5 and 1 <= b <= 10 and 2 <= c <= 6):
        _fail("parameters are outside the frozen rectilinear registry domain")
    expected_member_id = f"rectilinear-sp-v1-a{a:02d}-b{b:02d}-c{c:02d}"
    if member_id != expected_member_id:
        _fail("member_id is inconsistent with the frozen parameter record")

    registry_ordinal = _require_int(
        "registry_ordinal",
        cell["registry_ordinal"],
    )
    if registry_ordinal < 0:
        _fail("registry_ordinal must be nonnegative")
    if type(cell["confirmatory_core_member"]) is not bool:
        _fail("confirmatory_core_member must be exactly bool")
    if cell["production_resolution_stratum"] not in (_PRODUCTION_RESOLUTION_STRATA):
        _fail("production_resolution_stratum is not frozen")


def adapt_frozen_masked_cell(
    *,
    cell: dict[str, object],
    protocol_file_sha256: str,
    protocol_sha256: str,
    masked_plan_sha256: str,
    execution_source_closure_sha256: str,
    gate_identity_sha256: str,
) -> Experiment017MaskedSpec:
    """Validate and bind one frozen Protocol M cell without evaluating it."""

    frozen_cell = _require_exact_dict("masked cell", cell, _CELL_KEYS)
    retained_cell_sha256 = _require_sha256(
        "cell_sha256",
        frozen_cell["cell_sha256"],
    )
    cell_body = {
        key: value for key, value in frozen_cell.items() if key != "cell_sha256"
    }
    if sha256_record(cell_body) != retained_cell_sha256:
        _fail("masked cell differs from its retained cell_sha256")

    context = _require_exact_dict(
        "masked_context",
        frozen_cell["masked_context"],
        _CONTEXT_KEYS,
    )
    retained_context_sha256 = _require_sha256(
        "masked_context_sha256",
        frozen_cell["masked_context_sha256"],
    )
    if sha256_record(context) != retained_context_sha256:
        _fail("masked_context differs from its retained SHA-256")

    member_index = _require_index(
        "member_index",
        frozen_cell["member_index"],
        FROZEN_MEMBER_COUNT,
    )
    payload_index = _require_index(
        "payload_index",
        frozen_cell["payload_index"],
        len(_PAYLOAD_WORDS_BY_INDEX),
    )
    capacity_index = _require_index(
        "capacity_index",
        frozen_cell["capacity_index"],
        len(_CAPACITY_BY_INDEX),
    )
    arm_index = _require_index(
        "arm_index",
        frozen_cell["arm_index"],
        len(_ARM_BY_INDEX),
    )
    condition_index = _require_index(
        "condition_index",
        frozen_cell["condition_index"],
        len(_CONDITION_BY_INDEX),
    )
    ordinal = _require_index(
        "ordinal",
        frozen_cell["ordinal"],
        FROZEN_MASKED_CELL_COUNT,
    )
    expected_ordinal = (
        16 * member_index
        + 8 * payload_index
        + 4 * capacity_index
        + 2 * arm_index
        + condition_index
    )
    if ordinal != expected_ordinal:
        _fail("ordinal is inconsistent with the frozen five-index ordering")

    move_arm = _ARM_BY_INDEX[arm_index]
    condition = _CONDITION_BY_INDEX[condition_index]
    _require_exact_value("arm_id", frozen_cell["arm_id"], move_arm)
    _require_exact_value(
        "masked_condition",
        frozen_cell["masked_condition"],
        condition,
    )
    _require_exact_value("masked_context.arm_id", context["arm_id"], move_arm)
    _require_exact_value(
        "masked_context.masked_condition",
        context["masked_condition"],
        condition,
    )

    expected_capacity_id, expected_capacity_factor = _CAPACITY_BY_INDEX[capacity_index]
    _require_exact_value(
        "capacity_id",
        frozen_cell["capacity_id"],
        expected_capacity_id,
    )
    _require_exact_value(
        "capacity_factor",
        frozen_cell["capacity_factor"],
        expected_capacity_factor,
    )
    _require_exact_value(
        "masked_context.capacity_factor",
        context["capacity_factor"],
        expected_capacity_factor,
    )
    _require_exact_value(
        "payload_words",
        frozen_cell["payload_words"],
        _PAYLOAD_WORDS_BY_INDEX[payload_index],
    )
    _require_exact_value(
        "masked_context.member_id",
        context["member_id"],
        frozen_cell["member_id"],
    )
    _validate_member_metadata(frozen_cell)

    _require_exact_value(
        "max_candidate_solves",
        context["max_candidate_solves"],
        FROZEN_MAX_CANDIDATE_SOLVES,
    )
    _require_exact_value(
        "max_descent_steps",
        context["max_descent_steps"],
        FROZEN_MAX_DESCENT_STEPS,
    )
    _require_exact_value(
        "max_values_per_move",
        context["max_values_per_move"],
        _MAX_VALUES_BY_ARM[move_arm],
    )

    frozen_order_value = context["candidate_order"]
    if type(frozen_order_value) is not list or not all(
        type(label) is str for label in frozen_order_value
    ):
        raise TypeError("masked_context.candidate_order must be a string list")
    frozen_order = tuple(frozen_order_value)
    if frozen_order != _frozen_candidate_order(condition, move_arm):
        _fail("candidate_order differs from the frozen condition-specific order")
    _generic_candidate_order(
        condition=condition,
        move_arm=move_arm,
        frozen_order=frozen_order,
    )

    limits_record = _require_exact_dict(
        "fixed_tree_solver_options",
        context["fixed_tree_solver_options"],
        _LIMIT_KEYS,
    )
    for name, expected in _FROZEN_GATE_LIMITS.items():
        _require_exact_value(
            f"fixed_tree_solver_options.{name}",
            limits_record[name],
            expected,
        )
    limits = MaskedFixedTreeGateLimits(
        max_epoch_action_combinations=limits_record["max_epoch_action_combinations"],
        max_events=limits_record["max_events"],
        max_layer_states=limits_record["max_layer_states"],
        max_slot_subsets_per_state=limits_record["max_slot_subsets_per_state"],
    )

    role0_target_tree = _decode_tree(
        name="role0_candidate_tree",
        record=context["role0_candidate_tree"],
        retained_sha256=context["role0_candidate_tree_sha256"],
        expected_value_id=0,
    )
    role1_target_tree = _decode_tree(
        name="role1_common_A1_tree",
        record=context["role1_common_A1_tree"],
        retained_sha256=context["role1_common_A1_tree_sha256"],
        expected_value_id=1,
    )

    return Experiment017MaskedSpec(
        condition=condition,
        move_arm=move_arm,
        protocol_file_sha256=_require_sha256(
            "protocol_file_sha256",
            protocol_file_sha256,
        ),
        protocol_sha256=_require_sha256(
            "protocol_sha256",
            protocol_sha256,
        ),
        masked_plan_sha256=_require_sha256(
            "masked_plan_sha256",
            masked_plan_sha256,
        ),
        plan_cell_sha256=retained_cell_sha256,
        masked_context_sha256=retained_context_sha256,
        execution_source_closure_sha256=_require_sha256(
            "execution_source_closure_sha256",
            execution_source_closure_sha256,
        ),
        gate_identity_sha256=_require_sha256(
            "gate_identity_sha256",
            gate_identity_sha256,
        ),
        workload_sha256=_require_sha256(
            "workload_sha256",
            context["workload_sha256"],
        ),
        initial_schedule_sha256=_require_sha256(
            "initial_schedule_sha256",
            context["initial_schedule_sha256"],
        ),
        initial_fixed_tree_sha256=_require_sha256(
            "initial_fixed_tree_sha256",
            context["initial_fixed_tree_sha256"],
        ),
        initial_abstract_profile_sha256=_require_sha256(
            "initial_abstract_profile_sha256",
            context["initial_abstract_profile_sha256"],
        ),
        development_scope_sha256=_require_sha256(
            "development_scope_sha256",
            context["development_scope_sha256"],
        ),
        role0_target_tree=role0_target_tree,
        role0_target_tree_sha256=context["role0_candidate_tree_sha256"],
        role1_target_tree=role1_target_tree,
        role1_target_tree_sha256=context["role1_common_A1_tree_sha256"],
        max_candidate_solves=FROZEN_MAX_CANDIDATE_SOLVES,
        max_descent_steps=FROZEN_MAX_DESCENT_STEPS,
        fixed_tree_gate_limits=limits,
    )


__all__ = [
    "FROZEN_MASKED_CELL_COUNT",
    "FROZEN_MAX_CANDIDATE_SOLVES",
    "FROZEN_MAX_DESCENT_STEPS",
    "FROZEN_MEMBER_COUNT",
    "adapt_frozen_masked_cell",
]
