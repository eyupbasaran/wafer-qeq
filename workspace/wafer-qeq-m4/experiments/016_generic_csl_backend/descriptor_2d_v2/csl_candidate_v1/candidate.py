"""Deterministic, fail-closed CSL candidates for three frozen v2 fixtures.

This module emits source and upload/readback images.  It does not invoke
``cslc``, import the Cerebras runtime, launch Fabric Simulator, or authorize a
performance claim.
"""

from __future__ import annotations

from dataclasses import dataclass
import hashlib
import json
import os
from pathlib import Path
import struct
from typing import Any

from ...abi import (
    UNUSED_POISON,
    DeviceProgram,
    encode_program_bytes,
    encode_program_words,
)
from ...emit_line_image import (
    VENDORED_ALLREDUCE_DIR,
    VENDORED_ALLREDUCE_SHA256,
)
from ..conformance import (
    CONFORMANCE_KINDS,
    ConformanceFixtureV2,
    build_conformance_fixture_v2,
)
from ..model import program_binding_sha256
from ..verify import (
    replay_descriptor_program_v2,
    verify_descriptor_program_v2,
)


CANDIDATE_KINDS = CONFORMANCE_KINDS
CANDIDATE_SCHEMA = "waferqeq.experiment016.descriptor-2d-v2.csl-candidate.v1"
MANIFEST_SCHEMA = "waferqeq.experiment016.descriptor-2d-v2.csl-candidate-manifest.v1"
COMPILE_REQUEST_SCHEMA = "waferqeq.experiment016.descriptor-2d-v2.compile-request.v1"
BASE_PE_SHA256 = "2459bbd673c39ba5baa71aa1a5ef33f643cc1935d1e3bd430a07423e45486662"
LAYOUT_SHA256 = "ffc91c8e54337530dd50a3c6eecf4bb6bcc35b32bd45c7bb7016e9549dd4ed1c"
FIXTURE_IDS = {"line": 1, "branch": 2, "congested": 3}
STATUS_WORD_CAPACITY = 16
TRACE_EVENT_WORDS = 4
COMPLETION_OK = 1
COMPLETION_VALIDATED = 3
PHASE_IDLE = 0
PHASE_DONE = 3
UPLOAD_TRANSDUCTION = (
    "canonical LE-u32 bytes -> parsed unsigned u32 scalars -> "
    "SDK MEMCPY_32BIT COL_MAJOR upload"
)
CANDIDATE_NONCLAIMS = (
    "no cslc invocation was performed",
    "no compiler acceptance or compiler receipt was established",
    "no Fabric Simulator execution was performed",
    "no WSE hardware execution was performed",
    "no cycle, throughput, scaling, or performance claim is authorized",
)

HERE = Path(__file__).resolve().parent
EXPERIMENT_DIR = HERE.parents[1]
BASE_PE_PATH = EXPERIMENT_DIR / "pe.csl"
LAYOUT_PATH = HERE / "layout.csl"


class CandidateError(RuntimeError):
    """A candidate could not be constructed or verified exactly."""


@dataclass(frozen=True, slots=True)
class CandidatePackage:
    """Content-addressed facts for one freshly emitted package."""

    root: Path
    kind: str
    binding_sha256: str
    device_program_sha256: str
    manifest_sha256: str
    files: tuple[tuple[str, str], ...]


@dataclass(frozen=True, slots=True)
class CandidateVerification:
    """Fail-closed host verification without elevated execution claims."""

    root: Path
    kind: str
    binding_sha256: str
    device_program_sha256: str
    manifest_sha256: str
    file_count: int
    descriptor_program_verified: bool
    host_replay_verified: bool
    source_bytes_verified: bool
    compiler_binding_verified: bool = False
    fabric_simulator_executed: bool = False
    simulator_launch_eligible: bool = False
    performance_claim_eligible: bool = False


@dataclass(frozen=True, slots=True)
class _CandidateFacts:
    fixture: ConformanceFixtureV2
    device: DeviceProgram
    binding_sha256: str
    width: int
    height: int
    fixture_id: int
    program_word_capacity: int
    arena_word_capacity: int
    trace_event_capacity: int
    max_stages: int
    max_actions_per_stream: int
    max_lanes_per_stream: int
    max_payload_words: int


def _sha256(payload: bytes) -> str:
    return hashlib.sha256(payload).hexdigest()


