'''Deterministic shadow work counters for the A1.2 scaling investigation.

The counters in this module are diagnostic.  They do not alter A1.1
scheduling decisions, do not replace verifier acceptance, and do not imply a
scalability or physical-performance claim.
'''

from __future__ import annotations

from collections.abc import Mapping, Sequence
from contextlib import contextmanager
from dataclasses import dataclass
import heapq
from threading import RLock
from typing import Any, Iterator

import waferqeq_compiler.bmatching as _bmatching
import waferqeq_compiler.frontier_v2 as _frontier_v2

from .bmatching import CapacityCandidate, CapacityMatchingResult
from .frontier import TreeOperation, build_tree_operations
from .frontier_v2 import (
    BackwardAttempt,
    BackwardSchedulerConfig,
)
from .ir import AbstractProfile, MulticastTree, WorkloadIR
from .packing import PackCandidateSet, PackingItem, PackingLimits


A12_COUNTER_ALGORITHM = 'a11-shadow-work-counters-a1.2-v1'
A12_COUNTER_SCOPE = (
    'deterministic-host-algorithm-work-and-frontier-collection-counters-only-v1'
)
_EXPECTED_BMATCHING_ALGORITHM = (
    'deterministic-ssap-bipartite-b-matching-v1'
)
_COUNTER_LOCK = RLock()


def _nonnegative(name: str, value: object) -> None:
    if (
        not isinstance(value, int)
        or isinstance(value, bool)
        or value < 0
    ):
        raise ValueError(f'{name} must be a nonnegative integer')


@dataclass(frozen=True, slots=True)
class PackingWorkCounters:
    '''Exact public packing work and frontier totals across measured calls.'''

    call_count: int
    input_item_count: int
    transition_count: int
    exact_transition_upper_bound: int
    returned_candidate_count: int
    reachable_payload_count: int
    fallback_call_count: int
    candidate_truncation_count: int
    peak_input_item_count: int
    peak_returned_candidate_count: int
    peak_reachable_payload_count: int

    def __post_init__(self) -> None:
        for name, value in (
            ('call_count', self.call_count),
            ('input_item_count', self.input_item_count),
            ('transition_count', self.transition_count),
            (
                'exact_transition_upper_bound',
                self.exact_transition_upper_bound,
            ),
            ('returned_candidate_count', self.returned_candidate_count),
            ('reachable_payload_count', self.reachable_payload_count),
            ('fallback_call_count', self.fallback_call_count),
            ('candidate_truncation_count', self.candidate_truncation_count),
            ('peak_input_item_count', self.peak_input_item_count),
            (
                'peak_returned_candidate_count',
                self.peak_returned_candidate_count,
            ),
            (
                'peak_reachable_payload_count',
                self.peak_reachable_payload_count,
            ),
        ):
            _nonnegative(name, value)
        if self.fallback_call_count > self.call_count:
            raise ValueError('packing fallback calls exceed all calls')
        if self.candidate_truncation_count > self.call_count:
            raise ValueError('packing truncations exceed all calls')


@dataclass(frozen=True, slots=True)
class MatchingWorkCounters:
    '''Exact SSAP control-flow counters across measured matching calls.'''

    call_count: int
    candidate_count: int
    selected_candidate_count: int
    residual_node_count: int
    residual_edge_record_count: int
    dijkstra_round_count: int
    augmentation_count: int
    flow_unit_count: int
    heap_push_count: int
    heap_pop_count: int
    residual_edge_scan_count: int
    usable_residual_edge_scan_count: int
    relaxation_count: int
    potential_update_count: int
    predecessor_edge_visit_count: int
    residual_update_edge_count: int
    peak_candidate_count: int
    peak_selected_candidate_count: int
    peak_residual_node_count: int
    peak_residual_edge_record_count: int
    peak_heap_size: int
    peak_encoded_priority_cost_bit_length: int

    def __post_init__(self) -> None:
        for name in self.__dataclass_fields__:
            _nonnegative(name, getattr(self, name))
        if self.selected_candidate_count > self.candidate_count:
            raise ValueError('matching selections exceed candidates')
        if self.augmentation_count > self.flow_unit_count:
            raise ValueError('matching augmentations exceed flow units')
        if self.usable_residual_edge_scan_count > self.residual_edge_scan_count:
            raise ValueError('usable matching edge scans exceed all scans')
        if self.relaxation_count > self.usable_residual_edge_scan_count:
            raise ValueError('matching relaxations exceed usable edge scans')


