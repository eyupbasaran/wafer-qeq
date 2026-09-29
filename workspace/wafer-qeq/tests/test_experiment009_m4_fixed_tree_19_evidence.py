from __future__ import annotations

import hashlib
import json
from pathlib import Path
import sys

import pytest

from waferqeq_compiler import (
    compute_lower_bounds,
    decode_schedule_bytes,
    schedule_sha256,
    verify_schedule,
)
from waferqeq_compiler.precedence import (
    build_fixed_batch_precedence_certificate,
    fixed_batch_precedence_certificate_sha256,
    verify_fixed_batch_precedence_certificate,
)


REPO = Path(__file__).resolve().parents[1]
M4_EXPERIMENT = REPO / 'experiments' / '006_cho105_sparse_wse'
COMPILER_EXPERIMENT = REPO / 'experiments' / '008_wse_schedule_compiler'
DATASET = REPO / 'data' / 'generated' / 'lammps-reaxff-cho105-exact-v1'
EVIDENCE = (
    REPO
    / 'experiments'
    / '009_exact_schedule_oracle'
    / 'evidence'
    / 'm4-fixed-tree-19'
)
for path in (M4_EXPERIMENT, COMPILER_EXPERIMENT):
    if str(path) not in sys.path:
        sys.path.insert(0, str(path))

import m4_import as IMPORT  # noqa: E402
import m4_sparse_schedule as M4  # noqa: E402
import preprocess as PREPROCESS  # noqa: E402


pytestmark = pytest.mark.skipif(
    not DATASET.is_dir(), reason='local converted CHO105 dataset absent'
)


def _sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def test_exact_19_evidence_manifest_and_claim_boundary_are_pinned() -> None:
    manifest = json.loads(
        (EVIDENCE / 'manifest.json').read_text(encoding='ascii')
    )
    for entry in manifest['entries']:
        path = EVIDENCE / entry['file']
        assert path.stat().st_size == entry['bytes']
        assert _sha256(path) == entry['sha256']

    attempt = json.loads(
        (EVIDENCE / 'attempt.json').read_text(encoding='ascii')
    )
    assert attempt['status'] == 'exact-19'
    assert attempt['formal_proof'] is False
    assert attempt['model_sha256'] == (
        'fcdcd3d8dbe371dd072ffed3409612e3303117b39634b19deb2aca9e4f685251'
    )
    assert attempt['solver']['status'] == 0
    assert attempt['solver']['success'] is True
    assert attempt['solver']['primal_objective']['decimal'] == 19.0
    assert attempt['solver']['dual_bound']['decimal'] == 19.0
    assert attempt['solver']['relative_gap']['decimal'] == 0.0
    assert attempt['witness']['integer_rows_replayed'] is True
    assert attempt['witness']['verifier_replayed'] is True
    assert attempt['claim_boundary']['physical_wse_legality'] is False
    assert attempt['claim_boundary']['physical_cycles_or_speedup'] is False
    assert (
        attempt['claim_boundary']['wall_time_is_clean_performance_datum']
        is False
    )
    assert attempt['limits']['observed_contention_pid'] == 8536
    assert (
        attempt['limits']['wall_time_is_clean_performance_datum']
        is False
    )


def test_emitted_exact_19_schedule_replays_against_frozen_m4() -> None:
    schedule_bytes = (EVIDENCE / 'feasible-schedule.json').read_bytes()
    schedule = decode_schedule_bytes(schedule_bytes)
    report = verify_schedule(schedule, profile=IMPORT.M4_ABSTRACT_PROFILE)

    prepared = PREPROCESS.prepare_frame(DATASET, timestep=0)
    legacy = M4.build_sparse_schedule(prepared)
    incumbent = IMPORT.import_m4_sparse_schedule(
        legacy,
        legacy_fingerprint=M4.schedule_fingerprint(legacy),
        dataset_id=prepared.trajectory.dataset_id,
    )
    assert schedule.workload == incumbent.workload
    assert schedule.trees == incumbent.trees
    assert schedule_sha256(schedule) == (
        '3a65dc903ec2aad0ee812753bf85d8033fdc3512d5c68af614ed65892f01ca2d'
    )
    assert report.epoch_count == 19
    assert report.batch_count == 1_406
    assert report.used_step_count == 38
    assert report.tree_edge_count == 6_288
    assert report.maximum_batch_words == 30
    assert report.maximum_resident_words_on_one_pe == 196

    bounds = compute_lower_bounds(
        schedule.workload,
        schedule=schedule,
        profile=IMPORT.M4_ABSTRACT_PROFILE,
    )
    assert bounds.fixed_tree_dilation_hops == 19
    assert bounds.minimum_abstract_profile_epochs == 19
    assert bounds.schedule_epoch_count == 19

    certificate = build_fixed_batch_precedence_certificate(schedule)
    precedence = verify_fixed_batch_precedence_certificate(
        schedule, certificate
    )
    assert precedence.minimum_causal_epochs == 19
    assert fixed_batch_precedence_certificate_sha256(certificate) == (
        'b30c40cfe54f9fb2e9ddb5672a85ee7254d0eac9aca9a30c2395e47b6344c921'
    )
