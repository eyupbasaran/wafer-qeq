#!/usr/bin/env python3
"""Build and self-audit the frozen Q7 attempt-011 seventeen-member GNU tar."""

from __future__ import annotations

import hashlib
import io
import os
import stat
import tarfile
from dataclasses import dataclass
from pathlib import Path, PurePosixPath

OUTPUT = Path("wafer-qeq-m4-q7-package-63b7b66052e0-attempt-011.tar")
QUALIFIER_BYTES = 201_692
QUALIFIER_SHA256 = "0551274290598d3e3a72427007b78447805475abd1e62765ae6db73129296d04"
EXPECTED_ARCHIVE_BYTES = 4_321_280
EXPECTED_ARCHIVE_SHA256 = (
    "435e71b406c13284a8dbc436b1fb3aba52edb41c99f28da07c2e4d01e88847d7"
)
EXPECTED_GNU_LONG_NAMES = (
    (
        "m4_run002_q7_attempt009_prior_attempt007_post_builder_record_"
        "canonicalization_failure_closure_v1.json"
    ),
    (
        "verify_m4_run002_q7_attempt009_prior_attempt007_post_builder_record_"
        "canonicalization_failure_closure.py"
    ),
)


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
        Path("m4-run002-q7-qualify-63b7b66052e0-attempt-011-v4.sh"),
        "m4-run002-q7-qualify-63b7b66052e0-attempt-011-v4.sh",
        QUALIFIER_BYTES,
        QUALIFIER_SHA256,
    ),
    Member(
        Path("m4-run002-q7-build-63b7b66052e0-v4.py"),
        "m4-run002-q7-build-63b7b66052e0-v4.py",
        115_215,
        "9e729faad056d32d4a70a6eb83c1a842ce7a93f0e15af43e7ede44adf482c082",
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
    Member(
        Path(
            "m4_run002_q7_attempt009_prior_attempt007_post_builder_record_"
            "canonicalization_failure_closure_v1.json"
        ),
        "m4_run002_q7_attempt009_prior_attempt007_post_builder_record_"
        "canonicalization_failure_closure_v1.json",
        14_874,
        "2724b03783661267ccf90df556cc88a2457c8fa3cc44df8db968f80996f04975",
    ),
    Member(
        Path(
            "verify_m4_run002_q7_attempt009_prior_attempt007_post_builder_record_"
            "canonicalization_failure_closure.py"
        ),
        "verify_m4_run002_q7_attempt009_prior_attempt007_post_builder_record_"
        "canonicalization_failure_closure.py",
        29_497,
        "6b3e8568bf16e8515248d6dd1e393a8bfe5b440db58bc7e4d4ce334c1272db87",
    ),
    Member(
        Path("wafer-qeq-m4-g13-63b7b66052e0.bundle"),
        "wafer-qeq-m4-g13-63b7b66052e0.bundle",
        3_689_768,
        "edb36957e599b9b10ddd30ae0c46175f04b9cfc12cb042e59316a967490cd440",
    ),
)


def fail(message: str) -> None:
    raise SystemExit(f"ATTEMPT011_PACKAGE_ERROR: {message}")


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