@dataclass(frozen=True, slots=True)
class FrontierCollectionCounters:
    '''Exact collection sizes replayed from one feasible A1.1 attempt.'''

    operation_count: int
    processed_epoch_count: int
    slot_frontier_collection_count: int
    start_remaining_sort_input_item_count: int
    post_slot_remaining_sort_input_item_count: int
    remaining_sort_input_item_count: int
    expired_filter_input_item_count: int
    missed_filter_input_item_count: int
    ready_sort_input_item_count: int
    ordered_collection_input_item_count: int
    peak_remaining_operation_count: int
    peak_reverse_ready_operation_count: int
    peak_epoch_ready_operation_count: int
    peak_directed_link_frontier_count: int
    peak_selected_operation_count_per_slot: int

    def __post_init__(self) -> None:
        for name in self.__dataclass_fields__:
            _nonnegative(name, getattr(self, name))
        if self.remaining_sort_input_item_count != (
            self.start_remaining_sort_input_item_count
            + self.post_slot_remaining_sort_input_item_count
        ):
            raise ValueError('remaining collection total is inconsistent')
        if self.ordered_collection_input_item_count != (
            self.remaining_sort_input_item_count
            + self.ready_sort_input_item_count
        ):
            raise ValueError('ordered collection total is inconsistent')


@dataclass(frozen=True, slots=True)
class CapacityMatchingMeasurement:
    '''One public matching result and its semantics-preserving work record.'''

    result: CapacityMatchingResult
    counters: MatchingWorkCounters
    semantics_unchanged: bool
    counter_algorithm: str = A12_COUNTER_ALGORITHM
    counter_scope: str = A12_COUNTER_SCOPE
    scalability_claimed: bool = False

    def __post_init__(self) -> None:
        if self.semantics_unchanged is not True:
            raise ValueError('matching shadow execution changed semantics')
        if self.counter_algorithm != A12_COUNTER_ALGORITHM:
            raise ValueError('A1.2 counter algorithm changed')
        if self.counter_scope != A12_COUNTER_SCOPE:
            raise ValueError('A1.2 counter scope changed')
        if self.scalability_claimed:
            raise ValueError('diagnostic counters cannot claim scalability')


@dataclass(frozen=True, slots=True)
class BackwardAttemptMeasurement:
    '''One feasible A1.1 attempt plus non-invasive A1.2 counters.'''

    attempt: BackwardAttempt
    packing: PackingWorkCounters
    matching: MatchingWorkCounters
    frontier: FrontierCollectionCounters
    semantics_unchanged: bool
    counter_algorithm: str = A12_COUNTER_ALGORITHM
    counter_scope: str = A12_COUNTER_SCOPE
    scalability_claimed: bool = False

    def __post_init__(self) -> None:
        if self.attempt.status != 'feasible':
            raise ValueError('frontier collections require a feasible attempt')
        if self.semantics_unchanged is not True:
            raise ValueError('instrumented scheduler changed semantics')
        if self.frontier.operation_count != self.attempt.operation_count:
            raise ValueError('frontier operation count differs from attempt')
        if self.counter_algorithm != A12_COUNTER_ALGORITHM:
            raise ValueError('A1.2 counter algorithm changed')
        if self.counter_scope != A12_COUNTER_SCOPE:
            raise ValueError('A1.2 counter scope changed')
        if self.scalability_claimed:
            raise ValueError('diagnostic counters cannot claim scalability')


