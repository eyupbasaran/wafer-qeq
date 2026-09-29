"""Independent source-bound replay audit; no SDK imports or remote operations."""
import argparse
from collections import Counter
import hashlib
import io
import json
from pathlib import Path, PurePosixPath
import re
import tarfile

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
PACKAGE_SHA = None  # Filled by the predeclared launch identity, never inferred from returned evidence.
PACKAGE_BYTES = None
PINS = {
    "device/layout_halo.csl": "4251f1c5bc5d0177355c8ddcab2e9a117fcac6841bf715ce0a38aeed18a905c8",
    "device/pe_replay.csl": "38d7b16e692714ef79f4e1d0f3b7e307db972b8a02828c9533d27084d3e06a3f",
    "simulator_driver.py": "059454dbf675c7b1d9087c9498c435a104f38a77c4de7d7a1d260fcdf70a5377",
    "remote_runner.py": "8163b30378069c20bf80203e76a5cda6783f679edac333ca9bb7287f7186c05f",
    "elf_gate.py": "6c08f2b70c662eba4310a34a1d77e2a32b24e641b3c94105ed8199c664942833",
}
EXTENTS = {"status": 8, "header_history": 4, "rows_history": 96,
           "value_history": 96, "transition_history": 64, "scratch_history": 96}
COACHES = ((11, 0), (12, 3), (9, 1), (7, 2))
LOG = re.compile(r"QEQFR " + " ".join([r"([0-9]+)"] * 8) + r"\s*$")


def require(ok, label):
    if not bool(ok):
        raise ValueError(label)


def sha(data):
    return hashlib.sha256(data).hexdigest()


def identity(data):
    return {"bytes": len(data), "sha256": sha(data)}


def read_archive(data):
    result = {}
    with tarfile.open(fileobj=io.BytesIO(data), mode="r:gz") as archive:
        for entry in archive.getmembers():
            path = PurePosixPath(entry.name)
            require(entry.isfile() and not path.is_absolute() and ".." not in path.parts
                    and entry.name not in result, "Unsafe or duplicate archive member")
            result[entry.name] = archive.extractfile(entry).read()
    return result


def authenticate(root):
    package = (root / "package-v1/package.tar.gz").read_bytes()
    require(PACKAGE_SHA is not None and PACKAGE_BYTES is not None, "Predeclared package pin required")
    require(len(package) == PACKAGE_BYTES and sha(package) == PACKAGE_SHA, "Frozen package identity")
    packaged = read_archive(package)
    manifest = json.loads(packaged["package_manifest.json"])
    require(set(manifest["files"]) == set(PINS), "Five-file packaged inventory")
    require(set(packaged) == set(PINS) | {"package_manifest.json"}, "Package archive inventory")
    require(json.loads((root / "package-v1/manifest.json").read_text()) == manifest,
            "Local package manifest")
    require(json.loads((root / "package-v1/identity.json").read_text()) == identity(package),
            "Local package receipt")
    for name, digest in PINS.items():
        require(sha(packaged[name]) == digest and identity(packaged[name]) == manifest["files"][name],
                "Packaged source pin " + name)
        require((root / name).read_bytes() == packaged[name], "Unchanged local source " + name)

    intent = json.loads((root / "launch-v1/intent.json").read_text())
    status = json.loads((root / "launch-v1/status.json").read_text())
    require(intent["package_identity"] == identity(package) and intent["retry"] is False,
            "Launch package intent")
    require(status["returncode"] == 0 and status["timeout"] is False, "Successful evidence transport")
    command = intent["command"]
    require(command[0] == "ssh" and command.count("ConnectionAttempts=1") == 1,
            "Captured single-attempt SSH arguments")
    require(command[-2] == "ubuntu@13.48.56.68", "Authorized captured host")
    returned = (root / "launch-v1/returned.tar.gz").read_bytes()
    files = read_archive(returned)
    retrieval = json.loads(files["retrieval_manifest.json"])
    require(set(files) == set(retrieval) | {"retrieval_manifest.json"}, "Retrieved archive inventory")
    for name, data in files.items():
        if name != "retrieval_manifest.json":
            require(identity(data) == retrieval[name], "Retrieved member identity " + name)
        require((root / "device-evidence-v1" / name).read_bytes() == data,
                "Retrieved extraction identity " + name)
    for name in packaged:
        require(files[name] == packaged[name], "Returned packaged source " + name)
    preserved = json.loads(files["preserved_inventory.json"])
    require(preserved["no_cleanup"] is True, "Preserved inventory no-cleanup receipt")
    returned_count = 0
    for name, entry in preserved["files"].items():
        if entry["returned"]:
            require(name in files and identity(files[name]) == {k: entry[k] for k in ("bytes", "sha256")},
                    "Preserved returned member " + name)
            returned_count += 1
    require(set(retrieval) == {n for n, e in preserved["files"].items() if e["returned"]}
            | {"preserved_inventory.json"}, "Preserved/retrieved inventory closure")
    return files, {"package": identity(package), "source_pins": PINS,
                   "returned_archive": identity(returned), "retrieved_files": len(retrieval),
                   "preserved_returned_files": returned_count, "transport_status": status,
                   "launch_command_sha256": sha(json.dumps(command).encode()),
                   "scope": "Evidence/source custody; captures do not independently prove absence of other SSH processes."}


