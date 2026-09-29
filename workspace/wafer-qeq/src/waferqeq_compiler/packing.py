'''Deterministic capacity-bounded pack candidates for scalable scheduling.

The exact path solves one 0/1 maximum-payload knapsack.  Repeated calls can
construct a complete partition, but do not become a global bin-packing proof.
All switches to the fallback path are driven by explicit integer limits; no
wall-clock or machine-state budget affects the result.
'''

from __future__ import annotations

from dataclasses import dataclass
from math import gcd


EXACT_MODE = 'exact-subset-sum-dp'
FALLBACK_MODE = 'deterministic-greedy-fallback'
EXACT_GUARANTEE = 'single-batch-maximum-payload-exact'
FALLBACK_GUARANTEE = 'heuristic-no-single-batch-optimality-claim'
PACKING_ALGORITHM = 'capacity-bounded-pack-candidates-v1'
PACKING_OBJECTIVE = 'max-payload-min-additive-priority-max-count-v1'


def _is_int(value: object) -> bool:
    return isinstance(value, int) and not isinstance(value, bool)


def _require_positive_int(name: str, value: object) -> None:
    if not _is_int(value) or value <= 0:
        raise ValueError(f'{name} must be a positive integer')


def _require_nonnegative_int(name: str, value: object) -> None:
    if not _is_int(value) or value < 0:
        raise ValueError(f'{name} must be a nonnegative integer')


def _require_int_tuple(
    name: str,
    value: object,
    *,
    nonnegative: bool,
    nonempty: bool,
) -> None:
    if not isinstance(value, tuple) or (nonempty and not value):
        qualifier = 'nonempty ' if nonempty else ''
        raise ValueError(f'{name} must be a {qualifier}tuple of integers')
    if not all(
        _is_int(entry) and (not nonnegative or entry >= 0)
        for entry in value
    ):
        qualifier = 'nonnegative ' if nonnegative else ''
        raise ValueError(f'{name} must contain only {qualifier}integers')


@dataclass(frozen=True, slots=True)
class PackingItem:
    '''One indivisible operation available to a single-link pack.

    Priority components are additive and lexicographically smaller is better.
    Payload fill remains the primary objective.
    '''

    operation_id: int
    operation_key: tuple[int, ...]
    payload_words: int
    priority: tuple[int, ...] = ()

    def __post_init__(self) -> None:
        _require_nonnegative_int('operation_id', self.operation_id)
        _require_int_tuple(
            'operation_key',
            self.operation_key,
            nonnegative=True,
            nonempty=True,
        )
        _require_positive_int('payload_words', self.payload_words)
        _require_int_tuple(
            'priority',
            self.priority,
            nonnegative=False,
            nonempty=False,
        )

    @property
    def canonical_key(self) -> tuple[tuple[int, ...], int]:
        return self.operation_key, self.operation_id


@dataclass(frozen=True, slots=True)
class PackingLimits:
    '''Deterministic limits selecting exact DP or the explicit fallback.'''

    max_exact_capacity_words: int = 4096
    max_exact_items: int = 64
    max_exact_transitions: int = 262_144
    max_candidates: int = 64

    def __post_init__(self) -> None:
        _require_positive_int(
            'max_exact_capacity_words', self.max_exact_capacity_words
        )
        _require_positive_int('max_exact_items', self.max_exact_items)
        _require_positive_int(
            'max_exact_transitions', self.max_exact_transitions
        )
        _require_positive_int('max_candidates', self.max_candidates)


