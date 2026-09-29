from __future__ import annotations

from dataclasses import replace
import os
from pathlib import Path
import statistics
import subprocess
import sys

import numpy as np
import pytest

from waferqeq_compiler import (
    ScheduleViolation,
    compute_lower_bounds,
    schedule_sha256,
    verify_schedule,
)


REPO = Path(__file__).resolve().parents[1]
M4_EXPERIMENT = REPO / "experiments" / "006_cho105_sparse_wse"
COMPILER_EXPERIMENT = REPO / "experiments" / "008_wse_schedule_compiler"
DATASET = REPO / "data" / "generated" / "lammps-reaxff-cho105-exact-v1"
for path in (M4_EXPERIMENT, COMPILER_EXPERIMENT):
    if str(path) not in sys.path:
        sys.path.insert(0, str(path))

import m4_import as IMPORT  # noqa: E402
import m4_sparse_schedule as M4  # noqa: E402
import preprocess as PREPROCESS  # noqa: E402


pytestmark = pytest.mark.skipif(
    not DATASET.is_dir(), reason="local converted CHO105 dataset absent"
)


@pytest.fixture(scope="module")
def legacy():
    prepared = PREPROCESS.prepare_frame(DATASET, timestep=0)
    schedule = M4.build_sparse_schedule(prepared)
    return prepared, schedule


@pytest.fixture(scope="module")
def imported(legacy):
    prepared, schedule = legacy
    return IMPORT.import_m4_sparse_schedule(
        schedule,
        legacy_fingerprint=M4.schedule_fingerprint(schedule),
        dataset_id=prepared.trajectory.dataset_id,
    )


def test_imported_m4_schedule_reproduces_semantics_and_counts(imported) -> None:
    report = verify_schedule(imported, profile=IMPORT.M4_ABSTRACT_PROFILE)
    assert report.value_count == 105
    assert report.tree_edge_count == 6_288
    assert report.batch_count == 2_017
    assert report.epoch_count == 20
    assert report.delivered_memberships == 6_393
    assert report.transit_only_memberships == 2_140
    assert report.maximum_resident_values_on_one_pe == 98
    assert report.maximum_resident_words_on_one_pe == 196
    assert report.maximum_batch_words == 30
    assert sum(len(demand.terminal_pes) for demand in imported.workload.demands) == 4_253
    terminal_counts = [
        len(demand.terminal_pes) for demand in imported.workload.demands
    ]
    assert min(terminal_counts) == 11
    assert statistics.median(terminal_counts) == 40
    assert max(terminal_counts) == 67

    horizontal_counts = [
        sum(
            len(batch.value_ids)
            for batch in imported.batches
            if batch.epoch == epoch
        )
        for epoch in range(14)
    ]
    vertical_owner_counts = [
        sum(
            len(batch.value_ids)
            for batch in imported.batches
            if batch.epoch == 14 + stage
        )
        for stage in range(6)
    ]
    vertical_batch_counts = [
        sum(1 for batch in imported.batches if batch.epoch == 14 + stage)
        for stage in range(6)
    ]
    assert horizontal_counts == [195, 180, 167, 154, 140, 126, 112, 98, 84, 70, 56, 42, 28, 14]
    assert vertical_owner_counts == [1750, 1283, 910, 543, 206, 130]
    assert vertical_batch_counts == [176, 126, 100, 71, 49, 29]


def test_import_recomputes_fingerprint_from_supplied_legacy_object(legacy) -> None:
    prepared, schedule = legacy
    corrupted_x_min = np.array(schedule.x_min, copy=True)
    corrupted_x_min[0] ^= np.uint32(1)
    corrupted = replace(schedule, x_min=corrupted_x_min)
    with pytest.raises(ValueError, match='fingerprints differ'):
        IMPORT.import_m4_sparse_schedule(
            corrupted,
            legacy_fingerprint=IMPORT.LEGACY_M4_FINGERPRINT,
            dataset_id=prepared.trajectory.dataset_id,
        )


def test_generic_lowering_reproduces_all_legacy_arrays_and_fingerprint(
    legacy,
    imported,
) -> None:
    _, legacy_schedule = legacy
    observed = IMPORT.lower_to_legacy_m4_arrays(imported)
    expected = M4._event_arrays(legacy_schedule)
    assert set(observed) == set(expected)
    for name in sorted(expected):
        assert observed[name].dtype == expected[name].dtype
        assert observed[name].shape == expected[name].shape
        np.testing.assert_array_equal(observed[name], expected[name])
    assert IMPORT.legacy_fingerprint_from_arrays(observed) == (
        IMPORT.LEGACY_M4_FINGERPRINT
    )