def expected(mode):
    """Independent literal coach contract; does not import the device driver."""
    require(mode in (0, 1), "Mode")
    raw = {name: np.empty((1, 2, extent), dtype=np.uint32) for name, extent in EXTENTS.items()}
    raw["scratch_history"].fill(0xdeadbeef)
    for x in range(2):
        raw["status"][0, x] = (1, 1, mode, x, 4, 16, 0, 0)
        for coach, (length, offset) in enumerate(COACHES):
            raw["header_history"][0, x, coach] = length
            for i in range(24):
                position = i if x == 1 else i + offset
                active = x == 1 or i < length
                raw["rows_history"][0, x, coach*24+i] = 23-position if active else 0xffff
                raw["value_history"][0, x, coach*24+i] = (0x3f800000 + 4096*(coach+1) + position
                                                          if active else 0xdeadbeef)
                if x == 1:
                    raw["scratch_history"][0, x, coach*24+i] = 23-offset-i if i < length else 65535
            buffer = (coach+1) % 2 if x == 1 else coach % 2
            for stage in range(4):
                raw["transition_history"][0, x, coach*16+stage*4:coach*16+stage*4+4] = (
                    stage, buffer, length if x == 1 or stage > 0 else 65535, offset if x == 1 else 0)
    return raw


def compare_raw(raw, mode):
    want = expected(mode)
    differences, abi_errors = [], []
    for symbol in sorted(set(want) | set(raw)):
        if symbol not in raw or symbol not in want:
            abi_errors.append({"symbol": symbol, "error": "Missing or unexpected symbol"})
            continue
        a, b = raw[symbol], want[symbol]
        if a.shape != b.shape or a.dtype != np.dtype("uint32"):
            abi_errors.append({"symbol": symbol, "shape": list(a.shape), "dtype": str(a.dtype)})
            continue
        bad = np.argwhere(a != b)
        if len(bad):
            differences.append({"symbol": symbol, "count": int(len(bad)), "examples": [
                {"index": [int(v) for v in index], "actual": int(a[tuple(index)]),
                 "expected": int(b[tuple(index)])} for index in bad[:12]]})
    return {"complete": not abi_errors, "abi_errors": abi_errors, "differences": differences,
            "matched": not differences and not abi_errors, "expected_output_words": 728,
            "mismatched_words": sum(d["count"] for d in differences)}


def parse_log(data, mode):
    records, malformed, unparsed = [], [], []
    for line_number, line in enumerate(data.decode("utf-8", errors="replace").splitlines(), 1):
        if "QEQFR" not in line:
            unparsed.append({"line": line_number, "text": line})
            continue
        match = LOG.search(line)
        if match is None or line.count("QEQFR") != 1:
            malformed.append({"line": line_number, "text": line, "reason": "format"})
            continue
        values = [int(v) for v in match.groups()]
        record = dict(zip(("epoch", "x", "mode", "coach", "stage", "buffer", "header", "offset"), values))
        record.update(line=line_number, prefix=line[:match.start()])
        errors = []
        if any(v > 65535 for v in values): errors.append("u16 range")
        if record["epoch"] != 1 or record["mode"] != mode: errors.append("run identity")
        if record["x"] not in (0, 1): errors.append("PE coordinate")
        if not (0 <= record["coach"] < 4 and 0 <= record["stage"] < 4): errors.append("coach/stage range")
        if record["buffer"] not in (0, 1): errors.append("buffer range")
        if errors:
            malformed.append({"line": line_number, "text": line, "reason": "; ".join(errors)})
        else:
            records.append(record)
    per_pe = []
    for x in (0, 1):
        subset = [r for r in records if r["x"] == x]
        sequence = [(r["coach"], r["stage"]) for r in subset]
        reference_sequence = [(c, s) for c in range(4) for s in range(4)]
        issues = []
        if sequence != reference_sequence[:len(sequence)]: issues.append("Non-prefix, duplicate or reordered local transitions")
        if len(subset) > 16: issues.append("Record cap exceeded")
        for r in subset:
            length, offset = COACHES[r["coach"]]
            want = {"header": length if x or r["stage"] else 65535,
                    "buffer": (r["coach"]+1) % 2 if x else r["coach"] % 2,
                    "offset": offset if x else 0}
            mismatch = {key: {"actual": r[key], "expected": value}
                        for key, value in want.items() if r[key] != value}
            if mismatch: issues.append({"line": r["line"], "mismatch": mismatch})
        per_pe.append({"x": x, "records": len(subset), "complete": len(subset) == 16,
                       "last": subset[-1] if subset else None, "issues": issues})
    return {"records": records, "record_count": len(records), "per_pe": per_pe,
            "malformed": malformed, "unparsed": unparsed,
            "complete_and_exact": not malformed and all(p["complete"] and not p["issues"] for p in per_pe),
            "scope": "Only per-PE line order is interpreted; simprint lines are not assumed globally atomic."}


