"""Fail-closed package tests for the descriptor-driven CSL candidates."""

from __future__ import annotations

import hashlib
import importlib
import json
import re
import struct
from pathlib import Path

import pytest

API = importlib.import_module("experiments.016_generic_csl_backend.descriptor_2d_v2")
CANDIDATE = importlib.import_module(
    "experiments.016_generic_csl_backend.descriptor_2d_v2.csl_candidate_v1.candidate"
)
EXPECTED = {
    "line": (3, 1, 1),
    "branch": (2, 2, 2),
    "congested": (3, 1, 3),
}
VENDORED_FILES = {
    "third_party/cerebras_allreduce/layout.csl",
    "third_party/cerebras_allreduce/pe.csl",
    "third_party/cerebras_allreduce/LICENSE",
    "third_party/cerebras_allreduce/NOTICE",
}


def _replay(fixture):
    return API.replay_descriptor_program_v2(
        fixture.binding,
        logical_schedule=fixture.logical_schedule,
        abstract_profile=fixture.abstract_profile,
        device_profile=fixture.device_profile,
        image_contract=fixture.image_contract,
        device_schedule=fixture.device_schedule,
        execution_contract=fixture.execution_contract,
    )


def _u32(payload: bytes) -> tuple[int, ...]:
    assert len(payload) % 4 == 0
    return struct.unpack(f"<{len(payload) // 4}I", payload)


def _snapshot(root: Path) -> dict[str, bytes]:
    return {
        path.relative_to(root).as_posix(): path.read_bytes()
        for path in sorted(root.rglob("*"))
        if path.is_file()
    }


def _logical_trace_words(program, rank: int) -> tuple[int, ...]:
    words: list[int] = []

    def event(kind: int, stage_index: int, operation_token: int = 0) -> None:
        words.extend((kind, rank, stage_index, operation_token))

    image = program.image
    for stage_index, stage in enumerate(image.stages):
        event(1, stage_index)
        sends = image.send_actions[
            stage.send_begin : stage.send_begin + stage.send_count
        ]
        for action in sends:
            event(2, stage_index, action.operation_token)
            event(3, stage_index, action.operation_token)
        event(4, stage_index)
        receives = image.receive_actions[
            stage.receive_begin : stage.receive_begin + stage.receive_count
        ]
        for action in receives:
            event(5, stage_index, action.operation_token)
            event(6, stage_index, action.operation_token)
        event(7, stage_index)
        event(8, stage_index)
        event(9, stage_index)
    event(10, len(image.stages))
    return tuple(words)


def test_layout_source_pin_is_resolved_and_exact():
    expected = "ffc91c8e54337530dd50a3c6eecf4bb6bcc35b32bd45c7bb7016e9549dd4ed1c"
    assert CANDIDATE.LAYOUT_SHA256 == expected
    assert re.fullmatch(r"[0-9a-f]{64}", CANDIDATE.LAYOUT_SHA256)
    assert "__" not in CANDIDATE.LAYOUT_SHA256
    assert hashlib.sha256(CANDIDATE.LAYOUT_PATH.read_bytes()).hexdigest() == expected


def test_base_pe_source_pin_tracks_sdk_2_10_identifier_repair():
    expected = "2459bbd673c39ba5baa71aa1a5ef33f643cc1935d1e3bd430a07423e45486662"
    assert CANDIDATE.BASE_PE_SHA256 == expected
    assert re.fullmatch(r"[0-9a-f]{64}", CANDIDATE.BASE_PE_SHA256)
    assert hashlib.sha256(CANDIDATE.BASE_PE_PATH.read_bytes()).hexdigest() == expected