@dataclass(frozen=True, slots=True)
class PackCandidate:
    '''One canonical feasible subset and its scheduler-facing metadata.'''

    operation_ids: tuple[int, ...]
    operation_keys: tuple[tuple[int, ...], ...]
    item_priorities: tuple[tuple[int, ...], ...]
    payload_words: int
    capacity_words: int
    aggregate_priority: tuple[int, ...]

    def __post_init__(self) -> None:
        if not self.operation_ids:
            raise ValueError('pack candidate must contain at least one item')
        if not (
            len(self.operation_ids)
            == len(self.operation_keys)
            == len(self.item_priorities)
        ):
            raise ValueError('pack candidate metadata lengths differ')
        if len(self.operation_ids) != len(set(self.operation_ids)):
            raise ValueError('pack candidate operation IDs must be unique')
        if len(self.operation_keys) != len(set(self.operation_keys)):
            raise ValueError('pack candidate operation keys must be unique')
        _require_positive_int('candidate payload_words', self.payload_words)
        _require_positive_int('candidate capacity_words', self.capacity_words)
        if self.payload_words > self.capacity_words:
            raise ValueError('pack candidate exceeds capacity')
        for operation_id in self.operation_ids:
            _require_nonnegative_int('candidate operation_id', operation_id)
        for operation_key in self.operation_keys:
            _require_int_tuple(
                'candidate operation_key',
                operation_key,
                nonnegative=True,
                nonempty=True,
            )
        for priority in self.item_priorities:
            _require_int_tuple(
                'candidate item priority',
                priority,
                nonnegative=False,
                nonempty=False,
            )
        _require_int_tuple(
            'candidate aggregate priority',
            self.aggregate_priority,
            nonnegative=False,
            nonempty=False,
        )
        observed = tuple(zip(self.operation_keys, self.operation_ids))
        if observed != tuple(sorted(observed)):
            raise ValueError('pack candidate items are not in canonical order')
        priority_arity = len(self.aggregate_priority)
        if any(len(priority) != priority_arity for priority in self.item_priorities):
            raise ValueError('pack candidate priority arities differ')
        expected_aggregate = tuple(
            sum(priority[index] for priority in self.item_priorities)
            for index in range(priority_arity)
        )
        if self.aggregate_priority != expected_aggregate:
            raise ValueError('pack candidate aggregate priority is inconsistent')

    @property
    def unused_words(self) -> int:
        return self.capacity_words - self.payload_words

    @property
    def is_full(self) -> bool:
        return self.unused_words == 0

    @property
    def rank_key(self) -> tuple[object, ...]:
        '''Canonical objective: fill, aggregate priority, count, then IDs.'''

        return (
            self.unused_words,
            self.aggregate_priority,
            -len(self.operation_ids),
            self.operation_keys,
            self.operation_ids,
        )


@dataclass(frozen=True, slots=True)
class PackCandidateSet:
    '''Candidates plus the precise guarantee of the search that produced them.'''

    capacity_words: int
    input_item_count: int
    mode: str
    guarantee: str
    candidates: tuple[PackCandidate, ...]
    best: PackCandidate | None
    optimal_payload_words: int | None
    reachable_payload_count: int | None
    transition_count: int
    exact_transition_upper_bound: int
    gcd_scale_words: int
    candidates_truncated: bool
    fallback_reason: str | None

    def __post_init__(self) -> None:
        _require_positive_int('candidate-set capacity', self.capacity_words)
        _require_nonnegative_int(
            'candidate-set input count', self.input_item_count
        )
        _require_nonnegative_int(
            'candidate-set transition count', self.transition_count
        )
        _require_nonnegative_int(
            'candidate-set transition upper bound',
            self.exact_transition_upper_bound,
        )
        _require_positive_int('candidate-set gcd scale', self.gcd_scale_words)
        if self.candidates != tuple(
            sorted(self.candidates, key=lambda candidate: candidate.rank_key)
        ):
            raise ValueError('pack candidates are not canonically ranked')
        if len(self.candidates) != len(
            {candidate.operation_ids for candidate in self.candidates}
        ):
            raise ValueError('pack candidates contain duplicate subsets')
        if self.best != (self.candidates[0] if self.candidates else None):
            raise ValueError('best pack candidate is inconsistent')
        if any(
            candidate.capacity_words != self.capacity_words
            for candidate in self.candidates
        ):
            raise ValueError('candidate capacity differs from candidate set')
        if any(
            len(candidate.operation_ids) > self.input_item_count
            for candidate in self.candidates
        ):
            raise ValueError('candidate contains more items than the input')
        if self.mode == EXACT_MODE:
            if self.guarantee != EXACT_GUARANTEE:
                raise ValueError('exact mode has an invalid guarantee')
            if self.fallback_reason is not None:
                raise ValueError('exact mode has a fallback reason')
            if self.optimal_payload_words is None:
                raise ValueError('exact mode lacks an optimal payload')
            if self.reachable_payload_count is None:
                raise ValueError('exact mode lacks a reachable-payload count')
            _require_nonnegative_int(
                'exact reachable-payload count', self.reachable_payload_count
            )
            _require_nonnegative_int(
                'exact optimal payload', self.optimal_payload_words
            )
            if self.transition_count > self.exact_transition_upper_bound:
                raise ValueError('exact transition bound was exceeded')
            if self.input_item_count and self.best is None:
                raise ValueError('nonempty exact input has no best candidate')
            expected = 0 if self.best is None else self.best.payload_words
            if self.optimal_payload_words != expected:
                raise ValueError('exact optimal payload is inconsistent')
        elif self.mode == FALLBACK_MODE:
            if self.guarantee != FALLBACK_GUARANTEE:
                raise ValueError('fallback mode has an invalid guarantee')
            if self.fallback_reason is None:
                raise ValueError('fallback mode lacks a reason')
            if self.optimal_payload_words is not None:
                raise ValueError('fallback mode claims an optimal payload')
            if self.reachable_payload_count is not None:
                raise ValueError('fallback mode claims a reachable frontier')
            if self.input_item_count and self.best is None:
                raise ValueError('nonempty fallback input has no candidate')
        else:
            raise ValueError('unsupported packing candidate mode')

    @property
    def single_batch_objective_optimal(self) -> bool:
        return self.mode == EXACT_MODE

    @property
    def returned_payload_frontier_complete(self) -> bool:
        return self.mode == EXACT_MODE and not self.candidates_truncated


