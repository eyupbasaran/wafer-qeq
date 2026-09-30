"""Recompute paper comparisons from preserved native and host cost ledgers."""
import argparse
import datetime as dt
import hashlib
import json
from pathlib import Path
import statistics

ROOT = Path(__file__).resolve().parent.parent


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    args.output.mkdir(parents=True, exist_ok=False)
    sources = {}

    def load(relative):
        raw = (ROOT / relative).read_bytes()
        sources[relative] = {"bytes": len(raw), "sha256": hashlib.sha256(raw).hexdigest()}
        return json.loads(raw)

    native = load("continuation_research_20260928/dense_longrun_1700_v1/terminal_audit_v1/join-capture-v1/stdout.txt")
    assert native["status"] == "PASS_INDEPENDENT_3000_ROW_COLD_SOLVE_ENDPOINT_WITH_CUSTODY"
    assert native["endpoint"]["endpoint_joint_pass"]
    assert native["replication_count"] == 1 and native["rows"] == 3000
    t = native["terminal"]
    assert (t["updates"], t["checkpoints"], t["H_products"]) == (52, 5, 57)
    assert t["whole_solve_clock"]["cycles"] == 26029679
    assert native["orchestration_wall_seconds"] == 54461.874154358986
    assert native["simulator_only"] and not native["hardware_execution"]
    assert not native["whole_trajectory_replayed"]
    assert not native["complete_runtime_CSR_persistence_verified"]
    assert native["no_comparative_speedup_established"]

    operator = load("continuation_research_20260926/sdk_compensated_comparison_v1/comparison-v1.json")
    cycles = {k: v["common_root_cycles"] for k, v in operator["records"].items()}
    assert cycles == {"dense": 792997, "sparse": 887739, "sdk": 715586}
    assert all(p["all_cases_pass_screen"] for p in operator["quality"].values())
    assert not operator["full_solver_speedup_proven"]
    assert not operator["instrumentation_equivalent"]
    assert operator["observations_per_arm"] == 1

    reuse = {}
    specs = [("water", "fsai_reuse_decision_20260929_v1", "all20", 776, 188, 296),
             ("cho", "fsai_cho_feasibility_20260929_v1", "all16", 351, 69, 104)]
    for name, directory, scope, base_H, fixed_H, products in specs:
        ledger = load(directory + "/summary-v1/COST_LEDGER.json")
        base = sorted((r for r in ledger["rows"] if r["scope"] == scope and r["arm"] == "jacobi-cubic"), key=lambda r: r["repeat"])
        fixed = sorted((r for r in ledger["rows"] if r["scope"] == scope and r["arm"] == "fixed-cubic"), key=lambda r: r["repeat"])
        assert [r["repeat"] for r in base] == [0, 1, 2] == [r["repeat"] for r in fixed]
        assert all(r["H"] == base_H for r in base)
        assert all(r["H"] == fixed_H and r["factor_products"] == products for r in fixed)
        savings = [100 * (1 - f["method_seconds"] / b["method_seconds"]) for b, f in zip(base, fixed)]
        ratio_medians = 100 * (1 - statistics.median(r["method_seconds"] for r in fixed) / statistics.median(r["method_seconds"] for r in base))
        if name == "water":
            assert all(0 < x < 10 for x in savings)
        else:
            assert sum(x < 0 for x in savings) == 2
            assert 64.38 < ratio_medians < 64.40
            assert statistics.median(savings) < 0
        reuse[name] = {"base_H": base_H, "fixed_H": fixed_H, "additional_factor_products": products,
                       "paired_savings_percent": savings, "ratio_of_medians_saving_percent": ratio_medians,
                       "median_paired_saving_percent": statistics.median(savings)}

    result = {"status": "PASS_NATIVE_AND_REUSE_SAVED_LEDGER_RECONCILIATION",
              "utc": dt.datetime.now(dt.timezone.utc).isoformat(), "sources": sources,
              "native_root_cycles": t["whole_solve_clock"]["cycles"], "operator_cycles": cycles,
              "reuse": reuse, "new_numerical_replay": False, "new_science_runs": 0,
              "publication_ready": False,
              "limits": "Saved ledger arithmetic only. Timing exclusions read from the preserved source reviews, not inferred by this script. No clocks remeasured, native job replayed or endpoints newly recomputed."}
    with (args.output / "result.json").open("x", encoding="utf-8") as stream:
        json.dump(result, stream, indent=2, sort_keys=True)
    print(json.dumps(result, indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
