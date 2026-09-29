#!/usr/bin/env python3
'''Run deterministic A1.2 work-growth probes without timing the host.'''

from __future__ import annotations

import argparse
from dataclasses import asdict
import json
from math import log
from pathlib import Path
import sys
from typing import Any


HERE = Path(__file__).resolve().parent
REPO = HERE.parents[1]
if str(REPO / 'src') not in sys.path:
    sys.path.insert(0, str(REPO / 'src'))

from waferqeq_compiler.bmatching import CapacityCandidate  # noqa: E402
from waferqeq_compiler.frontier_v2 import (  # noqa: E402
    REVERSE_URGENCY_GREEDY_ADMISSION,
    BackwardSchedulerConfig,
)
from waferqeq_compiler.ir import (  # noqa: E402
    AbstractProfile,
    MeshSpec,
    MulticastTree,
    ValueDemand,
    WorkloadIR,
    schedule_sha256,
)
from waferqeq_compiler.work_counters_a12 import (  # noqa: E402
    A12_COUNTER_ALGORITHM,
    A12_COUNTER_SCOPE,
    BackwardAttemptMeasurement,
    CapacityMatchingMeasurement,
    measure_capacity_matching,
    measure_feasible_backward_attempt,
)


SCHEMA = 'waferqeq.a12-deterministic-work-growth-probe'
VERSION = 1
MAX_LINEAR_EFFECTIVE_POWER = 1.25
FROZEN_PREREGISTRATION_NONCONFORMANCE_REASONS = (
    'synthetic-size-matrix-differs-from-frozen-protocol',
    'required-17-counter-aggregate-not-implemented',
    'required-structural-peak-matrix-not-implemented',
    'frozen-m4-case-not-implemented',
    'full-hash-seed-matrix-not-implemented',
    'scheduler-remediation-not-implemented',
)


def _profile(label: str) -> AbstractProfile:
    return AbstractProfile(
        profile_id=f'a12-work-probe:{label}',
        slots_per_epoch=1,
        max_batch_words=1,
        max_outgoing_batches_per_pe_slot=1,
        max_incoming_batches_per_pe_slot=1,
        max_resident_words_per_pe=1_000_000_000,
        resource_capacities=(
            ('receiver:recv0', 1),
            ('sender:send0', 1),
        ),
    )


def _same_link_fixture(
    operation_count: int,
) -> tuple[WorkloadIR, tuple[MulticastTree, ...], AbstractProfile]:
    if operation_count <= 0:
        raise ValueError('same-link operation count must be positive')
    demands = tuple(
        ValueDemand(value_id, 0, (0, 1), 1)
        for value_id in range(operation_count)
    )
    trees = tuple(
        MulticastTree(value_id, 0, (0, 1), ((0, 1),))
        for value_id in range(operation_count)
    )
    return (
        WorkloadIR(
            MeshSpec(2, 1),
            demands,
            f'a12-same-link-{operation_count}',
        ),
        trees,
        _profile(f'same-link-{operation_count}'),
    )


def _chain_fixture(
    operation_count: int,
) -> tuple[WorkloadIR, tuple[MulticastTree, ...], AbstractProfile]:
    if operation_count <= 0:
        raise ValueError('chain operation count must be positive')
    terminal = operation_count
    workload = WorkloadIR(
        MeshSpec(operation_count + 1, 1),
        (ValueDemand(0, 0, (0, terminal), 1),),
        f'a12-chain-{operation_count}',
    )
    tree = MulticastTree(
        0,
        0,
        (0, terminal),
        tuple((pe, pe + 1) for pe in range(operation_count)),
    )
    return workload, (tree,), _profile(f'chain-{operation_count}')


def _directed_grid(
    height: int,
    width: int,
) -> tuple[
    tuple[CapacityCandidate, ...],
    dict[int, int],
    dict[int, int],
]:
    if height <= 1 or width <= 1:
        raise ValueError('grid dimensions must exceed one')
    edges: list[tuple[int, int]] = []
    for row in range(height):
        for column in range(width):
            sender = row * width + column
            for row_delta, column_delta in (
                (-1, 0),
                (0, -1),
                (0, 1),
                (1, 0),
            ):
                neighbor_row = row + row_delta
                neighbor_column = column + column_delta
                if (
                    0 <= neighbor_row < height
                    and 0 <= neighbor_column < width
                ):
                    receiver = neighbor_row * width + neighbor_column
                    edges.append((sender, receiver))
    candidates = tuple(
        CapacityCandidate(
            candidate_id,
            sender,
            receiver,
            (candidate_id,),
        )
        for candidate_id, (sender, receiver) in enumerate(edges)
    )
    capacities = {pe: 1 for pe in range(height * width)}
    return candidates, capacities, dict(capacities)