@dataclass(frozen=True, slots=True)
class PackingPlan:
    '''A feasible repeated-knapsack partition with conservative claims.'''

    capacity_words: int
    input_item_count: int
    packs: tuple[PackCandidate, ...]
    total_payload_words: int
    volume_lower_bound_packs: int
    all_single_batch_selections_exact: bool
    fallback_reasons: tuple[str, ...]
    pack_count_optimality_proven: bool
    pack_count_proof: str | None
    global_partition_search_performed: bool = False

    def __post_init__(self) -> None:
        _require_positive_int('plan capacity', self.capacity_words)
        _require_nonnegative_int('plan input count', self.input_item_count)
        _require_nonnegative_int(
            'plan total payload words', self.total_payload_words
        )
        _require_nonnegative_int(
            'plan volume lower bound', self.volume_lower_bound_packs
        )
        observed_ids = tuple(
            operation_id
            for pack in self.packs
            for operation_id in pack.operation_ids
        )
        if len(observed_ids) != self.input_item_count:
            raise ValueError('packing plan item count is inconsistent')
        if len(observed_ids) != len(set(observed_ids)):
            raise ValueError('packing plan repeats an operation')
        observed_keys = tuple(
            operation_key
            for pack in self.packs
            for operation_key in pack.operation_keys
        )
        if len(observed_keys) != len(set(observed_keys)):
            raise ValueError('packing plan repeats an operation key')
        if any(pack.capacity_words != self.capacity_words for pack in self.packs):
            raise ValueError('packing plan contains a different capacity')
        if sum(pack.payload_words for pack in self.packs) != self.total_payload_words:
            raise ValueError('packing plan payload total is inconsistent')
        expected_lower_bound = (
            self.total_payload_words + self.capacity_words - 1
        ) // self.capacity_words
        if self.volume_lower_bound_packs != expected_lower_bound:
            raise ValueError('packing plan volume lower bound is inconsistent')
        matched = len(self.packs) == self.volume_lower_bound_packs
        proof_allowed = matched and self.all_single_batch_selections_exact
        if self.pack_count_optimality_proven != proof_allowed:
            raise ValueError('packing plan optimality flag is inconsistent')
        if proof_allowed:
            if self.pack_count_proof != 'matched-volume-lower-bound':
                raise ValueError('packing plan lacks its volume proof')
        elif self.pack_count_proof is not None:
            raise ValueError('packing plan makes an unsupported proof claim')
        if self.global_partition_search_performed:
            raise ValueError('this engine does not perform global partition search')
        if self.all_single_batch_selections_exact and self.fallback_reasons:
            raise ValueError('exact plan contains fallback reasons')
        if not self.all_single_batch_selections_exact and not self.fallback_reasons:
            raise ValueError('fallback plan lacks fallback reasons')
        if len(self.fallback_reasons) != len(set(self.fallback_reasons)):
            raise ValueError('packing plan repeats a fallback reason')

    @property
    def pack_count(self) -> int:
        return len(self.packs)

    @property
    def guarantee(self) -> str:
        if self.pack_count_optimality_proven:
            return 'minimum-pack-count-proved-by-volume-lower-bound'
        return 'feasible-partition-no-global-pack-count-optimality-claim'


