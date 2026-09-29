"""Independent read-only reanalysis of the six frozen staged captures.

Uses saved bytes, NumPy array loading, Python-int U48 arithmetic and math.fsum
stationarity checks. Never imports the SDK, a PCG oracle or a campaign driver.
An optional JSON output is exclusive and must be outside package/evidence.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import math
from pathlib import Path, PurePosixPath
import sys
import tarfile

import numpy as np

PACKAGE_SHA256 = "56837b5f8b3174d67d8810793a19ed2b79a7126c746eedd5ed43748ed52dc9ad"
REMOTE_ROOT = "/home/ubuntu/qeq-multirow-solve-20260905-v1"
RUNS = (("one_update", "r1", 1), ("one_update", "r3", 3),
        ("solve", "0-r1", 1), ("solve", "1-r3", 3),
        ("solve", "2-r3", 3), ("solve", "3-r1", 1))
TIME_KEYS = {"time_words", "time_ref", "gather_time_words", "gather_trace_words"}
INPUT_HASHES = {
    "diag": "1df950b42fccab13482adbeba3904aeb991c7b4a12b6efd987d2ed389d508a09",
    "row_length": "857ad7ecda253b86bbd935bce95ac2a2f8fb8e02f14ab1fc4df1f939f0b73a51",
    "columns": "042309ba231b3ea6bbfe5717d2ad56864fd497f3bcc5d65d4df0c129bcf3ced6",
    "values": "60a6aaa557e7c1ac414fd36cdb685013f3178cf01ce70207cc32d97fdb0e1f36",
    "rhs": "7ff3fbb8dffa5df67f9bae8e0beba1e9f47fd567890f11ae58777ef5ccb6f9a8",
    "initial_x": "5e7cd42fa86234be61338cad64e891c172824ddca62501f29d11df04b6ef03aa",
}
# Independently computed before launch and retained in the reviewer session.
# These exact full-solve pins are recorded durably in this postlaunch rechecker;
# the prelaunch review records their comparison outcome, not a full hash table.
FULL_HASHES = {
    1: {"x": "27741de23c9491a610fb567088d0ad3ef82e60f61228e76f85eac5c2951bf382",
        "q": "7a52b03a8b66cb975c934322d345757f1bea916e6341d47084892ad39483fa4c",
        "metrics": "36fcc89ba381e9e22d6fd83710189f552ca1b02e64df88bda858153d58eea3c6"},
    3: {"x": "f6c6376cf6e5bda2eeef9b58b5549216ed993a8843ff8e7fe1f369923bcd51d6",
        "q": "b0485b923b1b5b65e7929e720f4bf4f29e3adf8448f97e20f259f40c28f5e8dc",
        "metrics": "707ed3283d7db7ebdb8c6517df3bebbcb1477858a0ce1b5737e6646e3a35d318"},
}
ONE_HASHES = {
    1: {"x": "f3e7c5d16b870fe6b36aeb4fee83573a5fa1c3d900b473d59dc1c36358511010",
        "residual": "fbea3e103ea58f15e219d9f8e5dee73e9780c80fcd2d8522aabaaa10638fa788",
        "z": "28ba5c4c799079db2514ca4d12a7aecb33cf43f7c7911f44a16bee3184887929",
        "p": "8a3fcb6911ff3bd93119cee7a7c7db8188ef6645ac0f51cff65bdc48b3800c7b",
        "diagnostics": "1b6dae61158347d438ffa5aa539267633fb0371826cf81accf869126e2e1e476",
        "metrics": "73d91e4fe042b285a54d30482c6873fbfd7ea135d5a63d902da90c6ba9f415b6"},
    3: {"x": "737c9ec5b75f091fd7249159bf013660645012b9bd89f0cadd5d0a846483f785",
        "residual": "38fe22ddfce07f03a714a036ff98c3c964681a5ef215391de105a83dd8046935",
        "z": "87a554fab2a26c5be6d36bb7eb9a690618ab69b3c1da5d3890a9ec773b2f496b",
        "p": "206368d0454b7736f1ae0b4ba4d69870a267e1dc555ef657b6ffc46397f9ad4c",
        "diagnostics": "861323cd938afd81d5632b8f942f0f65517dd65ce705f1efd56e44910a6a46aa",
        "metrics": "9471577be14cc67f44373414428c8e08e38960d54805be4f071136e489d2e858"},
}


def need(condition, message):
    if not condition:
        raise ValueError(message)


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def array_sha(value):
    return hashlib.sha256(value.tobytes(order="C")).hexdigest()


def read_json(path):
    return json.loads(Path(path).read_text(encoding="utf-8"))


def read_npz(path):
    with np.load(path, allow_pickle=False) as archive:
        need(len(archive.files) == len(set(archive.files)), "Duplicate NPZ array name")
        return {key: archive[key].copy() for key in archive.files}


def same(actual, expected, name):
    need(actual.dtype == expected.dtype and actual.shape == expected.shape
         and actual.tobytes() == expected.tobytes(), "Byte mismatch: " + name)


def relative(name):
    path = PurePosixPath(name)
    need(not path.is_absolute() and ".." not in path.parts and "\\" not in name
         and ":" not in name and name == path.as_posix(), "Unsafe path: " + name)
    return path


def inventory(root):
    need(root.is_dir() and not root.is_symlink(), "Invalid inventory root")
    paths = sorted(root.rglob("*"))
    need(not any(path.is_symlink() for path in paths), "Symlink in inventory")
    return {path.relative_to(root).as_posix(): {"bytes": path.stat().st_size, "sha256": sha(path)}
            for path in paths if path.is_file()}


def inventory_sha(items):
    return hashlib.sha256(json.dumps(items, sort_keys=True, separators=(",", ":")).encode()).hexdigest()


def verify_entries(root, entries):
    names = [entry["path"] for entry in entries]
    need(len(names) == len(set(names)), "Duplicate manifest path")
    for entry in entries:
        path = root.joinpath(*relative(entry["path"]).parts)
        need(path.is_file() and not path.is_symlink(), "Missing/linked manifest file")
        need(path.stat().st_size == entry["bytes"] and sha(path) == entry["sha256"],
             "Manifest mismatch: " + entry["path"])
    return set(names)


def verify_archive(evidence, archive):
    manifest = read_json(evidence / "retrieval_manifest.json")
    need(manifest["root"] == REMOTE_ROOT, "Wrong retrieval namespace")
    names = verify_entries(evidence, manifest["files"])
    need(set(inventory(evidence)) == names | {"retrieval_manifest.json"}, "Unlisted/missing retrieved files")
    with tarfile.open(archive, "r:gz") as stream:
        members = stream.getmembers()
        paths = [member.name for member in members]
        need(len(paths) == len(set(paths)) and set(paths) == names | {"retrieval_manifest.json"},
             "Archive membership mismatch")
        for member in members:
            relative(member.name)
            need(member.isfile(), "Non-regular archive member")
            need(stream.extractfile(member).read() == (evidence / member.name).read_bytes(),
                 "Archive bytes differ: " + member.name)
    return {"files": len(names), "archive_members": len(members), "archive_sha256": sha(archive)}


def settings(stage):
    if stage == "one_update":
        return {"entrypoint": "one_update_control", "max_iterations": 1, "rtol": 0.0,
                "atol": 1e-10, "total_charge": 0.0, "diagnostic_one_update": True}
    return {"entrypoint": "solve_control", "max_iterations": 128, "rtol": 5e-6,
            "atol": 1e-7, "total_charge": 0.0, "diagnostic_one_update": False}


def schema(capture, rows):
    npe = 105 // rows
    expected = {}
    for key in ("x", "residual", "z", "p", "ap", "fresh_residual", "rhs"):
        expected[key] = ((105, 2), "float32")
    expected.update({"q": ((105,), "float32"), "diag": ((105,), "float32"),
        "row_ids": ((105,), "uint32"), "row_length": ((105,), "uint32"),
        "columns": ((105, 66), "uint32"), "values": ((105, 66), "float32")})
    for key, length, dtype in (("diagnostics", 12, "float32"), ("metrics", 16, "float32"),
                               ("stats", 8, "uint32"), ("status_words", 4, "uint32"),
                               ("path_audit", 5, "uint32"), ("active_trace", 128, "uint32"),
                               ("gathered_p", 210, "float32")):
        expected[key] = ((npe, length), dtype)
    for key in ("p_trace", "ap_trace"):
        expected[key] = ((105, 128, 2), "float32")
    for key, shape in (("time_words", (npe, 6)), ("time_ref", (npe, 3)),
                       ("gather_time_words", (npe, 6)), ("gather_trace_words", (npe, 128, 6))):
        expected[key] = (shape, "uint16")
    need(set(capture) == set(expected), "Wrong raw array set")
    for key, (shape, dtype) in expected.items():
        value = capture[key]
        need(value.shape == shape and value.dtype == np.dtype(dtype), "Wrong shape/dtype: " + key)
        need(bool(np.isfinite(value).all()), "Nonfinite capture: " + key)


def independent_times(capture, rows, count):
    """Use Python integers throughout: no NumPy unsigned subtraction or driver imports."""
    width, height = (15, 7) if rows == 1 else (7, 5)
    npe, modulus, half = width * height, 1 << 48, 1 << 47
    def u48(words):
        return int(words[0]) + (int(words[1]) << 16) + (int(words[2]) << 32)
    starts, ends, gs, ge = [], [], [], []
    for pe in range(npe):
        x, y = pe % width, pe // width
        reference = (u48(capture["time_ref"][pe]) - (width - 1 - x + height - 1 - y)) % modulus
        def rel(words):
            value = (u48(words) - reference) % modulus
            need(value < half, "Timestamp precedes corrected reference / ambiguous wrap")
            return value
        start, end = rel(capture["time_words"][pe, :3]), rel(capture["time_words"][pe, 3:])
        begin = [rel(capture["gather_trace_words"][pe, k, :3]) for k in range(count)]
        finish = [rel(capture["gather_trace_words"][pe, k, 3:]) for k in range(count)]
        need(start <= end and all(start <= a <= b <= end for a, b in zip(begin, finish)),
             "Invalid whole/gather containment")
        need(all(finish[k] <= begin[k+1] for k in range(count-1)), "Gather order failure")
        starts.append(start); ends.append(end); gs.append(begin); ge.append(finish)
    need(bool((capture["gather_trace_words"][:, count:] == 0).all()), "Unused timestamp words")
    same(capture["gather_time_words"], capture["gather_trace_words"][:, count-1].copy(), "last gather time")
    origin, whole = min(starts), max(ends) - min(starts)
    envelopes = [max(ge[p][k] for p in range(npe)) - min(gs[p][k] for p in range(npe)) for k in range(count)]
    need(whole > 0 and all(value > 0 for value in envelopes), "Nonpositive timing envelope")
    return {"status": "validated", "whole_cycles": whole, "gather_count": count,
        "gather_event_envelope_cycles": envelopes, "gather_envelope_sum_cycles": sum(envelopes),
        "gather_scope": "gather_p launch-to-callback only; excludes buffer preparation and all other communication",
        "whole_start_common_origin_cycles": [value-origin for value in starts],
        "whole_end_common_origin_cycles": [value-origin for value in ends],
        "per_pe_gather_duration_cycles": [[b-a for a, b in zip(begin, finish)] for begin, finish in zip(gs, ge)],
        "physical_pes": npe, "geometry": [width, height], "hardware_claim": False}


def independent_kkt(inputs, capture):
    """Reconstruct frozen H/chi and evaluate charge stationarity; never solve a system."""
    q = [float(value) for value in capture["q"]]
    lagrange = float(capture["metrics"][0, 0])
    stationarity, row_norms = [], []
    for row in range(105):
        length = int(inputs["row_length"][row])
        columns = [int(value) for value in inputs["columns"][row, :length]]
        need(len(columns) == len(set(columns)) and row not in columns
             and all(0 <= col < 105 for col in columns), "Unexpected frozen ELL structure")
        values = [float(value) for value in inputs["values"][row, :length]]
        diagonal, chi = float(inputs["diag"][row]), -float(inputs["rhs"][row, 0])
        product = math.fsum([diagonal*q[row]] + [value*q[col] for col, value in zip(columns, values)])
        stationarity.append(product + chi + lagrange)
        row_norms.append(math.fsum([abs(diagonal)] + [abs(value) for value in values]))
    scale = max(row_norms)*max(map(abs, q)) + max(abs(float(x)) for x in inputs["rhs"][:, 0]) + abs(lagrange)
    norm = max(map(abs, stationarity))
    result = {"neutrality_error": abs(math.fsum(q)), "stationarity_inf": norm,
              "scaled_kkt_backward_error": norm/max(scale, sys.float_info.min),
              "backward_scale": scale, "worst_stationarity_row": max(range(105), key=lambda i: abs(stationarity[i]))}
    for key, limit in (("neutrality_error", 2e-5), ("stationarity_inf", 5e-4), ("scaled_kkt_backward_error", 5e-6)):
        need(result[key] <= limit, "Independent chemistry gate failed: " + key)
    return result


def historical_check(package, directory, current_one):
    record_path = package / "probe_qualification/repo/experiments/006_cho105_sparse_wse/M3_PCG_ONE_UPDATE_RESULT.json"
    need(sha(record_path) == "6814c2c27839f8c84756c9c29f07077813eccf19acced6d98a6b9afb85673e73", "Historical ledger changed")
    record = read_json(record_path)
    aliases = {"gathered_p": "gathered_p", "x": "x", "r": "residual", "z": "z", "p_next": "p",
               "Ap": "ap", "q": "q", "diagnostics": "diagnostics", "metrics": "metrics", "stats": "stats", "status": "status_words"}
    records = []
    for name in ("pair-a-control.npz", "pair-a-exact.npz", "pair-b-control.npz", "pair-b-exact.npz"):
        path = directory / name
        need(sha(path) == record["provenance"]["artifacts_sha256"][name], "Historical raw pin differs")
        raw = read_npz(path)
        for old, new in aliases.items():
            same(raw[old], current_one[new], "historical/current R1 " + old)
            need(array_sha(raw[old]) == record["validation"]["scientific_array_manifest_identical_across_all_four_invocations"][old]["sha256"], "Historical array ledger differs")
        records.append({"name": name, "bytes": path.stat().st_size, "sha256": sha(path), "common_fields_bitwise_equal": 11})
    return {"raw_available": True, "captures": records, "fp32_slots_per_capture": 26145,
            "uint32_slots_per_capture": 1260,
            "correction": "The frozen historical-raw-unavailable statement was inaccurate; ignored local raw files were subsequently found. Frozen files remain unchanged."}


def recheck(package, evidence, archive, historical_dir, analysis_path=None):
    need(sha(package / "package_manifest.json") == PACKAGE_SHA256, "Wrong frozen staged package")
    manifest = read_json(package / "package_manifest.json")
    verify_entries(package, manifest["files"])
    need(sha(evidence / "package_manifest.json") == PACKAGE_SHA256, "Retrieved package differs")
    integrity = verify_archive(evidence, archive)
    for name in ("analyze.py", "reference_solve.py", "reference.py", "packing.py", "run_solve.py", "run_probe.py", "run_campaign.py"):
        need(sha(package / name) == sha(evidence / name), "Retrieved source differs: " + name)
    completion = read_json(evidence / "completed.json")
    need(completion["status"] == "two-one-update-and-four-full-captures-complete"
         and completion["compilation_invoked"] is False and completion["physical_endpoint"] is None
         and not (evidence / "failure.json").exists(), "Campaign did not complete cleanly")
    need(len(completion["runs"]) == 6, "Wrong completed-run count")
    probe = package / "probe_qualification/captures/r1"
    need(sha(probe / "input_echo.npz") == read_json(probe / "result.json")["input_echo_sha256"], "Frozen input echo binding")
    inputs = {key: value for key, value in read_npz(probe / "input_echo.npz").items() if key in INPUT_HASHES}
    need(set(inputs) == set(INPUT_HASHES), "Missing frozen input")
    for key, value in inputs.items(): need(array_sha(value) == INPUT_HASHES[key], "Frozen input pin: " + key)
    builds = {}
    for arm in ("r1", "r3"):
        post = read_json(package / "probe_qualification/builds" / (arm + "-postload.json"))["postload_inventory"]
        need(inventory(evidence / "builds" / arm) == post == inventory(package / "builds" / arm), "Compiled tree differs")
        builds[arm] = inventory_sha(post)
    captures, timings, reports = {}, {}, {}
    for index, (stage, name, rows) in enumerate(RUNS):
        label = stage + "-" + name
        log = read_json(evidence / "logs" / (label + ".json"))
        need(log["label"] == label and log["exit_code"] == 0 and log["automatic_retry"] is False,
             "Unsuccessful command: " + label)
        need(sha(evidence / "logs" / (label + ".log")) == log["log_sha256"], "Command-log hash differs")
        folder = evidence / "captures" / ("one_update" if stage == "one_update" else "full") / name
        remote_output = REMOTE_ROOT + "/captures/" + ("one_update" if stage == "one_update" else "full") + "/" + name
        command = ["/home/ubuntu/software/cerebras/sdk/cs_sdk/cs_python", REMOTE_ROOT + "/run_solve.py",
                   "--stage", stage, "--compiled", REMOTE_ROOT + f"/builds/r{rows}",
                   "--output", remote_output, "--qualification", REMOTE_ROOT + "/probe_qualification",
                   "--rows-per-pe", str(rows)]
        if stage == "solve": command += ["--one-step-root", REMOTE_ROOT + "/captures/one_update"]
        need(log["command"] == command, "Unexpected command/entrypoint: " + label)
        result = read_json(folder / "result.json")
        width, height, npe = (15, 7, 105) if rows == 1 else (7, 5, 35)
        need(result["schema"] == "qeq-multirow-solve-capture-v1" and result["status"] == "validated"
             and result["stage"] == stage and result["solver_settings"] == settings(stage)
             and result["layout"] == {"nrows": 105, "rows_per_pe": rows, "width": width, "height": height}
             and result["physical_endpoint"] is None and result["convergence_claim"] == (stage == "solve"), "Wrong capture identity")
        need(result["package_manifest_sha256"] == PACKAGE_SHA256
             and result["driver_sha256"] == sha(package / "run_solve.py")
             and result["reference_sha256"] == sha(package / "reference.py")
             and result["reference_solve_sha256"] == sha(package / "reference_solve.py")
             and result["compiled_inventory_sha256"] == builds[f"r{rows}"], "Capture provenance differs")
        need(result["input_hashes"] == {key + "_sha256": value for key, value in INPUT_HASHES.items()}
             and result["automatic_retry"] is False, "Wrong declared input/retry identity")
        need(sha(folder / "raw.npz") == result["raw_sha256"] and sha(folder / "input_echo.npz") == result["input_echo_sha256"], "Raw/echo binding differs")
        need(completion["runs"][index] == {"stage": stage, "name": name, "rows_per_pe": rows,
             "result_sha256": sha(folder / "result.json"), "raw_sha256": result["raw_sha256"]}, "Completion ledger differs")
        raw, echo = read_npz(folder / "raw.npz"), read_npz(folder / "input_echo.npz")
        schema(raw, rows)
        need(set(echo) == set(inputs), "Wrong echo field set")
        for key in inputs:
            same(echo[key], inputs[key], "input echo " + key)
            if key != "initial_x": same(raw[key], inputs[key], "immutable raw input " + key)
        same(raw["row_ids"], np.arange(105, dtype=np.uint32), "row ownership")
        count = 1 if stage == "one_update" else 46
        stats = np.array([1,1,1,7,7,5,0,0] if count == 1 else [46,45,46,0,0,0,6,7], np.uint32)
        same(raw["stats"], np.tile(stats, (npe, 1)), "stats")
        status = np.column_stack((np.full(npe, 1 if count == 1 else 2, np.uint32), np.arange(npe, dtype=np.uint32),
             inputs["row_length"].reshape(npe, rows).sum(axis=1, dtype=np.uint32), np.full(npe, 15, np.uint32)))
        same(raw["status_words"], status, "status")
        same(raw["path_audit"], np.tile(np.array([0,count,count,0,0], np.uint32), (npe,1)), "path counts")
        masks = np.zeros((npe,128), np.uint32); masks[:,:int(stats[1])] |= 1; masks[:,:int(stats[2])] |= 2
        same(raw["active_trace"], masks, "active masks")
        for key in ("p_trace", "ap_trace"):
            same(raw[key][:,count:].copy(), np.zeros_like(raw[key][:,count:]), "unused " + key)
        for key in ("metrics", "diagnostics"):
            same(raw[key], np.broadcast_to(raw[key][0], raw[key].shape).copy(), "replicated " + key)
        anchors = ONE_HASHES[rows] if count == 1 else FULL_HASHES[rows]
        for key, expected in anchors.items():
            value = raw[key][0] if key in ("metrics", "diagnostics") else raw[key]
            need(array_sha(value) == expected, "Independent prelaunch anchor differs: " + key)
        if count == 1:
            for key in ("q", "fresh_residual"): same(raw[key], np.zeros_like(raw[key]), "diagnostic zero " + key)
            need(array_sha(raw["p_trace"][:,0].copy()) == "420143da4762f69c5cdf4677c843a850cf0b87f373c96f6dab843d6815a424d4", "Initial direction anchor differs")
            need(array_sha(raw["ap"]) == "f37839228fe44dc2a8f11c92a84ee8c837b37e2f0d27c58e82d9b1a223e84b35", "Initial Ap anchor differs")
            same(raw["ap_trace"][:,0].copy(), raw["ap"], "diagnostic Ap trace")
            vector = raw["p_trace"][:,0]
            chemistry = None
        else:
            same(raw["p"], raw["p_trace"][:,count-1].copy(), "final launched direction")
            vector = raw["x"]
            chemistry = independent_kkt(inputs, raw)
            reported = result["science_validation"]["chemistry"]
            for key in ("neutrality_error", "stationarity_inf", "scaled_kkt_backward_error"):
                need(math.isclose(chemistry[key], reported[key], rel_tol=1e-10, abs_tol=5e-13), "Reported KKT metric differs: " + key)
        planar = np.concatenate((vector[:,0], vector[:,1]))
        same(raw["gathered_p"], np.broadcast_to(planar, (npe,210)).copy(), "final gather")
        timing = independent_times(raw, rows, count)
        need(timing == result["timing_validation"], "Independent U48 timing differs")
        key = stage + "/" + name
        captures[key], timings[key] = raw, timing
        reports[key] = {"cycles": timing["whole_cycles"], "updates": count,
            "raw_sha256": result["raw_sha256"], "independent_stationarity": chemistry}
    repeats = {}
    for arm, names in (("r1", ("solve/0-r1", "solve/3-r1")), ("r3", ("solve/1-r3", "solve/2-r3"))):
        a, b = [captures[name] for name in names]
        for key in set(a)-TIME_KEYS: same(a[key], b[key], "repeat " + arm + " " + key)
        need(timings[names[0]] == timings[names[1]], "Relative timing repeat differs")
        repeats[arm] = [timings[name]["whole_cycles"] for name in names]
    r1, r3 = repeats["r1"][0], repeats["r3"][0]
    q1, q3 = captures["solve/0-r1"]["q"], captures["solve/1-r3"]["q"]
    comparison = {"r1_cycles": r1, "r3_cycles": r3, "r3_minus_r1_cycles": r3-r1,
        "r3_cycle_reduction_percent_vs_r1": 100.0*(r1-r3)/r1, "r1_over_r3_speed_ratio": r1/r3,
        "max_abs_cross_geometry_charge_difference": max(abs(float(x)-float(y)) for x,y in zip(q1,q3)),
        "bitwise_cross_geometry_charges_equal": q1.tobytes() == q3.tobytes()}
    if analysis_path:
        analysis = read_json(analysis_path)
        need(analysis["status"] == "six-captures-validated" and analysis["evidence_archive_sha256"] == integrity["archive_sha256"], "Wrong packaged analysis")
        for key, value in comparison.items(): need(analysis["comparison"][key] == value, "Analysis arithmetic differs: " + key)
    history = historical_check(package, historical_dir, captures["one_update/r1"])
    return {"status": "six-captures-independently-rechecked", "package_manifest_sha256": PACKAGE_SHA256,
        "rechecker_sha256": sha(Path(__file__)), "integrity": integrity, "runs": reports,
        "repeat_cycles": repeats, "comparison": comparison, "historical_raw_correction": history,
        "scope": "No SDK, network, compilation or solver execution. Independent raw timing, preserved numerical anchors and charge stationarity only.",
        "limits": ["Other chemistry observables remain covered by the packaged validator, not recomputed here.",
                   "Same new-source/common-tolerance R1/R3 comparison; granularity and topology change together.",
                   "One dataset/frame and two full repetitions per geometry; simulator only."]}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--package", type=Path, required=True)
    parser.add_argument("--evidence", type=Path, required=True)
    parser.add_argument("--archive", type=Path)
    parser.add_argument("--historical-dir", type=Path, default=Path(__file__).resolve().parents[3] /
                        "wafer-qeq/experiments/006_cho105_sparse_wse/results/m3-pcg-one-update-gateb-20260720d/captures")
    parser.add_argument("--analysis", type=Path)
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    package, evidence = args.package.resolve(strict=True), args.evidence.resolve(strict=True)
    if args.output:
        output = args.output.resolve()
        need(not output.exists() and not output.is_relative_to(package) and not output.is_relative_to(evidence), "Unsafe or existing output")
    result = recheck(package, evidence, args.archive or evidence.with_suffix(".tar.gz"), args.historical_dir, args.analysis)
    if args.output:
        with output.open("x", encoding="utf-8") as stream:
            json.dump(result, stream, indent=2, sort_keys=True)
            stream.write("\n")
    print(json.dumps(result, indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