def _json_bytes(value: object) -> bytes:
    return (
        json.dumps(value, indent=2, sort_keys=True, ensure_ascii=True) + "\n"
    ).encode("ascii")


def _u32_bytes(words: tuple[int, ...]) -> bytes:
    return struct.pack(f"<{len(words)}I", *words)


def _fixture_facts(kind: str) -> _CandidateFacts:
    if kind not in CANDIDATE_KINDS:
        raise CandidateError(f"kind must be one of {CANDIDATE_KINDS}")
    fixture = build_conformance_fixture_v2(kind)
    binding = fixture.binding
    report = verify_descriptor_program_v2(
        binding,
        logical_schedule=fixture.logical_schedule,
        abstract_profile=fixture.abstract_profile,
        device_profile=fixture.device_profile,
        image_contract=fixture.image_contract,
        device_schedule=fixture.device_schedule,
        execution_contract=fixture.execution_contract,
    )
    if any(
        (
            report.compiler_binding_verified,
            report.fabric_simulator_executed,
            report.simulator_launch_eligible,
            report.performance_claim_eligible,
        )
    ):
        raise CandidateError("host authority unexpectedly elevated a claim")
    device = binding.device_program
    limits = device.limits
    program_capacity = max(
        len(encode_program_words(program.image)) for program in device.pe_programs
    )
    if program_capacity > (1 << 15) - 1:
        raise CandidateError("program capacity exceeds the CSL i16 envelope")
    return _CandidateFacts(
        fixture=fixture,
        device=device,
        binding_sha256=program_binding_sha256(binding),
        width=device.mesh_width,
        height=device.mesh_height,
        fixture_id=FIXTURE_IDS[kind],
        program_word_capacity=program_capacity,
        arena_word_capacity=limits.arena_words,
        trace_event_capacity=limits.max_trace_events,
        max_stages=limits.max_stages,
        max_actions_per_stream=max(
            limits.max_send_actions_per_pe,
            limits.max_receive_actions_per_pe,
        ),
        max_lanes_per_stream=max(
            limits.max_send_lanes_per_pe,
            limits.max_receive_lanes_per_pe,
        ),
        max_payload_words=limits.max_payload_words,
    )


def _replace_once(source: str, old: str, new: str, *, label: str) -> str:
    count = source.count(old)
    if count != 1:
        raise CandidateError(
            f"base PE transform {label!r} expected once, observed {count}"
        )
    return source.replace(old, new, 1)


def _checked_source(path: Path, expected_sha256: str, *, label: str) -> bytes:
    if not path.is_file() or path.is_symlink():
        raise CandidateError(f"{label} is not a regular file")
    payload = path.read_bytes()
    observed = _sha256(payload)
    if observed != expected_sha256:
        raise CandidateError(
            f"{label} SHA-256 differs: expected {expected_sha256}, observed {observed}"
        )
    return payload


