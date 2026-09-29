from __future__ import annotations

import hashlib
import importlib.util
from pathlib import Path
import sys

import pytest

from waferqeq_compiler.a2_activation import A2Authorization
from waferqeq_compiler.a2_joint_optimizer import (
    A2JointDevelopmentOptions,
    certify_development_joint_result,
    generate_development_tree_candidates,
    open_development_optimizer_scope,
    optimize_development_joint_tree_pack_epoch,
)
from waferqeq_compiler.ir import (
    AbstractProfile,
    MeshSpec,
    MulticastTree,
    ValueDemand,
    WorkloadIR,
)
from waferqeq_compiler.lexicographic_fixed_tree import (
    solve_fixed_tree_lexicographic_exhaustive,
)


ROOT = Path(__file__).resolve().parents[1]
MODULE_PATH = (
    ROOT / "experiments" / "017_a2_critical_pair_development" / "motif_contract_v1.py"
)
SPEC = importlib.util.spec_from_file_location(
    "experiment017_strict_pair_motif_contract_v1",
    MODULE_PATH,
)
assert SPEC is not None and SPEC.loader is not None
contract = importlib.util.module_from_spec(SPEC)
sys.modules[SPEC.name] = contract
SPEC.loader.exec_module(contract)

STATE_ORDER = ("II", "AI", "IA", "AA")
INCUMBENT = "incumbent_edges"
ALTERNATIVE = "alternative_edges"


def _coordinate_to_pe(width: int, coordinate: list[int]) -> int:
    return coordinate[1] * width + coordinate[0]


def _edge_to_pe(
    width: int,
    edge: list[list[int]],
) -> tuple[int, int]:
    return (
        _coordinate_to_pe(width, edge[0]),
        _coordinate_to_pe(width, edge[1]),
    )


def _source_record() -> dict[str, object]:
    record = contract.motif_template_record_v1("packing-shared-detour")
    contract.validate_motif_template_record_v1(record)
    return record


def _workload(payload_words: int) -> WorkloadIR:
    record = _source_record()
    dimensions = record["template_dimensions"]
    width = dimensions["width"]
    height = dimensions["height"]
    demands = []
    for role, focal in enumerate(record["focal_trees"]):
        source = _coordinate_to_pe(width, focal["source"])
        remotes = tuple(
            sorted(
                _coordinate_to_pe(width, coordinate)
                for coordinate in focal["remote_terminals"]
            )
        )
        demands.append(
            ValueDemand(
                value_id=role,
                source_pe=source,
                terminal_pes=tuple(sorted((source, *remotes))),
                payload_words=payload_words,
            )
        )
    return WorkloadIR(
        mesh=MeshSpec(width=width, height=height),
        demands=tuple(demands),
        label=f"experiment017-strict-pair-p{payload_words}",
        provenance=(("cohort", "development"),),
    )


def _trees(state: str) -> tuple[MulticastTree, ...]:
    if state not in STATE_ORDER:
        raise ValueError("unknown four-state label")
    record = _source_record()
    width = record["template_dimensions"]["width"]
    result = []
    for role, focal in enumerate(record["focal_trees"]):
        source = _coordinate_to_pe(width, focal["source"])
        remotes = tuple(
            sorted(
                _coordinate_to_pe(width, coordinate)
                for coordinate in focal["remote_terminals"]
            )
        )
        key = ALTERNATIVE if state[role] == "A" else INCUMBENT
        result.append(
            MulticastTree(
                value_id=role,
                root_pe=source,
                terminal_pes=tuple(sorted((source, *remotes))),
                edges=tuple(sorted(_edge_to_pe(width, edge) for edge in focal[key])),
            )
        )
    return tuple(result)


def _profile(
    payload_words: int,
    *,
    capacity_factor: int,
) -> AbstractProfile:
    return AbstractProfile(
        profile_id=(
            f"experiment017-strict-pair-p{payload_words}-capacity-{capacity_factor}p"
        ),
        slots_per_epoch=1,
        max_batch_words=capacity_factor * payload_words,
        max_outgoing_batches_per_pe_slot=1,
        max_incoming_batches_per_pe_slot=1,
        max_resident_words_per_pe=4 * payload_words,
        resource_capacities=(
            ("receiver:recv0", 1),
            ("sender:send0", 1),
        ),
    )


def _solve(
    payload_words: int,
    capacity_factor: int,
    state: str,
):
    result = solve_fixed_tree_lexicographic_exhaustive(
        _workload(payload_words),
        _trees(state),
        _profile(payload_words, capacity_factor=capacity_factor),
    )
    assert result.status == "optimal"
    assert result.schedule is not None
    assert result.verification is not None
    return result


def _scientific_tuple(result, payload_words: int) -> tuple[int, ...]:
    verification = result.verification
    assert verification is not None
    return (
        result.optimal_epoch_count,
        result.optimal_batch_count,
        result.optimal_maximum_directed_link_batches,
        verification.tree_edge_count * payload_words,
        verification.transit_only_memberships * payload_words,
    )


