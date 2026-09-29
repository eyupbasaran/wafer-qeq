from __future__ import annotations

from dataclasses import replace
import json
import os
from pathlib import Path
import random
import subprocess
import sys
from types import SimpleNamespace

import pytest

import waferqeq_compiler.lexicographic_fixed_tree as lexicographic
from waferqeq_compiler import (
    AbstractProfile,
    MeshSpec,
    MulticastTree,
    ScheduleIR,
    TransferBatch,
    ValueDemand,
    WorkloadIR,
    abstract_profile_sha256,
    verify_schedule,
)
from waferqeq_compiler.a2_objective import (
    encode_semantic_state_bytes,
    evaluate_a2_objective,
)
from waferqeq_compiler.exact_fixed_tree import FixedTreeMilpOptions
from waferqeq_compiler.lexicographic_fixed_tree import (
    FixedTreeExhaustiveOptions,
    LexicographicAgreementError,
    exhaustive_lexicographic_result_record,
    lexicographic_agreement_sha256,
    lexicographic_batch_certificate_record,
    lexicographic_milp_result_record,
    solve_fixed_tree_lexicographic_exhaustive,
    solve_fixed_tree_lexicographic_milp,
    verify_lexicographic_agreement,
)


def _profile(
    *,
    profile_id: str,
    slots: int = 2,
    batch_words: int = 3,
    outgoing: int = 1,
    incoming: int = 1,
    resident_words: int = 3,
    resources: tuple[tuple[str, int], ...] = (
        ('receiver:recv0', 1),
        ('sender:send0', 1),
    ),
) -> AbstractProfile:
    return AbstractProfile(
        profile_id=profile_id,
        slots_per_epoch=slots,
        max_batch_words=batch_words,
        max_outgoing_batches_per_pe_slot=outgoing,
        max_incoming_batches_per_pe_slot=incoming,
        max_resident_words_per_pe=resident_words,
        resource_capacities=tuple(sorted(resources)),
    )


def _two_epoch_packing_case() -> tuple[
    WorkloadIR,
    tuple[MulticastTree, ...],
    AbstractProfile,
    ScheduleIR,
]:
    profile = _profile(profile_id='lexicographic-two-epoch-packing')
    workload = WorkloadIR(
        mesh=MeshSpec(3, 1),
        demands=(
            ValueDemand(0, 0, (0, 1, 2), 2),
            ValueDemand(1, 0, (0, 1, 2), 1),
        ),
        label='lexicographic-two-epoch-packing',
    )
    trees = tuple(
        MulticastTree(
            value_id,
            0,
            (0, 1, 2),
            ((0, 1), (1, 2)),
        )
        for value_id in range(2)
    )
    incumbent = ScheduleIR(
        workload=workload,
        trees=trees,
        batches=(
            TransferBatch(0, 0, 0, 1, (0,)),
            TransferBatch(0, 1, 0, 1, (1,)),
            TransferBatch(1, 0, 1, 2, (0,)),
            TransferBatch(1, 1, 1, 2, (1,)),
        ),
        abstract_profile_sha256=abstract_profile_sha256(profile),
        algorithm='minimum-epoch-but-unpacked-incumbent',
    )
    verify_schedule(incumbent, profile=profile)
    return workload, trees, profile, incumbent


def _empty_case() -> tuple[
    WorkloadIR,
    tuple[MulticastTree, ...],
    AbstractProfile,
    ScheduleIR,
]:
    profile = _profile(profile_id='lexicographic-empty')
    workload = WorkloadIR(
        mesh=MeshSpec(1, 1),
        demands=(ValueDemand(0, 0, (0,), 1),),
        label='lexicographic-empty',
    )
    trees = (MulticastTree(0, 0, (0,), ()),)
    incumbent = ScheduleIR(
        workload=workload,
        trees=trees,
        batches=(),
        abstract_profile_sha256=abstract_profile_sha256(profile),
        algorithm='empty-incumbent',
    )
    return workload, trees, profile, incumbent


