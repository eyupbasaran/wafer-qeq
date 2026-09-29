from __future__ import annotations

from dataclasses import replace
from pathlib import Path
import sys

import numpy as np
import pytest


REPO = Path(__file__).resolve().parents[1]
EXPERIMENT = REPO / "experiments" / "006_cho105_sparse_wse"
DATASET = REPO / "data" / "generated" / "lammps-reaxff-cho105-exact-v1"
if str(EXPERIMENT) not in sys.path:
    sys.path.insert(0, str(EXPERIMENT))

import m4_device_contract as CONTRACT  # noqa: E402
import m4_sparse_schedule as M4  # noqa: E402
import preprocess as PREPROCESS  # noqa: E402


pytestmark = pytest.mark.skipif(
    not DATASET.is_dir(), reason="local converted CHO105 dataset absent"
)


@pytest.fixture(scope="module")
def prepared():
    return PREPROCESS.prepare_frame(DATASET, timestep=0)


@pytest.fixture(scope="module")
def schedule(prepared):
    return M4.build_sparse_schedule(prepared)


@pytest.fixture(scope="module")
def inputs(prepared, schedule):
    return {
        arm: CONTRACT.build_device_inputs(prepared, schedule, arm)
        for arm in CONTRACT.ARMS
    }


def test_arm_tags_and_distributed_tensor_shapes(inputs) -> None:
    exact = inputs[CONTRACT.ARM_PACKED_EXACT]
    sparse = inputs[CONTRACT.ARM_PACKED_SPARSE]
    assert int(exact.schedule_tag[0, 0, 0]) == 0x50455831
    assert int(sparse.schedule_tag[0, 0, 0]) == 0x50535031
    assert exact.sparse_x_min_row.shape == (7, 15, 15)
    assert exact.sparse_send_south_masks.shape == (7, 15, 6)
    for name in ("diag", "row_length", "columns", "values", "local_pair"):
        np.testing.assert_array_equal(
            getattr(exact, name),
            getattr(sparse, name),
        )


def test_packed_exact_per_pe_audit_has_exact_global_totals(inputs) -> None:
    audit = CONTRACT.expected_path_audit(
        inputs[CONTRACT.ARM_PACKED_EXACT],
        CONTRACT.ARM_PACKED_EXACT,
    )
    assert int(np.sum(audit[:, :, 3])) == 1_470
    assert int(np.sum(audit[:, :, 4])) == 1_470
    assert int(np.sum(audit[:, :, 5])) == 630
    assert int(np.sum(audit[:, :, 6])) == 630
    assert int(np.sum(audit[:, :, 7])) == 9_450
    assert int(np.sum(audit[:, :, 8])) == 9_450
    assert int(np.sum(audit[:, :, 9])) == 21_840
    assert int(np.sum(audit[:, :, 10])) == 21_840
    assert int(np.sum(audit[:, :, 3] + audit[:, :, 5])) == 2_100
    assert np.all(audit[:, :, 11:15] == 0)
    assert np.all(audit[:, :, 15] == 1)


def test_packed_sparse_per_pe_audit_has_exact_global_totals(inputs) -> None:
    audit = CONTRACT.expected_path_audit(
        inputs[CONTRACT.ARM_PACKED_SPARSE],
        CONTRACT.ARM_PACKED_SPARSE,
    )
    assert int(np.sum(audit[:, :, 3])) == 1_466
    assert int(np.sum(audit[:, :, 4])) == 1_466
    assert int(np.sum(audit[:, :, 5])) == 551
    assert int(np.sum(audit[:, :, 6])) == 551
    assert int(np.sum(audit[:, :, 7])) == 4_822
    assert int(np.sum(audit[:, :, 8])) == 4_822
    assert int(np.sum(audit[:, :, 9])) == 12_576
    assert int(np.sum(audit[:, :, 10])) == 12_576
    assert int(np.sum(audit[:, :, 3] + audit[:, :, 5])) == 2_017
    assert np.all(audit[:, :, 11:15] == 0)
    assert np.all(audit[:, :, 15] == 1)


