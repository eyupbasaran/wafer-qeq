#!/usr/bin/env python3
"""Compiler-free contained-home and read-only-bind probe for M4 Run003 Q.

This program is intended to run only through the frozen ``cs_python`` helper.
It never imports a Cerebras runtime module and never invokes a subprocess.
"""

from __future__ import annotations

import argparse
import errno
import hashlib
import json
import os
from pathlib import Path
import re
import stat
from typing import Any


GOVERNANCE_COMMIT = "ee74a8e959ccf388c71ceaf0d1c0242b3cd40ef2"
MOUNT_SCHEMA = "waferqeq.m4-run003-container-probe.v1"
PROBE_SCHEMA = "waferqeq.m4-run003-qualified-output-probe.v1"


class ProbeError(RuntimeError):
    pass


def fail(message: str) -> None:
    raise ProbeError(message)


def canonical(value: object) -> bytes:
    return (
        json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=True)
        + "\n"
    ).encode("ascii")


def sha256(payload: bytes) -> str:
    return hashlib.sha256(payload).hexdigest()


def write_new(path: Path, payload: bytes) -> None:
    if path.exists() or path.is_symlink():
        fail(f"refusing to overwrite: {path}")
    if path.parent.is_symlink() or not path.parent.is_dir():
        fail(f"output parent is not an existing non-symlink directory: {path.parent}")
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
        view = memoryview(payload)
        while view:
            written = os.write(descriptor, view)
            if written <= 0:
                fail(f"short write: {path}")
            view = view[written:]
        os.fsync(descriptor)
    finally:
        os.close(descriptor)


def decode_mountinfo(value: str) -> str:
    replacements = {"\\040": " ", "\\011": "\t", "\\012": "\n", "\\134": "\\"}
    if "\\" in value:
        for encoded, decoded in replacements.items():
            value = value.replace(encoded, decoded)
        if "\\" in value:
            fail("mountinfo contains an unsupported escape")
    return value


def parse_mountinfo(raw_line: str) -> dict[str, Any]:
    if not raw_line or any(character in raw_line for character in "\r\n\x00"):
        fail("mountinfo line framing differs")
    fields = raw_line.split(" ")
    if "-" not in fields:
        fail("mountinfo separator is absent")
    separator = fields.index("-")
    if separator < 6 or len(fields) != separator + 4:
        fail("mountinfo field count differs")
    if not fields[0].isdigit() or not fields[1].isdigit():
        fail("mountinfo IDs are not decimal")
    if re.fullmatch(r"[0-9]+:[0-9]+", fields[2]) is None:
        fail("mountinfo major:minor differs")
    return {
        "raw_line": raw_line,
        "raw_line_sha256": sha256(raw_line.encode("utf-8")),
        "mount_id": int(fields[0]),
        "parent_id": int(fields[1]),
        "major_minor": fields[2],
        "root": decode_mountinfo(fields[3]),
        "mount_point": decode_mountinfo(fields[4]),
        "mount_options": fields[5].split(","),
        "optional_fields": fields[6:separator],
        "filesystem_type": fields[separator + 1],
        "mount_source": decode_mountinfo(fields[separator + 2]),
        "super_options": fields[separator + 3].split(","),
    }


def mountinfo_entries() -> list[dict[str, Any]]:
    try:
        payload = Path("/proc/self/mountinfo").read_bytes()
        text = payload.decode("ascii", errors="strict")
    except (OSError, UnicodeDecodeError) as exc:
        raise ProbeError("cannot read strict ASCII mountinfo") from exc
    if not payload.endswith(b"\n") or b"\x00" in payload:
        fail("mountinfo file framing differs")
    return [parse_mountinfo(line) for line in text.splitlines()]


def exact_mount(entries: list[dict[str, Any]], path: Path) -> dict[str, Any]:
    matches = [entry for entry in entries if entry["mount_point"] == str(path)]
    if len(matches) != 1:
        fail(f"exact mountinfo entry count differs for {path}: {len(matches)}")
    return matches[0]


