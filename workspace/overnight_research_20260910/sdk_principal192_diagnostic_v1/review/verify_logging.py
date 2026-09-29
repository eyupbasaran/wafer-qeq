"""Compiler-free source-delta and bounded-log contract checks."""
import hashlib
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OLD = ROOT.parent / "sdk_principal192_v1" / "source"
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
    text, count = re.subn(r"^ +diag_event\([^\n]+\);\n", "", text, flags=re.M)
    assert count == 19, count
    # The setup block has one deliberately added separating blank line.
    text = text.replace("    prow_id = get_y_coord();\n\n\n", "    prow_id = get_y_coord();\n\n")
    return text


def main():
    result_path = ROOT / "review" / "source-checks.json"
    assert not result_path.exists(), "Do not overwrite an existing audit result"
    old_files = {p.relative_to(OLD) for p in OLD.rglob("*") if p.is_file()}
    new_files = {p.relative_to(NEW) for p in NEW.rglob("*") if p.is_file()}
    assert old_files == new_files and len(old_files) == 11
    unchanged = [str(p).replace("\\", "/") for p in sorted(old_files) if sha(OLD / p) == sha(NEW / p)]
    assert len(unchanged) == 10 and str(PE).replace("\\", "/") not in unchanged
    current = (NEW / PE).read_text(encoding="utf-8")
    assert strip_observers(current) == (OLD / PE).read_text(encoding="utf-8")
    ids = [int(x) for x in re.findall(r"^ +diag_event\((\d+),", current, flags=re.M)]
    assert sorted(ids) == sorted(list(range(1, 19)) + [11])
    assert "const DIAG_EVENT_LIMIT: u16 = 32;" in current
    assert "if (diag_events >= DIAG_EVENT_LIMIT)" in current
    assert "if (diag_events == DIAG_EVENT_LIMIT) 65535 else event" in current
    assert 'diag_print.fmt("QEQPH {d} {d} {d} {d} {d} {d} {d} {d}",' in current
    assert current.count('diag_print.fmt(') == 1
    # Model only helper's source-declared saturating cap, not device scheduling.
    emitted = []
    sequence = 0
    for _ in range(10000):
        if sequence >= 32:
            continue
        sequence += 1
        emitted.append((sequence, 65535 if sequence == 32 else 3))
    assert len(emitted) == 32 and emitted[-1] == (32, 65535)
    # Eight unsigned-16 decimal fields and a fixed prefix/newline are <=54 bytes.
    worst_payload = "QEQPH " + " ".join(["65535"] * 8) + "\n"
    assert len(worst_payload) == 54
    result = {
        "status": "PASS_COMPILER_FREE_DIAGNOSTIC_DELTA",
        "unchanged_files": unchanged,
        "changed_file": str(PE).replace("\\", "/"),
        "original_pe_sha256": sha(OLD / PE),
        "diagnostic_pe_sha256": sha(NEW / PE),
        "original_recovered_after_removing_observers": True,
        "event_ids": list(range(1, 19)),
        "call_sites": len(ids),
        "local_entry_two_mutually_exclusive_call_sites": True,
        "hard_records_per_pe_per_call": 32,
        "application_payload_max_bytes_per_record": 54,
        "application_payload_max_bytes_64pe_onecall": 64 * 32 * 54,
        "simulator_prefix_and_general_logs_excluded": True,
        "cap_model_attempted_events": 10000,
        "scope": "Source normalization/cap model only; no CSL compilation or simulator execution; observer can alter scheduling.",
        "audit_script_sha256": sha(Path(__file__)),
    }
    with result_path.open("x", encoding="utf-8") as f:
        json.dump(result, f, indent=2)
        f.write("\n")
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
