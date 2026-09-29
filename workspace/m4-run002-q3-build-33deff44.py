#!/usr/bin/env python3
"""Build the compiler-free M4 run-002 preactivation qualification record.

This program is intentionally a one-shot, fail-closed evidence serializer.  It
does not invoke cslc, the Fabric Simulator, a runtime, or a physical WSE.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import stat
import sys
import types
import xml.etree.ElementTree as ET
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Iterable, Mapping, NoReturn, Sequence


EXPECTED_GOVERNANCE_COMMIT = "33deff448d313e99e7e443aa8ea8cdb60d823c2a"
EXPECTED_OUTPUT_RELATIVE = Path(
    "provenance/qualifications/m4_sparse_multicast_run002_preactivation_v1.json"
)
GATE_RELATIVE = Path("experiments/006_cho105_sparse_wse/m4_run002_activation_gate.py")
EMPTY_SHA256 = hashlib.sha256(b"").hexdigest()
READ_CHUNK = 1024 * 1024
CS_PYTHON_LAUNCHER_STDERR_PREFIX = (
    b"\x1b[34m[INFO]\x1b[0m === Calling container-hosted python ===\n"
    b"\x1b[34m[INFO]\x1b[0m Using SIF: /home/ubuntu/software/cerebras/sdk/cs_sdk/"
    b"sdk-cbcore-2.10.0-sdk-202604101435-4586d3f0d8.sif\n"
)
CS_PYTHON_LAUNCHER_STDERR_PREFIX_SHA256 = (
    "e0700e9cd69b2f3069cec7ca0f686233777c03cc5ce8ecbdf9c66c346b3a248e"
)


class QualificationError(RuntimeError):
    """A fail-closed qualification precondition was not satisfied."""


@dataclass(frozen=True)
class StableSnapshot:
    path: Path
    data: bytes
    sha256: str
    size: int
    mode: int
    uid: int
    gid: int
    device: int
    inode: int
    mtime_ns: int
    ctime_ns: int


def _fail(message: str) -> NoReturn:
    raise QualificationError(message)


def _real_directory(path: Path, label: str) -> Path:
    absolute = path.expanduser().absolute()
    try:
        metadata = os.lstat(absolute)
    except OSError as exc:
        _fail(f"{label} is unavailable: {absolute}: {exc}")
    if stat.S_ISLNK(metadata.st_mode) or not stat.S_ISDIR(metadata.st_mode):
        _fail(f"{label} must be a real directory, not a symlink: {absolute}")
    resolved = absolute.resolve(strict=True)
    if resolved != absolute:
        _fail(f"{label} must already be canonical: {absolute} != {resolved}")
    return resolved


def _assert_real_parents(path: Path, stop: Path, label: str) -> None:
    current = path.parent
    while True:
        try:
            metadata = os.lstat(current)
        except OSError as exc:
            _fail(f"{label} parent is unavailable: {current}: {exc}")
        if stat.S_ISLNK(metadata.st_mode) or not stat.S_ISDIR(metadata.st_mode):
            _fail(f"{label} parent must be a real directory: {current}")
        if current == stop:
            return
        if stop not in current.parents:
            _fail(f"{label} escapes its root: {path}")
        current = current.parent


def _open_readonly_nofollow(path: Path) -> int:
    flags = os.O_RDONLY
    if hasattr(os, "O_CLOEXEC"):
        flags |= os.O_CLOEXEC
    if hasattr(os, "O_NOFOLLOW"):
        flags |= os.O_NOFOLLOW
    return os.open(path, flags)


def _stat_identity(metadata: os.stat_result) -> tuple[int, ...]:
    return (
        metadata.st_dev,
        metadata.st_ino,
        metadata.st_mode,
        metadata.st_nlink,
        metadata.st_uid,
        metadata.st_gid,
        metadata.st_size,
        metadata.st_mtime_ns,
        metadata.st_ctime_ns,
    )


def _snapshot(path: Path, *, allow_empty: bool = False) -> StableSnapshot:
    before_lstat = os.lstat(path)
    if stat.S_ISLNK(before_lstat.st_mode) or not stat.S_ISREG(before_lstat.st_mode):
        _fail(f"input must be a regular non-symlink file: {path}")
    fd = _open_readonly_nofollow(path)
    try:
        before = os.fstat(fd)
        if _stat_identity(before_lstat) != _stat_identity(before):
            _fail(f"input changed while opening: {path}")
        chunks: list[bytes] = []
        while True:
            chunk = os.read(fd, READ_CHUNK)
            if not chunk:
                break
            chunks.append(chunk)
        after = os.fstat(fd)
    finally:
        os.close(fd)
    after_lstat = os.lstat(path)
    if _stat_identity(before) != _stat_identity(after):
        _fail(f"input changed while reading: {path}")
    if _stat_identity(after) != _stat_identity(after_lstat):
        _fail(f"input path changed after reading: {path}")
    data = b"".join(chunks)
    if len(data) != after.st_size:
        _fail(f"short or inconsistent read: {path}")
    if not allow_empty and not data:
        _fail(f"input must not be empty: {path}")
    return StableSnapshot(
        path=path,
        data=data,
        sha256=hashlib.sha256(data).hexdigest(),
        size=len(data),
        mode=stat.S_IMODE(after.st_mode),
        uid=after.st_uid,
        gid=after.st_gid,
        device=after.st_dev,
        inode=after.st_ino,
        mtime_ns=after.st_mtime_ns,
        ctime_ns=after.st_ctime_ns,
    )


def _snapshot_digest(path: Path) -> tuple[str, int, int]:
    """Stable streaming digest for the large SDK SIF."""
    before_lstat = os.lstat(path)
    if stat.S_ISLNK(before_lstat.st_mode) or not stat.S_ISREG(before_lstat.st_mode):
        _fail(f"large input must be a regular non-symlink file: {path}")
    digest = hashlib.sha256()
    size = 0
    fd = _open_readonly_nofollow(path)
    try:
        before = os.fstat(fd)
        if _stat_identity(before_lstat) != _stat_identity(before):
            _fail(f"large input changed while opening: {path}")
        while True:
            chunk = os.read(fd, READ_CHUNK)
            if not chunk:
                break
            digest.update(chunk)
            size += len(chunk)
        after = os.fstat(fd)
    finally:
        os.close(fd)
    after_lstat = os.lstat(path)
    if _stat_identity(before) != _stat_identity(after):
        _fail(f"large input changed while reading: {path}")
    if _stat_identity(after) != _stat_identity(after_lstat):
        _fail(f"large input path changed after reading: {path}")
    if size != after.st_size:
        _fail(f"short or inconsistent large-input read: {path}")
    return digest.hexdigest(), size, stat.S_IMODE(after.st_mode)


def _canonical(value: Mapping[str, Any]) -> bytes:
    try:
        text = json.dumps(
            value,
            sort_keys=True,
            separators=(",", ":"),
            ensure_ascii=False,
            allow_nan=False,
        )
    except (TypeError, ValueError) as exc:
        raise QualificationError("record is not canonical JSON") from exc
    return text.encode("utf-8") + bytes((10,))


def _strict_json(data: bytes, label: str) -> dict[str, Any]:
    def pairs(items: list[tuple[str, Any]]) -> dict[str, Any]:
        out: dict[str, Any] = {}
        for key, value in items:
            if key in out:
                _fail(f"{label} has duplicate key: {key}")
            out[key] = value
        return out

    def reject(value: str) -> None:
        _fail(f"{label} has non-finite constant: {value}")

    try:
        value = json.loads(
            data.decode("utf-8", errors="strict"),
            object_pairs_hook=pairs,
            parse_constant=reject,
        )
    except (UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise QualificationError(f"{label} is not strict UTF-8 JSON") from exc
    if type(value) is not dict:
        _fail(f"{label} root is not an object")
    return value


def _load_gate(snapshot: StableSnapshot, root: Path) -> types.ModuleType:
    expected = (
        51741,
        "b74d16ba5f04fc61766009d0673ec4886e21d0519e80b468d4476ca3bc5d2c34",
    )
    if (snapshot.size, snapshot.sha256) != expected:
        _fail("activation-gate identity differs")
    name = "_waferqeq_frozen_run002_gate"
    gate = types.ModuleType(name)
    gate.__file__ = str(snapshot.path)
    gate.__package__ = ""
    sys.modules[name] = gate
    try:
        code = compile(snapshot.data, str(snapshot.path), "exec", dont_inherit=True)
        exec(code, gate.__dict__, gate.__dict__)
    except Exception as exc:
        raise QualificationError("cannot load frozen activation gate") from exc
    finally:
        sys.modules.pop(name, None)
    if Path(gate.REPOSITORY_ROOT).absolute() != root:
        _fail("activation gate resolved a different repository")
    return gate


def _gs(gate: types.ModuleType, snap: StableSnapshot) -> Any:
    return gate._Snapshot(
        path=snap.path, data=snap.data, sha256=snap.sha256, size=snap.size
    )


def _repo_snapshot(root: Path, relative: str) -> StableSnapshot:
    path = root / relative
    _assert_real_parents(path, root, relative)
    return _snapshot(path)


def _binding(snap: StableSnapshot, relative: str) -> dict[str, Any]:
    return {"path": relative, "sha256": snap.sha256, "bytes": snap.size}


def _expect(snap: StableSnapshot, expected: Mapping[str, Any], label: str) -> None:
    if snap.sha256 != expected["sha256"] or snap.size != expected["bytes"]:
        _fail(f"{label} identity differs")


def _extract_result(snap: StableSnapshot, label: str) -> dict[str, Any]:
    try:
        text = snap.data.decode("utf-8", errors="strict")
    except UnicodeDecodeError as exc:
        raise QualificationError(f"{label} is not UTF-8") from exc
    found: list[dict[str, Any]] = []
    for line in text.splitlines():
        candidate = line.split("=", 1)[-1].strip()
        if candidate.startswith("{"):
            try:
                found.append(_strict_json(candidate.encode("utf-8"), label))
            except QualificationError as exc:
                raise QualificationError(f"{label} result JSON is malformed") from exc
    if len(found) != 1:
        _fail(f"{label} lacks exactly one result JSON object")
    return found[0]


def _require_exact_result_stdout(
    snap: StableSnapshot, record: Mapping[str, Any], label: str
) -> None:
    if snap.data != b"RESULT_JSON=" + _canonical(record):
        _fail(f"{label} stdout is not exact canonical RESULT_JSON")


def _same_snapshot(left: StableSnapshot, right: StableSnapshot) -> bool:
    return (
        left.sha256,
        left.size,
        left.mode,
        left.device,
        left.inode,
        left.mtime_ns,
        left.ctime_ns,
    ) == (
        right.sha256,
        right.size,
        right.mode,
        right.device,
        right.inode,
        right.mtime_ns,
        right.ctime_ns,
    )


def _ensure_unchanged(snaps: Iterable[StableSnapshot]) -> None:
    for before in snaps:
        after = _snapshot(before.path, allow_empty=before.size == 0)
        if not _same_snapshot(before, after):
            _fail(f"input changed after snapshot: {before.path}")


def _evidence(root: Path) -> dict[str, StableSnapshot]:
    record_names = {
        "focused-tests.junit.xml",
        "host-only.json",
        "process-census-pre.json",
        "process-census-post.json",
    }
    bases = {
        "clone",
        "bundle-verify",
        "bash-syntax",
        "pytest",
        "junit-verify",
        "failure-replay",
        "host-only",
        "inactive-gate",
    }
    log_names = {
        f"{base}.{suffix}"
        for base in bases
        for suffix in ("stdout", "stderr", "exit-status")
    }
    launcher_bases = {
        "pytest",
        "junit-verify",
        "failure-replay",
        "host-only",
        "inactive-gate",
        "q3-builder",
    }
    log_names |= {f"{base}.launcher-stderr" for base in launcher_bases}
    log_names |= {"q3-builder.stdout", "q3-builder.stderr"}
    records, logs, temporary = root / "records", root / "logs", root / "tmp"
    for directory, names, label in (
        (records, record_names, "records"),
        (logs, log_names, "logs"),
    ):
        meta = os.lstat(directory)
        if stat.S_ISLNK(meta.st_mode) or not stat.S_ISDIR(meta.st_mode):
            _fail(f"evidence {label} is not a real directory")
        if set(os.listdir(directory)) != names:
            _fail(f"evidence {label} inventory differs")
    temp_meta = os.lstat(temporary)
    if stat.S_ISLNK(temp_meta.st_mode) or not stat.S_ISDIR(temp_meta.st_mode):
        _fail("evidence tmp is not a real directory")
    tmp_names = (
        "g3-changes.actual",
        "g3-changes.expected",
        "pe-before.csl",
        "pe-reverse-normalized.csl",
        "pre-builder-utc.txt",
    )
    if set(os.listdir(temporary)) != set(tmp_names):
        _fail("evidence tmp inventory differs")
    if set(os.listdir(root)) != {"records", "logs", "tmp"}:
        _fail("evidence root inventory differs")
    out: dict[str, StableSnapshot] = {}
    for name in sorted(record_names):
        out[f"records/{name}"] = _snapshot(records / name)
    for name in ("q3-builder.stdout", "q3-builder.stderr"):
        snap = _snapshot(logs / name, allow_empty=True)
        if snap.size != 0:
            _fail(f"in-progress {name} is nonempty")
    _must_be_absent(logs / "q3-builder.exit-status", "q3-builder exit status")
    for name in sorted(log_names - {"q3-builder.stdout", "q3-builder.stderr"}):
        out[f"logs/{name}"] = _snapshot(
            logs / name, allow_empty=name.endswith((".stdout", ".stderr"))
        )
    prefix = CS_PYTHON_LAUNCHER_STDERR_PREFIX
    if (
        len(prefix) != 175
        or hashlib.sha256(prefix).hexdigest()
        != CS_PYTHON_LAUNCHER_STDERR_PREFIX_SHA256
    ):
        _fail("internal cs_python launcher prefix identity differs")
    for base in sorted(launcher_bases):
        raw = out[f"logs/{base}.launcher-stderr"].data
        program_stderr = (
            b"" if base == "q3-builder" else out[f"logs/{base}.stderr"].data
        )
        if raw != prefix + program_stderr:
            _fail(f"{base} authenticated launcher stderr differs")
    for name in tmp_names:
        out[f"tmp/{name}"] = _snapshot(temporary / name)
    g3_paths = (
        "experiments/006_cho105_sparse_wse/M4_SPARSE_MULTICAST_PREREGISTRATION_AMENDMENT_3.md",
        "experiments/006_cho105_sparse_wse/commands_m4_sparse_multicast_run002.sh",
        "experiments/006_cho105_sparse_wse/m4_run002_activation_gate.py",
        "provenance/protocol_freezes/m4_sparse_multicast_amendment_3_freeze_v1.json",
        "tests/test_experiment006_m4_preregistration_amendment_3.py",
        "tests/test_experiment006_m4_run002_activation_gate.py",
        "tests/test_experiment006_m4_run002_wrapper.py",
    )
    expected_g3 = "".join(f"A\t{path}\n" for path in g3_paths).encode("utf-8")
    if (
        out["tmp/g3-changes.actual"].data != expected_g3
        or out["tmp/g3-changes.expected"].data != expected_g3
    ):
        _fail("G3 exact add-only change ledger differs")
    before = out["tmp/pe-before.csl"]
    reverse = out["tmp/pe-reverse-normalized.csl"]
    old_sha = "5d862603da42841788520a76c34a5efc0755e6fdbff846ef5acb9c6feb2c2012"
    if before.size != 30728 or before.sha256 != old_sha or reverse.data != before.data:
        _fail("repaired-PE reverse-normalization evidence differs")
    utc_text = (
        out["tmp/pre-builder-utc.txt"].data.decode("ascii", errors="strict").strip()
    )
    if (
        re.fullmatch(
            r"2026-08-(?:1[7-9]|2[0-9]|3[01])T(?:[01][0-9]|2[0-3]):"
            r"[0-5][0-9]:[0-5][0-9]Z",
            utc_text,
        )
        is None
    ):
        _fail("pre-builder actual UTC evidence is outside the frozen window")
    return out


def _junit(snap: StableSnapshot, count: int) -> dict[str, int]:
    if b"<!DOCTYPE" in snap.data or b"<!ENTITY" in snap.data:
        _fail("JUnit has a forbidden declaration")
    try:
        root = ET.fromstring(snap.data)
    except ET.ParseError as exc:
        raise QualificationError("JUnit XML is malformed") from exc
    cases = list(root.iter("testcase"))
    result = {
        "count": len(cases),
        "failures": sum(len(case.findall("failure")) for case in cases),
        "errors": sum(len(case.findall("error")) for case in cases),
        "skipped": sum(len(case.findall("skipped")) for case in cases),
    }
    if result != {"count": count, "failures": 0, "errors": 0, "skipped": 0}:
        _fail(f"JUnit totals differ: {result}")
    return result


def _exit(log: StableSnapshot, expected: int, label: str) -> None:
    if log.data != f"{expected}\n".encode("ascii"):
        _fail(f"{label} exit status differs")


def _evidence_ledger(
    ev: Mapping[str, StableSnapshot], gate: types.ModuleType
) -> dict[str, Any]:
    def log(base: str, suffix: str) -> StableSnapshot:
        return ev[f"logs/{base}.{suffix}"]

    for base in (
        "bash-syntax",
        "pytest",
        "junit-verify",
        "failure-replay",
        "host-only",
    ):
        _exit(log(base, "exit-status"), 0, base)
    for base in ("clone", "bundle-verify"):
        _exit(log(base, "exit-status"), 0, base)
        for suffix in ("stdout", "stderr"):
            try:
                log(base, suffix).data.decode("utf-8", errors="strict")
            except UnicodeDecodeError as exc:
                raise QualificationError(
                    f"{base} {suffix} is not strict UTF-8"
                ) from exc
    _exit(log("inactive-gate", "exit-status"), 1, "inactive-gate")
    for base in ("bash-syntax", "junit-verify", "failure-replay", "host-only"):
        if log(base, "stderr").data:
            _fail(f"{base} stderr is nonempty")
    if log("bash-syntax", "stdout").data or log("pytest", "stderr").data:
        _fail("bash or pytest output contract differs")
    junit = ev["records/focused-tests.junit.xml"]
    tests = _junit(junit, gate.EXPECTED_FOCUSED_TEST_COUNT)
    pytest_text = log("pytest", "stdout").data.decode("utf-8", errors="strict")
    if re.search(r"(?:^|\s)256 passed(?:\s|,|$)", pytest_text) is None:
        _fail("pytest stdout lacks 256 passed")
    junit_result = _extract_result(log("junit-verify", "stdout"), "junit verify")
    if junit_result != {"errors": 0, "failures": 0, "skipped": 0, "tests": 256}:
        _fail("JUnit verifier result differs")
    _require_exact_result_stdout(
        log("junit-verify", "stdout"), junit_result, "JUnit verifier"
    )
    replay_out = log("failure-replay", "stdout")
    if (
        replay_out.size != 613
        or replay_out.sha256 != gate.EXPECTED_FAILURE_REPLAY_STDOUT_SHA256
    ):
        _fail("failure replay stdout identity differs")
    replay_result = _extract_result(replay_out, "failure replay")
    if not gate._typed_equal(replay_result, gate.EXPECTED_RUN001_FAILURE_REPLAY):
        _fail("failure replay result differs")
    _require_exact_result_stdout(replay_out, replay_result, "failure replay")
    replay = {
        "passed": True,
        "exit_status": 0,
        "stdout_bytes": replay_out.size,
        "stdout_sha256": replay_out.sha256,
        "stderr_sha256": log("failure-replay", "stderr").sha256,
        "result": replay_result,
    }
    host_snap = ev["records/host-only.json"]
    if host_snap.sha256 != gate.EXPECTED_HOST_ONLY_SHA256:
        _fail("host-only record identity differs")
    host_record = _strict_json(host_snap.data, "host-only record")
    if not gate._typed_equal(
        _extract_result(log("host-only", "stdout"), "host-only stdout"),
        host_record,
    ):
        _fail("host-only stdout differs from record")
    _require_exact_result_stdout(log("host-only", "stdout"), host_record, "host-only")
    try:
        exact = host_record["arms"]["packed_exact"]["global_audit_sums"]
        sparse = host_record["arms"]["packed_sparse"]["global_audit_sums"]
        host = {
            "status": host_record["status"],
            "schedule_fingerprint_sha256": host_record["schedule_fingerprint_sha256"],
            "expected_ap_sha256": host_record["expected_ap_sha256"],
            "payload_word_hops": {
                "P": exact["payload_words"],
                "S": sparse["payload_words"],
            },
            "physical_send_operations": {
                "P": exact["physical_send_operations"],
                "S": sparse["physical_send_operations"],
            },
        }
    except (KeyError, TypeError) as exc:
        raise QualificationError("host-only oracle fields are malformed") from exc
    if not gate._typed_equal(host, gate.EXPECTED_HOST_ORACLE):
        _fail("derived host oracle differs")
    if log("inactive-gate", "stdout").data:
        _fail("inactive-gate stdout is nonempty")
    inactive_text = log("inactive-gate", "stderr").data.decode("utf-8", errors="strict")
    reason = "ValueError: activation receipt is inactive"
    if inactive_text.count(reason) != 1:
        _fail("inactive gate semantic rejection differs")
    inactive = {
        "rejected": True,
        "exit_status": 1,
        "error_contains": reason,
        "stdout_sha256": log("inactive-gate", "stdout").sha256,
        "stderr_sha256": log("inactive-gate", "stderr").sha256,
        "exit_status_sha256": log("inactive-gate", "exit-status").sha256,
    }
    census = {
        phase: _strict_json(
            ev[f"records/process-census-{phase}.json"].data, f"process census {phase}"
        )
        for phase in ("pre", "post")
    }
    return {
        "tests": tests,
        "junit_sha256": junit.sha256,
        "failure_replay": replay,
        "inactive": inactive,
        "host": host,
        "host_sha256": host_snap.sha256,
        "census": census,
    }


def _git_identity(root: Path, commit: str) -> list[StableSnapshot]:
    git = root / ".git"
    meta = os.lstat(git)
    if stat.S_ISLNK(meta.st_mode) or not stat.S_ISDIR(meta.st_mode):
        _fail("fresh clone must have a real .git directory")
    head = _snapshot(git / "HEAD")
    expected_ref = "refs/heads/agent/m4-sparse-multicast-v2"
    head_text = head.data.decode("ascii", errors="strict").strip()
    if head_text == commit:
        actual = head_text
        snaps = [head]
    elif head_text == f"ref: {expected_ref}":
        snaps = [head]
        ref_path = git / expected_ref
        try:
            ref = _snapshot(ref_path)
            actual = ref.data.decode("ascii", errors="strict").strip()
            snaps.append(ref)
        except FileNotFoundError:
            packed = _snapshot(git / "packed-refs")
            snaps.append(packed)
            matches = [
                line.split(" ", 1)[0]
                for line in packed.data.decode("ascii", errors="strict").splitlines()
                if line.endswith(f" {expected_ref}")
            ]
            if len(matches) != 1:
                _fail("packed branch reference differs")
            actual = matches[0]
    else:
        _fail("repository HEAD is neither detached G3 nor the frozen branch")
    if actual != commit:
        _fail("repository HEAD differs from governance commit")
    config = _snapshot(git / "config")
    snaps.append(config)
    section = ""
    origin_section = "remote " + chr(34) + "origin" + chr(34)
    origin: list[str] = []
    for raw in config.data.decode("utf-8", errors="strict").splitlines():
        line = raw.strip()
        if line.startswith("[") and line.endswith("]"):
            section = line[1:-1]
        elif section == origin_section and "=" in line:
            key, value = (part.strip() for part in line.split("=", 1))
            if key == "url":
                origin.append(value)
    if origin != ["https://github.com/eyupbasaran/wafer-qeq.git"]:
        _fail("origin remote differs")
    return snaps


def _environment(gate: types.ModuleType) -> list[StableSnapshot]:
    expected = gate.EXPECTED_PREACTIVATION_ENVIRONMENT
    if os.uname().nodename != expected["hostname"]:
        _fail("authorized hostname differs")
    machine = _snapshot(Path("/etc/machine-id"))
    if machine.sha256 != expected["machine_id_sha256"]:
        _fail("machine-id digest differs")
    for name in ("PYTHONOPTIMIZE", "PYTEST_ADDOPTS", "PYTEST_PLUGINS"):
        if name in os.environ:
            _fail(f"injection variable is set: {name}")
    if os.environ.get("PYTEST_DISABLE_PLUGIN_AUTOLOAD") != "1":
        _fail("pytest plugin autoload is not disabled")
    if os.environ.get("PYTHONNOUSERSITE") != "1":
        _fail("Python user site is not disabled")
    if os.environ.get("PYTHONDONTWRITEBYTECODE") != "1":
        _fail("Python bytecode writes are not disabled")
    sif = Path(expected["sdk_artifact_path"])
    if sif.absolute() != sif or sif.resolve(strict=True) != sif:
        _fail("SDK SIF path is not canonical")
    digest, size, _ = _snapshot_digest(sif)
    if digest != expected["sdk_artifact_sha256"] or size == 0:
        _fail("SDK SIF identity differs")
    sifs = [path for path in sif.parent.iterdir() if path.name.endswith(".sif")]
    if sifs != [sif]:
        _fail("SDK directory does not contain the sole frozen SIF")
    snaps = [machine]
    for name, sha in expected["launcher_sha256"].items():
        launcher_name = "sdk_debug_shell" if name == "sdk_debug_shell" else name
        snap = _snapshot(sif.parent / launcher_name)
        if snap.sha256 != sha or snap.mode & 0o111 == 0:
            _fail(f"SDK launcher differs: {name}")
        snaps.append(snap)
    return snaps


def _observe_claim(
    gate: types.ModuleType,
) -> tuple[dict[str, Any], list[StableSnapshot]]:
    path = Path(gate.EXPECTED_RUN001_CLAIM["path"])
    before = os.lstat(path)
    if stat.S_ISLNK(before.st_mode) or not stat.S_ISDIR(before.st_mode):
        _fail("run-001 claim is not a real directory")
    names = sorted(os.listdir(path))
    expected_names = [item["name"] for item in gate.EXPECTED_RUN001_CLAIM["members"]]
    if names != expected_names:
        _fail("run-001 claim membership differs")
    members: list[dict[str, Any]] = []
    snaps: list[StableSnapshot] = []
    for name in names:
        snap = _snapshot(path / name)
        snaps.append(snap)
        members.append(
            {
                "name": name,
                "type": "regular",
                "symlink": False,
                "mode": f"{snap.mode:04o}",
                "bytes": snap.size,
                "sha256": snap.sha256,
            }
        )
    after = os.lstat(path)
    if _stat_identity(before) != _stat_identity(after) or names != sorted(
        os.listdir(path)
    ):
        _fail("run-001 claim changed while observed")
    claim = {
        "path": str(path),
        "present": True,
        "symlink": False,
        "mode": f"{stat.S_IMODE(after.st_mode):04o}",
        "members": members,
    }
    if not gate._typed_equal(claim, gate.EXPECTED_RUN001_CLAIM):
        _fail("run-001 claim identity differs")
    return claim, snaps


def _must_be_absent(path: Path, label: str) -> None:
    try:
        os.lstat(path)
    except FileNotFoundError:
        return
    _fail(f"{label} already exists")


def _one_shot(
    gate: types.ModuleType, root: Path, timestamp: str
) -> tuple[dict[str, Any], list[StableSnapshot]]:
    claim, snaps = _observe_claim(gate)
    _must_be_absent(Path(gate.EXPECTED_RUN002_CLAIM_ABSENCE["path"]), "run-002 claim")
    _must_be_absent(
        root / gate.EXPECTED_RUN002_RESULTS_ABSENCE["path"], "run-002 results root"
    )
    return (
        {
            "observed_date_utc": timestamp,
            "observation_scope": gate.POINT_IN_TIME_FILESYSTEM_SCOPE,
            "run001_claim": claim,
            "run002_claim": gate.EXPECTED_RUN002_CLAIM_ABSENCE,
            "run002_results_root": gate.EXPECTED_RUN002_RESULTS_ABSENCE,
        },
        snaps,
    )


def _sources(
    root: Path, gate: types.ModuleType, gate_snap: StableSnapshot
) -> tuple[dict[str, Any], dict[str, StableSnapshot]]:
    names = {
        "a3": gate.AMENDMENT_3_RELATIVE,
        "inactive": gate.RECEIPT_RELATIVE,
        "a2": gate.AMENDMENT_2_RECEIPT_RELATIVE,
        "closure": gate.FAILURE_CLOSURE_RELATIVE,
        "manifest": gate.ARCHIVE_MANIFEST_RELATIVE,
        "verifier": gate.FAILURE_VERIFIER_RELATIVE,
        "pe": gate.REPAIRED_PE_RELATIVE,
        "wrapper": gate.WRAPPER_RELATIVE,
    }
    snaps = {key: _repo_snapshot(root, relative) for key, relative in names.items()}
    snaps["gate"] = gate_snap
    known = {
        "a3": gate.KNOWN_AMENDMENT_3_BINDING,
        "inactive": gate.INACTIVE_RECEIPT_BINDING,
        "a2": gate.KNOWN_AMENDMENT_2_RECEIPT_BINDING,
        "closure": gate.KNOWN_FAILURE_CLOSURE_BINDING,
        "manifest": gate.KNOWN_ARCHIVE_MANIFEST_BINDING,
        "verifier": gate.KNOWN_FAILURE_VERIFIER_BINDING,
    }
    for key, expected in known.items():
        _expect(snaps[key], expected, key)
    if (snaps["wrapper"].size, snaps["wrapper"].sha256) != (
        65702,
        "4a327ff85d7439969a1f79294c2cd324375a21ef3a51a872ec6dc5e462d484c7",
    ):
        _fail("wrapper identity differs")
    receipt = _strict_json(snaps["inactive"].data, "inactive A3 receipt")
    gate._validate_receipt_shape(receipt)
    if receipt.get("status") != gate.INACTIVE_STATUS:
        _fail("A3 receipt is not inactive")
    gate._validate_repaired_pe(_gs(gate, snaps["pe"]))
    external = _snapshot(root.parent / gate.EXTERNAL_ARCHIVE_NAME)
    _expect(
        external,
        {"sha256": gate.EXTERNAL_ARCHIVE_SHA256, "bytes": gate.EXTERNAL_ARCHIVE_BYTES},
        "external archive",
    )
    gate_e = _repo_snapshot(root, gate.GATE_E_ARCHIVE_RELATIVE)
    _expect(gate_e, gate.KNOWN_GATE_E_ARCHIVE_BINDING, "Gate-E archive")
    snaps["external"] = external
    snaps["gate_e"] = gate_e
    tests: list[StableSnapshot] = []
    for index, relative in enumerate(gate.GOVERNANCE_TEST_RELATIVES):
        snap = _repo_snapshot(root, relative)
        tests.append(snap)
        snaps[f"governance_test_{index}"] = snap
    fixed_tests = (
        (12790, "e701b52b175532885b5285bc27369ec63faf6103be0c7a44ed4188fcff59ac5e"),
        (24429, "723c2e4b7e1d6c185b35c14543969ac48dc5f7637dbffa30da8cfe28885102fb"),
        (18649, "61ab0868f6c04f0b0a0ceee44351a328f162ed1af0e4691b391ccd0688e3d68c"),
    )
    if tuple((snap.size, snap.sha256) for snap in tests) != fixed_tests:
        _fail("governance test identities differ")
    dataset_paths = {
        "manifest_sha256": "data/generated/lammps-reaxff-cho105-exact-v1/manifest.json",
        "arrays_sha256": "data/generated/lammps-reaxff-cho105-exact-v1/arrays.npz",
        "source_evidence_sha256": "data/generated/lammps-reaxff-cho105-exact-v1/source-evidence.npz",
    }
    for key, relative in dataset_paths.items():
        snap = _repo_snapshot(root, relative)
        snaps[f"dataset_{key}"] = snap
        if snap.sha256 != gate.EXPECTED_DATASET_INPUTS[key]:
            _fail(f"dataset identity differs: {key}")
    for index, relative in enumerate(gate.EXPECTED_FOCUSED_MODULES):
        snaps[f"focused_{index}"] = _repo_snapshot(root, relative)
    inputs = {
        "amendment_3": _binding(snaps["a3"], gate.AMENDMENT_3_RELATIVE),
        "inactive_amendment_3_receipt": gate.INACTIVE_RECEIPT_BINDING,
        "amendment_2_receipt": _binding(snaps["a2"], gate.AMENDMENT_2_RECEIPT_RELATIVE),
        "run001_failure_closure": _binding(
            snaps["closure"], gate.FAILURE_CLOSURE_RELATIVE
        ),
        "run001_archive_manifest": _binding(
            snaps["manifest"], gate.ARCHIVE_MANIFEST_RELATIVE
        ),
        "external_run001_archive": gate.KNOWN_EXTERNAL_ARCHIVE_BINDING,
        "gate_e_archive": gate.KNOWN_GATE_E_ARCHIVE_BINDING,
        "run001_failure_verifier": _binding(
            snaps["verifier"], gate.FAILURE_VERIFIER_RELATIVE
        ),
        "governance_tests": [
            _binding(snap, relative)
            for snap, relative in zip(
                tests, gate.GOVERNANCE_TEST_RELATIVES, strict=True
            )
        ],
        "repaired_pe": gate.KNOWN_REPAIRED_PE_BINDING,
        "activation_gate": _binding(gate_snap, gate.GATE_RELATIVE),
        "wrapper": _binding(snaps["wrapper"], gate.WRAPPER_RELATIVE),
        "dataset": gate.EXPECTED_DATASET_INPUTS,
    }
    return inputs, snaps


def _record(
    gate: types.ModuleType,
    timestamp: str,
    commit: str,
    inputs: dict[str, Any],
    ledger: dict[str, Any],
    one_shot: dict[str, Any],
) -> dict[str, Any]:
    census = {
        "pattern_classes": gate.EXPECTED_PROCESS_PATTERN_CLASSES,
        "pre": ledger["census"]["pre"],
        "post": ledger["census"]["post"],
        "both_zero_relevant_processes": True,
    }
    qualification = {
        "bash_syntax_passed": True,
        "focused_test_modules": gate.EXPECTED_FOCUSED_MODULES,
        "tests": ledger["tests"],
        "junit_sha256": ledger["junit_sha256"],
        "source_bindings_verified": True,
        "git_custody_verified": True,
        "authorized_host_verified": True,
        "sdk_artifact_verified": True,
        "launcher_hashes_verified": True,
        "run001_failure_closure_replay": ledger["failure_replay"],
        "external_run001_archive_verified": True,
        "gate_e_archive_verified": True,
        "repaired_pe_proof": gate.REPAIRED_PE_PROOF,
        "inactive_activation_gate": ledger["inactive"],
        "host_oracle": ledger["host"],
        "host_only_sha256": ledger["host_sha256"],
        "one_shot_state": one_shot,
        "live_process_census": census,
    }
    return {
        "schema": "waferqeq.m4-sparse-multicast-run002-preactivation-qualification",
        "version": 1,
        "recorded_date_utc": timestamp,
        "status": "compiler-free-run002-preactivation-passed",
        "source": {
            "branch": "agent/m4-sparse-multicast-v2",
            "remote": "https://github.com/eyupbasaran/wafer-qeq.git",
            "private": True,
            "failure_closure_commit": gate.FAILURE_CLOSURE_COMMIT,
            "source_repair_commit": gate.SOURCE_REPAIR_COMMIT,
            "governance_commit": commit,
        },
        "execution_environment": gate.EXPECTED_PREACTIVATION_ENVIRONMENT,
        "inputs": inputs,
        "qualification": qualification,
        "authority": gate.EXPECTED_PREACTIVATION_AUTHORITY,
        "pre_activation_observations": gate.EXPECTED_PRE_ACTIVATION_OBSERVATIONS,
        "claim_boundary": gate.PREACTIVATION_CLAIM_BOUNDARY,
    }


def _validate_record(
    gate: types.ModuleType,
    record: dict[str, Any],
    rendered: bytes,
    output: Path,
    src: Mapping[str, StableSnapshot],
    commit: str,
) -> None:
    memory = gate._Snapshot(
        path=output,
        data=rendered,
        sha256=hashlib.sha256(rendered).hexdigest(),
        size=len(rendered),
    )
    parsed = gate._strict_json(memory, "Q3 candidate")
    if not gate._typed_equal(parsed, record) or _canonical(parsed) != rendered:
        _fail("Q3 candidate is not canonical or round-trip exact")
    try:
        actual = gate._validate_preactivation(
            parsed,
            amendment_snapshot=_gs(gate, src["a3"]),
            amendment_2_snapshot=_gs(gate, src["a2"]),
            closure_snapshot=_gs(gate, src["closure"]),
            archive_manifest_snapshot=_gs(gate, src["manifest"]),
            external_archive_snapshot=_gs(gate, src["external"]),
            gate_e_archive_snapshot=_gs(gate, src["gate_e"]),
            failure_verifier_snapshot=_gs(gate, src["verifier"]),
            governance_test_snapshots=[
                _gs(gate, src[f"governance_test_{index}"])
                for index in range(len(gate.GOVERNANCE_TEST_RELATIVES))
            ],
            repaired_pe_snapshot=_gs(gate, src["pe"]),
            gate_snapshot=_gs(gate, src["gate"]),
            wrapper_snapshot=_gs(gate, src["wrapper"]),
        )
    except Exception as exc:
        raise QualificationError("activation gate rejected Q3 candidate") from exc
    if actual != commit:
        _fail("gate returned a different governance commit")


def _write_new(path: Path, data: bytes) -> None:
    flags = os.O_WRONLY | os.O_CREAT | os.O_EXCL
    flags |= getattr(os, "O_CLOEXEC", 0) | getattr(os, "O_NOFOLLOW", 0)
    descriptor = os.open(path, flags, 0o600)
    try:
        os.fchmod(descriptor, 0o600)
        offset = 0
        while offset < len(data):
            written = os.write(descriptor, data[offset:])
            if written <= 0:
                _fail("short Q3 write")
            offset += written
        os.fsync(descriptor)
        meta = os.fstat(descriptor)
        if (
            not stat.S_ISREG(meta.st_mode)
            or meta.st_nlink != 1
            or stat.S_IMODE(meta.st_mode) != 0o600
            or meta.st_size != len(data)
        ):
            _fail("created Q3 metadata differs")
    finally:
        os.close(descriptor)


def _prepare(args: argparse.Namespace) -> dict[str, Any]:
    if args.governance_commit != EXPECTED_GOVERNANCE_COMMIT:
        _fail("governance commit differs from frozen G3")
    root = _real_directory(args.repo_root, "repository root")
    evidence_root = _real_directory(args.evidence_root, "evidence root")
    if (
        root == evidence_root
        or root in evidence_root.parents
        or evidence_root in root.parents
    ):
        _fail("repository and evidence roots overlap")
    raw_output = args.output if args.output.is_absolute() else root / args.output
    output = Path(os.path.abspath(os.fspath(raw_output)))
    if output != root / EXPECTED_OUTPUT_RELATIVE:
        _fail("output path differs from frozen Q3 path")
    _assert_real_parents(output, root, "Q3 output")
    _must_be_absent(output, "Q3 output")
    gate_snap = _repo_snapshot(root, os.fspath(GATE_RELATIVE))
    gate = _load_gate(gate_snap, root)
    timestamp = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    if not gate._qualification_timestamp(timestamp):
        _fail("actual UTC time is outside the frozen qualification window")
    git_snaps = _git_identity(root, args.governance_commit)
    environment_snaps = _environment(gate)
    ev = _evidence(evidence_root)
    ledger = _evidence_ledger(ev, gate)
    inputs, source_snaps = _sources(root, gate, gate_snap)
    one_shot, claim_snaps = _one_shot(gate, root, timestamp)
    record = _record(gate, timestamp, args.governance_commit, inputs, ledger, one_shot)
    rendered = _canonical(record)
    _validate_record(
        gate, record, rendered, output, source_snaps, args.governance_commit
    )
    return {
        "args": args,
        "root": root,
        "output": output,
        "gate": gate,
        "timestamp": timestamp,
        "git_snaps": git_snaps,
        "environment_snaps": environment_snaps,
        "ev": ev,
        "source_snaps": source_snaps,
        "one_shot": one_shot,
        "claim_snaps": claim_snaps,
        "record": record,
        "rendered": rendered,
    }


def _create(ctx: dict[str, Any]) -> int:
    args, root, output, gate = (ctx["args"], ctx["root"], ctx["output"], ctx["gate"])
    ev, source_snaps = ctx["ev"], ctx["source_snaps"]
    _ensure_unchanged(ev.values())
    _ensure_unchanged(source_snaps.values())
    _ensure_unchanged(
        [*ctx["git_snaps"], *ctx["environment_snaps"], *ctx["claim_snaps"]]
    )
    _environment(gate)
    second_one_shot, _ = _one_shot(gate, root, ctx["timestamp"])
    if not gate._typed_equal(second_one_shot, ctx["one_shot"]):
        _fail("one-shot state changed before Q3 creation")
    _must_be_absent(output, "Q3 output")
    _write_new(output, ctx["rendered"])
    post = gate._snapshot(output)
    rendered, record = ctx["rendered"], ctx["record"]
    if post.data != rendered or post.sha256 != hashlib.sha256(rendered).hexdigest():
        _fail("created Q3 bytes differ")
    meta = os.lstat(output)
    if stat.S_ISLNK(meta.st_mode) or stat.S_IMODE(meta.st_mode) != 0o600:
        _fail("created Q3 mode differs")
    parsed = gate._strict_json(post, "created Q3")
    if not gate._typed_equal(parsed, record) or _canonical(parsed) != rendered:
        _fail("created Q3 canonical round trip differs")
    _validate_record(
        gate, parsed, rendered, output, source_snaps, args.governance_commit
    )
    _ensure_unchanged(ev.values())
    _ensure_unchanged(source_snaps.values())
    _ensure_unchanged(
        [*ctx["git_snaps"], *ctx["environment_snaps"], *ctx["claim_snaps"]]
    )
    _environment(gate)
    final_one_shot, _ = _one_shot(gate, root, ctx["timestamp"])
    if not gate._typed_equal(final_one_shot, ctx["one_shot"]):
        _fail("one-shot state changed after Q3 creation")
    summary = {
        "status": "created",
        "path": os.fspath(EXPECTED_OUTPUT_RELATIVE),
        "bytes": len(rendered),
        "sha256": hashlib.sha256(rendered).hexdigest(),
        "governance_commit": args.governance_commit,
    }
    sys.stdout.buffer.write(b"RESULT_JSON=" + _canonical(summary))
    return 0


def _parse_args(argv: Sequence[str]) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--repo-root", required=True, type=Path)
    parser.add_argument("--evidence-root", required=True, type=Path)
    parser.add_argument("--output", required=True, type=Path)
    parser.add_argument("--governance-commit", required=True)
    return parser.parse_args(argv)


def main(argv: Sequence[str] | None = None) -> int:
    args = _parse_args(sys.argv[1:] if argv is None else argv)
    return _create(_prepare(args))


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except (QualificationError, OSError) as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        raise SystemExit(1)
