from __future__ import annotations

from dataclasses import FrozenInstanceError, replace
from itertools import product
import json
import os
from pathlib import Path
import random
import subprocess
import sys

import pytest

import waferqeq_compiler.frontier_v2 as a11
import waferqeq_compiler.incremental_a12 as a12_module
from waferqeq_compiler.bmatching import CapacityCandidate
from waferqeq_compiler.frontier import TreeOperation
from waferqeq_compiler.frontier_v2 import (
    DUE_FIRST_BMATCHING_ADMISSION,
    REVERSE_URGENCY_GREEDY_ADMISSION,
    BackwardSchedulerConfig,
    attempt_fixed_tree_horizon_backward,
)
from waferqeq_compiler.incremental_a12 import (
    A12_MATCHING_BOUNDARY,
    AdmissionMatchA12,
    AdmissionRequestA12,
    DeadlineBucketsA12,
    InjectedAdmissionPolicyA12,
    LinkReadyIndexA12,
    attempt_prepared_fixed_tree_horizon_a12,
    prepare_fixed_tree_problem_a12,
)
from waferqeq_compiler.ir import (
    AbstractProfile,
    MeshSpec,
    MulticastTree,
    ValueDemand,
    WorkloadIR,
)
from waferqeq_compiler.packing import (
    FALLBACK_MODE,
    PackingItem,
    PackingLimits,
    generate_pack_candidates,
)


REPO = Path(__file__).resolve().parents[1]


def _profile(
    label: str,
    *,
    capacity: int = 4,
    slots: int = 1,
    outgoing: int = 1,
    incoming: int = 1,
    sender_resources: int = 1,
    receiver_resources: int = 1,
) -> AbstractProfile:
    return AbstractProfile(
        profile_id=f'a12-incremental-test:{label}',
        slots_per_epoch=slots,
        max_batch_words=capacity,
        max_outgoing_batches_per_pe_slot=outgoing,
        max_incoming_batches_per_pe_slot=incoming,
        max_resident_words_per_pe=1_000_000,
        resource_capacities=(
            ('receiver:recv0', receiver_resources),
            ('sender:send0', sender_resources),
        ),
    )


def _legacy_admission(policy_id: str) -> InjectedAdmissionPolicyA12:
    '''Inject the sealed A1.1 policy without putting matching into A1.2.'''

    def selector(request: AdmissionRequestA12) -> tuple[AdmissionMatchA12, ...]:
        packs = {
            candidate.candidate_id: a11._LinkPack(
                candidate_id=candidate.candidate_id,
                link=candidate.link,
                operation_ids=candidate.operation_ids,
                value_ids=candidate.value_ids,
                payload_words=candidate.payload_words,
                due_operation_count=candidate.due_operation_count,
                due_payload_words=candidate.due_payload_words,
                maximum_earliest_epoch=candidate.maximum_earliest_epoch,
                sum_earliest_epochs=candidate.sum_earliest_epochs,
            )
            for candidate in request.candidates
        }
        candidates = tuple(
            CapacityCandidate(
                candidate_id=candidate.candidate_id,
                sender_pe=candidate.link[0],
                receiver_pe=candidate.link[1],
                priority=candidate.matching_priority,
            )
            for candidate in request.candidates
        )
        audit = a11._AuditAccumulator(policy_id)
        if policy_id == DUE_FIRST_BMATCHING_ADMISSION:
            selected = a11._due_first_bmatching_admission(
                candidates,
                packs,
                profile=request.profile,
                send_inventory=request.sender_inventory,
                receive_inventory=request.receiver_inventory,
                audit=audit,
            )
        elif policy_id == REVERSE_URGENCY_GREEDY_ADMISSION:
            selected = a11._reverse_urgency_greedy_admission(
                candidates,
                profile=request.profile,
                send_inventory=request.sender_inventory,
                receive_inventory=request.receiver_inventory,
                audit=audit,
            )
        else:
            raise AssertionError('test requested an unknown A1.1 policy')
        return tuple(
            AdmissionMatchA12(
                candidate_id=match.candidate_id,
                sender_resource=match.sender_resource,
                receiver_resource=match.receiver_resource,
            )
            for match in selected
        )

    return InjectedAdmissionPolicyA12(policy_id=policy_id, selector=selector)


