from __future__ import annotations

import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys

from waferqeq_compiler.bmatching import CapacityCandidate
from waferqeq_compiler.frontier_v2 import (
    REVERSE_URGENCY_GREEDY_ADMISSION,
    BackwardSchedulerConfig,
)
from waferqeq_compiler.ir import (
    AbstractProfile,
    MeshSpec,
    MulticastTree,
    ValueDemand,
    WorkloadIR,
)
from waferqeq_compiler.work_counters_a12 import (
    measure_capacity_matching,
    measure_feasible_backward_attempt,
)


REPO = Path(__file__).resolve().parents[1]
EXPERIMENT_013_EVIDENCE = (
    REPO
    / 'experiments/013_frontier_scheduler_a11/evidence/a11-evidence.json'
)
EXPERIMENT_013_EVIDENCE_SHA256 = (
    '12433d9c271ec72b2637ecb7d1ba5e14de8c521f671bfe7ab39aa227e44ae70f'
)


def _profile(label: str) -> AbstractProfile:
    return AbstractProfile(
        profile_id=f'a12-test:{label}',
        slots_per_epoch=1,
        max_batch_words=1,
        max_outgoing_batches_per_pe_slot=1,
        max_incoming_batches_per_pe_slot=1,
        max_resident_words_per_pe=1_000_000,
        resource_capacities=(
            ('receiver:recv0', 1),
            ('sender:send0', 1),
        ),
    )


def _same_link(
    operation_count: int,
) -> tuple[WorkloadIR, tuple[MulticastTree, ...], AbstractProfile]:
    demands = tuple(
        ValueDemand(value_id, 0, (0, 1), 1)
        for value_id in range(operation_count)
    )
    trees = tuple(
        MulticastTree(value_id, 0, (0, 1), ((0, 1),))
        for value_id in range(operation_count)
    )
    return (
        WorkloadIR(MeshSpec(2, 1), demands, f'a12-test-link-{operation_count}'),
        trees,
        _profile(f'link-{operation_count}'),
    )


def _chain(
    operation_count: int,
) -> tuple[WorkloadIR, tuple[MulticastTree, ...], AbstractProfile]:
    terminal = operation_count
    workload = WorkloadIR(
        MeshSpec(operation_count + 1, 1),
        (ValueDemand(0, 0, (0, terminal), 1),),
        f'a12-test-chain-{operation_count}',
    )
    tree = MulticastTree(
        0,
        0,
        (0, terminal),
        tuple((pe, pe + 1) for pe in range(operation_count)),
    )
    return workload, (tree,), _profile(f'chain-{operation_count}')


def _greedy_config() -> BackwardSchedulerConfig:
    return BackwardSchedulerConfig(
        admission_policy=REVERSE_URGENCY_GREEDY_ADMISSION
    )


def test_exact_ssap_counters_preserve_matching_semantics() -> None:
    candidates = (
        CapacityCandidate(0, 0, 2, (0,)),
        CapacityCandidate(1, 0, 3, (1,)),
        CapacityCandidate(2, 1, 2, (2,)),
        CapacityCandidate(3, 1, 3, (3,)),
    )

    measurement = measure_capacity_matching(
        candidates,
        sender_capacities={0: 1, 1: 1},
        receiver_capacities={2: 1, 3: 1},
    )

    assert measurement.semantics_unchanged
    assert measurement.result.selected_candidate_ids == (0, 3)
    assert measurement.counters.call_count == 1
    assert measurement.counters.candidate_count == 4
    assert measurement.counters.selected_candidate_count == 2
    assert measurement.counters.augmentation_count == 2
    assert measurement.counters.flow_unit_count == 2
    assert measurement.counters.dijkstra_round_count == 3
    assert measurement.counters.predecessor_edge_visit_count == 10
    assert measurement.counters.residual_update_edge_count == 10
    assert measurement.counters.residual_edge_scan_count > 0
    assert measurement.counters.peak_heap_size > 0


def test_same_link_probe_exposes_exact_quadratic_packing_work() -> None:
    workload, trees, profile = _same_link(8)

    measurement = measure_feasible_backward_attempt(
        workload,
        trees,
        profile,
        horizon=8,
        config=_greedy_config(),
    )

    assert measurement.semantics_unchanged
    assert measurement.packing.call_count == 8
    assert measurement.packing.input_item_count == 36
    assert measurement.packing.transition_count == 64
    assert measurement.packing.peak_input_item_count == 8
    assert measurement.packing.fallback_call_count == 0
    assert measurement.packing.candidate_truncation_count == 0
    assert measurement.frontier.remaining_sort_input_item_count == 64
    assert measurement.frontier.peak_epoch_ready_operation_count == 8
    assert measurement.frontier.peak_directed_link_frontier_count == 1


