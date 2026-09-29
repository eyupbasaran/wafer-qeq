#!/usr/bin/env python3
"""Build and self-audit the frozen attempt-006 ten-member USTAR."""

from __future__ import annotations

import hashlib
import io
import os
import stat
import tarfile
from dataclasses import dataclass
from pathlib import Path, PurePosixPath


OUTPUT = Path("wafer-qeq-m4-q4-package-77131ff6-attempt-006-v2.tar")


@dataclass(frozen=True)
class Member:
    source: Path
    archive_name: str
    size: int
    sha256: str


MEMBERS = (
    Member(
        Path("m4-run002-q4-qualify-77131ff6-attempt-006.sh"),
        "m4-run002-q4-qualify-77131ff6-attempt-006.sh",
        111_469,
        "d8b8899617add2c8d2e46338c64c4a615000165cdd65e02af05d07e9caf9bcaf",
    ),
    Member(
        Path("m4-run002-q4-build-77131ff6-v7.py"),
        "m4-run002-q4-build-77131ff6-v7.py",
        98_146,
        "94ed7903d661c8d7f0d9b5f8af2ebf6386bedb4d2154923a9199fe52d6940dd2",
    ),
    Member(
        Path(
            "wafer-qeq-m4/provenance/m4/"
            "m4_run002_q4_attempt002_mount_probe_failure_closure_v1.json"
        ),
        "m4_run002_q4_attempt002_mount_probe_failure_closure_v1.json",
        26_816,
        "133b79012db7a67cc9118337514c05444961d5c63a802bc6c1077d0502e7df48",
    ),
    Member(
        Path(
            "wafer-qeq-m4/tools/"
            "verify_m4_run002_q4_attempt002_mount_probe_failure_closure_v2.py"
        ),
        "verify_m4_run002_q4_attempt002_mount_probe_failure_closure_v2.py",
        6_400,
        "086d88fb328075555ad6a1d5d74eae32b52eac00ab41838e6ec574e4c172862e",
    ),
    Member(
        Path(
            "wafer-qeq-m4/provenance/m4/"
            "m4_run002_q4_attempt003_attempt002_replay_failure_closure_v1.json"
        ),
        "m4_run002_q4_attempt003_attempt002_replay_failure_closure_v1.json",
        17_802,
        "68a662e76457df255cc0ebf2f5f761c27dbf304711c2cb37f62a0f09b97384c1",
    ),
    Member(
        Path(
            "wafer-qeq-m4/tools/"
            "verify_m4_run002_q4_attempt003_attempt002_replay_failure_closure.py"
        ),
        "verify_m4_run002_q4_attempt003_attempt002_replay_failure_closure.py",
        16_408,
        "095b3accb0349af21a92e7c1886809eee9ce433cf777656499727e37246c0cc0",
    ),
    Member(
        Path(
            "wafer-qeq-m4/provenance/m4/"
            "m4_run002_q4_attempt004_contained_home_mount_failure_closure_v1.json"
        ),
        "m4_run002_q4_attempt004_contained_home_mount_failure_closure_v1.json",
        18_933,
        "53f01c0565a31714b21fa8fae3fd415a4940901dd62b46fe85f0e5d7e1e00e6b",
    ),
    Member(
        Path(
            "wafer-qeq-m4/tools/"
            "verify_m4_run002_q4_attempt004_contained_home_mount_failure_closure.py"
        ),
        "verify_m4_run002_q4_attempt004_contained_home_mount_failure_closure.py",
        21_189,
        "8ebd64521cf12f3a93af8d06e1a691b1ad81453013109d17d83ab01bab0f92c9",
    ),
    Member(
        Path(
            "wafer-qeq-m4/provenance/m4/"
            "m4_run002_q4_attempt005_run001_replay_failure_closure_v1.json"
        ),
        "m4_run002_q4_attempt005_run001_replay_failure_closure_v1.json",
        29_339,
        "e3e0e1c3fb46c293423f1dac8377cefa0958c5b1adf49b2e403c69f42126c46a",
    ),
    Member(
        Path(
            "wafer-qeq-m4/tools/"
            "verify_m4_run002_q4_attempt005_run001_replay_failure_closure.py"
        ),
        "verify_m4_run002_q4_attempt005_run001_replay_failure_closure.py",
        32_906,
        "04fab6f5cc03d04d902def995adaa6d5341b8f3b38e4b6ad049cd9f2f13539b3",
    ),
)