@dataclass(slots=True)
class _PackingAccumulator:
    call_count: int = 0
    input_item_count: int = 0
    transition_count: int = 0
    exact_transition_upper_bound: int = 0
    returned_candidate_count: int = 0
    reachable_payload_count: int = 0
    fallback_call_count: int = 0
    candidate_truncation_count: int = 0
    peak_input_item_count: int = 0
    peak_returned_candidate_count: int = 0
    peak_reachable_payload_count: int = 0

    def add(self, result: PackCandidateSet) -> None:
        reachable = result.reachable_payload_count or 0
        returned = len(result.candidates)
        self.call_count += 1
        self.input_item_count += result.input_item_count
        self.transition_count += result.transition_count
        self.exact_transition_upper_bound += result.exact_transition_upper_bound
        self.returned_candidate_count += returned
        self.reachable_payload_count += reachable
        self.fallback_call_count += int(result.fallback_reason is not None)
        self.candidate_truncation_count += int(result.candidates_truncated)
        self.peak_input_item_count = max(
            self.peak_input_item_count,
            result.input_item_count,
        )
        self.peak_returned_candidate_count = max(
            self.peak_returned_candidate_count,
            returned,
        )
        self.peak_reachable_payload_count = max(
            self.peak_reachable_payload_count,
            reachable,
        )

    def freeze(self) -> PackingWorkCounters:
        return PackingWorkCounters(
            **{
                name: getattr(self, name)
                for name in PackingWorkCounters.__dataclass_fields__
            }
        )


@dataclass(frozen=True, slots=True)
class _FlowCallCounters:
    residual_node_count: int
    residual_edge_record_count: int
    dijkstra_round_count: int
    augmentation_count: int
    flow_unit_count: int
    heap_push_count: int
    heap_pop_count: int
    residual_edge_scan_count: int
    usable_residual_edge_scan_count: int
    relaxation_count: int
    potential_update_count: int
    predecessor_edge_visit_count: int
    residual_update_edge_count: int
    peak_heap_size: int


@dataclass(slots=True)
class _MatchingAccumulator:
    call_count: int = 0
    candidate_count: int = 0
    selected_candidate_count: int = 0
    residual_node_count: int = 0
    residual_edge_record_count: int = 0
    dijkstra_round_count: int = 0
    augmentation_count: int = 0
    flow_unit_count: int = 0
    heap_push_count: int = 0
    heap_pop_count: int = 0
    residual_edge_scan_count: int = 0
    usable_residual_edge_scan_count: int = 0
    relaxation_count: int = 0
    potential_update_count: int = 0
    predecessor_edge_visit_count: int = 0
    residual_update_edge_count: int = 0
    peak_candidate_count: int = 0
    peak_selected_candidate_count: int = 0
    peak_residual_node_count: int = 0
    peak_residual_edge_record_count: int = 0
    peak_heap_size: int = 0
    peak_encoded_priority_cost_bit_length: int = 0

    def add(
        self,
        result: CapacityMatchingResult,
        flow: _FlowCallCounters | None,
    ) -> None:
        self.call_count += 1
        self.candidate_count += result.candidate_count
        self.selected_candidate_count += result.cardinality
        self.peak_candidate_count = max(
            self.peak_candidate_count,
            result.candidate_count,
        )
        self.peak_selected_candidate_count = max(
            self.peak_selected_candidate_count,
            result.cardinality,
        )
        self.peak_encoded_priority_cost_bit_length = max(
            self.peak_encoded_priority_cost_bit_length,
            result.encoded_priority_cost.bit_length(),
        )
        if flow is None:
            if result.candidate_count:
                raise AssertionError('nonempty matching call lacks a flow trace')
            return
        for name in _FlowCallCounters.__dataclass_fields__:
            value = getattr(flow, name)
            if name.startswith('peak_'):
                setattr(self, name, max(getattr(self, name), value))
            else:
                setattr(self, name, getattr(self, name) + value)
        self.peak_residual_node_count = max(
            self.peak_residual_node_count,
            flow.residual_node_count,
        )
        self.peak_residual_edge_record_count = max(
            self.peak_residual_edge_record_count,
            flow.residual_edge_record_count,
        )

    def freeze(self) -> MatchingWorkCounters:
        return MatchingWorkCounters(
            **{
                name: getattr(self, name)
                for name in MatchingWorkCounters.__dataclass_fields__
            }
        )