def _assert_attempt_replay(
    first: BackwardAttemptMeasurement,
    second: BackwardAttemptMeasurement,
) -> None:
    if first != second:
        raise AssertionError('A1.2 backward counters did not replay exactly')


def _assert_matching_replay(
    first: CapacityMatchingMeasurement,
    second: CapacityMatchingMeasurement,
) -> None:
    if first != second:
        raise AssertionError('A1.2 matching counters did not replay exactly')


def _attempt_row(
    family: str,
    input_size: int,
    measurement: BackwardAttemptMeasurement,
) -> dict[str, Any]:
    attempt = measurement.attempt
    assert attempt.schedule is not None
    assert attempt.verification is not None
    return {
        'family': family,
        'input_size': input_size,
        'operation_count': attempt.operation_count,
        'epoch_count': attempt.verification.epoch_count,
        'batch_count': attempt.verification.batch_count,
        'used_step_count': attempt.verification.used_step_count,
        'schedule_sha256': schedule_sha256(attempt.schedule),
        'semantics_unchanged': measurement.semantics_unchanged,
        'packing': asdict(measurement.packing),
        'matching': asdict(measurement.matching),
        'frontier': asdict(measurement.frontier),
    }


def _same_link_rows(sizes: tuple[int, ...]) -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []
    config = BackwardSchedulerConfig(
        admission_policy=REVERSE_URGENCY_GREEDY_ADMISSION
    )
    for size in sizes:
        workload, trees, profile = _same_link_fixture(size)
        first = measure_feasible_backward_attempt(
            workload,
            trees,
            profile,
            horizon=size,
            config=config,
        )
        second = measure_feasible_backward_attempt(
            workload,
            trees,
            profile,
            horizon=size,
            config=config,
        )
        _assert_attempt_replay(first, second)
        rows.append(_attempt_row('same-link', size, first))
    return rows


def _chain_rows(sizes: tuple[int, ...]) -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []
    config = BackwardSchedulerConfig(
        admission_policy=REVERSE_URGENCY_GREEDY_ADMISSION
    )
    for size in sizes:
        workload, trees, profile = _chain_fixture(size)
        first = measure_feasible_backward_attempt(
            workload,
            trees,
            profile,
            horizon=size,
            config=config,
        )
        second = measure_feasible_backward_attempt(
            workload,
            trees,
            profile,
            horizon=size,
            config=config,
        )
        _assert_attempt_replay(first, second)
        rows.append(_attempt_row('chain', size, first))
    return rows


def _grid_rows(
    height: int,
    widths: tuple[int, ...],
) -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []
    for width in widths:
        candidates, sender_capacities, receiver_capacities = _directed_grid(
            height,
            width,
        )
        first = measure_capacity_matching(
            candidates,
            sender_capacities=sender_capacities,
            receiver_capacities=receiver_capacities,
        )
        second = measure_capacity_matching(
            candidates,
            sender_capacities=sender_capacities,
            receiver_capacities=receiver_capacities,
        )
        _assert_matching_replay(first, second)
        rows.append(
            {
                'family': 'directed-grid-matching',
                'height': height,
                'width': width,
                'pe_count': height * width,
                'input_size': first.result.candidate_count,
                'candidate_count': first.result.candidate_count,
                'selected_candidate_count': first.result.cardinality,
                'selected_candidate_ids': (
                    first.result.selected_candidate_ids
                ),
                'encoded_priority_cost': (
                    first.result.encoded_priority_cost
                ),
                'semantics_unchanged': first.semantics_unchanged,
                'matching': asdict(first.counters),
            }
        )
    return rows


def _nested_metric(row: dict[str, Any], path: tuple[str, ...]) -> int:
    value: Any = row
    for component in path:
        value = value[component]
    if not isinstance(value, int) or isinstance(value, bool) or value <= 0:
        raise AssertionError(f'growth metric {path!r} is not positive')
    return value


