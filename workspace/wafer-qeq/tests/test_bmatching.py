from __future__ import annotations

import os
from pathlib import Path
import random
import subprocess
import sys

import pytest

from waferqeq_compiler.bmatching import (
    BMATCHING_ALGORITHM,
    BMATCHING_SCOPE,
    CapacityCandidate,
    select_capacity_matching,
)


REPO = Path(__file__).resolve().parents[1]


def _brute_force_ids(
    candidates: tuple[CapacityCandidate, ...],
    sender_capacities: dict[int, int],
    receiver_capacities: dict[int, int],
) -> tuple[int, ...]:
    ordered = tuple(
        sorted(
            candidates,
            key=lambda candidate: (candidate.priority, candidate.candidate_id),
        )
    )
    best_score: tuple[int, tuple[int, ...]] | None = None
    best_ids: tuple[int, ...] = ()
    for mask in range(1 << len(candidates)):
        selected = tuple(
            candidate
            for index, candidate in enumerate(candidates)
            if mask & (1 << index)
        )
        outgoing = {
            pe: sum(candidate.sender_pe == pe for candidate in selected)
            for pe in sender_capacities
        }
        incoming = {
            pe: sum(candidate.receiver_pe == pe for candidate in selected)
            for pe in receiver_capacities
        }
        if any(
            outgoing[pe] > capacity
            for pe, capacity in sender_capacities.items()
        ) or any(
            incoming[pe] > capacity
            for pe, capacity in receiver_capacities.items()
        ):
            continue
        selected_ids = {candidate.candidate_id for candidate in selected}
        score = (
            len(selected),
            tuple(
                int(candidate.candidate_id in selected_ids)
                for candidate in ordered
            ),
        )
        if best_score is None or score > best_score:
            best_score = score
            best_ids = tuple(sorted(selected_ids))
    return best_ids


def test_random_tiny_instances_match_brute_force_exactly() -> None:
    generator = random.Random(8675309)
    for case_index in range(250):
        sender_count = generator.randint(1, 3)
        receiver_count = generator.randint(1, 3)
        candidate_count = generator.randint(0, 8)
        sender_capacities = {
            pe: generator.randint(0, 2) for pe in range(sender_count)
        }
        receiver_capacities = {
            pe: generator.randint(0, 2)
            for pe in range(receiver_count)
        }
        candidates = tuple(
            CapacityCandidate(
                candidate_id,
                generator.randrange(sender_count),
                generator.randrange(receiver_count),
                (generator.randrange(3), generator.randrange(3)),
            )
            for candidate_id in range(candidate_count)
        )
        expected = _brute_force_ids(
            candidates,
            sender_capacities,
            receiver_capacities,
        )
        result = select_capacity_matching(
            candidates,
            sender_capacities=sender_capacities,
            receiver_capacities=receiver_capacities,
        )

        assert result.selected_candidate_ids == expected, case_index
        assert result.cardinality == len(expected)
        assert result.algorithm == BMATCHING_ALGORITHM
        assert result.scope == BMATCHING_SCOPE
        assert result.algorithmically_exact is True
        assert result.formal_proof is False


def test_capacities_above_one_and_parallel_candidates_are_exact() -> None:
    candidates = (
        CapacityCandidate(0, 0, 1, (0,)),
        CapacityCandidate(1, 0, 1, (1,)),
        CapacityCandidate(2, 0, 2, (2,)),
    )
    result = select_capacity_matching(
        tuple(reversed(candidates)),
        sender_capacities={0: 2},
        receiver_capacities={1: 2, 2: 1},
    )

    assert result.selected_candidate_ids == (0, 1)
    assert result.cardinality == 2