def _instrumented_flow(
    graph: list[list[Any]],
    source: int,
    sink: int,
    records: list[_FlowCallCounters],
) -> tuple[int, int]:
    '''Exact copy of the sealed SSAP loop with side-effect-free counters.'''

    node_count = len(graph)
    edge_record_count = sum(len(edges) for edges in graph)
    potential = [0] * node_count
    flow = 0
    total_cost = 0
    dijkstra_round_count = 0
    augmentation_count = 0
    heap_push_count = 0
    heap_pop_count = 0
    residual_edge_scan_count = 0
    usable_residual_edge_scan_count = 0
    relaxation_count = 0
    potential_update_count = 0
    predecessor_edge_visit_count = 0
    residual_update_edge_count = 0
    peak_heap_size = 0
    while True:
        dijkstra_round_count += 1
        distances: list[int | None] = [None] * node_count
        previous_node = [-1] * node_count
        previous_edge = [-1] * node_count
        distances[source] = 0
        queue: list[tuple[int, int]] = [(0, source)]
        heap_push_count += 1
        peak_heap_size = max(peak_heap_size, len(queue))
        while queue:
            distance, node = heapq.heappop(queue)
            heap_pop_count += 1
            if distances[node] != distance:
                continue
            for edge_index, edge in enumerate(graph[node]):
                residual_edge_scan_count += 1
                if edge.capacity <= 0:
                    continue
                usable_residual_edge_scan_count += 1
                reduced_cost = (
                    edge.cost + potential[node] - potential[edge.to]
                )
                if reduced_cost < 0:
                    raise AssertionError(
                        'negative reduced cost in SSAP residual graph'
                    )
                candidate_distance = distance + reduced_cost
                current_distance = distances[edge.to]
                if (
                    current_distance is None
                    or candidate_distance < current_distance
                ):
                    relaxation_count += 1
                    distances[edge.to] = candidate_distance
                    previous_node[edge.to] = node
                    previous_edge[edge.to] = edge_index
                    heapq.heappush(queue, (candidate_distance, edge.to))
                    heap_push_count += 1
                    peak_heap_size = max(peak_heap_size, len(queue))
        if distances[sink] is None:
            break
        for node, distance in enumerate(distances):
            if distance is not None:
                potential[node] += distance
                potential_update_count += 1

        augmentation: int | None = None
        node = sink
        path_cost = 0
        while node != source:
            predecessor_edge_visit_count += 1
            parent = previous_node[node]
            edge_index = previous_edge[node]
            if parent < 0 or edge_index < 0:
                raise AssertionError('SSAP predecessor chain is incomplete')
            edge = graph[parent][edge_index]
            augmentation = (
                edge.capacity
                if augmentation is None
                else min(augmentation, edge.capacity)
            )
            path_cost += edge.cost
            node = parent
        assert augmentation is not None and augmentation > 0

        node = sink
        while node != source:
            residual_update_edge_count += 1
            parent = previous_node[node]
            edge_index = previous_edge[node]
            edge = graph[parent][edge_index]
            edge.capacity -= augmentation
            graph[node][edge.reverse_index].capacity += augmentation
            node = parent
        augmentation_count += 1
        flow += augmentation
        total_cost += augmentation * path_cost

    records.append(
        _FlowCallCounters(
            residual_node_count=node_count,
            residual_edge_record_count=edge_record_count,
            dijkstra_round_count=dijkstra_round_count,
            augmentation_count=augmentation_count,
            flow_unit_count=flow,
            heap_push_count=heap_push_count,
            heap_pop_count=heap_pop_count,
            residual_edge_scan_count=residual_edge_scan_count,
            usable_residual_edge_scan_count=usable_residual_edge_scan_count,
            relaxation_count=relaxation_count,
            potential_update_count=potential_update_count,
            predecessor_edge_visit_count=predecessor_edge_visit_count,
            residual_update_edge_count=residual_update_edge_count,
            peak_heap_size=peak_heap_size,
        )
    )
    return flow, total_cost


