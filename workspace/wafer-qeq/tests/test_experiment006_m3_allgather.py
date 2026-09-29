from __future__ import annotations

import json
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
import preprocess as PREPROCESS  # noqa: E402
import run_m3_allgather as M3  # noqa: E402


pytestmark = pytest.mark.skipif(
    not DATASET.is_dir(), reason="local converted CHO105 dataset absent"
)


@pytest.fixture(scope="module")
def prepared():
    return PREPROCESS.prepare_frame(DATASET, timestep=0)


def test_frame_zero_direction_is_exact_m1_jacobi_p0(prepared) -> None:
    initial, rhs = M1.frame0_initial_and_rhs(prepared)
    np.testing.assert_array_equal(initial, np.zeros((105, 2), dtype=np.float32))
    diag = prepared.diag.reshape(105).astype(np.float32)
    expected = np.empty((105, 2), dtype=np.float32)
    for owner in range(105):
        inverse = np.float32(np.float32(1.0) / diag[owner])
        for column in range(2):
            expected[owner, column] = np.float32(inverse * rhs[owner, column])
    observed = M3.frame_zero_direction(prepared)
    np.testing.assert_array_equal(observed.view(np.uint32), expected.view(np.uint32))
    assert M3._sha256_f32(observed) == (  # pylint: disable=protected-access
        "420143da4762f69c5cdf4677c843a850cf0b87f373c96f6dab843d6815a424d4"
    )


def test_global_vector_uses_frozen_m1_two_vector_packing(prepared) -> None:
    pairs = M3.frame_zero_direction(prepared)
    packed = M3.expected_global_vector(pairs)
    np.testing.assert_array_equal(packed[:105].view(np.uint32), pairs[:, 0].view(np.uint32))
    np.testing.assert_array_equal(packed[105:].view(np.uint32), pairs[:, 1].view(np.uint32))
    assert M3._sha256_f32(packed) == (  # pylint: disable=protected-access
        "a5c95e3397cda88a657dce1b2afce0abaa4a33b8c5d50b7aa9e626f7ba8b232a"
    )


def test_every_pe_slot_is_checked_as_raw_bits(prepared) -> None:
    oracle = M3.expected_global_vector(M3.frame_zero_direction(prepared))
    replicated = np.broadcast_to(oracle, (7, 15, 210)).copy()
    M3.validate_global_vector(replicated, oracle)

    bits = replicated.view(np.uint32)
    bits[6, 14, 209] ^= np.uint32(1)
    with pytest.raises(AssertionError, match=r"PE \(14,6\) slot 209"):
        M3.validate_global_vector(replicated, oracle)


def test_status_is_fail_closed_before_payload_acceptance() -> None:
    status = M3.expected_status()
    M3.validate_status(status)
    status[3, 4, 0] = 0
    with pytest.raises(AssertionError, match="invalid M3 completion status"):
        M3.validate_status(status)


def test_gate_source_is_store_only_and_traffic_counts_are_correct() -> None:
    pe_source = (EXPERIMENT / "pe_m3_allgather.csl").read_text(encoding="utf-8")
    layout_source = (EXPERIMENT / "layout_m3_allgather.csl").read_text(
        encoding="utf-8"
    )
    assert "@mov32" in pe_source
    for arithmetic_instruction in ("@fadds", "@fmuls", "@fmacs"):
        assert arithmetic_instruction not in pe_source
    for task_id in (14, 15, 16):
        assert f"@get_local_task_id({task_id})" in layout_source
    for memcpy_reserved_task_id in (21, 22, 23):
        assert f"@get_local_task_id({memcpy_reserved_task_id})" not in layout_source
    assert M3.EXACT_PAYLOAD_WORD_HOPS == 21_840
    assert M3.M1_ALLREDUCE_LINKS_PER_LANE == 1_154
    assert M3.M1_VECTOR_WORD_HOPS == 242_340


def test_host_record_refuses_to_turn_traffic_into_speedup(prepared) -> None:
    record = M3.host_record(prepared)
    assert record["exchange"]["horizontal_stages"] == 14
    assert record["exchange"]["vertical_stages"] == 6
    assert record["exchange"]["completion_allreduce_lanes"] == 0
    assert record["comparison_control"]["speedup_inferred"] is False
    assert record["runtime"]["suppress_simfab_trace"] is True


def test_simfab_trace_is_suppressed_unless_explicitly_requested() -> None:
    assert M3.runtime_options(keep_simfab_trace=False) == {
        "suppress_simfab_trace": True
    }
    assert M3.runtime_options(keep_simfab_trace=True) == {
        "suppress_simfab_trace": False
    }


def test_result_output_refuses_overwrite(tmp_path: Path, capsys) -> None:
    output = tmp_path / "result.json"
    M3._emit({"status": "first"}, output)  # pylint: disable=protected-access
    assert json.loads(output.read_text(encoding="utf-8")) == {"status": "first"}
    capsys.readouterr()
    with pytest.raises(FileExistsError):
        M3._emit({"status": "replacement"}, output)  # pylint: disable=protected-access
    assert json.loads(output.read_text(encoding="utf-8")) == {"status": "first"}


def test_command_wrapper_isolated_and_fail_closed() -> None:
    source = (EXPERIMENT / "commands_m3_allgather.sh").read_text(encoding="utf-8")
    assert 'RESULTS_DIR="${RESULTS_DIR:-results/m3-allgather-run}"' in source
    assert 'if [[ -e "${results_candidate}" ]]' in source
    assert 'cd "${repo_root}"' in source
    assert '--runtime-dir "${results_path}"' in source
    assert '--output "${results_path}/result.json"' in source
    assert 'trace_args=(--keep-simfab-trace)' in source


def test_compact_simulator_record_preserves_claim_boundary() -> None:
    record = json.loads(
        (EXPERIMENT / "M3_ALLGATHER_RESULT.json").read_text(encoding="utf-8")
    )
    assert record["status"] == "passed"
    assert record["measurement"]["timestamped_simulator_cycles"] == 6_888
    assert record["validation"]["verified_f32_slots"] == 22_050
    assert record["traffic_control"]["exact_allgather_payload_word_hops"] == 21_840
    assert record["traffic_control"]["m1_two_rhs_vector_payload_word_hops"] == 242_340
    assert record["traffic_control"]["cycle_speedup_inferred"] is False
    assert record["replications"]["result_json_byte_identical"] is True
    assert record["replications"]["raw_total_simulator_cycles"] == [141_806, 141_806]
    control = record["matched_allreduce_control"]
    assert control["timestamped_simulator_cycles"] == 5_894
    assert (
        record["measurement"]["timestamped_simulator_cycles"]
        - control["timestamped_simulator_cycles"]
        == control["exact_minus_control_cycles"]
    )
    assert control["exact_speedup_observed"] is False
    assert "not yet integrated into PCG" in record["claim_boundary"]
