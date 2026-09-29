from __future__ import annotations

import hashlib
import io
import json
import os
from pathlib import Path
import sys
import types

import numpy as np
import pytest


REPO = Path(__file__).resolve().parents[1]
EXPERIMENT = REPO / "experiments" / "006_cho105_sparse_wse"
CORRECTION_DIR = REPO / "post_run_corrections" / "m3_geometry_batching_campaign_v4"
DATASET = REPO / "data" / "generated" / "lammps-reaxff-cho105-exact-v1"
CHO105_ARTIFACT_REASON = (
    "external content-addressed CHO105 artifact is not installed"
)
# Skip only genuine absence. A file or broken symlink at the artifact path is
# malformed installed state and must reach the fail-closed validation path.
CHO105_ARTIFACT_ABSENT = not DATASET.exists() and not DATASET.is_symlink()
if str(EXPERIMENT) not in sys.path:
    sys.path.insert(0, str(EXPERIMENT))
if str(CORRECTION_DIR) not in sys.path:
    sys.path.insert(0, str(CORRECTION_DIR))

import correct_campaign as CORRECTION  # noqa: E402
import m3_geometry_batching_model as MODEL  # noqa: E402
import m3_geometry_campaign as CAMPAIGN  # noqa: E402
import m3_geometry_compile_audit as COMPILE_AUDIT  # noqa: E402
import run_m3_geometry_batching as RUNNER  # noqa: E402


ABI = EXPERIMENT / "M3_GEOMETRY_BATCHING_ABI.md"
AMENDMENT = EXPERIMENT / "M3_GEOMETRY_BATCHING_PREREGISTRATION_AMENDMENT_1.md"
AMENDMENT_2 = EXPERIMENT / "M3_GEOMETRY_BATCHING_PREREGISTRATION_AMENDMENT_2.md"
AMENDMENT_3 = EXPERIMENT / "M3_GEOMETRY_BATCHING_PREREGISTRATION_AMENDMENT_3.md"
HOST_QUALIFICATION = EXPERIMENT / "M3_GEOMETRY_BATCHING_HOST_QUALIFICATION.json"
LAYOUT = EXPERIMENT / "layout_m3_geometry_batching.csl"
PE = EXPERIMENT / "pe_m3_dual_rhs_batching.csl"
SCHEDULE = EXPERIMENT / "m3_geometry_batching_schedule.json"


def _sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def test_frozen_gate_e_a_preregistration_artifacts() -> None:
    assert _sha256(ABI) == (
        "cadd91275be55e97081eb487bb6c7e1d951218591ecaae8e37acad3a125e09cc"
    )
    assert _sha256(AMENDMENT) == (
        "a19571cc1e5970b58c6ad8c76d3593bf46dc87b6a3017fba93ade0e744947ea4"
    )
    assert _sha256(AMENDMENT_2) == (
        "407d0e1acf35da5e16c1920c9aab77c4f9b775c91d28d9b11173322d8a552ef6"
    )
    assert _sha256(AMENDMENT_3) == (
        "a3f9aae42f9165704773eaee0f4436e8188f65ee8d0f425a0750426b72761f2b"
    )
    assert _sha256(HOST_QUALIFICATION) == (
        "7b8abe3ec7538a1f2c9e02a76f06e93155d6cb87370f534dc2bb937685148207"
    )
    assert _sha256(EXPERIMENT / "m3_geometry_batching_model.py") == (
        "22b100f20f973b72f5d5001b040becc65c7926fd49ec0c25b56109be8a7a0611"
    )
    assert _sha256(SCHEDULE) == (
        "fbf2eccd519fbe9ce7b780db5607dcd11bf23dda76f6aa54c3af7c8f06433369"
    )
    assert _sha256(PE) == (
        "9b4340bcfec1b0a8721bdc814ca5153dc9528533d914c2e54e4579eef205a8d8"
    )


@pytest.mark.artifact_required
@pytest.mark.skipif(CHO105_ARTIFACT_ABSENT, reason=CHO105_ARTIFACT_REASON)
def test_host_qualification_regenerates_frozen_scientific_semantics() -> None:
    frozen = json.loads(HOST_QUALIFICATION.read_text(encoding="utf-8"))
    regenerated = MODEL.build_record(DATASET)
    # Ordered-f32 solver outputs, hashes, stats, settings, and structure are
    # byte-frozen.  Dense-f64 chemistry diagnostics pass through the platform
    # BLAS/libm stack and may differ in the final few binary64 ulps between the
    # Windows preregistration host and the pinned Linux SDK container.  Keep
    # that exception explicit, field-limited, and many orders below every
    # chemistry acceptance threshold.
    assert len(regenerated["geometries"]) == len(frozen["geometries"])
    for observed, expected in zip(
        regenerated["geometries"], frozen["geometries"], strict=True
    ):
        assert observed["geometry_id"] == expected["geometry_id"]
        observed_gates = observed["ordered_f32_oracle"]["chemistry_gates"]
        expected_gates = expected["ordered_f32_oracle"]["chemistry_gates"]
        assert set(observed_gates) == set(expected_gates)
        keys = sorted(expected_gates)
        np.testing.assert_allclose(
            [observed_gates[key] for key in keys],
            [expected_gates[key] for key in keys],
            rtol=1.0e-11,
            atol=1.0e-12,
        )
        observed["ordered_f32_oracle"]["chemistry_gates"] = expected_gates
    assert regenerated == frozen
    assert frozen["all_host_chemistry_gates_passed"] is True
    assert frozen["retained_device_timing_inspected"] is False
    assert frozen["settings"] == {
        "atol": float(np.float32(1.0e-7)),
        "atol_f32_bits": "0x33d6bf95",
        "max_iterations": 128,
        "replace_interval": 8,
        "rtol": float(np.float32(2.0e-6)),
        "rtol_f32_bits": "0x360637bd",
        "total_charge": 0.0,
    }


def test_geometry_specific_oracles_are_not_gate_d_43_step_copies() -> None:
    frozen = json.loads(HOST_QUALIFICATION.read_text(encoding="utf-8"))
    observed = {
        item["geometry_id"]: item["ordered_f32_oracle"]["stats"]
        for item in frozen["geometries"]
    }
    assert observed == {
        "r1": [51, 50, 51, 0, 0, 0, 7, 8],
        "r2": [51, 50, 51, 0, 0, 0, 7, 8],
        "r3": [51, 49, 51, 0, 0, 0, 7, 8],
        "r4": [51, 50, 51, 0, 0, 0, 7, 8],
        "r5": [51, 50, 51, 0, 0, 0, 7, 8],
        "r6": [50, 50, 50, 0, 0, 0, 7, 7],
    }
    assert {stats[0] for stats in observed.values()} == {50, 51}
    for item in frozen["geometries"]:
        oracle = item["ordered_f32_oracle"]
        assert oracle["synchronized_gather_count"] == oracle["stats"][0]
        assert oracle["status"] == "passed"
        assert len(oracle["metrics_f32_bits"]) == 16
    assert {
        item["geometry_id"]: item["ordered_f32_oracle"]["metrics_f32_bits"][1:3]
        for item in frozen["geometries"]
    } == {
        "r1": ["0x00000000", "0x2fe35580"],
        "r2": ["0x00000000", "0x2f8d7d80"],
        "r3": ["0x00000000", "0x2fde4980"],
        "r4": ["0x00000000", "0x2fbec480"],
        "r5": ["0x00000000", "0x2fcf2580"],
        "r6": ["0x3247a400", "0x2fd50200"],
    }


