"""Recheck six preserved profiling captures with packaged host-only M3 oracles."""
from __future__ import annotations

import argparse
import hashlib
import importlib
import json
from pathlib import Path, PurePosixPath
import sys

import numpy as np

RUNS = ("0-original", "1-off", "2-on", "3-on", "4-off", "5-original")


def require(value, message):
    if not bool(value):
        raise ValueError(message)


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def read_json(path):
    return json.loads(Path(path).read_text(encoding="utf-8"))


def main():
    here = Path(__file__).resolve().parent
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--evidence", type=Path, default=here.parent / "evidence-v1")
    parser.add_argument("--package-root", type=Path, default=here.parent / "package-v1")
    parser.add_argument("--analysis", type=Path, default=here / "analysis.json")
    parser.add_argument("--output", type=Path, default=here / "local_science_recheck.json")
    args = parser.parse_args()
    evidence, package = args.evidence.resolve(strict=True), args.package_root.resolve(strict=True)
    require(not args.output.exists(), "Output already exists; choose a fresh no-clobber path")
    manifest_hash = sha(package / "package_manifest.json")
    require(manifest_hash == sha(evidence / "package_manifest.json"), "Evidence/source package manifests differ")
    manifest = read_json(package / "package_manifest.json")
    require(manifest["schema"] == "qeq-profile-package-v1", "Wrong package schema")
    seen = set()
    for item in manifest["files"]:
        rel = PurePosixPath(item["path"])
        require(not rel.is_absolute() and ".." not in rel.parts and "\\" not in item["path"], "Unsafe package path")
        require(item["path"] not in seen, "Duplicate package path")
        seen.add(item["path"])
        path = package.joinpath(*rel.parts)
        require(not path.is_symlink() and path.resolve().is_relative_to(package), "Package path escapes root")
        require(path.is_file() and path.stat().st_size == item["bytes"] and sha(path) == item["sha256"],
                "Packaged source/data differs: " + item["path"])
    analysis_hash = sha(args.analysis)
    analysis = read_json(args.analysis)
    require(analysis["status"] == "validated", "Earlier timing analysis did not validate")
    # Importing the M3 host module does not import or invoke its SDK runtime path.
    # Suppress bytecode so this check never writes into the preserved package.
    sys.dont_write_bytecode = True
    experiment = package / "repo/experiments/006_cho105_sparse_wse"
    sys.path.insert(0, str(experiment))
    base = importlib.import_module("run_m3_pcg_full_solve")
    require(Path(base.__file__).resolve() == (experiment / "run_m3_pcg_full_solve.py").resolve(), "Wrong validator source")
    prepared = base.prepare_frame(package / "repo/data/generated/lammps-reaxff-cho105-exact-v1", timestep=0)
    inputs = base._input_hashes(prepared)
    expected = set(base.DeviceCapture.__dataclass_fields__) - {"cycles"}
    results = {}
    for run in RUNS:
        folder = evidence / "captures" / run
        record = read_json(folder / "result.json")
        raw_hash, result_hash = sha(folder / "raw.npz"), sha(folder / "result.json")
        require(record["status"] == "validated" and record["schema"] == "qeq-diagnostic-profile-capture-v1"
                and record["mode"] == run.split("-", 1)[1], run + ": capture status/ABI mismatch")
        require(record["raw_sha256"] == raw_hash and record["package_manifest_sha256"] == manifest_hash,
                run + ": raw/package hash mismatch")
        require(analysis["provenance"][run]["raw_sha256"] == raw_hash
                and analysis["provenance"][run]["result_sha256"] == result_hash,
                run + ": earlier analysis refers to different evidence")
        require(record["input_hashes"] == inputs, run + ": frozen input hashes differ")
        with np.load(folder / "raw.npz", allow_pickle=False) as archive:
            arrays = {key: archive[key].copy() for key in archive.files if not key.startswith("profile_")}
        require(set(arrays) == expected, run + ": scientific/timing capture fields differ")
        capture = base.DeviceCapture(**arrays, cycles=base._whole_cycles(arrays["time_words"], arrays["time_ref"]))
        checks = base.validate_single_capture("control", capture, prepared)
        for key in ("arrays", "timestamps", "iteration_traces", "full_solve_cycles"):
            require(checks[key] == record["validation"][key], run + ": local and recorded checks differ: " + key)
        results[run] = {"status": "passed", "raw_sha256": raw_hash, "result_sha256": result_hash,
            "full_solve_cycles": checks["full_solve_cycles"],
            "array_manifests_timestamps_iteration_checks_match": True,
            "local_chemistry_checks": checks["chemistry"],
            "local_chemistry_diagnostics_exactly_match_recorded": checks["chemistry"] == record["validation"]["chemistry"],
            "local_validation_sha256": hashlib.sha256(json.dumps(checks, sort_keys=True, separators=(",", ":")).encode()).hexdigest()}
    require(sha(args.analysis) == analysis_hash, "Earlier analysis changed during this check")
    output = {"schema": "qeq-profile-local-science-recheck-v1", "status": "passed",
        "independent_chemistry_oracles_rerun_locally": True, "checked_runs": list(RUNS), "results": results,
        "provenance": {"script_sha256": sha(__file__), "package_manifest_sha256": manifest_hash,
            "packaged_files_verified": len(seen), "original_analysis_sha256": analysis_hash,
            "host_validator_sha256": sha(base.__file__), "input_hashes": inputs,
            "python_version": sys.version, "numpy_version": np.__version__},
        "scope": ["All original single-capture scientific gates rerun for all six preserved captures.",
            "Uses the same frozen validators, ordered FP32 oracle, and independent KKT checks as the original experiment.",
            "This independent execution does not constitute a second independent validator implementation.",
            "Profile marker/repetition checks are supplied by the separately hashed original analysis.",
            "No simulator, SDK runtime, or remote operation was invoked; original analysis was left unchanged."]}
    with args.output.open("x", encoding="utf-8") as stream:
        json.dump(output, stream, indent=2, sort_keys=True)
        stream.write("\n")
    print(json.dumps({"status": "passed", "captures": len(results), "output": str(args.output.resolve()),
        "all_chemistry_diagnostics_match_recorded": all(v["local_chemistry_diagnostics_exactly_match_recorded"] for v in results.values())}))


if __name__ == "__main__":
    main()