def _a2_canonical_gap_case() -> tuple[
    WorkloadIR,
    tuple[MulticastTree, ...],
    AbstractProfile,
    ScheduleIR,
]:
    profile = AbstractProfile(
        'a2-canonical-gap',
        1,
        1,
        1,
        1,
        1,
        (('receiver:recv0', 1), ('sender:send0', 1)),
    )
    workload = WorkloadIR(
        MeshSpec(9, 2),
        (ValueDemand(0, 1, (1, 2, 10), 1),),
        'synthetic-development-canonical-gap',
        (('cohort', 'development'),),
    )
    trees = (
        MulticastTree(0, 1, (1, 2, 10), ((1, 2), (1, 10))),
    )
    alternative = ScheduleIR(
        workload=workload,
        trees=trees,
        batches=(
            TransferBatch(0, 0, 1, 2, (0,)),
            TransferBatch(1, 0, 1, 10, (0,)),
        ),
        abstract_profile_sha256=abstract_profile_sha256(profile),
        algorithm='a2-canonical-gap-numeric-order-alternative',
    )
    verify_schedule(alternative, profile=profile)
    return workload, trees, profile, alternative


def _unpruned_bruteforce_selection(
    workload: WorkloadIR,
    trees: tuple[MulticastTree, ...],
    profile: AbstractProfile,
) -> tuple[int, int, int, int, int, bytes]:
    events, _maximum_resident, _maximum_payload = (
        lexicographic._fixed_tree_events(workload, trees)
    )
    assert len(events) <= 8
    if not events:
        schedule = lexicographic._schedule_from_actions(
            workload,
            trees,
            profile,
            (),
        )
        return evaluate_a2_objective(
            schedule,
            profile=profile,
        ).objective.selection_tuple

    directed_links = tuple(sorted({event.link for event in events}))
    goal = (1 << len(events)) - 1
    frontier = [
        (0, (0,) * len(directed_links), ()),
    ]
    while frontier:
        next_frontier = []
        goals = []
        for event_mask, cumulative_vector, path in frontier:
            actions, _visits = lexicographic._epoch_actions_exhaustive(
                event_mask,
                events,
                profile,
                directed_links=directed_links,
                subset_cap=1_000_000,
                combination_cap=10_000_000,
            )
            for action in actions:
                next_mask = event_mask | action.event_mask
                next_vector = tuple(
                    before + increment
                    for before, increment in zip(
                        cumulative_vector,
                        action.link_batch_counts,
                        strict=True,
                    )
                )
                next_path = path + (action,)
                entry = (next_mask, next_vector, next_path)
                next_frontier.append(entry)
                if next_mask == goal:
                    goals.append(entry)
        if goals:
            selections = []
            for _mask, _vector, path in goals:
                schedule = lexicographic._schedule_from_actions(
                    workload,
                    trees,
                    profile,
                    path,
                )
                selections.append(
                    evaluate_a2_objective(
                        schedule,
                        profile=profile,
                    ).objective.selection_tuple
                )
            return min(selections)
        frontier = next_frontier
    raise AssertionError('feasible tiny fixed-tree instance has no goal')


def test_three_stage_milp_proves_objectives_then_canonicalizes() -> None:
    pytest.importorskip('scipy')
    workload, trees, profile, incumbent = _two_epoch_packing_case()

    result = solve_fixed_tree_lexicographic_milp(
        workload,
        trees,
        profile,
        incumbent=incumbent,
    )

    assert result.status == 'optimal'
    assert result.optimal_epoch_count == 2
    assert result.optimal_batch_count == 2
    assert result.verification is not None
    assert result.verification.epoch_count == 2
    assert result.verification.batch_count == 2
    assert len(incumbent.batches) == 4
    assert result.batch_certificate is not None
    assert result.batch_certificate.integer_rows_replayed is True
    assert result.batch_certificate.verifier_replayed is True
    assert result.batch_certificate.canonicalization_completed is True
    assert (
        result.batch_certificate.canonical_feasibility_query_count
        == result.batch_certificate.variable_count
    )
    assert (
        result.batch_certificate.canonical_zero_decision_count
        + result.batch_certificate.canonical_one_decision_count
        == result.batch_certificate.variable_count
    )
    assert result.batch_certificate.optimal_epoch_count == 2
    assert result.batch_certificate.optimal_batch_count == 2
    assert (
        result.batch_certificate.fixed_horizon_base_model_sha256
        != result.batch_certificate.batch_stage_model_sha256
    )
    assert result.epoch_result is not None
    assert (
        result.batch_certificate.epoch_stage_model_sha256
        == result.epoch_result.certificate.model_sha256
    )
    assert result.schedule is not None
    assert tuple(batch.slot for batch in result.schedule.batches) == (1, 1)
    certificate_record = lexicographic_batch_certificate_record(
        result.batch_certificate
    )
    assert certificate_record['epoch_primal_bound_hex'] == float(2).hex()
    assert certificate_record['epoch_dual_bound_hex'] == float(2).hex()
    assert certificate_record['batch_primal_bound_hex'] == float(2).hex()
    assert certificate_record['batch_dual_bound_hex'] == float(2).hex()
    assert certificate_record['stage_three']['canonicalization_completed'] is True