def decode_npz(data, symbol):
    with np.load(io.BytesIO(data), allow_pickle=False) as archive:
        require(archive.files == [symbol], "One-symbol raw archive " + symbol)
        return archive[symbol].copy()


def audit_mode(files, mode):
    prefix = f"mode-{mode}/runtime-output/"
    read_json = lambda name: json.loads(files[name]) if name in files else None
    process = read_json(f"logs/runtime-mode-{mode}.status.json")
    trace = read_json(f"runtime-mode-{mode}-trace-state.json")
    driver = read_json(prefix + "result.json")
    capture = read_json(prefix + "capture.json")
    log_data = files.get(f"mode-{mode}/sim.log", b"")
    log = parse_log(log_data, mode)
    receipts = []
    for name in sorted(files):
        if name.startswith(prefix + "receipt-") and name.endswith(".json"):
            receipt = json.loads(files[name])
            require(prefix + receipt["file"] in files, "Raw receipt file")
            require(identity(files[prefix + receipt["file"]]) == {k: receipt[k] for k in ("bytes", "sha256")},
                    "Raw receipt identity")
            receipts.append(receipt)
    if capture is not None:
        require(capture["records"] == receipts, "Capture and exclusive receipt agreement")
        require(capture["mode"] == mode, "Capture mode")
    raw, configs, receipt_errors = {}, {}, []
    for receipt in receipts:
        if not receipt["complete"] or receipt["error"] is not None:
            receipt_errors.append(receipt)
            continue
        symbol, label = receipt["symbol"], receipt["label"]
        value = decode_npz(files[prefix + receipt["file"]], symbol)
        if symbol == "run_config":
            require(label not in configs, "Duplicate config receipt")
            configs[label] = value
        else:
            require(symbol not in raw and label == "completed-" + symbol, "Unique output receipt")
            raw[symbol] = value
    cfg_want = np.array([[[1, mode], [1, mode]]], dtype=np.uint32)
    config_checks = {name: a.shape == cfg_want.shape and a.dtype == cfg_want.dtype and np.array_equal(a, cfg_want)
                     for name, a in configs.items()}
    raw_check = compare_raw(raw, mode)
    log_raw_errors = []
    if "transition_history" in raw and raw["transition_history"].shape == (1, 2, 64):
        for r in log["records"]:
            index = 16*r["coach"] + 4*r["stage"]
            actual = raw["transition_history"][0, r["x"], index:index+4].tolist()
            if actual != [r[k] for k in ("stage", "buffer", "header", "offset")]:
                log_raw_errors.append({"line": r["line"], "raw": actual})
    guards = ("timeout", "trace_limit_exceeded", "simlog_limit_exceeded", "monitor_error",
              "termination_error", "trace_inventory_error")
    process_ok = process is not None and process.get("returncode") == 0 and not any(process.get(k) for k in guards)
    trace_ok = trace is not None and trace.get("files") == [] and trace.get("total_bytes") == 0
    driver_ok = driver is not None and driver.get("status") == "PASS_FRAMING_REPLAY"
    capture_ok = capture is not None and capture.get("error") is None and capture.get("stop_error") is None
    pass_all = bool(process_ok and trace_ok and driver_ok and capture_ok and raw_check["matched"]
                    and set(config_checks) == {"prepared-config", "completed-config"}
                    and all(config_checks.values()) and not receipt_errors
                    and log["complete_and_exact"] and not log_raw_errors)
    if pass_all: status = "PASS_INDEPENDENT_FRAMING_REPLAY"
    elif raw_check["differences"] or any(p["issues"] for p in log["per_pe"]): status = "OBSERVED_FRAMING_MISMATCH"
    else: status = "INCOMPLETE_OR_FAILED_QUALIFICATION"
    return {"mode": mode, "status": status, "process": process, "trace": trace, "driver": driver,
            "raw": raw_check, "config_checks": {k: bool(v) for k, v in config_checks.items()},
            "receipts": receipts, "incomplete_receipts": receipt_errors, "capture_ok": capture_ok,
            "log_identity": identity(log_data), "log": log, "log_raw_errors": log_raw_errors,
            "verified_words": 736 if pass_all else None}


