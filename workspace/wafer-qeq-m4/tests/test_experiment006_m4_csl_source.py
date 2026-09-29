from __future__ import annotations

import hashlib
from pathlib import Path
import re


REPO = Path(__file__).resolve().parents[1]
EXPERIMENT = REPO / "experiments" / "006_cho105_sparse_wse"
LAYOUT = EXPERIMENT / "layout_m4_sparse_multicast_v2.csl"
PE = EXPERIMENT / "pe_m4_sparse_multicast_v2.csl"
OLD_PE_SHA256 = "5d862603da42841788520a76c34a5efc0755e6fdbff846ef5acb9c6feb2c2012"
NEW_PE_SHA256 = "c1b3459769d9c957c50512870174596e82235eb233b93c0bc5c4468d4541a2b2"


def test_v2_layout_pins_accepted_resources_and_v2_pe() -> None:
    source = LAYOUT.read_text(encoding="utf-8")
    assert '"pe_m4_sparse_multicast_v2.csl"' in source
    assert "@comptime_assert(width == 15 and height == 7)" in source
    assert "@comptime_assert(N == 105)" in source
    assert "@comptime_assert(MAX_DEGREE == 66)" in source
    for task_id in (14, 15, 16, 17, 18, 19, 20):
        assert f"@get_local_task_id({task_id})" in source
    for memcpy_reserved in (21, 22, 23):
        assert f"@get_local_task_id({memcpy_reserved})" not in source
    for symbol in (
        "schedule_tag",
        "sparse_x_min_row",
        "sparse_x_max_row",
        "sparse_send_south_masks",
        "sparse_recv_from_north_masks",
        "sparse_send_north_masks",
        "sparse_recv_from_south_masks",
        "exchange_vector",
        "ap_local",
        "precheck_status",
        "status",
        "path_audit",
        "time_words",
        "exchange_time_words",
        "time_ref",
    ):
        assert f'@export_name("{symbol}"' in source
    assert '@export_name("reset_and_validate", fn(i16)void)' in source
    assert '@export_name("exchange_spmv_packed_exact", fn()void)' in source
    assert '@export_name("exchange_spmv_packed_sparse", fn()void)' in source


def test_v2_uses_one_arm_tagged_schedule_driven_state_machine() -> None:
    source = PE.read_text(encoding="utf-8")
    assert "const TAG_PACKED_EXACT: u32 = 0x50455831;" in source
    assert "const TAG_PACKED_SPARSE: u32 = 0x50535031;" in source
    assert "fn validate_inputs(selected_arm: i16) u32" in source
    assert "fn start_run(selected_arm: i16) void" in source
    assert (
        "fn exchange_spmv_packed_exact() void {\n"
        "  start_run(ARM_PACKED_EXACT);\n}"
    ) in source
    assert (
        "fn exchange_spmv_packed_sparse() void {\n"
        "  start_run(ARM_PACKED_SPARSE);\n}"
    ) in source
    # Arm selection is outside the exchange tasks; the tasks read only the
    # uploaded bounds and masks.
    task_region = source[
        source.index("task exchange_send_task")
        : source.index("task exchange_stage_task")
    ]
    assert "ARM_PACKED_EXACT" not in task_region
    assert "ARM_PACKED_SPARSE" not in task_region


def test_horizontal_sender_receiver_bounds_are_exactly_paired() -> None:
    source = PE.read_text(encoding="utf-8")
    assert "px < @as(i16, sparse_x_max_row[owner_column])" in source
    assert "px <= @as(i16, sparse_x_max_row[owner_column])" in source
    assert "px > @as(i16, sparse_x_min_row[owner_column])" in source
    assert "px >= @as(i16, sparse_x_min_row[owner_column])" in source
    assert "const owner_column: i16 = px - stage - 1;" in source
    assert "const owner_column: i16 = px + stage + 1;" in source