def test_exhaustive_dp_independently_agrees_on_objective_pair() -> None:
    pytest.importorskip('scipy')
    workload, trees, profile, incumbent = _two_epoch_packing_case()

    milp = solve_fixed_tree_lexicographic_milp(
        workload,
        trees,
        profile,
        incumbent=incumbent,
    )
    exhaustive = solve_fixed_tree_lexicographic_exhaustive(
        workload,
        trees,
        profile,
    )
    agreement = verify_lexicographic_agreement(
        workload,
        trees,
        profile,
        milp,
        exhaustive,
    )

    assert exhaustive.status == 'optimal'
    assert exhaustive.optimal_epoch_count == 2
    assert exhaustive.optimal_batch_count == 2
    assert agreement.optimal_epoch_count == 2
    assert agreement.optimal_batch_count == 2
    assert agreement.objectives_agree is True
    assert agreement.schedules_need_not_match is True
    assert len(lexicographic_agreement_sha256(agreement)) == 64


def test_named_resources_and_same_step_fanout_agree() -> None:
    pytest.importorskip('scipy')
    profile = _profile(
        profile_id='lexicographic-fanout',
        slots=1,
        batch_words=1,
        outgoing=2,
        resident_words=1,
        resources=(
            ('receiver:recv0', 1),
            ('sender:send0', 1),
            ('sender:send1', 1),
        ),
    )
    workload = WorkloadIR(
        mesh=MeshSpec(2, 2),
        demands=(ValueDemand(0, 0, (0, 1, 2), 1),),
        label='lexicographic-fanout',
    )
    trees = (
        MulticastTree(0, 0, (0, 1, 2), ((0, 1), (0, 2))),
    )
    incumbent = ScheduleIR(
        workload=workload,
        trees=trees,
        batches=(
            TransferBatch(0, 0, 0, 1, (0,), send_resource='send0'),
            TransferBatch(0, 0, 0, 2, (0,), send_resource='send1'),
        ),
        abstract_profile_sha256=abstract_profile_sha256(profile),
        algorithm='fanout-incumbent',
    )

    milp = solve_fixed_tree_lexicographic_milp(
        workload,
        trees,
        profile,
        incumbent=incumbent,
    )
    exhaustive = solve_fixed_tree_lexicographic_exhaustive(
        workload,
        trees,
        profile,
    )
    agreement = verify_lexicographic_agreement(
        workload,
        trees,
        profile,
        milp,
        exhaustive,
    )

    assert (agreement.optimal_epoch_count, agreement.optimal_batch_count) == (
        1,
        2,
    )
    assert exhaustive.schedule is not None
    assert {batch.send_resource for batch in exhaustive.schedule.batches} == {
        'send0',
        'send1',
    }


def test_empty_fixed_tree_is_analytical_zero_zero_in_both_paths() -> None:
    pytest.importorskip('scipy')
    workload, trees, profile, incumbent = _empty_case()

    milp = solve_fixed_tree_lexicographic_milp(
        workload,
        trees,
        profile,
        incumbent=incumbent,
    )
    exhaustive = solve_fixed_tree_lexicographic_exhaustive(
        workload,
        trees,
        profile,
    )
    agreement = verify_lexicographic_agreement(
        workload,
        trees,
        profile,
        milp,
        exhaustive,
    )

    assert milp.status == exhaustive.status == 'optimal'
    assert (agreement.optimal_epoch_count, agreement.optimal_batch_count) == (
        0,
        0,
    )