def compare_modes(files):
    result = []
    for name in EXTENTS:
        paths = [f"mode-{mode}/runtime-output/completed-{name}.npz" for mode in (0, 1)]
        if any(path not in files for path in paths):
            result.append({"symbol": name, "status": "INCOMPLETE"})
            continue
        first, second = [decode_npz(files[path], name) for path in paths]
        if first.shape != second.shape or first.dtype != second.dtype:
            result.append({"symbol": name, "status": "ABI_DIFFERENCE"})
            continue
        raw_count = int(np.count_nonzero(first != second))
        normalized = second.copy()
        if name == "status":
            normalized[..., 2] = first[..., 2]  # mode identity differs by design
        bad = np.argwhere(first != normalized)
        result.append({"symbol": name, "status": "MATCH" if len(bad) == 0 else "DIFFERENT",
                       "raw_differing_words": raw_count, "mode_normalized_differing_words": int(len(bad)),
                       "first_differences": [{"index": [int(i) for i in at],
                                              "original": int(first[tuple(at)]),
                                              "scratch": int(second[tuple(at)])} for at in bad[:12]]})
    return result


def audit(root):
    files, custody = authenticate(root)
    operation = json.loads(files["operation.json"])
    compile_status = json.loads(files["logs/compile.status.json"])
    memory = json.loads(files["memory.json"]) if "memory.json" in files else None
    parameters = json.loads(files["build/out.json"])["params"] if "build/out.json" in files else None
    require(operation["compile_invocations"] == 1, "One recorded compiler invocation")
    require(operation["runtime_sessions_requested"] <= 2, "At most two recorded runtime requests")
    if parameters is not None: require(parameters == {"width": "2", "height": "1"}, "Compiled geometry")
    modes = [audit_mode(files, mode) for mode in (0, 1)]
    both = all(m["status"] == "PASS_INDEPENDENT_FRAMING_REPLAY" for m in modes)
    intervention = modes[0]["status"] == "OBSERVED_FRAMING_MISMATCH" and modes[1]["status"] == "PASS_INDEPENDENT_FRAMING_REPLAY"
    return {"status": "OFFSET_ZERO_SCRATCH_INTERVENTION_SUPPORTED" if intervention else
                      "BOTH_ARMS_PASS_CAUSE_UNRESOLVED" if both else "REPLAY_REQUIRES_INTERPRETATION",
            "custody": custody, "operation": operation, "compile": compile_status,
            "memory": memory, "compiled_parameters": parameters, "modes": modes,
            "verified_raw_words": 1472 if both else None, "mode_comparison": compare_modes(files),
            "interpretation": ("Same-binary original-offset failure and exact offset-zero scratch success support this row-source intervention. "
                               "This does not establish a documented alignment restriction, toolchain fault, or full native correctness." if intervention else
                               "Both arms pass after the shared code/data/preparation changes; causal isolation is inconclusive." if both else
                               "Interpret each arm's first observed disagreement or missing completion; no unchanged retry is implied."),
            "scope": "Compiler/session counts are recorded evidence, not a global process census. No scientific arithmetic or timing comparison."}


def main():
    global PACKAGE_SHA, PACKAGE_BYTES
    parser = argparse.ArgumentParser()
    parser.add_argument("--root", type=Path, default=ROOT)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--package-sha256", required=True)
    parser.add_argument("--package-bytes", type=int, required=True)
    args = parser.parse_args()
    require(re.fullmatch(r"[0-9a-f]{64}", args.package_sha256) is not None and args.package_bytes > 0,
            "Valid predeclared package identity")
    PACKAGE_SHA, PACKAGE_BYTES = args.package_sha256, args.package_bytes
    require(not args.output.exists(), "Fresh audit output required")
    result = audit(args.root)
    args.output.mkdir(parents=True)
    with (args.output / "report.json").open("x") as handle:
        json.dump(result, handle, indent=2, allow_nan=False)
    print(json.dumps({"status": result["status"], "modes": [m["status"] for m in result["modes"]],
                      "verified_raw_words": result["verified_raw_words"]}, indent=2))


if __name__ == "__main__":
    main()