def assert_regular(path: Path, *, label: str) -> os.stat_result:
    try:
        metadata = path.lstat()
    except OSError as exc:
        raise ProbeError(f"cannot stat {label}: {path}") from exc
    if path.is_symlink() or not stat.S_ISREG(metadata.st_mode):
        fail(f"{label} is not a regular non-symlink: {path}")
    if metadata.st_nlink != 1:
        fail(f"{label} link count differs from one: {path}")
    return metadata


def denied_write(
    path: Path, expected_errno: int, *, append_without_write: bool = False
) -> dict[str, object]:
    flags = (
        os.O_WRONLY
        | getattr(os, "O_CLOEXEC", 0)
        | getattr(os, "O_NOFOLLOW", 0)
    )
    if append_without_write:
        flags |= os.O_APPEND
    try:
        descriptor = os.open(path, flags)
    except OSError as exc:
        if exc.errno != expected_errno:
            fail(
                f"write denial errno differs for {path}: "
                f"expected={expected_errno} observed={exc.errno}"
            )
        return {
            "name": errno.errorcode[expected_errno],
            "number": expected_errno,
        }
    else:
        os.close(descriptor)
        fail(f"read-only bind unexpectedly allowed a write open: {path}")


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--repo-root", type=Path, required=True)
    parser.add_argument("--output-record", type=Path, required=True)
    parser.add_argument("--qualified-output", type=Path, required=True)
    parser.add_argument("--unbound-control", type=Path, required=True)
    parser.add_argument("--governance-commit", required=True)
    parser.add_argument("--external-run001-archive", type=Path, required=True)
    parser.add_argument("--run001-claim", type=Path, required=True)
    parser.add_argument("--run002-claim", type=Path, required=True)
    parser.add_argument("--attempt004-closure", type=Path, required=True)
    parser.add_argument("--attempt004-verifier", type=Path, required=True)
    parser.add_argument("--attempt004-archive", type=Path, required=True)
    parser.add_argument("--sdk-directory", type=Path, required=True)
    parser.add_argument("--sdk-artifact", type=Path, required=True)
    args = parser.parse_args()

    if args.governance_commit != GOVERNANCE_COMMIT:
        fail("governance commit differs")
    if Path.cwd().resolve() != args.repo_root.resolve():
        fail("container working directory differs from repository root")
    expected_environment = {
        "HOME": "/home/ubuntu",
        "USER": "ubuntu",
        "LOGNAME": "ubuntu",
        "PYTHONDONTWRITEBYTECODE": "1",
        "PYTHONNOUSERSITE": "1",
        "PYTEST_DISABLE_PLUGIN_AUTOLOAD": "1",
    }
    for name, expected in expected_environment.items():
        if os.environ.get(name) != expected:
            fail(f"container environment differs: {name}")

    file_roles = (
        ("external-run001-archive", args.external_run001_archive, 13),
        ("run001-claim", args.run001_claim / "claim.txt", 13),
        ("run002-claim", args.run002_claim / "claim.txt", 13),
        ("attempt004-failure-closure", args.attempt004_closure, 13),
        ("attempt004-failure-verifier", args.attempt004_verifier, 13),
        ("attempt004-terminal-archive", args.attempt004_archive, 13),
    )
    for role, path, _expected_errno in file_roles:
        assert_regular(path, label=role)
    if args.sdk_directory.is_symlink() or not args.sdk_directory.is_dir():
        fail("SDK directory is not a non-symlink directory")
    assert_regular(args.sdk_artifact, label="frozen SDK artifact")
    if args.sdk_artifact.parent != args.sdk_directory:
        fail("SDK artifact is not an immediate child of the SDK directory")

    entries = mountinfo_entries()
    denials: list[dict[str, object]] = []
    mount_records: dict[str, dict[str, Any]] = {}
    role_mount_paths = {
        "external-run001-archive": args.external_run001_archive,
        "run001-claim": args.run001_claim,
        "run002-claim": args.run002_claim,
        "attempt004-failure-closure": args.attempt004_closure,
        "attempt004-failure-verifier": args.attempt004_verifier,
        "attempt004-terminal-archive": args.attempt004_archive,
        "frozen-sdk-directory": args.sdk_directory,
    }
    for role, path in role_mount_paths.items():
        entry = exact_mount(entries, path)
        if "ro" not in entry["mount_options"] or "rw" in entry["mount_options"]:
            fail(f"read-only mount options differ: {role}")
        mount_records[role] = entry

    repo_mount = exact_mount(entries, args.repo_root)
    if "rw" not in repo_mount["mount_options"] or "ro" in repo_mount["mount_options"]:
        fail("repository-root PWD bind is not exactly read-write")

    for role, path, expected_errno in file_roles:
        denial = denied_write(path, expected_errno)
        denials.append(
            {
                "path_role": role,
                "mode": "ro",
                "mountinfo_exact_target": True,
                "write_open_rejected": True,
                "write_open_errno": denial,
            }
        )
    # Probe an existing file only.  If isolation is broken, opening and closing
    # without writing still leaves the frozen SDK bytes untouched.
    sdk_denial = denied_write(args.sdk_artifact, 30, append_without_write=True)
    denials.append(
        {
            "path_role": "frozen-sdk-directory",
            "mode": "ro",
            "mountinfo_exact_target": True,
            "write_open_rejected": True,
            "write_open_errno": sdk_denial,
        }
    )

    home = exact_mount(entries, Path("/home/ubuntu"))
    expected_home = {
        "root": "/home/ubuntu",
        "mount_point": "/home/ubuntu",
        "mount_options": ["rw", "nosuid", "nodev", "relatime"],
        "filesystem_type": "tmpfs",
        "mount_source": "tmpfs",
        "super_options": ["rw", "size=65536k", "uid=1000", "gid=1000", "inode64"],
    }
    for key, expected in expected_home.items():
        if home.get(key) != expected:
            fail(f"contained-home mount field differs: {key}")
    optional = home.get("optional_fields")
    if (
        not isinstance(optional, list)
        or len(optional) != 1
        or not isinstance(optional[0], str)
        or re.fullmatch(r"master:[1-9][0-9]*", optional[0]) is None
    ):
        fail("contained-home optional fields differ")
    if args.unbound_control.exists() or args.unbound_control.is_symlink():
        fail("host-home control is visible inside contained home")

    qualified = {
        "schema": PROBE_SCHEMA,
        "version": 1,
        "status": "container-probe-passed-awaiting-host-rehash",
        "governance_commit": GOVERNANCE_COMMIT,
        "compiler_executed": False,
        "materialization_executed": False,
        "simulator_or_runtime_executed": False,
        "timing_or_outcome_accessed": False,
        "physical_wse3_executed": False,
    }
    qualified_payload = canonical(qualified)
    write_new(args.qualified_output, qualified_payload)

    record = {
        "schema": MOUNT_SCHEMA,
        "version": 1,
        "status": "container-isolation-and-readonly-binds-passed",
        "governance_commit": GOVERNANCE_COMMIT,
        "container_home_isolated": True,
        "host_home_exposed": False,
        "unbound_control_inside_visible": False,
        "contained_home_mount": home,
        "bind_mounts": mount_records,
        "repository_root_pwd_bind": {
            "mode": "rw",
            "mountinfo_exact_target": True,
            "mountinfo": repo_mount,
        },
        "readonly_bind_write_denials": denials,
        "qualified_output": {
            "bytes": len(qualified_payload),
            "sha256": sha256(qualified_payload),
        },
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
    payload = canonical(record)
    write_new(args.output_record, payload)
    result = {
        "status": "run003-container-probe-passed",
        "mount_record_bytes": len(payload),
        "mount_record_sha256": sha256(payload),
        "qualified_output_bytes": len(qualified_payload),
        "qualified_output_sha256": sha256(qualified_payload),
    }
    print("RESULT_JSON=" + canonical(result).decode("ascii").rstrip("\n"))


if __name__ == "__main__":
    main()
