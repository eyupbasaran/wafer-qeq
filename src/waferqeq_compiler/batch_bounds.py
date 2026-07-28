'''Safe fixed-tree batch-count lower bounds from abstract word capacity.

The bounds in this module use only a verified fixed multicast tree and the
``max_batch_words`` field of an :class:`AbstractProfile`.  They deliberately
ignore precedence, slots, PE resources, storage, lowering, and timing.

For a batch capacity ``C``, let ``W_l`` be the sum of payload words carried by
all fixed-tree operations on directed link ``l``.  Every abstract batch uses
one directed link and carries at most ``C`` words, so any feasible schedule
realising the fixed trees has at least

``ceil(sum_l W_l / C)``

batches globally and, more strongly, at least

``sum_l ceil(W_l / C)``.

These are lower bounds, not bin-packing optima.  In particular, indivisible
payloads can make the true batch count larger, and an oversized payload can
make the abstract instance infeasible.
'''

from __future__ import annotations

from collections import Counter
from dataclasses import dataclass

from .ir import (
    AbstractProfile,
    MulticastTree,
    WorkloadIR,
    abstract_profile_sha256,
    workload_sha256,
)
from .search_audit import fixed_tree_set_sha256
from .verify import verify_multicast_trees


FIXED_TREE_BATCH_BOUND_SCOPE = (
    'verified-fixed-tree-abstract-batch-word-volume-lower-bound-v1'
)
FIXED_TREE_BATCH_BOUND_DERIVATION = (
    'one-batch-one-directed-link-and-at-most-max-batch-words-v1'
)


def _ceil_div(numerator: int, denominator: int) -> int:
    if numerator < 0 or denominator <= 0:
        raise ValueError('ceiling division requires n >= 0 and d > 0')
    return (numerator + denominator - 1) // denominator


def _require_sha256(name: str, value: object) -> None:
    if (
        not isinstance(value, str)
        or len(value) != 64
        or any(character not in '0123456789abcdef' for character in value)
    ):
        raise ValueError(f'{name} must be a lowercase SHA-256 digest')


@dataclass(frozen=True, slots=True)
class DirectedLinkBatchLowerBound:
    '''Capacity-counting lower bound for one directed link.'''

    link: tuple[int, int]
    value_ids: tuple[int, ...]
    tree_edge_operation_count: int
    payload_words: int
    batch_volume_lower_bound: int


@dataclass(frozen=True, slots=True)
class BatchLowerBoundClaimBoundary:
    '''Machine-readable limits on what a lower-bound report establishes.'''

    verified_fixed_trees: bool = True
    abstract_profile_only: bool = True
    conditional_batch_count_lower_bound: bool = True
    batch_count_optimality_claimed: bool = False
    schedule_feasibility_claimed: bool = False
    epoch_or_slot_feasibility_claimed: bool = False
    device_legality_claimed: bool = False
    physical_performance_claimed: bool = False

    def __post_init__(self) -> None:
        if (
            self.verified_fixed_trees is not True
            or self.abstract_profile_only is not True
            or self.conditional_batch_count_lower_bound is not True
            or self.batch_count_optimality_claimed is not False
            or self.schedule_feasibility_claimed is not False
            or self.epoch_or_slot_feasibility_claimed is not False
            or self.device_legality_claimed is not False
            or self.physical_performance_claimed is not False
        ):
            raise ValueError('fixed-tree batch lower-bound claim boundary changed')


