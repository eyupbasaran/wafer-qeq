from __future__ import annotations

from dataclasses import replace
import json
from pathlib import Path
import sys
from types import SimpleNamespace

import numpy as np
import pytest


REPO = Path(__file__).resolve().parents[1]
EXPERIMENT = REPO / "experiments" / "006_cho105_sparse_wse"
DATASET = REPO / "data" / "generated" / "lammps-reaxff-cho105-exact-v1"
if str(EXPERIMENT) not in sys.path:
    sys.path.insert(0, str(EXPERIMENT))

import m1_reference as M1  # noqa: E402
import preprocess as PREPROCESS  # noqa: E402
import run_m3_allgather as EXACT  # noqa: E402
import run_m3_pcg_one_update as GATE_B  # noqa: E402


pytestmark = pytest.mark.skipif(
    not DATASET.is_dir(), reason="local converted CHO105 dataset absent"
)


@pytest.fixture(scope="module")
def prepared():
    return PREPROCESS.prepare_frame(DATASET, timestep=0)


def test_host_record_freezes_every_gate_b_oracle(prepared) -> None:
    record = GATE_B.host_record(prepared)
    assert record["status"] == "oracle-ready"
    assert record["oracle_hashes"] == {
        "ap_sha256": "f37839228fe44dc2a8f11c92a84ee8c837b37e2f0d27c58e82d9b1a223e84b35",
        "diagnostics_sha256": "1b6dae61158347d438ffa5aa539267633fb0371826cf81accf869126e2e1e476",
        "gathered_p_sha256": "a5c95e3397cda88a657dce1b2afce0abaa4a33b8c5d50b7aa9e626f7ba8b232a",
        "metrics_sha256": "73d91e4fe042b285a54d30482c6873fbfd7ea135d5a63d902da90c6ba9f415b6",
        "p_next_sha256": "8a3fcb6911ff3bd93119cee7a7c7db8188ef6645ac0f51cff65bdc48b3800c7b",
        "q_sha256": "de1da8f3791deb5ea5a11c9a67179b1e240aa14979524a3cc28add0e3612c0fe",
        "r_sha256": "fbea3e103ea58f15e219d9f8e5dee73e9780c80fcd2d8522aabaaa10638fa788",
        "stats_sha256": "d6145275a349b9e56664994cb1dc26a42a70d69708f800fb532cab3816391998",
        "status_sha256": "cd2ced640a75933edd012c4f5b9d12fba2399293e9adb39188cea89b5fae69ba",
        "x_sha256": "f3e7c5d16b870fe6b36aeb4fee83573a5fa1c3d900b473d59dc1c36358511010",
        "z_sha256": "28ba5c4c799079db2514ca4d12a7aecb33cf43f7c7911f44a16bee3184887929",
    }
    contract = record["validation_contract"]
    assert contract["gathered_p_host_gate"] == (
        "uint32-bitwise equality over 105*210 slots per arm"
    )
    assert contract["speedup_inferred"] is False
    assert record["frozen_m1_device"]["recorded_cycles"] == 46_464
    assert record["frozen_m1_device"]["role"].startswith("external historical")
    source_hashes = GATE_B._source_hashes()
    assert source_hashes["m1_one_update_result_sha256"] == (
        "eed6833603bc5c701c0c7f41cc67f4dfc029a0fb995d0c4bc85e4f92a31fb820"
    )


def test_status_stats_and_metrics_fail_closed(prepared) -> None:
    status = GATE_B.expected_status(prepared)
    GATE_B.validate_status(prepared, status)
    status[6, 14, 3] = 0
    with pytest.raises(AssertionError, match="one-update status bitwise mismatch"):
        GATE_B.validate_status(prepared, status)

    stats = np.broadcast_to(GATE_B.EXPECTED_STATS, (7, 15, 8)).copy()
    np.testing.assert_array_equal(GATE_B.validate_stats(stats), GATE_B.EXPECTED_STATS)
    stats[0, 0, 4] = 6
    with pytest.raises(AssertionError, match="one-update stats"):
        GATE_B.validate_stats(stats)

    oracle = M1.one_update_ordered_f32(prepared)
    metrics = np.broadcast_to(
        GATE_B.expected_metrics(prepared, oracle), (7, 15, 16)
    ).copy()
    np.testing.assert_array_equal(
        GATE_B.validate_metrics(prepared, metrics), metrics[0, 0]
    )
    metrics[2, 3, 15] = np.float32(1.0)
    with pytest.raises(AssertionError, match="one-update metrics"):
        GATE_B.validate_metrics(prepared, metrics)


