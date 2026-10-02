"""Bounded local scalar diagnostics. Never executes CONP, MPI, a solver, or MD."""
from __future__ import annotations

import argparse
from collections import Counter
from datetime import datetime, timezone
from fractions import Fraction
import hashlib
import json
import math
from pathlib import Path
import random
import re
import struct
import sys
import time


ROOT = Path(__file__).resolve().parent
DEADLINE = datetime(2026, 10, 2, 1, 5, 14, tzinfo=timezone.utc)
T = 5e-14
EPS = 2.0 ** -52
SCALE = 1 << 1074
START = time.monotonic()


def guard():
    if datetime.now(timezone.utc) >= DEADLINE or time.monotonic() - START > 60:
        raise RuntimeError("Diagnostic bound expired; no new result admitted")


def word(x):
    return struct.unpack(">Q", struct.pack(">d", x))[0]


def units(x):
    """Independent raw-word binary64 decoder, in integer units of 2^-1074."""
    w = word(x)
    e, m = (w >> 52) & 2047, w & ((1 << 52) - 1)
    if e == 2047:
        raise ValueError("Non-finite input refused")
    n = m if e == 0 else ((1 << 52) | m) << (e - 1)
    return -n if w >> 63 else n


def exact_total(values):
    return sum((units(x) for x in values), 0)


def rational_record(n):
    f = Fraction(n, SCALE)
    return {"numerator": str(f.numerator), "denominator": str(f.denominator),
            "float_approx": float(f)}


TU = units(T)


def serial(values):
    out = 0.0
    for x in values:
        out += x
    return out


def tree(values):
    values = list(values)
    if not values:
        return 0.0
    while len(values) > 1:
        values = [values[i] + values[i + 1] if i + 1 < len(values) else values[i]
                  for i in range(0, len(values), 2)]
    return values[0]


