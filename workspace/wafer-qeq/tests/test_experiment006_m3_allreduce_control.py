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
import run_m3_allreduce_control as CONTROL  # noqa: E402


pytestmark = pytest.mark.skipif(
    not DATASET.is_dir(), reason="local converted CHO105 dataset absent"
)


@pytest.fixture(scope="module")
def prepared():
    return PREPROCESS.prepare_frame(DATASET, timestep=0)


def test_control_uses_exact_arm_input_and_output_oracles(prepared) -> None:
    pairs = EXACT.frame_zero_direction(prepared)
    packed = EXACT.expected_global_vector(pairs)
    assert np.all(np.isfinite(pairs))
    assert np.all(pairs != np.float32(0.0))
    record = CONTROL.host_record(prepared)
    assert record["local_pair_sha256"] == EXACT._sha256_f32(pairs)
    assert record["expected_global_vector_sha256"] == EXACT._sha256_f32(packed)
    assert record["local_pair_sha256"] == (
        "420143da4762f69c5cdf4677c843a850cf0b87f373c96f6dab843d6815a424d4"
    )
    assert record["expected_global_vector_sha256"] == (
        "a5c95e3397cda88a657dce1b2afce0abaa4a33b8c5d50b7aa9e626f7ba8b232a"
    )


def test_control_status_identifies_vendored_callback() -> None:
    status = CONTROL.expected_status()
    CONTROL.validate_status(status)
    assert np.all(status[:, :, 7] == CONTROL.COMPLETION_VENDORED_CALLBACK)
    status[0, 0, 7] = 0
    with pytest.raises(AssertionError, match="allreduce-control status"):
        CONTROL.validate_status(status)


def test_control_reuses_exact_bitwise_payload_validator(prepared) -> None:
    oracle = EXACT.expected_global_vector(EXACT.frame_zero_direction(prepared))
    replicated = np.broadcast_to(oracle, (7, 15, 210)).copy()
    EXACT.validate_global_vector(replicated, oracle)
    replicated.view(np.uint32)[2, 3, 17] ^= np.uint32(1)
    with pytest.raises(AssertionError, match=r"PE \(3,2\) slot 17"):
        EXACT.validate_global_vector(replicated, oracle)


def test_csl_control_is_exact_frozen_route_and_sparse_lane_initialization() -> None:
    layout = (EXPERIMENT / "layout_m3_allreduce_control.csl").read_text(
        encoding="utf-8"
    )
    pe = (EXPERIMENT / "pe_m3_allreduce_control.csl").read_text(encoding="utf-8")
    assert 'third_party/cerebras_allreduce/layout.csl' in layout
    assert 'third_party/cerebras_allreduce/pe.csl' in pe
    assert ".queues = [1]u16{2}" in pe
    assert ".dest_dsr_ids = [1]u16{1}" in pe
    assert "global_vector[rank] = local_pair[0]" in pe
    assert "global_vector[N + rank] = local_pair[1]" in pe
    assert "reduce_mod.allreduce(2 * N, &global_vector" in pe


def test_traffic_and_semantic_difference_are_explicit(prepared) -> None:
    record = CONTROL.host_record(prepared)
    assert record["exchange"]["link_traversals_per_lane"] == 1_154
    assert record["exchange"]["payload_word_hops"] == 242_340
    assert record["comparison_control"]["exact_allgather_payload_word_hops"] == 21_840
    assert record["comparison_control"]["speedup_inferred"] is False
    assert record["semantic_difference"]["store_only"] is False


def test_trace_suppression_and_output_are_fail_closed(
    prepared, tmp_path: Path, capsys
) -> None:
    assert CONTROL.runtime_options(keep_simfab_trace=False) == {
        "suppress_simfab_trace": True
    }
    assert CONTROL.runtime_options(keep_simfab_trace=True) == {
        "suppress_simfab_trace": False
    }
    assert CONTROL.host_record(prepared)["runtime"]["suppress_simfab_trace"] is True

    output = tmp_path / "result.json"
    CONTROL._emit({"status": "first"}, output)
    assert json.loads(output.read_text(encoding="utf-8")) == {"status": "first"}
    capsys.readouterr()
    with pytest.raises(FileExistsError):
        CONTROL._emit({"status": "replacement"}, output)


def test_command_wrapper_isolated_and_fail_closed() -> None:
    source = (EXPERIMENT / "commands_m3_allreduce_control.sh").read_text(
        encoding="utf-8"
    )
    assert 'RESULTS_DIR="${RESULTS_DIR:-results/m3-allreduce-control-run}"' in source
    assert 'if [[ -e "${results_candidate}" ]]' in source
    assert 'cd "${repo_root}"' in source
    assert '--runtime-dir "${results_path}"' in source
    assert '--output "${results_path}/result.json"' in source
    assert 'trace_args=(--keep-simfab-trace)' in source


def test_runner_resolves_artifact_before_runtime_chdir() -> None:
    source = (EXPERIMENT / "run_m3_allreduce_control.py").read_text(encoding="utf-8")
    resolve_at = source.index("compile_path = Path(args.name).resolve()")
    chdir_at = source.index("os.chdir(runtime_dir)")
    runtime_at = source.index("runner = SdkRuntime(str(compile_path)")
    assert resolve_at < chdir_at < runtime_at
    assert 'record["runtime"]["isolated_working_directory"]' in source


def test_compact_control_result_matches_frozen_sources_and_cycle_arithmetic() -> None:
    record = json.loads(
        (EXPERIMENT / "M3_ALLREDUCE_CONTROL_RESULT.json").read_text(
            encoding="utf-8"
        )
    )
    source_paths = {
        "layout_sha256": EXPERIMENT / "layout_m3_allreduce_control.csl",
        "pe_sha256": EXPERIMENT / "pe_m3_allreduce_control.csl",
        "runner_sha256": EXPERIMENT / "run_m3_allreduce_control.py",
        "commands_sha256": EXPERIMENT / "commands_m3_allreduce_control.sh",
        "vendored_allreduce_layout_sha256": (
            EXPERIMENT / "third_party/cerebras_allreduce/layout.csl"
        ),
        "vendored_allreduce_pe_sha256": (
            EXPERIMENT / "third_party/cerebras_allreduce/pe.csl"
        ),
    }
    for key, path in source_paths.items():
        assert hashlib.sha256(path.read_bytes()).hexdigest() == record["sources"][key]

    comparison = record["matched_exact_allgather_comparison"]
    exact_cycles = comparison["exact_allgather_timestamped_cycles"]
    control_cycles = comparison["allreduce_control_timestamped_cycles"]
    assert record["status"] == "passed"
    assert record["measurement"]["timestamped_simulator_cycles"] == control_cycles
    assert exact_cycles - control_cycles == comparison["exact_minus_control_cycles"]
    assert exact_cycles / control_cycles == pytest.approx(
        comparison["exact_over_control_cycle_ratio"]
    )
    assert comparison["speedup_for_exact_allgather"] is False
    assert record["replications"]["result_json_byte_identical"] is True
    assert record["replications"]["timestamped_cycles_identical"] is True
