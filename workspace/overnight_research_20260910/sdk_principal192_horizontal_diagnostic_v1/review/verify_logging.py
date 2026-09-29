"""Compiler-free logging-delta/cap audit; no device execution."""
import hashlib
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OLD = ROOT.parent / "sdk_principal192_v1" / "source"
PHASE = ROOT.parent / "sdk_principal192_diagnostic_v1" / "source"
NEW = ROOT / "source"
PE = Path("benchmarks/spmv-hypersparse/src/hypersparse_spmv/pe.csl")


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def strip_observers(text):
    start = text.index("// Diagnostic-only observation;")
    end = text.index("// for task priority", start)
    text = text[:start] + text[end:]
    reset = """    if (diag_call < 65535) {
        diag_call += 1;
    }
    diag_events = 0;
"""
    assert text.count(reset) == 1
    text = text.replace(reset, "")
    text, count = re.subn(r"^ +diag_(?:event|coach)\([^\n]+\);\n", "", text, flags=re.M)
    assert count == 35, count
    text = text.replace("    prow_id = get_y_coord();\n\n\n", "    prow_id = get_y_coord();\n\n")
    return text


def main():
    result_path = ROOT / "review" / "source-checks.json"
    assert not result_path.exists(), "Preserve prior audit results"
    old_files = {p.relative_to(OLD) for p in OLD.rglob("*") if p.is_file()}
    new_files = {p.relative_to(NEW) for p in NEW.rglob("*") if p.is_file()}
    assert old_files == new_files and len(old_files) == 11
    unchanged = [str(p).replace("\\", "/") for p in sorted(old_files) if sha(OLD / p) == sha(NEW / p)]
    assert len(unchanged) == 10
    current = (NEW / PE).read_text(encoding="utf-8")
    assert strip_observers(current) == (OLD / PE).read_text(encoding="utf-8")
    phase_ids = [int(x) for x in re.findall(r"^ +diag_event\((\d+),", current, flags=re.M)]
    coach_ids = [int(x) for x in re.findall(r"^ +diag_coach\((\d+),", current, flags=re.M)]
    assert sorted(phase_ids) == sorted(list(range(1, 19)) + [11])
    assert coach_ids == list(range(20, 36))
    assert "const DIAG_EVENT_LIMIT: u16 = 128;" in current
    assert current.count("if (diag_events >= DIAG_EVENT_LIMIT)") == 2
    assert current.count("if (diag_events == DIAG_EVENT_LIMIT) 65535 else event") == 2
    assert current.count("diag_print.fmt(") == 2
    assert 'fn diag_event(event: u16,' in current
    assert 'fn diag_coach(event: u16,' in current
    # Exactly four calls per horizontal task, before each relevant source state
    # mutation. No branch that only reactivates a waiting task contains a print.
    for name, first, states in [
        ("rx_east", 20, [1, 2, 3, 0]), ("rx_west", 24, [1, 2, 3, 0]),
        ("tx_west", 28, [1, 2, 4, 0]), ("tx_east", 32, [1, 2, 4, 0]),
    ]:
        task = current.split(f"task {name}_task() void {{", 1)[1].split("\ntask ", 1)[0]
        assert len(re.findall(r"^ +diag_coach", task, flags=re.M)) == 4
        for event, state in zip(range(first, first + 4), states):
            assert re.search(rf"diag_coach\({event},[^\n]+\);\n +{name}_task_state = {state};", task)
    assert "diag_coach(20, rx_east_count, curr_rx_east_buf, 65535, 0);" in current
    assert "diag_coach(24, rx_west_count, curr_rx_west_buf, 65535, 0);" in current
    sequence, emitted = 0, []
    for attempt in range(10000):
        if sequence >= 128:
            continue
        sequence += 1
        emitted.append((sequence, 65535 if sequence == 128 else (3 if attempt % 2 else 20)))
    assert len(emitted) == 128 and emitted[-1][1] == 65535
    coaches = [(x + (7-x)) + ((x+1) % 8 + (8-x) % 8) for x in range(8)]
    assert coaches == [8, 16, 16, 16, 16, 16, 16, 8]
    assert max(18 + 4 * n for n in coaches) == 82
    assert sum(coaches) * 8 == 896
    # 1136 original normal milestones + four records per coach.
    assert 1136 + 4 * 896 == 4720
    worst_hc = len("QEQHC " + " ".join(["65535"] * 9) + "\n")
    assert worst_hc == 60
    result = {
        "status": "PASS_COMPILER_FREE_HORIZONTAL_DIAGNOSTIC_DELTA",
        "unchanged_files": unchanged,
        "original_pe_sha256": sha(OLD / PE),
        "phase_diagnostic_pe_sha256": sha(PHASE / PE),
        "horizontal_diagnostic_pe_sha256": sha(NEW / PE),
        "original_recovered_after_removing_observers": True,
        "phase_call_sites": len(phase_ids), "coach_call_sites": len(coach_ids),
        "phase_ids": list(range(1, 19)), "coach_ids": coach_ids,
        "normal_max_records_per_pe": 82, "normal_total_records_64pe": 4720,
        "hard_records_per_pe_per_call": 128,
        "hard_payload_max_bytes_64pe": 64 * 128 * worst_hc,
        "hard_payload_with_32_byte_prefix_allowance": 64 * 128 * (worst_hc + 32),
        "simulator_general_log_bytes_excluded_and_runtime_watchdog_still_required": True,
        "cap_model_attempted_events": 10000,
        "scope": "Source delta and helper cap only; no CSL compilation, runtime or device liveness claim.",
        "audit_script_sha256": sha(Path(__file__)),
    }
    with result_path.open("x", encoding="utf-8") as f:
        json.dump(result, f, indent=2)
        f.write("\n")
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