def partitioned(values, ranks, mode):
    n = len(values)
    parts = ([values[n * r // ranks:n * (r + 1) // ranks] for r in range(ranks)]
             if mode == "contiguous" else [values[r::ranks] for r in range(ranks)])
    return tree([serial(part) for part in parts])


def outcome(name, total, reference):
    decision = abs(total) < T
    return {"method": name, "sum": total, "sum_hex": total.hex(),
            "skip_correction": decision,
            "differs_from_exact_represented_input_decision": decision != (abs(reference) < TU)}


def analyze(rows):
    guard()
    values = [r[2] for r in rows]
    ref = exact_total(values)
    results = [outcome("math.fsum diagnostic", math.fsum(values), ref)]
    orders = {
        "file": rows,
        "reverse": list(reversed(rows)),
        "atom_id": sorted(rows, key=lambda r: r[0]),
        "charge_sorted": sorted(rows, key=lambda r: (r[2], r[0])),
    }
    for order, ordered_rows in orders.items():
        v = [r[2] for r in ordered_rows]
        results.append(outcome(order + ":serial", serial(v), ref))
        results.append(outcome(order + ":pairwise", tree(v), ref))
        for ranks in (1, 2, 4, 8, 16):
            for mode in ("contiguous", "round_robin"):
                results.append(outcome(f"{order}:simulated_{ranks}_{mode}",
                                       partitioned(v, ranks, mode), ref))
    return {"n": len(values), "exact_sum": rational_record(ref),
            "exact_skip_correction": abs(ref) < TU,
            "l1_sum_approx": math.fsum(abs(x) for x in values),
            "diagnostic_count": len(results),
            "mismatch_count": sum(r["differs_from_exact_represented_input_decision"] for r in results),
            "outcomes": results}


def parse_atoms(path):
    text = path.read_text(encoding="utf-8")
    expected = int(re.search(r"(?m)^\s*(\d+) atoms\s*$", text).group(1))
    lines = text.splitlines()
    start = next(i for i, line in enumerate(lines) if line.strip() == "Atoms # full") + 1
    rows = []
    for line in lines[start:]:
        parts = line.split("#", 1)[0].split()
        if not parts:
            continue
        if not parts[0].isdigit():
            break
        if len(parts) not in (7, 10):
            raise ValueError("Unexpected full-atom row")
        rows.append((int(parts[0]), int(parts[2]), float(parts[3])))
    if len(rows) != expected or len({r[0] for r in rows}) != expected:
        raise ValueError("Atom count or unique-id check failed")
    for row in rows:
        units(row[2])
    return rows


def reset_diagnostic(rows, electrode_types):
    before = [r[2] for r in rows]
    after = [r[2] + EPS if r[1] in electrode_types else r[2] for r in rows]
    b, a = exact_total(before), exact_total(after)
    delta = a - b
    n = sum(r[1] in electrode_types for r in rows)
    return {
        "electrode_count": n,
        "zero_electrodes_before": sum(r[1] in electrode_types and r[2] == 0.0 for r in rows),
        "modified_electrodes": sum(x != y for x, y in zip(before, after)),
        "exact_total_before": rational_record(b), "exact_total_after": rational_record(a),
        "exact_total_change": rational_record(delta),
        "delta_over_branch_threshold_approx": float(Fraction(delta, TU)),
        "delta_equals_n_times_epsilon": delta == n * units(EPS),
        "exact_skip_before": abs(b) < TU, "exact_skip_after": abs(a) < TU,
        "scope": "One upstream scalar mutation on input charges, NOT a solver endpoint or MD replay",
    }


def qualification():
    values = [0.0, -0.0, 1.0, -1.0, T, EPS, math.ulp(0.0), -math.ulp(0.0),
              math.nextafter(T, 0.0), math.nextafter(T, math.inf)]
    rng = random.Random(20261002)
    for _ in range(256):
        w = rng.getrandbits(64)
        if ((w >> 52) & 2047) == 2047:
            w ^= 1 << 52
        values.append(struct.unpack(">d", struct.pack(">Q", w))[0])
    for x in values:
        assert Fraction(units(x), SCALE) == Fraction.from_float(x)
    for bad in (math.inf, -math.inf, math.nan):
        try:
            units(bad)
        except ValueError:
            pass
        else:
            raise AssertionError("Nonfinite input was not refused")
    assert abs(units(math.nextafter(T, 0.0))) < TU
    assert not abs(units(T)) < TU
    assert not abs(units(math.nextafter(T, math.inf))) < TU
    assert units(0.417) * 2 == -units(-0.834)
    return {"raw_word_decoder_crosschecks": len(values), "nonfinite_refusals": 3,
            "strict_threshold_neighbor_checks": 3, "tip3p_represented_charge_identity": True}


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True)
    args = parser.parse_args()
    output = Path(args.output).resolve()
    if output.parent != ROOT or output.exists():
        raise ValueError("Output must be a fresh file in this study namespace")
    guard()
    source_receipt = json.loads((ROOT / "SOURCES.json").read_text(encoding="utf-8"))
    for item in source_receipt["files"]:
        blob = (ROOT / "upstream" / item["path"]).read_bytes()
        assert len(blob) == item["bytes"]
        assert hashlib.sha256(blob).hexdigest() == item["sha256"]
        assert hashlib.sha1(f"blob {len(blob)}\0".encode() + blob).hexdigest() == item["git_blob"]
    report = {"status": "PASS_BOUNDED_LOCAL_DIAGNOSTICS", "created_utc": datetime.now(timezone.utc).isoformat(),
              "deadline_utc": DEADLINE.isoformat(), "source_commit": source_receipt["commit"],
              "threshold": {"literal": "5e-14", "binary64_hex": T.hex(), "raw_word": f"{word(T):016x}",
                            "exact": rational_record(TU), "comparison": "strict abs(sum) < threshold"},
              "qualification": qualification(), "synthetic": [], "examples": [],
              "zero_native_runs": True, "zero_md_runs": True, "zero_vm_actions": True,
              "performance_measurement": False}
    synthetic = {
        "zero": [0.0, -0.0],
        "below": [math.nextafter(T, 0.0)], "equal": [T],
        "above": [math.nextafter(T, math.inf)], "negative_equal": [-T],
        "cancellation_equal": [1.0, T, -1.0],
        "cancellation_negative_equal": [-1.0, -T, 1.0],
        "subnormal_cancel": [math.ulp(0.0), -math.ulp(0.0)],
    }
    for name, values in synthetic.items():
        report["synthetic"].append({"name": name, "raw_words": [f"{word(x):016x}" for x in values],
                                   "result": analyze([(i + 1, 1, x) for i, x in enumerate(values)])})
    cases = (
        ("2nm_GRA", "examples/2nm_GRA/data.lammpsdata", {3, 4},
         {1: -0.834, 2: 0.417, 3: -0.009308, 4: 0.009308, 5: 1.0, 6: -1.0}, True, 9),
        ("GRA_nanochannel_small", "examples/GRA_nanochannel/data_small.lammpsdata", {1, 2},
         {1: 0.001, 2: -0.001, 3: -0.834, 4: 0.417, 5: -1.0, 6: 1.0}, False, 1),
    )
    for name, rel, electrodes, assignment, neutrality, factor in cases:
        raw = parse_atoms(ROOT / "upstream" / rel)
        assigned = [(i, kind, assignment[kind]) for i, kind, _ in raw]
        variants = [("stored_input", raw), ("after_script_charge_assignments", assigned)]
        if factor > 1:
            max_id = max(r[0] for r in assigned)
            variants.append((f"derived_{factor}_copies_after_assignments",
                             [(i + copy * max_id, kind, q) for copy in range(factor) for i, kind, q in assigned]))
        result = {"name": name, "source_data": rel, "input_atom_count": len(raw),
                  "type_counts": dict(sorted(Counter(r[1] for r in raw).items())),
                  "input_script_neutrality_enabled": neutrality,
                  "actual_solved_endpoint": False, "variants": []}
        for label, rows in variants:
            groups = {"all": rows, "electrolyte": [r for r in rows if r[1] not in electrodes],
                      "electrode": [r for r in rows if r[1] in electrodes]}
            result["variants"].append({"name": label,
                                       "groups": {key: analyze(value) for key, value in groups.items()},
                                       "post_treatment_reset_scalar_replay": reset_diagnostic(rows, electrodes)})
        report["examples"].append(result)
    guard()
    report["elapsed_diagnostic_seconds_not_a_benchmark"] = time.monotonic() - START
    report["limitations"] = [
        "Simulated order/partition changes are not measured MPI execution.",
        "Input snapshots are not solved CONP endpoints, and one script disables neutrality.",
        "Replicated input charges do not simulate positions, forces, matrix construction or MD.",
        "Exact classification of represented charges does not establish physical accuracy or a requirement for exact classification.",
        "No correction weights, capacitance, energy impact, timing benefit or full solver replay were measured.",
        "Scalar epsilon mutation is source-derived but not a native compiled reproduction.",
    ]
    with output.open("x", encoding="utf-8", newline="\n") as handle:
        json.dump(report, handle, indent=2, allow_nan=False)
        handle.write("\n")
    print(json.dumps({"output": output.name, "status": report["status"],
                      "bytes": output.stat().st_size, "sha256": hashlib.sha256(output.read_bytes()).hexdigest(),
                      "qualification": report["qualification"],
                      "examples": [{"name": r["name"], "variants": [
                          {"name": v["name"], "all_mismatch_count": v["groups"]["all"]["mismatch_count"],
                           "reset": v["post_treatment_reset_scalar_replay"]} for v in r["variants"]]}
                          for r in report["examples"]]}, indent=2))


if __name__ == "__main__":
    main()