def _normalize_items(
    items: tuple[PackingItem, ...],
    capacity_words: int,
) -> tuple[PackingItem, ...]:
    if not isinstance(items, tuple):
        raise TypeError('packing items must be a tuple')
    if not all(isinstance(item, PackingItem) for item in items):
        raise TypeError('packing items must contain PackingItem objects')
    normalized = tuple(sorted(items, key=lambda item: item.canonical_key))
    operation_ids = tuple(item.operation_id for item in normalized)
    operation_keys = tuple(item.operation_key for item in normalized)
    if len(operation_ids) != len(set(operation_ids)):
        raise ValueError('packing operation IDs must be unique')
    if len(operation_keys) != len(set(operation_keys)):
        raise ValueError('packing operation keys must be unique')
    if any(item.payload_words > capacity_words for item in normalized):
        raise ValueError('an indivisible packing item exceeds capacity')
    if normalized:
        key_arity = len(normalized[0].operation_key)
        priority_arity = len(normalized[0].priority)
        if any(len(item.operation_key) != key_arity for item in normalized):
            raise ValueError('packing operation-key arities differ')
        if any(len(item.priority) != priority_arity for item in normalized):
            raise ValueError('packing priority arities differ')
    return normalized


def _aggregate_priority(
    items: tuple[PackingItem, ...],
    selected: tuple[int, ...],
) -> tuple[int, ...]:
    if not selected:
        return () if not items else (0,) * len(items[0].priority)
    return tuple(
        sum(items[index].priority[component] for index in selected)
        for component in range(len(items[0].priority))
    )


def _selection_tie_key(
    items: tuple[PackingItem, ...],
    selected: tuple[int, ...],
) -> tuple[object, ...]:
    chosen = tuple(items[index] for index in selected)
    return (
        _aggregate_priority(items, selected),
        -len(selected),
        tuple(item.operation_key for item in chosen),
        tuple(item.operation_id for item in chosen),
    )


def _candidate(
    items: tuple[PackingItem, ...],
    selected: tuple[int, ...],
    capacity_words: int,
) -> PackCandidate:
    chosen = tuple(items[index] for index in selected)
    return PackCandidate(
        operation_ids=tuple(item.operation_id for item in chosen),
        operation_keys=tuple(item.operation_key for item in chosen),
        item_priorities=tuple(item.priority for item in chosen),
        payload_words=sum(item.payload_words for item in chosen),
        capacity_words=capacity_words,
        aggregate_priority=_aggregate_priority(items, selected),
    )