@pytest.mark.artifact_required
@pytest.mark.skipif(CHO105_ARTIFACT_ABSENT, reason=CHO105_ARTIFACT_REASON)
def test_terminal_refresh_overwrites_reported_recursive_residual() -> None:
    record = MODEL.qualify_geometry(DATASET, "r1", 3, 35)
    metric_bits = record["ordered_f32_oracle"]["metrics_f32_bits"]
    # R1's t lane converges in the update-51 refresh.  The PE replaces both
    # its residual vector and residual2 scalar from that fresh collective, so
    # the final recursive-state slot must equal the final fresh-residual slot.
    assert metric_bits[2] == "0x2fe35580"
    assert metric_bits[2] == metric_bits[4]


def test_mesh_sum_starts_with_vendored_last_pe_accumulator() -> None:
    old_width, old_height = RUNNER.M1.WIDTH, RUNNER.M1.HEIGHT
    try:
        # (last + first) + middle is 0, whereas a zero-seeded rank-order
        # reduction would produce 3. This makes the association observable.
        RUNNER.M1.WIDTH, RUNNER.M1.HEIGHT = 3, 1
        horizontal = RUNNER.M1._mesh_sum(
            np.asarray([1.0e20, -1.0e20, 3.0], dtype=np.float32)
        )
        assert horizontal.view(np.uint32) == np.float32(0.0).view(np.uint32)

        RUNNER.M1.WIDTH, RUNNER.M1.HEIGHT = 1, 3
        vertical = RUNNER.M1._mesh_sum(
            np.asarray([1.0e20, -1.0e20, 3.0], dtype=np.float32)
        )
        assert vertical.view(np.uint32) == np.float32(0.0).view(np.uint32)
    finally:
        RUNNER.M1.WIDTH, RUNNER.M1.HEIGHT = old_width, old_height


def test_structural_counts_and_reciprocal_invariants() -> None:
    records = {
        geometry_id: MODEL.structural_record(geometry_id, width, height)
        for geometry_id, width, height in MODEL.GEOMETRIES
    }
    expected = {
        "r1": (1994, 210, 7140, 3570, 7350, 3780, 388, 252),
        "r2": (1994, 3570, 420, 210, 3990, 3780, 260, 252),
        "r3": (1364, 420, 4200, 2100, 4620, 2520, 248, 168),
        "r4": (1364, 2100, 840, 420, 2940, 2520, 184, 168),
        "r5": (1154, 630, 2940, 1470, 3570, 2100, 196, 140),
        "r6": (1154, 1470, 1260, 630, 2730, 2100, 164, 140),
    }
    for geometry_id, values in expected.items():
        record = records[geometry_id]
        launches = record["launches_per_gather"]
        tasks = record["state_machine_tasks_per_pe_per_gather"]
        assert (
            record["vendored_allreduce_route"]["total_links_per_lane"],
            launches["horizontal_pair"],
            launches["split_vertical_row"],
            launches["batched_vertical_block"],
            launches["split_total"],
            launches["batched_total"],
            tasks["split"],
            tasks["batched"],
        ) == values
        assert record["exact_word_hops_per_gather"] == 21_840

    for tall, wide in (("r1", "r2"), ("r3", "r4"), ("r5", "r6")):
        left, right = records[tall], records[wide]
        assert left["dependent_stages"] == right["dependent_stages"]
        assert (
            left["vendored_allreduce_route"]["total_links_per_lane"]
            == (right["vendored_allreduce_route"]["total_links_per_lane"])
        )
        assert (
            left["launches_per_gather"]["batched_total"]
            == (right["launches_per_gather"]["batched_total"])
        )
        assert (
            left["state_machine_tasks_per_pe_per_gather"]["batched"]
            == (right["state_machine_tasks_per_pe_per_gather"]["batched"])
        )


def test_schedule_expands_to_frozen_balanced_54_invocations() -> None:
    schedule = json.loads(SCHEDULE.read_text(encoding="utf-8"))
    invocations: list[tuple[str, str, str]] = []
    positions: dict[str, list[int]] = {key: [] for key in schedule["geometries"]}
    for block in schedule["blocks"]:
        for position, geometry in enumerate(block["geometry_order"], start=1):
            positions[geometry].append(position)
            for arm in block["arm_order"]:
                invocations.append((block["block"], geometry, arm))
    assert len(invocations) == schedule["invocation_count"] == 54
    assert len(set(invocations)) == 54
    for geometry in schedule["geometries"]:
        for arm in ("control", "split", "batched"):
            assert sum(item[1:] == (geometry, arm) for item in invocations) == 3
        assert len(set(positions[geometry])) == 3
    for left, right in (("r1", "r2"), ("r3", "r4"), ("r5", "r6")):
        assert sum(positions[left]) + sum(positions[right]) == 21


def test_additive_layout_reuses_frozen_pe_and_allows_only_six_rectangles() -> None:
    source = LAYOUT.read_text(encoding="utf-8")
    frozen_layout = (EXPERIMENT / "layout_m3_dual_rhs_batching.csl").read_text(
        encoding="utf-8"
    )
    assert '"pe_m3_dual_rhs_batching.csl"' in source
    assert "@comptime_assert(width * height == N);" in source
    assert "@comptime_assert(N == 105);" in source
    assert "@comptime_assert(width > 1 and height > 1);" in source
    assert "@comptime_assert(allowed_geometry);" in source
    for _, width, height in MODEL.GEOMETRIES:
        assert f"((width == {width}) and (height == {height}))" in source
    assert "width == 15 and height == 7" not in source
    for symbol in (
        "solve_control",
        "solve_split",
        "solve_batched",
        "gather_trace_words",
        "active_trace",
    ):
        assert source.count(f'@export_name("{symbol}"') == frozen_layout.count(
            f'@export_name("{symbol}"'
        )


def test_abi_forbids_statistical_and_chemistry_overclaims() -> None:
    abi = ABI.read_text(encoding="utf-8")
    required = (
        "**not** a system-size, trajectory, chemistry-family",
        "Cross-rectangle bitwise equality",
        "No p-values, confidence intervals, standard errors",
        "D_worst = max_r d_r",
        "support universal finite-grid benefit iff D_worst < 0",
        "does not assume Gate D's 43 gathers",
        "failed retained invocation invalidates the complete 54-run result root",
        "must not be described as chemistry scaling",
    )
    for phrase in required:
        assert phrase in abi


def test_compile_only_wrapper_has_six_fresh_trees_and_never_launches() -> None:
    wrapper = (EXPERIMENT / "commands_m3_geometry_compile_qualification.sh").read_text(
        encoding="utf-8"
    )
    assert "ids=(r1 r2 r3 r4 r5 r6)" in wrapper
    assert "widths=(3 35 5 21 7 15)" in wrapper
    assert "heights=(35 3 21 5 15 7)" in wrapper
    assert "fabric_widths=(10 42 12 28 14 22)" in wrapper
    assert "fabric_heights=(37 5 23 7 17 9)" in wrapper
    assert (
        "./experiments/006_cho105_sparse_wse/layout_m3_geometry_batching.csl" in wrapper
    )
    assert 'cd -- "${repo_root}"' in wrapper
    assert "--out-routes" in wrapper
    assert "SdkRuntime" not in wrapper
    assert "runner.launch" not in wrapper
    assert "enable_timer" not in wrapper
    assert "Refusing to reuse qualification root" in wrapper
    assert "Refusing to reuse compiled path" in wrapper
    assert "m3_geometry_compile_audit.py" in wrapper
    assert '--sdk-artifact-path-label "${SDK_ARTIFACT_PATH}"' in wrapper
    assert '--sdk-artifact-sha256 "${sdk_sha256}"' in wrapper