def _render_pe(facts: _CandidateFacts) -> bytes:
    source = _checked_source(
        BASE_PE_PATH,
        BASE_PE_SHA256,
        label="frozen Experiment016 base PE",
    ).decode("ascii")
    source = _replace_once(
        source,
        """// Experiment016 generic descriptor interpreter for one 3x1 causal line.
//
// IMPORTANT: this is an SDK-2.10-facing source candidate, not a compiler-
// accepted artifact.  Syntax and resource use are patterned after the
// hand-written Experiment006 kernels and its vendored SDK 2.10 all-reduce.
// A trusted cslc audit is still required before any launch wrapper may run it.
""",
        """// Experiment016 descriptor-driven 2D generic interpreter candidate v1.
//
// IMPORTANT: emitting this SDK-2.10-facing source is not compiler acceptance.
// Its resource and route syntax is patterned after Experiment006 sources.
// A trusted compile audit is required before any simulator launch decision.
""",
        label="header",
    )
    source = _replace_once(
        source,
        """param c_receive_west: color;
param c_send_east: color;
param c_receive_east: color;
param c_send_west: color;
""",
        """param c_receive_west: color;
param c_send_east: color;
param c_receive_east: color;
param c_send_west: color;
param c_receive_south: color;
param c_send_north: color;
param c_receive_north: color;
param c_send_south: color;
""",
        label="color parameters",
    )
    source = _replace_once(
        source,
        """const PROGRAM_WORD_CAPACITY: i16 = 64;
const ARENA_WORD_CAPACITY: i16 = 8;
const STATUS_WORD_CAPACITY: i16 = 16;
const TRACE_EVENT_CAPACITY: i16 = 32;
""",
        f"""const PROGRAM_WORD_CAPACITY: i16 = {facts.program_word_capacity};
const ARENA_WORD_CAPACITY: i16 = {facts.arena_word_capacity};
const STATUS_WORD_CAPACITY: i16 = {STATUS_WORD_CAPACITY};
const TRACE_EVENT_CAPACITY: i16 = {facts.trace_event_capacity};
""",
        label="fixture capacities",
    )
    source = _replace_once(
        source,
        """const MAX_STAGES: u32 = 2;
const MAX_ACTIONS_PER_STREAM: u32 = 1;
const MAX_LANES_PER_STREAM: u32 = 1;
const MAX_PAYLOAD_WORDS: u32 = 16;
""",
        f"""const MAX_STAGES: u32 = {facts.max_stages};
const MAX_ACTIONS_PER_STREAM: u32 = {facts.max_actions_per_stream};
const MAX_LANES_PER_STREAM: u32 = {facts.max_lanes_per_stream};
const MAX_PAYLOAD_WORDS: u32 = {facts.max_payload_words};
""",
        label="fixture limits",
    )
    source = _replace_once(
        source,
        """const DIRECTION_EAST: u32 = 1;
const DIRECTION_WEST: u32 = 2;
""",
        """const DIRECTION_EAST: u32 = 1;
const DIRECTION_WEST: u32 = 2;
const DIRECTION_NORTH: u32 = 3;
const DIRECTION_SOUTH: u32 = 4;
""",
        label="direction constants",
    )
    source = _replace_once(
        source,
        """const iq_receive_west = @get_input_queue(3);
const iq_receive_east = @get_input_queue(4);
const oq_send_east = @get_output_queue(3);
const oq_send_west = @get_output_queue(4);
""",
        """const iq_receive_west = @get_input_queue(3);
const iq_receive_east = @get_input_queue(4);
const iq_receive_south = @get_input_queue(5);
const iq_receive_north = @get_input_queue(6);
const oq_send_east = @get_output_queue(3);
const oq_send_west = @get_output_queue(4);
const oq_send_north = @get_output_queue(5);
const oq_send_south = @get_output_queue(6);
""",
        label="four-direction queues",
    )
    source = _replace_once(
        source,
        """var fab_send_east = @get_dsd(fabout_dsd, .{
  .extent = 1, .output_queue = oq_send_east,
});
var fab_send_west = @get_dsd(fabout_dsd, .{
  .extent = 1, .output_queue = oq_send_west,
});
var fab_receive_west = @get_dsd(fabin_dsd, .{
  .extent = 1, .input_queue = iq_receive_west,
});
var fab_receive_east = @get_dsd(fabin_dsd, .{
  .extent = 1, .input_queue = iq_receive_east,
});
""",
        """var fab_send_east = @get_dsd(fabout_dsd, .{
  .extent = 1, .output_queue = oq_send_east,
});
var fab_send_west = @get_dsd(fabout_dsd, .{
  .extent = 1, .output_queue = oq_send_west,
});
var fab_send_north = @get_dsd(fabout_dsd, .{
  .extent = 1, .output_queue = oq_send_north,
});
var fab_send_south = @get_dsd(fabout_dsd, .{
  .extent = 1, .output_queue = oq_send_south,
});
var fab_receive_west = @get_dsd(fabin_dsd, .{
  .extent = 1, .input_queue = iq_receive_west,
});
var fab_receive_east = @get_dsd(fabin_dsd, .{
  .extent = 1, .input_queue = iq_receive_east,
});
var fab_receive_south = @get_dsd(fabin_dsd, .{
  .extent = 1, .input_queue = iq_receive_south,
});
var fab_receive_north = @get_dsd(fabin_dsd, .{
  .extent = 1, .input_queue = iq_receive_north,
});
""",
        label="four-direction fabric DSDs",
    )
    source = _replace_once(
        source,
        """  // The line engine supports both compile-time horizontal fabric DSDs.  The
  // selected one and its neighbor are entirely descriptor-driven at runtime.
  if (action_direction == DIRECTION_EAST) {
    if ((px >= width - 1) or (peer != @as(u32, rank + 1))) {
      errors |= ERROR_ACTION;
    }
  } else if (action_direction == DIRECTION_WEST) {
    if ((px <= 0) or (peer != @as(u32, rank - 1))) {
      errors |= ERROR_ACTION;
    }
  } else {
    errors |= ERROR_ACTION;
  }
""",
        """  // Direction and adjacent peer identity are descriptor-driven.  Positive
  // logical y is SOUTH, matching row-major rank = py * width + px.
  if (action_direction == DIRECTION_EAST) {
    if ((px >= width - 1) or (peer != @as(u32, rank + 1))) {
      errors |= ERROR_ACTION;
    }
  } else if (action_direction == DIRECTION_WEST) {
    if ((px <= 0) or (peer != @as(u32, rank - 1))) {
      errors |= ERROR_ACTION;
    }
  } else if (action_direction == DIRECTION_NORTH) {
    if ((py <= 0) or (peer != @as(u32, rank - width))) {
      errors |= ERROR_ACTION;
    }
  } else if (action_direction == DIRECTION_SOUTH) {
    if ((py >= height - 1) or (peer != @as(u32, rank + width))) {
      errors |= ERROR_ACTION;
    }
  } else {
    errors |= ERROR_ACTION;
  }
""",
        label="direction validation",
    )
    source = _replace_once(
        source,
        """  fab_send_east = @set_dsd_length(fab_send_east, words);
  fab_send_west = @set_dsd_length(fab_send_west, words);
""",
        """  fab_send_east = @set_dsd_length(fab_send_east, words);
  fab_send_west = @set_dsd_length(fab_send_west, words);
  fab_send_north = @set_dsd_length(fab_send_north, words);
  fab_send_south = @set_dsd_length(fab_send_south, words);
""",
        label="send DSD lengths",
    )
    source = _replace_once(
        source,
        """  fab_receive_west = @set_dsd_length(fab_receive_west, words);
  fab_receive_east = @set_dsd_length(fab_receive_east, words);
""",
        """  fab_receive_west = @set_dsd_length(fab_receive_west, words);
  fab_receive_east = @set_dsd_length(fab_receive_east, words);
  fab_receive_south = @set_dsd_length(fab_receive_south, words);
  fab_receive_north = @set_dsd_length(fab_receive_north, words);
""",
        label="receive DSD lengths",
    )
    source = _replace_once(
        source,
        """  if (action_direction == DIRECTION_EAST) {
    @load_to_dsr(dest_dsr_send, fab_send_east, .{
      .async = true, .activate = SEND_TASK, .ut_id = out_ut,
    });
  } else {
    @load_to_dsr(dest_dsr_send, fab_send_west, .{
      .async = true, .activate = SEND_TASK, .ut_id = out_ut,
    });
  }
""",
        """  if (action_direction == DIRECTION_EAST) {
    @load_to_dsr(dest_dsr_send, fab_send_east, .{
      .async = true, .activate = SEND_TASK, .ut_id = out_ut,
    });
  } else if (action_direction == DIRECTION_WEST) {
    @load_to_dsr(dest_dsr_send, fab_send_west, .{
      .async = true, .activate = SEND_TASK, .ut_id = out_ut,
    });
  } else if (action_direction == DIRECTION_NORTH) {
    @load_to_dsr(dest_dsr_send, fab_send_north, .{
      .async = true, .activate = SEND_TASK, .ut_id = out_ut,
    });
  } else {
    @load_to_dsr(dest_dsr_send, fab_send_south, .{
      .async = true, .activate = SEND_TASK, .ut_id = out_ut,
    });
  }
""",
        label="send dispatch",
    )
    source = _replace_once(
        source,
        """  if (action_direction == DIRECTION_WEST) {
    @load_to_dsr(src1_dsr_receive, fab_receive_west, .{
      .async = true, .activate = RECEIVE_TASK,
    });
  } else {
    @load_to_dsr(src1_dsr_receive, fab_receive_east, .{
      .async = true, .activate = RECEIVE_TASK,
    });
  }
""",
        """  if (action_direction == DIRECTION_WEST) {
    @load_to_dsr(src1_dsr_receive, fab_receive_west, .{
      .async = true, .activate = RECEIVE_TASK,
    });
  } else if (action_direction == DIRECTION_EAST) {
    @load_to_dsr(src1_dsr_receive, fab_receive_east, .{
      .async = true, .activate = RECEIVE_TASK,
    });
  } else if (action_direction == DIRECTION_NORTH) {
    @load_to_dsr(src1_dsr_receive, fab_receive_north, .{
      .async = true, .activate = RECEIVE_TASK,
    });
  } else {
    @load_to_dsr(src1_dsr_receive, fab_receive_south, .{
      .async = true, .activate = RECEIVE_TASK,
    });
  }
""",
        label="receive dispatch",
    )
    route_marker = (
        "// Horizontal route topology copied from the accepted Experiment006 pattern.\n"
    )
    if source.count(route_marker) != 1:
        raise CandidateError("base PE route suffix is not exact")
    source = source.split(route_marker, 1)[0] + _ROUTE_SUFFIX
    return source.encode("ascii")


