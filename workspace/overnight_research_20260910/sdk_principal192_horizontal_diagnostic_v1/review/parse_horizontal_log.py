"""Authenticated, partial-evidence horizontal coach analysis; no SDK imports."""
import argparse
from collections import Counter
import hashlib
import importlib.util
import io
import json
from pathlib import Path
import re

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
BASE_PARSER = ROOT.parent / "sdk_principal192_diagnostic_v1/review/parse_phase_log.py"
BASE_SHA = "3e37bab5938d40e06bc0b97a212b895f7b63ad877a3aa3d80250b886d763251f"
PE_SHA = "1e8bb20d9da9ee6497fc5dc77ee5c3cb22ec2875608f9aab3fd06843cad76fa0"
PACKAGE_SHA = "57bc070cc00e8296b152e11d5e21a5e2a85562cf2725ac879f23e0f5cef667dc"
SPEC = {"rx_east": (20, "rx", -1), "rx_west": (24, "rx", 1),
        "tx_west": (28, "tx", -1), "tx_east": (32, "tx", 1)}
PH = re.compile(r"QEQPH " + " ".join([r"([0-9]+)"] * 8) + r"\s*$")
HC = re.compile(r"QEQHC " + " ".join([r"([0-9]+)"] * 9) + r"\s*$")


def sha(data):
    return hashlib.sha256(data).hexdigest()


def load_base():
    assert sha(BASE_PARSER.read_bytes()) == BASE_SHA, "Preserved authentication helper changed"
    spec = importlib.util.spec_from_file_location("preserved_phase_parser", BASE_PARSER)
    base = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(base)
    return base


def authenticate(root, package_sha):
    assert package_sha == PACKAGE_SHA, "Frozen launched package SHA-256 mismatch"
    base = load_base()
    base.PACKAGE_SHA = package_sha
    base.PE_SHA = PE_SHA
    raw, columns, ncols, custody = base.authenticate(root)
    packaged = base.read_tar(root / "package-v1/package.tar.gz")
    with np.load(io.BytesIO(packaged["arrays.npz"]), allow_pickle=False) as z:
        rows = z["input_y_rows_init_buf"].copy()
        nrows = z["input_local_nnz_rows"].copy()
    assert rows.shape == (8, 8, 24) and rows.dtype == np.uint16
    assert nrows.shape == (8, 8, 1) and nrows.dtype == np.uint16
    for y in range(8):
        for x in range(8):
            n = int(nrows[y, x, 0])
            assert 0 < n <= 24
            active = rows[y, x, :n].astype(np.int64)
            assert np.all(active >= 0) and np.all(active < 24) and np.all(np.diff(active) > 0)
    custody["preserved_authentication_helper_sha256"] = BASE_SHA
    custody["package_sha_source"] = "Pinned launched package; explicit CLI override must match"
    return raw, columns, ncols, rows, nrows, custody


def count_for(task, x):
    return {"rx_east": 7-x, "rx_west": x, "tx_west": (8-x) % 8,
            "tx_east": (x+1) % 8}[task]


def predicted(task, x, y, coach, rows, nrows):
    _, kind, direction = SPEC[task]
    if direction == 1:
        origin = x-coach if kind == "tx" else x-1-coach
        cutoff = 3*(x+1) if kind == "tx" else 3*x
    else:
        origin = x+coach if kind == "tx" else x+1+coach
        cutoff = 3*x if kind == "tx" else 3*(x+1)
    if not 0 <= origin < 8:
        return {"error": "source origin out of range", "origin_x": origin}
    dictionary = [int(v) for v in rows[y, origin, :int(nrows[y, origin, 0])]]
    payload = [r for r in dictionary if (r >= cutoff if direction == 1 else r < cutoff)]
    if direction == -1:
        payload.reverse()
    offset = sum(3*x <= r < 3*x+3 for r in dictionary) if kind == "tx" and coach > 0 else 0
    return {"origin_x": origin, "expected_rows": payload,
            "expected_length": len(payload), "expected_offset": offset}


