#!/usr/bin/env python3
"""Offline package validation and raw-evidence archiving for M4 Run003 Q."""

from __future__ import annotations

import argparse
import gzip
import hashlib
import io
import json
import os
from pathlib import Path, PurePosixPath
import re
import stat
import tarfile
from typing import Any


PACKAGE_SCHEMA = "waferqeq.m4-run003-q-package-manifest.v1"
RAW_SCHEMA = "waferqeq.m4-run003-q-raw-evidence-manifest.v1"
GOVERNANCE_COMMIT = "ee74a8e959ccf388c71ceaf0d1c0242b3cd40ef2"
RAW_PREFIX = "run003-q-raw-evidence-v1"
QUALIFICATION_NAMESPACE = "/home/ubuntu/waferqeq-run003-preactivation-ee74a8e959cc-v2"
CONTROL_PATH = Path("/home/ubuntu/waferqeq-run003-unbound-control-f388c71ceaf0.txt")
CONTROL_PAYLOAD = b"waferqeq-run003-contained-home-control-f388c71ceaf0-v2\n"
RAW_REQUIRED_RELATIVES = frozenset(
    {
        "records/absence.json",
        "records/container-mount.json",
        "records/control-after.json",
        "records/control-before.json",
        "records/explicit-apptainer-bindpath.json",
        "records/focused-tests.junit.xml",
        "records/host-identity.json",
        "records/host-oracle.json",
        "records/package-manifest.json",
        "records/persistence-inside.json",
        "records/process-census-post.json",
        "records/process-census-pre.json",
        "records/qualified-output-probe.json",
        "records/run003-preactivation-q.json",
        "records/sdk-directory.actual.inventory",
        "records/sdk-directory.gate-e.inventory",
        "records/sdk-inventory-comparison.json",
        "records/source-verification.json",
        "records/wrapper-bash-syntax.json",
    }
)


class ArtifactError(RuntimeError):
    pass


def fail(message: str) -> None:
    raise ArtifactError(message)


def canonical(value: object) -> bytes:
    return (
        json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=True)
        + "\n"
    ).encode("ascii")


def sha256(payload: bytes) -> str:
    return hashlib.sha256(payload).hexdigest()


def write_new(path: Path, payload: bytes, mode: int) -> None:
    if path.exists() or path.is_symlink():
        fail(f"refusing to overwrite: {path}")
    descriptor = os.open(
        path,
        os.O_WRONLY
        | os.O_CREAT
        | os.O_EXCL
        | getattr(os, "O_CLOEXEC", 0)
        | getattr(os, "O_NOFOLLOW", 0),
        mode,
    )
    try:
        view = memoryview(payload)
        while view:
            written = os.write(descriptor, view)
            if written <= 0:
                fail(f"short write: {path}")
            view = view[written:]
        os.fsync(descriptor)
    finally:
        os.close(descriptor)


def copy_new(source: Path, destination: Path, mode: int) -> dict[str, object]:
    payload, _source_mode = stable_file(source, label="exclusive-copy source")
    write_new(destination, payload, mode)
    copied, copied_mode = stable_file(destination, label="exclusive-copy destination")
    if copied != payload or copied_mode != mode:
        fail("exclusive copy identity or mode differs")
    return {
        "bytes": len(payload),
        "mode": f"{mode:04o}",
        "sha256": sha256(payload),
        "status": "exclusive-copy-created",
    }


def create_control(path: Path) -> dict[str, object]:
    if path != CONTROL_PATH:
        fail("contained-home control path differs")
    if not re.fullmatch(
        r"/home/ubuntu/waferqeq-run003-unbound-control-[0-9a-f]{12}[.]txt",
        str(path),
    ):
        fail("contained-home control path violates gate form")
    write_new(path, CONTROL_PAYLOAD, 0o400)
    payload, mode = stable_file(path, label="contained-home control")
    if payload != CONTROL_PAYLOAD or mode != 0o400:
        fail("contained-home control identity differs after creation")
    return {
        "bytes": len(payload),
        "mode": "0400",
        "path": str(path),
        "sha256": sha256(payload),
        "status": "exclusive-control-created",
    }


