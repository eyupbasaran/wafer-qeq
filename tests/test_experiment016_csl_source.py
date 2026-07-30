from __future__ import annotations

import hashlib
import importlib
import importlib.util
import json
import re
import struct
import sys
from dataclasses import replace
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parents[1]
EXPERIMENT = REPO / "experiments/016_generic_csl_backend"
SPEC = importlib.util.spec_from_file_location(
    "waferqeq_experiment016_csl_source_tests",
    EXPERIMENT / "__init__.py",
    submodule_search_locations=[str(EXPERIMENT)],
)
assert SPEC is not None and SPEC.loader is not None
WQ = importlib.util.module_from_spec(SPEC)
sys.modules[SPEC.name] = WQ
SPEC.loader.exec_module(WQ)
EMIT = importlib.import_module(f"{SPEC.name}.emit_line_image")
RUN = importlib.import_module(f"{SPEC.name}.run_line")


def _sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _unpack_u32(path: Path) -> tuple[int, ...]:
    payload = path.read_bytes()
    return struct.unpack(f"<{len(payload) // 4}I", payload)


def test_layout_uses_one_program_for_all_ranks_and_fixed_exports() -> None:
    layout = (EXPERIMENT / "layout.csl").read_text(encoding="utf-8")
    pe = (EXPERIMENT / "pe.csl").read_text(encoding="utf-8")

    assert "@comptime_assert(width == 3)" in layout
    assert "@comptime_assert(height == 1)" in layout
    assert layout.count("@set_tile_code") == 1
    assert '@set_tile_code(px, py, "pe.csl"' in layout
    assert "pe_rank_0.csl" not in layout
    assert "pe_rank_1.csl" not in layout
    assert "pe_rank_2.csl" not in layout

    for symbol in ("program", "arena", "status", "trace"):
        assert f'@export_name("{symbol}", [*]u32, true);' in layout
        assert f'@export_symbol({symbol}_ptr, "{symbol}");' in pe
    assert '@export_name("reset_and_validate", fn()void);' in layout
    assert '@export_name("run_program", fn()void);' in layout
    assert "@export_symbol(reset_and_validate);" in pe
    assert "@export_symbol(run_program);" in pe

    assert "const PROGRAM_WORD_CAPACITY: i16 = 64;" in pe
    assert "const ARENA_WORD_CAPACITY: i16 = 8;" in pe
    assert "const STATUS_WORD_CAPACITY: i16 = 16;" in pe
    assert "const TRACE_EVENT_CAPACITY: i16 = 32;" in pe
    assert "var program = @zeros([PROGRAM_WORD_CAPACITY]u32);" in pe
    assert "var arena = @zeros([ARENA_WORD_CAPACITY]u32);" in pe
    assert "var status = @zeros([STATUS_WORD_CAPACITY]u32);" in pe
    assert "var trace = @zeros([TRACE_WORD_CAPACITY]u32);" in pe

    # Runtime rank validates identity and neighbors; it does not select an
    # alternate fixture-specific algorithm.
    assert "if (rank == 0)" not in pe
    assert "if (rank == 1)" not in pe
    assert "if (rank == 2)" not in pe
    pe_code = "\n".join(line.split("//", 1)[0] for line in pe.splitlines())
    assert pe.count("const action_direction: u32") == 3
    assert re.search(r"\bdirection\b", pe_code) is None
    assert len(re.findall(r"\baction_direction\b", pe_code)) == 7
    assert "action_direction == DIRECTION_EAST" in pe
    assert "action_direction == DIRECTION_WEST" in pe
    assert "const direction:" not in pe
    assert "dispatch_send(action)" in pe
    assert "dispatch_receive(action)" in pe


def test_sdk_2_10_identifier_repair_is_lexically_minimal() -> None:
    repaired = (EXPERIMENT / "pe.csl").read_bytes()
    replacement = b"action_direction"
    assert repaired.count(replacement) == 7
    normalized = repaired.replace(replacement, b"direction")
    assert len(normalized) == 30_598
    assert hashlib.sha256(normalized).hexdigest() == (
        "84f333779d364a6bfbd16066d4441a602f0d5e25932e6d9759497d7cd974d6ed"
    )