def test_exhaustive_caps_and_infeasibility_are_distinct() -> None:
    workload, trees, profile, _incumbent = _two_epoch_packing_case()

    capped = solve_fixed_tree_lexicographic_exhaustive(
        workload,
        trees,
        profile,
        options=FixedTreeExhaustiveOptions(max_events=1),
    )
    capped_record = exhaustive_lexicographic_result_record(capped)

    assert capped.status == 'capped'
    assert capped.schedule is None
    assert capped.optimal_epoch_count is None
    assert capped.optimal_batch_count is None
    assert capped_record['claim_boundary']['capped_means_infeasible'] is False

    infeasible_profile = replace(
        profile,
        profile_id='lexicographic-oversized-event',
        max_batch_words=1,
    )
    infeasible = solve_fixed_tree_lexicographic_exhaustive(
        workload,
        trees,
        infeasible_profile,
    )
    assert infeasible.status == 'infeasible'
    assert infeasible.capped_reason is None


def test_cold_lexicographic_import_does_not_load_a2_objective() -> None:
    repository = Path(__file__).resolve().parents[1]
    environment = os.environ.copy()
    environment['PYTHONPATH'] = str(repository / 'src')
    script = r'''
import sys
assert 'waferqeq_compiler.a2_objective' not in sys.modules
import waferqeq_compiler.lexicographic_fixed_tree
assert 'waferqeq_compiler.a2_objective' not in sys.modules
'''
    subprocess.run(
        [sys.executable, '-c', script],
        cwd=repository,
        env=environment,
        check=True,
        capture_output=True,
        text=True,
    )


def test_solver_entries_reject_falsey_subclasses_and_mutated_options() -> None:
    workload, trees, profile, incumbent = _two_epoch_packing_case()

    class FalseyExhaustiveOptions(FixedTreeExhaustiveOptions):
        def __bool__(self) -> bool:
            return False

    class FalseyMilpOptions(FixedTreeMilpOptions):
        def __bool__(self) -> bool:
            return False

    with pytest.raises(TypeError, match='exactly FixedTreeExhaustiveOptions'):
        solve_fixed_tree_lexicographic_exhaustive(
            workload,
            trees,
            profile,
            options=FalseyExhaustiveOptions(),
        )
    exhaustive_options = FixedTreeExhaustiveOptions()
    object.__setattr__(exhaustive_options, 'max_events', 0)
    with pytest.raises(ValueError, match='max_events must be a positive integer'):
        solve_fixed_tree_lexicographic_exhaustive(
            workload,
            trees,
            profile,
            options=exhaustive_options,
        )

    with pytest.raises(TypeError, match='exactly FixedTreeMilpOptions'):
        solve_fixed_tree_lexicographic_milp(
            workload,
            trees,
            profile,
            incumbent=incumbent,
            options=FalseyMilpOptions(),
        )
    milp_options = FixedTreeMilpOptions()
    object.__setattr__(milp_options, 'node_limit', 0)
    with pytest.raises(ValueError, match='node_limit must be a positive'):
        solve_fixed_tree_lexicographic_milp(
            workload,
            trees,
            profile,
            incumbent=incumbent,
            options=milp_options,
        )


@pytest.mark.parametrize(
    'digest_field',
    ['workload_sha256', 'trees_sha256', 'abstract_profile_sha256'],
)
def test_optimal_exhaustive_result_and_record_reject_digest_mutation(
    digest_field: str,
) -> None:
    workload, trees, profile, _incumbent = _two_epoch_packing_case()
    result = solve_fixed_tree_lexicographic_exhaustive(
        workload,
        trees,
        profile,
    )
    with pytest.raises(ValueError, match='schedule and directed-link objectives'):
        replace(result, **{digest_field: '0' * 64})

    object.__setattr__(result, digest_field, '0' * 64)
    with pytest.raises(ValueError, match='schedule and directed-link objectives'):
        exhaustive_lexicographic_result_record(result)

def test_full_a2_oracle_repairs_ascii_numeric_receiver_order_gap() -> None:
    workload, trees, profile, alternative = _a2_canonical_gap_case()
    result = solve_fixed_tree_lexicographic_exhaustive(
        workload,
        trees,
        profile,
    )

    assert result.status == 'optimal'
    assert result.schedule is not None
    assert (
        result.optimal_epoch_count,
        result.optimal_batch_count,
        result.optimal_maximum_directed_link_batches,
    ) == (2, 2, 1)
    assert result.full_fixed_tree_a2_objective_oracle is True
    assert [
        batch.receiver_pe for batch in result.schedule.batches
    ] == [10, 2]

    returned_objective = evaluate_a2_objective(
        result.schedule,
        profile=profile,
    ).objective
    alternative_objective = evaluate_a2_objective(
        alternative,
        profile=profile,
    ).objective
    assert returned_objective.scientific_tuple == (2, 2, 1, 2, 0)
    assert alternative_objective.scientific_tuple == (2, 2, 1, 2, 0)
    assert (
        returned_objective.selection_tuple
        < alternative_objective.selection_tuple
    )
    assert (
        encode_semantic_state_bytes(result.schedule)
        == returned_objective.canonical_state_bytes
    )
    assert (
        returned_objective.selection_tuple
        == _unpruned_bruteforce_selection(workload, trees, profile)
    )


