from __future__ import annotations

import importlib.util
import json
from pathlib import Path

import numpy as np
import pytest


REPO = Path(__file__).resolve().parents[1]
EXPERIMENT = REPO / "experiments" / "006_cho105_sparse_wse"
DATASET = REPO / "data" / "generated" / "lammps-reaxff-cho105-exact-v1"


def _load_preprocess():
    spec = importlib.util.spec_from_file_location(
        "experiment006_preprocess", EXPERIMENT / "preprocess.py"
    )
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    # Dataclasses resolve the defining module through sys.modules.
    import sys

    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


PREPROCESS = _load_preprocess()


def test_colmajor_round_trip_matches_sdk_indexing() -> None:
    tensor = np.arange(2 * 3 * 4, dtype=np.float32).reshape(2, 3, 4)
    flattened = PREPROCESS.flatten_colmajor(tensor)
    for h in range(2):
        for w in range(3):
            for local in range(4):
                sdk_index = h + w * 2 + local * 2 * 3
                assert flattened[sdk_index] == tensor[h, w, local]
    restored = PREPROCESS.unflatten_colmajor(
        flattened, height=2, width=3, local_length=4, dtype=np.float32
    )
    np.testing.assert_array_equal(restored, tensor)


def test_float32_row_oracle_uses_explicit_accumulation_order() -> None:
    vector = np.asarray([1.0, 2.0, -3.0], dtype=np.float32)
    actual = PREPROCESS._f32_row_product(  # pylint: disable=protected-access
        np.float32(4.0),
        vector[0],
        [1, 2],
        [np.float32(0.5), np.float32(-0.25)],
        vector,
    )
    expected = np.float32(np.float32(4.0) + np.float32(0.5 * 2.0))
    expected = np.float32(expected + np.float32(-0.25 * -3.0))
    assert actual.dtype == np.float32
    assert actual == expected


def test_csl_source_contract_and_vendor_notice() -> None:
    layout = (EXPERIMENT / "layout.csl").read_text(encoding="utf-8")
    pe = (EXPERIMENT / "pe.csl").read_text(encoding="utf-8")
    notice = (
        EXPERIMENT / "third_party" / "cerebras_allreduce" / "NOTICE"
    ).read_text(encoding="utf-8")
    assert "width == 15 and height == 7" in layout
    assert "third_party/cerebras_allreduce/layout.csl" in layout
    assert "third_party/cerebras_allreduce/pe.csl" in pe
    assert "reduce_mod.allreduce(2 * N, &p_global" in pe
    assert "while (slot < local_length)" in pe
    assert "SDK example allreduce, version 2.10.0" in notice


def test_m0_result_record_is_machine_readable_and_scoped() -> None:
    record = json.loads((EXPERIMENT / "M0_RESULT.json").read_text(encoding="utf-8"))
    assert record["experiment"] == "006_cho105_sparse_wse_m0"
    assert record["target"] == "wse3-fabric-simulator"
    assert record["status"] == "passed"
    assert record["rectangle"] == [15, 7]
    assert record["n_atoms"] == 105
    assert record["max_spmv_abs_error"] == 0.0
    assert record["simulator_cycles"] == 9864
    assert len(record["source_frame_sha256"]) == 16


def test_m1_result_records_are_machine_readable_and_scoped() -> None:
    one_update = json.loads(
        (EXPERIMENT / "M1_ONE_UPDATE_RESULT.json").read_text(encoding="utf-8")
    )
    full = json.loads(
        (EXPERIMENT / "M1_FULL_RESULT.json").read_text(encoding="utf-8")
    )
    assert one_update["experiment"] == "006_cho105_sparse_wse_m1_one_update"
    assert one_update["stats"] == [1, 1, 1, 7, 7, 5, 0, 0]
    assert one_update["simulator_cycles"] == 46464
    assert len(one_update["diagnostics"]) == 12
    assert full["experiment"] == "006_cho105_sparse_wse_m1_full"
    assert full["target"] == "wse3-fabric-simulator"
    assert full["status"] == "passed"
    assert full["stats"] == [43, 41, 43, 0, 0, 0, 6, 7]
    assert full["simulator_cycles"] == 1185126
    assert full["gates"]["scaled_kkt_backward_error"] < 5.0e-6


@pytest.mark.skipif(not DATASET.is_dir(), reason="local converted CHO105 dataset absent")
def test_exact_manifest_backed_cho105_preprocessing() -> None:
    prepared = PREPROCESS.prepare_frame(DATASET, timestep=0)
    assert prepared.trajectory.dataset_id == PREPROCESS.DATASET_ID
    assert prepared.trajectory.payload_sha256 == (
        "1303dd841cb78e24ce14300e4df5a538e0df7814da482f3f78cc1ebfe507ef83"
    )
    assert prepared.evidence.payload_sha256 == (
        "9f11bf576310804b3456802f37249a2e504bcb299e47447d96686a48f0d6df74"
    )
    assert prepared.source_frame_hashes[0] == (
        "7a509f950878c3b703b19c4f951d8c6ba78ba8f881d6c32f2aa577041572f2a2"
    )
    assert prepared.frame_edge_count == 2067
    assert prepared.union_edge_count == 2074
    assert prepared.intersection_edge_count == 2061
    assert prepared.max_degree == 66
    assert prepared.diag.shape == (7, 15, 1)
    assert prepared.columns.shape == (7, 15, 66)
    assert prepared.values.dtype == np.float32

    raw_t = prepared.evidence.arrays["source_t_final_raw"][0].astype(np.float32)
    np.testing.assert_array_equal(prepared.p_local[:, :, 1], -raw_t.reshape(7, 15))
    np.testing.assert_array_equal(
        prepared.expected_rhs[:, :, 1], np.ones((7, 15), dtype=np.float32)
    )
    assert np.max(np.abs(prepared.expected_ap - prepared.expected_rhs)) <= 2.0e-6

    for rank in range(105):
        py, px = divmod(rank, 15)
        length = int(prepared.row_length[py, px, 0])
        active = prepared.columns[py, px, :length]
        assert np.array_equal(active, np.sort(active))
