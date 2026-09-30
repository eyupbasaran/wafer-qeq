"""Reconcile selected saved claims, without rerunning their numerical audits."""
import argparse
import datetime as dt
from fractions import Fraction
import hashlib
import json
from pathlib import Path
import statistics

ROOT = Path(__file__).resolve().parent.parent


def identity(path):
    data = path.read_bytes()
    return {"bytes": len(data), "sha256": hashlib.sha256(data).hexdigest()}


def rational(value):
    return Fraction(int(value["numerator"]), int(value["denominator"]))


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    args.output.mkdir(parents=True, exist_ok=False)
    sources = {}

    def load(relative):
        path = ROOT / relative
        sources[relative] = identity(path)
        return json.loads(path.read_text(encoding="utf-8-sig"))

    ordinary = load("ordinary_control_20260930_v1/comparison-v1/result.json")
    rows = ordinary["rows"]
    assert all(row["accepted"] for row in rows.values())
    base = rows["ordinary_abi32"]["cycles"]
    candidate = rows["selective_abi30_first"]["cycles"]
    assert candidate == rows["selective_abi30_repeat"]["cycles"]
    assert base == 3492203 and candidate == 3492173
    saved = base - candidate
    percent = Fraction(100 * saved, base)
    assert saved == 30
    assert float(percent) == ordinary["selective_vs_ordinary"]["cycle_saving_percent"]
    best_accurate = min(row["cycles"] for key, row in rows.items() if key.startswith("accurate_"))
    historical_percent = Fraction(100 * (best_accurate - candidate), best_accurate)
    assert abs(float(historical_percent) - ordinary["selective_vs_best_preserved_accurate"]["cycle_saving_percent"]) < 1e-12
    assert ordinary["ordinary_repetitions"] == 1
    assert not ordinary["new_contemporaneous_matched_repetitions"]
    assert not ordinary["publication_claim"]

    sparse = load("sparse_certificate_screen_20260930_v1/screen-v1/result.json")
    ch = sparse["problems"]["cho105"]
    wa = sparse["problems"]["water3000"]
    assert rational(ch["delta_upper"]) < 1
    assert rational(wa["delta_lower"]) > 1
    assert not sparse["primary_both_conditions_pass"]
    assert sparse["native_runs"] == sparse["new_solver_runs"] == 0

    direct = load("direct_reference_control_20260930_v1/audit-v1/result.json")
    assert not direct["publication_ready"] and not direct["native_speedup"]
    assert not direct["correction_raw_residuals_newly_recomputed"]
    timing_checks = {}
    for problem, record in direct["problems"].items():
        times = record["timings"]
        for arm, timing in times.items():
            observations = timing["observations"]
            assert len(observations) == 3
            assert statistics.median(observations) == timing["median"]
            assert min(observations) == timing["minimum"]
            assert max(observations) == timing["maximum"]
        assert max(times["dense"]["observations"]) < min(times["correction"]["observations"])
        assert record["all_dense_observations_below_all_correction_observations"]
        timing_checks[problem] = {arm: entry["median"] for arm, entry in times.items()}
    reference_decisions = sum(p["reference_decisions_verified"] for p in direct["problems"].values())
    correction_decisions = sum(p["correction_decisions_matched"] for p in direct["problems"].values())
    distinct_references = sum(p["distinct_direct_reference_vectors_independently_checked"] for p in direct["problems"].values())
    assert (reference_decisions, correction_decisions, distinct_references) == (90, 45, 4)

    certificate = load("charge_certificate_20260930_v1/LOCAL_CLOSURE.json")
    assert certificate["exact_state_enclosures"] == 150
    assert certificate["independent_direct_fraction_decisions"] == 30
    assert certificate["certified_under_explicit_arithmetic_assumptions"]
    assert not certificate["physical_model_certified"]
    assert not certificate["formal_software_verification"]
    assert not certificate["publication_ready"]

    anchors = [
        "fsai_reuse_decision_20260929_v1/DECISION.md",
        "fsai_cho_feasibility_20260929_v1/DECISION.md",
        "fsai_native_compile_20260929_v2/RESULT.md",
        "fsai_compact_control_compile_20260929_v1/RESULT.md",
        "sdk_physical0_specialization_20260930_v1/RESULT.md",
        "residual_charge_diagnostic_20260930_v1/RESULT.md",
        "endpoint_reader_20260930_v1/CLAIMS.md",
        "research_overnight_20260930_v1/WINDOW.md",
    ]
    for relative in anchors:
        sources[relative] = identity(ROOT / relative)
    result = {
        "status": "PASS_SELECTED_SAVED_COMPARISON_RECONCILIATION",
        "utc": dt.datetime.now(dt.timezone.utc).isoformat(),
        "sources": sources,
        "ordinary_comparison": {"cycles_saved": saved, "percent": float(percent),
                                "historical_accurate_only_percent": float(historical_percent)},
        "sparse_condition": {"cho_upper_below_one": True, "water_lower_above_one": True},
        "incremental_host_medians_seconds": timing_checks,
        "saved_audit_decisions": {"reference": reference_decisions, "correction_matched": correction_decisions,
                                  "distinct_raw_references": distinct_references},
        "limits": [
            "Checks saved comparison arithmetic and source identities, not independent raw numerical replay",
            "Markdown anchors are byte-identified, not semantically validated by this script",
            "Literature judgments remain a bounded human-readable source review",
            "No new native run, clock measurement, chemistry holdout, formal equivalence or external replication",
        ],
        "new_science_runs": 0, "native_actions": 0, "publication_ready": False,
    }
    with (args.output / "result.json").open("x", encoding="utf-8") as stream:
        json.dump(result, stream, indent=2, sort_keys=True)
    print(json.dumps(result, indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
