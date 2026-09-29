"""Bounded, read-only interpretation of diagnostic QTR simprint markers.

Markers establish observed control flow, never numerical correctness, a deadlock,
or uninstrumented performance. File absence/truncation is not a progress result.
"""
from __future__ import annotations

import argparse
import hashlib
import io
import json
from pathlib import Path
import re

MAX_BYTES = 1024 * 1024
MAX_LINE = 2048
MAX_MARKERS = 512
SAMPLE_COLUMNS = (0, 12, 25, 37, 49)
ROOT_PHASES = (100, 0, 1, 2, 3, 4, 5, 6, 7, 30, 8, 9, 10, 11, 12,
               13, 20, 21, 31, 22, 23, 24, 25, 26, 28, 4, 5, 6, 7, 30)
ROOT_NAMES = {1: "start", 2: "sum_or_terminal_callback_before_validation", 3: "H_enter",
              4: "H_done_callback_before_validation", 5: "Q_READY_barrier_release", 6: "terminal_pre_unblock_point"}
MARKER = re.compile(r"QTR ([RC]) ([0-9]+) ([0-9]+)$")
CYCLE = re.compile(r"^@([0-9]+)(?:\s|$)")


class EvidenceError(ValueError):
    pass


def _markers(stream):
    digest = hashlib.sha256()
    total = 0
    found = []
    line_number = 0
    while True:
        raw = stream.readline(MAX_LINE + 1)
        if not raw:
            break
        line_number += 1
        total += len(raw)
        digest.update(raw)
        if total > MAX_BYTES:
            raise EvidenceError("Log exceeds byte bound")
        if len(raw) > MAX_LINE:
            raise EvidenceError(f"Line {line_number} exceeds length bound")
        if not raw.endswith(b"\n"):
            raise EvidenceError(f"Truncated final line {line_number}")
        try:
            line = raw.decode("utf-8").rstrip("\r\n")
        except UnicodeDecodeError as exc:
            raise EvidenceError(f"Invalid UTF-8 on line {line_number}") from exc
        if "QTR" not in line:
            continue
        if line.count("QTR") != 1:
            raise EvidenceError(f"Multiple marker tokens on line {line_number}")
        pos = line.index("QTR")
        match = MARKER.fullmatch(line[pos:])
        cycle = CYCLE.match(line)
        if not match or not cycle:
            raise EvidenceError(f"Malformed marker or missing cycle on line {line_number}")
        category, event, value = match.groups()
        event, value, tick = int(event), int(value), int(cycle.group(1))
        if value > 65535 or tick >= 2**64:
            raise EvidenceError(f"Marker integer outside bound on line {line_number}")
        found.append(dict(line=line_number, cycle=tick, category=category,
                          event=event, value=value))
        if len(found) > MAX_MARKERS:
            raise EvidenceError("Too many diagnostic markers")
    return found, dict(bytes=total, sha256=digest.hexdigest(), lines=line_number)


