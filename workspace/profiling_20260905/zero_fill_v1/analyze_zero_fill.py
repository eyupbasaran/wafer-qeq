"""Locally validate six zero-fill ablation captures; never imports the SDK runtime."""
from __future__ import annotations

import argparse
import csv
import hashlib
import importlib
import json
from pathlib import Path, PurePosixPath
import sys

import numpy as np

ARMS = ("baseline", "vector210", "allbuffers")
RUNS = ("0-baseline", "1-vector210", "2-allbuffers", "3-allbuffers", "4-vector210", "5-baseline")
PAIRS = {"baseline": (RUNS[0], RUNS[5]), "vector210": (RUNS[1], RUNS[4]), "allbuffers": (RUNS[2], RUNS[3])}
N, WIDTH, HEIGHT, GATHERS = 105, 15, 7, 43
MASK, HALF = (1 << 48) - 1, 1 << 47
PARAMS = {"width": WIDTH, "height": HEIGHT, "N": N, "MAX_DEGREE": 66,
          "REDUCE_COLOR_ID": 8, "REPLACE_INTERVAL": 8, "MAX_GATHER_RECORDS": 128}
STATS = np.asarray([43, 41, 43, 0, 0, 0, 6, 7], np.uint32)
TIMING_FIELDS = {"time_words", "time_ref", "gather_trace_words"}
RUNTIME_GENERATED = {
    "generated/MEMCPY_XY_ROUTES.elf": (824, "8024512e9f6709a390df9cbf18c02f42128da3adad44dcbd67e8f45219d8d807"),
    "generated/coord.elf": (2328, "10b2713fd85969a73da3eabd69e5e282fefc95db4f595fb79d04545370a36731"),
    "generated/default.elf": (52720, "dd18cded9615fd59cf2ae0907b7b1a24f95fb68b2acd626fe52ca46eca77e079"),
}


def require(value, message):
    if not bool(value):
        raise ValueError(message)