def test_status_oracles_are_fail_closed_and_arm_specific(prepared) -> None:
    exact_precheck = CONTRACT.expected_precheck_status(
        prepared, CONTRACT.ARM_PACKED_EXACT
    )
    sparse_precheck = CONTRACT.expected_precheck_status(
        prepared, CONTRACT.ARM_PACKED_SPARSE
    )
    assert np.all(exact_precheck[:, :, 0] == 1)
    assert np.all(exact_precheck[:, :, 2] == 0)
    assert np.all(sparse_precheck[:, :, 2] == 1)
    assert np.all(exact_precheck[:, :, 3] == CONTRACT.PHASE_PRECHECK_DONE)
    exact_status = CONTRACT.expected_status(
        prepared, CONTRACT.ARM_PACKED_EXACT
    )
    assert np.all(exact_status[:, :, 3] == CONTRACT.PHASE_DONE)
    assert np.all(exact_status[:, :, 7] == 0)


def test_sparse_and_exact_vector_contracts_have_expected_coverage(
    prepared,
    schedule,
) -> None:
    exact = CONTRACT.expected_exchange_vector(
        prepared, schedule, CONTRACT.ARM_PACKED_EXACT
    )
    sparse = CONTRACT.expected_exchange_vector(
        prepared, schedule, CONTRACT.ARM_PACKED_SPARSE
    )
    assert exact.shape == sparse.shape == (7, 15, 210)
    assert int(np.count_nonzero(schedule.membership)) * 2 == 12_786
    assert 105 * 210 - 12_786 == 9_264
    expected_zero = np.zeros_like(sparse).view(np.uint32)
    sparse_bits = sparse.view(np.uint32)
    flat_membership = schedule.membership.reshape(7, 15, 105)
    for owner in range(105):
        absent = ~flat_membership[:, :, owner]
        np.testing.assert_array_equal(
            sparse_bits[:, :, owner][absent],
            expected_zero[:, :, owner][absent],
        )
        np.testing.assert_array_equal(
            sparse_bits[:, :, 105 + owner][absent],
            expected_zero[:, :, 105 + owner][absent],
        )


def test_device_input_mask_corruption_is_rejected(inputs, prepared) -> None:
    source = inputs[CONTRACT.ARM_PACKED_SPARSE]
    corrupted = source.sparse_recv_from_north_masks.copy()
    corrupted[1, 0, 0] ^= np.uint32(1)
    with pytest.raises(AssertionError):
        CONTRACT.validate_device_inputs(
            replace(source, sparse_recv_from_north_masks=corrupted),
            prepared,
            CONTRACT.ARM_PACKED_SPARSE,
        )


def test_machine_contract_hashes_are_pinned(prepared, schedule) -> None:
    record = CONTRACT.device_contract_record(prepared, schedule)
    assert record["expected_ap_sha256"] == (
        "f37839228fe44dc2a8f11c92a84ee8c837b37e2f0d27c58e82d9b1a223e84b35"
    )
    exact = record["arms"][CONTRACT.ARM_PACKED_EXACT]
    sparse = record["arms"][CONTRACT.ARM_PACKED_SPARSE]
    assert exact["expected_path_audit_sha256"] == (
        "0070abd72e7b18b8eb5c1cea47b28fbef51be8dd82d92530b62c01cbc96c5afd"
    )
    assert sparse["expected_path_audit_sha256"] == (
        "b7551f8363ed5c22bc652856a539c1cce5ae6b841487bda93a251c829690aab2"
    )
    assert exact["global_audit_sums"]["payload_words"] == 21_840
    assert sparse["global_audit_sums"]["payload_words"] == 12_576
    assert "No CSL compilation" in record["claim_boundary"]
