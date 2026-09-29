"""Offline QEQPH custody verification and partial-progress reporting; no runtime imports."""
import argparse
from collections import Counter
import hashlib
import io
import json
from pathlib import Path, PurePosixPath
import re
import tarfile

import numpy as np

HERE = Path(__file__).resolve().parents[1]
PACKAGE_SHA = "7f23ce5ef408de58d1033acac6f71c334973d94ce17ebb9e258ee8a5823f146d"
PE_NAME = "source/benchmarks/spmv-hypersparse/src/hypersparse_spmv/pe.csl"
PE_SHA = "4621d719e5de672f9ffaf5f5caf09e8d33ec9f58e4a75d889f9e46095f489c73"
ARRAYS_SHA = "b1382067a9099e887de0725f059f4fa509569fcca6a07c3862979a49373df093"
FIXTURE_SHA = "e86e2d4e397ac37aa387bb9767f4baf2aa6807736668c8d6d2192664b531889f"
EVENTS = {1: "entry", 2: "init", 3: "rx_north_done", 4: "rx_south_done",
          5: "compute_north_done", 6: "compute_south_done", 7: "reset_north_requested",
          8: "reset_south_requested", 9: "reset_north_complete", 10: "reset_south_complete",
          11: "local_compute_entry", 12: "local_compute_exit", 13: "reduction_entry",
          14: "rx_east_done", 15: "rx_west_done", 16: "tx_east_done",
          17: "tx_west_done", 18: "before_host_callback", 65535: "cap"}
PATTERN = re.compile(r"QEQPH " + " ".join([r"([0-9]+)"] * 8) + r"\s*$")


def sha(data):
    return hashlib.sha256(data).hexdigest()


def identity(data):
    return {"bytes": len(data), "sha256": sha(data)}


def read_tar(path):
    records = {}
    total = 0
    with tarfile.open(path, "r:gz") as archive:
        for member in archive:
            p = PurePosixPath(member.name)
            assert member.isfile() and not p.is_absolute() and ".." not in p.parts
            assert member.name not in records and member.size <= 32 * 1024**2
            total += member.size
            assert total <= 256 * 1024**2
            records[member.name] = archive.extractfile(member).read()
    return records


def authenticate(root):
    package_path = root / "package-v1/package.tar.gz"
    package_raw = package_path.read_bytes()
    assert sha(package_raw) == PACKAGE_SHA, "Frozen package mismatch"
    packaged = read_tar(package_path)
    manifest = json.loads(packaged["package_manifest.json"])
    assert set(packaged) == set(manifest["files"]) | {"package_manifest.json"}
    for name, info in manifest["files"].items():
        assert identity(packaged[name]) == info, name
    assert sha(packaged[PE_NAME]) == PE_SHA
    assert sha(packaged["arrays.npz"]) == ARRAYS_SHA
    assert sha(packaged["fixture.json"]) == FIXTURE_SHA
    intent = json.loads((root / "launch-v1/intent.json").read_text())
    assert intent["package_identity"] == identity(package_raw)
    status = json.loads((root / "launch-v1/status.json").read_text())
    assert status["returncode"] == 0 and status["timeout"] is False
    returned_path = root / "launch-v1/returned.tar.gz"
    returned = read_tar(returned_path)
    retrieval = json.loads(returned["retrieval_manifest.json"])
    assert set(returned) == set(retrieval) | {"retrieval_manifest.json"}
    evidence = root / "device-evidence-v1"
    for name, info in retrieval.items():
        assert identity(returned[name]) == info, name
        assert (evidence / name).read_bytes() == returned[name], name
    assert (evidence / "retrieval_manifest.json").read_bytes() == returned["retrieval_manifest.json"]
    for name, value in packaged.items():
        assert returned[name] == value, "Retrieved package/source mutation: " + name
    preserved = json.loads(returned["preserved_inventory.json"])["files"]
    for name in ["sim.log", PE_NAME, "arrays.npz", "fixture.json"]:
        assert preserved[name]["returned"] is True
        assert {k: preserved[name][k] for k in ("bytes", "sha256")} == identity(returned[name])
    assert len(returned["sim.log"]) <= 4 * 1024**2, "Log exceeds parser's explicit bound"
    fixture = json.loads(packaged["fixture.json"])
    assert fixture["geometry"] == dict(nrows=192, ncols=192, width=8, height=8,
        local_vec_sz=3, local_out_vec_sz=3, y_pad_start_row_idx=24)
    with np.load(io.BytesIO(packaged["arrays.npz"]), allow_pickle=False) as z:
        columns = z["input_mat_col_idx_buf"].copy()
        ncols = z["input_local_nnz_cols"].copy()
    assert columns.shape == (8, 8, 24) and columns.dtype == np.uint16
    assert ncols.shape == (8, 8, 1) and ncols.dtype == np.uint16
    for y in range(8):
        for x in range(8):
            n = int(ncols[y, x, 0])
            assert 0 < n <= 24
            active = columns[y, x, :n].astype(np.int64)
            assert np.all(active >= 0) and np.all(active < 24) and np.all(np.diff(active) > 0)
    custody = {"package": identity(package_raw), "source_pe_sha256": PE_SHA,
        "arrays_sha256": ARRAYS_SHA, "fixture_sha256": FIXTURE_SHA,
        "log": identity(returned["sim.log"]), "returned_archive": identity(returned_path.read_bytes()),
        "retrieved_files_authenticated": len(retrieval),
        "operation": json.loads(returned["operation.json"]),
        "scope": "Frozen package and captured archive bytes reconciled; no external signature or device-success claim."}
    return returned["sim.log"], columns, ncols, custody