def test_named_resource_totals_restrict_and_assign_canonically() -> None:
    candidates = (
        CapacityCandidate(0, 0, 2, (0,)),
        CapacityCandidate(1, 0, 3, (1,)),
        CapacityCandidate(2, 1, 2, (2,)),
        CapacityCandidate(3, 1, 3, (3,)),
    )
    unrestricted = select_capacity_matching(
        candidates,
        sender_capacities={0: 2, 1: 2},
        receiver_capacities={2: 2, 3: 2},
    )
    constrained = select_capacity_matching(
        candidates,
        sender_capacities={0: 2, 1: 2},
        receiver_capacities={2: 2, 3: 2},
        sender_resource_capacities={
            (0, 'send-a'): 1,
            (1, 'send-b'): 1,
        },
        receiver_resource_capacities={
            (2, 'recv-a'): 1,
            (3, 'recv-b'): 1,
        },
    )

    assert unrestricted.selected_candidate_ids == (0, 1, 2, 3)
    assert constrained.selected_candidate_ids == (0, 3)
    assert tuple(
        (
            match.candidate_id,
            match.sender_resource,
            match.receiver_resource,
        )
        for match in constrained.matches
    ) == (
        (0, 'send-a', 'recv-a'),
        (3, 'send-b', 'recv-b'),
    )


def test_duplicate_candidate_ids_are_rejected() -> None:
    with pytest.raises(ValueError, match='candidate_id values must be unique'):
        select_capacity_matching(
            (
                CapacityCandidate(0, 0, 1),
                CapacityCandidate(0, 0, 1),
            ),
            sender_capacities={0: 1},
            receiver_capacities={1: 1},
        )


def test_repeated_matching_closes_the_sealed_three_by_two_edge_gap() -> None:
    edges = (
        (3, 0),
        (3, 4),
        (2, 1),
        (4, 5),
        (0, 3),
        (4, 3),
        (2, 1),
        (4, 5),
        (0, 3),
        (2, 5),
    )
    remaining = tuple(
        CapacityCandidate(value_id, sender, receiver, (value_id,))
        for value_id, (sender, receiver) in enumerate(edges)
    )
    selected_by_slot: list[tuple[int, ...]] = []
    while remaining:
        result = select_capacity_matching(
            remaining,
            sender_capacities={pe: 1 for pe in range(6)},
            receiver_capacities={pe: 1 for pe in range(6)},
        )
        assert result.cardinality > 0
        selected_by_slot.append(result.selected_candidate_ids)
        selected = set(result.selected_candidate_ids)
        remaining = tuple(
            candidate
            for candidate in remaining
            if candidate.candidate_id not in selected
        )

    assert tuple(selected_by_slot) == (
        (0, 2, 3, 4),
        (1, 6, 7, 8),
        (5, 9),
    )


def test_matching_is_hash_seed_independent() -> None:
    code = '''
from waferqeq_compiler.bmatching import CapacityCandidate, select_capacity_matching
candidates = (
    CapacityCandidate(3, 1, 3, (3,)),
    CapacityCandidate(0, 0, 2, (0,)),
    CapacityCandidate(2, 1, 2, (2,)),
    CapacityCandidate(1, 0, 3, (1,)),
)
send_names = {('send-z', 1), ('send-a', 1)}
recv_names = {('recv-z', 1), ('recv-a', 1)}
result = select_capacity_matching(
    candidates,
    sender_capacities={1: 2, 0: 2},
    receiver_capacities={3: 2, 2: 2},
    sender_resource_capacities={
        (pe, name): capacity
        for pe in (0, 1)
        for name, capacity in send_names
    },
    receiver_resource_capacities={
        (pe, name): capacity
        for pe in (2, 3)
        for name, capacity in recv_names
    },
)
print(tuple(
    (m.candidate_id, m.sender_resource, m.receiver_resource)
    for m in result.matches
))
'''
    observed = []
    for seed in ('1', '982451653'):
        environment = dict(os.environ)
        environment['PYTHONHASHSEED'] = seed
        environment['PYTHONPATH'] = str(REPO / 'src')
        observed.append(
            subprocess.check_output(
                [sys.executable, '-c', code],
                cwd=REPO,
                env=environment,
                text=True,
            ).strip()
        )

    assert observed[0] == observed[1]
