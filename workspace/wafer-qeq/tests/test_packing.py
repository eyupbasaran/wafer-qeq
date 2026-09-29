from __future__ import annotations

import json
import os
from pathlib import Path
import random
import subprocess
import sys

import pytest

from waferqeq_compiler.packing import (
    EXACT_GUARANTEE,
    EXACT_MODE,
    FALLBACK_GUARANTEE,
    FALLBACK_MODE,
    PACKING_ALGORITHM,
    PACKING_OBJECTIVE,
    PackingItem,
    PackingLimits,
    generate_pack_candidates,
    pack_items,
)


REPO = Path(__file__).resolve().parents[1]


def _items(
    payloads: tuple[int, ...],
    priorities: tuple[tuple[int, ...], ...] | None = None,
) -> tuple[PackingItem, ...]:
    active_priorities = priorities or ((),) * len(payloads)
    return tuple(
        PackingItem(
            operation_id=index,
            operation_key=(index, index % 3, index % 2),
            payload_words=payload,
            priority=active_priorities[index],
        )
        for index, payload in enumerate(payloads)
    )


def _brute_best(
    items: tuple[PackingItem, ...],
    capacity_words: int,
) -> tuple[int, ...]:
    canonical = tuple(sorted(items, key=lambda item: item.canonical_key))
    best_key: tuple[object, ...] | None = None
    best_ids: tuple[int, ...] | None = None
    for mask in range(1, 1 << len(canonical)):
        chosen = tuple(
            item
            for index, item in enumerate(canonical)
            if mask & (1 << index)
        )
        payload = sum(item.payload_words for item in chosen)
        if payload > capacity_words:
            continue
        priority_arity = len(chosen[0].priority)
        aggregate_priority = tuple(
            sum(item.priority[component] for item in chosen)
            for component in range(priority_arity)
        )
        operation_keys = tuple(item.operation_key for item in chosen)
        operation_ids = tuple(item.operation_id for item in chosen)
        key = (
            capacity_words - payload,
            aggregate_priority,
            -len(chosen),
            operation_keys,
            operation_ids,
        )
        if best_key is None or key < best_key:
            best_key = key
            best_ids = operation_ids
    assert best_ids is not None
    return best_ids


def test_packing_gap_is_two_canonical_full_packs() -> None:
    items = _items((6, 5, 3, 2, 2, 2))
    first = generate_pack_candidates(items, capacity_words=10)
    plan = pack_items(items, capacity_words=10)

    assert first.mode == EXACT_MODE
    assert PACKING_ALGORITHM == 'capacity-bounded-pack-candidates-v1'
    assert PACKING_OBJECTIVE == 'max-payload-min-additive-priority-max-count-v1'
    assert first.guarantee == EXACT_GUARANTEE
    assert first.single_batch_objective_optimal is True
    assert first.best is not None
    assert first.best.operation_ids == (0, 3, 4)
    assert first.best.payload_words == 10
    assert first.best.is_full
    assert [pack.operation_ids for pack in plan.packs] == [
        (0, 3, 4),
        (1, 2, 5),
    ]
    assert all(pack.payload_words == 10 for pack in plan.packs)
    assert plan.pack_count == 2
    assert plan.volume_lower_bound_packs == 2
    assert plan.pack_count_optimality_proven is True
    assert plan.pack_count_proof == 'matched-volume-lower-bound'
    assert plan.global_partition_search_performed is False


def test_exact_candidates_expose_canonical_payload_frontier() -> None:
    decision = generate_pack_candidates(
        _items((2, 3, 5)),
        capacity_words=8,
        limits=PackingLimits(max_candidates=20),
    )

    assert decision.mode == EXACT_MODE
    assert decision.reachable_payload_count == 5
    assert {candidate.payload_words for candidate in decision.candidates} == {
        2,
        3,
        5,
        7,
        8,
    }
    assert decision.returned_payload_frontier_complete
    assert decision.optimal_payload_words == 8
    assert decision.best is not None
    assert decision.best.operation_ids == (1, 2)