def _candidate_semantics(candidate_set) -> tuple[object, ...]:
    return (
        candidate_set.mode,
        candidate_set.guarantee,
        candidate_set.candidates,
        candidate_set.best,
        candidate_set.optimal_payload_words,
        candidate_set.reachable_payload_count,
        candidate_set.candidates_truncated,
        candidate_set.fallback_reason,
    )


def _manual_link_operations(
    specifications: tuple[tuple[int, int], ...],
) -> tuple[TreeOperation, ...]:
    return tuple(
        TreeOperation(
            operation_id=operation_id,
            value_id=operation_id,
            sender_pe=0,
            receiver_pe=1,
            payload_words=payload,
            parent_operation_id=None,
            earliest_epoch=deadline,
            remaining_tail_epochs=0,
        )
        for operation_id, (payload, deadline) in enumerate(specifications)
    )


def _full_pack_candidates(
    operations: tuple[TreeOperation, ...],
    *,
    live_ids: tuple[int, ...],
    epoch: int,
    capacity: int,
    limits: PackingLimits,
):
    return generate_pack_candidates(
        tuple(
            PackingItem(
                operation_id=operation.operation_id,
                operation_key=operation.key,
                payload_words=operation.payload_words,
                priority=(
                    -int(operation.earliest_epoch == epoch),
                    -operation.earliest_epoch,
                ),
            )
            for operation in operations
            if operation.operation_id in live_ids
        ),
        capacity_words=capacity,
        limits=limits,
    )


def _assert_attempt_decisions_equal(a11_attempt, a12_attempt) -> None:
    assert a12_attempt.status == a11_attempt.status
    assert a12_attempt.operation_count == a11_attempt.operation_count
    assert (
        a12_attempt.scheduled_operation_count
        == a11_attempt.scheduled_operation_count
    )
    if a11_attempt.status == 'failed':
        assert a12_attempt.failure == a11_attempt.failure
        assert a12_attempt.schedule is None
        return
    assert a11_attempt.schedule is not None
    assert a12_attempt.schedule is not None
    assert a12_attempt.schedule.batches == a11_attempt.schedule.batches
    assert a12_attempt.verification is not None
    assert a11_attempt.verification is not None
    assert replace(
        a12_attempt.verification,
        schedule_sha256='identity-only-difference',
    ) == replace(
        a11_attempt.verification,
        schedule_sha256='identity-only-difference',
    )
    assert (
        dict(a12_attempt.schedule.provenance)['matching_boundary']
        == A12_MATCHING_BOUNDARY
    )
    assert a12_attempt.audit.matching_remediation_implemented is False
    assert a12_attempt.audit.frozen_counter_ledger_claimed is False