def padded_tar_size(size: int) -> int:
    return ((size + 511) // 512) * 512


def expected_gnu_tar_size(
    payloads: list[tuple[Member, bytes, SourceSnapshot]],
) -> int:
    body_bytes = 0
    for member, payload, _ in payloads:
        name_bytes = member.archive_name.encode("ascii", errors="strict")
        if len(name_bytes) > 100:
            long_name_payload_size = len(name_bytes) + 1
            body_bytes += 512 + padded_tar_size(long_name_payload_size)
        body_bytes += 512 + padded_tar_size(len(payload))
    with_end_markers = body_bytes + 1024
    return ((with_end_markers + 10239) // 10240) * 10240


def deterministic_gnu_header(member: Member) -> bytes:
    header = tarfile.TarInfo(member.archive_name)
    header.size = member.size
    header.mode = 0o400
    header.uid = 0
    header.gid = 0
    header.uname = ""
    header.gname = ""
    header.mtime = 0
    header.type = tarfile.REGTYPE
    return header.tobuf(
        format=tarfile.GNU_FORMAT,
        encoding="ascii",
        errors="strict",
    )


def valid_tar_checksum(header: bytes) -> bool:
    if len(header) != 512:
        return False
    encoded = header[148:156].rstrip(b"\0 ").lstrip(b" ")
    if not encoded or any(value not in b"01234567" for value in encoded):
        return False
    stored = int(encoded, 8)
    calculated = sum(header[:148]) + (8 * ord(" ")) + sum(header[156:])
    return stored == calculated


def audit_raw_gnu_archive(
    output: bytes,
    payloads: list[tuple[Member, bytes, SourceSnapshot]],
) -> None:
    offset = 0
    observed_long_names = []
    physical_header_count = 0
    for member, payload, _ in payloads:
        name_bytes = member.archive_name.encode("ascii", errors="strict")
        expected_header = deterministic_gnu_header(member)
        observed_header = output[offset : offset + len(expected_header)]
        if observed_header != expected_header:
            fail(f"raw GNU header bytes differ: {member.archive_name}")
        if len(name_bytes) > 100:
            if len(observed_header) != 1536:
                fail(f"GNU LongLink header span differs: {member.archive_name}")
            long_header = observed_header[:512]
            long_payload = observed_header[512:1024]
            if (
                long_header[:100].split(b"\0", 1)[0] != b"././@LongLink"
                or long_header[156:157] != tarfile.GNUTYPE_LONGNAME
                or long_header[257:265] != b"ustar  \0"
                or not valid_tar_checksum(long_header)
                or long_payload[: len(name_bytes) + 1] != name_bytes + b"\0"
                or any(long_payload[len(name_bytes) + 1 :])
            ):
                fail(f"GNU LongLink metadata differs: {member.archive_name}")
            observed_long_names.append(member.archive_name)
            physical_header_count += 1
        elif len(observed_header) != 512:
            fail(f"unexpected GNU extension header: {member.archive_name}")
        regular_header = observed_header[-512:]
        if (
            regular_header[:100].split(b"\0", 1)[0] != name_bytes[:100]
            or regular_header[156:157] != tarfile.REGTYPE
            or regular_header[257:265] != b"ustar  \0"
            or not valid_tar_checksum(regular_header)
        ):
            fail(f"deterministic GNU regular header differs: {member.archive_name}")
        physical_header_count += 1
        offset += len(expected_header)
        payload_span = padded_tar_size(len(payload))
        observed_payload = output[offset : offset + len(payload)]
        observed_padding = output[offset + len(payload) : offset + payload_span]
        if observed_payload != payload or any(observed_padding):
            fail(f"raw GNU payload or zero padding differs: {member.archive_name}")
        offset += payload_span
    if tuple(observed_long_names) != EXPECTED_GNU_LONG_NAMES:
        fail("raw GNU LongLink record set or order differs")
    if physical_header_count != 19:
        fail("raw GNU physical header count differs from nineteen")
    expected_bytes = expected_gnu_tar_size(payloads)
    if len(output) != expected_bytes:
        fail(
            "GNU tar byte length differs: "
            f"expected {expected_bytes}, observed {len(output)}"
        )
    terminator_and_record_padding = output[offset:]
    if len(terminator_and_record_padding) < 1024 or any(terminator_and_record_padding):
        fail("GNU tar end markers or record padding differ")


def verify_expected_archive_identity(payload: bytes, stage: str) -> None:
    if (
        len(payload) != EXPECTED_ARCHIVE_BYTES
        or hashlib.sha256(payload).hexdigest() != EXPECTED_ARCHIVE_SHA256
    ):
        fail(f"{stage} GNU archive identity differs from the frozen contract")


def render_gnu_archive(
    payloads: list[tuple[Member, bytes, SourceSnapshot]],
) -> bytes:
    output = io.BytesIO()
    with tarfile.open(
        fileobj=output,
        mode="w:",
        format=tarfile.GNU_FORMAT,
    ) as archive:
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
    return output.getvalue()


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
    verify_expected_archive_identity(output, "published")
    audit_raw_gnu_archive(output, payloads)
    try:
        with tarfile.open(fileobj=io.BytesIO(output), mode="r:") as archive:
            observed = archive.getmembers()
            if len(observed) != len(payloads):
                fail("reopened GNU tar logical member count differs")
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
                    fail(f"reopened GNU tar member name differs: {header.name}")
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
                    fail(f"reopened GNU tar header differs: {header.name}")
                extracted = archive.extractfile(header)
                if extracted is None:
                    fail(f"could not extract reopened GNU tar member: {header.name}")
                observed_payload = extracted.read()
                if observed_payload != expected_payload:
                    fail(f"reopened GNU tar payload differs: {header.name}")
                if hashlib.sha256(observed_payload).hexdigest() != expected.sha256:
                    fail(f"reopened GNU tar SHA-256 differs: {header.name}")
    except (OSError, tarfile.TarError) as exc:
        fail(f"could not audit reopened GNU tar: {exc}")
    return output


def main() -> None:
    if QUALIFIER_BYTES <= 0 or len(QUALIFIER_SHA256) != 64:
        fail("qualifier identity is not frozen")
    try:
        int(QUALIFIER_SHA256, 16)
    except ValueError:
        fail("qualifier SHA-256 placeholder is not frozen")
    archive_names = [member.archive_name for member in MEMBERS]
    if len(archive_names) != 17 or len(set(archive_names)) != 16:
        fail("package inventory is not exactly seventeen unique members")
    for archive_name in archive_names:
        try:
            encoded_name = archive_name.encode("ascii", errors="strict")
        except UnicodeEncodeError:
            fail("package member name is not strict ASCII")
        pure_name = PurePosixPath(archive_name)
        if (
            not 1 <= len(encoded_name) <= 255
            or pure_name.name != archive_name
            or pure_name.is_absolute()
            or ".." in pure_name.parts
        ):
            fail("package member name is not a flat 1..255-byte GNU tar name")
    long_names = tuple(
        name for name in archive_names if len(name.encode("ascii")) > 100
    )
    if long_names != EXPECTED_GNU_LONG_NAMES:
        fail("GNU LongLink member-name set or order differs")
    payloads = []
    for member in MEMBERS:
        payload, snapshot = authenticate(member)
        payloads.append((member, payload, snapshot))

    rendered_archive = render_gnu_archive(payloads)
    verify_expected_archive_identity(rendered_archive, "prepublication")
    audit_raw_gnu_archive(rendered_archive, payloads)
    ensure_sources_unchanged(payloads)

    flags = os.O_WRONLY | os.O_CREAT | os.O_EXCL
    if hasattr(os, "O_BINARY"):
        flags |= os.O_BINARY
    try:
        descriptor = os.open(OUTPUT, flags, 0o400)
    except OSError as exc:
        fail(f"could not create no-clobber output {OUTPUT}: {exc}")

    with os.fdopen(descriptor, "wb", closefd=True) as output:
        written = output.write(rendered_archive)
        if written != len(rendered_archive):
            fail("published GNU archive write was incomplete")
        output.flush()
        os.fsync(output.fileno())

    output_payload = audit_archive(payloads)
    ensure_sources_unchanged(payloads)
    print(
        "ATTEMPT011_PACKAGE_CREATED "
        f"path={OUTPUT} members=17 bytes={len(output_payload)} "
        f"sha256={hashlib.sha256(output_payload).hexdigest()}"
    )


if __name__ == "__main__":
    main()