_ROUTE_SUFFIX = """// Four-direction nearest-neighbor topology follows the
// accepted Experiment006 alternating-color pattern.
comptime {
  if (px == 0) {
    @set_local_color_config(c_send_east, .{
      .routes = .{ .rx = .{RAMP}, .tx = .{EAST} },
    });
  } else if (px == width - 1) {
    @set_local_color_config(c_receive_west, .{
      .routes = .{ .rx = .{WEST}, .tx = .{RAMP} },
    });
  } else {
    @set_local_color_config(c_receive_west, .{
      .routes = .{ .rx = .{WEST}, .tx = .{RAMP} },
    });
    @set_local_color_config(c_send_east, .{
      .routes = .{ .rx = .{RAMP}, .tx = .{EAST} },
    });
  }

  if (px == 0) {
    @set_local_color_config(c_receive_east, .{
      .routes = .{ .rx = .{EAST}, .tx = .{RAMP} },
    });
  } else if (px == width - 1) {
    @set_local_color_config(c_send_west, .{
      .routes = .{ .rx = .{RAMP}, .tx = .{WEST} },
    });
  } else {
    @set_local_color_config(c_receive_east, .{
      .routes = .{ .rx = .{EAST}, .tx = .{RAMP} },
    });
    @set_local_color_config(c_send_west, .{
      .routes = .{ .rx = .{RAMP}, .tx = .{WEST} },
    });
  }

  if (py == 0) {
    @set_local_color_config(c_receive_south, .{
      .routes = .{ .rx = .{SOUTH}, .tx = .{RAMP} },
    });
  } else if (py == height - 1) {
    @set_local_color_config(c_send_north, .{
      .routes = .{ .rx = .{RAMP}, .tx = .{NORTH} },
    });
  } else {
    @set_local_color_config(c_receive_south, .{
      .routes = .{ .rx = .{SOUTH}, .tx = .{RAMP} },
    });
    @set_local_color_config(c_send_north, .{
      .routes = .{ .rx = .{RAMP}, .tx = .{NORTH} },
    });
  }

  if (py == 0) {
    @set_local_color_config(c_send_south, .{
      .routes = .{ .rx = .{RAMP}, .tx = .{SOUTH} },
    });
  } else if (py == height - 1) {
    @set_local_color_config(c_receive_north, .{
      .routes = .{ .rx = .{NORTH}, .tx = .{RAMP} },
    });
  } else {
    @set_local_color_config(c_receive_north, .{
      .routes = .{ .rx = .{NORTH}, .tx = .{RAMP} },
    });
    @set_local_color_config(c_send_south, .{
      .routes = .{ .rx = .{RAMP}, .tx = .{SOUTH} },
    });
  }

  @initialize_queue(
      iq_receive_west, .{ .color = c_receive_west });
  @initialize_queue(
      iq_receive_east, .{ .color = c_receive_east });
  @initialize_queue(
      iq_receive_south, .{ .color = c_receive_south });
  @initialize_queue(
      iq_receive_north, .{ .color = c_receive_north });
  if (@is_arch("wse3")) {
    @initialize_queue(oq_send_east, .{ .color = c_send_east });
    @initialize_queue(oq_send_west, .{ .color = c_send_west });
    @initialize_queue(oq_send_north, .{ .color = c_send_north });
    @initialize_queue(oq_send_south, .{ .color = c_send_south });
  }
}
"""