def test_exact_candidate_output_cap_preserves_best_and_marks_truncation() -> None:
    decision = generate_pack_candidates(
        _items((1, 2, 3, 4)),
        capacity_words=7,
        limits=PackingLimits(max_candidates=2),
    )

    assert decision.mode == EXACT_MODE
    assert len(decision.candidates) == 2
    assert decision.candidates_truncated
    assert not decision.returned_payload_frontier_complete
    assert decision.best is not None
    assert decision.best.payload_words == 7
    assert decision.optimal_payload_words == 7


def test_exact_ties_use_priority_then_count_then_canonical_key() -> None:
    priority_tie = _items((5, 5), ((1, 0), (0, 9)))
    priority = generate_pack_candidates(priority_tie, capacity_words=5)
    assert priority.best is not None
    assert priority.best.operation_ids == (1,)
    assert priority.best.aggregate_priority == (0, 9)

    count = generate_pack_candidates(_items((6, 3, 3)), capacity_words=6)
    assert count.best is not None
    assert count.best.operation_ids == (1, 2)

    canonical = generate_pack_candidates(
        _items((6, 2, 2, 2)), capacity_words=10
    )
    assert canonical.best is not None
    assert canonical.best.operation_ids == (0, 1, 2)


def test_exact_selection_matches_independent_brute_force() -> None:
    generator = random.Random(91_771)
    for item_count in range(1, 9):
        for _ in range(60):
            capacity = generator.randint(2, 16)
            payloads = tuple(
                generator.randint(1, capacity) for _ in range(item_count)
            )
            priorities = tuple(
                (generator.randint(-3, 3), generator.randint(-3, 3))
                for _ in range(item_count)
            )
            items = list(_items(payloads, priorities))
            generator.shuffle(items)
            decision = generate_pack_candidates(
                tuple(items), capacity_words=capacity
            )
            assert decision.mode == EXACT_MODE
            assert decision.best is not None
            assert decision.best.operation_ids == _brute_best(
                tuple(items), capacity
            )


def test_exact_selection_is_permutation_invariant() -> None:
    items = _items((6, 5, 3, 2, 2, 2), ((1,), (0,), (2,), (3,), (3,), (3,)))
    forward = generate_pack_candidates(items, capacity_words=10)
    reverse = generate_pack_candidates(tuple(reversed(items)), capacity_words=10)

    assert forward == reverse


def test_exact_metamorphic_scaling_and_monotonicity() -> None:
    items = _items((6, 5, 3, 2, 2, 2))
    original = generate_pack_candidates(items, capacity_words=10)
    scaled = generate_pack_candidates(
        _items(tuple(payload * 7 for payload in (6, 5, 3, 2, 2, 2))),
        capacity_words=70,
    )
    assert original.best is not None and scaled.best is not None
    assert original.best.operation_ids == scaled.best.operation_ids
    assert scaled.gcd_scale_words == 7

    payload_by_capacity = []
    for capacity in range(6, 15):
        decision = generate_pack_candidates(items, capacity_words=capacity)
        assert decision.best is not None
        payload_by_capacity.append(decision.best.payload_words)
    assert payload_by_capacity == sorted(payload_by_capacity)

    base = generate_pack_candidates(_items((6, 3)), capacity_words=10)
    extended = generate_pack_candidates(_items((6, 3, 1)), capacity_words=10)
    assert base.best is not None and extended.best is not None
    assert extended.best.payload_words >= base.best.payload_words


def test_gcd_scaling_reduces_the_exact_state_bound() -> None:
    decision = generate_pack_candidates(
        _items((600, 400, 200)),
        capacity_words=1000,
        limits=PackingLimits(max_exact_capacity_words=2000),
    )

    assert decision.mode == EXACT_MODE
    assert decision.gcd_scale_words == 200
    assert decision.exact_transition_upper_bound == 18
    assert decision.best is not None
    assert decision.best.payload_words == 1000