def test_preparation_is_immutable_csr_complete_and_reused(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    workload = WorkloadIR(
        MeshSpec(2, 2),
        (ValueDemand(0, 0, (0, 2, 3), 2),),
        'a12-preparation-branch',
    )
    trees = (
        MulticastTree(
            0,
            0,
            (0, 2, 3),
            ((0, 1), (0, 2), (1, 3)),
        ),
    )
    profile = _profile('preparation-branch', capacity=4, outgoing=2)

    first = prepare_fixed_tree_problem_a12(workload, trees, profile)
    second = prepare_fixed_tree_problem_a12(workload, trees, profile)

    assert first == second
    assert first.prepared_problem_sha256 == second.prepared_problem_sha256
    assert first.child_offsets == (0, 1, 1, 1)
    assert first.child_ids == (2,)
    assert first.initial_unscheduled_child_counts == (1, 0, 0)
    assert first.initial_leaf_operation_ids == (1, 2)
    assert first.deadline_values == (0, 1)
    assert first.deadline_initial_counts == (2, 1)
    assert sum(
        len(entry.operation_ids) for entry in first.ready_classes
    ) == len(first.operations)
    with pytest.raises(FrozenInstanceError):
        first.child_ids = ()  # type: ignore[misc]

    legacy = attempt_fixed_tree_horizon_backward(
        workload,
        trees,
        profile,
        horizon=2,
    )
    monkeypatch.setattr(
        a12_module,
        'build_tree_operations',
        lambda *_args, **_kwargs: (_ for _ in ()).throw(
            AssertionError('attempt rebuilt immutable operations')
        ),
    )
    incremental = attempt_prepared_fixed_tree_horizon_a12(
        first,
        horizon=2,
        admission=_legacy_admission(DUE_FIRST_BMATCHING_ADMISSION),
    )
    _assert_attempt_decisions_equal(legacy, incremental)


def test_deadline_buckets_have_a_monotone_maximum_and_exact_suffixes() -> None:
    workload = WorkloadIR(
        MeshSpec(5, 1),
        (ValueDemand(0, 0, (0, 4), 1),),
        'a12-deadline-chain',
    )
    trees = (
        MulticastTree(
            0,
            0,
            (0, 4),
            ((0, 1), (1, 2), (2, 3), (3, 4)),
        ),
    )
    prepared = prepare_fixed_tree_problem_a12(
        workload,
        trees,
        _profile('deadline-chain'),
    )
    buckets = DeadlineBucketsA12(prepared)

    observed_maxima: list[int | None] = [buckets.greatest_live_deadline]
    for operation_id in (1, 3, 0, 2):
        before = buckets.greatest_live_deadline
        buckets.remove(operation_id)
        after = buckets.greatest_live_deadline
        assert before is None or after is None or after <= before
        observed_maxima.append(after)
        live = buckets.all_live_operation_ids()
        expected = max(
            (
                prepared.deadlines_by_operation[index]
                for index in live
            ),
            default=None,
        )
        assert after == expected
        for threshold in range(4):
            assert buckets.live_operation_ids_at_or_after(threshold) == tuple(
                index
                for index in live
                if prepared.deadlines_by_operation[index] >= threshold
            )
            assert buckets.live_operation_ids_after(threshold) == tuple(
                index
                for index in live
                if prepared.deadlines_by_operation[index] > threshold
            )

    assert observed_maxima == [3, 3, 2, 2, None]
    assert buckets.live_count == 0
    assert buckets.maximum_pointer_step_count == len(
        prepared.deadline_values
    )
    with pytest.raises(ValueError, match='already removed'):
        buckets.remove(2)


def test_floor_capacity_view_matches_full_a11_on_exhaustive_small_inputs() -> None:
    limits = PackingLimits(
        max_exact_capacity_words=20,
        max_exact_items=100,
        max_exact_transitions=100_000,
        max_candidates=100,
    )
    case_count = 0
    for capacity in range(1, 5):
        choices = tuple(
            (payload, deadline)
            for payload in range(1, capacity + 1)
            for deadline in range(3)
        )
        floor_bound = sum(capacity // payload for payload in range(1, capacity + 1))
        for item_count in range(1, 5):
            for specifications in product(choices, repeat=item_count):
                operations = _manual_link_operations(tuple(specifications))
                index = LinkReadyIndexA12(
                    operations,
                    link=(0, 1),
                    capacity_words=capacity,
                )
                for operation in operations:
                    index.insert(operation.operation_id)
                decision = index.packing_decision(epoch=2, limits=limits)
                full = _full_pack_candidates(
                    operations,
                    live_ids=tuple(range(item_count)),
                    epoch=2,
                    capacity=capacity,
                    limits=limits,
                )

                assert decision.status == 'exact'
                assert decision.view is not None
                assert decision.candidates is not None
                assert _candidate_semantics(decision.candidates) == (
                    _candidate_semantics(full)
                )
                assert len(decision.view.items) <= floor_bound
                assert (
                    decision.view.logical_facts.item_count
                    == item_count
                )
                assert index.ready_count == item_count
                case_count += 1

    assert case_count == 31_674


def test_persistent_randomized_views_equal_full_a11_after_updates() -> None:
    generator = random.Random(4_219_337)
    limits = PackingLimits(
        max_exact_capacity_words=64,
        max_exact_items=256,
        max_exact_transitions=100_000,
        max_candidates=128,
    )
    reduced_case_count = 0
    for _ in range(250):
        capacity = generator.randint(4, 30)
        epoch = generator.randint(0, 8)
        item_count = generator.randint(1, 100)
        specifications = tuple(
            (
                generator.randint(1, capacity),
                generator.randint(0, epoch),
            )
            for _ in range(item_count)
        )
        operations = _manual_link_operations(specifications)
        index = LinkReadyIndexA12(
            operations,
            link=(0, 1),
            capacity_words=capacity,
        )
        live = set(range(item_count))
        insertion_order = list(live)
        generator.shuffle(insertion_order)
        for operation_id in insertion_order:
            index.insert(operation_id)
        removed = generator.sample(
            sorted(live),
            k=generator.randint(0, max(0, item_count - 1)),
        )
        for operation_id in removed:
            index.remove(operation_id)
            live.remove(operation_id)
        reinserted = generator.sample(
            removed,
            k=generator.randint(0, len(removed)),
        )
        for operation_id in reinserted:
            index.insert(operation_id)
            live.add(operation_id)

        decision = index.packing_decision(epoch=epoch, limits=limits)
        full = _full_pack_candidates(
            operations,
            live_ids=tuple(sorted(live)),
            epoch=epoch,
            capacity=capacity,
            limits=limits,
        )
        assert decision.status == 'exact'
        assert decision.view is not None
        assert decision.candidates is not None
        assert _candidate_semantics(decision.candidates) == (
            _candidate_semantics(full)
        )
        assert index.ready_count == len(live)
        assert index.total_payload_words == sum(
            operations[operation_id].payload_words
            for operation_id in live
        )
        assert index.generation == item_count + len(removed) + len(reinserted)
        assert len(decision.view.items) <= decision.view.bound_item_count
        if len(decision.view.items) < len(live):
            reduced_case_count += 1

    assert reduced_case_count >= 100


def test_logical_a11_fallback_routes_fail_closed_before_bounded_dp() -> None:
    operations = _manual_link_operations(((1, 0),) * 10)
    index = LinkReadyIndexA12(
        operations,
        link=(0, 1),
        capacity_words=5,
    )
    for operation in operations:
        index.insert(operation.operation_id)
    limits = PackingLimits(
        max_exact_items=4,
        max_exact_transitions=10_000,
    )

    full = _full_pack_candidates(
        operations,
        live_ids=tuple(range(10)),
        epoch=0,
        capacity=5,
        limits=limits,
    )
    decision = index.packing_decision(epoch=0, limits=limits)

    assert full.mode == FALLBACK_MODE
    assert full.fallback_reason == 'item-limit'
    assert decision.status == 'unsupported-a11-fallback'
    assert decision.fallback_reason == full.fallback_reason
    assert decision.view is None
    assert decision.candidates is None
    with pytest.raises(ValueError, match='outside exact packing mode'):
        index.bounded_view(epoch=0, limits=limits)


def _one_hop_workload(
    links: tuple[tuple[int, int], ...],
    payloads: tuple[int, ...],
    *,
    label: str,
) -> tuple[WorkloadIR, tuple[MulticastTree, ...]]:
    demands = tuple(
        ValueDemand(
            value_id,
            sender,
            tuple(sorted((sender, receiver))),
            payloads[value_id],
        )
        for value_id, (sender, receiver) in enumerate(links)
    )
    trees = tuple(
        MulticastTree(
            value_id,
            sender,
            tuple(sorted((sender, receiver))),
            ((sender, receiver),),
        )
        for value_id, (sender, receiver) in enumerate(links)
    )
    return WorkloadIR(MeshSpec(3, 1), demands, label), trees


def test_full_attempt_decisions_equal_a11_on_exhaustive_small_frontiers() -> None:
    links = ((0, 1), (1, 0), (1, 2), (2, 1))
    policies = (
        DUE_FIRST_BMATCHING_ADMISSION,
        REVERSE_URGENCY_GREEDY_ADMISSION,
    )
    case_count = 0
    for value_count in (1, 2):
        for active_links in product(links, repeat=value_count):
            for payloads in product((1, 2, 3), repeat=value_count):
                workload, trees = _one_hop_workload(
                    tuple(active_links),
                    tuple(payloads),
                    label=f'a12-exhaustive-{case_count}',
                )
                for slots, endpoint_capacity in product((1, 2), repeat=2):
                    profile = _profile(
                        f'exhaustive-{case_count}-{slots}-{endpoint_capacity}',
                        capacity=3,
                        slots=slots,
                        outgoing=endpoint_capacity,
                        incoming=endpoint_capacity,
                        sender_resources=endpoint_capacity,
                        receiver_resources=endpoint_capacity,
                    )
                    prepared = prepare_fixed_tree_problem_a12(
                        workload,
                        trees,
                        profile,
                    )
                    for horizon in range(3):
                        for policy in policies:
                            legacy = attempt_fixed_tree_horizon_backward(
                                workload,
                                trees,
                                profile,
                                horizon=horizon,
                                config=BackwardSchedulerConfig(
                                    admission_policy=policy
                                ),
                            )
                            incremental = (
                                attempt_prepared_fixed_tree_horizon_a12(
                                    prepared,
                                    horizon=horizon,
                                    admission=_legacy_admission(policy),
                                )
                            )
                            _assert_attempt_decisions_equal(
                                legacy,
                                incremental,
                            )
                            case_count += 1

    assert case_count == 3_744


def _random_line_case(
    generator: random.Random,
    case_id: int,
) -> tuple[
    WorkloadIR,
    tuple[MulticastTree, ...],
    AbstractProfile,
    int,
]:
    width = 5
    capacity = generator.randint(1, 8)
    value_count = generator.randint(1, 7)
    demands: list[ValueDemand] = []
    trees: list[MulticastTree] = []
    for value_id in range(value_count):
        root, terminal = generator.sample(range(width), 2)
        if root < terminal:
            edges = tuple((pe, pe + 1) for pe in range(root, terminal))
        else:
            edges = tuple(
                sorted((pe, pe - 1) for pe in range(root, terminal, -1))
            )
        terminal_pes = tuple(sorted((root, terminal)))
        demands.append(
            ValueDemand(
                value_id,
                root,
                terminal_pes,
                generator.randint(1, capacity),
            )
        )
        trees.append(
            MulticastTree(
                value_id,
                root,
                terminal_pes,
                edges,
            )
        )
    endpoint_capacity = generator.randint(1, 2)
    resource_capacity = generator.randint(1, 2)
    profile = _profile(
        f'random-{case_id}',
        capacity=capacity,
        slots=generator.randint(1, 3),
        outgoing=endpoint_capacity,
        incoming=endpoint_capacity,
        sender_resources=resource_capacity,
        receiver_resources=resource_capacity,
    )
    return (
        WorkloadIR(
            MeshSpec(width, 1),
            tuple(demands),
            f'a12-random-line-{case_id}',
        ),
        tuple(trees),
        profile,
        generator.randint(0, 8),
    )


def test_full_attempt_decisions_equal_a11_on_randomized_development_cases() -> None:
    generator = random.Random(7_744_103)
    policies = (
        DUE_FIRST_BMATCHING_ADMISSION,
        REVERSE_URGENCY_GREEDY_ADMISSION,
    )
    feasible_count = 0
    failed_count = 0
    for case_id in range(200):
        workload, trees, profile, horizon = _random_line_case(
            generator,
            case_id,
        )
        prepared = prepare_fixed_tree_problem_a12(workload, trees, profile)
        for policy in policies:
            legacy = attempt_fixed_tree_horizon_backward(
                workload,
                trees,
                profile,
                horizon=horizon,
                config=BackwardSchedulerConfig(admission_policy=policy),
            )
            incremental = attempt_prepared_fixed_tree_horizon_a12(
                prepared,
                horizon=horizon,
                admission=_legacy_admission(policy),
            )
            _assert_attempt_decisions_equal(legacy, incremental)
            if legacy.status == 'feasible':
                feasible_count += 1
            else:
                failed_count += 1

    assert feasible_count > 0
    assert failed_count > 0


def test_parent_unlocked_in_an_epoch_is_not_visible_until_next_epoch() -> None:
    workload = WorkloadIR(
        MeshSpec(3, 1),
        (ValueDemand(0, 0, (0, 2), 1),),
        'a12-no-same-epoch-parent',
    )
    trees = (
        MulticastTree(0, 0, (0, 2), ((0, 1), (1, 2))),
    )
    profile = _profile(
        'no-same-epoch-parent',
        slots=3,
    )
    prepared = prepare_fixed_tree_problem_a12(workload, trees, profile)

    too_short = attempt_prepared_fixed_tree_horizon_a12(
        prepared,
        horizon=1,
        admission=_legacy_admission(DUE_FIRST_BMATCHING_ADMISSION),
    )
    exact = attempt_prepared_fixed_tree_horizon_a12(
        prepared,
        horizon=2,
        admission=_legacy_admission(DUE_FIRST_BMATCHING_ADMISSION),
    )

    assert too_short.status == 'failed'
    assert too_short.failure is not None
    assert too_short.failure.kind == 'earliest-window-missed'
    assert exact.schedule is not None
    assert tuple(
        (batch.epoch, batch.slot, batch.sender_pe, batch.receiver_pe)
        for batch in exact.schedule.batches
    ) == ((0, 0, 0, 1), (1, 0, 1, 2))


def test_incremental_slice_is_hash_seed_independent() -> None:
    code = '''
import json
from waferqeq_compiler.frontier import TreeOperation
from waferqeq_compiler.incremental_a12 import LinkReadyIndexA12
from waferqeq_compiler.packing import PackingLimits
ops = tuple(
    TreeOperation(i, i, 0, 1, payload, None, deadline, 0)
    for i, (payload, deadline) in enumerate(
        ((1, 2), (1, 1), (1, 0), (2, 2), (2, 1), (3, 0), (3, 2))
    )
)
index = LinkReadyIndexA12(ops, link=(0, 1), capacity_words=4)
for operation_id in {6, 2, 5, 1, 4, 0, 3}:
    index.insert(operation_id)
decision = index.packing_decision(
    epoch=2,
    limits=PackingLimits(max_candidates=20),
)
print(json.dumps({
    'bounded_ids': [item.operation_id for item in decision.view.items],
    'candidate_ids': [
        list(candidate.operation_ids)
        for candidate in decision.candidates.candidates
    ],
    'histogram': index.payload_histogram,
}, sort_keys=True, separators=(',', ':')))
'''
    outputs = []
    for seed in ('0', '1', '777'):
        environment = dict(os.environ)
        environment['PYTHONHASHSEED'] = seed
        environment['PYTHONPATH'] = str(REPO / 'src')
        outputs.append(
            subprocess.check_output(
                [sys.executable, '-c', code],
                cwd=REPO,
                env=environment,
                text=True,
            ).strip()
        )
    assert outputs[1:] == outputs[:-1]
    assert json.loads(outputs[0])['bounded_ids']


def test_matching_is_mandatory_injected_and_never_claimed_implemented() -> None:
    workload, trees = _one_hop_workload(
        ((0, 1),),
        (1,),
        label='a12-matching-boundary',
    )
    prepared = prepare_fixed_tree_problem_a12(
        workload,
        trees,
        _profile('matching-boundary'),
    )
    with pytest.raises(TypeError):
        attempt_prepared_fixed_tree_horizon_a12(  # type: ignore[call-arg]
            prepared,
            horizon=1,
        )

    attempt = attempt_prepared_fixed_tree_horizon_a12(
        prepared,
        horizon=1,
        admission=_legacy_admission(DUE_FIRST_BMATCHING_ADMISSION),
    )
    assert attempt.audit.matching_remediation_implemented is False
    assert attempt.audit.matching_injection_call_count == 1
    assert A12_MATCHING_BOUNDARY in dict(
        attempt.schedule.provenance  # type: ignore[union-attr]
    ).values()