def _checked_layout() -> bytes:
    return _checked_source(
        LAYOUT_PATH,
        LAYOUT_SHA256,
        label="descriptor 2D candidate layout",
    )


def _checked_vendor_payload(name: str) -> bytes:
    return _checked_source(
        VENDORED_ALLREDUCE_DIR / name,
        VENDORED_ALLREDUCE_SHA256[name],
        label=f"vendored all-reduce {name}",
    )


def _validation_status(rank: int, magic: int, tag: tuple[int, ...]) -> tuple[int, ...]:
    return (
        COMPLETION_VALIDATED,
        rank,
        0,
        0,
        0,
        0,
        0,
        0,
        0,
        magic,
        *tag,
        PHASE_IDLE,
        0,
    )


def _final_status(
    *,
    rank: int,
    stage_count: int,
    send_count: int,
    receive_count: int,
    trace_count: int,
    magic: int,
    tag: tuple[int, ...],
) -> tuple[int, ...]:
    return (
        COMPLETION_OK,
        rank,
        0,
        stage_count,
        send_count,
        receive_count,
        stage_count,
        0,
        trace_count,
        magic,
        *tag,
        PHASE_DONE,
        0,
    )


def _trace_words(events: tuple[Any, ...], capacity: int) -> tuple[int, ...]:
    words: list[int] = []
    for event in events:
        words.extend(
            (
                int(event.kind),
                event.rank,
                event.stage_index,
                event.operation_token,
            )
        )
    expected_words = capacity * TRACE_EVENT_WORDS
    if len(words) > expected_words:
        raise CandidateError("host replay exceeds the frozen trace capacity")
    words.extend([0] * (expected_words - len(words)))
    return tuple(words)