def test_full_a2_oracle_result_record_binds_maximum_link_metric() -> None:
    workload, trees, profile, _alternative = _a2_canonical_gap_case()
    result = solve_fixed_tree_lexicographic_exhaustive(
        workload,
        trees,
        profile,
    )
    record = exhaustive_lexicographic_result_record(result)

    assert record['optimal_maximum_directed_link_batches'] == 1
    assert record['full_fixed_tree_a2_objective_oracle'] is True
    assert (
        record['claim_boundary']['full_fixed_tree_a2_objective_oracle']
        is True
    )
    with pytest.raises(ValueError, match='directed-link objectives'):
        replace(
            result,
            optimal_maximum_directed_link_batches=2,
        )


def test_epoch_actions_retain_each_ready_link_vector() -> None:
    workload, trees, profile, _alternative = _a2_canonical_gap_case()
    events, _maximum_resident, _maximum_payload = (
        lexicographic._fixed_tree_events(workload, trees)
    )
    directed_links = tuple(sorted({event.link for event in events}))
    actions, _visits = lexicographic._epoch_actions_exhaustive(
        0,
        events,
        profile,
        directed_links=directed_links,
        subset_cap=100,
        combination_cap=100,
    )

    assert {action.event_mask for action in actions} == {1, 2}
    assert {len(action.batches) for action in actions} == {1}
    assert {
        batch.slot for action in actions for batch in action.batches
    } == {0}
    assert {action.link_batch_counts for action in actions} == {
        (1, 0),
        (0, 1),
    }


def test_epoch_actions_include_every_packable_nonempty_subset() -> None:
    profile = _profile(
        profile_id='full-a2-packed-subsets',
        slots=1,
        batch_words=2,
        resident_words=2,
    )
    workload = WorkloadIR(
        MeshSpec(2, 1),
        (
            ValueDemand(0, 0, (0, 1), 1),
            ValueDemand(1, 0, (0, 1), 1),
        ),
        'full-a2-packed-subsets',
    )
    trees = tuple(
        MulticastTree(value_id, 0, (0, 1), ((0, 1),))
        for value_id in range(2)
    )
    events, _maximum_resident, _maximum_payload = (
        lexicographic._fixed_tree_events(workload, trees)
    )
    actions, _visits = lexicographic._epoch_actions_exhaustive(
        0,
        events,
        profile,
        directed_links=((0, 1),),
        subset_cap=100,
        combination_cap=100,
    )

    assert {action.event_mask for action in actions} == {1, 2, 3}
    packed = next(action for action in actions if action.event_mask == 3)
    assert len(packed.batches) == 1
    assert packed.batches[0].value_ids == (0, 1)
    assert packed.link_batch_counts == (1,)


def test_retained_frontier_cap_is_per_layer_not_cumulative() -> None:
    profile = _profile(
        profile_id='full-a2-frontier-chain',
        slots=1,
        batch_words=1,
        resident_words=1,
    )
    workload = WorkloadIR(
        MeshSpec(3, 1),
        (ValueDemand(0, 0, (0, 2), 1),),
        'full-a2-frontier-chain',
    )
    trees = (
        MulticastTree(0, 0, (0, 2), ((0, 1), (1, 2))),
    )
    completed = solve_fixed_tree_lexicographic_exhaustive(
        workload,
        trees,
        profile,
        options=FixedTreeExhaustiveOptions(max_layer_states=1),
    )
    assert completed.status == 'optimal'
    assert completed.explored_layer_state_count > 1
    assert max(completed.frontier_state_counts) == 1

    gap_workload, gap_trees, gap_profile, _alternative = (
        _a2_canonical_gap_case()
    )
    capped = solve_fixed_tree_lexicographic_exhaustive(
        gap_workload,
        gap_trees,
        gap_profile,
        options=FixedTreeExhaustiveOptions(max_layer_states=1),
    )
    assert capped.status == 'capped'
    assert capped.capped_reason is not None
    assert 'retained=2, cap=1' in capped.capped_reason