def test_csl_constants_track_the_le_u32_abi_and_poison_contract() -> None:
    pe = (EXPERIMENT / "pe.csl").read_text(encoding="utf-8")

    expected = {
        "ABI_MAGIC": "0x51455157",
        "ABI_VERSION": "1",
        "HEADER_WORDS": str(WQ.HEADER_WORDS),
        "STAGE_RECORD_WORDS": str(WQ.STAGE_RECORD_WORDS),
        "ACTION_RECORD_WORDS": str(WQ.ACTION_RECORD_WORDS),
        "LANE_RECORD_WORDS": str(WQ.LANE_RECORD_WORDS),
        "TRANSIT_POISON": "0xD15EA5E1",
        "TERMINAL_POISON": "0xD15EA5E2",
        "BUFFER_POISON": "0xD15EA5E3",
        "UNUSED_POISON": "0xD15EA5EF",
    }
    for name, value in expected.items():
        assert f"const {name}:" in pe
        assert f"= {value};" in pe

    assert "validate_header()" in pe
    assert "validate_stage_ranges()" in pe
    assert "validate_actions_and_poison()" in pe
    assert "arena[word] != UNUSED_POISON" in pe
    assert "arena[buffer_i16 + buffer_word] != BUFFER_POISON" in pe
    assert "expected_storage_poison(storage_kind)" in pe


def test_resources_are_disjoint_and_every_stage_uses_real_all_pe_barrier() -> None:
    layout = (EXPERIMENT / "layout.csl").read_text(encoding="utf-8")
    pe = (EXPERIMENT / "pe.csl").read_text(encoding="utf-8")

    for task_id in range(14, 21):
        assert f"@get_local_task_id({task_id})" in layout
    assert "@get_input_queue(3)" in pe
    assert "@get_input_queue(4)" in pe
    assert "@get_output_queue(3)" in pe
    assert "@get_output_queue(4)" in pe
    assert "@get_dsr(dsr_dest, 2)" in pe
    assert "@get_dsr(dsr_src1, 2)" in pe
    assert "@get_dsr(dsr_dest, 3)" in pe
    assert "@get_dsr(dsr_src1, 3)" in pe
    assert ".queues = [1]u16{2}" in pe
    assert ".dest_dsr_ids = [1]u16{1}" in pe
    assert ".src0_dsr_ids = [1]u16{1}" in pe
    assert ".src1_dsr_ids = [1]u16{1}" in pe

    assert "third_party/cerebras_allreduce/layout.csl" in layout
    assert "third_party/cerebras_allreduce/pe.csl" in pe
    assert "barrier_value[0] = 1.0;" in pe
    assert "reduce_mod.allreduce(" in pe
    assert "reduce_mod.TYPE_BINARY_OP.ADD" in pe
    assert "if (barrier_value[0] != 3.0)" in pe
    callback = pe.split("fn advance_after_all_pe_barrier() void {", 1)[1]
    callback = callback.split("const reduce_mod =", 1)[0]
    assert "stage_index += 1;" in callback
    assert "start_stage();" in callback


def test_trace_slots_are_logical_and_independent_of_async_completion_order() -> None:
    pe = (EXPERIMENT / "pe.csl").read_text(encoding="utf-8")

    assert "fn trace_base_for_stage" in pe
    assert "fn send_trace_slot" in pe
    assert "fn receive_trace_slot" in pe
    assert "fn barrier_enter_trace_slot" in pe
    assert "fn barrier_done_trace_slot" in pe
    assert "trace_slot(" in pe
    assert "trace_count +=" not in pe
    assert "expected_trace_events() - 1" in pe