def inspect_task(task, x, y, records, rows, nrows):
    first, kind, _ = SPEC[task]
    rs = [r for r in records if r["family"] == "QEQHC" and first <= r["event"] < first+4]
    total = count_for(task, x)
    initial_buffer = 1 if task in ("rx_west", "tx_west") else 0
    issues, checked = [], []
    for index, r in enumerate(rs):
        coach, stage = divmod(index, 4)
        errors = []
        expected = predicted(task, x, y, coach, rows, nrows)
        if coach >= total: errors.append("too many coach records")
        if r["event"] != first+stage: errors.append("missing, duplicate or reordered task stage")
        if r["remaining_count"] != total-coach: errors.append("remaining count mismatch")
        if r["buffer"] != (initial_buffer+coach) % 2: errors.append("buffer alternation mismatch")
        if "error" in expected:
            errors.append(expected["error"])
        else:
            length = 65535 if kind == "rx" and stage == 0 else expected["expected_length"]
            if r["length"] != length: errors.append("length differs from source row-dictionary model")
            if r["offset"] != expected["expected_offset"]: errors.append("offset differs from source row-dictionary model")
        if errors:
            issues.append({"line": r["line"], "coach_index": coach, "stage": stage,
                           "errors": errors, "observed": r, "prediction": expected})
        checked.append({"line": r["line"], "coach_index": coach, "stage": stage,
                        "prediction": expected})
    next_stage = len(rs) % 4
    return {"task": task, "expected_coaches": total, "observed_records": len(rs),
            "complete_coaches_observed": len(rs)//4, "all_coach_stages_observed": len(rs) == total*4,
            "last_record": rs[-1] if rs else None,
            "next_expected_stage": (first+next_stage if len(rs) < total*4 else None),
            "issues": issues, "checked_predictions": checked}


def reconcile_neighbors(records):
    checks = []
    for y in range(8):
        for source in range(8):
            for direction, tx_event, rx_event in [(1, 32, 25), (-1, 28, 21)]:
                target = source + direction
                if not 0 <= target < 8:
                    continue
                tx = [r for r in records if (r["x"], r["y"], r["event"]) == (source, y, tx_event)]
                rx = [r for r in records if (r["x"], r["y"], r["event"]) == (target, y, rx_event)]
                for coach in range(max(len(tx), len(rx))):
                    a = tx[coach] if coach < len(tx) else None
                    b = rx[coach] if coach < len(rx) else None
                    matched = (a["length"] == b["length"] and a["remaining_count"] == b["remaining_count"]) if a and b else None
                    checks.append({"source": [source, y], "target": [target, y], "coach_index": coach,
                        "tx_header_launch": a, "rx_header_complete": b, "headers_match": matched,
                        "assessment": "MATCH" if matched is True else "MISMATCH" if matched is False else "PARTIAL_PAIR"})
    return checks