def _u48_words(values: np.ndarray) -> np.ndarray:
    source = np.asarray(values, dtype=np.int64)
    return np.column_stack(
        (
            source & 0xFFFF,
            (source >> 16) & 0xFFFF,
            (source >> 32) & 0xFFFF,
        )
    ).astype(np.uint16)


def _synthetic_capture(prepared, *, cycles: int, gather_cycles: int):
    oracle = M1.one_update_ordered_f32(prepared)
    frozen = GATE_B.load_frozen_m1_record()
    diagnostics = np.asarray(frozen["diagnostics"], dtype=np.float32)
    metrics = GATE_B.expected_metrics(prepared, oracle)
    metrics[1:3] = diagnostics[6:8]
    gathered = EXACT.expected_global_vector(EXACT.frame_zero_direction(prepared))
    rank = np.arange(105, dtype=np.int64)
    correction = (15 + 7 - 2) - (rank % 15 + rank // 15)
    reference = np.full(105, 1_000_000, dtype=np.int64)
    time_ref = _u48_words(reference + correction)
    time_words = np.column_stack(
        (
            _u48_words(reference + 10),
            _u48_words(reference + 10 + cycles),
        )
    )
    gather_time_words = np.column_stack(
        (
            _u48_words(reference + 100),
            _u48_words(reference + 100 + gather_cycles),
        )
    )
    shared = {
        "x": oracle.x.copy(),
        "residual": oracle.residual.copy(),
        "p_next": oracle.p_next.copy(),
        "ap": oracle.ap.copy(),
        "q": np.zeros(105, dtype=np.float32),
        "z": GATE_B.expected_z(prepared, oracle.residual),
        "gathered_p": np.broadcast_to(gathered, (105, 210)).copy(),
        "diagnostics": np.broadcast_to(diagnostics, (105, 12)).copy(),
        "metrics": np.broadcast_to(metrics, (105, 16)).copy(),
        "stats": np.broadcast_to(GATE_B.EXPECTED_STATS, (105, 8)).copy(),
        "status_words": GATE_B.expected_status(prepared).reshape(105, 4),
        "cycles": cycles,
        "gather_cycles": gather_cycles,
        "time_words": time_words,
        "gather_time_words": gather_time_words,
        "time_ref": time_ref,
    }
    return GATE_B.DeviceCapture(**shared)


def _synthetic_captures(prepared):
    first = _synthetic_capture(prepared, cycles=46_464, gather_cycles=5_894)
    return first, replace(first)


def test_dual_path_comparison_is_bitwise_and_covers_all_slots(prepared) -> None:
    control, exact = _synthetic_captures(prepared)
    validation = GATE_B.validate_control_and_exact(control, exact, prepared)
    assert validation["control_exact_bitwise_equal"] is True
    assert validation["first_mismatch"] is None
    assert validation["verified_gathered_p_f32_slots_per_arm"] == 22_050
    assert validation["audited_f32_slots_per_arm"] == 26_145
    assert validation["audited_u32_slots_per_arm"] == 1_260
    assert validation["historical_record_diagnostics_stats_phase_bitwise"] is True
    assert set(validation["compared_arrays"]) == {
        "gathered_p",
        "x",
        "r",
        "z",
        "p_next",
        "Ap",
        "q",
        "diagnostics",
        "metrics",
        "stats",
        "status",
    }
    for name, manifest in validation["exact_arrays"].items():
        assert manifest == validation["control_arrays"][name]
        assert set(manifest) == {"dtype", "shape", "sha256"}
    assert validation["exact_arrays"]["gathered_p"]["shape"] == [105, 210]
    assert validation["exact_arrays"]["diagnostics"]["shape"] == [105, 12]
    assert validation["exact_arrays"]["metrics"]["shape"] == [105, 16]
    assert validation["exact_arrays"]["stats"]["shape"] == [105, 8]
    assert validation["exact_arrays"]["status"]["shape"] == [105, 4]
    assert validation["exact_arrays"] == validation["control_arrays"]
    assert validation["control_arrays"]["q"]["shape"] == [105]

    bad_x = exact.x.copy()
    bad_x.view(np.uint32)[104, 1] ^= np.uint32(1)
    bad_exact = replace(exact, x=bad_x)
    with pytest.raises(AssertionError, match="control versus exact x bitwise"):
        GATE_B.validate_control_and_exact(control, bad_exact, prepared)


def test_z_is_independently_bitwise_reconstructed(prepared) -> None:
    control, exact = _synthetic_captures(prepared)
    bad_z = exact.z.copy()
    bad_z.view(np.uint32)[13, 0] ^= np.uint32(1)
    bad_control = replace(control, z=bad_z.copy())
    bad_exact = replace(exact, z=bad_z.copy())
    with pytest.raises(AssertionError, match="control z versus reconstructed z"):
        GATE_B.validate_control_and_exact(bad_control, bad_exact, prepared)


def test_timestamp_containment_is_per_pe_and_fail_closed(prepared) -> None:
    capture = _synthetic_capture(prepared, cycles=46_464, gather_cycles=5_894)
    evidence = GATE_B.validate_timestamps(capture)
    assert evidence["per_pe_containment"] is True
    assert evidence["total_envelope_cycles"] == 46_464
    assert evidence["gather_envelope_cycles"] == 5_894
    assert evidence["arrays"]["time_words"]["shape"] == [105, 6]

    bad_words = capture.gather_time_words.copy()
    bad_words[71, :3] = _u48_words(np.asarray([2_000_000], dtype=np.int64))[0]
    bad = replace(capture, gather_time_words=bad_words)
    with pytest.raises(AssertionError, match="timestamp containment failed at rank 71"):
        GATE_B.validate_timestamps(bad)


def test_capture_roundtrip_is_lossless_and_exclusive(prepared, tmp_path: Path) -> None:
    capture = _synthetic_capture(prepared, cycles=46_464, gather_cycles=5_894)
    path = tmp_path / "capture.npz"
    metadata = {"schema": GATE_B.CAPTURE_SCHEMA, "arm": "control"}
    digest = GATE_B.save_capture(path, capture, metadata)
    assert len(digest) == 64
    loaded, loaded_metadata = GATE_B.load_capture(path)
    assert loaded_metadata == metadata
    for name, array in GATE_B._capture_arrays(capture).items():
        np.testing.assert_array_equal(
            GATE_B._capture_arrays(loaded)[name].view(np.uint8), array.view(np.uint8)
        )
    np.testing.assert_array_equal(loaded.time_words, capture.time_words)
    np.testing.assert_array_equal(loaded.gather_time_words, capture.gather_time_words)
    np.testing.assert_array_equal(loaded.time_ref, capture.time_ref)

    bad_status = loaded.status_words.copy()
    bad_status[17, 0] = 0
    with pytest.raises(AssertionError, match="one-update status bitwise mismatch"):
        GATE_B.validate_single_capture(
            "loaded", replace(loaded, status_words=bad_status), prepared
        )
    bad_metrics = loaded.metrics.copy()
    bad_metrics[:, 15] = np.float32(1.0)
    with pytest.raises(AssertionError, match="reserved metrics bitwise mismatch"):
        GATE_B.validate_single_capture(
            "loaded", replace(loaded, metrics=bad_metrics), prepared
        )
    with pytest.raises(FileExistsError):
        GATE_B.save_capture(path, capture, metadata)


def test_four_invocation_aggregate_enforces_replication(
    prepared, tmp_path: Path
) -> None:
    compile_path = tmp_path / "compiled"
    compile_path.mkdir()
    params = {
        "width": 15,
        "height": 7,
        "N": 105,
        "MAX_DEGREE": 66,
        "REDUCE_COLOR_ID": 8,
        "REPLACE_INTERVAL": 8,
    }
    (compile_path / "out.json").write_text(
        json.dumps({"params": params}), encoding="utf-8"
    )
    sdk_path = tmp_path / "sdk.sif"
    sdk_path.write_bytes(b"test-sdk-artifact")
    sdk_hash = GATE_B._sha256_file(sdk_path)

    control = _synthetic_capture(prepared, cycles=46_464, gather_cycles=5_894)
    exact = _synthetic_capture(prepared, cycles=48_000, gather_cycles=6_888)
    captures = {
        "a_control": control,
        "a_exact": exact,
        "b_control": replace(control),
        "b_exact": replace(exact),
    }
    common = {
        "schema": GATE_B.CAPTURE_SCHEMA,
        "dataset_id": GATE_B.DATASET_ID,
        "source_timestep": 0,
        "compile_out_json_sha256": GATE_B._sha256_file(compile_path / "out.json"),
        "compiled_tree_sha256": GATE_B._compiled_tree_sha256(compile_path),
        "compile_parameters": GATE_B._compile_parameters(compile_path),
        "source_hashes": GATE_B._source_hashes(),
        "input_hashes": GATE_B._input_hashes(prepared),
        "build_artifacts": {
            "compile.log_sha256": "1" * 64,
            "sdk-artifact.sha256_sha256": "2" * 64,
        },
        "suppress_simfab_trace": True,
        "sdk_artifact_sha256": sdk_hash,
        "sdk_artifact_path_label": str(sdk_path.resolve()),
    }
    paths: dict[str, Path] = {}
    for index, (name, capture) in enumerate(captures.items()):
        arm = name.split("_", maxsplit=1)[1]
        metadata = dict(common)
        metadata["arm"] = arm
        pair, arm = name.split("_", maxsplit=1)
        metadata["invocation_id"] = f"pair-{pair}-{arm}"
        # Singularity may reuse one container-local PID across separate
        # cs_python invocations; PID is diagnostic, not identity evidence.
        metadata["container_process_id"] = 42
        metadata["runtime_artifacts"] = {
            "simconfig.json_sha256": "3" * 64,
            "sim_stats.json_sha256": f"{index + 4:x}" * 64,
            "sim.log_sha256": f"{index + 8:x}" * 64,
        }
        path = tmp_path / f"{name}.npz"
        GATE_B.save_capture(path, capture, metadata)
        paths[name] = path

    record = GATE_B.aggregate_captures(
        paths,
        prepared,
        compile_path,
        sdk_artifact_path_label=str(sdk_path.resolve()),
        sdk_artifact_sha256=sdk_hash,
    )
    assert record["status"] == "passed"
    assert record["replications"]["pair_count"] == 2
    assert record["replications"]["separate_cs_python_arm_invocations"] == 4
    assert len(set(record["replications"]["invocation_ids"].values())) == 4
    assert record["replications"]["container_process_ids_required_unique"] is False
    assert set(
        record["replications"]["container_process_ids_diagnostic"].values()
    ) == {42}
    assert record["replications"]["control"]["one_update_cycles_identical"] is True
    assert record["replications"]["exact"]["gather_cycles_identical"] is True
    assert record["measurement"]["physical_wse3_speedup_inferred"] is False
    assert record["provenance"]["simconfig_identical_across_invocations"] is True

    with pytest.raises(AssertionError, match="exact gather cycles differ"):
        GATE_B._replication_gate("exact", exact, replace(exact, gather_cycles=6_889))


def test_sdk_provenance_crosses_the_container_as_validated_cli_values() -> None:
    digest = "a" * 64
    args = SimpleNamespace(
        sdk_artifact_path_label="/host/sdk/frozen.sif",
        sdk_artifact_sha256=digest,
    )
    assert GATE_B._sdk_cli_provenance(args) == (
        "/host/sdk/frozen.sif",
        digest,
    )
    with pytest.raises(AssertionError, match="path-label is required"):
        GATE_B._sdk_cli_provenance(
            SimpleNamespace(
                sdk_artifact_path_label="",
                sdk_artifact_sha256=digest,
            )
        )
    with pytest.raises(AssertionError, match="lowercase 64-hex"):
        GATE_B._sdk_cli_provenance(
            SimpleNamespace(
                sdk_artifact_path_label="/host/sdk/frozen.sif",
                sdk_artifact_sha256="not-a-digest",
            )
        )


def test_csl_exports_exact_host_abi() -> None:
    layout = (EXPERIMENT / "layout_m3_pcg_one_update.csl").read_text(
        encoding="utf-8"
    )
    for symbol in GATE_B.BASE_SYMBOLS + GATE_B.GATE_B_SYMBOLS:
        assert f'@export_name("{symbol}"' in layout
    for entry_point in GATE_B.COMMON_ENTRY_POINTS + tuple(
        GATE_B.ARM_ENTRY_POINTS.values()
    ):
        assert f'@export_name("{entry_point}"' in layout

    pe = (EXPERIMENT / "pe_m3_pcg_one_update.csl").read_text(encoding="utf-8")
    assert '@export_symbol(z_local_ptr, "z_local")' in pe
    assert '@export_symbol(gathered_p_ptr, "gathered_p")' in pe
    assert '@export_symbol(gather_time_words_ptr, "gather_time_words")' in pe
    assert "var gathered_p_ptr: [*]f32 = &global_vector" in pe
    assert "fn one_update_control() void" in pe
    assert "fn one_update_exact() void" in pe


def test_wrapper_uses_one_binary_and_isolated_arm_subdirectories() -> None:
    source = (EXPERIMENT / "commands_m3_pcg_one_update.sh").read_text(
        encoding="utf-8"
    )
    assert 'if [[ -e "${results_candidate}" ]]' in source
    for pair in ("a", "b"):
        for arm in ("control", "exact"):
            assert f'mkdir -- "${{results_candidate}}/pair-{pair}/{arm}"' in source
            assert f'run_arm "{pair}" "{arm}"' in source
    assert "--baseline-name" not in source
    assert '--runtime-dir "${results_path}/pair-${pair}/${arm}"' in source
    assert '--capture "${results_path}/captures/pair-${pair}-${arm}.npz"' in source
    assert '--invocation-id "pair-${pair}-${arm}"' in source
    assert '--sdk-artifact-path-label "${SDK_ARTIFACT_PATH}"' in source
    assert '--sdk-artifact-sha256 "${SDK_ARTIFACT_SHA256}"' in source
    assert "--aggregate" in source
    assert '--output "${results_path}/result.json"' in source
    assert 'trace_args=(--keep-simfab-trace)' in source
    assert 'tee "${results_path}/logs/compile.log"' in source
    assert 'sha256sum -- "${SDK_ARTIFACT_PATH}"' in source


def test_trace_output_and_runtime_order_are_fail_closed(tmp_path: Path, capsys) -> None:
    assert GATE_B.runtime_options(keep_simfab_trace=False) == {
        "suppress_simfab_trace": True
    }
    assert GATE_B.runtime_options(keep_simfab_trace=True) == {
        "suppress_simfab_trace": False
    }
    output = tmp_path / "result.json"
    GATE_B._emit({"status": "first"}, output)
    assert json.loads(output.read_text(encoding="utf-8")) == {"status": "first"}
    capsys.readouterr()
    with pytest.raises(FileExistsError):
        GATE_B._emit({"status": "replacement"}, output)

    source = (EXPERIMENT / "run_m3_pcg_one_update.py").read_text(encoding="utf-8")
    child = source[source.index("def run_arm_child(") : source.index("def _replication_gate(")]
    resolve_at = child.index("compile_path = Path(args.name).resolve()")
    launch_at = child.index("capture = _run_binary(")
    status_at = source.index("validate_status(prepared, status)")
    data_at = source.index("raw_x = _copy_d2h(")
    assert resolve_at < launch_at
    assert status_at < data_at
    assert "if any(runtime_dir.iterdir())" in source
    assert "allow_pickle=False" in source
    assert '"status": "capture-ready"' in source
    assert 'with output.open("x"' in source
