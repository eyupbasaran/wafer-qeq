from __future__ import annotations

from dataclasses import replace
import hashlib

import pytest

from waferqeq_compiler.a2_activation import A2Authorization
from waferqeq_compiler.a2_joint_optimizer import (
    A2JointDevelopmentOptions,
    A2JointOptimizationError,
    a2_joint_result_record,
    candidate_neighborhood_sha256,
    certify_development_joint_result,
    generate_development_tree_candidates,
    open_development_optimizer_scope,
    optimize_development_joint_tree_pack_epoch,
)
from waferqeq_compiler.ir import (
    AbstractProfile,
    MeshSpec,
    MulticastTree,
    ScheduleIR,
    TransferBatch,
    ValueDemand,
    WorkloadIR,
    abstract_profile_sha256,
)
from waferqeq_compiler.verify import verify_schedule


def _digest(label: str) -> str:
    return hashlib.sha256(label.encode("ascii")).hexdigest()


def _packing_synergy_case() -> tuple[AbstractProfile, ScheduleIR]:
    """Return a case where both single reroutes lose but their pair wins."""

    profile = AbstractProfile(
        profile_id="a2-development-two-value-packing-synergy",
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
        mesh=MeshSpec(3, 2),
        demands=(
            ValueDemand(0, 0, (0, 4), 1),
            ValueDemand(1, 0, (0, 5), 1),
        ),
        label="synthetic-development-two-value-packing-synergy",
        provenance=(("cohort", "development"),),
    )
    trees = (
        MulticastTree(0, 0, (0, 4), ((0, 1), (1, 4))),
        MulticastTree(
            1,
            0,
            (0, 5),
            ((0, 1), (1, 2), (2, 5)),
        ),
    )
    schedule = ScheduleIR(
        workload=workload,
        trees=trees,
        batches=(
            TransferBatch(0, 0, 0, 1, (0, 1)),
            TransferBatch(1, 0, 1, 2, (1,)),
            TransferBatch(2, 0, 1, 4, (0,)),
            TransferBatch(2, 0, 2, 5, (1,)),
        ),
        abstract_profile_sha256=abstract_profile_sha256(profile),
        algorithm="synthetic-development-two-value-packing-incumbent",
    )
    verify_schedule(schedule, profile=profile)
    return profile, schedule


def _scope(schedule: ScheduleIR, profile: AbstractProfile):
    authorization = A2Authorization(
        cohort="development",
        protocol_sha256=_digest(
            "a2-two-value-neighborhood-development-protocol"
        ),
        activation_closure_sha256=None,
    )
    return open_development_optimizer_scope(
        schedule.workload,
        profile,
        authorization,
    )


def _pair_result():
    profile, schedule = _packing_synergy_case()
    development_scope = _scope(schedule, profile)
    result = optimize_development_joint_tree_pack_epoch(
        schedule,
        profile=profile,
        development_scope=development_scope,
        options=A2JointDevelopmentOptions(max_values_per_move=2),
    )
    return profile, schedule, development_scope, result


def test_two_value_move_is_a_strict_joint_only_packing_improvement() -> None:
    profile, initial = _packing_synergy_case()
    development_scope = _scope(initial, profile)
    candidates = tuple(
        generate_development_tree_candidates(
            initial,
            value_id=value_id,
            development_scope=development_scope,
        )
        for value_id in range(2)
    )
    assert tuple(
        tuple(candidate.family for candidate in value_candidates)
        for value_candidates in candidates
    ) == (("pruned-yx",), ("pruned-yx",))

    one_value = optimize_development_joint_tree_pack_epoch(
        initial,
        profile=profile,
        development_scope=development_scope,
        options=A2JointDevelopmentOptions(max_values_per_move=1),
    )
    assert one_value.initial_objective.scientific_tuple == (3, 4, 1, 5, 3)
    assert one_value.final_objective == one_value.initial_objective
    single_trials = tuple(
        trial
        for trial in one_value.trials
        if trial.phase == "one-value-reroute"
    )
    assert len(single_trials) == 2
    assert all(
        trial.objective is not None
        and trial.objective.scientific_tuple == (3, 5, 1, 5, 3)
        and trial.objective.selection_tuple
        > one_value.initial_objective.selection_tuple
        and trial.disposition == "not-improving"
        for trial in single_trials
    )
    certify_development_joint_result(
        one_value,
        profile=profile,
        development_scope=development_scope,
    )

    pair_enabled = optimize_development_joint_tree_pack_epoch(
        initial,
        profile=profile,
        development_scope=development_scope,
        options=A2JointDevelopmentOptions(max_values_per_move=2),
    )
    assert pair_enabled.final_objective.scientific_tuple == (3, 3, 1, 5, 3)
    assert len(pair_enabled.descent_steps) == 1
    accepted = pair_enabled.trials[
        pair_enabled.descent_steps[0].accepted_attempt_index
    ]
    assert accepted.phase == "two-value-reroute"
    assert accepted.value_ids == (0, 1)
    assert accepted.families == ("pruned-yx", "pruned-yx")
    assert accepted.solver_result.schedule is pair_enabled.final_schedule
    assert tuple(
        (
            batch.epoch,
            batch.sender_pe,
            batch.receiver_pe,
            batch.value_ids,
        )
        for batch in pair_enabled.final_schedule.batches
    ) == (
        (0, 0, 3, (0, 1)),
        (1, 3, 4, (0, 1)),
        (2, 4, 5, (1,)),
    )

    certificate = certify_development_joint_result(
        pair_enabled,
        profile=profile,
        development_scope=development_scope,
    )
    assert certificate.max_values_per_move == 2
    assert certificate.candidate_neighborhood_sha256 == (
        candidate_neighborhood_sha256(2)
    )
    assert certificate.deterministic_candidate_sequence_replayed
    assert certificate.termination_replayed
    assert certificate.all_tree_local_optimality_claimed is False
    assert certificate.global_joint_optimality_claimed is False
    assert certificate.evidence_eligible is False


