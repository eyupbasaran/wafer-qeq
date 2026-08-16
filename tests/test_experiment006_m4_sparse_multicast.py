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

import m1_reference as M1  # noqa: E402
import m4_sparse_schedule as M4  # noqa: E402
import preprocess as PREPROCESS  # noqa: E402
import run_m3_allgather as M3  # noqa: E402


@pytest.fixture(scope="module")
def prepared():
    if not DATASET.is_dir():
        pytest.skip("local converted CHO105 dataset absent")
    return PREPROCESS.prepare_frame(DATASET, timestep=0)


@pytest.fixture(scope="module")
def schedule(prepared):
    return M4.build_sparse_schedule(prepared)


def test_horizontal_first_route_is_a_mesh_tree() -> None:
    tree = M4.horizontal_first_tree(
        source=4,
        terminals=(0, 2, 4, 8),
        width=3,
        height=3,
    )
    assert tree.x_min == 0
    assert tree.x_max == 2
    assert tree.horizontal_edges == ((4, 3), (4, 5))
    assert tree.vertical_edges == ((3, 0), (5, 2), (5, 8))
    assert tree.nodes == (0, 2, 3, 4, 5, 8)
    assert len(tree.horizontal_edges) + len(tree.vertical_edges) == len(tree.nodes) - 1


def test_exact_cho105_schedule_fingerprint_and_counts(schedule) -> None:
    assert M4.schedule_fingerprint(schedule) == (
        "8dab953f6ba2feb7e2dcbd2b999004932a98422ff0533021110641b6c2e510d3"
    )
    metrics = M4.schedule_metrics(schedule)
    assert metrics["directed_ell_dependencies"] == 4_148
    assert metrics["terminals_including_roots"] == 4_253
    assert metrics["horizontal_tree_edge_events"] == 1_466
    assert metrics["vertical_owner_edge_events"] == 4_822
    assert metrics["directed_tree_edge_events"] == 6_288
    assert metrics["tree_memberships"] == 6_393
    assert metrics["transit_only_memberships"] == 2_140
    assert metrics["maximum_owners_resident_on_one_pe"] == 98
    assert metrics["sparse_payload_word_hops"] == 12_576
    assert metrics["exact_allgather_payload_word_hops"] == 21_840
    assert metrics["payload_reduction_fraction"] == pytest.approx(
        0.4241758241758242
    )


def test_stage_fingerprints_and_vertical_batch_packing(schedule) -> None:
    metrics = M4.schedule_metrics(schedule)
    assert metrics["horizontal_events_by_stage"] == [
        195,
        180,
        167,
        154,
        140,
        126,
        112,
        98,
        84,
        70,
        56,
        42,
        28,
        14,
    ]
    assert metrics["vertical_owner_events_by_stage"] == [
        1750,
        1283,
        910,
        543,
        206,
        130,
    ]
    assert metrics["vertical_batches_by_stage"] == [176, 126, 100, 71, 49, 29]
    assert metrics["nonempty_vertical_batches"] == 551
    assert metrics["vertical_batch_size_median"] == 9.0
    assert metrics["vertical_batch_size_maximum"] == 15
    assert metrics["vertical_batch_size_distribution"] == {
        "1": 41,
        "2": 56,
        "3": 36,
        "4": 37,
        "5": 22,
        "6": 26,
        "7": 19,
        "8": 17,
        "9": 22,
        "10": 27,
        "11": 31,
        "12": 14,
        "13": 58,
        "14": 28,
        "15": 117,
    }
    assert metrics["proposed_packed_dsr_operations"] == 2_017
    assert metrics["exact_allgather_logical_paired_transfers"] == 2_100
    assert metrics["current_m3_physical_dsr_operations"] == 2_730
    assert "logical paired-transfer" in metrics["operation_accounting_note"]


def test_masks_are_low_15_bit_and_pair_across_every_link(schedule) -> None:
    low_mask = (1 << 15) - 1
    for masks in (
        schedule.send_south_masks,
        schedule.receive_from_north_masks,
        schedule.send_north_masks,
        schedule.receive_from_south_masks,
    ):
        assert all(
            int(value) & ~low_mask == 0
            for value in np.asarray(masks).reshape(-1)
        )
    for y in range(6):
        np.testing.assert_array_equal(
            schedule.send_south_masks[y],
            schedule.receive_from_north_masks[y + 1],
        )
    for y in range(1, 7):
        np.testing.assert_array_equal(
            schedule.send_north_masks[y],
            schedule.receive_from_south_masks[y - 1],
        )
    popcount = sum(
        int(value).bit_count()
        for masks in (schedule.send_south_masks, schedule.send_north_masks)
        for value in np.asarray(masks).reshape(-1)
    )
    assert popcount == 4_822