def bindpath_ledger(bindpath: str) -> dict[str, object]:
    namespace = QUALIFICATION_NAMESPACE
    sources = [
        (
            "external-run001-archive",
            f"{namespace}/wafer-qeq-m4-run-001-compile-failure-478a8079.tar",
        ),
        ("run001-claim", "/home/ubuntu/.waferqeq-m4-v2-run-001.claim"),
        ("run002-claim", "/home/ubuntu/.waferqeq-m4-v2-run-002.claim"),
        (
            "attempt004-closure",
            f"{namespace}/m4_run002_g16_science_attempt004_compiled_tree_audit_failure_closure_v1.json",
        ),
        (
            "attempt004-verifier",
            f"{namespace}/verify_m4_run002_g16_science_attempt004_failure_closure_v1.py",
        ),
        (
            "attempt004-archive",
            f"{namespace}/m4-run002-g16-science-attempt004-evidence-v2.tar.gz",
        ),
        ("frozen-sdk-directory", "/home/ubuntu/software/cerebras/sdk/cs_sdk"),
    ]
    expected = ",".join(f"{path}:{path}:ro" for _role, path in sources)
    if bindpath != expected:
        fail("explicit APPTAINER_BINDPATH differs from exact seven-entry allowlist")
    return {
        "entries": [
            {"destination": path, "mode": "ro", "role": role, "source": path}
            for role, path in sources
        ],
        "entry_count": 7,
        "host_home_root_bind_present": False,
        "status": "explicit-apptainer-bindpath-verified",
    }


def safe_relative(value: str) -> bool:
    path = PurePosixPath(value)
    return (
        bool(value)
        and not path.is_absolute()
        and ".." not in path.parts
        and path.as_posix() == value
    )


def stable_file(path: Path, *, label: str) -> tuple[bytes, int]:
    flags = os.O_RDONLY | getattr(os, "O_CLOEXEC", 0) | getattr(os, "O_NOFOLLOW", 0)
    try:
        descriptor = os.open(path, flags)
    except OSError as exc:
        raise ArtifactError(f"cannot open {label} without following symlinks: {path}") from exc
    try:
        before = os.fstat(descriptor)
        if not stat.S_ISREG(before.st_mode) or before.st_nlink != 1:
            fail(f"{label} is not a single-link regular file: {path}")
        chunks: list[bytes] = []
        while True:
            chunk = os.read(descriptor, 1024 * 1024)
            if not chunk:
                break
            chunks.append(chunk)
        payload = b"".join(chunks)
        after = os.fstat(descriptor)
    finally:
        os.close(descriptor)
    fields = ("st_dev", "st_ino", "st_mode", "st_nlink", "st_size", "st_mtime_ns", "st_ctime_ns")
    if tuple(getattr(before, field) for field in fields) != tuple(
        getattr(after, field) for field in fields
    ):
        fail(f"{label} changed while read: {path}")
    if len(payload) != before.st_size:
        fail(f"{label} size differs: {path}")
    return payload, stat.S_IMODE(before.st_mode)