def _compile_argv(facts: _CandidateFacts) -> tuple[str, ...]:
    return (
        "cslc",
        "./layout.csl",
        "--arch=wse3",
        f"--fabric-dims={facts.width + 7},{facts.height + 2}",
        "--fabric-offsets=4,1",
        (
            f"--params=width:{facts.width},height:{facts.height},"
            f"FIXTURE_ID:{facts.fixture_id},REDUCE_COLOR_ID:8"
        ),
        "--memcpy",
        "--channels=1",
        "--width-west-buf=0",
        "--width-east-buf=0",
        "-o",
        "out",
        "--out-routes",
    )


def _candidate_metadata(
    kind: str,
    facts: _CandidateFacts,
    rank_records: list[dict[str, object]],
) -> bytes:
    binding = facts.fixture.binding
    payload = {
        "schema": CANDIDATE_SCHEMA,
        "kind": kind,
        "fixture_id": facts.fixture_id,
        "mesh": {"width": facts.width, "height": facts.height},
        "authority": {
            "logical_schedule_sha256": binding.logical_schedule_sha256,
            "abstract_profile_sha256": binding.abstract_profile_sha256,
            "device_profile_sha256": binding.device_profile_sha256,
            "image_contract_sha256": binding.image_contract_sha256,
            "device_schedule_sha256": binding.device_schedule_sha256,
            "execution_contract_sha256": binding.execution_contract_sha256,
            "binding_sha256": facts.binding_sha256,
            "device_program_sha256": binding.device_program_sha256,
        },
        "abi": {
            "wire": "little-endian u32",
            "sdk_upload": "MEMCPY_32BIT",
            "sdk_order": "COL_MAJOR",
            "transduction": UPLOAD_TRANSDUCTION,
        },
        "capacities": {
            "program_words_per_pe": facts.program_word_capacity,
            "arena_words_per_pe": facts.arena_word_capacity,
            "status_words_per_pe": STATUS_WORD_CAPACITY,
            "trace_events_per_pe": facts.trace_event_capacity,
            "trace_words_per_event": TRACE_EVENT_WORDS,
            "max_stages": facts.max_stages,
            "max_actions_per_stream": facts.max_actions_per_stream,
            "max_lanes_per_stream": facts.max_lanes_per_stream,
            "max_payload_words": facts.max_payload_words,
        },
        "rank_images": rank_records,
        "claims": {
            "csl_source_emitted": True,
            "cslc_invoked": False,
            "compiler_acceptance": False,
            "compiler_binding_verified": False,
            "fabric_simulator_executed": False,
            "simulator_launch_eligible": False,
            "wse_hardware_executed": False,
            "performance_claim_eligible": False,
        },
        "nonclaims": list(CANDIDATE_NONCLAIMS),
    }
    return _json_bytes(payload)