def test_image_bundle_has_exact_fixed_capacity_status_trace_and_terminal() -> None:
    fixture = WQ.minimal_causal_line_fixture()
    bundle = EMIT.build_line_image_bundle(fixture)
    replay = WQ.replay_causal_line_program(
        WQ.lower_causal_line(fixture),
    )

    assert bundle.rank_count == 3
    assert bundle.device_program_sha256 == WQ.FROZEN_CAUSAL_LINE_DEVICE_SHA256
    assert bundle.stage_count == 2
    assert bundle.operation_count == 2
    assert bundle.logical_contract.allowed_root_sources == (
        WQ.LogicalValueBinding(0, fixture.value_token, 0, 2),
    )
    assert bundle.logical_contract.required_terminal_destinations == (
        WQ.LogicalValueBinding(2, fixture.value_token, 0, 2),
    )
    assert [rank.encoded_program_words for rank in bundle.ranks] == [
        42,
        56,
        42,
    ]
    assert all(
        len(rank.program_upload_words) == EMIT.PROGRAM_WORD_CAPACITY
        for rank in bundle.ranks
    )
    assert all(
        set(rank.program_upload_words[rank.encoded_program_words :])
        == {WQ.UNUSED_POISON}
        for rank in bundle.ranks
    )
    assert all(
        len(rank.initial_arena_words) == EMIT.ARENA_WORD_CAPACITY
        for rank in bundle.ranks
    )
    assert all(
        len(rank.validation_status_words) == EMIT.STATUS_WORD_CAPACITY
        for rank in bundle.ranks
    )
    assert all(
        len(rank.final_status_words) == EMIT.STATUS_WORD_CAPACITY
        for rank in bundle.ranks
    )
    assert all(
        len(rank.final_trace_words) == EMIT.TRACE_WORD_CAPACITY for rank in bundle.ranks
    )
    assert bundle.ranks[2].initial_arena_words[:2] == (WQ.TERMINAL_POISON,) * 2
    assert bundle.ranks[2].final_arena_words[:2] == fixture.input_words

    for rank, image in enumerate(bundle.ranks):
        events = replay.trace_by_rank[rank]
        expected_trace = tuple(
            word
            for event in events
            for word in (
                int(event.kind),
                event.rank,
                event.stage_index,
                event.operation_token,
            )
        )
        assert image.final_trace_words[: len(expected_trace)] == expected_trace
        assert set(image.final_trace_words[len(expected_trace) :]) <= {0}
        assert image.final_status_words[0] == 1
        assert image.final_status_words[1] == rank
        assert image.final_status_words[2] == 0
        assert image.final_status_words[3] == 2
        assert image.final_status_words[6] == 2
        assert image.final_status_words[8] == len(events)
        assert image.validation_status_words[0] == 3


def test_authoritative_image_builder_rejects_custom_valid_fixture() -> None:
    fixture = WQ.minimal_causal_line_fixture()
    custom = replace(
        fixture,
        input_words=(fixture.input_words[0] ^ 1, fixture.input_words[1]),
    )
    with pytest.raises(EMIT.SourcePackageError, match="frozen minimal fixture"):
        EMIT.build_line_image_bundle(custom)


def test_emitter_uses_only_authoritative_verification_and_replay() -> None:
    source = (EXPERIMENT / "emit_line_image.py").read_text(encoding="utf-8")
    assert "verify_causal_line_program(device)" in source
    assert "replay_causal_line_program(device)" in source
    assert "verify_device_program" not in source
    assert "replay_device_program" not in source


def test_emitter_materializes_checked_vendor_and_canonical_images(
    tmp_path: Path,
) -> None:
    output = tmp_path / "line-source-package"
    emitted = EMIT.emit_source_package(output)

    assert emitted.root == output
    assert _sha256(output / "manifest.json") == emitted.manifest_sha256
    assert (output / "layout.csl").read_bytes() == (
        EXPERIMENT / "layout.csl"
    ).read_bytes()
    assert (output / "pe.csl").read_bytes() == (EXPERIMENT / "pe.csl").read_bytes()
    for name, digest in EMIT.VENDORED_ALLREDUCE_SHA256.items():
        assert _sha256(output / "third_party/cerebras_allreduce" / name) == digest

    image_json = json.loads((output / "line-image.json").read_text())
    assert image_json["schema"] == EMIT.IMAGE_SCHEMA
    assert image_json["image_sha256"] == emitted.image_sha256
    assert image_json["device_program_sha256"] == (WQ.FROZEN_CAUSAL_LINE_DEVICE_SHA256)
    assert emitted.device_program_sha256 == WQ.FROZEN_CAUSAL_LINE_DEVICE_SHA256
    assert image_json["logical_contract"]["allowed_root_sources"] == [
        {
            "rank": 0,
            "value_token": 1,
            "local_word_offset": 0,
            "word_count": 2,
        }
    ]
    assert image_json["logical_contract"]["required_terminal_destinations"] == [
        {
            "rank": 2,
            "value_token": 1,
            "local_word_offset": 0,
            "word_count": 2,
        }
    ]
    assert image_json["abi"]["wire"] == "little-endian u32"
    assert "parsed unsigned u32 scalars" in image_json["abi"]["transduction"]
    compile_request = json.loads((output / "compile-request.json").read_text())
    assert compile_request["execution_authorized"] is False
    assert compile_request["argv"][0] == "cslc"
    assert "--arch=wse3" in compile_request["argv"]

    for rank in range(3):
        rank_dir = output / "images" / f"rank-{rank}"
        assert len(_unpack_u32(rank_dir / "program.bin")) == 64
        assert len(_unpack_u32(rank_dir / "arena-initial.bin")) == 8
        assert len(_unpack_u32(rank_dir / "status-validation-expected.bin")) == 16
        assert len(_unpack_u32(rank_dir / "arena-final-expected.bin")) == 8
        assert len(_unpack_u32(rank_dir / "status-final-expected.bin")) == 16
        assert len(_unpack_u32(rank_dir / "trace-final-expected.bin")) == 128

    with pytest.raises(FileExistsError):
        EMIT.emit_source_package(output)