def digest(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def compiled_tree_hash(root, excluded=()):
    require(not any(p.is_symlink() for p in root.rglob('*')), f'Symlink in retrieved compiled tree: {root}')
    files=sorted((p for p in root.rglob('*') if p.is_file() and p.relative_to(root).as_posix() not in excluded),
                 key=lambda p:p.relative_to(root).as_posix())
    require(bool(files), f'Empty retrieved compiled tree: {root}')
    return hashlib.sha256(''.join(f'{digest(p)}  ./{p.relative_to(root).as_posix()}\n' for p in files).encode()).hexdigest()


def reconcile_materialization(root, build):
    tree = root / build['build_relpath']
    observed = {p.relative_to(tree).as_posix() for p in (tree / 'generated').rglob('*') if p.is_file()}
    require(observed == set(RUNTIME_GENERATED), 'Runtime-generated file set differs from reviewed three ELFs')
    additions = []
    for relative, (size, expected_hash) in RUNTIME_GENERATED.items():
        path = tree / relative
        require(path.stat().st_size == size and digest(path) == expected_hash,
                f'Runtime-generated identity differs: {relative}')
        additions.append({'path': relative, 'bytes': size, 'sha256': expected_hash})
    pre_hash = compiled_tree_hash(tree, excluded=RUNTIME_GENERATED)
    require(pre_hash == build['compiled_tree_sha256'], 'Original compiled files do not reconstruct recorded pre-load hash')
    return {'reconstructed_preload_sha256': pre_hash, 'postload_tree_sha256': compiled_tree_hash(tree),
            'runtime_generated_files': additions, 'original_compiled_files_unchanged': True}


def read_json(path):
    return json.loads(Path(path).read_text(encoding="utf-8"))


def bit_equal(a, b):
    return a.dtype == b.dtype and a.shape == b.shape and a.tobytes() == b.tobytes()


def contained_path(root, relative):
    part = PurePosixPath(relative)
    require(not part.is_absolute() and ".." not in part.parts and "\\" not in relative,
            f"Invalid manifest path: {relative}")
    path = root.joinpath(*part.parts)
    require(not path.is_symlink() and path.resolve().is_relative_to(root.resolve()),
            f"Manifest path escapes package: {relative}")
    return path


def validate_package(root, package_root):
    manifest_path = root / "package_manifest.json"
    package_hash = digest(manifest_path)
    require(package_hash == digest(package_root / "package_manifest.json"),
            "Evidence and local source package manifests differ")
    manifest = read_json(manifest_path)
    require(manifest.get("schema") == "qeq-zero-fill-package-v1", "Wrong package schema")
    require(set(manifest["experimental_arms"]) == set(ARMS), "Wrong package arm set")
    seen = {}
    for entry in manifest["files"]:
        relative = entry["path"]
        require(relative not in seen, f"Duplicate manifest path: {relative}")
        path = contained_path(package_root, relative)
        require(path.is_file() and path.stat().st_size == entry["bytes"]
                and digest(path) == entry["sha256"], f"Packaged file mismatch: {relative}")
        seen[relative] = entry
    for arm, definition in manifest["experimental_arms"].items():
        for kind in ("layout", "pe"):
            relative = definition[kind]
            require(relative in seen and seen[relative]["sha256"] == definition[kind + "_sha256"],
                    f"{arm}: source identity is not bound to package files")
    builds_path = root / "experiment_builds.json"
    builds = read_json(builds_path)
    require(builds.get("schema") == "qeq-zero-fill-builds-v1"
            and builds.get("package_manifest_sha256") == package_hash, "Wrong build manifest identity")
    require(set(builds["arms"]) == set(ARMS), "Wrong build arm set")
    common_params = None
    for arm, build in builds["arms"].items():
        definition = manifest["experimental_arms"][arm]
        require(build["build_relpath"] == "builds/" + arm, f"{arm}: wrong build namespace")
        reconcile_materialization(root, build)
        for kind in ("layout", "pe"):
            require(build[kind + "_sha256"] == definition[kind + "_sha256"], f"{arm}: build source differs")
        params = build["parameters"]
        for key, value in PARAMS.items():
            require(int(params[key]) == value, f"{arm}: wrong compiled {key}")
        require("ENABLE_PROFILE" not in params, f"{arm}: unexpected instrumented build")
        if common_params is None:
            common_params = params
        require(params == common_params, f"{arm}: compile parameters differ across arms")
    return manifest, builds, package_hash


def load_reference(package_root):
    # These are the byte-verified packaged host validators, not a runtime launch.
    # Suppress bytecode writes so preserved package contents remain untouched.
    sys.dont_write_bytecode = True
    exp = package_root / "repo/experiments/006_cho105_sparse_wse"
    sys.path.insert(0, str(exp))
    base = importlib.import_module("run_m3_pcg_full_solve")
    require(Path(base.__file__).resolve() == (exp / "run_m3_pcg_full_solve.py").resolve(),
            "Unexpected validator module was already imported")
    prepared = base.prepare_frame(package_root / "repo/data/generated/lammps-reaxff-cho105-exact-v1", timestep=0)
    return base, prepared


def decode48(words):
    require(words.dtype == np.uint16 and words.shape[-1] == 3, "Malformed u48 words")
    values = words.astype(np.uint64)
    return values[..., 0] | (values[..., 1] << np.uint64(16)) | (values[..., 2] << np.uint64(32))


def relative48(words, reference):
    values = (decode48(words) - reference.astype(np.uint64)) & np.uint64(MASK)
    require(np.all(values < HALF), "Timestamp precedes reference or exceeds half-wrap window")
    return values.astype(np.int64)


def timing(arrays):
    expected = {"time_words": (N, 6), "time_ref": (N, 3), "gather_trace_words": (N, 128, 6)}
    for key, shape in expected.items():
        require(arrays[key].dtype == np.uint16 and arrays[key].shape == shape, f"Malformed {key}")
    rank = np.arange(N)
    correction = WIDTH + HEIGHT - 2 - (rank % WIDTH + rank // WIDTH)
    reference = (decode48(arrays["time_ref"]) - correction.astype(np.uint64)) & np.uint64(MASK)
    start = relative48(arrays["time_words"][:, :3], reference)
    end = relative48(arrays["time_words"][:, 3:], reference)
    require(np.all(end > start), "Invalid whole duration")
    gather = arrays["gather_trace_words"]
    require(np.all(gather[:, GATHERS:] == 0), "Nonzero unused gather records")
    gs = relative48(gather[:, :GATHERS, :3], reference[:, None])
    ge = relative48(gather[:, :GATHERS, 3:], reference[:, None])
    require(np.all(gs >= start[:, None]) and np.all(ge <= end[:, None])
            and np.all(ge > gs) and np.all(ge[:, :-1] <= gs[:, 1:]), "Invalid gather boundaries")
    return {"start": start, "end": end, "duration": end - start,
            "gather_start": gs, "gather_end": ge, "gather_duration": ge - gs,
            "gather_envelopes": ge.max(axis=0) - gs.min(axis=0),
            "whole_cycles": int(end.max() - start.min())}


def compare_repeats(first, second):
    origins = (int(first["start"].min()), int(second["start"].min()))
    for key in ("start", "end", "gather_start", "gather_end"):
        require(np.array_equal(first[key] - origins[0], second[key] - origins[1]),
                f"Repeat differs after one common start origin: {key}")
    for key in ("duration", "gather_duration", "gather_envelopes"):
        require(np.array_equal(first[key], second[key]), f"Repeat durations differ: {key}")
    require(first["whole_cycles"] == second["whole_cycles"], "Repeat whole envelopes differ")
    return {"whole_start_aligned_timing_identical": True, "per_pe_durations_identical": True,
            "gather_durations_and_envelopes_identical": True, "reference_to_start_cycles": list(origins)}


def stats(values):
    return {"min": int(np.min(values)), "median": float(np.median(values)),
            "mean": float(np.mean(values)), "max": int(np.max(values))}


def comparison(before, after, before_cycles, after_cycles):
    require(before_cycles > 0 and after_cycles > 0, "Nonpositive comparison duration")
    return {"baseline": before, "candidate": after, "baseline_cycles": before_cycles,
            "candidate_cycles": after_cycles, "cycles_saved": before_cycles - after_cycles,
            "cycle_reduction_percent": 100.0 * (before_cycles - after_cycles) / before_cycles,
            "speedup": before_cycles / after_cycles}


def analyze(root, package_root):
    root, package_root = root.resolve(strict=True), package_root.resolve(strict=True)
    manifest, builds, package_hash = validate_package(root, package_root)
    materialization = {arm: reconcile_materialization(root, build) for arm, build in builds['arms'].items()}
    base, prepared = load_reference(package_root)
    expected_inputs = base._input_hashes(prepared)
    expected_keys = set(base.DeviceCapture.__dataclass_fields__) - {"cycles"}
    science_fields = sorted(expected_keys - TIMING_FIELDS)
    arrays, records, timings, validation = {}, {}, {}, {}
    for run in RUNS:
        arm = run.split("-", 1)[1]
        folder = root / "captures" / run
        record = read_json(folder / "result.json")
        require(record.get("schema") == "qeq-diagnostic-profile-capture-v1"
                and record.get("status") == "validated" and record.get("mode") == "original",
                f"{run}: wrong capture ABI/status")
        require(record["raw_sha256"] == digest(folder / "raw.npz"), f"{run}: raw hash mismatch")
        require(record["package_manifest_sha256"] == package_hash, f"{run}: wrong package identity")
        build = builds["arms"][arm]
        require(record["compiled_tree_sha256"] == materialization[arm]["postload_tree_sha256"]
                and record["compiled_params"] == build["parameters"], f"{run}: wrong arm build")
        require(record["input_hashes"] == expected_inputs, f"{run}: input hashes differ from frozen dataset")
        with np.load(folder / "raw.npz", allow_pickle=False) as archive:
            require(set(archive.files) == expected_keys, f"{run}: raw ABI keys differ")
            data = {key: archive[key].copy() for key in archive.files}
        require(data["stats"].shape == (N, 8) and np.all(data["stats"] == STATS), f"{run}: frozen stats differ")
        t = timing(data)
        capture = base.DeviceCapture(**data, cycles=t["whole_cycles"])
        checks = base.validate_single_capture("control", capture, prepared)
        require(record["validation"]["arrays"] == checks["arrays"], f"{run}: reported scientific manifest differs")
        require(record["validation"]["timestamps"] == checks["timestamps"], f"{run}: reported timing checks differ")
        require(record["validation"]["full_solve_cycles"] == t["whole_cycles"], f"{run}: reported cycles differ")
        arrays[run], records[run], timings[run], validation[run] = data, record, t, checks
    for run in RUNS[1:]:
        for key in science_fields:
            require(bit_equal(arrays[RUNS[0]][key], arrays[run][key]), f"{run}: bitwise parity failed: {key}")
    repetitions, measurements = {}, {}
    for arm, pair in PAIRS.items():
        first, second = pair
        require(records[first]["compiled_tree_sha256"] == records[second]["compiled_tree_sha256"],
                f"{arm}: build changed between repeats")
        repetitions[arm] = {"runs": list(pair), **compare_repeats(timings[first], timings[second])}
        t = timings[first]
        last = int(np.argmax(t["end"]))
        measurements[arm] = {"whole_cycles": t["whole_cycles"], "repeat_cycles": [timings[r]["whole_cycles"] for r in pair],
            "per_pe_whole_duration_cycles": stats(t["duration"]),
            "latest_finishing_pe": {"rank": last, "x": last % WIDTH, "y": last // WIDTH,
                "ties": np.flatnonzero(t["end"] == t["end"].max()).tolist(),
                "local_duration_cycles": int(t["duration"][last]),
                "start_skew_cycles": int(t["start"][last] - t["start"].min())},
            "gather_p_partial_timing": {"count": GATHERS, "per_call_envelope_cycles": t["gather_envelopes"].tolist(),
                "sum_call_envelope_cycles": int(t["gather_envelopes"].sum()),
                "per_pe_sum_duration_cycles": stats(t["gather_duration"].sum(axis=1))}}
    comparisons = [comparison(before, after, measurements[before]["whole_cycles"], measurements[after]["whole_cycles"])
                   for before, after in (("baseline", "vector210"), ("vector210", "allbuffers"), ("baseline", "allbuffers"))]
    return {"schema": "qeq-zero-fill-analysis-v1", "status": "validated", "runs": list(RUNS),
        "scientific_gates_rerun_locally_for_all_six": True, "all_six_scientific_arrays_bitwise_equal": True,
        "compared_scientific_fields": science_fields, "frozen_stats": STATS.tolist(),
        "capture_mode_original_meaning": "Uninstrumented M3 capture ABI; arm identity comes from experiment_builds.json.",
        "measurements": measurements, "comparisons": comparisons, "replications": repetitions,
        "independent_scientific_validation": validation,
        "provenance": {"package_manifest_sha256": package_hash, "experiment_builds_sha256": digest(root / "experiment_builds.json"),
            "sdk_image_sha256": manifest["sdk_image_sha256"], "experimental_arms": manifest["experimental_arms"],
            "builds": builds["arms"], "runtime_materialization": materialization, "inputs": expected_inputs,
            "captures": {run: {"raw_sha256": records[run]["raw_sha256"],
                "result_sha256": digest(root / "captures" / run / "result.json")} for run in RUNS}},
        "row_slot_scope": {"meaning": "ELL row slots from the union schedule; not current-frame nonzero counts",
            "min": int(arrays[RUNS[0]]["status_words"][:, 2].min()), "max": int(arrays[RUNS[0]]["status_words"][:, 2].max())},
        "interpretation": ["Full-solver cycle changes are directly measured within this six-capture campaign.",
            "Gather timestamps cover only 43 gather_p launch-to-completion intervals, not preparation or all communication.",
            "Gather intervals include scheduling and waiting; they are not network-only latency.",
            "Summed gather envelopes are partial timing diagnostics, not an additive cross-PE causal decomposition.",
            "This is CHO105 frame zero on the Fabric Simulator; larger systems and physical hardware remain unmeasured."]}


def write_outputs(output, result):
    output.mkdir(parents=False, exist_ok=False)
    with (output / "analysis.json").open("x", encoding="utf-8") as stream:
        json.dump(result, stream, indent=2, sort_keys=True)
        stream.write("\n")
    with (output / "comparisons.csv").open("x", encoding="utf-8", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=list(result["comparisons"][0]))
        writer.writeheader()
        writer.writerows(result["comparisons"])


def self_test():
    def words(raw):
        raw = np.asarray(raw, np.uint64)
        return np.stack([(raw >> np.uint64(s)) & np.uint64(65535) for s in (0, 16, 32)], axis=-1).astype(np.uint16)
    rank = np.arange(N)
    ref = np.full(N, MASK - 300, np.uint64)
    correction = 20 - rank % WIDTH - rank // WIDTH
    def fixture(offset=0, skew=None):
        s = 100 + rank * 2 + offset + (np.zeros(N, np.int64) if skew is None else skew)
        e = s + 10000
        gs = s[:, None] + 10 + np.arange(GATHERS)[None, :] * 200
        ge = gs + 50
        raw = lambda v: (ref.reshape((N,) + (1,) * (np.ndim(v) - 1)) + v.astype(np.uint64)) & np.uint64(MASK)
        gather = np.zeros((N, 128, 6), np.uint16)
        gather[:, :GATHERS, :3], gather[:, :GATHERS, 3:] = words(raw(gs)), words(raw(ge))
        return {"time_ref": words((ref + correction.astype(np.uint64)) & np.uint64(MASK)),
                "time_words": np.concatenate([words(raw(s)), words(raw(e))], axis=1), "gather_trace_words": gather}
    first = timing(fixture())
    require(first["whole_cycles"] == 10208, "Wrap/skew envelope test failed")
    compare_repeats(first, timing(fixture(offset=123456)))
    cases = 2
    for mutation in ("pe_skew", "gather_end", "nonzero_unused", "dtype"):
        data = fixture()
        if mutation == "pe_skew":
            data = fixture(skew=(rank == 0).astype(np.int64))
        elif mutation == "gather_end":
            data["gather_trace_words"][0, 0, 3:] = data["gather_trace_words"][0, 0, :3]
        elif mutation == "nonzero_unused":
            data["gather_trace_words"][0, GATHERS, 0] = 1
        else:
            data["time_words"] = data["time_words"].astype(np.uint32)
        try:
            compare_repeats(first, timing(data))
        except ValueError:
            cases += 1
        else:
            raise AssertionError(f"Invalid timing accepted: {mutation}")
    require(not bit_equal(np.asarray([0.0], np.float32), np.asarray([-0.0], np.float32)), "Signed-zero parity test failed")
    require(comparison("a", "b", 100, 80)["cycle_reduction_percent"] == 20.0, "Reduction denominator test failed")
    require(comparison("a", "b", 100, 80)["speedup"] == 1.25, "Speedup direction test failed")
    return {"status": "passed", "cases": cases + 3,
            "coverage": "u48 wrap, common offset, PE skew, bad gather bounds, unused records, dtype, signed zero, reduction and speedup"}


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
    print(json.dumps({"status": result["status"], "comparisons": result["comparisons"], "output": str(args.output.absolute())}, indent=2))


if __name__ == "__main__":
    main()