@dataclass(frozen=True, slots=True)
class FixedTreeBatchLowerBoundReport:
    '''Deterministic capacity lower bounds for one verified fixed-tree input.'''

    workload_sha256: str
    fixed_tree_set_sha256: str
    abstract_profile_id: str
    abstract_profile_sha256: str
    max_batch_words: int
    value_count: int
    tree_edge_operation_count: int
    directed_link_count: int
    total_transfer_payload_words: int
    global_volume_batch_lower_bound: int
    directed_links: tuple[DirectedLinkBatchLowerBound, ...]
    sum_directed_link_batch_lower_bound: int
    strongest_batch_count_lower_bound: int
    oversized_tree_edge_operation_count: int
    oversized_value_ids: tuple[int, ...]
    all_tree_edge_payloads_fit_one_batch: bool
    scope: str = FIXED_TREE_BATCH_BOUND_SCOPE
    derivation: str = FIXED_TREE_BATCH_BOUND_DERIVATION
    claim_boundary: BatchLowerBoundClaimBoundary = (
        BatchLowerBoundClaimBoundary()
    )

    def __post_init__(self) -> None:
        _require_sha256('workload_sha256', self.workload_sha256)
        _require_sha256(
            'fixed_tree_set_sha256', self.fixed_tree_set_sha256
        )
        _require_sha256(
            'abstract_profile_sha256', self.abstract_profile_sha256
        )
        if self.scope != FIXED_TREE_BATCH_BOUND_SCOPE:
            raise ValueError('fixed-tree batch lower-bound scope changed')
        if self.derivation != FIXED_TREE_BATCH_BOUND_DERIVATION:
            raise ValueError('fixed-tree batch lower-bound derivation changed')
        if self.directed_link_count != len(self.directed_links):
            raise ValueError('directed-link count differs from link records')
        if self.tree_edge_operation_count != sum(
            link.tree_edge_operation_count for link in self.directed_links
        ):
            raise ValueError('tree-edge operation total differs from link records')
        if self.total_transfer_payload_words != sum(
            link.payload_words for link in self.directed_links
        ):
            raise ValueError('payload total differs from link records')
        if self.sum_directed_link_batch_lower_bound != sum(
            link.batch_volume_lower_bound for link in self.directed_links
        ):
            raise ValueError('link-bound total differs from link records')
        if (
            self.strongest_batch_count_lower_bound
            != self.sum_directed_link_batch_lower_bound
        ):
            raise ValueError('strongest bound is not the directed-link sum')
        if (
            self.sum_directed_link_batch_lower_bound
            < self.global_volume_batch_lower_bound
        ):
            raise ValueError('directed-link bound is weaker than global volume')
        if self.all_tree_edge_payloads_fit_one_batch != (
            self.oversized_tree_edge_operation_count == 0
        ):
            raise ValueError('oversized-payload diagnostics disagree')


def compute_fixed_tree_batch_lower_bounds(
    workload: WorkloadIR,
    trees: tuple[MulticastTree, ...],
    profile: AbstractProfile,
) -> FixedTreeBatchLowerBoundReport:
    '''Compute safe batch-count lower bounds for verified fixed trees.

    The returned lower bounds apply to any *feasible* abstract schedule that
    realises exactly ``trees`` under the profile batch-word capacity.  This
    function neither constructs a schedule nor establishes that one exists.
    '''

    if not isinstance(workload, WorkloadIR):
        raise TypeError('workload must be a WorkloadIR')
    if not isinstance(profile, AbstractProfile):
        raise TypeError('profile must be an AbstractProfile')

    tree_report = verify_multicast_trees(workload, trees)
    words_by_link: Counter[tuple[int, int]] = Counter()
    values_by_link: dict[tuple[int, int], list[int]] = {}
    oversized_value_ids: set[int] = set()
    oversized_operations = 0

    for demand, tree in zip(workload.demands, trees):
        if tree.edges and demand.payload_words > profile.max_batch_words:
            oversized_value_ids.add(demand.value_id)
            oversized_operations += len(tree.edges)
        for link in tree.edges:
            words_by_link[link] += demand.payload_words
            values_by_link.setdefault(link, []).append(demand.value_id)

    directed_links = tuple(
        DirectedLinkBatchLowerBound(
            link=link,
            value_ids=tuple(values_by_link[link]),
            tree_edge_operation_count=len(values_by_link[link]),
            payload_words=words_by_link[link],
            batch_volume_lower_bound=_ceil_div(
                words_by_link[link],
                profile.max_batch_words,
            ),
        )
        for link in sorted(words_by_link)
    )
    total_words = sum(link.payload_words for link in directed_links)
    global_bound = _ceil_div(total_words, profile.max_batch_words)
    link_sum_bound = sum(
        link.batch_volume_lower_bound for link in directed_links
    )

    return FixedTreeBatchLowerBoundReport(
        workload_sha256=workload_sha256(workload),
        fixed_tree_set_sha256=fixed_tree_set_sha256(workload, trees),
        abstract_profile_id=profile.profile_id,
        abstract_profile_sha256=abstract_profile_sha256(profile),
        max_batch_words=profile.max_batch_words,
        value_count=tree_report.value_count,
        tree_edge_operation_count=tree_report.tree_edge_count,
        directed_link_count=len(directed_links),
        total_transfer_payload_words=total_words,
        global_volume_batch_lower_bound=global_bound,
        directed_links=directed_links,
        sum_directed_link_batch_lower_bound=link_sum_bound,
        strongest_batch_count_lower_bound=link_sum_bound,
        oversized_tree_edge_operation_count=oversized_operations,
        oversized_value_ids=tuple(sorted(oversized_value_ids)),
        all_tree_edge_payloads_fit_one_batch=not oversized_value_ids,
    )
