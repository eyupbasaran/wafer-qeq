#!/usr/bin/env python3
"""Build or verify the immutable compiler-free Q3 attempt-001 failure package."""

from __future__ import annotations

import argparse
import hashlib
import io
import json
import os
import stat
import subprocess
import sys
import tarfile
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Mapping, NoReturn, Sequence


ATTEMPT_ID = "m4-run002-q3-qualification-attempt-001"
G3 = "33deff448d313e99e7e443aa8ea8cdb60d823c2a"
R = "aac03152703fc91c3d9af7e5cb2ff291289f10a6"
F = "c24ec9955f330a81c912a9005d00d938fe83898a"
ROOT = Path("/home/ubuntu/wafer-qeq-m4-g3-33deff44-q3")
EVIDENCE = Path("/home/ubuntu/wafer-qeq-m4-q3-evidence-33deff44")
SCRATCH = Path("/home/ubuntu/wafer-qeq-m4-q3-scratch-33deff44")
QUALIFIER = Path("/home/ubuntu/m4-run002-q3-qualify-33deff44-v2.sh")
BUILDER = Path("/home/ubuntu/m4-run002-q3-build-33deff44.py")
EXTERNAL_ARCHIVE = Path(
    "/home/ubuntu/wafer-qeq-m4-run-001-compile-failure-478a8079.tar"
)
RUN001_CLAIM = Path("/home/ubuntu/.waferqeq-m4-v2-run-001.claim")
RUN002_CLAIM = Path("/home/ubuntu/.waferqeq-m4-v2-run-002.claim")
RUN002_RESULTS = ROOT / "results/m4-v2-run-002"
Q3_OUTPUT = ROOT / (
    "provenance/qualifications/"
    "m4_sparse_multicast_run002_preactivation_v1.json"
)
PACKAGE = Path(
    "/home/ubuntu/"
    "wafer-qeq-m4-q3-attempt001-failure-closure-5ca3a7aa"
)

QUALIFIER_BYTES = 36077
QUALIFIER_SHA256 = "5ca3a7aa732483f08314edaca0e123376a3b79e28c99ac33124472cd3361f003"
BUILDER_BYTES = 41384
BUILDER_SHA256 = "fd3c79f1a76e2958ed8e3ea37edc779f4b29dce8bb2d4b47a1785b079cee7b8d"
PYTEST_STDOUT_BYTES = 88456
PYTEST_STDOUT_SHA256 = "35a249aa6bdd8ff5467094aabf9f628412fdb8ea1ee3e9ad719e81946a73e96"
EMPTY_SHA256 = hashlib.sha256(b"").hexdigest()
LAUNCHER_STDERR_BYTES = 175
LAUNCHER_STDERR_SHA256 = (
    "e0700e9cd69b2f3069cec7ca0f686233777c03cc5ce8ecbdf9c66c346b3a248e"
)
PRE_CENSUS_BYTES = 267
PRE_CENSUS_SHA256 = "94ed32e37621ef568e3be9b73746d3a14d8a1fc3adc66ab2cb992a01f88cd64c"
EXTERNAL_ARCHIVE_BYTES = 133120
EXTERNAL_ARCHIVE_SHA256 = (
    "e2ca2fe06d25cd78f8f3a507749c82eed14a72b4bdb7b6c34ba478dcbcc813c3"
)
READ_CHUNK = 1024 * 1024

