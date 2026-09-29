from __future__ import annotations

import hashlib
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

import preprocess as PREPROCESS  # noqa: E402
import run_m3_allgather as EXACT  # noqa: E402
import run_m3_snake as SNAKE  # noqa: E402


pytestmark = pytest.mark.skipif(
    not DATASET.is_dir(), reason="local converted CHO105 dataset absent"
)


@pytest.fixture(scope="module")
def prepared():
    return PREPROCESS.prepare_frame(DATASET, timestep=0)


def test_snake_uses_exact_arm_input_output_and_bitwise_gate(prepared) -> None:
    pairs = EXACT.frame_zero_direction(prepared)
    oracle = EXACT.expected_global_vector(pairs)
    record = SNAKE.host_record(prepared)
    assert record["local_pair_sha256"] == (
        "420143da4762f69c5cdf4677c843a850cf0b87f373c96f6dab843d6815a424d4"
    )
    assert record["expected_global_vector_sha256"] == (
        "a5c95e3397cda88a657dce1b2afce0abaa4a33b8c5d50b7aa9e626f7ba8b232a"
    )

    replicated = np.broadcast_to(oracle, (7, 15, 210)).copy()
    EXACT.validate_global_vector(replicated, oracle)
    assert replicated.size == 22_050
    replicated.view(np.uint32)[6, 14, 209] ^= np.uint32(1)
    with pytest.raises(AssertionError, match=r"PE \(14,6\) slot 209"):
        EXACT.validate_global_vector(replicated, oracle)


def test_snake_positions_and_status_are_fail_closed() -> None:
    positions = SNAKE.snake_path_positions()
    np.testing.assert_array_equal(positions[0], np.arange(15, dtype=np.uint32))
    np.testing.assert_array_equal(positions[1], np.arange(29, 14, -1, dtype=np.uint32))
    np.testing.assert_array_equal(positions[6], np.arange(90, 105, dtype=np.uint32))
    np.testing.assert_array_equal(np.sort(positions, axis=None), np.arange(105))

    status = SNAKE.expected_status()
    SNAKE.validate_status(status)
    np.testing.assert_array_equal(status[:, :, 2], positions)
    np.testing.assert_array_equal(status[:, :, 3], 104 - positions)
    assert np.all(status[:, :, 2] + status[:, :, 3] == 104)
    status[1, 0, 2] ^= np.uint32(1)
    with pytest.raises(AssertionError, match="M3 snake completion status"):
        SNAKE.validate_status(status)


def test_source_counted_equal_traffic_does_not_infer_speedup(prepared) -> None:
    record = SNAKE.host_record(prepared)
    exchange = record["exchange"]
    comparison = record["comparison_control"]
    assert exchange["path_nodes"] == 105
    assert exchange["path_edges"] == 104
    assert exchange["maximum_dependent_stages"] == 104
    assert exchange["payload_word_hops"] == 21_840
    assert exchange["payload_word_hops_provenance"] == "source-counted: 2*N*(N-1)"
    assert comparison["two_d_allgather_payload_word_hops"] == 21_840
    assert comparison["equal_payload_word_hops"] is True
    assert comparison["speedup_inferred"] is False


def test_host_csl_abi_is_explicit_and_matches_the_passing_arm() -> None:
    assert SNAKE.DEVICE_SYMBOLS == (
        "local_pair",
        "global_vector",
        "status",
        "time_words",
        "time_ref",
    )
    assert SNAKE.ENTRY_POINTS == (
        "enable_timer",
        "sync",
        "reference_timestamps",
        "snake_allgather",
    )

    layout = (EXPERIMENT / "layout_m3_snake.csl").read_text(encoding="utf-8")
    for symbol in SNAKE.DEVICE_SYMBOLS:
        assert f'@export_name("{symbol}"' in layout
    for entry_point in SNAKE.ENTRY_POINTS:
        assert f'@export_name("{entry_point}", fn()void)' in layout

    pe = (EXPERIMENT / "pe_m3_snake.csl").read_text(encoding="utf-8")
    assert "status[1] = @as(u32, rank)" in pe
    assert "status[2] = @as(u32, path_pos)" in pe
    assert "status[3] = @as(u32, N - 1 - path_pos)" in pe
    assert "fn snake_allgather() void" in pe