def inspect_cursor(record, columns, ncols):
    x, y = record["x"], record["y"]
    direction, remaining, cursor = record["a"], record["b"], record["c"]
    n = int(ncols[y, x, 0])
    dictionary = [int(v) for v in columns[y, x, :n]]
    low, high = 3 * y, 3 * y + 3
    result = {"line": record["line"], "x": x, "y": y,
        "selected_train": {0: "north", 1: "south"}.get(direction, "invalid"),
        "remaining_compute": remaining, "cursor": cursor, "dictionary": dictionary,
        "local_interval": [low, high], "cursor_in_declared_range": 0 <= cursor <= n}
    if direction not in (0, 1) or not 0 <= cursor <= n:
        result["assessment"] = "INVALID_DIRECTION_OR_CURSOR"
        return result
    selected = []
    if direction == 0:
        i = cursor
        while i > 0 and low <= dictionary[i - 1] < high:
            i -= 1
            selected.append(dictionary[i])
        next_column = dictionary[cursor - 1] if cursor else None
    else:
        i = cursor
        while i < n and dictionary[i] < high:
            selected.append(dictionary[i])
            i += 1
        next_column = dictionary[cursor] if cursor < n else None
    local = [col for col in dictionary if low <= col < high]
    negative = [col for col in selected if col < low]
    omitted = sorted(set(local) - set(selected))
    result.update(next_column=next_column, source_selected_columns=selected,
        required_local_columns=local, local_columns_not_consumed_by_this_call=omitted,
        source_predicted_negative_index_columns=negative,
        source_predicted_cursor_after=i,
        pending_compute_observed=remaining > 0,
        assessment=("SOURCE_PREDICTS_NEGATIVE_INPUT_INDEX" if negative else
                    "SOURCE_LOCAL_CALL_OMITS_LOCAL_COLUMNS" if omitted else
                    "PENDING_COMPUTE_WITH_APPLICABLE_CURSOR" if remaining else
                    "CURSOR_APPLICABLE_AND_SELECTED_COMPUTE_COUNT_ZERO"),
        caveat="Source evaluation from this instrumented call-site snapshot; not direct memory-access or old-binary evidence.")
    return result


