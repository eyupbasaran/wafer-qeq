from __future__ import annotations

from pathlib import Path
import sys

import pytest

from waferqeq_compiler.bounds import compute_lower_bounds
from waferqeq_compiler.ir import schedule_sha256
from waferqeq_compiler.precedence import (
    FIXED_BATCH_PRECEDENCE_SCOPE,
    build_fixed_batch_precedence_certificate,
    fixed_batch_precedence_certificate_sha256,
    verify_fixed_batch_precedence_certificate,
)
from waferqeq_compiler.verify import verify_semantics


REPO = Path(__file__).resolve().parents[1]
M4_EXPERIMENT = REPO / 'experiments' / '006_cho105_sparse_wse'
COMPILER_EXPERIMENT = REPO / 'experiments' / '008_wse_schedule_compiler'
DATASET = REPO / 'data' / 'generated' / 'lammps-reaxff-cho105-exact-v1'
for path in (M4_EXPERIMENT, COMPILER_EXPERIMENT):
    if str(path) not in sys.path:
        sys.path.insert(0, str(path))

import m4_import as IMPORT  # noqa: E402
import m4_sparse_schedule as M4  # noqa: E402
import preprocess as PREPROCESS  # noqa: E402


pytestmark = pytest.mark.skipif(
    not DATASET.is_dir(), reason='local converted CHO105 dataset absent'
)


@pytest.fixture(scope='module')
def imported_m4():
    prepared = PREPROCESS.prepare_frame(DATASET, timestep=0)
    legacy = M4.build_sparse_schedule(prepared)
    return IMPORT.import_m4_sparse_schedule(
        legacy,
        legacy_fingerprint=M4.schedule_fingerprint(legacy),
        dataset_id=prepared.trajectory.dataset_id,
    )


def test_m4_fixed_packing_has_a_pinned_twenty_batch_causal_path(
    imported_m4,
) -> None:
    assert schedule_sha256(imported_m4) == (
        '85195420b99a409babe4c789daa48c18cb9dbcb4c1f617aac10e078eddc5950b'
    )
    semantic_report = verify_semantics(imported_m4)
    assert semantic_report.epoch_count == 20

    tree_bounds = compute_lower_bounds(
        imported_m4.workload,
        trees=imported_m4.trees,
    )
    assert tree_bounds.fixed_tree_dilation_hops == 19

    certificate = build_fixed_batch_precedence_certificate(imported_m4)
    replay = verify_fixed_batch_precedence_certificate(
        imported_m4, certificate
    )
    assert replay.scope == FIXED_BATCH_PRECEDENCE_SCOPE
    assert replay.dependency_edge_count == 3_278
    assert replay.path_length_batches == 20
    assert replay.minimum_causal_epochs == 20
    assert certificate.path_batch_ids == (
        194,
        374,
        541,
        695,
        835,
        961,
        1073,
        1171,
        1255,
        1325,
        1381,
        1423,
        1451,
        1465,
        1627,
        1753,
        1853,
        1924,
        1973,
        2002,
    )
    assert tuple(
        witness.value_id for witness in certificate.path_witnesses
    ) == (
        104,
        104,
        104,
        104,
        104,
        104,
        104,
        104,
        104,
        104,
        104,
        104,
        104,
        104,
        90,
        90,
        90,
        97,
        98,
    )
    assert tuple(
        (
            imported_m4.batches[batch_id].sender_pe,
            imported_m4.batches[batch_id].receiver_pe,
        )
        for batch_id in certificate.path_batch_ids
    ) == (
        (104, 103),
        (103, 102),
        (102, 101),
        (101, 100),
        (100, 99),
        (99, 98),
        (98, 97),
        (97, 96),
        (96, 95),
        (95, 94),
        (94, 93),
        (93, 92),
        (92, 91),
        (91, 90),
        (90, 75),
        (75, 60),
        (60, 45),
        (45, 30),
        (30, 15),
        (15, 0),
    )
    assert fixed_batch_precedence_certificate_sha256(certificate) == (
        '8f6e2ef0eb80fb3730dcc76e16755d7f73e7b68ebaacf3d47cba516413410a95'
    )


def test_m4_precedence_claim_is_limited_to_the_exact_batch_grouping(
    imported_m4,
) -> None:
    certificate = build_fixed_batch_precedence_certificate(imported_m4)
    assert certificate.scope == 'fixed-batches-epoch-barrier-v1'
    assert certificate.schedule_sha256 == schedule_sha256(imported_m4)
    assert certificate.minimum_causal_epochs == 20
    assert (
        compute_lower_bounds(
            imported_m4.workload,
            trees=imported_m4.trees,
        ).fixed_tree_dilation_hops
        == 19
    )