def test_every_tree_is_canonical_and_causal(schedule, prepared) -> None:
    M4.validate_sparse_schedule(schedule, prepared)
    assert np.all(schedule.required <= schedule.membership)
    assert int(np.count_nonzero(schedule.membership)) == (
        schedule.n_owners
        + sum(
            len(tree.horizontal_edges) + len(tree.vertical_edges)
            for tree in schedule.trees
        )
    )


def test_one_bit_mask_corruption_fails_closed(schedule, prepared) -> None:
    corrupted = np.array(schedule.send_south_masks, copy=True)
    corrupted[0, 0, 0] ^= np.uint32(1 << 15)
    bad_schedule = replace(schedule, send_south_masks=corrupted)
    with pytest.raises(ValueError, match="send_south_masks differs"):
        M4.validate_sparse_schedule(bad_schedule, prepared)


def test_sparse_storage_and_spmv_match_independent_ordered_f32_oracle(
    schedule,
    prepared,
) -> None:
    pairs = M3.frame_zero_direction(prepared)
    sparse_vector = M4.expected_sparse_vector(schedule, pairs)
    M4.validate_sparse_vector(sparse_vector, schedule, pairs)

    flat = sparse_vector.reshape(105, 210)
    for destination in range(105):
        for owner in range(105):
            if schedule.membership[destination, owner]:
                assert (
                    flat[destination, owner : owner + 1].view(np.uint32)[0]
                    == pairs[owner, 0:1].view(np.uint32)[0]
                )
                assert (
                    flat[destination, 105 + owner : 106 + owner].view(np.uint32)[0]
                    == pairs[owner, 1:2].view(np.uint32)[0]
                )
            else:
                assert flat[destination, owner : owner + 1].view(np.uint32)[0] == 0
                assert (
                    flat[destination, 105 + owner : 106 + owner].view(np.uint32)[0]
                    == 0
                )

    observed_ap = np.zeros((105, 2), dtype=np.float32)
    columns = prepared.columns.reshape(105, -1)
    values = prepared.values.reshape(105, -1)
    lengths = prepared.row_length.reshape(105)
    diag = prepared.diag.reshape(105)
    for destination in range(105):
        for rhs in range(2):
            total = np.float32(diag[destination] * pairs[destination, rhs])
            for slot in range(int(lengths[destination])):
                owner = int(columns[destination, slot])
                vector_slot = owner if rhs == 0 else 105 + owner
                product = np.float32(values[destination, slot] * flat[destination, vector_slot])
                total = np.float32(total + product)
            observed_ap[destination, rhs] = total

    independent_ap = M1.one_update_ordered_f32(prepared).ap
    np.testing.assert_array_equal(
        observed_ap.view(np.uint32),
        independent_ap.view(np.uint32),
    )


def test_sparse_vector_bit_flip_is_detected(schedule, prepared) -> None:
    pairs = M3.frame_zero_direction(prepared)
    observed = M4.expected_sparse_vector(schedule, pairs)
    bits = observed.view(np.uint32)
    bits[6, 14, 209] ^= np.uint32(1)
    with pytest.raises(AssertionError, match=r"PE \(14,6\) slot 209"):
        M4.validate_sparse_vector(observed, schedule, pairs)


def test_host_record_pins_arrays_and_declines_cycle_claim(schedule, prepared) -> None:
    record = M4.schedule_record(schedule, prepared)
    assert record["status"] == "host_schedule_validated"
    assert record["dataset"]["union_edge_count"] == 2_074
    assert record["route"]["schedule_fingerprint_sha256"] == (
        "8dab953f6ba2feb7e2dcbd2b999004932a98422ff0533021110641b6c2e510d3"
    )
    assert set(record["schedule_arrays"]) == {
        "horizontal_edge_events",
        "membership_owner_bitsets",
        "receive_from_north_masks",
        "receive_from_south_masks",
        "required_owner_bitsets",
        "send_north_masks",
        "send_south_masks",
        "terminal_pairs",
        "vertical_owner_edge_events",
        "x_max",
        "x_min",
    }
    for artifact in record["schedule_arrays"].values():
        assert len(artifact["sha256"]) == 64
    assert "No simulator or hardware speedup is inferred" in record["claim_boundary"]
