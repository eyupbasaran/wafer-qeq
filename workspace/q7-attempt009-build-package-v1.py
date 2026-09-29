#!/usr/bin/env python3
"""Build and self-audit the frozen Q7 attempt-009 fourteen-member USTAR."""

from __future__ import annotations

import hashlib
import io
import os
import stat
import tarfile
from dataclasses import dataclass
from pathlib import Path, PurePosixPath

OUTPUT = Path("wafer-qeq-m4-q7-package-4082134d8c6b-attempt-009.tar")
QUALIFIER_BYTES = 189_409
QUALIFIER_SHA256 = "60cc36f3308b32d900ced0cae85932c032134c02e44f4584b7d619b320c5c801"


@dataclass(frozen=True)
class Member:
    source: Path
    archive_name: str
    size: int
    sha256: str


@dataclass(frozen=True)
class SourceSnapshot:
    device: int
    inode: int
    mode: int
    nlink: int
    size: int
    mtime_ns: int
    ctime_ns: int


MEMBERS = (
    Member(
        Path("m4-run002-q7-qualify-4082134d8c6b-attempt-009-v2.sh"),
        "m4-run002-q7-qualify-4082134d8c6b-attempt-009-v2.sh",
        QUALIFIER_BYTES,
        QUALIFIER_SHA256,
    ),
    Member(
        Path("m4-run002-q7-build-4082134d8c6b-v2.py"),
        "m4-run002-q7-build-4082134d8c6b-v2.py",
        113_869,
        "22d6e041d89bfc14734f38f8f4490966fede23e801716486c0acf3b83a52643b",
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
    Member(
        Path(
            "wafer-qeq-m4/provenance/m4/"
            "m4_run002_q4_attempt006_container_machine_id_failure_closure_v1.json"
        ),
        "m4_run002_q4_attempt006_container_machine_id_failure_closure_v1.json",
        14_582,
        "38c94bed7c5fe08464426f890221ba4a1192f060e5d7e4bc0de64a2515148ea8",
    ),
    Member(
        Path(
            "wafer-qeq-m4/tools/"
            "verify_m4_run002_q4_attempt006_container_machine_id_failure_closure.py"
        ),
        "verify_m4_run002_q4_attempt006_container_machine_id_failure_closure.py",
        26_620,
        "416cda26dd181ce772a11269ea6d8a5fee0e083766e6f25875acf9b8bbd9bd10",
    ),
    Member(
        Path(
            "m4_run002_q7_attempt008_prior_attempt007_"
            "scratch_inventory_failure_closure_v1.json"
        ),
        "m4_run002_q7_attempt008_prior_attempt007_scratch_inventory_"
        "failure_closure_v1.json",
        14_847,
        "0db64175b108c8c59929c58ed08a59424ca5d2e1c97e46ade000d62fc0a578ee",
    ),
    Member(
        Path(
            "verify_m4_run002_q7_attempt008_prior_attempt007_"
            "scratch_inventory_failure_closure.py"
        ),
        "verify_m4_run002_q7_attempt008_prior_attempt007_scratch_inventory_"
        "failure_closure.py",
        22_464,
        "ffe75fb48237c87a429863a10462dd836c8cf7ae77913401c8134ea1c865ac06",
    ),
)


def fail(message: str) -> None:
    raise SystemExit(f"ATTEMPT009_PACKAGE_ERROR: {message}")


def source_snapshot(metadata: os.stat_result) -> SourceSnapshot:
    return SourceSnapshot(
        device=metadata.st_dev,
        inode=metadata.st_ino,
        mode=metadata.st_mode,
        nlink=metadata.st_nlink,
        size=metadata.st_size,
        mtime_ns=metadata.st_mtime_ns,
        ctime_ns=metadata.st_ctime_ns,
    )


def authenticate(member: Member) -> tuple[bytes, SourceSnapshot]:
    try:
        before_metadata = member.source.lstat()
    except OSError as exc:
        fail(f"could not stat {member.source}: {exc}")
    if stat.S_ISLNK(before_metadata.st_mode) or not stat.S_ISREG(
        before_metadata.st_mode
    ):
        fail(f"source is not a regular non-symlink file: {member.source}")
    if before_metadata.st_nlink != 1:
        fail(f"source link count differs from one: {member.source}")
    before = source_snapshot(before_metadata)
    try:
        payload = member.source.read_bytes()
        after = source_snapshot(member.source.lstat())
    except OSError as exc:
        fail(f"could not read {member.source}: {exc}")
    if before != after:
        fail(f"source changed while it was read: {member.source}")
    if len(payload) != member.size:
        fail(f"source size differs: {member.archive_name}")
    if hashlib.sha256(payload).hexdigest() != member.sha256:
        fail(f"source SHA-256 differs: {member.archive_name}")
    return payload, before


def ensure_sources_unchanged(
    payloads: list[tuple[Member, bytes, SourceSnapshot]],
) -> None:
    for member, payload, expected_snapshot in payloads:
        try:
            observed_snapshot = source_snapshot(member.source.lstat())
            observed_payload = member.source.read_bytes()
            final_snapshot = source_snapshot(member.source.lstat())
        except OSError as exc:
            fail(f"could not reauthenticate {member.source}: {exc}")
        if (
            observed_snapshot != expected_snapshot
            or final_snapshot != expected_snapshot
        ):
            fail(f"source metadata changed after authentication: {member.source}")
        if observed_payload != payload:
            fail(f"source payload changed after authentication: {member.source}")


def expected_ustar_size(payloads: list[tuple[Member, bytes, SourceSnapshot]]) -> int:
    body_bytes = sum(
        512 + ((len(payload) + 511) // 512) * 512 for _, payload, _ in payloads
    )
    with_end_markers = body_bytes + 1024
    return ((with_end_markers + 10239) // 10240) * 10240


def audit_archive(payloads: list[tuple[Member, bytes, SourceSnapshot]]) -> bytes:
    try:
        output_metadata = OUTPUT.lstat()
        output_snapshot = source_snapshot(output_metadata)
        output = OUTPUT.read_bytes()
        output_snapshot_after = source_snapshot(OUTPUT.lstat())
    except OSError as exc:
        fail(f"could not reopen output: {exc}")
    if output_snapshot != output_snapshot_after:
        fail("output changed while it was audited")
    if stat.S_ISLNK(output_metadata.st_mode) or not stat.S_ISREG(
        output_metadata.st_mode
    ):
        fail("output is not a regular non-symlink file")
    if output_metadata.st_nlink != 1:
        fail("output link count differs from one")
    expected_bytes = expected_ustar_size(payloads)
    if len(output) != expected_bytes:
        fail(
            f"USTAR byte length differs: expected {expected_bytes}, observed {len(output)}"
        )
    try:
        with tarfile.open(fileobj=io.BytesIO(output), mode="r:") as archive:
            observed = archive.getmembers()
            if len(observed) != len(payloads):
                fail("reopened USTAR member count differs")
            for header, (expected, expected_payload, _) in zip(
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
    if QUALIFIER_BYTES <= 0 or len(QUALIFIER_SHA256) != 64:
        fail("qualifier identity is not frozen")
    try:
        int(QUALIFIER_SHA256, 16)
    except ValueError:
        fail("qualifier SHA-256 placeholder is not frozen")
    archive_names = [member.archive_name for member in MEMBERS]
    if len(archive_names) != 14 or len(set(archive_names)) != 14:
        fail("package inventory is not exactly fourteen unique members")
    payloads = []
    for member in MEMBERS:
        payload, snapshot = authenticate(member)
        payloads.append((member, payload, snapshot))

    flags = os.O_WRONLY | os.O_CREAT | os.O_EXCL
    if hasattr(os, "O_BINARY"):
        flags |= os.O_BINARY
    try:
        descriptor = os.open(OUTPUT, flags, 0o400)
    except OSError as exc:
        fail(f"could not create no-clobber output {OUTPUT}: {exc}")

    with (
        os.fdopen(descriptor, "wb", closefd=True) as output,
        tarfile.open(fileobj=output, mode="w:", format=tarfile.USTAR_FORMAT) as archive,
    ):
        for member, payload, _ in payloads:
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
    ensure_sources_unchanged(payloads)
    print(
        "ATTEMPT009_PACKAGE_CREATED "
        f"path={OUTPUT} members=14 bytes={len(output_payload)} "
        f"sha256={hashlib.sha256(output_payload).hexdigest()}"
    )


if __name__ == "__main__":
    main()