def test_chain_probe_exposes_exact_quadratic_remaining_collection_work() -> None:
    workload, trees, profile = _chain(8)

    measurement = measure_feasible_backward_attempt(
        workload,
        trees,
        profile,
        horizon=8,
        config=_greedy_config(),
    )

    assert measurement.semantics_unchanged
    assert measurement.frontier.operation_count == 8
    assert measurement.frontier.processed_epoch_count == 8
    assert measurement.frontier.start_remaining_sort_input_item_count == 36
    assert measurement.frontier.post_slot_remaining_sort_input_item_count == 28
    assert measurement.frontier.remaining_sort_input_item_count == 64
    assert measurement.frontier.ready_sort_input_item_count == 8
    assert measurement.frontier.peak_remaining_operation_count == 8
    assert measurement.frontier.peak_reverse_ready_operation_count == 1
    assert measurement.frontier.peak_epoch_ready_operation_count == 1


def test_quick_three_family_probe_denies_scalability_label() -> None:
    output = subprocess.check_output(
        [
            sys.executable,
            'experiments/014_scaling_a12/run_probe.py',
            '--quick',
        ],
        cwd=REPO,
        text=True,
    )
    record = json.loads(output)

    assert record['schema'] == 'waferqeq.a12-deterministic-work-growth-probe'
    assert record['gates']['instrumentation_semantic_equivalence'] is True
    assert record['gates']['deterministic_counter_replay'] is True
    assert record['gates']['zero_packing_fallback_or_truncation'] is True
    assert record['gates']['linear_work_growth'] is False
    assert record['gates']['scheduler_scalability_label_allowed'] is False
    assert (
        record['growth']['same_link_packing_transitions'][0]['work_ratio']
        == 4.0
    )
    assert (
        record['growth']['chain_remaining_sort_inputs'][0]['work_ratio']
        == 4.0
    )


def test_diagnostic_probe_cannot_be_labeled_as_frozen_preregistration() -> None:
    output = subprocess.check_output(
        [
            sys.executable,
            'experiments/014_scaling_a12/run_probe.py',
            '--quick',
        ],
        cwd=REPO,
        text=True,
    )
    record = json.loads(output)

    assert record['tranche_kind'] == 'diagnostic-instrumentation-only'
    assert record['frozen_preregistration_conformance'] is False
    assert record['scheduler_remediation_implemented'] is False
    assert record['frozen_preregistration_nonconformance_reasons'] == [
        'synthetic-size-matrix-differs-from-frozen-protocol',
        'required-17-counter-aggregate-not-implemented',
        'required-structural-peak-matrix-not-implemented',
        'frozen-m4-case-not-implemented',
        'full-hash-seed-matrix-not-implemented',
        'scheduler-remediation-not-implemented',
    ]
    assert record['claim_boundary']['scheduler_remediation_claimed'] is False
    assert record['gates']['scheduler_scalability_label_allowed'] is False


def test_matching_counters_are_hash_seed_independent() -> None:
    code = '''
import json
from dataclasses import asdict
from waferqeq_compiler.bmatching import CapacityCandidate
from waferqeq_compiler.work_counters_a12 import measure_capacity_matching
candidates = tuple(
    CapacityCandidate(i, sender, receiver, (i,))
    for i, (sender, receiver) in enumerate(
        ((0, 2), (0, 3), (1, 2), (1, 3))
    )
)
measurement = measure_capacity_matching(
    candidates,
    sender_capacities={0: 1, 1: 1},
    receiver_capacities={2: 1, 3: 1},
)
print(json.dumps(asdict(measurement.counters), sort_keys=True))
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


def test_experiment013_seal_and_source_closure_are_unchanged() -> None:
    evidence_bytes = EXPERIMENT_013_EVIDENCE.read_bytes()
    assert hashlib.sha256(evidence_bytes).hexdigest() == (
        EXPERIMENT_013_EVIDENCE_SHA256
    )
    evidence = json.loads(evidence_bytes)
    source_paths = {
        source['path'] for source in evidence['source_files']
    }
    assert 'src/waferqeq_compiler/work_counters_a12.py' not in source_paths
    for source in evidence['source_files']:
        path = REPO / source['path']
        assert path.stat().st_size == source['bytes']
        assert hashlib.sha256(path.read_bytes()).hexdigest() == source['sha256']