def test_generic_ir_fingerprint_is_separate_and_pinned(imported) -> None:
    assert schedule_sha256(imported) == (
        '85195420b99a409babe4c789daa48c18cb9dbcb4c1f617aac10e078eddc5950b'
    )
    assert schedule_sha256(imported) != IMPORT.LEGACY_M4_FINGERPRINT
    assert dict(imported.provenance)["legacy_m4_fingerprint_sha256"] == (
        IMPORT.LEGACY_M4_FINGERPRINT
    )


def test_m4_initial_topology_profile_bounds_are_pinned(imported) -> None:
    bounds = compute_lower_bounds(
        imported.workload,
        schedule=imported,
        profile=IMPORT.M4_ABSTRACT_PROFILE,
    )
    assert bounds.shortest_path_dilation_hops == 19
    assert bounds.maximum_source_injection_words == 2
    assert bounds.maximum_receiver_acceptance_words == 132
    assert bounds.maximum_axis_cut_average_words_per_link == 28
    assert bounds.maximum_singleton_cut_average_words_per_link == 47
    assert bounds.maximum_singleton_cut_indivisible_words_per_link == 48
    assert bounds.fixed_tree_dilation_hops == 19
    assert bounds.maximum_fixed_directed_link_words == 134
    assert bounds.maximum_fixed_directed_link_words_edge == (68, 83)
    assert bounds.maximum_fixed_outgoing_words_per_pe == 248
    assert bounds.maximum_fixed_outgoing_words_pe == 68
    assert bounds.maximum_fixed_incoming_words_per_pe == 194
    assert bounds.maximum_fixed_incoming_words_pe == 68
    assert bounds.maximum_fixed_directed_link_batches == 14
    assert bounds.maximum_fixed_outgoing_batches_per_pe == 24
    assert bounds.maximum_fixed_outgoing_batches_pe == 20
    assert bounds.maximum_fixed_incoming_batches_per_pe == 20
    assert bounds.maximum_fixed_incoming_batches_pe == 5
    assert bounds.total_fixed_batches == 2_017
    assert bounds.minimum_abstract_profile_epochs == 19
    assert bounds.schedule_epoch_count == 20
    assert bounds.minimum_abstract_profile_epochs <= bounds.schedule_epoch_count


def test_generic_ir_hash_is_independent_of_python_hash_seed() -> None:
    code = '''
import sys
from pathlib import Path
r = Path.cwd()
sys.path[:0] = [str(r / 'experiments/006_cho105_sparse_wse'), str(r / 'experiments/008_wse_schedule_compiler')]
import preprocess as p, m4_sparse_schedule as m, m4_import as i
from waferqeq_compiler import schedule_sha256
x = p.prepare_frame(r / 'data/generated/lammps-reaxff-cho105-exact-v1', timestep=0)
s = m.build_sparse_schedule(x)
g = i.import_m4_sparse_schedule(s, legacy_fingerprint=m.schedule_fingerprint(s), dataset_id=x.trajectory.dataset_id)
print(schedule_sha256(g))
'''
    observed = []
    for seed in ('1', '927461'):
        environment = dict(os.environ)
        environment['PYTHONHASHSEED'] = seed
        observed.append(
            subprocess.check_output(
                [sys.executable, '-c', code],
                cwd=REPO,
                env=environment,
                text=True,
            ).strip()
        )
    assert observed == [
        '85195420b99a409babe4c789daa48c18cb9dbcb4c1f617aac10e078eddc5950b',
        '85195420b99a409babe4c789daa48c18cb9dbcb4c1f617aac10e078eddc5950b',
    ]


def test_reversed_m4_edge_fails_independent_verifier(imported) -> None:
    tree = imported.trees[0]
    sender, receiver = tree.edges[0]
    corrupted_edges = tuple(
        sorted(((receiver, sender), *tree.edges[1:]))
    )
    bad = replace(
        imported,
        trees=(replace(tree, edges=corrupted_edges), *imported.trees[1:]),
    )
    with pytest.raises(ScheduleViolation):
        verify_schedule(bad, profile=IMPORT.M4_ABSTRACT_PROFILE)