def test_pair_neighborhood_record_binds_order_scope_and_claim_boundary() -> None:
    _profile, _initial, _development_scope, result = _pair_result()
    record = a2_joint_result_record(result)

    assert record["candidate_neighborhood"]["max_values_per_move"] == 2
    assert record["candidate_neighborhood"]["phase_order"] == [
        "incumbent-repack",
        "one-value-reroute",
        "two-value-reroute",
    ]
    assert record["candidate_neighborhood_sha256"] == (
        candidate_neighborhood_sha256(2)
    )
    assert record["claim_boundary"] == {
        "deterministic_fixed_portfolio_only": True,
        "one_value_portfolio_is_exact_prefix": True,
        "two_value_cartesian_neighborhood": True,
        "all_tree_local_optimality": False,
        "all_pair_local_optimality": False,
        "global_joint_optimality": False,
    }
    pair_trials = tuple(
        trial
        for trial in record["trials"]
        if trial["phase"] == "two-value-reroute"
    )
    assert pair_trials
    assert pair_trials[0]["candidate_identity"] == {
        "value_ids": [0, 1],
        "families": ["pruned-yx", "pruned-yx"],
    }


def test_certificate_rejects_pair_result_under_one_value_neighborhood() -> None:
    profile, _initial, development_scope, result = _pair_result()
    changed = replace(
        result,
        options=replace(result.options, max_values_per_move=1),
    )

    with pytest.raises(
        A2JointOptimizationError,
        match="deterministic generated portfolio prefix",
    ):
        certify_development_joint_result(
            changed,
            profile=profile,
            development_scope=development_scope,
        )


def test_certificate_rejects_pair_family_or_tree_identity_substitution() -> None:
    profile, _initial, development_scope, result = _pair_result()
    pair_index = next(
        index
        for index, trial in enumerate(result.trials)
        if trial.phase == "two-value-reroute"
    )
    pair_trial = result.trials[pair_index]

    changed_trials = list(result.trials)
    changed_trials[pair_index] = replace(
        pair_trial,
        secondary_family="pruned-xy",
    )
    changed = replace(result, trials=tuple(changed_trials))
    with pytest.raises(
        A2JointOptimizationError,
        match="deterministic generated portfolio prefix",
    ):
        certify_development_joint_result(
            changed,
            profile=profile,
            development_scope=development_scope,
        )

    changed_trees = list(pair_trial.candidate_trees)
    changed_trees[1] = result.initial_schedule.trees[1]
    changed_trials[pair_index] = replace(
        pair_trial,
        candidate_trees=tuple(changed_trees),
    )
    changed = replace(result, trials=tuple(changed_trials))
    with pytest.raises(A2JointOptimizationError):
        certify_development_joint_result(
            changed,
            profile=profile,
            development_scope=development_scope,
        )


@pytest.mark.parametrize("max_values_per_move", [0, 3, True])
def test_two_value_neighborhood_width_is_fail_closed(
    max_values_per_move,
) -> None:
    with pytest.raises(ValueError, match="exactly 1 or 2"):
        A2JointDevelopmentOptions(
            max_values_per_move=max_values_per_move,
        )