def test_compile_audit_constants_match_geometry_model() -> None:
    assert COMPILE_AUDIT.GEOMETRIES == {
        "r1": (3, 35, 10, 37),
        "r2": (35, 3, 42, 5),
        "r3": (5, 21, 12, 23),
        "r4": (21, 5, 28, 7),
        "r5": (7, 15, 14, 17),
        "r6": (15, 7, 22, 9),
    }
    assert COMPILE_AUDIT.EXPECTED_PARAMS == {
        "N": 105,
        "MAX_DEGREE": 66,
        "REDUCE_COLOR_ID": 8,
        "REPLACE_INTERVAL": 8,
        "MAX_GATHER_RECORDS": 128,
    }
    assert COMPILE_AUDIT.EXPECTED_SDK_PATH_LABEL.endswith(
        "sdk-cbcore-2.10.0-sdk-202604101435-4586d3f0d8.sif"
    )
    assert COMPILE_AUDIT.EXPECTED_SOURCE_HASHES[
        "M3_GEOMETRY_BATCHING_ABI.md"
    ] == _sha256(ABI)
    assert COMPILE_AUDIT.EXPECTED_SOURCE_HASHES[
        "M3_GEOMETRY_BATCHING_PREREGISTRATION_AMENDMENT_1.md"
    ] == _sha256(AMENDMENT)
    assert COMPILE_AUDIT.EXPECTED_SOURCE_HASHES[
        "M3_GEOMETRY_BATCHING_PREREGISTRATION_AMENDMENT_2.md"
    ] == _sha256(AMENDMENT_2)
    assert COMPILE_AUDIT.EXPECTED_SOURCE_HASHES[
        "M3_GEOMETRY_BATCHING_PREREGISTRATION_AMENDMENT_3.md"
    ] == _sha256(AMENDMENT_3)
    assert COMPILE_AUDIT.EXPECTED_SOURCE_HASHES[
        "layout_m3_geometry_batching.csl"
    ] == _sha256(LAYOUT)


def test_runner_configures_each_geometry_and_geometry_oracle() -> None:
    frozen = json.loads(HOST_QUALIFICATION.read_text(encoding="utf-8"))
    by_id = {item["geometry_id"]: item for item in frozen["geometries"]}
    try:
        for geometry_id, width, height in MODEL.GEOMETRIES:
            config = RUNNER.configure_geometry(geometry_id, width, height)
            _, oracle = RUNNER.load_frozen_gate_e_records()
            assert RUNNER.CURRENT_GEOMETRY == config
            assert (RUNNER.WIDTH, RUNNER.HEIGHT) == (width, height)
            assert (RUNNER.M1.WIDTH, RUNNER.M1.HEIGHT) == (width, height)
            assert (
                RUNNER.EXPECTED_GATHERS
                == by_id[geometry_id]["ordered_f32_oracle"]["synchronized_gather_count"]
            )
            np.testing.assert_array_equal(
                RUNNER.EXPECTED_STATS,
                by_id[geometry_id]["ordered_f32_oracle"]["stats"],
            )
            assert oracle == by_id[geometry_id]
        with np.testing.assert_raises_regex(ValueError, "requires 3x35"):
            RUNNER.configure_geometry("r1", 35, 3)
    finally:
        RUNNER.configure_geometry("r6", 15, 7)


def test_runner_geometry_specific_traffic_model() -> None:
    expected = {
        "r1": (1994, 51, 8, 13_569),
        "r2": (1994, 51, 8, 13_569),
        "r3": (1364, 51, 8, 13_569),
        "r4": (1364, 51, 8, 13_569),
        "r5": (1154, 51, 8, 13_569),
        "r6": (1154, 50, 7, 13_131),
    }
    try:
        for geometry_id, width, height in MODEL.GEOMETRIES:
            RUNNER.configure_geometry(geometry_id, width, height)
            traffic = RUNNER._traffic_record()
            links, gathers, refreshes, lanes = expected[geometry_id]
            assert traffic["vendored_allreduce_links_per_lane"] == links
            assert traffic["observed_gather_p_calls"] == gathers
            assert traffic["shared_refresh_paths"] == refreshes
            assert traffic["control"]["allreduce_lanes"] == lanes
            assert traffic["exact_word_hops_per_gather"] == 21_840
            assert (
                traffic["split"]["payload_word_hops"]
                == traffic["batched"]["payload_word_hops"]
            )
            assert traffic["control"]["payload_word_hops"] == lanes * links
    finally:
        RUNNER.configure_geometry("r6", 15, 7)