@contextmanager
def _patched_flow(
    records: list[_FlowCallCounters],
) -> Iterator[None]:
    if _bmatching.BMATCHING_ALGORITHM != _EXPECTED_BMATCHING_ALGORITHM:
        raise RuntimeError('A1.2 flow counter does not match this algorithm')
    original = _bmatching._minimum_cost_maximum_flow

    def measured(
        graph: list[list[Any]],
        source: int,
        sink: int,
    ) -> tuple[int, int]:
        return _instrumented_flow(graph, source, sink, records)

    _bmatching._minimum_cost_maximum_flow = measured
    try:
        yield
    finally:
        _bmatching._minimum_cost_maximum_flow = original


def measure_capacity_matching(
    candidates: Sequence[CapacityCandidate],
    *,
    sender_capacities: Mapping[int, int],
    receiver_capacities: Mapping[int, int],
    sender_resource_capacities: (
        Mapping[tuple[int, str], int] | None
    ) = None,
    receiver_resource_capacities: (
        Mapping[tuple[int, str], int] | None
    ) = None,
) -> CapacityMatchingMeasurement:
    '''Measure one exact matching and prove equality to an unmeasured replay.'''

    canonical_candidates = tuple(candidates)
    call = {
        'sender_capacities': dict(sender_capacities),
        'receiver_capacities': dict(receiver_capacities),
        'sender_resource_capacities': (
            None
            if sender_resource_capacities is None
            else dict(sender_resource_capacities)
        ),
        'receiver_resource_capacities': (
            None
            if receiver_resource_capacities is None
            else dict(receiver_resource_capacities)
        ),
    }
    with _COUNTER_LOCK:
        baseline = _bmatching.select_capacity_matching(
            canonical_candidates,
            **call,
        )
        flow_records: list[_FlowCallCounters] = []
        with _patched_flow(flow_records):
            measured = _bmatching.select_capacity_matching(
                canonical_candidates,
                **call,
            )
    if measured != baseline:
        raise AssertionError('instrumented matching changed its public result')
    flow = flow_records[0] if flow_records else None
    if len(flow_records) > 1:
        raise AssertionError('one matching call emitted multiple flow traces')
    accumulator = _MatchingAccumulator()
    accumulator.add(measured, flow)
    return CapacityMatchingMeasurement(
        result=measured,
        counters=accumulator.freeze(),
        semantics_unchanged=True,
    )


def _operation_selection_by_original_slot(
    attempt: BackwardAttempt,
    operations: tuple[TreeOperation, ...],
) -> tuple[
    dict[tuple[int, int], set[int]],
    int,
]:
    assert attempt.schedule is not None
    assert attempt.verification is not None
    operation_by_transfer: dict[tuple[int, int, int], int] = {}
    for operation in operations:
        key = (
            operation.value_id,
            operation.sender_pe,
            operation.receiver_pe,
        )
        if key in operation_by_transfer:
            raise AssertionError('fixed trees repeat a value on a directed link')
        operation_by_transfer[key] = operation.operation_id
    epoch_count = attempt.verification.epoch_count
    if not attempt.schedule.batches:
        if operations:
            raise AssertionError('nonempty operation set has an empty schedule')
        return {}, attempt.horizon
    if max(batch.epoch for batch in attempt.schedule.batches) != epoch_count - 1:
        raise AssertionError('canonical schedule does not end at its epoch count')
    original_epoch_offset = attempt.horizon - epoch_count
    selected_by_slot: dict[tuple[int, int], set[int]] = {}
    seen: set[int] = set()
    for batch in attempt.schedule.batches:
        key = (batch.epoch + original_epoch_offset, batch.slot)
        selected = selected_by_slot.setdefault(key, set())
        for value_id in batch.value_ids:
            operation_key = (value_id, batch.sender_pe, batch.receiver_pe)
            if operation_key not in operation_by_transfer:
                raise AssertionError('schedule batch lacks a fixed-tree operation')
            operation_id = operation_by_transfer[operation_key]
            if operation_id in seen:
                raise AssertionError('schedule repeats a fixed-tree operation')
            selected.add(operation_id)
            seen.add(operation_id)
    if seen != set(range(len(operations))):
        raise AssertionError('schedule omits a fixed-tree operation')
    return selected_by_slot, original_epoch_offset