def _interpret(markers, identity):
    # Different PEs can append newline-flushed records out of global cycle order.
    # Preserve source lines, check single-PE ordering, then use simulator cycles
    # for cross-PE causality. A root Q_READY callback need not precede other PEs'
    # carry callbacks. Carry exit at a shared cycle precedes root H-done analysis.
    single_pe_last = {}
    for marker in markers:
        stream_key = "root" if marker["category"] == "R" else ("carry_owner", marker["value"])
        if marker["cycle"] < single_pe_last.get(stream_key, -1):
            raise EvidenceError("Reversed cycle order within one emitting PE")
        single_pe_last[stream_key] = marker["cycle"]
    source_line_order = [marker["line"] for marker in markers]
    def order_key(marker):
        priority = (8 if marker["event"] in (4, 6) else 0) if marker["category"] == "R" else 4
        return marker["cycle"], priority, marker["line"]
    markers = sorted(markers, key=order_key)
    cross_pe_append_reordered = source_line_order != [marker["line"] for marker in markers]
    roots = []
    rows = {y: dict(row=y, entered_columns=[], exited_columns=[], events=[])
            for y in range(30)}
    h_stages = []
    active_h = None
    last_root_cycle = -1
    phase_index = 0
    terminal_phase = False
    terminal_reason = None
    q_ready = None
    started = False
    for marker in markers:
        category, event, value = marker["category"], marker["event"], marker["value"]
        tick = marker["cycle"]
        if terminal_reason is not None:
            raise EvidenceError("Marker after terminal command-stream unblock")
        if category == "R":
            if event not in ROOT_NAMES or tick < last_root_cycle:
                raise EvidenceError("Unknown root event or reversed root cycle order")
            last_root_cycle = tick
            if event == 1:
                if started or roots or value != 0:
                    raise EvidenceError("Invalid or repeated root start")
                started = True
            elif not started:
                raise EvidenceError("Root event before root start")
            if event == 2:
                if terminal_phase:
                    raise EvidenceError("Phase after terminal phase")
                if active_h is not None and value != 101:
                    raise EvidenceError("SUM callback while H completion is unobserved")
                if value == 101:
                    terminal_phase = True
                else:
                    if phase_index >= len(ROOT_PHASES) or value != ROOT_PHASES[phase_index]:
                        raise EvidenceError("Unexpected frozen-probe phase sequence")
                    if value in (8, 22):
                        required_epoch = 1 if value == 8 else 2
                        if (len(h_stages) != required_epoch or not h_stages[-1]["exited"]):
                            raise EvidenceError("Post-H SUM callback without preceding H completion")
                    phase_index += 1
            elif event == 3:
                expected = (2, 5, 6)
                if active_h is not None or len(h_stages) >= 3 or value != expected[len(h_stages)]:
                    raise EvidenceError("Unexpected H launch order or overlapping H")
                if phase_index != (10, 19, 30)[len(h_stages)]:
                    raise EvidenceError("H launch at wrong frozen-probe phase position")
                epoch, mode = divmod(value, 2)
                if not roots or roots[-1]["event"] != 2 or roots[-1]["value"] != (31 if mode else 30):
                    raise EvidenceError("H launch without its preceding guarded phase callback")
                active_h = dict(epoch=epoch, mode=mode, entered_cycle=tick,
                                exited_cycle=None, entered=True, exited=False)
                h_stages.append(active_h)
            elif event == 4:
                if active_h is None or value != 2 * active_h["epoch"] + active_h["mode"]:
                    raise EvidenceError("H completion without matching entry")
                active_h.update(exited_cycle=tick, exited=True)
                active_h = None
            elif event == 5:
                if q_ready is not None or value != 2 or active_h is None or active_h["mode"] != 1:
                    raise EvidenceError("Unexpected or repeated Hq Q_READY marker")
                q_ready = marker
            elif event == 6:
                if not terminal_phase or value not in (1, 2, 3, 4, 5):
                    raise EvidenceError("Unblock without terminal phase or invalid reason")
                terminal_reason = value
                if value == 1 and (phase_index != 25 or len(h_stages) != 2 or active_h is not None):
                    raise EvidenceError("Checkpoint-acceptance reason before completed Hq checkpoint")
                if value == 5 and (active_h is not None or len(h_stages) != 3
                                   or phase_index != len(ROOT_PHASES) or q_ready is None):
                    raise EvidenceError("Probe-complete reason without complete root trace")
            roots.append(dict(marker, name=ROOT_NAMES[event]))
        else:
            if not started or event not in (1, 2) or not 0 <= value < 1500:
                raise EvidenceError("Invalid carry marker")
            if active_h is None or active_h["mode"] != 1:
                raise EvidenceError("Carry marker outside observed Hq interval")
            y, x = divmod(value, 50)
            if x not in SAMPLE_COLUMNS:
                raise EvidenceError("Carry marker outside sampled columns")
            row = rows[y]
            if row["events"] and tick < row["events"][-1]["cycle"]:
                raise EvidenceError("Reversed cycle order in carry row")
            entered, exited = row["entered_columns"], row["exited_columns"]
            if event == 1:
                if (len(entered) != len(exited) or len(entered) >= len(SAMPLE_COLUMNS)
                        or x != SAMPLE_COLUMNS[len(entered)]):
                    raise EvidenceError("Invalid sampled carry entry sequence")
                entered.append(x)
            else:
                if len(entered) != len(exited) + 1 or x != entered[-1]:
                    raise EvidenceError("Carry exit without matching entry")
                exited.append(x)
            row["events"].append(dict(marker, column=x, name="compute_enter" if event == 1 else "compute_exit"))

    observed_rows = []
    for y, row in rows.items():
        if not row["events"]:
            continue
        row["last_event"] = row["events"][-1]
        row["sampled_columns_complete"] = tuple(row["exited_columns"]) == SAMPLE_COLUMNS
        row["pending_sampled_column"] = (row["entered_columns"][-1]
                                          if len(row["entered_columns"]) > len(row["exited_columns"]) else None)
        observed_rows.append(row)
    completed_rows = [row["row"] for row in observed_rows if row["sampled_columns_complete"]]
    if terminal_reason == 5 and len(completed_rows) != 30:
        raise EvidenceError("Probe-complete root trace missing sampled carry rows")
    if terminal_reason == 5:
        classification = "TERMINAL_PROBE_PRE_UNBLOCK_OBSERVED"
    elif terminal_reason == 1:
        classification = "TERMINAL_NOT_EXERCISED_PRE_UNBLOCK_OBSERVED"
    elif terminal_reason is not None:
        classification = "TERMINAL_FAILURE_PRE_UNBLOCK_OBSERVED"
    else:
        classification = "PARTIAL_PROGRESS_OBSERVED" if markers else "NO_MARKERS_NO_LOCALIZATION"
    return dict(schema="checkpoint-qtr-observation-v1", status="PASS_LOG_EVIDENCE_ONLY",
                classification=classification, log_identity=identity, marker_count=len(markers),
                ordering="simulator cycle; source line retained; same-PE reversal rejected",
                cross_pe_append_reordered=cross_pe_append_reordered,
                root_events=roots, root_last_event=roots[-1] if roots else None,
                H_stages=h_stages, Q_READY_observation=q_ready, terminal_reason=terminal_reason,
                carry_rows=observed_rows, observed_carry_rows=[r["row"] for r in observed_rows],
                completed_sampled_carry_rows=completed_rows,
                all_30_rows_sampled_carry_complete=len(completed_rows) == 30,
                max_observed_cycle=max((m["cycle"] for m in markers), default=None),
                numerical_correctness_proven=False, full_solver_qualified=False,
                uninstrumented_performance_proven=False, deadlock_proven=False,
                interpretation="Markers show observed stage boundaries only. Root SUM and H-done callback markers occur before invariant/numerical validation; H_stages exited/exited_cycle describe callback entry, not validated H completion. Terminal R6 is printed before sys_mod.unblock_cmd_stream(): it establishes reaching the pre-unblock point, not successful command-stream release or completed D2H. Missing later markers can mean slow execution, failure, truncation before capture, or a hang. Sampled carry completion is not independent numerical validation. Instrumentation changes timing.")


def parse_stream(stream):
    try:
        markers, identity = _markers(stream)
        return _interpret(markers, identity)
    except (EvidenceError, OSError) as exc:
        return dict(schema="checkpoint-qtr-observation-v1", status="FAIL_TRACE_EVIDENCE",
                    error=str(exc), numerical_correctness_proven=False,
                    full_solver_qualified=False, uninstrumented_performance_proven=False,
                    deadlock_proven=False)


def parse_bytes(data: bytes):
    return parse_stream(io.BytesIO(data))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("sim_log", type=Path)
    args = parser.parse_args()
    try:
        with args.sim_log.open("rb") as stream:
            result = parse_stream(stream)
    except OSError as exc:
        result = dict(status="FAIL_TRACE_EVIDENCE", error=str(exc))
    print(json.dumps(result, indent=2, allow_nan=False))
    return 0 if result["status"] == "PASS_LOG_EVIDENCE_ONLY" else 2


if __name__ == "__main__":
    raise SystemExit(main())
