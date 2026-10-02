"""Independent important-result reconciliation, not an MD/native replication."""
import argparse
from collections import Counter
from datetime import datetime, timezone
from fractions import Fraction
import hashlib
import json
from pathlib import Path
import time

HERE = Path(__file__).resolve().parent
DEADLINE = datetime(2026, 10, 2, 1, 5, 14, tzinfo=timezone.utc)
START = time.monotonic()


def qrecord(record):
    return Fraction(int(record["numerator"]), int(record["denominator"]))


def run(output):
    if output.parent != HERE or output.exists():
        raise ValueError("Fresh same-directory output required")
    if datetime.now(timezone.utc) >= DEADLINE:
        raise RuntimeError("Study deadline passed")
    raw_result = (HERE / "RESULTS.json").read_bytes()
    assert hashlib.sha256(raw_result).hexdigest() == "c6ae05620b5bfaa15300c05403441131340b0d6d23acd0c25939010cf94d930f"
    report = json.loads(raw_result)
    verified = []
    for e in report["examples"]:
        # Independent parser: exact number of full-style records after the
        # section delimiter. No helper or import from probe.py.
        data = (HERE / "upstream" / e["source_data"]).read_text(encoding="utf-8")
        _, atom_section = data.split("Atoms # full", 1)
        rows = []
        for line in atom_section.splitlines():
            if not line.strip():
                continue
            fields = line.split()
            if not fields[0].isdigit():
                break
            rows.append((int(fields[0]), int(fields[2]), float(fields[3])))
        assert len(rows) == e["input_atom_count"]
        assert len(set(r[0] for r in rows)) == len(rows)
        assert {str(k): v for k, v in Counter(r[1] for r in rows).items()} == e["type_counts"]
        if e["name"] == "2nm_GRA":
            electrodes = {3, 4}
            assignments = {1: -0.834, 2: 0.417, 3: -0.009308, 4: 0.009308, 5: 1.0, 6: -1.0}
        else:
            electrodes = {1, 2}
            assignments = {1: 0.001, 2: -0.001, 3: -0.834, 4: 0.417, 5: -1.0, 6: 1.0}
        for variant in e["variants"]:
            count = 9 if variant["name"].startswith("derived_9") else 1
            is_stored = variant["name"] == "stored_input"
            vals = [(kind, q if is_stored else assignments[kind]) for _, kind, q in rows] * count
            before = sum((Fraction.from_float(q) for _, q in vals), Fraction())
            after = sum((Fraction.from_float(q + 2.0 ** -52 if kind in electrodes else q)
                         for kind, q in vals), Fraction())
            reset = variant["post_treatment_reset_scalar_replay"]
            assert before == qrecord(reset["exact_total_before"])
            assert after == qrecord(reset["exact_total_after"])
            assert after - before == qrecord(reset["exact_total_change"])
            n = sum(kind in electrodes for kind, _ in vals)
            assert n == reset["electrode_count"]
            assert after - before == Fraction(n, 2 ** 52)
            assert before == 0 and abs(after) >= Fraction.from_float(5e-14)
            for group in ("all", "electrolyte", "electrode"):
                group_vals = [q for kind, q in vals if group == "all" or
                              (group == "electrode") == (kind in electrodes)]
                exact = sum((Fraction.from_float(q) for q in group_vals), Fraction())
                saved = variant["groups"][group]
                assert exact == qrecord(saved["exact_sum"])
                naive = 0.0
                for q in group_vals:
                    naive = naive + q
                serial = next(o for o in saved["outcomes"] if o["method"] == "file:serial")
                assert naive.hex() == serial["sum_hex"]
            verified.append({"example": e["name"], "variant": variant["name"],
                             "electrodes": n, "delta": str(after - before)})
    if datetime.now(timezone.utc) >= DEADLINE or time.monotonic() - START > 60:
        raise RuntimeError("Verification bound expired")
    result = {"status": "PASS_INDEPENDENT_FORMULA_RECONCILIATION", "created_utc": datetime.now(timezone.utc).isoformat(),
              "result_sha256": hashlib.sha256(raw_result).hexdigest(), "verified_variants": verified,
              "scope": "Independent Fraction.from_float arithmetic and input parser; same host, no compiled CONP/MPI/MD validation",
              "all_simulated_tree_cases_independently_recomputed": False}
    with output.open("x", encoding="utf-8", newline="\n") as f:
        json.dump(result, f, indent=2)
        f.write("\n")
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True)
    args = parser.parse_args()
    run(Path(args.output).resolve())