def _replay_frontier_collections(
    attempt: BackwardAttempt,
    workload: WorkloadIR,
    trees: tuple[MulticastTree, ...],
    profile: AbstractProfile,
) -> FrontierCollectionCounters:
    '''Replay exact A1.1 set/sort collection sizes from a feasible schedule.'''

    if attempt.status != 'feasible':
        raise ValueError('frontier collection replay requires feasibility')
    operations = build_tree_operations(workload, trees)
    selected_by_slot, minimum_original_epoch = (
        _operation_selection_by_original_slot(attempt, operations)
    )
    children_by_operation: list[list[int]] = [[] for _ in operations]
    for operation in operations:
        if operation.parent_operation_id is not None:
            children_by_operation[operation.parent_operation_id].append(
                operation.operation_id
            )
    unscheduled_child_count = [
        len(children) for children in children_by_operation
    ]
    remaining = set(range(len(operations)))
    reverse_ready = {
        operation_id
        for operation_id, child_count in enumerate(unscheduled_child_count)
        if child_count == 0
    }

    processed_epoch_count = 0
    slot_frontier_collection_count = 0
    start_remaining = 0
    post_slot_remaining = 0
    expired_filter = 0
    missed_filter = 0
    ready_sort = 0
    peak_remaining = len(remaining)
    peak_reverse_ready = len(reverse_ready)
    peak_epoch_ready = 0
    peak_link_frontier = 0
    peak_selected_per_slot = 0

    for epoch in range(attempt.horizon - 1, minimum_original_epoch - 1, -1):
        processed_epoch_count += 1
        start_remaining += len(remaining)
        expired_filter += len(remaining)
        peak_remaining = max(peak_remaining, len(remaining))
        peak_reverse_ready = max(peak_reverse_ready, len(reverse_ready))
        if any(operations[index].earliest_epoch > epoch for index in remaining):
            raise AssertionError('replayed schedule misses an earliest window')

        epoch_ready = set(reverse_ready)
        peak_epoch_ready = max(peak_epoch_ready, len(epoch_ready))
        selected_this_epoch: list[int] = []
        for slot in range(profile.slots_per_epoch):
            slot_frontier_collection_count += 1
            ready_sort += len(epoch_ready)
            peak_epoch_ready = max(peak_epoch_ready, len(epoch_ready))
            peak_link_frontier = max(
                peak_link_frontier,
                len({operations[index].link for index in epoch_ready}),
            )
            selected = selected_by_slot.get((epoch, slot), set())
            if not epoch_ready:
                if selected:
                    raise AssertionError('schedule selects outside an empty frontier')
                break
            if not selected:
                raise AssertionError(
                    'feasible A1.1 replay encountered an unrecorded used slot'
                )
            if not selected <= epoch_ready or not selected <= remaining:
                raise AssertionError('schedule selection is outside the frontier')
            peak_selected_per_slot = max(
                peak_selected_per_slot,
                len(selected),
            )
            for operation_id in sorted(selected):
                epoch_ready.remove(operation_id)
                remaining.remove(operation_id)
                selected_this_epoch.append(operation_id)

        post_slot_remaining += len(remaining)
        missed_filter += len(remaining)
        if any(
            operations[index].earliest_epoch >= epoch
            for index in remaining
        ):
            raise AssertionError('replayed schedule leaves a due operation')
        reverse_ready.difference_update(selected_this_epoch)
        for operation_id in selected_this_epoch:
            parent = operations[operation_id].parent_operation_id
            if parent is None:
                continue
            unscheduled_child_count[parent] -= 1
            if unscheduled_child_count[parent] == 0:
                reverse_ready.add(parent)
        peak_reverse_ready = max(peak_reverse_ready, len(reverse_ready))
        if not remaining:
            break
    if remaining:
        raise AssertionError('frontier replay exhausted before completion')

    remaining_sort = start_remaining + post_slot_remaining
    return FrontierCollectionCounters(
        operation_count=len(operations),
        processed_epoch_count=processed_epoch_count,
        slot_frontier_collection_count=slot_frontier_collection_count,
        start_remaining_sort_input_item_count=start_remaining,
        post_slot_remaining_sort_input_item_count=post_slot_remaining,
        remaining_sort_input_item_count=remaining_sort,
        expired_filter_input_item_count=expired_filter,
        missed_filter_input_item_count=missed_filter,
        ready_sort_input_item_count=ready_sort,
        ordered_collection_input_item_count=remaining_sort + ready_sort,
        peak_remaining_operation_count=peak_remaining,
        peak_reverse_ready_operation_count=peak_reverse_ready,
        peak_epoch_ready_operation_count=peak_epoch_ready,
        peak_directed_link_frontier_count=peak_link_frontier,
        peak_selected_operation_count_per_slot=peak_selected_per_slot,
    )