def test_full_a2_oracle_matches_unpruned_randomized_tiny_reference() -> None:
    rng = random.Random(0xA2F17E)
    adjacent_edges = (
        (0, 1),
        (1, 2),
        (0, 3),
        (1, 4),
        (2, 5),
        (3, 4),
        (4, 5),
    )
    for case_index in range(12):
        value_count = rng.randint(2, 5)
        chosen_edges = tuple(
            rng.choice(adjacent_edges) for _ in range(value_count)
        )
        workload = WorkloadIR(
            MeshSpec(3, 2),
            tuple(
                ValueDemand(
                    value_id,
                    sender,
                    (sender, receiver),
                    1,
                )
                for value_id, (sender, receiver) in enumerate(
                    chosen_edges
                )
            ),
            f'full-a2-random-{case_index}',
        )
        trees = tuple(
            MulticastTree(
                value_id,
                sender,
                (sender, receiver),
                ((sender, receiver),),
            )
            for value_id, (sender, receiver) in enumerate(chosen_edges)
        )
        profile = _profile(
            profile_id=f'full-a2-random-{case_index}',
            slots=rng.randint(1, 2),
            batch_words=rng.randint(1, 2),
            resident_words=value_count,
        )

        result = solve_fixed_tree_lexicographic_exhaustive(
            workload,
            trees,
            profile,
        )
        assert result.status == 'optimal'
        assert result.schedule is not None
        production = evaluate_a2_objective(
            result.schedule,
            profile=profile,
        ).objective.selection_tuple
        assert production == _unpruned_bruteforce_selection(
            workload,
            trees,
            profile,
        )


