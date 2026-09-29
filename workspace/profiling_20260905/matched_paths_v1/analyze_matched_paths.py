"""Read-only local validation of four matched optimized control/exact captures.

No SDK runtime is imported or launched. Output is written only after every
gate passes, into an exclusively created analysis directory.
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import importlib.util
import json
from pathlib import Path, PurePosixPath
import sys

import numpy as np

HERE = Path(__file__).resolve().parent
RUNS = ("0-control", "1-exact", "2-exact", "3-control")
PAIRS = {"control": (RUNS[0], RUNS[3]), "exact": (RUNS[1], RUNS[2])}
TIMING_FIELDS = {"time_words", "time_ref", "gather_trace_words"}
EXPECTED_AUDIT = {"control": [0, 43, 43, 0, 0], "exact": [1, 43, 0, 43, 0]}
TIMING_HELPER_SHA256 = "304d7686685925ea522327c0986ab8c1c3f61b12e041f14604ea667ed1532e7e"
PARENT_HASHES = {
    "package_manifest_sha256": "60e46123e5763670f0340f0fedc6a4b5284c3292198407eb326b0395d449e4a3",
    "analysis_sha256": "d86067983d1184de70256a0eaf589ead89be8327590080b9922a2853caeaa7f4",
    "experiment_builds_sha256": "c0d5c78ef4feafd206d2a4fe13e62b3ed20b0f7c4f0305a0a6e2dfdcb8e16600",
    "materialization_reconciliation_sha256": "b22e41dbf40948f1dcf85693310fd6f506c6e8a0a21135048cb45a9a3704baa1",
}
PARENT_FILES = {
    "package_manifest_sha256": "provenance/parent_package_manifest.json",
    "analysis_sha256": "provenance/parent_analysis.json",
    "experiment_builds_sha256": "provenance/parent_experiment_builds.json",
    "materialization_reconciliation_sha256": "provenance/materialization_reconciliation.json",
}
OPTIMIZED_BUILD_SHA256 = "ce5d89b374892576240c690090bd5a2746e2c3ec8751f689e4216ad66f5b94fe"
OPTIMIZED_PRELOAD_SHA256 = "b2977a36d7e31897a265998a6ba9597493840fd709addb8e61264235876361cc"
SDK_SHA256 = "4700f1f4544e0e30b7751840394c517b18ceaf6f35847790ac0bf46f0bfa6b6a"
MATCHED_PACKAGE_SHA256 = "6d58216f8d7a7dab458471b58d2a13328d840591781c4d8f1f9c6460da763b1f"


def require(condition, message):
    if not bool(condition):
        raise ValueError(message)


def digest(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def read_json(path):
    return json.loads(Path(path).read_text(encoding="utf-8"))


def contained_path(root, relative):
    require(isinstance(relative, str) and bool(relative), "Empty/non-string manifest path")
    part = PurePosixPath(relative)
    require(not part.is_absolute() and all(p not in ("..", ".") for p in part.parts)
            and "\\" not in relative and ":" not in relative,
            f"Unsafe manifest path: {relative}")
    path = root.joinpath(*part.parts)
    require(not path.is_symlink() and path.resolve().is_relative_to(root.resolve()),
            f"Manifest path escapes package: {relative}")
    return path


def load_timing_helper():
    path = HERE.parent / "zero_fill_v1/analyze_zero_fill.py"
    require(digest(path) == TIMING_HELPER_SHA256, "Reviewed timing helper identity changed")
    sys.dont_write_bytecode = True
    spec = importlib.util.spec_from_file_location("matched_paths_reviewed_timing", path)
    require(spec is not None and spec.loader is not None, "Cannot load timing helper")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module, path


def bit_equal(first, second):
    return first.dtype == second.dtype and first.shape == second.shape and first.tobytes() == second.tobytes()


def check_audit(path, values):
    require(path in EXPECTED_AUDIT, "Unknown solve path")
    require(values.dtype == np.uint32 and values.shape == (105, 5), "Malformed path audit")
    require(np.all(values == np.asarray(EXPECTED_AUDIT[path], np.uint32)), f"Wrong {path} path audit")


def validate_package(root, package_root, helper):
    manifest_path = package_root / "package_manifest.json"
    manifest_hash = digest(manifest_path)
    require(manifest_hash == MATCHED_PACKAGE_SHA256, "Matched package differs from the frozen package")
    require(digest(root / "package_manifest.json") == manifest_hash,
            "Evidence and local package manifests differ")
    manifest = read_json(manifest_path)
    require(manifest.get("schema") == "qeq-matched-path-package-v1", "Wrong package schema")
    require(manifest.get("capture_order") == list(RUNS), "Wrong capture order")
    require(manifest.get("sdk_image_sha256") == SDK_SHA256, "SDK image differs from qualified parent")
    require(not any(p.is_symlink() for p in package_root.rglob("*")), "Symlink in source package")
    entries = {}
    for entry in manifest["files"]:
        relative = entry["path"]
        require(relative not in entries, f"Duplicate manifest path: {relative}")
        path = contained_path(package_root, relative)
        require(path.is_file() and path.stat().st_size == entry["bytes"]
                and digest(path) == entry["sha256"], f"Packaged file identity differs: {relative}")
        # Retrieved packages may omit source files. Any retrieved copy must match.
        retrieved = contained_path(root, relative)
        if retrieved.exists():
            require(retrieved.is_file() and retrieved.stat().st_size == entry["bytes"]
                    and digest(retrieved) == entry["sha256"], f"Retrieved package copy differs: {relative}")
        entries[relative] = entry
    actual = {p.relative_to(package_root).as_posix() for p in package_root.rglob("*") if p.is_file()}
    require(actual == set(entries) | {"package_manifest.json"}, "Unmanifested or missing package file")

    parents = {}
    for key, relative in PARENT_FILES.items():
        require(relative in entries, f"Parent evidence is not package-bound: {relative}")
        require(manifest["source_parent"][key] == PARENT_HASHES[key]
                and entries[relative]["sha256"] == PARENT_HASHES[key], f"Wrong qualified parent: {key}")
        parents[key] = read_json(package_root / relative)
    parent = parents["package_manifest_sha256"]
    analysis = parents["analysis_sha256"]
    builds = parents["experiment_builds_sha256"]
    reconciliation = parents["materialization_reconciliation_sha256"]
    require(analysis.get("schema") == "qeq-zero-fill-analysis-v1" and analysis.get("status") == "validated"
            and analysis.get("all_six_scientific_arrays_bitwise_equal") is True
            and analysis.get("scientific_gates_rerun_locally_for_all_six") is True,
            "Parent six-capture qualification is incomplete")
    require(analysis["provenance"]["package_manifest_sha256"] == PARENT_HASHES["package_manifest_sha256"]
            and analysis["provenance"]["experiment_builds_sha256"] == PARENT_HASHES["experiment_builds_sha256"],
            "Parent analysis provenance differs")
    require(parent["sdk_image_sha256"] == manifest["sdk_image_sha256"] == analysis["provenance"]["sdk_image_sha256"],
            "SDK lineage differs")
    source = manifest["experimental_source"]
    require(source == parent["experimental_arms"]["allbuffers"], "Source is not the qualified allbuffers candidate")
    for kind in ("pe", "layout"):
        require(source[kind] in entries and entries[source[kind]]["sha256"] == source[kind + "_sha256"],
                f"Optimized {kind} is not bound to package files")
    # Bind every inherited scientific reference and dataset file to the parent package.
    for entry in parent["files"]:
        relative = entry["path"]
        if relative == "run_campaign.py":
            # The new frozen manifest binds the authorized matched controller.
            require(relative in entries, "Matched controller is missing")
            continue
        require(relative in entries and entries[relative] == entry, f"Inherited parent file changed: {relative}")

    build = manifest["compiled_build"]
    require(build["path"] == "build", "Wrong shared build location")
    require(build["compiled_tree_sha256"] == OPTIMIZED_BUILD_SHA256
            and build["preload_tree_sha256"] == OPTIMIZED_PRELOAD_SHA256, "Wrong optimized build identity")
    parent_build = builds["arms"]["allbuffers"]
    require(parent_build["compiled_tree_sha256"] == OPTIMIZED_PRELOAD_SHA256
            and parent_build["parameters"] == build["parameters"], "Compiled parameters differ from parent")
    materialization = analysis["provenance"]["runtime_materialization"]["allbuffers"]
    require(materialization["postload_tree_sha256"] == OPTIMIZED_BUILD_SHA256
            and materialization["reconstructed_preload_sha256"] == OPTIMIZED_PRELOAD_SHA256
            and materialization["original_compiled_files_unchanged"] is True,
            "Parent materialization does not qualify the shared build")
    expected_generated = materialization["runtime_generated_files"]
    require(sorted(build["runtime_generated_files"], key=lambda x: x["path"])
            == sorted(expected_generated, key=lambda x: x["path"]), "Runtime-generated file ledger differs")
    require(reconciliation.get("status") == "passed"
            and reconciliation["arms"]["allbuffers"]["postload_tree_sha256"] == OPTIMIZED_BUILD_SHA256,
            "Parent reconciliation differs")
    for key, value in helper.PARAMS.items():
        require(int(build["parameters"][key]) == value, f"Wrong compiled parameter: {key}")
    require("ENABLE_PROFILE" not in build["parameters"], "Instrumented build is outside this comparison")
    for location in (package_root / "build", root / "build"):
        require(helper.compiled_tree_hash(location) == OPTIMIZED_BUILD_SHA256, "Shared build bytes differ")
        require(helper.compiled_tree_hash(location, excluded=helper.RUNTIME_GENERATED)
                == OPTIMIZED_PRELOAD_SHA256, "Pre-load build reconstruction differs")
        require(read_json(location / "out.json")["params"] == build["parameters"], "out.json parameters differ")

    # The generator's reversible edit ledger is evidence, never executable input.
    derivation_relative = manifest["driver_derivation"]
    if isinstance(derivation_relative, dict):
        derivation_relative = derivation_relative["path"]
    require(derivation_relative in entries, "Driver derivation is not package-bound")
    derivation = read_json(package_root / derivation_relative)
    require(derivation["schema"] == "qeq-matched-driver-derivation-v1"
            and derivation["exact_byte_reversal_verified"] is True, "Driver derivation gate failed")
    require(derivation["source_sha256"] == entries["run_profile.py"]["sha256"]
            and derivation["generated_sha256"] == entries["run_matched_paths.py"]["sha256"],
            "Driver derivation does not bind the actual source/generated files")
    original = (package_root / "run_profile.py").read_text(encoding="utf-8")
    changed = original
    for operation in derivation["operations"]:
        require(hashlib.sha256(changed.encode()).hexdigest() == operation["before_sha256"]
                and changed.count(operation["old"]) == operation["occurrences"] == 1,
                "Driver edit ledger precondition differs")
        changed = changed.replace(operation["old"], operation["new"], 1)
        require(hashlib.sha256(changed.encode()).hexdigest() == operation["after_sha256"],
                "Driver edit ledger output differs")
    require(changed.encode() == (package_root / "run_matched_paths.py").read_bytes(), "Driver ledger has unrecorded changes")
    return manifest, manifest_hash, entries


def validate_completion(root):
    require(not (root / "failure.json").exists(), "Matched campaign has a failure record")
    record = read_json(root / "completed.json")
    require(record.get("status") == "four-matched-path-captures-complete"
            and record.get("runs") == list(RUNS), "Matched campaign is incomplete")
    require({p.name for p in (root / "captures").iterdir()} == set(RUNS), "Unexpected or missing capture namespace")
    return record


def validate_execution_records(root, manifest_hash, file_count, captures):
    preflight = read_json(root / "preflight.json")
    require(preflight.get("status") == "passed" and preflight.get("package_manifest_sha256") == manifest_hash
            and preflight.get("compiled_tree_sha256") == OPTIMIZED_BUILD_SHA256
            and preflight.get("sdk_image_sha256") == SDK_SHA256
            and preflight.get("files_verified") == file_count
            and preflight.get("compilation_invoked") is False
            and preflight.get("physical_endpoint", "missing") is None, "Preflight evidence differs")
    remote_roots, result = set(), {}
    for run in RUNS:
        record_path = root / "logs" / (run + ".json")
        record = read_json(record_path)
        require(record.get("run") == run and record.get("automatic_retry") is False
                and record.get("exit_code") == 0 and "error" not in record,
                f"{run}: execution log has failure/retry or wrong identity")
        require(record.get("log_sha256") == digest(root / "logs" / (run + ".log")), f"{run}: log hash differs")
        require(record.get("cycles") == captures[run].cycles, f"{run}: logged cycle count differs")
        require(not (root / "captures" / run / "failure.json").exists(), f"{run}: capture failure exists")
        command = record["command"]
        require(isinstance(command, list) and len(command) == 10, f"{run}: unexpected command shape")
        remote_root = PurePosixPath(command[3]).parent
        require(remote_root.is_absolute() and ".." not in remote_root.parts, f"{run}: unsafe command root")
        expected = ["/home/ubuntu/software/cerebras/sdk/cs_sdk/cs_python", str(remote_root / "run_matched_paths.py"),
                    "--compiled", str(remote_root / "build"), "--output", str(remote_root / "captures" / run),
                    "--profile", "original", "--solve-path", run.split("-", 1)[1]]
        require(command == expected, f"{run}: launch command differs from the frozen matched driver contract")
        remote_roots.add(str(remote_root))
        result[run] = {"record_sha256": digest(record_path), "log_sha256": record["log_sha256"],
                       "exit_code": 0, "automatic_retry": False}
    require(len(remote_roots) == 1, "Capture commands use different remote namespaces")
    return {"preflight": preflight, "preflight_sha256": digest(root / "preflight.json"),
            "remote_root": next(iter(remote_roots)), "captures": result}


def analyze(root, package_root):
    root, package_root = root.resolve(strict=True), package_root.resolve(strict=True)
    helper, helper_path = load_timing_helper()
    manifest, manifest_hash, entries = validate_package(root, package_root, helper)
    completion = validate_completion(root)
    base, prepared = helper.load_reference(package_root)
    inputs = base._input_hashes(prepared)
    expected_keys = set(base.DeviceCapture.__dataclass_fields__) - {"cycles"}
    science_fields = sorted(expected_keys - TIMING_FIELDS - {"path_audit"})
    require(len(science_fields) == 14, "Frozen science-field contract changed")
    arrays, captures, timings, records, validations = {}, {}, {}, {}, {}
    for run in RUNS:
        path = run.split("-", 1)[1]
        folder = root / "captures" / run
        record = read_json(folder / "result.json")
        require(record.get("schema") == "qeq-matched-path-capture-v1"
                and record.get("status") == "validated" and record.get("mode") == "original"
                and record.get("solve_path") == path, f"{run}: capture ABI/status/path differs")
        require(record["raw_sha256"] == digest(folder / "raw.npz"), f"{run}: raw identity differs")
        require(record["package_manifest_sha256"] == manifest_hash, f"{run}: package identity differs")
        require(record["compiled_tree_sha256"] == OPTIMIZED_BUILD_SHA256
                and record["compiled_params"] == manifest["compiled_build"]["parameters"], f"{run}: shared build differs")
        require(record["input_hashes"] == inputs, f"{run}: frozen input identity differs")
        with np.load(folder / "raw.npz", allow_pickle=False) as archive:
            require(set(archive.files) == expected_keys, f"{run}: raw field set differs")
            data = {key: archive[key].copy() for key in archive.files}
        require(data["stats"].shape == (105, 8) and np.all(data["stats"] == helper.STATS), f"{run}: frozen stats differ")
        check_audit(path, data["path_audit"])
        for key in science_fields:
            require(np.all(np.isfinite(data[key])), f"{run}: nonfinite science field {key}")
        timing = helper.timing(data)
        capture = base.DeviceCapture(**data, cycles=timing["whole_cycles"])
        validation = base.validate_single_capture(path, capture, prepared)
        for key in ("arrays", "timestamps", "iteration_traces", "full_solve_cycles"):
            require(record["validation"][key] == validation[key], f"{run}: recorded {key} differs from local validation")
        arrays[run], captures[run], timings[run] = data, capture, timing
        records[run], validations[run] = record, validation

    execution = validate_execution_records(root, manifest_hash, len(entries), captures)

    for run in RUNS[1:]:
        for key in science_fields:
            require(bit_equal(arrays[RUNS[0]][key], arrays[run][key]), f"{run}: strict bitwise parity failed: {key}")
    pair_gates = {
        "forward": base.validate_control_and_exact(captures[RUNS[0]], captures[RUNS[1]], prepared),
        "reverse": base.validate_control_and_exact(captures[RUNS[3]], captures[RUNS[2]], prepared),
    }
    replications, measurements = {}, {}
    for path, pair in PAIRS.items():
        first, second = pair
        replications[path] = {
            "runs": list(pair),
            "original_replication_gate": base._replication_gate(path, captures[first], captures[second]),
            **helper.compare_repeats(timings[first], timings[second]),
        }
        t = timings[first]
        last = int(np.argmax(t["end"]))
        measurements[path] = {
            "whole_cycles": t["whole_cycles"], "repeat_cycles": [timings[r]["whole_cycles"] for r in pair],
            "per_pe_whole_duration_cycles": helper.stats(t["duration"]),
            "latest_finishing_pe": {"rank": last, "x": last % 15, "y": last // 15,
                "ties": np.flatnonzero(t["end"] == t["end"].max()).tolist(),
                "local_duration_cycles": int(t["duration"][last]),
                "start_skew_cycles": int(t["start"][last] - t["start"].min())},
            "gather_p_partial_timing": {"count": 43,
                "per_call_envelope_cycles": t["gather_envelopes"].tolist(),
                "sum_call_envelope_cycles": int(t["gather_envelopes"].sum()),
                "per_pe_sum_duration_cycles": helper.stats(t["gather_duration"].sum(axis=1))},
        }
    control, exact = measurements["control"]["whole_cycles"], measurements["exact"]["whole_cycles"]
    comparison = helper.comparison("control", "exact", control, exact)
    comparison.update({"control_full_solve_cycles": control, "exact_full_solve_cycles": exact,
        "exact_minus_control_cycles": exact - control, "exact_over_control_ratio": exact / control,
        "faster_path": "tie" if exact == control else ("exact" if exact < control else "control")})
    return {
        "schema": "qeq-matched-path-analysis-v1", "status": "validated", "runs": list(RUNS),
        "all_four_scientific_arrays_bitwise_equal": True, "compared_scientific_fields": science_fields,
        "scientific_gates_rerun_locally_for_all_four": True, "signed_zero_canonicalization": False,
        "expected_path_audit": EXPECTED_AUDIT, "frozen_stats": helper.STATS.tolist(),
        "measurements": measurements, "comparison": comparison, "comparisons": [comparison],
        "replications": replications, "pair_gates": pair_gates,
        "independent_scientific_validation": validations,
        "provenance": {"package_manifest_sha256": manifest_hash,
            "sdk_image_sha256": manifest["sdk_image_sha256"], "compiled_build": manifest["compiled_build"],
            "experimental_source": manifest["experimental_source"], "source_parent": manifest["source_parent"],
            "inputs": inputs, "completion": completion, "completion_sha256": digest(root / "completed.json"),
            "execution": execution,
            "analyzer_sha256": digest(Path(__file__)), "timing_helper_sha256": digest(helper_path),
            "reference_validator_sha256": entries["repo/experiments/006_cho105_sparse_wse/run_m3_pcg_full_solve.py"]["sha256"],
            "captures": {run: {"solve_path": records[run]["solve_path"], "raw_sha256": records[run]["raw_sha256"],
                "result_sha256": digest(root / "captures" / run / "result.json")} for run in RUNS}},
        "interpretation": [
            "Both solve paths use the same qualified optimized allbuffers image and unchanged PCG settings.",
            "Full-solver cycle comparison uses the corrected cross-PE whole-interval envelope.",
            "The 43 gather_p intervals exclude preparation and other communication; they include scheduling and waiting.",
            "Summed gather envelopes are partial diagnostics, not an additive cross-PE causal decomposition.",
            "Four fresh captures establish two deterministic repetitions per path for CHO105 frame zero in the Fabric Simulator.",
            "Larger systems, physical hardware performance, and algorithmic novelty remain outside this measurement.",
        ],
    }


def write_outputs(output, result):
    output.mkdir(parents=False, exist_ok=False)
    with (output / "analysis.json").open("x", encoding="utf-8") as stream:
        json.dump(result, stream, indent=2, sort_keys=True)
        stream.write("\n")
    with (output / "comparisons.csv").open("x", encoding="utf-8", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=list(result["comparison"]))
        writer.writeheader()
        writer.writerow(result["comparison"])
    with (output / "gather_events.csv").open("x", encoding="utf-8", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=["solve_path", "event", "envelope_cycles"])
        writer.writeheader()
        for path, measurement in result["measurements"].items():
            for event, cycles in enumerate(measurement["gather_p_partial_timing"]["per_call_envelope_cycles"]):
                writer.writerow({"solve_path": path, "event": event, "envelope_cycles": cycles})


def self_test():
    helper, _ = load_timing_helper()
    inherited = helper.self_test()
    cases = 0
    for path, audit in EXPECTED_AUDIT.items():
        values = np.tile(np.asarray(audit, np.uint32), (105, 1))
        check_audit(path, values)
        cases += 1
        wrong = values.copy()
        wrong[42, 2] ^= np.uint32(1)
        try:
            check_audit(path, wrong)
        except ValueError:
            cases += 1
        else:
            raise AssertionError("Incorrect path audit was accepted")
    require(not bit_equal(np.asarray([0.0], np.float32), np.asarray([-0.0], np.float32)),
            "Signed-zero parity was relaxed")
    require(not bit_equal(np.asarray([1], np.uint32), np.asarray([1], np.int32)), "Dtype parity was relaxed")
    cases += 2
    for path in ("../escape", "/absolute", "C:/absolute", "unsafe\\path"):
        try:
            contained_path(HERE, path)
        except ValueError:
            cases += 1
        else:
            raise AssertionError("Unsafe manifest path was accepted")
    for before, after, sign in ((100, 80, 1), (100, 120, -1), (100, 100, 0)):
        c = helper.comparison("control", "exact", before, after)
        require(np.sign(c["cycle_reduction_percent"]) == sign, "Comparison direction is wrong")
        cases += 1
    return {"status": "passed", "matched_path_cases": cases, "reviewed_timing_tests": inherited,
            "scope": "Synthetic local path audits, strict parity, manifest paths, comparison signs, and timestamp/repeat tests"}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path)
    parser.add_argument("--package-root", type=Path)
    parser.add_argument("--output", type=Path)
    parser.add_argument("--self-test", action="store_true")
    args = parser.parse_args()
    if args.self_test:
        print(json.dumps(self_test(), indent=2))
        return
    if args.root is None or args.package_root is None or args.output is None:
        parser.error("--root, --package-root and --output are required")
    result = analyze(args.root, args.package_root)
    write_outputs(args.output.absolute(), result)
    print(json.dumps({"status": result["status"], "comparison": result["comparison"],
                      "output": str(args.output.absolute())}, indent=2))


if __name__ == "__main__":
    main()