def test_run_plan_is_exact_and_launcher_is_unconditionally_disabled() -> None:
    plan = RUN.build_line_run_plan()
    assert plan.rectangle == RUN.SdkRectangleContract()
    assert [(item.direction, item.symbol) for item in plan.uploads] == [
        ("h2d", "program"),
        ("h2d", "arena"),
    ]
    program_upload = plan.uploads[0]
    assert program_upload.local_words == 64
    assert program_upload.colmajor_words[0:3] == (WQ.ABI_MAGIC,) * 3
    assert program_upload.colmajor_words[6:9] == (0, 1, 2)
    assert [launch.entrypoint for launch in plan.launches] == [
        "reset_and_validate",
        "run_program",
    ]
    assert [item.symbol for item in plan.final_readbacks] == [
        "arena",
        "status",
        "trace",
        "program",
    ]
    final_program_readback = plan.final_readbacks[-1]
    assert final_program_readback.direction == "d2h-exact"
    assert final_program_readback.local_words == program_upload.local_words
    assert final_program_readback.colmajor_words == program_upload.colmajor_words
    steps: list[tuple[str, str, str]] = []
    for contract in plan.u0_transaction:
        if isinstance(contract, RUN.TransferContract):
            steps.append((contract.phase, contract.direction, contract.symbol))
        elif isinstance(contract, RUN.LaunchContract):
            steps.append((contract.phase, "launch", contract.entrypoint))
        else:
            assert isinstance(contract, RUN.StopContract)
            assert contract.always is True
            steps.append((contract.phase, contract.operation, "always"))
    assert steps == [
        ("upload", "h2d", "program"),
        ("upload", "h2d", "arena"),
        ("pre-validation-readback", "d2h-exact", "program"),
        ("pre-validation-readback", "d2h-exact", "arena"),
        ("device-precheck", "launch", "reset_and_validate"),
        ("post-validation-readback", "d2h-exact", "status"),
        ("post-validation-readback", "d2h-exact", "program"),
        ("post-validation-readback", "d2h-exact", "arena"),
        ("causal-line", "launch", "run_program"),
        ("final-readback", "d2h-exact", "arena"),
        ("final-readback", "d2h-exact", "status"),
        ("final-readback", "d2h-exact", "trace"),
        ("final-readback", "d2h-exact", "program"),
        ("cleanup", "stop", "always"),
    ]
    assert len(plan.u0_transaction) == 14
    source = (EXPERIMENT / "run_line.py").read_text(encoding="utf-8")
    assert "SdkRuntime(" not in source
    assert "cerebras.sdk.runtime" not in source
    with pytest.raises(RUN.LaunchDisabledError, match="launch is disabled"):
        RUN.launch_line(Path("untrusted-compile-output"))


def test_candidate_document_records_unresolved_compile_questions() -> None:
    document = (EXPERIMENT / "CSL_COMPILE_CANDIDATE.md").read_text(encoding="utf-8")
    assert "source contract only; not compiled and not launched" in document
    assert "content-addressed SDK 2.10 compile" in document
    assert "audit before launch is implemented" in document
    assert "Unresolved compiler/runtime questions" in document
    assert "do **not** assert compiler acceptance" in document
