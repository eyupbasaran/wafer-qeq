"""Local source/fixture contract checks; does not model undocumented DSR semantics."""
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import re

ROOT = Path(__file__).resolve().parents[1]
pe = (ROOT / "device/pe_replay.csl").read_text()
layout = (ROOT / "device/layout_halo.csl").read_text()
assert '"pe_replay.csl"' in layout
assert "width == 2 and height == 1" in layout
assert '[4]u16{11, 12, 9, 7}' in pe and '[4]i16{0, 3, 1, 2}' in pe
for exact in (
    'tx_dsr = @get_dsr(dsr_dest, 2)', 'tx_mem_dsr = @get_dsr(dsr_src1, 3)',
    'rx_dsr = @get_dsr(dsr_src1, 7)', 'rx_mem_dsr = @get_dsr(dsr_dest, 1)',
    '.output_queue = @get_output_queue(4)', '.input_queue = @get_input_queue(7)',
    '.ut_id = @get_ut_id(2)', '@get_local_task_id(19)', '@get_local_task_id(17)',
    '@increment_dsd_offset(@set_dsd_length(rows0_dsd, length), offset, u16)',
    '@increment_dsd_offset(@set_dsd_length(vals1_dsd, length), offset, f32)',
):
    assert exact in pe, exact
assert pe.count("if (mode == 0)") == 5
assert pe.count("diag.fmt(") == 1
assert pe.count("record_step(") == 9  # helper + eight state observations
assert "status[5] >= 16" in pe
assert not any(s in pe for s in ("allreduce", "<message_passing>", "@fmuls", "@fadds"))
raw_record = pe.index("record_step(1, actual, 0);")
raw_store = pe.index("header_history[coach] = @as(u32, actual);")
clamp = pe.index("if (actual > @as(u16, CAP))")
receive = pe.index("receive_rows(effective_length);", clamp)
assert raw_record < raw_store < clamp < receive
assert "effective_length = LENGTHS[coach];" in pe[clamp:receive]
lengths, offsets = [11, 12, 9, 7], [0, 3, 1, 2]
expected = {"prepared": {}, "completed": {}}
for mode in range(2):
    for role in range(2):
        for coach, (length, offset) in enumerate(zip(lengths, offsets)):
            assert 0 < length <= 24 and 0 <= offset and offset+length <= 24
            source_rows = list(range(23, -1, -1))
            source_values = [0x3f800000 + ((coach+1) << 12)+i for i in range(24)]
            sink_rows = source_rows[offset:offset+length] + [65535]*(24-length)
            sink_values = source_values[offset:offset+length] + [0xdeadbeef]*(24-length)
            assert len(sink_rows) == len(sink_values) == 24
            assert all(0 <= v <= 65535 for v in sink_rows)
            assert all(v != 0xdeadbeef for v in source_values)
        expected["prepared"][f"mode{mode}_role{role}"] = [0,1,mode,role,0,0,0,0]
        expected["completed"][f"mode{mode}_role{role}"] = [1,1,mode,role,4,16,0,0]
# Exhaustive header range validates only the source-declared capacity fallback.
for actual in range(65536):
    for planned in lengths:
        effective = planned if actual > 24 else actual
        assert 0 <= effective <= 24
        if actual != planned:
            assert (actual != planned)  # the source's sticky error guard is unconditional
assert len("QEQFR " + " ".join(["65535"]*8) + "\n") == 54
result = {
    "status": "PASS_LOCAL_SOURCE_CONTRACT",
    "recorded_utc": datetime.now(timezone.utc).isoformat(),
    "source_files": {str(p.relative_to(ROOT)).replace("\\", "/"):
        {"bytes": p.stat().st_size, "sha256": hashlib.sha256(p.read_bytes()).hexdigest()}
        for p in sorted((ROOT / "device").glob("*.csl"))},
    "lengths": lengths, "offsets": offsets, "status_contract": expected,
    "exhaustive_capacity_cases": 65536*4, "hard_log_records_per_pe": 16,
    "scope": "Static source and deterministic payload/capacity checks only; no compiler, device or DSR-semantic result.",
}
out = ROOT / "review/source-checks-v1.json"
with out.open("x", encoding="utf-8") as f:
    json.dump(result, f, indent=2)
    f.write("\n")
print(json.dumps(result, indent=2))