def _exact_candidates(
    items: tuple[PackingItem, ...],
    capacity_words: int,
    limits: PackingLimits,
    *,
    scale_words: int,
    transition_upper_bound: int,
) -> PackCandidateSet:
    scaled_capacity = capacity_words // scale_words
    states: dict[int, tuple[int, ...]] = {0: ()}
    transition_count = 0
    for index, item in enumerate(items):
        scaled_payload = item.payload_words // scale_words
        snapshot = tuple(sorted(states.items(), reverse=True))
        updates: dict[int, tuple[int, ...]] = {}
        for payload, selected in snapshot:
            transition_count += 1
            proposed_payload = payload + scaled_payload
            if proposed_payload > scaled_capacity:
                continue
            proposed = selected + (index,)
            incumbent = updates.get(proposed_payload, states.get(proposed_payload))
            if incumbent is None or _selection_tie_key(
                items, proposed
            ) < _selection_tie_key(items, incumbent):
                updates[proposed_payload] = proposed
        states.update(updates)

    representatives = tuple(
        _candidate(items, selected, capacity_words)
        for payload, selected in states.items()
        if payload > 0
    )
    ordered = tuple(
        sorted(representatives, key=lambda candidate: candidate.rank_key)
    )
    truncated = len(ordered) > limits.max_candidates
    returned = ordered[: limits.max_candidates]
    best = returned[0] if returned else None
    return PackCandidateSet(
        capacity_words=capacity_words,
        input_item_count=len(items),
        mode=EXACT_MODE,
        guarantee=EXACT_GUARANTEE,
        candidates=returned,
        best=best,
        optimal_payload_words=0 if best is None else best.payload_words,
        reachable_payload_count=len(states) - 1,
        transition_count=transition_count,
        exact_transition_upper_bound=transition_upper_bound,
        gcd_scale_words=scale_words,
        candidates_truncated=truncated,
        fallback_reason=None,
    )


def _greedy_selection(
    ordered_indices: tuple[int, ...],
    items: tuple[PackingItem, ...],
    capacity_words: int,
) -> tuple[int, ...]:
    selected: list[int] = []
    words = 0
    for index in ordered_indices:
        item_words = items[index].payload_words
        if words + item_words <= capacity_words:
            selected.append(index)
            words += item_words
    return tuple(sorted(selected))


def _fallback_candidates(
    items: tuple[PackingItem, ...],
    capacity_words: int,
    limits: PackingLimits,
    *,
    reason: str,
    scale_words: int,
    transition_upper_bound: int,
) -> PackCandidateSet:
    indices = tuple(range(len(items)))
    orderings = (
        tuple(
            sorted(
                indices,
                key=lambda index: (
                    items[index].priority,
                    items[index].operation_key,
                    items[index].operation_id,
                ),
            )
        ),
        tuple(
            sorted(
                indices,
                key=lambda index: (
                    -items[index].payload_words,
                    items[index].priority,
                    items[index].operation_key,
                    items[index].operation_id,
                ),
            )
        ),
        tuple(
            sorted(
                indices,
                key=lambda index: (
                    items[index].priority,
                    -items[index].payload_words,
                    items[index].operation_key,
                    items[index].operation_id,
                ),
            )
        ),
    )
    selections = {
        _greedy_selection(ordering, items, capacity_words)
        for ordering in orderings
    }
    if items:
        most_urgent = min(
            indices,
            key=lambda index: (
                items[index].priority,
                items[index].operation_key,
                items[index].operation_id,
            ),
        )
        selections.add((most_urgent,))
    candidates = tuple(
        sorted(
            (
                _candidate(items, selected, capacity_words)
                for selected in selections
                if selected
            ),
            key=lambda candidate: candidate.rank_key,
        )
    )
    truncated = len(candidates) > limits.max_candidates
    returned = candidates[: limits.max_candidates]
    return PackCandidateSet(
        capacity_words=capacity_words,
        input_item_count=len(items),
        mode=FALLBACK_MODE,
        guarantee=FALLBACK_GUARANTEE,
        candidates=returned,
        best=returned[0] if returned else None,
        optimal_payload_words=None,
        reachable_payload_count=None,
        transition_count=len(orderings) * len(items),
        exact_transition_upper_bound=transition_upper_bound,
        gcd_scale_words=scale_words,
        candidates_truncated=truncated,
        fallback_reason=reason,
    )