@pytest.mark.parametrize("kind", EXPECTED)
def test_payloads_are_deterministic_exact_and_non_authorizing(kind):
    width, height, fixture_id = EXPECTED[kind]
    fixture = API.build_conformance_fixture_v2(kind)
    replay = _replay(fixture)
    first = CANDIDATE.build_candidate_payloads(kind)
    second = CANDIDATE.build_candidate_payloads(kind)
    assert first == second
    pe = first["pe.csl"].decode("ascii")
    pe_code = "\n".join(line.split("//", 1)[0] for line in pe.splitlines())
    assert pe.count("const action_direction: u32") == 3
    assert re.search(r"\bdirection\b", pe_code) is None
    assert len(re.findall(r"\baction_direction\b", pe_code)) == 13

    expected_files = {
        "layout.csl",
        "pe.csl",
        "compile-request.json",
        "candidate.json",
        "manifest.json",
        *VENDORED_FILES,
    }
    for rank in range(width * height):
        prefix = f"images/rank-{rank}"
        expected_files.update(
            {
                f"{prefix}/program.bin",
                f"{prefix}/arena-initial.bin",
                f"{prefix}/status-validation-expected.bin",
                f"{prefix}/arena-final-expected.bin",
                f"{prefix}/status-final-expected.bin",
                f"{prefix}/trace-final-expected.bin",
            }
        )
    assert set(first) == expected_files

    request = json.loads(first["compile-request.json"])
    assert request["argv"] == [
        "cslc",
        "./layout.csl",
        "--arch=wse3",
        f"--fabric-dims={width + 7},{height + 2}",
        "--fabric-offsets=4,1",
        (
            f"--params=width:{width},height:{height},"
            f"FIXTURE_ID:{fixture_id},REDUCE_COLOR_ID:8"
        ),
        "--memcpy",
        "--channels=1",
        "--width-west-buf=0",
        "--width-east-buf=0",
        "-o",
        "out",
        "--out-routes",
    ]
    for field in (
        "compile_execution_authorized",
        "simulator_launch_authorized",
        "wse_launch_authorized",
        "performance_claim_authorized",
    ):
        assert request[field] is False

    candidate = json.loads(first["candidate.json"])
    assert candidate["claims"] == {
        "compiler_acceptance": False,
        "compiler_binding_verified": False,
        "csl_source_emitted": True,
        "cslc_invoked": False,
        "fabric_simulator_executed": False,
        "performance_claim_eligible": False,
        "simulator_launch_eligible": False,
        "wse_hardware_executed": False,
    }
    binding = fixture.binding
    assert candidate["authority"] == {
        "logical_schedule_sha256": binding.logical_schedule_sha256,
        "abstract_profile_sha256": binding.abstract_profile_sha256,
        "device_profile_sha256": binding.device_profile_sha256,
        "image_contract_sha256": binding.image_contract_sha256,
        "device_schedule_sha256": binding.device_schedule_sha256,
        "execution_contract_sha256": binding.execution_contract_sha256,
        "binding_sha256": API.program_binding_sha256(binding),
        "device_program_sha256": binding.device_program_sha256,
    }

    manifest = json.loads(first["manifest.json"])
    assert manifest["compiler_acceptance"] is False
    assert manifest["simulator_launch_eligible"] is False
    assert manifest["performance_claim_eligible"] is False
    assert manifest["binding_sha256"] == API.program_binding_sha256(binding)
    assert manifest["device_program_sha256"] == binding.device_program_sha256
    listed = manifest["files"]
    assert [item["path"] for item in listed] == sorted(
        expected_files - {"manifest.json"}
    )
    for item in listed:
        assert hashlib.sha256(first[item["path"]]).hexdigest() == item["sha256"]

    for rank, program in enumerate(binding.device_program.pe_programs):
        expected_trace = _logical_trace_words(program, rank)
        replay_trace = tuple(
            value
            for event in replay.trace_by_rank[rank]
            for value in (
                int(event.kind),
                event.rank,
                event.stage_index,
                event.operation_token,
            )
        )
        assert replay_trace == expected_trace
        prefix = f"images/rank-{rank}"
        emitted_trace = _u32(first[f"{prefix}/trace-final-expected.bin"])
        assert emitted_trace[: len(expected_trace)] == expected_trace
        assert set(emitted_trace[len(expected_trace) :]) <= {0}
        assert (
            _u32(first[f"{prefix}/arena-final-expected.bin"])
            == (replay.final_arenas[rank])
        )
        status = _u32(first[f"{prefix}/status-final-expected.bin"])
        assert status[8] == len(expected_trace) // 4