def strict_canonical_json(payload: bytes, *, label: str) -> dict[str, Any]:
    try:
        def reject_duplicates(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
            result: dict[str, Any] = {}
            for key, value in pairs:
                if key in result:
                    fail(f"duplicate JSON key in {label}: {key}")
                result[key] = value
            return result

        def reject_constant(value: str) -> None:
            fail(f"non-finite JSON constant in {label}: {value}")

        value = json.loads(
            payload.decode("ascii"),
            object_pairs_hook=reject_duplicates,
            parse_constant=reject_constant,
        )
    except (UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise ArtifactError(f"{label} is not strict ASCII JSON") from exc
    if type(value) is not dict or canonical(value) != payload:
        fail(f"{label} is not a canonical JSON object")
    return value


def validate_package(root: Path) -> dict[str, object]:
    root = root.resolve(strict=True)
    manifest_path = root / "package-manifest.json"
    manifest_payload, _mode = stable_file(manifest_path, label="package manifest")
    manifest = strict_canonical_json(manifest_payload, label="package manifest")
    if (
        set(manifest) != {"governance_commit", "members", "schema", "status", "version"}
        or manifest.get("schema") != PACKAGE_SCHEMA
        or type(manifest.get("version")) is not int
        or manifest.get("version") != 1
        or manifest.get("governance_commit") != GOVERNANCE_COMMIT
        or manifest.get("status") != "sealed-offline-package"
    ):
        fail("package manifest header differs")
    members = manifest.get("members")
    if type(members) is not list or not members:
        fail("package manifest member list differs")
    expected_paths: list[str] = []
    for item in members:
        if type(item) is not dict or set(item) != {"path", "bytes", "sha256", "mode"}:
            fail("package manifest member record differs")
        relative = item["path"]
        if (
            type(relative) is not str
            or not safe_relative(relative)
            or type(item["bytes"]) is not int
            or item["bytes"] < 0
            or type(item["sha256"]) is not str
            or re.fullmatch(r"[0-9a-f]{64}", item["sha256"]) is None
            or type(item["mode"]) is not str
            or re.fullmatch(r"0[0-7]{3}", item["mode"]) is None
        ):
            fail("package manifest path is unsafe")
        expected_paths.append(relative)
        path = root.joinpath(*PurePosixPath(relative).parts)
        payload, mode = stable_file(path, label=f"package member {relative}")
        if (
            item["bytes"] != len(payload)
            or item["sha256"] != sha256(payload)
            or item["mode"] != f"{mode:04o}"
        ):
            fail(f"package member identity differs: {relative}")
    if expected_paths != sorted(expected_paths) or len(expected_paths) != len(set(expected_paths)):
        fail("package manifest paths are not sorted and unique")
    actual_paths: list[str] = []
    actual_directories: list[str] = []
    for path in root.rglob("*"):
        relative = path.relative_to(root).as_posix()
        metadata = path.lstat()
        if stat.S_ISLNK(metadata.st_mode):
            fail(f"package contains a symlink: {relative}")
        if stat.S_ISDIR(metadata.st_mode):
            actual_directories.append(relative)
        elif stat.S_ISREG(metadata.st_mode):
            if path != manifest_path:
                actual_paths.append(relative)
        else:
            fail(f"package contains a special filesystem entry: {relative}")
    actual_paths.sort()
    actual_directories.sort()
    if actual_paths != expected_paths:
        fail("package extracted-file inventory differs")
    expected_directories = sorted(
        {
            parent.as_posix()
            for relative in expected_paths
            for parent in PurePosixPath(relative).parents
            if parent.as_posix() != "."
        }
    )
    if actual_directories != expected_directories:
        fail("package extracted-directory topology differs")
    result = {
        "status": "package-validation-passed",
        "governance_commit": GOVERNANCE_COMMIT,
        "members": len(members),
        "manifest_bytes": len(manifest_payload),
        "manifest_sha256": sha256(manifest_payload),
    }
    return result


def snapshot_control(path: Path) -> dict[str, object]:
    payload, mode = stable_file(path, label="host-home control")
    metadata = path.lstat()
    return {
        "snapshot": {
            "bytes": len(payload),
            "sha256": sha256(payload),
            "device_inode": f"{metadata.st_dev}:{metadata.st_ino}",
            "mode": f"{mode:04o}",
            "present": True,
            "symlink": False,
            "type": "regular",
        }
    }


def persistence_identity(paths: list[tuple[str, Path]]) -> dict[str, object]:
    result: dict[str, object] = {}
    for role, path in paths:
        payload, _mode = stable_file(path, label=role)
        result[role] = {"bytes": len(payload), "sha256": sha256(payload)}
    return result


def raw_member(name: str, payload: bytes, mode: int) -> tuple[tarfile.TarInfo, io.BytesIO]:
    info = tarfile.TarInfo(name=name)
    info.size = len(payload)
    info.mode = mode
    info.uid = 0
    info.gid = 0
    info.uname = ""
    info.gname = ""
    info.mtime = 0
    return info, io.BytesIO(payload)


def build_raw_archive(evidence_root: Path, output: Path) -> dict[str, object]:
    evidence_root = evidence_root.resolve(strict=True)
    if output.exists() or output.is_symlink():
        fail(f"refusing to overwrite raw archive: {output}")
    paths = sorted(path for path in evidence_root.rglob("*") if path.is_file())
    if not paths:
        fail("raw evidence root is empty")
    records: list[dict[str, object]] = []
    payloads: list[tuple[str, bytes, int]] = []
    for path in paths:
        relative = path.relative_to(evidence_root).as_posix()
        if not safe_relative(relative):
            fail(f"unsafe raw evidence path: {relative}")
        payload, mode = stable_file(path, label=f"raw evidence {relative}")
        archive_name = f"{RAW_PREFIX}/{relative}"
        records.append(
            {
                "path": archive_name,
                "bytes": len(payload),
                "sha256": sha256(payload),
                "mode": f"{mode:04o}",
            }
        )
        payloads.append((archive_name, payload, mode))
    observed_relatives = {path.relative_to(evidence_root).as_posix() for path in paths}
    if not RAW_REQUIRED_RELATIVES <= observed_relatives:
        missing = sorted(RAW_REQUIRED_RELATIVES - observed_relatives)
        fail(f"raw evidence required records are absent: {missing}")
    manifest = {
        "schema": RAW_SCHEMA,
        "version": 1,
        "status": "complete-compiler-free-qualification-evidence",
        "governance_commit": GOVERNANCE_COMMIT,
        "members": records,
        "observations": {
            "compiler_executed": False,
            "compiled_tree_audit_executed": False,
            "materialization_executed": False,
            "fabric_simulator_executed": False,
            "timer_free_qualification_executed": False,
            "retained_timing_executed": False,
            "chemistry_outcome_observed": False,
            "performance_outcome_observed": False,
            "physical_wse3_executed": False,
        },
    }
    manifest_payload = canonical(manifest)
    memory = io.BytesIO()
    with gzip.GzipFile(fileobj=memory, mode="wb", filename="", mtime=0) as compressed:
        with tarfile.open(fileobj=compressed, mode="w", format=tarfile.USTAR_FORMAT) as archive:
            info, stream = raw_member(
                f"{RAW_PREFIX}/evidence-manifest.json", manifest_payload, 0o400
            )
            archive.addfile(info, stream)
            for name, payload, mode in payloads:
                info, stream = raw_member(name, payload, mode)
                archive.addfile(info, stream)
    archive_payload = memory.getvalue()
    write_new(output, archive_payload, 0o400)
    return {
        "status": "raw-evidence-archive-created",
        "bytes": len(archive_payload),
        "sha256": sha256(archive_payload),
        "manifest_bytes": len(manifest_payload),
        "manifest_sha256": sha256(manifest_payload),
        "members": len(records) + 1,
    }


def main() -> None:
    parser = argparse.ArgumentParser()
    subparsers = parser.add_subparsers(dest="command", required=True)
    validate = subparsers.add_parser("validate-package")
    validate.add_argument("--package-root", type=Path, required=True)
    copy_parser = subparsers.add_parser("copy-new")
    copy_parser.add_argument("--source", type=Path, required=True)
    copy_parser.add_argument("--destination", type=Path, required=True)
    copy_parser.add_argument("--mode", choices=("0400", "0500", "0600"), required=True)
    control = subparsers.add_parser("create-control")
    control.add_argument("--path", type=Path, required=True)
    bind_ledger = subparsers.add_parser("bind-ledger")
    bind_ledger.add_argument("--bindpath", required=True)
    snapshot = subparsers.add_parser("snapshot-control")
    snapshot.add_argument("--path", type=Path, required=True)
    persistence = subparsers.add_parser("persistence")
    persistence.add_argument("--junit", type=Path, required=True)
    persistence.add_argument("--qualified-output", type=Path, required=True)
    raw = subparsers.add_parser("build-raw")
    raw.add_argument("--evidence-root", type=Path, required=True)
    raw.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()

    if args.command == "validate-package":
        result = validate_package(args.package_root)
    elif args.command == "copy-new":
        result = copy_new(args.source, args.destination, int(args.mode, 8))
    elif args.command == "create-control":
        result = create_control(args.path)
    elif args.command == "bind-ledger":
        result = bindpath_ledger(args.bindpath)
    elif args.command == "snapshot-control":
        result = snapshot_control(args.path)
    elif args.command == "persistence":
        result = persistence_identity(
            [
                ("focused_tests_junit", args.junit),
                ("qualified_output_probe", args.qualified_output),
            ]
        )
    elif args.command == "build-raw":
        result = build_raw_archive(args.evidence_root, args.output)
    else:  # pragma: no cover
        fail("unknown command")
    sys_payload = canonical(result)
    os.write(1, sys_payload)


if __name__ == "__main__":
    main()