def generate_pack_candidates(
    items: tuple[PackingItem, ...],
    *,
    capacity_words: int,
    limits: PackingLimits | None = None,
) -> PackCandidateSet:
    '''Generate deterministic single-batch candidates under explicit caps.

    Exact mode returns the canonical best subset for every reachable payload
    retained by ``max_candidates``.  Its first candidate exactly maximizes
    payload words, then minimizes aggregate priority, then maximizes item count,
    and finally uses operation keys and IDs.  It does not solve global bin
    packing or scheduling.
    '''

    _require_positive_int('capacity_words', capacity_words)
    active_limits = limits or PackingLimits()
    if not isinstance(active_limits, PackingLimits):
        raise TypeError('limits must be PackingLimits')
    normalized = _normalize_items(items, capacity_words)
    scale_words = 1
    if normalized:
        scale_words = normalized[0].payload_words
        for item in normalized[1:]:
            scale_words = gcd(scale_words, item.payload_words)
    scaled_capacity = capacity_words // scale_words
    scaled_total = sum(item.payload_words // scale_words for item in normalized)
    target_states = min(scaled_capacity, scaled_total) + 1
    transition_upper_bound = len(normalized) * target_states

    if not normalized:
        return _exact_candidates(
            normalized,
            capacity_words,
            active_limits,
            scale_words=1,
            transition_upper_bound=0,
        )
    fallback_reason = None
    if capacity_words > active_limits.max_exact_capacity_words:
        fallback_reason = 'capacity-limit'
    elif len(normalized) > active_limits.max_exact_items:
        fallback_reason = 'item-limit'
    elif transition_upper_bound > active_limits.max_exact_transitions:
        fallback_reason = 'transition-limit'
    if fallback_reason is not None:
        return _fallback_candidates(
            normalized,
            capacity_words,
            active_limits,
            reason=fallback_reason,
            scale_words=scale_words,
            transition_upper_bound=transition_upper_bound,
        )
    return _exact_candidates(
        normalized,
        capacity_words,
        active_limits,
        scale_words=scale_words,
        transition_upper_bound=transition_upper_bound,
    )


def pack_items(
    items: tuple[PackingItem, ...],
    *,
    capacity_words: int,
    limits: PackingLimits | None = None,
) -> PackingPlan:
    '''Partition all items by repeated best-pack selection.

    Each exact-mode step proves only its single-batch maximum-payload
    objective.  The complete partition claims a minimum pack count only when
    its count meets the independent volume lower bound.
    '''

    _require_positive_int('capacity_words', capacity_words)
    active_limits = limits or PackingLimits()
    normalized = _normalize_items(items, capacity_words)
    remaining = normalized
    packs: list[PackCandidate] = []
    all_exact = True
    fallback_reasons: list[str] = []
    while remaining:
        candidates = generate_pack_candidates(
            remaining,
            capacity_words=capacity_words,
            limits=active_limits,
        )
        selected = candidates.best
        if selected is None:
            raise AssertionError('nonempty packing frontier produced no candidate')
        packs.append(selected)
        all_exact = all_exact and candidates.single_batch_objective_optimal
        if candidates.fallback_reason is not None:
            if candidates.fallback_reason not in fallback_reasons:
                fallback_reasons.append(candidates.fallback_reason)
        selected_ids = set(selected.operation_ids)
        next_remaining = tuple(
            item for item in remaining if item.operation_id not in selected_ids
        )
        if len(next_remaining) >= len(remaining):
            raise AssertionError('packing selection made no progress')
        remaining = next_remaining

    total_payload = sum(item.payload_words for item in normalized)
    volume_lower_bound = (
        total_payload + capacity_words - 1
    ) // capacity_words
    matches_lower_bound = len(packs) == volume_lower_bound
    proves_pack_count = all_exact and matches_lower_bound
    return PackingPlan(
        capacity_words=capacity_words,
        input_item_count=len(normalized),
        packs=tuple(packs),
        total_payload_words=total_payload,
        volume_lower_bound_packs=volume_lower_bound,
        all_single_batch_selections_exact=all_exact,
        fallback_reasons=tuple(fallback_reasons),
        pack_count_optimality_proven=proves_pack_count,
        pack_count_proof=(
            'matched-volume-lower-bound' if proves_pack_count else None
        ),
    )


__all__ = [
    'EXACT_GUARANTEE',
    'EXACT_MODE',
    'FALLBACK_GUARANTEE',
    'FALLBACK_MODE',
    'PACKING_ALGORITHM',
    'PACKING_OBJECTIVE',
    'PackCandidate',
    'PackCandidateSet',
    'PackingItem',
    'PackingLimits',
    'PackingPlan',
    'generate_pack_candidates',
    'pack_items',
]
