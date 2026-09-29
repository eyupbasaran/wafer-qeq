"""Real-frame negative-gate audit; no source execution and no preserved edits."""
from dataclasses import replace
import hashlib
import json
from pathlib import Path
import sys
import time

import numpy as np
from scipy import sparse

OUT = Path(__file__).resolve().parent
HERE = OUT.parent
sys.path.insert(0, str(HERE))
import sparse_validation as sv


def main():
    started = time.perf_counter()
    validated = json.loads((HERE / "validation-v1/validation.json").read_text(encoding="utf-8"))
    assert validated["status"] == "PASS_SOURCE_FRAME"
    assert sv.digest(HERE / "sparse_validation.py") == validated["script_sha256"]
    inputs = {key: Path(value["path"]) for key, value in validated["inputs"].items()}
    for key, path in inputs.items():
        assert sv.digest(path) == validated["inputs"][key]["sha256"], key
    with (OUT / "intent.json").open("x", encoding="utf-8") as stream:
        json.dump({"scope": "Baseline plus real-frame in-memory negative mutations; no science runtime",
                   "validator_sha256": validated["script_sha256"],
                   "script_sha256": sv.digest(Path(__file__)),
                   "inputs": validated["inputs"]}, stream, indent=2)
    frame = sv.parse_export(inputs["export"])
    matrix = sv.assemble_csr(frame)
    stock = sv.parse_dump(inputs["stock_dump"])
    exported = sv.parse_dump(inputs["export_dump"])
    candidate = sparse.load_npz(inputs["candidate_matrix"])
    with np.load(inputs["candidate_vectors"], allow_pickle=False) as archive:
        cv = {key: archive[key] for key in archive.files}
    identical = sv.same_bytes(inputs["stock_dump"], inputs["export_dump"])
    results = []

    def evaluate(name, f=frame, c=candidate, expected=None):
        value = sv.evaluate(f, matrix, stock, exported, c, cv, byte_identical=identical)
        passed = (value["status"] == "PASS_SOURCE_FRAME") if expected is None else (
            value["status"] == "FAIL" and expected in value["failed_gates"])
        results.append({"case": name, "expected_failure_gate": expected,
                        "observed_status": value["status"], "failed_gates": value["failed_gates"],
                        "audit_passed": passed})
        return value

    baseline = evaluate("unaltered_real_frame_baseline")
    values = frame.values.copy(); values[0, 12] += 1e-3
    evaluate("source_charge_plus_1e-3", replace(frame, values=values), expected="source_charge_algebra")
    values = frame.values.copy(); values[0, 8] = 1e-3
    evaluate("nonzero_source_predictor", replace(frame, values=values), expected="fresh_zero_predictors")
    values = frame.values.copy(); values[0, 10] += 1e-3
    evaluate("source_s_solution_plus_1e-3", replace(frame, values=values), expected="fresh_source_residual_s")
    evaluate("capped_source_count", replace(frame, metadata={**frame.metadata, "matvecs_s": "400"}), expected="source_count_convergence")
    evaluate("wrong_fix_identity", replace(frame, metadata={**frame.metadata, "fix_id": "other"}), expected="source_fix_id")
    row = 0
    row_indices = candidate.indices[candidate.indptr[row]:candidate.indptr[row+1]]
    column = int(row_indices[row_indices != row][0])
    perturbed = candidate.copy()
    perturbed[row, column] += 1e-3
    perturbed[column, row] += 1e-3
    evaluate("symmetric_candidate_edge_plus_1e-3", c=perturbed, expected="candidate_matrix_values")
    del perturbed
    removed = candidate.copy()
    removed[row, column] = 0.
    removed[column, row] = 0.
    removed.eliminate_zeros()
    evaluate("symmetric_candidate_edge_removed", c=removed, expected="candidate_exact_pattern")
    del removed

    # Prefix-only fixture is deliberately rejected on the wrong RHS sign at the
    # first atom, before its missing trailing records could become relevant.
    prefix = []
    with inputs["export"].open("r", encoding="ascii") as stream:
        for line in stream:
            prefix.append(line)
            if line.rstrip("\r\n") == sv.ATOM_HEADER:
                fields = stream.readline().split()
                assert fields[9] == "-1"
                fields[9] = "1"
                prefix.append(" ".join(fields) + "\n")
                break
    wrong_rhs = OUT / "wrong_source_bt_prefix.wqeq"
    with wrong_rhs.open("x", encoding="ascii") as stream:
        stream.writelines(prefix)
    try:
        sv.parse_export(wrong_rhs)
        exception = None
        rejected = False
    except ValueError as exc:
        exception = str(exc)
        rejected = "source requires exact b_s=-chi and b_t=-1" in exception
    results.append({"case": "wrong_native_bt_sign_parser", "expected_failure": "exact source RHS sign check before truncation",
                    "observed_exception": exception, "audit_passed": rejected})

    for key, path in inputs.items():
        assert sv.digest(path) == validated["inputs"][key]["sha256"], key
    assert sv.digest(HERE / "sparse_validation.py") == validated["script_sha256"]
    record = {"schema": "water3000-real-frame-validator-mutation-audit-v1",
              "status": "PASS_MUTATION_AUDIT" if all(r["audit_passed"] for r in results) else "FAIL",
              "validator_sha256": validated["script_sha256"],
              "script_sha256": sv.digest(Path(__file__)), "cases": results,
              "baseline_gates": baseline["gates"], "host_seconds": time.perf_counter()-started,
              "limits": "Finite targeted mutation set, not exhaustive proof of validator correctness; same implementation is called under controlled input mutations. No source runtime, scientific trajectory or device experiment.",
              "preserved_inputs_unchanged": True}
    with (OUT / "mutation-audit.json").open("x", encoding="utf-8") as stream:
        json.dump(record, stream, indent=2, allow_nan=False)
    print(json.dumps({"status": record["status"], "cases": results,
                      "host_seconds": record["host_seconds"]}, indent=2))
    return 0 if record["status"] == "PASS_MUTATION_AUDIT" else 2


if __name__ == "__main__":
    raise SystemExit(main())