def _compile_request(kind: str, facts: _CandidateFacts) -> bytes:
    return _json_bytes(
        {
            "schema": COMPILE_REQUEST_SCHEMA,
            "kind": kind,
            "working_directory": ".",
            "argv": list(_compile_argv(facts)),
            "compile_execution_authorized": False,
            "simulator_launch_authorized": False,
            "wse_launch_authorized": False,
            "performance_claim_authorized": False,
            "required_next_gate": (
                "development-only SDK 2.10 compile observation and "
                "independent output audit"
            ),
        }
    )


def build_candidate_payloads(kind: str) -> dict[str, bytes]:
    """Build every expected package byte without writing or compiling."""

    facts = _fixture_facts(kind)
    fixture = facts.fixture
    device = facts.device
    replay = replay_descriptor_program_v2(
        fixture.binding,
        logical_schedule=fixture.logical_schedule,
        abstract_profile=fixture.abstract_profile,
        device_profile=fixture.device_profile,
        image_contract=fixture.image_contract,
        device_schedule=fixture.device_schedule,
        execution_contract=fixture.execution_contract,
    )
    payloads: dict[str, bytes] = {
        "layout.csl": _checked_layout(),
        "pe.csl": _render_pe(facts),
        "compile-request.json": _compile_request(kind, facts),
    }
    for name in sorted(VENDORED_ALLREDUCE_SHA256):
        payloads[f"third_party/cerebras_allreduce/{name}"] = _checked_vendor_payload(
            name
        )

    rank_records: list[dict[str, object]] = []
    for rank, program in enumerate(device.pe_programs):
        image = program.image
        encoded = encode_program_words(image)
        program_words = (
            *encoded,
            *([UNUSED_POISON] * (facts.program_word_capacity - len(encoded))),
        )
        trace_events = replay.trace_by_rank[rank]
        validation_status = _validation_status(
            rank,
            image.header.magic,
            image.header.program_tag,
        )
        final_status = _final_status(
            rank=rank,
            stage_count=image.header.stage_count,
            send_count=image.header.send_action_count,
            receive_count=image.header.receive_action_count,
            trace_count=len(trace_events),
            magic=image.header.magic,
            tag=image.header.program_tag,
        )
        if len(validation_status) != STATUS_WORD_CAPACITY:
            raise AssertionError("validation status width differs")
        if len(final_status) != STATUS_WORD_CAPACITY:
            raise AssertionError("final status width differs")
        prefix = f"images/rank-{rank}"
        payloads[f"{prefix}/program.bin"] = _u32_bytes(program_words)
        payloads[f"{prefix}/arena-initial.bin"] = _u32_bytes(program.initial_arena)
        payloads[f"{prefix}/status-validation-expected.bin"] = _u32_bytes(
            validation_status
        )
        payloads[f"{prefix}/arena-final-expected.bin"] = _u32_bytes(
            replay.final_arenas[rank]
        )
        payloads[f"{prefix}/status-final-expected.bin"] = _u32_bytes(final_status)
        payloads[f"{prefix}/trace-final-expected.bin"] = _u32_bytes(
            _trace_words(trace_events, facts.trace_event_capacity)
        )
        rank_records.append(
            {
                "rank": rank,
                "encoded_program_words": len(encoded),
                "program_upload_words": facts.program_word_capacity,
                "arena_words": len(program.initial_arena),
                "expected_trace_events": len(trace_events),
            }
        )

    payloads["candidate.json"] = _candidate_metadata(
        kind,
        facts,
        rank_records,
    )
    files = tuple(
        sorted((name, _sha256(payload)) for name, payload in payloads.items())
    )
    payloads["manifest.json"] = _json_bytes(
        {
            "schema": MANIFEST_SCHEMA,
            "kind": kind,
            "binding_sha256": facts.binding_sha256,
            "device_program_sha256": device.pe_programs[0].image.header.program_tag
            and facts.fixture.binding.device_program_sha256,
            "compiler_acceptance": False,
            "simulator_launch_eligible": False,
            "performance_claim_eligible": False,
            "files": [{"path": name, "sha256": digest} for name, digest in files],
        }
    )
    return payloads