def test_dynamic_vertical_moves_are_nonzero_bounded_and_raw_bit_packed() -> None:
    source_bytes = PE.read_bytes()
    assert len(source_bytes) == 30_800
    assert hashlib.sha256(source_bytes).hexdigest() == NEW_PE_SHA256
    source = source_bytes.decode("utf-8")
    assert "var packed_send = @zeros([2 * width]u32);" in source
    assert "var packed_recv = @zeros([2 * width]u32);" in source
    assert "fn valid_batch_count(mask: u32) i16" in source
    assert "if (count <= 0)" in source
    assert "if (count > width)" in source
    assert "const words: u16 = @as(u16, 2 * count);" in source
    assert "@set_dsd_base_addr(mem_send_batch, base_ptr)" in source
    assert "@set_dsd_length(mem_send_batch, words)" in source
    assert "@set_dsd_length(mem_recv_batch, words)" in source
    assert "@set_dsd_length(fab_send_south_batch, words)" in source
    assert "@set_dsd_length(fab_send_north_batch, words)" in source
    assert "@set_dsd_length(fab_recv_north_batch, words)" in source
    assert "@set_dsd_length(fab_recv_south_batch, words)" in source
    assert "@bitcast(u32, exchange_vector[owner])" in source
    assert "@bitcast(f32, packed_recv[packed_index])" in source
    assert len(re.findall(r"\bpacked_index\b", source)) == 12
    executable = "\n".join(
        line for line in source.splitlines() if not line.lstrip().startswith("//")
    )
    assert re.search(r"\bpacked\b", executable) is None
    normalized = re.sub(r"\bpacked_index\b", "packed", source).encode("utf-8")
    assert len(normalized) == 30_728
    assert hashlib.sha256(normalized).hexdigest() == OLD_PE_SHA256

def test_send_receive_resources_and_pending_unpack_are_disjoint() -> None:
    source = PE.read_text(encoding="utf-8")
    assert "const dest_dsr_send = @get_dsr(dsr_dest, 2);" in source
    assert "const dest_dsr_recv = @get_dsr(dsr_dest, 3);" in source
    assert "const out_ut: ut_id = @get_ut_id(2);" in source
    for queue in range(3, 7):
        assert f"@get_input_queue({queue})" in source
        assert f"@get_output_queue({queue})" in source
    recv_task = source[
        source.index("task exchange_recv_task")
        : source.index("task exchange_stage_task")
    ]
    assert recv_task.index("consume_pending_receive();") < recv_task.index(
        "if (phase == PHASE_ROW)"
    )
    assert "if (receive_pending)" in source


def test_precheck_stage_audit_common_spmv_and_timer_free_path_are_explicit() -> None:
    source = PE.read_text(encoding="utf-8")
    assert "fn reset_and_validate(selected_arm: i16) void" in source
    assert "if (phase != PHASE_IDLE)" in source
    assert "fn fused_sparse_spmv() void" in source
    assert "ap_s += value * exchange_vector[column];" in source
    assert "ap_t += value * exchange_vector[N + column];" in source
    assert "path_audit[15] += 1;" in source
    assert "path_audit[1] += 1;" in source
    assert "path_audit[2] += 1;" in source
    assert "if (timing_enabled)" in source
    assert "timing_enabled = true;" in source
    assert "path_audit[11] != 0" in source
    assert "path_audit[12] != 0" in source
    assert "path_audit[13] != 0" in source
    assert "path_audit[14] != 0" in source


def test_v2_fail_closed_timing_and_completion_guards_are_explicit() -> None:
    source = PE.read_text(encoding='utf-8')
    assert 'timing_enabled = false;' in source
    assert 'path_audit[1] != @as(u32, width - 1)' in source
    assert 'path_audit[2] != @as(u32, height - 1)' in source
    assert 'path_audit[15] != 1' in source
    assert 'if ((phase != PHASE_IDLE) or (!timing_enabled))' in source


def test_v1_is_explicitly_rejected_before_any_execution() -> None:
    ledger = (EXPERIMENT / "M4_IMPLEMENTATION_LEDGER.md").read_text(
        encoding="utf-8"
    )
    assert "Draft v1 — rejected before compilation" in ledger
    assert "deadlock-class defect" in ledger
    assert "must never be compiled" in ledger
    assert "Candidate v2 — awaiting WSE-3 compilation" in ledger