def test_trace_suppression_and_output_are_fail_closed(
    prepared, tmp_path: Path, capsys
) -> None:
    assert SNAKE.runtime_options(keep_simfab_trace=False) == {
        "suppress_simfab_trace": True
    }
    assert SNAKE.runtime_options(keep_simfab_trace=True) == {
        "suppress_simfab_trace": False
    }
    assert SNAKE.host_record(prepared)["runtime"]["suppress_simfab_trace"] is True

    output = tmp_path / "result.json"
    SNAKE._emit({"status": "first"}, output)
    assert json.loads(output.read_text(encoding="utf-8")) == {"status": "first"}
    capsys.readouterr()
    with pytest.raises(FileExistsError):
        SNAKE._emit({"status": "replacement"}, output)


def test_command_wrapper_and_runtime_directory_are_isolated_and_fail_closed() -> None:
    wrapper = (EXPERIMENT / "commands_m3_snake.sh").read_text(encoding="utf-8")
    assert "cslc ./layout_m3_snake.csl" in wrapper
    assert 'RESULTS_DIR="${RESULTS_DIR:-results/m3-snake-run}"' in wrapper
    assert 'if [[ -e "${results_candidate}" ]]' in wrapper
    assert 'cd "${repo_root}"' in wrapper
    assert '--runtime-dir "${results_path}"' in wrapper
    assert '--output "${results_path}/result.json"' in wrapper
    assert 'trace_args=(--keep-simfab-trace)' in wrapper

    runner = (EXPERIMENT / "run_m3_snake.py").read_text(encoding="utf-8")
    resolve_at = runner.index("compile_path = Path(args.name).resolve()")
    chdir_at = runner.index("os.chdir(runtime_dir)")
    runtime_at = runner.index("runner = SdkRuntime(str(compile_path)")
    status_at = runner.index("validate_status(status)")
    payload_at = runner.index("raw_vector = _copy_d2h(")
    assert resolve_at < chdir_at < runtime_at
    assert status_at < payload_at
    assert 'record["runtime"]["isolated_working_directory"]' in runner


def test_compact_snake_result_preserves_provenance_and_comparisons() -> None:
    record = json.loads(
        (EXPERIMENT / "M3_SNAKE_RESULT.json").read_text(encoding="utf-8")
    )
    source_paths = {
        "layout_sha256": EXPERIMENT / "layout_m3_snake.csl",
        "pe_sha256": EXPERIMENT / "pe_m3_snake.csl",
        "runner_sha256": EXPERIMENT / "run_m3_snake.py",
        "commands_sha256": EXPERIMENT / "commands_m3_snake.sh",
        "abi_sha256": EXPERIMENT / "M3_SNAKE_ABI.md",
    }
    for key, path in source_paths.items():
        assert hashlib.sha256(path.read_bytes()).hexdigest() == record["sources"][key]

    cycles = record["measurement"]["timestamped_simulator_cycles"]
    two_d = record["matched_comparisons"]["two_d_allgather"]
    control = record["matched_comparisons"]["frozen_m1_allreduce_control"]
    assert record["status"] == "passed"
    assert record["traffic"]["source_counted_payload_word_hops"] == 21_840
    assert record["traffic"]["equal_to_2d_allgather"] is True
    assert cycles - two_d["timestamped_simulator_cycles"] == two_d[
        "snake_minus_two_d_cycles"
    ]
    assert cycles / two_d["timestamped_simulator_cycles"] == pytest.approx(
        two_d["snake_over_two_d_cycle_ratio"]
    )
    assert cycles - control["timestamped_simulator_cycles"] == control[
        "snake_minus_control_cycles"
    ]
    assert record["replications"]["result_json_byte_identical"] is True
    assert record["replications"]["timestamped_cycles_identical"] is True