def _growth_records(
    rows: list[dict[str, Any]],
    metric_path: tuple[str, ...],
) -> list[dict[str, Any]]:
    records: list[dict[str, Any]] = []
    for lower, upper in zip(rows, rows[1:]):
        lower_input = int(lower['input_size'])
        upper_input = int(upper['input_size'])
        lower_work = _nested_metric(lower, metric_path)
        upper_work = _nested_metric(upper, metric_path)
        input_ratio = upper_input / lower_input
        work_ratio = upper_work / lower_work
        effective_power = log(work_ratio) / log(input_ratio)
        records.append(
            {
                'from_input_size': lower_input,
                'to_input_size': upper_input,
                'input_ratio': round(input_ratio, 9),
                'from_work': lower_work,
                'to_work': upper_work,
                'work_ratio': round(work_ratio, 9),
                'work_per_input_growth': round(
                    work_ratio / input_ratio,
                    9,
                ),
                'effective_power': round(effective_power, 9),
                'linear_gate_passed': (
                    effective_power <= MAX_LINEAR_EFFECTIVE_POWER
                ),
            }
        )
    return records


def build_probe(
    *,
    same_link_sizes: tuple[int, ...],
    grid_height: int,
    grid_widths: tuple[int, ...],
    chain_sizes: tuple[int, ...],
) -> dict[str, Any]:
    '''Build the canonical deterministic counter record for three families.'''

    same_link = _same_link_rows(same_link_sizes)
    grid = _grid_rows(grid_height, grid_widths)
    chain = _chain_rows(chain_sizes)
    growth = {
        'same_link_packing_transitions': _growth_records(
            same_link,
            ('packing', 'transition_count'),
        ),
        'directed_grid_ssap_edge_scans': _growth_records(
            grid,
            ('matching', 'residual_edge_scan_count'),
        ),
        'chain_remaining_sort_inputs': _growth_records(
            chain,
            ('frontier', 'remaining_sort_input_item_count'),
        ),
    }
    all_rows = same_link + grid + chain
    semantic_gate = all(row['semantics_unchanged'] for row in all_rows)
    packing_gate = all(
        row['packing']['fallback_call_count'] == 0
        and row['packing']['candidate_truncation_count'] == 0
        for row in same_link + chain
    )
    linear_gate = all(
        segment['linear_gate_passed']
        for family in growth.values()
        for segment in family
    )
    return {
        'schema': SCHEMA,
        'version': VERSION,
        'tranche_kind': 'diagnostic-instrumentation-only',
        'frozen_preregistration_conformance': False,
        'frozen_preregistration_nonconformance_reasons': (
            FROZEN_PREREGISTRATION_NONCONFORMANCE_REASONS
        ),
        'scheduler_remediation_implemented': False,
        'counter_algorithm': A12_COUNTER_ALGORITHM,
        'counter_scope': A12_COUNTER_SCOPE,
        'claim_boundary': {
            'deterministic_algorithm_work_only': True,
            'host_elapsed_time_recorded': False,
            'fabric_simulator_execution_claimed': False,
            'physical_wse_performance_claimed': False,
            'scheduler_scalability_claimed': False,
            'scheduler_remediation_claimed': False,
        },
        'families': {
            'same_link': same_link,
            'directed_grid_matching': grid,
            'chain': chain,
        },
        'growth': growth,
        'gates': {
            'instrumentation_semantic_equivalence': semantic_gate,
            'deterministic_counter_replay': True,
            'zero_packing_fallback_or_truncation': packing_gate,
            'maximum_linear_effective_power': (
                MAX_LINEAR_EFFECTIVE_POWER
            ),
            'linear_work_growth': linear_gate,
            'scheduler_scalability_label_allowed': (
                semantic_gate and packing_gate and linear_gate
            ),
        },
    }


def _parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        '--quick',
        action='store_true',
        help='run tiny CI-sized families instead of the default tranche',
    )
    parser.add_argument(
        '--pretty',
        action='store_true',
        help='pretty-print instead of emitting canonical compact JSON',
    )
    return parser.parse_args()


def main() -> int:
    args = _parse_args()
    if args.quick:
        dimensions = {
            'same_link_sizes': (8, 16),
            'grid_height': 4,
            'grid_widths': (4, 8),
            'chain_sizes': (8, 16),
        }
    else:
        dimensions = {
            'same_link_sizes': (64, 128, 256, 512),
            'grid_height': 8,
            'grid_widths': (8, 16, 32),
            'chain_sizes': (128, 256, 512, 1024),
        }
    record = build_probe(**dimensions)
    if args.pretty:
        print(json.dumps(record, sort_keys=True, indent=2))
    else:
        print(
            json.dumps(
                record,
                sort_keys=True,
                separators=(',', ':'),
                ensure_ascii=True,
                allow_nan=False,
            )
        )
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