EVIDENCE_LOGS = (
    "bash-syntax.exit-status",
    "bash-syntax.stderr",
    "bash-syntax.stdout",
    "bundle-verify.exit-status",
    "bundle-verify.stderr",
    "bundle-verify.stdout",
    "clone.exit-status",
    "clone.stderr",
    "clone.stdout",
    "pytest.exit-status",
    "pytest.launcher-stderr",
    "pytest.stderr",
    "pytest.stdout",
)
EVIDENCE_RECORDS = ("process-census-pre.json",)
EVIDENCE_TMP = (
    "g3-changes.actual",
    "g3-changes.expected",
    "pe-before.csl",
    "pe-reverse-normalized.csl",
)
DOWNSTREAM_LABELS = (
    "junit-verify",
    "failure-replay",
    "host-only",
    "inactive-gate",
    "q3-builder",
)
ROOT_INPUTS = {
    "amendment-3.md": (
        "experiments/006_cho105_sparse_wse/"
        "M4_SPARSE_MULTICAST_PREREGISTRATION_AMENDMENT_3.md",
        8468,
        "29b8daccb1bc9ea9883016402b51aaa0362c36a0ae909bab5bbbed79b3a3f327",
    ),
    "run002-wrapper.sh": (
        "experiments/006_cho105_sparse_wse/commands_m4_sparse_multicast_run002.sh",
        65702,
        "4a327ff85d7439969a1f79294c2cd324375a21ef3a51a872ec6dc5e462d484c7",
    ),
    "run002-gate.py": (
        "experiments/006_cho105_sparse_wse/m4_run002_activation_gate.py",
        51741,
        "b74d16ba5f04fc61766009d0673ec4886e21d0519e80b468d4476ca3bc5d2c34",
    ),
    "repaired-pe.csl": (
        "experiments/006_cho105_sparse_wse/pe_m4_sparse_multicast_v2.csl",
        30800,
        "c1b3459769d9c957c50512870174596e82235eb233b93c0bc5c4468d4541a2b2",
    ),
}


class ClosureError(RuntimeError):
    pass


@dataclass(frozen=True)
class Snapshot:
    path: Path
    data: bytes
    sha256: str
    size: int
    mode: int
    device: int
    inode: int
    mtime_ns: int
    ctime_ns: int


@dataclass(frozen=True)
class ArchiveEntry:
    archive_path: str
    source_path: str
    snapshot: Snapshot


def _fail(message: str) -> NoReturn:
    raise ClosureError(message)


def _stat_key(value: os.stat_result) -> tuple[int, ...]:
    return (
        value.st_dev,
        value.st_ino,
        value.st_mode,
        value.st_nlink,
        value.st_uid,
        value.st_gid,
        value.st_size,
        value.st_mtime_ns,
        value.st_ctime_ns,
    )


def _snapshot(path: Path, *, allow_empty: bool = False) -> Snapshot:
    before_path = os.lstat(path)
    if stat.S_ISLNK(before_path.st_mode) or not stat.S_ISREG(before_path.st_mode):
        _fail(f"not a regular non-symlink file: {path}")
    flags = os.O_RDONLY | getattr(os, "O_CLOEXEC", 0) | getattr(os, "O_NOFOLLOW", 0)
    descriptor = os.open(path, flags)
    try:
        before = os.fstat(descriptor)
        if _stat_key(before) != _stat_key(before_path):
            _fail(f"file changed while opened: {path}")
        blocks: list[bytes] = []
        while True:
            block = os.read(descriptor, READ_CHUNK)
            if not block:
                break
            blocks.append(block)
        after = os.fstat(descriptor)
    finally:
        os.close(descriptor)
    after_path = os.lstat(path)
    if _stat_key(before) != _stat_key(after) or _stat_key(after) != _stat_key(after_path):
        _fail(f"file changed while read: {path}")
    data = b"".join(blocks)
    if len(data) != after.st_size or (not allow_empty and not data):
        _fail(f"file read is empty or inconsistent: {path}")
    return Snapshot(
        path=path,
        data=data,
        sha256=hashlib.sha256(data).hexdigest(),
        size=len(data),
        mode=stat.S_IMODE(after.st_mode),
        device=after.st_dev,
        inode=after.st_ino,
        mtime_ns=after.st_mtime_ns,
        ctime_ns=after.st_ctime_ns,
    )


def _real_directory(path: Path, label: str) -> None:
    value = os.lstat(path)
    if stat.S_ISLNK(value.st_mode) or not stat.S_ISDIR(value.st_mode):
        _fail(f"{label} is not a real directory: {path}")
    if path.resolve(strict=True) != path:
        _fail(f"{label} path is not canonical: {path}")