def test_each_exact_cap_boundary_routes_deterministically() -> None:
    base = PackingLimits(
        max_exact_capacity_words=10,
        max_exact_items=2,
        max_exact_transitions=100,
    )
    at_capacity = generate_pack_candidates(
        _items((6, 6)), capacity_words=10, limits=base
    )
    above_capacity = generate_pack_candidates(
        _items((6, 6)), capacity_words=11, limits=base
    )
    assert at_capacity.mode == EXACT_MODE
    assert above_capacity.mode == FALLBACK_MODE
    assert above_capacity.fallback_reason == 'capacity-limit'

    at_items = generate_pack_candidates(
        _items((1, 1)), capacity_words=2, limits=base
    )
    above_items = generate_pack_candidates(
        _items((1, 1, 1)), capacity_words=3, limits=base
    )
    assert at_items.mode == EXACT_MODE
    assert above_items.mode == FALLBACK_MODE
    assert above_items.fallback_reason == 'item-limit'

    transition_items = _items((1, 1))
    at_transitions = generate_pack_candidates(
        transition_items,
        capacity_words=5,
        limits=PackingLimits(max_exact_transitions=6),
    )
    above_transitions = generate_pack_candidates(
        transition_items,
        capacity_words=5,
        limits=PackingLimits(max_exact_transitions=5),
    )
    assert at_transitions.mode == EXACT_MODE
    assert at_transitions.exact_transition_upper_bound == 6
    assert above_transitions.mode == FALLBACK_MODE
    assert above_transitions.fallback_reason == 'transition-limit'


def test_forced_fallback_is_deterministic_and_claims_no_optimum() -> None:
    items = _items((6, 5, 3, 2, 2, 2))
    limits = PackingLimits(max_exact_items=1)
    forward = generate_pack_candidates(
        items, capacity_words=10, limits=limits
    )
    reverse = generate_pack_candidates(
        tuple(reversed(items)), capacity_words=10, limits=limits
    )
    plan = pack_items(items, capacity_words=10, limits=limits)

    assert forward == reverse
    assert forward.mode == FALLBACK_MODE
    assert forward.guarantee == FALLBACK_GUARANTEE
    assert forward.fallback_reason == 'item-limit'
    assert forward.single_batch_objective_optimal is False
    assert forward.optimal_payload_words is None
    assert forward.reachable_payload_count is None
    assert plan.all_single_batch_selections_exact is False
    assert plan.pack_count_optimality_proven is False
    assert plan.pack_count_proof is None
    assert plan.guarantee == (
        'feasible-partition-no-global-pack-count-optimality-claim'
    )


def test_large_capacity_uses_bounded_fallback_without_state_allocation() -> None:
    decision = generate_pack_candidates(
        _items((400_000_000, 300_000_000, 200_000_000)),
        capacity_words=1_000_000_000,
    )

    assert decision.mode == FALLBACK_MODE
    assert decision.fallback_reason == 'capacity-limit'
    assert decision.transition_count == 9
    assert decision.best is not None
    assert decision.best.payload_words == 900_000_000
    assert decision.optimal_payload_words is None


def test_repeated_exact_selection_does_not_claim_global_bin_optimality() -> None:
    plan = pack_items(_items((2, 4, 4, 8, 6, 3, 3)), capacity_words=10)

    assert [pack.operation_ids for pack in plan.packs] == [
        (0, 1, 2),
        (4, 5),
        (3,),
        (6,),
    ]
    assert plan.all_single_batch_selections_exact is True
    assert plan.pack_count == 4
    assert plan.volume_lower_bound_packs == 3
    assert plan.pack_count_optimality_proven is False
    assert plan.pack_count_proof is None
    assert plan.global_partition_search_performed is False
    assert plan.guarantee == (
        'feasible-partition-no-global-pack-count-optimality-claim'
    )


def test_plan_covers_every_item_once_and_handles_empty_input() -> None:
    items = _items((4, 4, 4, 4, 1))
    plan = pack_items(tuple(reversed(items)), capacity_words=8)
    observed = tuple(
        operation_id for pack in plan.packs for operation_id in pack.operation_ids
    )
    assert sorted(observed) == list(range(len(items)))
    assert plan.total_payload_words == 17
    assert all(pack.payload_words <= 8 for pack in plan.packs)

    empty_decision = generate_pack_candidates((), capacity_words=8)
    empty_plan = pack_items((), capacity_words=8)
    assert empty_decision.mode == EXACT_MODE
    assert empty_decision.best is None
    assert empty_decision.optimal_payload_words == 0
    assert empty_plan.packs == ()
    assert empty_plan.pack_count == 0
    assert empty_plan.pack_count_optimality_proven is True