def parse_log(raw, columns, ncols):
    text = raw.decode("utf-8", errors="replace")
    malformed, unparsed, records = [], [], []
    for line_number, line in enumerate(text.splitlines(), 1):
        if "QEQPH" not in line:
            unparsed.append({"line": line_number, "text": line})
            continue
        match = PATTERN.search(line)
        if not match or line.count("QEQPH") != 1:
            malformed.append({"line": line_number, "text": line, "reason": "format"})
            continue
        values = list(map(int, match.groups()))
        r = dict(zip(("call", "sequence", "x", "y", "event", "a", "b", "c"), values))
        reasons = []
        if any(v > 65535 for v in values): reasons.append("u16 range")
        if r["call"] != 1: reasons.append("unexpected call; one-call operation")
        if not (0 <= r["x"] < 8 and 0 <= r["y"] < 8): reasons.append("coordinates")
        if not 1 <= r["sequence"] <= 32: reasons.append("sequence range")
        if r["event"] not in EVENTS: reasons.append("unknown event")
        if (r["sequence"] == 32) != (r["event"] == 65535): reasons.append("cap marker position")
        r.update(line=line_number, text=line, prefix=line[:match.start()])
        if reasons:
            malformed.append({"line": line_number, "text": line, "reason": "; ".join(reasons)})
        else:
            records.append(r)
    summaries, issues, cursor_checks = [], [], []
    for y in range(8):
        for x in range(8):
            rs = [r for r in records if (r["x"], r["y"]) == (x, y)]
            seq = [r["sequence"] for r in rs]
            counts = Counter(r["event"] for r in rs)
            errors = []
            if seq != list(range(1, len(rs) + 1)): errors.append("non-contiguous, duplicate or reordered local sequence")
            if len(rs) > 32: errors.append("source record cap exceeded")
            if rs and (rs[0]["event"] != 1): errors.append("first observed event is not entry")
            if len(rs) >= 2 and rs[1]["event"] != 2: errors.append("second observed event is not init")
            if errors: issues.append({"x": x, "y": y, "errors": errors})
            required = set(range(1, 19)) - ({6} if y == 0 else {5} if y == 7 else set())
            unique_complete = not errors and set(counts) == required and all(v == 1 for v in counts.values())
            summaries.append({"x": x, "y": y, "observed": bool(rs), "records": len(rs),
                "sequence": seq, "event_counts": {str(k): v for k, v in sorted(counts.items())},
                "last_event": EVENTS[rs[-1]["event"]] if rs else None,
                "last_event_id": rs[-1]["event"] if rs else None,
                "cap_seen": 65535 in counts,
                "duplicate_event_ids": [k for k, v in counts.items() if v > 1],
                "expected_events_not_observed": sorted(required - set(counts)),
                "normal_complete_event_set_observed": unique_complete,
                "before_host_callback_observed": 18 in counts})
            cursor_checks.extend(inspect_cursor(r, columns, ncols) for r in rs if r["event"] == 11)
    clean = not malformed and not issues
    complete = clean and all(p["normal_complete_event_set_observed"] for p in summaries)
    return {"status": "COMPLETE_EVENT_SETS_OBSERVED" if complete else
            "PARTIAL_DIAGNOSTIC_LOG" if clean else "LOG_CONTRACT_ERRORS",
        "valid_records": len(records), "malformed_lines": malformed,
        "unparsed_lines": unparsed, "local_sequence_issues": issues,
        "pes_observed": sum(p["observed"] for p in summaries),
        "pes_before_host_callback_observed": sum(p["before_host_callback_observed"] for p in summaries),
        "event_totals": dict(sorted(Counter(str(r["event"]) for r in records).items())),
        "last_event_counts": dict(Counter(p["last_event"] or "unobserved" for p in summaries)),
        "per_pe": summaries, "cursor_checks": cursor_checks, "records": records,
        "invalid_utf8_present": "\ufffd" in text,
        "scope": "Per-PE event-prefix observations only. No global event order, performance, numerical-success or deadlock claim."}


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--root", type=Path, default=HERE)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    args.output.mkdir(parents=True, exist_ok=False)
    try:
        raw, columns, ncols, custody = authenticate(args.root.resolve())
        report = parse_log(raw, columns, ncols)
        report["custody"] = custody
        report["parser_sha256"] = sha(Path(__file__).read_bytes())
    except Exception as error:
        report = {"status": "AUTHENTICATION_OR_PARSE_FAILURE", "error_type": type(error).__name__,
                  "error": str(error), "scope": "No progress conclusion authorized."}
    with (args.output / "report.json").open("x", encoding="utf-8") as f:
        json.dump(report, f, indent=2)
        f.write("\n")
    print(json.dumps({k: report[k] for k in ("status", "valid_records", "pes_observed",
        "pes_before_host_callback_observed", "last_event_counts", "error") if k in report}, indent=2))
    if report["status"] == "AUTHENTICATION_OR_PARSE_FAILURE": raise SystemExit(2)


if __name__ == "__main__":
    main()