def parse_log(raw, columns, ncols, rows, nrows):
    base = load_base()
    text = raw.decode("utf-8", errors="replace")
    malformed, unparsed, records = [], [], []
    for number, line in enumerate(text.splitlines(), 1):
        family = "QEQPH" if "QEQPH" in line else "QEQHC" if "QEQHC" in line else None
        if family is None:
            unparsed.append({"line": number, "text": line})
            continue
        match = (PH if family == "QEQPH" else HC).search(line)
        if not match or line.count("QEQPH") + line.count("QEQHC") != 1:
            malformed.append({"line": number, "text": line, "reason": "format"})
            continue
        values = list(map(int, match.groups()))
        fields = ("call", "sequence", "x", "y", "event", "a", "b", "c") if family == "QEQPH" else (
            "call", "sequence", "x", "y", "event", "remaining_count", "buffer", "length", "offset")
        r = dict(zip(fields, values))
        reasons = []
        if any(v > 65535 for v in values): reasons.append("u16 range")
        if r["call"] != 1: reasons.append("unexpected call")
        if not (0 <= r["x"] < 8 and 0 <= r["y"] < 8): reasons.append("coordinates")
        if not 1 <= r["sequence"] <= 128: reasons.append("sequence range")
        allowed = base.EVENTS if family == "QEQPH" else set(range(20, 36)) | {65535}
        if r["event"] not in allowed: reasons.append("wrong family or unknown event")
        if (r["sequence"] == 128) != (r["event"] == 65535): reasons.append("cap marker position")
        r.update(family=family, line=number, text=line, prefix=line[:match.start()])
        if reasons:
            malformed.append({"line": number, "text": line, "reason": "; ".join(reasons)})
        else:
            records.append(r)
    per_pe, sequence_issues, cursor_checks = [], [], []
    for y in range(8):
        for x in range(8):
            rs = [r for r in records if (r["x"], r["y"]) == (x, y)]
            seq = [r["sequence"] for r in rs]
            phase = [r for r in rs if r["family"] == "QEQPH" and r["event"] != 65535]
            counts = Counter(r["event"] for r in phase)
            errors = []
            if seq != list(range(1, len(rs)+1)): errors.append("non-contiguous, duplicate or reordered local sequence")
            if len(rs) > 128: errors.append("cap exceeded")
            if rs and (rs[0]["family"], rs[0]["event"]) != ("QEQPH", 1): errors.append("first observed event is not entry")
            if len(rs) >= 2 and (rs[1]["family"], rs[1]["event"]) != ("QEQPH", 2): errors.append("second observed event is not init")
            if any(v != 1 for v in counts.values()): errors.append("duplicate phase milestone")
            if errors: sequence_issues.append({"x": x, "y": y, "errors": errors})
            required = set(range(1, 19)) - ({6} if y == 0 else {5} if y == 7 else set())
            tasks = {task: inspect_task(task, x, y, rs, rows, nrows) for task in SPEC}
            cap = any(r["event"] == 65535 for r in rs)
            complete = bool(rs) and not errors and not cap and set(counts) == required and all(
                t["all_coach_stages_observed"] and not t["issues"] for t in tasks.values())
            per_pe.append({"x": x, "y": y, "observed": bool(rs), "records": len(rs),
                "last_record": rs[-1] if rs else None, "cap_seen": cap,
                "missing_phase_events": sorted(required-set(counts)),
                "before_host_callback_observed": 18 in counts, "tasks": tasks,
                "normal_complete_event_set_observed": complete})
            cursor_checks.extend(base.inspect_cursor(r, columns, ncols) for r in phase if r["event"] == 11)
    neighbors = reconcile_neighbors(records)
    contract_issues = sum(len(t["issues"]) for p in per_pe for t in p["tasks"].values())
    neighbor_mismatches = sum(n["assessment"] == "MISMATCH" for n in neighbors)
    log_clean = not malformed and not sequence_issues and "\ufffd" not in text
    complete = log_clean and all(p["normal_complete_event_set_observed"] for p in per_pe) and not neighbor_mismatches
    status = ("LOG_CONTRACT_ERRORS" if not log_clean else "OBSERVED_HORIZONTAL_CONTRACT_MISMATCH" if contract_issues or neighbor_mismatches
              else "COMPLETE_PROTOCOL_EVENT_SETS_OBSERVED" if complete else "PARTIAL_DIAGNOSTIC_LOG")
    return {"status": status, "valid_records": len(records), "malformed_lines": malformed,
        "unparsed_lines": unparsed, "local_sequence_issues": sequence_issues,
        "pes_observed": sum(p["observed"] for p in per_pe),
        "pes_before_host_callback_observed": sum(p["before_host_callback_observed"] for p in per_pe),
        "event_totals": dict(sorted(Counter(str(r["event"]) for r in records).items())),
        "coach_contract_issue_records": contract_issues, "neighbor_header_mismatches": neighbor_mismatches,
        "neighbor_header_pairs": dict(Counter(n["assessment"] for n in neighbors)),
        "per_pe": per_pe, "cursor_checks": cursor_checks, "neighbor_checks": neighbors, "records": records,
        "invalid_utf8_present": "\ufffd" in text,
        "scope": "Per-PE partial event observations and exact-row-dictionary coach model; no global event order, numerical success, timing or deadlock claim."}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--root", type=Path, default=ROOT)
    ap.add_argument("--package-sha", default=PACKAGE_SHA)
    ap.add_argument("--output", type=Path, required=True)
    args = ap.parse_args()
    args.output.mkdir(parents=True, exist_ok=False)
    try:
        raw, columns, ncols, rows, nrows, custody = authenticate(args.root.resolve(), args.package_sha)
        report = parse_log(raw, columns, ncols, rows, nrows)
        report["custody"] = custody
        report["parser_sha256"] = sha(Path(__file__).read_bytes())
    except Exception as error:
        report = {"status": "AUTHENTICATION_OR_PARSE_FAILURE", "error_type": type(error).__name__,
                  "error": str(error), "scope": "No progress conclusion authorized."}
    with (args.output / "report.json").open("x", encoding="utf-8") as f:
        json.dump(report, f, indent=2)
        f.write("\n")
    print(json.dumps({k: report[k] for k in ("status", "valid_records", "pes_observed",
        "pes_before_host_callback_observed", "coach_contract_issue_records", "neighbor_header_mismatches", "error") if k in report}, indent=2))
    if report["status"] == "AUTHENTICATION_OR_PARSE_FAILURE":
        raise SystemExit(2)


if __name__ == "__main__":
    main()