@pytest.mark.parametrize("kind", EXPECTED)
def test_fresh_emission_verifies_and_second_emit_is_non_mutating(tmp_path, kind):
    root = tmp_path / kind
    package = CANDIDATE.emit_candidate_package(root, kind)
    report = CANDIDATE.verify_candidate_package(root, kind)
    assert package.root == report.root == root
    assert package.kind == report.kind == kind
    assert package.binding_sha256 == report.binding_sha256
    assert package.device_program_sha256 == report.device_program_sha256
    assert package.manifest_sha256 == report.manifest_sha256
    assert len(package.files) == report.file_count
    assert report.descriptor_program_verified
    assert report.host_replay_verified
    assert report.source_bytes_verified
    assert not report.compiler_binding_verified
    assert not report.fabric_simulator_executed
    assert not report.simulator_launch_eligible
    assert not report.performance_claim_eligible
    before = _snapshot(root)
    with pytest.raises(FileExistsError):
        CANDIDATE.emit_candidate_package(root, kind)
    assert _snapshot(root) == before


@pytest.mark.parametrize("kind", EXPECTED)
@pytest.mark.parametrize("mutation", ("byte", "extra", "missing"))
def test_verifier_rejects_changed_inventory_or_bytes(tmp_path, kind, mutation):
    root = tmp_path / kind
    CANDIDATE.emit_candidate_package(root, kind)
    if mutation == "byte":
        path = root / "layout.csl"
        payload = path.read_bytes()
        path.write_bytes(bytes((payload[0] ^ 1,)) + payload[1:])
        match = "bytes differ"
    elif mutation == "extra":
        (root / "unexpected.bin").write_bytes(b"unexpected")
        match = "inventory differs"
    else:
        (root / "manifest.json").unlink()
        match = "inventory differs"
    with pytest.raises(CANDIDATE.CandidateError, match=match):
        CANDIDATE.verify_candidate_package(root, kind)


@pytest.mark.parametrize("kind", EXPECTED)
def test_verifier_rejects_symlink_replacement_where_supported(tmp_path, kind):
    root = tmp_path / kind
    CANDIDATE.emit_candidate_package(root, kind)
    path = root / "layout.csl"
    outside = tmp_path / f"{kind}-outside-layout.csl"
    outside.write_bytes(path.read_bytes())
    path.unlink()
    try:
        path.symlink_to(outside)
    except (OSError, NotImplementedError) as error:
        pytest.skip(f"symlink creation is unavailable: {error}")
    with pytest.raises(CANDIDATE.CandidateError, match="symlink"):
        CANDIDATE.verify_candidate_package(root, kind)


def test_invalid_kind_and_missing_parent_fail_without_output(tmp_path):
    with pytest.raises(CANDIDATE.CandidateError, match="kind must be"):
        CANDIDATE.build_candidate_payloads("invalid")
    invalid_root = tmp_path / "invalid"
    with pytest.raises(CANDIDATE.CandidateError, match="kind must be"):
        CANDIDATE.emit_candidate_package(invalid_root, "invalid")
    assert not invalid_root.exists()
    missing_parent_root = tmp_path / "missing" / "line"
    with pytest.raises(NotADirectoryError):
        CANDIDATE.emit_candidate_package(missing_parent_root, "line")
    assert not missing_parent_root.exists()


def test_candidate_source_uses_native_replay_and_has_no_execution_imports():
    source = Path(CANDIDATE.__file__).read_text(encoding="utf-8")
    assert "replay_descriptor_program_v2" in source
    assert "replay_device_program" not in source
    assert "subprocess" not in source
    assert "cerebras.sdk" not in source