def _expected_directories(files: set[str]) -> set[str]:
    directories = {"."}
    for name in files:
        parent = Path(name).parent
        while parent != Path("."):
            directories.add(parent.as_posix())
            parent = parent.parent
    return directories


def _inventory(root: Path) -> tuple[set[str], set[str]]:
    if root.is_symlink() or not root.is_dir():
        raise CandidateError("candidate root must be a regular directory")
    files: set[str] = set()
    directories = {"."}

    def visit(directory: Path) -> None:
        try:
            entries = sorted(os.scandir(directory), key=lambda item: item.name)
        except OSError as error:
            raise CandidateError("candidate inventory could not be read") from error
        for entry in entries:
            path = Path(entry.path)
            relative = path.relative_to(root).as_posix()
            if entry.is_symlink():
                raise CandidateError(f"candidate contains symlink: {relative}")
            if entry.is_dir(follow_symlinks=False):
                directories.add(relative)
                visit(path)
            elif entry.is_file(follow_symlinks=False):
                files.add(relative)
            else:
                raise CandidateError(
                    f"candidate contains non-regular entry: {relative}"
                )

    visit(root)
    return files, directories


def _verify_program_images(root: Path, facts: _CandidateFacts) -> None:
    for rank, program in enumerate(facts.device.pe_programs):
        encoded = encode_program_bytes(program.image)
        path = root / f"images/rank-{rank}/program.bin"
        observed = path.read_bytes()
        if len(observed) != facts.program_word_capacity * 4:
            raise CandidateError(f"rank {rank} program upload size differs")
        if observed[: len(encoded)] != encoded:
            raise CandidateError(f"rank {rank} encoded program differs")
        padding_words = facts.program_word_capacity - len(encoded) // 4
        if observed[len(encoded) :] != _u32_bytes((UNUSED_POISON,) * padding_words):
            raise CandidateError(f"rank {rank} program padding differs")


def verify_candidate_package(
    package_dir: str | Path,
    kind: str,
) -> CandidateVerification:
    """Rebuild and compare the complete package, rejecting any changed byte."""

    root = Path(package_dir)
    expected = build_candidate_payloads(kind)
    expected_files = set(expected)
    observed_files, observed_directories = _inventory(root)
    if observed_files != expected_files:
        raise CandidateError("candidate file inventory differs")
    if observed_directories != _expected_directories(expected_files):
        raise CandidateError("candidate directory inventory differs")
    for name, payload in sorted(expected.items()):
        path = root / name
        try:
            observed_size = path.stat().st_size
        except OSError as error:
            raise CandidateError(f"candidate file cannot be stated: {name}") from error
        if observed_size != len(payload):
            raise CandidateError(f"candidate file size differs: {name}")
        if path.read_bytes() != payload:
            raise CandidateError(f"candidate file bytes differ: {name}")

    facts = _fixture_facts(kind)
    _verify_program_images(root, facts)
    manifest = expected["manifest.json"]
    return CandidateVerification(
        root=root,
        kind=kind,
        binding_sha256=facts.binding_sha256,
        device_program_sha256=facts.fixture.binding.device_program_sha256,
        manifest_sha256=_sha256(manifest),
        file_count=len(expected),
        descriptor_program_verified=True,
        host_replay_verified=True,
        source_bytes_verified=True,
    )


def _write_fresh(path: Path, payload: bytes) -> None:
    if path.exists() or path.is_symlink():
        raise FileExistsError(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(payload)


def emit_candidate_package(
    output_dir: str | Path,
    kind: str,
) -> CandidatePackage:
    """Emit one fresh package and verify it before returning its facts."""

    root = Path(output_dir)
    if root.exists() or root.is_symlink():
        raise FileExistsError(root)
    if not root.parent.is_dir():
        raise NotADirectoryError(root.parent)
    payloads = build_candidate_payloads(kind)
    root.mkdir()
    for name, payload in sorted(payloads.items()):
        _write_fresh(root / name, payload)
    report = verify_candidate_package(root, kind)
    files = tuple(
        sorted((name, _sha256(payload)) for name, payload in payloads.items())
    )
    return CandidatePackage(
        root=root,
        kind=kind,
        binding_sha256=report.binding_sha256,
        device_program_sha256=report.device_program_sha256,
        manifest_sha256=report.manifest_sha256,
        files=files,
    )