def fail(message: str) -> None:
    raise SystemExit(f"ATTEMPT006_PACKAGE_ERROR: {message}")


def authenticate(member: Member) -> bytes:
    try:
        metadata = member.source.lstat()
    except OSError as exc:
        fail(f"could not stat {member.source}: {exc}")
    if stat.S_ISLNK(metadata.st_mode) or not stat.S_ISREG(metadata.st_mode):
        fail(f"source is not a regular non-symlink file: {member.source}")
    try:
        payload = member.source.read_bytes()
    except OSError as exc:
        fail(f"could not read {member.source}: {exc}")
    if len(payload) != member.size:
        fail(f"source size differs: {member.archive_name}")
    if hashlib.sha256(payload).hexdigest() != member.sha256:
        fail(f"source SHA-256 differs: {member.archive_name}")
    return payload


def audit_archive(payloads: list[tuple[Member, bytes]]) -> bytes:
    try:
        output = OUTPUT.read_bytes()
    except OSError as exc:
        fail(f"could not reopen output: {exc}")
    if len(output) != 389_120:
        fail(f"USTAR byte length differs: {len(output)}")
    try:
        with tarfile.open(fileobj=io.BytesIO(output), mode="r:") as archive:
            observed = archive.getmembers()
            if len(observed) != len(payloads):
                fail("reopened USTAR member count differs")
            for header, (expected, expected_payload) in zip(
                observed, payloads, strict=True
            ):
                pure_name = PurePosixPath(header.name)
                if (
                    header.name != expected.archive_name
                    or pure_name.name != header.name
                    or pure_name.is_absolute()
                    or ".." in pure_name.parts
                ):
                    fail(f"reopened USTAR member name differs: {header.name}")
                if (
                    not header.isreg()
                    or header.type != tarfile.REGTYPE
                    or header.mode != 0o400
                    or header.uid != 0
                    or header.gid != 0
                    or header.uname != ""
                    or header.gname != ""
                    or header.mtime != 0
                    or header.size != expected.size
                    or header.pax_headers
                    or header.linkname
                ):
                    fail(f"reopened USTAR header differs: {header.name}")
                extracted = archive.extractfile(header)
                if extracted is None:
                    fail(f"could not extract reopened USTAR member: {header.name}")
                observed_payload = extracted.read()
                if observed_payload != expected_payload:
                    fail(f"reopened USTAR payload differs: {header.name}")
                if hashlib.sha256(observed_payload).hexdigest() != expected.sha256:
                    fail(f"reopened USTAR SHA-256 differs: {header.name}")
    except (OSError, tarfile.TarError) as exc:
        fail(f"could not audit reopened USTAR: {exc}")
    return output


def main() -> None:
    archive_names = [member.archive_name for member in MEMBERS]
    if len(archive_names) != 10 or len(set(archive_names)) != 10:
        fail("package inventory is not exactly ten unique members")
    payloads = [(member, authenticate(member)) for member in MEMBERS]

    flags = os.O_WRONLY | os.O_CREAT | os.O_EXCL
    if hasattr(os, "O_BINARY"):
        flags |= os.O_BINARY
    try:
        descriptor = os.open(OUTPUT, flags, 0o400)
    except OSError as exc:
        fail(f"could not create no-clobber output {OUTPUT}: {exc}")

    with os.fdopen(descriptor, "wb", closefd=True) as output:
        with tarfile.open(fileobj=output, mode="w:", format=tarfile.USTAR_FORMAT) as archive:
            for member, payload in payloads:
                header = tarfile.TarInfo(member.archive_name)
                header.size = member.size
                header.mode = 0o400
                header.uid = 0
                header.gid = 0
                header.uname = ""
                header.gname = ""
                header.mtime = 0
                header.type = tarfile.REGTYPE
                archive.addfile(header, io.BytesIO(payload))

    output_payload = audit_archive(payloads)
    print(
        "ATTEMPT006_PACKAGE_CREATED "
        f"path={OUTPUT} members=10 bytes={len(output_payload)} "
        f"sha256={hashlib.sha256(output_payload).hexdigest()}"
    )


if __name__ == "__main__":
    main()