def measure_feasible_backward_attempt(
    workload: WorkloadIR,
    trees: tuple[MulticastTree, ...],
    profile: AbstractProfile,
    *,
    horizon: int,
    config: BackwardSchedulerConfig | None = None,
) -> BackwardAttemptMeasurement:
    '''Measure one attempt and fail if instrumentation changes any result byte.'''

    with _COUNTER_LOCK:
        baseline = _frontier_v2.attempt_fixed_tree_horizon_backward(
            workload,
            trees,
            profile,
            horizon=horizon,
            config=config,
        )
        packing = _PackingAccumulator()
        matching = _MatchingAccumulator()
        flow_records: list[_FlowCallCounters] = []
        original_pack = _frontier_v2.generate_pack_candidates
        original_matching = _frontier_v2.select_capacity_matching

        def measured_pack(
            items: tuple[PackingItem, ...],
            *,
            capacity_words: int,
            limits: PackingLimits | None = None,
        ) -> PackCandidateSet:
            result = original_pack(
                items,
                capacity_words=capacity_words,
                limits=limits,
            )
            packing.add(result)
            return result

        def measured_matching(
            candidates: Sequence[CapacityCandidate],
            *,
            sender_capacities: Mapping[int, int],
            receiver_capacities: Mapping[int, int],
            sender_resource_capacities: (
                Mapping[tuple[int, str], int] | None
            ) = None,
            receiver_resource_capacities: (
                Mapping[tuple[int, str], int] | None
            ) = None,
        ) -> CapacityMatchingResult:
            before = len(flow_records)
            result = original_matching(
                candidates,
                sender_capacities=sender_capacities,
                receiver_capacities=receiver_capacities,
                sender_resource_capacities=sender_resource_capacities,
                receiver_resource_capacities=receiver_resource_capacities,
            )
            emitted = len(flow_records) - before
            if emitted not in (0, 1):
                raise AssertionError('one matching emitted multiple flow traces')
            matching.add(
                result,
                flow_records[-1] if emitted else None,
            )
            return result

        _frontier_v2.generate_pack_candidates = measured_pack
        _frontier_v2.select_capacity_matching = measured_matching
        try:
            with _patched_flow(flow_records):
                measured_attempt = (
                    _frontier_v2.attempt_fixed_tree_horizon_backward(
                        workload,
                        trees,
                        profile,
                        horizon=horizon,
                        config=config,
                    )
                )
        finally:
            _frontier_v2.generate_pack_candidates = original_pack
            _frontier_v2.select_capacity_matching = original_matching
    if measured_attempt != baseline:
        raise AssertionError('instrumented scheduler changed its public result')
    if measured_attempt.status != 'feasible':
        failure = measured_attempt.failure
        kind = None if failure is None else failure.kind
        raise ValueError(
            f'A1.2 frontier replay requires a feasible attempt; got {kind!r}'
        )
    frontier = _replay_frontier_collections(
        measured_attempt,
        workload,
        trees,
        profile,
    )
    return BackwardAttemptMeasurement(
        attempt=measured_attempt,
        packing=packing.freeze(),
        matching=matching.freeze(),
        frontier=frontier,
        semantics_unchanged=True,
    )


__all__ = [
    'A12_COUNTER_ALGORITHM',
    'A12_COUNTER_SCOPE',
    'BackwardAttemptMeasurement',
    'CapacityMatchingMeasurement',
    'FrontierCollectionCounters',
    'MatchingWorkCounters',
    'PackingWorkCounters',
    'measure_capacity_matching',
    'measure_feasible_backward_attempt',
]