def test_batch_stage_limit_retains_only_the_epoch_proof(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    pytest.importorskip('scipy')
    import waferqeq_compiler.lexicographic_fixed_tree as lexicographic

    workload, trees, profile, incumbent = _two_epoch_packing_case()
    original_run_milp = lexicographic._run_milp

    def incomplete(model, options):
        solved = original_run_milp(model, options)
        return SimpleNamespace(
            status=1,
            success=False,
            message='node limit',
            x=solved.x,
            fun=solved.fun,
            mip_dual_bound=solved.mip_dual_bound,
            mip_gap=solved.mip_gap,
            mip_node_count=solved.mip_node_count,
        )

    monkeypatch.setattr(lexicographic, '_run_milp', incomplete)
    result = solve_fixed_tree_lexicographic_milp(
        workload,
        trees,
        profile,
        incumbent=incumbent,
    )
    record = lexicographic_milp_result_record(result)

    assert result.status == 'capped'
    assert result.capped_phase == 'batch'
    assert result.epoch_optimality_proven is True
    assert result.optimal_epoch_count == 2
    assert result.batch_optimality_at_epoch_proven is False
    assert result.optimal_batch_count is None
    assert result.schedule is None
    assert record['claim_boundary']['capped_means_infeasible'] is False
    assert record['capped_batch_stage_diagnostics']['solver_status'] == 1
    assert record['capped_batch_stage_diagnostics']['formal_certificate'] is False
    assert result.batch_stage_integer_incumbent_objective == 2
    assert result.batch_stage_primal_bound_hex == float(2).hex()
    assert result.batch_stage_dual_bound_hex == float(2).hex()
    assert result.batch_stage_mip_gap_hex == float(0).hex()
    assert record['capped_reason'].endswith('message=node limit')


def test_canonicalization_cap_preserves_E_and_B_but_no_schedule() -> None:
    pytest.importorskip('scipy')
    workload, trees, profile, incumbent = _two_epoch_packing_case()

    result = solve_fixed_tree_lexicographic_milp(
        workload,
        trees,
        profile,
        incumbent=incumbent,
        canonicalization_query_limit=0,
    )
    record = lexicographic_milp_result_record(result)

    assert result.status == 'capped'
    assert result.capped_phase == 'canonicalization'
    assert result.epoch_optimality_proven is True
    assert result.batch_optimality_at_epoch_proven is True
    assert result.canonicalization_completed is False
    assert (result.optimal_epoch_count, result.optimal_batch_count) == (2, 2)
    assert result.canonicalization_queries_completed == 0
    assert result.schedule is None
    assert result.verification is None
    assert result.batch_certificate is None
    assert result.batch_stage_solver_status == 0
    assert result.batch_stage_integer_incumbent_objective == 2
    assert result.batch_stage_primal_bound_hex == float(2).hex()
    assert result.batch_stage_dual_bound_hex == float(2).hex()
    assert result.batch_stage_mip_gap_hex == float(0).hex()
    assert record['completed_proofs'] == {
        'epoch_optimality': True,
        'batch_optimality_at_proven_epoch': True,
        'canonical_witness': False,
    }
    diagnostics = record['capped_batch_stage_diagnostics']
    assert diagnostics['numerical_primal_incumbent_hex'] == float(2).hex()
    assert diagnostics['numerical_dual_lower_bound_hex'] == float(2).hex()
    assert diagnostics['formal_certificate'] is False


def test_agreement_rejects_transplanted_inputs() -> None:
    pytest.importorskip('scipy')
    workload, trees, profile, incumbent = _two_epoch_packing_case()
    milp = solve_fixed_tree_lexicographic_milp(
        workload,
        trees,
        profile,
        incumbent=incumbent,
    )
    exhaustive = solve_fixed_tree_lexicographic_exhaustive(
        workload,
        trees,
        profile,
    )

    with pytest.raises(
        LexicographicAgreementError,
        match='bound to different inputs',
    ):
        verify_lexicographic_agreement(
            workload,
            trees,
            replace(profile, profile_id='transplanted-profile'),
            milp,
            exhaustive,
        )


def test_result_hashes_are_python_hash_seed_stable() -> None:
    pytest.importorskip('scipy')
    repository = Path(__file__).resolve().parents[1]
    script = r'''
import json
from waferqeq_compiler import (
    AbstractProfile, MeshSpec, MulticastTree, ScheduleIR, TransferBatch,
    ValueDemand, WorkloadIR, abstract_profile_sha256)
from waferqeq_compiler.lexicographic_fixed_tree import (
    exhaustive_lexicographic_result_sha256,
    lexicographic_agreement_sha256,
    lexicographic_milp_result_sha256,
    solve_fixed_tree_lexicographic_exhaustive,
    solve_fixed_tree_lexicographic_milp,
    verify_lexicographic_agreement)
p = AbstractProfile('seed-stable', 2, 3, 1, 1, 3,
    (('receiver:recv0', 1), ('sender:send0', 1)))
w = WorkloadIR(MeshSpec(3, 1), (
    ValueDemand(0, 0, (0, 1, 2), 2),
    ValueDemand(1, 0, (0, 1, 2), 1)), 'seed-stable')
t = tuple(MulticastTree(i, 0, (0, 1, 2), ((0, 1), (1, 2)))
          for i in range(2))
s = ScheduleIR(w, t, (
    TransferBatch(0, 0, 0, 1, (0,)),
    TransferBatch(0, 1, 0, 1, (1,)),
    TransferBatch(1, 0, 1, 2, (0,)),
    TransferBatch(1, 1, 1, 2, (1,))),
    abstract_profile_sha256(p), 'seed-stable-incumbent')
m = solve_fixed_tree_lexicographic_milp(w, t, p, incumbent=s)
e = solve_fixed_tree_lexicographic_exhaustive(w, t, p)
a = verify_lexicographic_agreement(w, t, p, m, e)
print(json.dumps([
    lexicographic_milp_result_sha256(m),
    exhaustive_lexicographic_result_sha256(e),
    lexicographic_agreement_sha256(a),
    m.optimal_epoch_count,
    m.optimal_batch_count], separators=(',', ':')))
'''
    outputs: list[object] = []
    for seed in ('0', '1', '777'):
        environment = os.environ.copy()
        environment['PYTHONHASHSEED'] = seed
        existing = environment.get('PYTHONPATH')
        source = str(repository / 'src')
        environment['PYTHONPATH'] = (
            source if not existing else source + os.pathsep + existing
        )
        completed = subprocess.run(
            [sys.executable, '-c', script],
            cwd=repository,
            env=environment,
            check=True,
            capture_output=True,
            text=True,
        )
        outputs.append(json.loads(completed.stdout))

    assert outputs[0] == outputs[1]
    assert outputs[0][-2:] == [2, 2]