def test_runner_timestamp_reference_correction_is_geometry_dynamic() -> None:
    try:
        for geometry_id, width, height in MODEL.GEOMETRIES:
            RUNNER.configure_geometry(geometry_id, width, height)
            base = np.uint64(1_000_000)
            rank = np.arange(105, dtype=np.int64)
            correction = (width + height - 2) - (rank % width + rank // width)
            raw = base + correction.astype(np.uint64)
            words = np.stack(
                (
                    raw & np.uint64(0xFFFF),
                    (raw >> np.uint64(16)) & np.uint64(0xFFFF),
                    (raw >> np.uint64(32)) & np.uint64(0xFFFF),
                ),
                axis=-1,
            ).astype(np.uint16)
            corrected = RUNNER._corrected_reference(words)
            np.testing.assert_array_equal(corrected, np.full(105, base))
    finally:
        RUNNER.configure_geometry("r6", 15, 7)


def test_runner_rejects_mismatched_compiled_geometry(tmp_path: Path) -> None:
    compiled = tmp_path / "compiled"
    compiled.mkdir()
    params = {
        "width": 3,
        "height": 35,
        "N": 105,
        "MAX_DEGREE": 66,
        "REDUCE_COLOR_ID": 8,
        "REPLACE_INTERVAL": 8,
        "MAX_GATHER_RECORDS": 128,
    }
    (compiled / "out.json").write_text(json.dumps({"params": params}), encoding="utf-8")
    try:
        RUNNER.configure_geometry("r1", 3, 35)
        receipt = "\0".join(RUNNER._expected_compile_argv(compiled)) + "\0"
        (compiled / "compile-command.argv0").write_bytes(receipt.encode("utf-8"))
        RUNNER._validate_compile_params(compiled)
        tampered = receipt.replace("--fabric-dims=10,37", "--fabric-dims=11,37")
        (compiled / "compile-command.argv0").write_bytes(tampered.encode("utf-8"))
        with np.testing.assert_raises_regex(AssertionError, "compile command receipt"):
            RUNNER._validate_compile_params(compiled)
        (compiled / "compile-command.argv0").write_bytes(receipt.encode("utf-8"))
        RUNNER.configure_geometry("r2", 35, 3)
        with np.testing.assert_raises_regex(ValueError, "compiled width=3"):
            RUNNER._validate_compile_params(compiled)
    finally:
        RUNNER.configure_geometry("r6", 15, 7)


def test_runtime_support_hash_policy_is_fixed_only_for_historical_r6() -> None:
    historical = dict(RUNNER.HISTORICAL_R6_RUNTIME_SUPPORT_ARTIFACTS)
    tampered = dict(historical)
    first_path = sorted(tampered)[0]
    tampered[first_path] = "0" * 64
    try:
        RUNNER.configure_geometry("r6", 15, 7)
        RUNNER._validate_historical_r6_support_hashes(historical, stage="test")
        with np.testing.assert_raises_regex(
            AssertionError, "historical r6 support hashes differ"
        ):
            RUNNER._validate_historical_r6_support_hashes(tampered, stage="test")

        RUNNER.configure_geometry("r1", 3, 35)
        geometry_specific = {
            relative: hashlib.sha256(relative.encode("utf-8")).hexdigest()
            for relative in RUNNER.RUNTIME_SUPPORT_ARTIFACT_PATHS
        }
        assert geometry_specific != historical
        RUNNER._validate_historical_r6_support_hashes(geometry_specific, stage="test")
    finally:
        RUNNER.configure_geometry("r6", 15, 7)


def test_non_r6_materialization_requires_exact_geometry_specific_paths(
    tmp_path: Path, monkeypatch
) -> None:
    monkeypatch.setattr(RUNNER, "_validate_compile_params", lambda _path: None)

    def make_case(name: str, paths: set[str]) -> tuple[Path, Path]:
        compiled = tmp_path / name / "compiled"
        runtime = tmp_path / name / "runtime"
        compiled.mkdir(parents=True)
        runtime.mkdir()
        (compiled / "program.elf").write_bytes(b"geometry-specific-program")

        def materialize(
            compile_path: Path,
            _runtime_dir: Path,
            *,
            trace_options: dict[str, bool],
        ) -> dict[str, str]:
            assert trace_options == {"suppress_simfab_trace": True}
            for index, relative in enumerate(sorted(paths)):
                artifact = compile_path / relative
                artifact.parent.mkdir(parents=True, exist_ok=True)
                artifact.write_bytes(f"{name}-{index}".encode("ascii"))
            return {}

        monkeypatch.setattr(RUNNER, "_run_no_launch_sdk_lifecycle", materialize)
        return compiled, runtime

    expected_paths = set(RUNNER.RUNTIME_SUPPORT_ARTIFACT_PATHS)
    try:
        RUNNER.configure_geometry("r1", 3, 35)
        compiled, runtime = make_case("exact", expected_paths)
        record = RUNNER.materialize_runtime_support_artifacts(
            compiled,
            runtime,
            pass_name="initial",
            trace_options={"suppress_simfab_trace": True},
        )
        assert set(record["support_artifacts"]) == expected_paths
        observed = {
            relative: item["sha256"]
            for relative, item in record["support_artifacts"].items()
        }
        assert observed != RUNNER.HISTORICAL_R6_RUNTIME_SUPPORT_ARTIFACTS

        extra_paths = expected_paths | {"generated/unexpected.elf"}
        compiled, runtime = make_case("extra", extra_paths)
        with np.testing.assert_raises_regex(
            AssertionError, "outside the frozen support-artifact contract"
        ):
            RUNNER.materialize_runtime_support_artifacts(
                compiled,
                runtime,
                pass_name="initial",
                trace_options={"suppress_simfab_trace": True},
            )
    finally:
        RUNNER.configure_geometry("r6", 15, 7)


def test_compiled_tree_root_symlink_is_rejected(tmp_path: Path) -> None:
    compiled = tmp_path / "compiled"
    compiled.mkdir()
    (compiled / "program.elf").write_bytes(b"program")
    alias = tmp_path / "compiled-alias"
    try:
        alias.symlink_to(compiled, target_is_directory=True)
    except OSError as exc:
        pytest.skip(f"directory symlink creation unavailable: {exc}")
    with np.testing.assert_raises_regex(
        AssertionError, "compiled-tree root must not be a symlink"
    ):
        RUNNER._compiled_file_hashes(alias)


def test_cli_mode_selection_rejects_conflicts_and_unconsumed_fields(
    monkeypatch,
) -> None:
    cases = (
        (
            ["--aggregate", "--arm", "control", "--name", "compiled"],
            "mutually exclusive",
        ),
        (
            ["--aggregate", "--host-only", "--name", "compiled"],
            "mutually exclusive",
        ),
        (
            ["--arm", "control", "--host-only", "--name", "compiled"],
            "mutually exclusive",
        ),
        (
            [
                "--aggregate-qualification",
                "--name",
                "compiled",
                "--runtime-dir",
                "ignored",
            ],
            "does not consume: --runtime-dir",
        ),
        (
            ["--host-only", "--name", "compiled"],
            "host-only mode forbids --name",
        ),
        (
            ["--sdk-artifact-sha256", "0" * 64],
            "host mode does not consume",
        ),
        (
            [
                "--arm",
                "control",
                "--name",
                "compiled",
                "--block-a-control-capture",
                "ignored.npz",
            ],
            "does not consume: --block-a-control-capture",
        ),
        (
            [
                "--audit-materialization-evidence",
                "--name",
                "compiled",
                "--qualification-control-capture",
                "ignored.npz",
            ],
            "does not consume: --qualification-control-capture",
        ),
        (
            [
                "--materialize-runtime-artifacts",
                "initial",
                "--name",
                "compiled",
                "--runtime-dir",
                "runtime",
                "--dataset-dir",
                "unconsumed-dataset",
            ],
            "forbids a nondefault --dataset-dir",
        ),
    )
    for argv, message in cases:
        monkeypatch.setattr(sys, "argv", ["run_m3_geometry_batching.py", *argv])
        args = RUNNER.parse_args()
        with np.testing.assert_raises_regex(ValueError, message):
            mode = RUNNER._select_cli_mode(args)
            RUNNER._validate_cli_mode_fields(args, mode)


def test_cli_mode_selection_accepts_wrapper_field_categories(monkeypatch) -> None:
    cases = (
        (
            [
                "--qualification-arm",
                "control",
                "--name",
                "compiled",
                "--qualification-capture",
                "capture.npz",
                "--runtime-dir",
                "runtime",
                "--materialization-results-root",
                "results",
                "--invocation-id",
                "qualification-r6-control",
            ],
            "qualification-child",
        ),
        (
            [
                "--aggregate-qualification",
                "--name",
                "compiled",
                "--materialization-results-root",
                "results",
                *[
                    value
                    for arm in RUNNER.ARM_ENTRY_POINTS
                    for value in (
                        f"--qualification-{arm}-capture",
                        f"{arm}.npz",
                        f"--qualification-{arm}-runtime-dir",
                        f"runtime/{arm}",
                    )
                ],
            ],
            "qualification-aggregate",
        ),
        (
            [
                "--aggregate",
                "--name",
                "compiled",
                "--qualification-result",
                "qualification.json",
                *[
                    value
                    for block in RUNNER.BLOCKS
                    for arm in RUNNER.ARM_ENTRY_POINTS
                    for value in (
                        f"--block-{block}-{arm}-capture",
                        f"{block}-{arm}.npz",
                        f"--block-{block}-{arm}-runtime-dir",
                        f"runtime/{block}/{arm}",
                    )
                ],
            ],
            "retained-aggregate",
        ),
    )
    for argv, expected_mode in cases:
        monkeypatch.setattr(sys, "argv", ["run_m3_geometry_batching.py", *argv])
        args = RUNNER.parse_args()
        mode = RUNNER._select_cli_mode(args)
        RUNNER._validate_cli_mode_fields(args, mode)
        assert mode == expected_mode


def test_runner_is_standalone_and_has_no_gate_d_numeric_path() -> None:
    source = (EXPERIMENT / "run_m3_geometry_batching.py").read_text(encoding="utf-8")
    forbidden = (
        "import run_m3_dual_rhs_batching",
        "from run_m1 import",
        "EXPECTED_GATHERS = 43",
        "links_per_lane = 1154",
        "control_lanes = 11563",
        "expected 43",
        "one fixed 15x7",
        "split 15+15-word",
        "batched 30-word",
    )
    for phrase in forbidden:
        assert phrase not in source
    assert "prepare_frame(\n        args.dataset_dir" in source
    assert "width=WIDTH" in source
    assert "height=HEIGHT" in source


def _synthetic_geometry_result(
    geometry_id: str,
    width: int,
    height: int,
    gathers: int,
    delta: int,
    *,
    inconclusive: bool = False,
) -> dict[str, object]:
    assert delta % gathers == 0
    per_event_delta = delta // gathers
    per_event = {
        "control": [80] * gathers,
        "split": [100] * gathers,
        "batched": [100 + per_event_delta] * gathers,
    }
    per_event_by_block = {
        arm: [list(values) for _ in range(3)] for arm, values in per_event.items()
    }
    if inconclusive:
        per_event_by_block["control"][2][0] += 1
    gather_values = {
        arm: [sum(values) for values in block_values]
        for arm, block_values in per_event_by_block.items()
    }
    full_values = {
        arm: [value + 1_000 for value in values]
        for arm, values in gather_values.items()
    }
    gather_endpoint = RUNNER._endpoint_record(gather_values)
    full_endpoint = RUNNER._endpoint_record(full_values)
    if inconclusive:
        for endpoint in (gather_endpoint, full_endpoint):
            endpoint.pop("predeclared_conditions", None)
            endpoint.pop("predeclared_outcome", None)
            endpoint.pop("recovered_fraction_split_control_denominator", None)
            endpoint["interpretation_suppressed_due_to_timing_drift"] = True
    blocks: dict[str, object] = {}
    for block_index, block in enumerate(("a", "b", "c")):
        blocks[block] = {
            "all_pairwise_scientific_trace_bitwise_equal": True,
            "first_mismatch": None,
            "path_audits": {arm: {} for arm in per_event},
            "timestamps": {
                arm: {
                    "gather_count": gathers,
                    "per_event_envelope_cycles": values,
                    "sum_event_envelope_cycles": sum(values),
                    "whole_envelope_cycles": sum(values) + 1_000,
                    "per_pe_containment": True,
                    "per_pe_ordered_nonoverlap": True,
                    "unused_records_bitwise_zero": True,
                }
                for arm, values in (
                    (arm, per_event_by_block[arm][block_index]) for arm in per_event
                )
            },
        }
    schedule = RUNNER.frozen_retained_schedule()
    geometry_schedule = [
        item for item in schedule if item["geometry_id"] == geometry_id
    ]
    invocation_ids: dict[str, str] = {}
    schedule_indices: dict[str, int] = {}
    capture_files: dict[str, str] = {}
    for item in geometry_schedule:
        name = f"{item['block']}_{item['arm']}"
        invocation_ids[name] = str(item["invocation_id"])
        schedule_indices[name] = int(item["index"])
        capture_files[name] = hashlib.sha256(
            f"{geometry_id}:{name}".encode("utf-8")
        ).hexdigest()
    replications = {
        "block_count": 3,
        "replications_per_arm": 3,
        "separate_cs_python_arm_invocations": 9,
        "invocation_ids": invocation_ids,
        "global_schedule_indices": schedule_indices,
        "arms": {
            arm: {
                "replication_count": 3,
                "full_solve_cycles": full_values[arm],
                "sum_gather_cycles": gather_values[arm],
                "timing_deterministic": (
                    len(set(full_values[arm])) == 1
                    and len(set(gather_values[arm])) == 1
                ),
            }
            for arm in per_event
        },
    }
    event_vector = [per_event_delta] * gathers
    event_diagnostic = {
        "definition": "per-event corrected-envelope B-S; descriptive only",
        "paired_vectors_by_block_abc": [event_vector] * 3,
        "sign_counts": {
            "negative": 3 * gathers if per_event_delta < 0 else 0,
            "zero": 3 * gathers if per_event_delta == 0 else 0,
            "positive": 3 * gathers if per_event_delta > 0 else 0,
        },
        "all_events_batched_faster": per_event_delta < 0,
        "events_treated_as_independent_samples": False,
    }
    removed_per_solve = gathers * 105 * (height - 1)
    removed_launch_ratio = {
        "definition": (
            "(G_S-G_B)/(K*N*(height-1)); descriptive ratio for the complete "
            "batching package, not a pure launch coefficient"
        ),
        "removed_source_counted_launches_per_gather": 105 * (height - 1),
        "removed_source_counted_launches_per_solve": removed_per_solve,
        "individual_by_block_abc": [-delta / removed_per_solve] * 3,
        "paired_median_cycles_saved_per_removed_launch": (-delta / removed_per_solve),
    }
    traffic = {
        "rectangle": [width, height],
        "observed_gather_p_calls": gathers,
        "exact_word_hops_per_gather": 21_840,
        "exact_arms_payload_word_hops_identical": True,
        "split": {"payload_word_hops": 123_456},
        "batched": {"payload_word_hops": 123_456},
    }
    sources = RUNNER._source_hashes()
    compiled_tree_sha256 = hashlib.sha256(geometry_id.encode("utf-8")).hexdigest()
    compile_path = Path("/campaign/compiled") / geometry_id
    compile_argv = [
        CAMPAIGN.FROZEN_CSLC_PATH,
        "./experiments/006_cho105_sparse_wse/layout_m3_geometry_batching.csl",
        "--arch=wse3",
        f"--fabric-dims={width + 7},{height + 2}",
        "--fabric-offsets=4,1",
        (
            f"--params=width:{width},height:{height},N:105,MAX_DEGREE:66,"
            "REDUCE_COLOR_ID:8,REPLACE_INTERVAL:8,MAX_GATHER_RECORDS:128"
        ),
        "--memcpy",
        "--channels=1",
        "--width-west-buf=0",
        "--width-east-buf=0",
        "-o",
        str(compile_path),
        "--out-routes",
    ]
    compile_command = {
        "argv": compile_argv,
        "argv0_sha256": hashlib.sha256(
            ("\0".join(compile_argv) + "\0").encode("utf-8")
        ).hexdigest(),
        "architecture": "wse3",
        "fabric_dimensions": [width + 7, height + 2],
        "fabric_offsets": [4, 1],
        "memcpy_enabled": True,
        "channels": 1,
        "west_buffer_width": 0,
        "east_buffer_width": 0,
        "routes_emitted": True,
    }
    return {
        "experiment": "006_cho105_sparse_wse_m3_geometry_batching_full_solve",
        "target": "wse3-fabric-simulator",
        "geometry_id": geometry_id,
        "rectangle": [width, height],
        "dataset_id": "lammps-reaxff-cho105-exact-v1",
        "source_timestep": 0,
        "n_atoms": 105,
        "settings": {"rtol_f32_bits": "0x360637bd"},
        "expected_gather_count": gathers,
        "measurement": {
            "performance_interpreted": not inconclusive,
            "timing_status": "inconclusive" if inconclusive else "deterministic",
            "physical_wse3_speedup_inferred": False,
            "primary_batched_minus_split_cycles_per_gather": {
                "numerator_batched_minus_split_cycles": delta,
                "denominator_implemented_gathers": gathers,
                "cycles_per_implemented_gather": delta / gathers,
                "batching_benefits_this_geometry": delta < 0,
                "eligible_for_campaign_primary": not inconclusive,
                **(
                    {"interpretation_suppressed_due_to_timing_drift": True}
                    if inconclusive
                    else {}
                ),
            },
            "sum_gather_envelope_cycles": gather_endpoint,
            "full_solve_cycles": full_endpoint,
            "per_event_batched_minus_split_sign_diagnostic": event_diagnostic,
            "cycles_saved_per_removed_source_counted_launch": removed_launch_ratio,
        },
        "blocks": blocks,
        "replications": replications,
        "traffic": traffic,
        "provenance": {
            "compiled_tree_sha256": compiled_tree_sha256,
            "compile_parameters": {
                "width": str(width),
                "height": str(height),
                "N": "105",
                "MAX_DEGREE": "66",
                "REDUCE_COLOR_ID": "8",
                "REPLACE_INTERVAL": "8",
                "MAX_GATHER_RECORDS": "128",
            },
            "compile_command": compile_command,
            "sources": sources,
            "inputs": {"payload_sha256": "a" * 64},
            "sdk_artifact_sha256": CAMPAIGN.FROZEN_SDK_ARTIFACT_SHA256,
            "sdk_artifact_path_label": "/frozen/sdk.sif",
            "pre_run_manifest_sha256": "b" * 64,
            "capture_files": capture_files,
            "untimed_qualification_evidence": {
                "result_sha256": "c" * 64,
                "verification_sha256": "d" * 64,
                "status": "qualification-and-verification-passed",
                "untimed_policy": dict(RUNNER.UNTIMED_POLICY),
            },
        },
        "correctness_and_provenance_status": "passed",
        "status": "inconclusive" if inconclusive else "passed",
    }


def _write_synthetic_campaign(
    root: Path,
    deltas: dict[str, int],
    *,
    inconclusive: set[str] | None = None,
) -> tuple[dict[str, Path], dict[str, Path]]:
    root.mkdir(parents=True, exist_ok=True)
    inconclusive = set() if inconclusive is None else inconclusive
    result_paths: dict[str, Path] = {}
    verification_paths: dict[str, Path] = {}
    for geometry_id, (width, height, gathers) in CAMPAIGN.GEOMETRIES.items():
        result = _synthetic_geometry_result(
            geometry_id,
            width,
            height,
            gathers,
            deltas[geometry_id],
            inconclusive=geometry_id in inconclusive,
        )
        result_path = root / f"{geometry_id}-result.json"
        result_path.write_text(
            json.dumps(result, indent=2, sort_keys=True) + "\n", encoding="utf-8"
        )
        verification = {
            "experiment": (
                "006_cho105_sparse_wse_m3_geometry_batching_result_verification"
            ),
            "target": "wse3-fabric-simulator",
            "geometry_id": geometry_id,
            "rectangle": [width, height],
            "verified_result_sha256": _sha256(result_path),
            "comparison": (
                "byte-exact fresh-process regeneration using the same audited "
                "implementation"
            ),
            "status": "verification-passed",
        }
        verification_path = root / f"{geometry_id}-verification.json"
        verification_path.write_text(
            json.dumps(verification, indent=2, sort_keys=True) + "\n",
            encoding="utf-8",
        )
        result_paths[geometry_id] = result_path
        verification_paths[geometry_id] = verification_path
    return result_paths, verification_paths


def _combine_synthetic_campaign(
    result_paths: dict[str, Path], verification_paths: dict[str, Path]
) -> dict[str, object]:
    return CORRECTION._combine_with_correction(
        CAMPAIGN,
        result_paths,
        verification_paths,
        {"test_fixture": True},
    )


def test_postrun_campaign_correction_sources_are_frozen() -> None:
    original = EXPERIMENT / "m3_geometry_campaign.py"
    correction_record = CORRECTION_DIR / "validator_correction.json"
    assert _sha256(original) == CORRECTION.ORIGINAL_COMBINER_SHA256
    assert _sha256(correction_record) == CORRECTION.CORRECTION_RECORD_SHA256
    record, digest = CORRECTION._validate_correction_record(correction_record)
    assert digest == CORRECTION.CORRECTION_RECORD_SHA256
    assert record["recovery_policy"]["raw_measurement_evidence_modified"] is False
    assert record["recovery_policy"]["analysis_branch_changed"] is False


def test_frozen_combiner_defect_reproduces_and_correction_combines(
    tmp_path: Path,
) -> None:
    deltas = {
        "r1": -510,
        "r2": -102,
        "r3": -408,
        "r4": -204,
        "r5": -306,
        "r6": -150,
    }
    result_paths, verification_paths = _write_synthetic_campaign(tmp_path, deltas)
    with pytest.raises(AssertionError, match="r1 compile parameters differ"):
        CAMPAIGN.combine(result_paths, verification_paths)
    campaign = _combine_synthetic_campaign(result_paths, verification_paths)
    assert campaign["status"] == "passed"
    assert campaign["post_run_validator_correction"] == {"test_fixture": True}


def test_postrun_compile_validator_accepts_exact_receipt_and_rejects_tampering() -> (
    None
):
    provenance = _synthetic_geometry_result("r1", 3, 35, 51, -510)["provenance"]
    CORRECTION._validate_compile_provenance("r1", provenance)

    tampered: list[dict[str, object]] = []
    integer_value = json.loads(json.dumps(provenance))
    integer_value["compile_parameters"]["width"] = 3
    tampered.append(integer_value)
    wrong_value = json.loads(json.dumps(provenance))
    wrong_value["compile_parameters"]["width"] = "03"
    tampered.append(wrong_value)
    missing_key = json.loads(json.dumps(provenance))
    del missing_key["compile_parameters"]["MAX_DEGREE"]
    tampered.append(missing_key)
    extra_key = json.loads(json.dumps(provenance))
    extra_key["compile_parameters"]["EXTRA"] = "1"
    tampered.append(extra_key)
    short_layout = json.loads(json.dumps(provenance))
    short_layout["compile_command"]["argv"][1] = "./layout_m3_geometry_batching.csl"
    tampered.append(short_layout)
    wrong_argv_digest = json.loads(json.dumps(provenance))
    wrong_argv_digest["compile_command"]["argv0_sha256"] = "0" * 64
    tampered.append(wrong_argv_digest)

    for item in tampered:
        with pytest.raises(AssertionError):
            CORRECTION._validate_compile_provenance("r1", item)


def test_campaign_combiner_applies_worst_geometry_rule(tmp_path: Path) -> None:
    deltas = {"r1": -510, "r2": -102, "r3": -408, "r4": -204, "r5": -306, "r6": -150}
    result_paths, verification_paths = _write_synthetic_campaign(tmp_path, deltas)

    campaign = _combine_synthetic_campaign(result_paths, verification_paths)
    normalized = {
        geometry_id: deltas[geometry_id] / CAMPAIGN.GEOMETRIES[geometry_id][2]
        for geometry_id in CAMPAIGN.GEOMETRIES
    }
    assert campaign["primary"]["values_cycles_per_implemented_gather"] == normalized
    assert campaign["primary"]["worst_geometry"] == "r2"
    assert campaign["primary"]["D_worst_cycles_per_implemented_gather"] == (-2.0)
    assert campaign["primary"]["universal_finite_grid_benefit_supported"] is True
    assert (
        campaign["inference_policy"]["rectangles_treated_as_statistical_replicates"]
        is False
    )
    assert campaign["retained_arm_invocation_count"] == 54

    reversed_result = _synthetic_geometry_result("r2", 35, 3, 51, 51)
    result_paths["r2"].write_text(
        json.dumps(reversed_result, indent=2, sort_keys=True) + "\n",
        encoding="utf-8",
    )
    verification = json.loads(verification_paths["r2"].read_text(encoding="utf-8"))
    verification["verified_result_sha256"] = _sha256(result_paths["r2"])
    verification_paths["r2"].write_text(
        json.dumps(verification, indent=2, sort_keys=True) + "\n",
        encoding="utf-8",
    )
    campaign = _combine_synthetic_campaign(result_paths, verification_paths)
    assert campaign["primary"]["worst_geometry"] == "r2"
    assert campaign["primary"]["universal_finite_grid_benefit_supported"] is False


def test_campaign_reconstructs_endpoint_and_rejects_declared_median_spoof(
    tmp_path: Path,
) -> None:
    deltas = {"r1": -510, "r2": -102, "r3": -408, "r4": -204, "r5": -306, "r6": -150}
    result_paths, verification_paths = _write_synthetic_campaign(tmp_path, deltas)
    record = json.loads(result_paths["r1"].read_text(encoding="utf-8"))
    record["measurement"]["sum_gather_envelope_cycles"]["median_deltas"][
        "batched_minus_split"
    ] = 0
    result_paths["r1"].write_text(
        json.dumps(record, indent=2, sort_keys=True) + "\n", encoding="utf-8"
    )
    verification = json.loads(verification_paths["r1"].read_text(encoding="utf-8"))
    verification["verified_result_sha256"] = _sha256(result_paths["r1"])
    verification_paths["r1"].write_text(
        json.dumps(verification, indent=2, sort_keys=True) + "\n",
        encoding="utf-8",
    )
    with np.testing.assert_raises_regex(AssertionError, "median deltas"):
        _combine_synthetic_campaign(result_paths, verification_paths)


def test_campaign_suppresses_primary_when_one_geometry_is_inconclusive(
    tmp_path: Path,
) -> None:
    deltas = {"r1": -510, "r2": -102, "r3": -408, "r4": -204, "r5": -306, "r6": -150}
    result_paths, verification_paths = _write_synthetic_campaign(
        tmp_path, deltas, inconclusive={"r2"}
    )
    campaign = _combine_synthetic_campaign(result_paths, verification_paths)
    assert campaign["status"] == "inconclusive"
    assert campaign["primary"]["worst_geometry"] is None
    assert campaign["primary"]["D_worst_cycles_per_implemented_gather"] is None
    assert campaign["primary"]["universal_finite_grid_benefit_supported"] is None
    assert campaign["primary"]["outcome"] == "inconclusive_due_to_timing_drift"
    assert campaign["primary"]["inconclusive_geometries"] == ["r2"]


def test_campaign_rejects_mixed_full_source_provenance(tmp_path: Path) -> None:
    deltas = {"r1": -510, "r2": -102, "r3": -408, "r4": -204, "r5": -306, "r6": -150}
    result_paths, verification_paths = _write_synthetic_campaign(tmp_path, deltas)
    record = json.loads(result_paths["r2"].read_text(encoding="utf-8"))
    record["provenance"]["sources"]["runner_sha256"] = "f" * 64
    result_paths["r2"].write_text(
        json.dumps(record, indent=2, sort_keys=True) + "\n", encoding="utf-8"
    )
    verification = json.loads(verification_paths["r2"].read_text(encoding="utf-8"))
    verification["verified_result_sha256"] = _sha256(result_paths["r2"])
    verification_paths["r2"].write_text(
        json.dumps(verification, indent=2, sort_keys=True) + "\n",
        encoding="utf-8",
    )
    with np.testing.assert_raises_regex(AssertionError, "common campaign provenance"):
        _combine_synthetic_campaign(result_paths, verification_paths)


def _zero_untimed_capture() -> RUNNER.UntimedCapture:
    return RUNNER.UntimedCapture(
        x=np.zeros((105, 2), dtype=np.float32),
        residual=np.zeros((105, 2), dtype=np.float32),
        z=np.zeros((105, 2), dtype=np.float32),
        p=np.zeros((105, 2), dtype=np.float32),
        ap=np.zeros((105, 2), dtype=np.float32),
        fresh_residual=np.zeros((105, 2), dtype=np.float32),
        q=np.zeros(105, dtype=np.float32),
        diagnostics=np.zeros((105, 12), dtype=np.float32),
        metrics=np.zeros((105, 16), dtype=np.float32),
        stats=np.zeros((105, 8), dtype=np.uint32),
        status_words=np.zeros((105, 4), dtype=np.uint32),
        path_audit=np.zeros((105, 6), dtype=np.uint32),
        p_trace=np.zeros((105, 128, 2), dtype=np.float32),
        ap_trace=np.zeros((105, 128, 2), dtype=np.float32),
        active_trace=np.zeros((105, 128), dtype=np.uint32),
    )


def test_qualification_capture_schema_cannot_encode_timer_data(tmp_path: Path) -> None:
    capture = _zero_untimed_capture()
    path = tmp_path / "qualification.npz"
    metadata = {"schema": RUNNER.QUALIFICATION_SCHEMA}
    RUNNER.save_qualification_capture(path, capture, metadata)
    decoded, decoded_metadata, _ = RUNNER._load_qualification_capture_snapshot(path)
    assert decoded_metadata == metadata
    assert set(RUNNER._all_capture_arrays(decoded)) == set(
        RUNNER._all_capture_arrays(capture)
    )

    payload = dict(RUNNER._all_capture_arrays(capture))
    payload["metadata_json_utf8"] = np.frombuffer(
        json.dumps(metadata).encode("utf-8"), dtype=np.uint8
    )
    payload["cycles"] = np.asarray([1], dtype=np.int64)
    buffer = io.BytesIO()
    np.savez_compressed(buffer, **payload)
    with np.testing.assert_raises_regex(AssertionError, "schema keys differ"):
        RUNNER._decode_qualification_capture_snapshot(path, buffer.getvalue())


def test_untimed_binary_never_resolves_or_launches_timer_paths(
    tmp_path: Path, monkeypatch
) -> None:
    instances: list[object] = []

    class FakeRuntime:
        def __init__(self, *_args, **_kwargs):
            self.ids: list[str] = []
            self.launches: list[str] = []
            instances.append(self)

        def get_id(self, name: str) -> str:
            self.ids.append(name)
            return name

        def load(self) -> None:
            return None

        def run(self) -> None:
            return None

        def launch(self, name: str, *_args, **_kwargs) -> None:
            self.launches.append(name)

        def stop(self) -> None:
            return None

    module = types.ModuleType("cerebras.sdk.runtime.sdkruntimepybind")
    module.SdkRuntime = FakeRuntime
    module.MemcpyDataType = types.SimpleNamespace(MEMCPY_32BIT=32)
    module.MemcpyOrder = types.SimpleNamespace(COL_MAJOR="col")
    for name in ("cerebras", "cerebras.sdk", "cerebras.sdk.runtime"):
        monkeypatch.setitem(sys.modules, name, types.ModuleType(name))
    monkeypatch.setitem(sys.modules, module.__name__, module)
    monkeypatch.setattr(RUNNER, "_validate_compile_params", lambda _path: None)
    monkeypatch.setattr(RUNNER, "validate_status", lambda *_args, **_kwargs: None)
    monkeypatch.setattr(RUNNER, "validate_path_audit", lambda *_args, **_kwargs: None)
    monkeypatch.setattr(RUNNER, "validate_stats", lambda *_args, **_kwargs: None)
    monkeypatch.setattr(RUNNER, "validate_metrics", lambda *_args, **_kwargs: None)
    monkeypatch.setattr(
        RUNNER.M1,
        "frame0_initial_and_rhs",
        lambda _prepared: (
            np.zeros((105, 2), dtype=np.float32),
            np.zeros((105, 2), dtype=np.float32),
        ),
    )
    copied_d2h: list[str] = []
    monkeypatch.setattr(RUNNER, "_copy_h2d", lambda *_args, **_kwargs: None)

    def fake_d2h(_runner, symbol, local_length, dtype, *_args):
        copied_d2h.append(symbol)
        return np.zeros(105 * local_length, dtype=dtype)

    monkeypatch.setattr(RUNNER, "_copy_d2h", fake_d2h)
    prepared = types.SimpleNamespace(
        diag=None, row_length=None, columns=None, values=None
    )
    compile_path = tmp_path / "compiled"
    compile_path.mkdir()
    original_cwd = Path.cwd()
    try:
        RUNNER.configure_geometry("r6", 15, 7)
        for arm, entry_point in RUNNER.ARM_ENTRY_POINTS.items():
            runtime = tmp_path / arm
            runtime.mkdir()
            RUNNER._run_untimed_binary(
                compile_path,
                runtime,
                prepared,
                arm=arm,
                trace_options={"suppress_simfab_trace": True},
            )
            instance = instances[-1]
            assert instance.launches == [entry_point]
            assert not (set(instance.ids) & set(RUNNER.TIMER_SYMBOLS))
        assert not (set(copied_d2h) & set(RUNNER.TIMER_SYMBOLS))
    finally:
        os.chdir(original_cwd)
        RUNNER.configure_geometry("r6", 15, 7)


def test_qualification_aggregate_rejects_one_bit_scientific_tamper(
    tmp_path: Path, monkeypatch
) -> None:
    RUNNER.configure_geometry("r6", 15, 7)
    captures = {arm: _zero_untimed_capture() for arm in RUNNER.ARM_ENTRY_POINTS}
    captures["batched"].x[0, 0] = np.float32(1.0)
    capture_paths: dict[str, Path] = {}
    runtime_paths: dict[str, Path] = {}
    loaded: dict[str, tuple[object, dict[str, object], str]] = {}
    frozen = {"geometry_id": "r6"}
    runtime_root = tmp_path / "qualification-runtime"
    runtime_root.mkdir()
    for arm in RUNNER.ARM_ENTRY_POINTS:
        path = tmp_path / f"{arm}.npz"
        path.write_bytes(arm.encode("utf-8"))
        digest = hashlib.sha256(path.read_bytes()).hexdigest()
        metadata = {
            "arm": arm,
            "entry_point": RUNNER.ARM_ENTRY_POINTS[arm],
            "invocation_id": f"qualification-r6-{arm}",
            "container_process_id": 1,
            "geometry_id": "r6",
            "runtime_artifacts": {},
            "untimed_policy": dict(RUNNER.UNTIMED_POLICY),
        }
        loaded[arm] = (captures[arm], metadata, digest)
        capture_paths[arm] = path
        runtime = runtime_root / arm
        runtime.mkdir()
        runtime_paths[arm] = runtime
    monkeypatch.setattr(
        RUNNER, "_qualification_frozen_state", lambda *_args, **_kwargs: frozen
    )
    monkeypatch.setattr(RUNNER, "_runtime_artifact_hashes", lambda _path: {})
    monkeypatch.setattr(
        RUNNER,
        "_load_qualification_capture_snapshot",
        lambda path: loaded[path.stem],
    )
    monkeypatch.setattr(
        RUNNER,
        "validate_untimed_capture",
        lambda *_args, **_kwargs: {"timing_data_present": False},
    )
    with np.testing.assert_raises_regex(AssertionError, "bitwise mismatch"):
        RUNNER.aggregate_qualification_captures(
            capture_paths,
            runtime_paths,
            object(),
            tmp_path / "compiled",
            tmp_path,
            sdk_artifact_path_label="/frozen/sdk.sif",
            sdk_artifact_sha256=RUNNER.FROZEN_SDK_ARTIFACT_SHA256,
        )


def test_publication_wrapper_binds_qualification_schedule_and_namespace_freeze() -> (
    None
):
    wrapper = (EXPERIMENT / "commands_m3_geometry_batching.sh").read_text(
        encoding="utf-8"
    )
    qualification_start = wrapper.index("qualification_passed=0")
    qualification_done = wrapper.index("qualification_passed=1")
    manifest_start = wrapper.index("PRE_RUN_MANIFEST_PATH=")
    retained_start = wrapper.index(
        "# Exact expansion of m3_geometry_batching_schedule.json."
    )
    assert qualification_start < qualification_done < manifest_start < retained_start
    qualification_section = wrapper[qualification_start:qualification_done]
    assert "for arm in control split batched" in qualification_section
    assert "--qualification-arm" in qualification_section
    assert "--aggregate-qualification" in qualification_section
    assert "--verify-qualification-result" in qualification_section
    assert "--qualification-result" in wrapper[retained_start:]
    assert "schedule_index=$((schedule_index + 1))" in wrapper
    assert '[[ "${schedule_index}" -eq 54 ]]' in wrapper
    assert "for id in r1 r2 r3 r4 r5 r6" in wrapper
    assert "for arm in control split batched; do run_arm a" in wrapper
    assert "for id in r4 r3 r6 r5 r2 r1" in wrapper
    assert "for arm in split batched control; do run_arm b" in wrapper
    assert "for id in r5 r6 r1 r2 r3 r4" in wrapper
    assert "for arm in batched control split; do run_arm c" in wrapper
    assert "emit_frozen_namespace_inventory" in wrapper
    assert "emit_sdk_inventory" in wrapper
    assert "flock -n 9" in wrapper
    assert "compile-command.argv0" in wrapper