@pytest.mark.parametrize(
    'factory,match',
    (
        (lambda: PackingItem(True, (0,), 1), 'operation_id'),
        (lambda: PackingItem(0, (), 1), 'operation_key'),
        (lambda: PackingItem(0, (True,), 1), 'operation_key'),
        (lambda: PackingItem(0, (0,), True), 'payload_words'),
        (lambda: PackingItem(0, (0,), 0), 'payload_words'),
        (lambda: PackingItem(0, (0,), 1, (True,)), 'priority'),
        (
            lambda: PackingLimits(max_exact_capacity_words=True),
            'max_exact_capacity_words',
        ),
        (lambda: PackingLimits(max_exact_items=0), 'max_exact_items'),
        (
            lambda: PackingLimits(max_exact_transitions=-1),
            'max_exact_transitions',
        ),
        (lambda: PackingLimits(max_candidates=0), 'max_candidates'),
    ),
)
def test_scalar_and_tuple_validation(factory, match: str) -> None:
    with pytest.raises(ValueError, match=match):
        factory()


def test_frontier_validation_rejects_ambiguous_or_unschedulable_items() -> None:
    with pytest.raises(TypeError, match='must be a tuple'):
        generate_pack_candidates([], capacity_words=4)  # type: ignore[arg-type]
    with pytest.raises(ValueError, match='capacity_words'):
        generate_pack_candidates((), capacity_words=True)
    with pytest.raises(ValueError, match='operation IDs'):
        generate_pack_candidates(
            (PackingItem(0, (0,), 1), PackingItem(0, (1,), 1)),
            capacity_words=4,
        )
    with pytest.raises(ValueError, match='operation keys'):
        generate_pack_candidates(
            (PackingItem(0, (0,), 1), PackingItem(1, (0,), 1)),
            capacity_words=4,
        )
    with pytest.raises(ValueError, match='key arities'):
        generate_pack_candidates(
            (PackingItem(0, (0,), 1), PackingItem(1, (1, 0), 1)),
            capacity_words=4,
        )
    with pytest.raises(ValueError, match='priority arities'):
        generate_pack_candidates(
            (PackingItem(0, (0,), 1), PackingItem(1, (1,), 1, (0,))),
            capacity_words=4,
        )
    with pytest.raises(ValueError, match='exceeds capacity'):
        generate_pack_candidates(
            (PackingItem(0, (0,), 5),), capacity_words=4
        )


def test_exact_and_fallback_are_hash_seed_independent() -> None:
    script = (
        'import json; '
        'from waferqeq_compiler.packing import PackingItem,PackingLimits,'
        'generate_pack_candidates; '
        'x=tuple(PackingItem(i,(i,0,0),w,(i%2,)) for i,w in '
        'enumerate((6,5,3,2,2,2))); '
        'e=generate_pack_candidates(tuple(reversed(x)),capacity_words=10); '
        'f=generate_pack_candidates(x,capacity_words=10,'
        'limits=PackingLimits(max_exact_items=1)); '
        'print(json.dumps(dict(exact=[e.mode,e.best.operation_ids],'
        'fallback=[f.mode,f.best.operation_ids,f.fallback_reason]),'
        'sort_keys=True))'
    )
    outputs = []
    for seed in ('0', '1', '99991'):
        environment = dict(os.environ)
        environment['PYTHONHASHSEED'] = seed
        environment['PYTHONPATH'] = str(REPO / 'src')
        completed = subprocess.run(
            [sys.executable, '-c', script],
            cwd=REPO,
            env=environment,
            check=True,
            capture_output=True,
            text=True,
        )
        outputs.append(json.loads(completed.stdout))
    assert outputs[1:] == outputs[:-1]