def _absent(path: Path, label: str) -> None:
    try:
        os.lstat(path)
    except FileNotFoundError:
        return
    _fail(f"{label} must be absent: {path}")


def _expect(snapshot: Snapshot, size: int, digest: str, label: str) -> None:
    if snapshot.size != size or snapshot.sha256 != digest:
        _fail(f"{label} identity differs")


def _canonical(value: Mapping[str, Any]) -> bytes:
    return (
        json.dumps(
            value,
            sort_keys=True,
            separators=(",", ":"),
            ensure_ascii=False,
            allow_nan=False,
        ).encode("utf-8")
        + b"\n"
    )


def _strict_json(data: bytes, label: str) -> dict[str, Any]:
    def pairs(items: list[tuple[str, Any]]) -> dict[str, Any]:
        result: dict[str, Any] = {}
        for key, value in items:
            if key in result:
                _fail(f"duplicate key in {label}: {key}")
            result[key] = value
        return result

    def reject(value: str) -> None:
        _fail(f"non-finite constant in {label}: {value}")

    try:
        value = json.loads(
            data.decode("utf-8", errors="strict"),
            object_pairs_hook=pairs,
            parse_constant=reject,
        )
    except (UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise ClosureError(f"{label} is not strict UTF-8 JSON") from exc
    if type(value) is not dict:
        _fail(f"{label} root is not an object")
    return value


def _run_git(*arguments: str) -> str:
    completed = subprocess.run(
        ("/usr/bin/git", "-C", str(ROOT), *arguments),
        check=False,
        stdin=subprocess.DEVNULL,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        env={
            "HOME": "/home/ubuntu",
            "PATH": "/usr/bin:/bin",
            "LC_ALL": "C",
            "GIT_CONFIG_NOSYSTEM": "1",
            "GIT_CONFIG_GLOBAL": "/dev/null",
        },
    )
    if completed.returncode != 0 or completed.stderr:
        _fail(f"read-only git command failed: {' '.join(arguments)}")
    return completed.stdout.decode("utf-8", errors="strict")


def _walk_regular_files(root: Path, prefix: str) -> list[ArchiveEntry]:
    entries: list[ArchiveEntry] = []
    for current, directories, files in os.walk(root, topdown=True, followlinks=False):
        current_path = Path(current)
        for name in sorted(directories):
            value = os.lstat(current_path / name)
            if stat.S_ISLNK(value.st_mode) or not stat.S_ISDIR(value.st_mode):
                _fail(f"non-directory or symlink in {root}: {current_path / name}")
        directories.sort()
        for name in sorted(files):
            path = current_path / name
            relative = path.relative_to(root).as_posix()
            entries.append(
                ArchiveEntry(f"{prefix}/{relative}", str(path), _snapshot(path, allow_empty=True))
            )
    return entries


def _collect() -> tuple[list[ArchiveEntry], dict[str, Any]]:
    for path, label in ((ROOT, "attempt root"), (EVIDENCE, "evidence"), (SCRATCH, "scratch")):
        _real_directory(path, label)
    _absent(Q3_OUTPUT, "Q3 output")
    _absent(RUN002_CLAIM, "run-002 claim")
    _absent(RUN002_RESULTS, "run-002 results")

    qualifier = _snapshot(QUALIFIER)
    builder = _snapshot(BUILDER)
    external = _snapshot(EXTERNAL_ARCHIVE)
    _expect(qualifier, QUALIFIER_BYTES, QUALIFIER_SHA256, "qualifier")
    _expect(builder, BUILDER_BYTES, BUILDER_SHA256, "builder")
    _expect(
        external,
        EXTERNAL_ARCHIVE_BYTES,
        EXTERNAL_ARCHIVE_SHA256,
        "run-001 external archive",
    )

    if set(os.listdir(EVIDENCE)) != {"logs", "records", "tmp"}:
        _fail("attempt-001 evidence root inventory differs")
    for child in (EVIDENCE / "logs", EVIDENCE / "records", EVIDENCE / "tmp"):
        _real_directory(child, f"evidence child {child.name}")
    if tuple(sorted(os.listdir(EVIDENCE / "logs"))) != EVIDENCE_LOGS:
        _fail("attempt-001 evidence log inventory differs")
    if tuple(sorted(os.listdir(EVIDENCE / "records"))) != EVIDENCE_RECORDS:
        _fail("attempt-001 evidence record inventory differs")
    if tuple(sorted(os.listdir(EVIDENCE / "tmp"))) != EVIDENCE_TMP:
        _fail("attempt-001 evidence tmp inventory differs")
    _absent(EVIDENCE / "records/focused-tests.junit.xml", "host JUnit")
    for label in DOWNSTREAM_LABELS:
        for suffix in ("stdout", "launcher-stderr", "stderr", "exit-status"):
            _absent(EVIDENCE / f"logs/{label}.{suffix}", f"downstream {label}.{suffix}")

    entries = [
        ArchiveEntry("inputs/qualifier-v2.sh", str(QUALIFIER), qualifier),
        ArchiveEntry("inputs/q3-builder.py", str(BUILDER), builder),
        ArchiveEntry("inputs/run001-failure-archive.tar", str(EXTERNAL_ARCHIVE), external),
    ]
    entries.extend(_walk_regular_files(EVIDENCE, "attempt001/evidence"))
    entries.extend(_walk_regular_files(SCRATCH, "attempt001/scratch"))

    pytest_stdout = _snapshot(EVIDENCE / "logs/pytest.stdout")
    pytest_stderr = _snapshot(EVIDENCE / "logs/pytest.stderr", allow_empty=True)
    pytest_launcher = _snapshot(EVIDENCE / "logs/pytest.launcher-stderr")
    pytest_status = _snapshot(EVIDENCE / "logs/pytest.exit-status")
    pre_census = _snapshot(EVIDENCE / "records/process-census-pre.json")
    _expect(pytest_stdout, PYTEST_STDOUT_BYTES, PYTEST_STDOUT_SHA256, "pytest stdout")
    _expect(pytest_stderr, 0, EMPTY_SHA256, "pytest program stderr")
    _expect(
        pytest_launcher,
        LAUNCHER_STDERR_BYTES,
        LAUNCHER_STDERR_SHA256,
        "pytest launcher stderr",
    )
    if pytest_status.data != b"1\n":
        _fail("pytest exit status is not exact 1 LF")
    _expect(pre_census, PRE_CENSUS_BYTES, PRE_CENSUS_SHA256, "pre process census")
    census_record = _strict_json(pre_census.data, "pre process census")
    if census_record.get("relevant_process_count") != 0 or census_record.get(
        "relevant_processes"
    ) != []:
        _fail("pre process census is nonzero")

    for label in ("clone", "bundle-verify", "bash-syntax"):
        if _snapshot(EVIDENCE / f"logs/{label}.exit-status").data != b"0\n":
            _fail(f"completed stage did not exit zero: {label}")

    _real_directory(RUN001_CLAIM, "run-001 claim")
    if stat.S_IMODE(os.lstat(RUN001_CLAIM).st_mode) != 0o500:
        _fail("run-001 claim mode differs")
    if set(os.listdir(RUN001_CLAIM)) != {"activation-gate-initial.json", "claim.txt"}:
        _fail("run-001 claim inventory differs")
    run001_gate = _snapshot(RUN001_CLAIM / "activation-gate-initial.json")
    run001_text = _snapshot(RUN001_CLAIM / "claim.txt")
    _expect(
        run001_gate,
        2653,
        "3e658c34489750a19863b3ab23cb954361eaad04b230f99f24e8e2f20a727992",
        "run-001 activation claim",
    )
    _expect(
        run001_text,
        196,
        "6e05d336f8408dded17182d38b6287953a559347db5893e0accdbc4cd3e45346",
        "run-001 claim text",
    )
    entries.extend(
        (
            ArchiveEntry("attempt001/run001-claim/activation-gate-initial.json", str(run001_gate.path), run001_gate),
            ArchiveEntry("attempt001/run001-claim/claim.txt", str(run001_text.path), run001_text),
        )
    )

    if _run_git("rev-parse", "HEAD").strip() != G3:
        _fail("attempt root HEAD is not G3")
    if _run_git("rev-parse", "HEAD^").strip() != R:
        _fail("attempt root parent is not R")
    if _run_git("rev-parse", "HEAD^^").strip() != F:
        _fail("attempt root grandparent is not F")
    if _run_git("status", "--porcelain=v1", "--untracked-files=all"):
        _fail("attempt root is not git-clean")
    for archive_name, (relative, size, digest) in ROOT_INPUTS.items():
        snap = _snapshot(ROOT / relative)
        _expect(snap, size, digest, f"root input {archive_name}")
        entries.append(ArchiveEntry(f"attempt001/root-inputs/{archive_name}", str(snap.path), snap))

    inventory = {
        "evidence_logs": list(EVIDENCE_LOGS),
        "evidence_records": list(EVIDENCE_RECORDS),
        "evidence_tmp": list(EVIDENCE_TMP),
        "scratch_archived_regular_files": sum(
            entry.archive_path.startswith("attempt001/scratch/") for entry in entries
        ),
        "host_junit_present": False,
        "downstream_labels_present": [],
        "q3_output_present": False,
        "run002_claim_present": False,
        "run002_results_present": False,
    }
    return sorted(entries, key=lambda item: item.archive_path), inventory


def _manifest(entries: list[ArchiveEntry], inventory: dict[str, Any]) -> dict[str, Any]:
    return {
        "schema": "waferqeq.m4-run002-q3-attempt001-failure-evidence-manifest",
        "version": 1,
        "attempt_id": ATTEMPT_ID,
        "entries": [
            {
                "archive_path": entry.archive_path,
                "source_path": entry.source_path,
                "bytes": entry.snapshot.size,
                "sha256": entry.snapshot.sha256,
                "mode": f"{entry.snapshot.mode:04o}",
            }
            for entry in entries
        ],
        "inventory": inventory,
    }


def _closure(manifest_data: bytes) -> dict[str, Any]:
    return {
        "schema": "waferqeq.m4-run002-q3-qualification-failure-closure",
        "version": 1,
        "status": "verified-terminal-pytest-container-bind-boundary-failure",
        "attempt_id": ATTEMPT_ID,
        "event_window_utc": {
            "pre_census": "2026-08-17T00:00:27Z",
            "pytest_terminal": "2026-08-17T00:00:32Z",
        },
        "source": {
            "governance_commit": G3,
            "source_repair_commit": R,
            "failure_closure_commit": F,
            "qualifier": {"bytes": QUALIFIER_BYTES, "sha256": QUALIFIER_SHA256},
            "builder": {"bytes": BUILDER_BYTES, "sha256": BUILDER_SHA256},
        },
        "terminal_failure": {
            "stage": "pytest",
            "exit_status": 1,
            "failure_class": "container-bind-boundary",
            "root_cause": (
                "qualifier changed PWD to the fresh repository root; authenticated "
                "cs_python bound only that PWD and TMPDIR, so the sibling run-001 "
                "failure archive and evidence destination were not host-visible"
            ),
            "tests_collected": 256,
            "tests_passed": 229,
            "tests_failed": 27,
            "failure_partition": {
                "run001_failure_closure_tests": 3,
                "run002_activation_gate_tests": 24,
            },
            "common_error": (
                "FileNotFoundError/ENOENT for /home/ubuntu/"
                "wafer-qeq-m4-run-001-compile-failure-478a8079.tar"
            ),
            "scientific_source_defect_observed": False,
        },
        "completed_stages": ["clone", "bundle-verify", "bash-syntax", "pre-process-census"],
        "not_executed": [
            "junit-verify",
            "failure-replay",
            "host-only",
            "inactive-gate",
            "post-process-census",
            "q3-builder",
        ],
        "evidence": {
            "manifest": {
                "bytes": len(manifest_data),
                "sha256": hashlib.sha256(manifest_data).hexdigest(),
            },
            "pytest_stdout": {
                "bytes": PYTEST_STDOUT_BYTES,
                "sha256": PYTEST_STDOUT_SHA256,
            },
            "pytest_program_stderr": {"bytes": 0, "sha256": EMPTY_SHA256},
            "pytest_launcher_stderr": {
                "bytes": LAUNCHER_STDERR_BYTES,
                "sha256": LAUNCHER_STDERR_SHA256,
            },
            "pytest_exit_status_sha256": hashlib.sha256(b"1\n").hexdigest(),
            "pre_process_census": {
                "bytes": PRE_CENSUS_BYTES,
                "sha256": PRE_CENSUS_SHA256,
                "relevant_process_count": 0,
            },
            "host_junit_present": False,
        },
        "observations": {
            "attempt_root_git_clean_at_g3": True,
            "run001_claim_preserved": True,
            "run002_claim_created": False,
            "run002_results_created": False,
            "q3_created": False,
            "compiler_invoked": False,
            "compiled_tree_audit_executed": False,
            "simulator_or_runtime_invoked": False,
            "timing_observed": False,
            "chemistry_outcome_observed": False,
            "performance_outcome_observed": False,
            "physical_wse3_executed": False,
        },
        "recovery_boundary": (
            "Attempt-001 namespaces are terminal and immutable. Any recovery must "
            "use fresh attempt-002 root/evidence/scratch namespaces, preserve G3 and "
            "the Q3 builder bytes, and repair only host/container path visibility."
        ),
        "claim_boundary": (
            "Compiler-free qualification infrastructure failure only; no CSL compile, "
            "simulator/runtime execution, timing, chemistry result, performance result, "
            "or physical WSE-3 observation."
        ),
    }


def _tar_bytes(
    entries: list[ArchiveEntry], manifest_data: bytes, closure_data: bytes
) -> bytes:
    buffer = io.BytesIO()
    with tarfile.open(fileobj=buffer, mode="w", format=tarfile.USTAR_FORMAT) as archive:
        members: list[tuple[str, bytes, int]] = [
            ("closure.json", closure_data, 0o600),
            ("manifest.json", manifest_data, 0o600),
        ]
        members.extend(
            (entry.archive_path, entry.snapshot.data, entry.snapshot.mode) for entry in entries
        )
        for name, data, mode in sorted(members, key=lambda item: item[0]):
            info = tarfile.TarInfo(name)
            info.size = len(data)
            info.mode = mode
            info.uid = 0
            info.gid = 0
            info.uname = ""
            info.gname = ""
            info.mtime = 0
            archive.addfile(info, io.BytesIO(data))
    return buffer.getvalue()


def _binding(
    manifest_data: bytes, closure_data: bytes, archive_data: bytes
) -> dict[str, Any]:
    return {
        "schema": "waferqeq.m4-run002-q3-attempt001-failure-archive-binding",
        "version": 1,
        "attempt_id": ATTEMPT_ID,
        "manifest": {
            "path": "manifest.json",
            "bytes": len(manifest_data),
            "sha256": hashlib.sha256(manifest_data).hexdigest(),
        },
        "closure": {
            "path": "closure.json",
            "bytes": len(closure_data),
            "sha256": hashlib.sha256(closure_data).hexdigest(),
        },
        "archive": {
            "path": "evidence.tar",
            "bytes": len(archive_data),
            "sha256": hashlib.sha256(archive_data).hexdigest(),
        },
    }


def _write_new(path: Path, data: bytes) -> None:
    descriptor = os.open(
        path,
        os.O_WRONLY
        | os.O_CREAT
        | os.O_EXCL
        | getattr(os, "O_CLOEXEC", 0)
        | getattr(os, "O_NOFOLLOW", 0),
        0o600,
    )
    try:
        os.fchmod(descriptor, 0o600)
        offset = 0
        while offset < len(data):
            written = os.write(descriptor, data[offset:])
            if written <= 0:
                _fail(f"short write: {path}")
            offset += written
        os.fsync(descriptor)
        value = os.fstat(descriptor)
        if (
            not stat.S_ISREG(value.st_mode)
            or value.st_nlink != 1
            or stat.S_IMODE(value.st_mode) != 0o600
            or value.st_size != len(data)
        ):
            _fail(f"new file metadata differs: {path}")
    finally:
        os.close(descriptor)


def _expected() -> tuple[bytes, bytes, bytes, bytes]:
    entries, inventory = _collect()
    manifest_data = _canonical(_manifest(entries, inventory))
    closure_data = _canonical(_closure(manifest_data))
    archive_data = _tar_bytes(entries, manifest_data, closure_data)
    binding_data = _canonical(_binding(manifest_data, closure_data, archive_data))
    return manifest_data, closure_data, archive_data, binding_data


def _verify_package(expected: tuple[bytes, bytes, bytes, bytes]) -> dict[str, Any]:
    _real_directory(PACKAGE, "failure package")
    if stat.S_IMODE(os.lstat(PACKAGE).st_mode) != 0o700:
        _fail("failure package directory mode differs")
    names = ("archive-binding.json", "closure.json", "evidence.tar", "manifest.json")
    if tuple(sorted(os.listdir(PACKAGE))) != names:
        _fail("failure package inventory differs")
    expected_by_name = dict(
        zip(
            ("manifest.json", "closure.json", "evidence.tar", "archive-binding.json"),
            expected,
            strict=True,
        )
    )
    for name, data in expected_by_name.items():
        snapshot = _snapshot(PACKAGE / name)
        if snapshot.mode != 0o600 or snapshot.data != data:
            _fail(f"failure package member differs: {name}")
    closure = _strict_json(expected_by_name["closure.json"], "closure")
    manifest = _strict_json(expected_by_name["manifest.json"], "manifest")
    binding = _strict_json(expected_by_name["archive-binding.json"], "archive binding")
    return {
        "status": "verified",
        "package": str(PACKAGE),
        "closure_sha256": hashlib.sha256(expected_by_name["closure.json"]).hexdigest(),
        "manifest_sha256": hashlib.sha256(expected_by_name["manifest.json"]).hexdigest(),
        "archive_sha256": hashlib.sha256(expected_by_name["evidence.tar"]).hexdigest(),
        "binding_sha256": hashlib.sha256(
            expected_by_name["archive-binding.json"]
        ).hexdigest(),
        "archived_entries": len(manifest["entries"]),
        "closure_status": closure["status"],
        "binding_archive_bytes": binding["archive"]["bytes"],
    }


def _build() -> dict[str, Any]:
    _absent(PACKAGE, "failure package")
    expected = _expected()
    os.mkdir(PACKAGE, 0o700)
    os.chmod(PACKAGE, 0o700)
    for name, data in zip(
        ("manifest.json", "closure.json", "evidence.tar", "archive-binding.json"),
        expected,
        strict=True,
    ):
        _write_new(PACKAGE / name, data)
    return _verify_package(expected)


def _parse_args(argv: Sequence[str]) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mode", choices=("build", "verify"))
    return parser.parse_args(argv)


def main(argv: Sequence[str] | None = None) -> int:
    args = _parse_args(sys.argv[1:] if argv is None else argv)
    result = _build() if args.mode == "build" else _verify_package(_expected())
    sys.stdout.buffer.write(b"RESULT_JSON=" + _canonical(result))
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except (ClosureError, OSError, subprocess.SubprocessError) as exc:
        print(f"CLOSURE_ERROR: {exc}", file=sys.stderr)
        raise SystemExit(1)