def _scope(
    workload: WorkloadIR,
    profile: AbstractProfile,
) -> object:
    authorization = A2Authorization(
        cohort="development",
        protocol_sha256=hashlib.sha256(
            b"experiment017-v3-strict-pair-development-protocol"
        ).hexdigest(),
        activation_closure_sha256=None,
    )
    return open_development_optimizer_scope(
        workload,
        profile,
        authorization,
    )


@pytest.mark.parametrize("payload_words", (1, 2))
def test_exact_four_state_objectives_scale_and_capacity_intervenes(
    payload_words: int,
) -> None:
    invariant_tail = (5 * payload_words, 3 * payload_words)
    expected = {
        2: {
            "II": (3, 4, 1, *invariant_tail),
            "AI": (3, 5, 1, *invariant_tail),
            "IA": (3, 5, 1, *invariant_tail),
            "AA": (3, 3, 1, *invariant_tail),
        },
        1: {
            "II": (3, 5, 2, *invariant_tail),
            "AI": (3, 5, 1, *invariant_tail),
            "IA": (3, 5, 1, *invariant_tail),
            "AA": (3, 5, 2, *invariant_tail),
        },
    }

    observed = {
        capacity_factor: {
            state: _scientific_tuple(
                _solve(payload_words, capacity_factor, state),
                payload_words,
            )
            for state in STATE_ORDER
        }
        for capacity_factor in (2, 1)
    }

    assert observed == expected
    assert (
        observed[2]["AA"] < observed[2]["II"] < observed[2]["AI"] == observed[2]["IA"]
    )
    assert observed[1]["AI"] == observed[1]["IA"]
    assert observed[1]["II"] == observed[1]["AA"]
    assert observed[2]["II"][1] - observed[2]["AA"][1] == 1
    assert observed[1]["II"][1] - observed[1]["AA"][1] == 0


def test_current_production_portfolio_emits_only_registered_xy_alternatives() -> None:
    initial = _solve(1, 2, "II").schedule
    assert initial is not None
    profile = _profile(1, capacity_factor=2)
    development_scope = _scope(initial.workload, profile)

    generated = tuple(
        generate_development_tree_candidates(
            initial,
            value_id=role,
            development_scope=development_scope,
        )
        for role in range(2)
    )

    assert tuple(
        tuple(candidate.family for candidate in role_candidates)
        for role_candidates in generated
    ) == (("pruned-xy",), ("pruned-xy",))
    assert tuple(role_candidates[0].tree for role_candidates in generated) == _trees(
        "AA"
    )


@pytest.mark.parametrize("payload_words", (1, 2))
def test_a1_is_trapped_a2_escapes_only_at_double_payload_capacity(
    payload_words: int,
) -> None:
    initial = _solve(payload_words, 2, "II").schedule
    assert initial is not None
    profile = _profile(payload_words, capacity_factor=2)
    development_scope = _scope(initial.workload, profile)

    a1 = optimize_development_joint_tree_pack_epoch(
        initial,
        profile=profile,
        development_scope=development_scope,
        options=A2JointDevelopmentOptions(max_values_per_move=1),
    )
    a2 = optimize_development_joint_tree_pack_epoch(
        initial,
        profile=profile,
        development_scope=development_scope,
        options=A2JointDevelopmentOptions(max_values_per_move=2),
    )

    assert a1.final_schedule.trees == _trees("II")
    assert not a1.descent_steps
    assert a1.final_objective.scientific_tuple == (
        3,
        4,
        1,
        5 * payload_words,
        3 * payload_words,
    )
    assert a2.final_schedule.trees == _trees("AA")
    assert a2.final_objective.scientific_tuple == (
        3,
        3,
        1,
        5 * payload_words,
        3 * payload_words,
    )
    assert len(a2.descent_steps) == 1
    accepted = a2.trials[a2.descent_steps[0].accepted_attempt_index]
    assert accepted.phase == "two-value-reroute"
    assert accepted.value_ids == (0, 1)
    assert accepted.families == ("pruned-xy", "pruned-xy")
    certify_development_joint_result(
        a1,
        profile=profile,
        development_scope=development_scope,
    )
    certify_development_joint_result(
        a2,
        profile=profile,
        development_scope=development_scope,
    )


@pytest.mark.parametrize("payload_words", (1, 2))
def test_capacity_p_forces_identical_canonical_mixed_state_for_a1_and_a2(
    payload_words: int,
) -> None:
    initial = _solve(payload_words, 1, "II").schedule
    assert initial is not None
    profile = _profile(payload_words, capacity_factor=1)
    development_scope = _scope(initial.workload, profile)

    results = tuple(
        optimize_development_joint_tree_pack_epoch(
            initial,
            profile=profile,
            development_scope=development_scope,
            options=A2JointDevelopmentOptions(max_values_per_move=max_values_per_move),
        )
        for max_values_per_move in (1, 2)
    )

    assert all(result.final_schedule.trees == _trees("IA") for result in results)
    assert results[0].final_schedule.trees == results[1].final_schedule.trees
    assert all(
        result.final_objective.scientific_tuple
        == (
            3,
            5,
            1,
            5 * payload_words,
            3 * payload_words,
        )
        for result in results
    )
    for result in results:
        certify_development_joint_result(
            result,
            profile=profile,
            development_scope=development_scope,
        )
