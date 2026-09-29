#!/usr/bin/env python3
"""One-shot compiler-free Q7 mount probe and qualification record builder.

This program is intentionally stdlib-only.  It never invokes a subprocess,
opens a network connection, deletes an object, retries an operation, compiles
CSL, constructs a Cerebras runtime, or launches the Fabric Simulator.
"""

from __future__ import annotations

import argparse
import errno
import hashlib
import json
import os
import re
import stat
import sys
import types
import xml.etree.ElementTree as ET
from collections.abc import Iterable, Mapping, Sequence
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path
from typing import Any, NoReturn

GOVERNANCE_COMMIT = "dcddfd803a2a4a79b2e5f34eba4057dc243fb36f"
GOVERNANCE_TREE = "3880bea4697b3eee88aec33a632a01f5bc4544aa"
GOVERNANCE_PARENT_COMMIT = "63b7b66052e047fbe867e852560dc030b9d99f19"
GOVERNANCE_BUNDLE_NAME = "wafer-qeq-m4-g14-dcddfd803a2a.bundle"
GOVERNANCE_BUNDLE_BYTES = 3698059
GOVERNANCE_BUNDLE_SHA256 = (
    "8fdda32a892dfd06c0f888cc1b852b6cd8506949d509f073d31c2623c21aabf3"
)
G13_COMMIT = GOVERNANCE_PARENT_COMMIT
G12_COMMIT = "4082134d8c6b6a0137ae0dfb898d2bf026eb7d5e"
G11_COMMIT = "46a24df40d176eef849b004d0426399073ddb784"
PRIOR_ACTIVATION_COMMIT = "128bb33412f4cc786632f992ce5e0edcda8d742d"
PRIOR_QUALIFICATION_COMMIT = "94c00328a26a76a4ec13343b7e7492a39ca18208"
G10_COMMIT = "9c9208687b6f377d855f7837e2ad085b07461769"
G9_COMMIT = "dc5edbaebec3151d7119dafee37e8c8fcf335d0f"
G8_COMMIT = "77131ff68d2aa59c7b2532a6c7e20fc645f5867e"
G7_COMMIT = "75a03b23d26fa5cbd401eac94be3d6c846bbe579"
G6_COMMIT = "72a56bd5a3769204818ae01c756d0da516e59c04"
G5_COMMIT = "98b8805bd69ecd588287b9cb98d563383a1f245a"
G4R_COMMIT = "3d3a78f4c6442e4e9c3479360d0d942b81941041"
G4_COMMIT = "508d5e5b5cc7264e90717f93d4123779162a56e9"
G3_COMMIT = "33deff448d313e99e7e443aa8ea8cdb60d823c2a"
GATE_RELATIVE = Path("experiments/006_cho105_sparse_wse/m4_run002_activation_gate.py")
OUTPUT_RELATIVE = Path(
    "provenance/qualifications/m4_sparse_multicast_run002_preactivation_v7.json"
)
GATE_BYTES = 128557
GATE_SHA256 = "553d4df909422c6b9099f0ab3121e8e39a09ee3095a2171ac69966a900dcc3e8"
WRAPPER_BYTES = 121648
WRAPPER_SHA256 = "768f7e2656fca80abcbe29c60c6f921b0a51f9ee598466ce07691b7566673283"
FOCUSED_TEST_COUNT = 583
BUILDER_NAME = "m4-run002-q7-build-dcddfd803a2a-v7.py"
REPOSITORY_ROOT_PATH = Path("/home/ubuntu/wafer-qeq-m4-g14-dcddfd803a2a-q7-attempt-011")
EVIDENCE_RELATIVE = Path("results/m4-run002-q7-preactivation-dcddfd803a2a-attempt-011")
UNBOUND_CONTROL_PATH = Path(
    "/home/ubuntu/waferqeq-q7-unbound-control-dcddfd803a2a-attempt-011.txt"
)
QUALIFICATION_NAMESPACE = {"attempt": 11, "series": "q7"}
HOME_CONTROL_HOST_RECORD_NAME = "home-containment-host.json"
EMPTY_SHA256 = hashlib.sha256(b"").hexdigest()
READ_CHUNK = 1024 * 1024
LAUNCHER_PREFIX = (
    b"\x1b[34m[INFO]\x1b[0m === Calling container-hosted python ===\n"
    b"\x1b[34m[INFO]\x1b[0m Using SIF: /home/ubuntu/software/cerebras/sdk/cs_sdk/"
    b"sdk-cbcore-2.10.0-sdk-202604101435-4586d3f0d8.sif\n"
)
LAUNCHER_PREFIX_SHA256 = (
    "e0700e9cd69b2f3069cec7ca0f686233777c03cc5ce8ecbdf9c66c346b3a248e"
)
EXPECTED_Q4_ATTEMPT002_FAILURE_VERIFICATION = {
    "bytes": 26816,
    "failure_class": "controlled-errno-contract-mismatch",
    "governance_commit": G4R_COMMIT,
    "mount_probe_exit_status": 1,
    "physical_wse3_executed": False,
    "run002_claim_created": False,
    "schema": ("waferqeq.m4-run002-q4-attempt002-failure-closure-verification-v1"),
    "sha256": ("133b79012db7a67cc9118337514c05444961d5c63a802bc6c1077d0502e7df48"),
    "simulator_or_runtime_executed": False,
    "status": "verified-consumed-terminal-compiler-free-mount-probe-failure",
    "version": 1,
}
EXPECTED_Q4_ATTEMPT003_FAILURE_VERIFICATION = {
    "attempt002_closure_loaded": False,
    "bytes": 17802,
    "failure_class": "container-python-environment-custody-mismatch",
    "failure_stage": "q4-attempt002-failure-replay",
    "governance_commit": G5_COMMIT,
    "physical_wse3_executed": False,
    "run002_claim_created": False,
    "schema": ("waferqeq.m4-run002-q4-attempt003-failure-closure-verification.v1"),
    "sha256": "68a662e76457df255cc0ebf2f5f761c27dbf304711c2cb37f62a0f09b97384c1",
    "simulator_or_runtime_executed": False,
    "status": (
        "verified-consumed-terminal-compiler-free-attempt002-replay-isolation-failure"
    ),
    "version": 1,
}


class Q4Error(RuntimeError):
    """A fail-closed Q4 precondition was not satisfied."""


@dataclass(frozen=True)
class Snapshot:
    path: Path
    data: bytes
    sha256: str
    size: int
    mode: int
    nlink: int
    device: int
    inode: int
    mtime_ns: int
    ctime_ns: int


def fail(message: str) -> NoReturn:
    raise Q4Error(message)


def validate_governance_constants() -> None:
    lineage = (
        GOVERNANCE_COMMIT,
        G13_COMMIT,
        G12_COMMIT,
        G11_COMMIT,
        PRIOR_ACTIVATION_COMMIT,
        PRIOR_QUALIFICATION_COMMIT,
        G10_COMMIT,
        G9_COMMIT,
        G8_COMMIT,
        G7_COMMIT,
        G6_COMMIT,
        G5_COMMIT,
        G4R_COMMIT,
        G4_COMMIT,
        G3_COMMIT,
    )
    for label, value in (
        ("commit", GOVERNANCE_COMMIT),
        ("tree", GOVERNANCE_TREE),
        ("parent commit", GOVERNANCE_PARENT_COMMIT),
        *((f"lineage commit {index}", commit) for index, commit in enumerate(lineage)),
    ):
        if re.fullmatch(r"[0-9a-f]{40}", value) is None:
            fail(f"G14 governance {label} is malformed")
    if GOVERNANCE_PARENT_COMMIT != G13_COMMIT or len(set(lineage)) != len(lineage):
        fail("G14 governance lineage is inconsistent")
    if GOVERNANCE_BUNDLE_NAME != (f"wafer-qeq-m4-g14-{GOVERNANCE_COMMIT[:12]}.bundle"):
        fail("G14 governance bundle name differs from the commit prefix")
    if (
        GOVERNANCE_BUNDLE_BYTES <= 0
        or re.fullmatch(r"[0-9a-f]{64}", GOVERNANCE_BUNDLE_SHA256) is None
    ):
        fail("G14 governance bundle identity is malformed")
    if GOVERNANCE_COMMIT[:12] not in BUILDER_NAME:
        fail("G14 builder name differs from the commit prefix")
    if GOVERNANCE_COMMIT[:12] not in os.fspath(REPOSITORY_ROOT_PATH):
        fail("attempt-011 repository namespace differs from the G14 commit prefix")
    if QUALIFICATION_NAMESPACE != {"attempt": 11, "series": "q7"}:
        fail("Q7 qualification namespace constant differs")


def require_isolated_python() -> None:
    if (
        sys.flags.isolated != 1
        or sys.flags.ignore_environment != 1
        or sys.flags.no_user_site != 1
        or sys.flags.dont_write_bytecode != 1
        or sys.dont_write_bytecode is not True
    ):
        fail("this program requires the exact Python -I -B contract")


def metadata_key(value: os.stat_result) -> tuple[int, ...]:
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


def real_directory(path: Path, label: str) -> Path:
    absolute = path.expanduser().absolute()
    try:
        meta = os.lstat(absolute)
    except OSError as exc:
        fail(f"{label} is unavailable: {absolute}: {exc}")
    if stat.S_ISLNK(meta.st_mode) or not stat.S_ISDIR(meta.st_mode):
        fail(f"{label} must be a real directory: {absolute}")
    resolved = absolute.resolve(strict=True)
    if resolved != absolute:
        fail(f"{label} must already be canonical: {absolute} != {resolved}")
    return resolved


def frozen_repository_root(path: Path) -> Path:
    root = real_directory(path, "repository root")
    if root != REPOSITORY_ROOT_PATH:
        fail("repository root differs from the frozen attempt-011 namespace")
    return root


def assert_real_parents(path: Path, stop: Path, label: str) -> None:
    current = path.parent
    while True:
        try:
            meta = os.lstat(current)
        except OSError as exc:
            fail(f"{label} parent is unavailable: {current}: {exc}")
        if stat.S_ISLNK(meta.st_mode) or not stat.S_ISDIR(meta.st_mode):
            fail(f"{label} parent must be a real directory: {current}")
        if current == stop:
            return
        if stop not in current.parents:
            fail(f"{label} escapes its root: {path}")
        current = current.parent


def open_readonly_nofollow(path: Path) -> int:
    flags = os.O_RDONLY | getattr(os, "O_CLOEXEC", 0)
    flags |= getattr(os, "O_BINARY", 0)
    flags |= getattr(os, "O_NOFOLLOW", 0)
    return os.open(path, flags)


def snapshot(path: Path, *, allow_empty: bool = False) -> Snapshot:
    before_lstat = os.lstat(path)
    if stat.S_ISLNK(before_lstat.st_mode) or not stat.S_ISREG(before_lstat.st_mode):
        fail(f"input is not a regular non-symlink file: {path}")
    descriptor = open_readonly_nofollow(path)
    try:
        before = os.fstat(descriptor)
        if metadata_key(before_lstat) != metadata_key(before):
            fail(f"input changed while opening: {path}")
        chunks: list[bytes] = []
        while True:
            block = os.read(descriptor, READ_CHUNK)
            if not block:
                break
            chunks.append(block)
        after = os.fstat(descriptor)
    finally:
        os.close(descriptor)
    after_lstat = os.lstat(path)
    if metadata_key(before) != metadata_key(after):
        fail(f"input changed while reading: {path}")
    if metadata_key(after) != metadata_key(after_lstat):
        fail(f"input path changed after reading: {path}")
    data = b"".join(chunks)
    if len(data) != after.st_size:
        fail(f"short or inconsistent input read: {path}")
    if not allow_empty and not data:
        fail(f"input must not be empty: {path}")
    return Snapshot(
        path=path,
        data=data,
        sha256=hashlib.sha256(data).hexdigest(),
        size=len(data),
        mode=stat.S_IMODE(after.st_mode),
        nlink=after.st_nlink,
        device=after.st_dev,
        inode=after.st_ino,
        mtime_ns=after.st_mtime_ns,
        ctime_ns=after.st_ctime_ns,
    )


def digest_large(path: Path) -> tuple[str, int, int]:
    before_lstat = os.lstat(path)
    if stat.S_ISLNK(before_lstat.st_mode) or not stat.S_ISREG(before_lstat.st_mode):
        fail(f"large input is not a regular non-symlink file: {path}")
    digest = hashlib.sha256()
    size = 0
    descriptor = open_readonly_nofollow(path)
    try:
        before = os.fstat(descriptor)
        if metadata_key(before_lstat) != metadata_key(before):
            fail(f"large input changed while opening: {path}")
        while True:
            block = os.read(descriptor, READ_CHUNK)
            if not block:
                break
            digest.update(block)
            size += len(block)
        after = os.fstat(descriptor)
    finally:
        os.close(descriptor)
    after_lstat = os.lstat(path)
    if metadata_key(before) != metadata_key(after):
        fail(f"large input changed while reading: {path}")
    if metadata_key(after) != metadata_key(after_lstat) or size != after.st_size:
        fail(f"large input path changed or was read inconsistently: {path}")
    return digest.hexdigest(), size, stat.S_IMODE(after.st_mode)


def same_snapshot(left: Snapshot, right: Snapshot) -> bool:
    return (
        left.sha256,
        left.size,
        left.mode,
        left.nlink,
        left.device,
        left.inode,
        left.mtime_ns,
        left.ctime_ns,
    ) == (
        right.sha256,
        right.size,
        right.mode,
        right.nlink,
        right.device,
        right.inode,
        right.mtime_ns,
        right.ctime_ns,
    )


def ensure_unchanged(values: Iterable[Snapshot]) -> None:
    for before in values:
        after = snapshot(before.path, allow_empty=before.size == 0)
        if not same_snapshot(before, after):
            fail(f"input changed after snapshot: {before.path}")


def canonical(value: Mapping[str, Any]) -> bytes:
    try:
        rendered = json.dumps(
            value,
            sort_keys=True,
            separators=(",", ":"),
            ensure_ascii=False,
            allow_nan=False,
        )
    except (TypeError, ValueError) as exc:
        raise Q4Error("value cannot be canonicalized as JSON") from exc
    return rendered.encode("utf-8") + b"\n"


def strict_json_bytes(data: bytes, label: str) -> dict[str, Any]:
    def pairs(items: list[tuple[str, Any]]) -> dict[str, Any]:
        result: dict[str, Any] = {}
        for key, value in items:
            if key in result:
                fail(f"{label} has duplicate key: {key}")
            result[key] = value
        return result

    def reject(value: str) -> None:
        fail(f"{label} contains non-finite number: {value}")

    try:
        value = json.loads(
            data.decode("utf-8", errors="strict"),
            object_pairs_hook=pairs,
            parse_constant=reject,
        )
    except (UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise Q4Error(f"{label} is not strict UTF-8 JSON") from exc
    if type(value) is not dict:
        fail(f"{label} root is not an object")
    return value


def strict_json(snap: Snapshot, label: str) -> dict[str, Any]:
    return strict_json_bytes(snap.data, label)


def write_new(path: Path, data: bytes, label: str) -> Snapshot:
    flags = os.O_WRONLY | os.O_CREAT | os.O_EXCL | getattr(os, "O_CLOEXEC", 0)
    flags |= getattr(os, "O_NOFOLLOW", 0)
    descriptor = os.open(path, flags, 0o600)
    try:
        os.fchmod(descriptor, 0o600)
        offset = 0
        while offset < len(data):
            written = os.write(descriptor, data[offset:])
            if written <= 0:
                fail(f"short {label} write")
            offset += written
        os.fsync(descriptor)
        meta = os.fstat(descriptor)
        if (
            not stat.S_ISREG(meta.st_mode)
            or meta.st_nlink != 1
            or stat.S_IMODE(meta.st_mode) != 0o600
            or meta.st_size != len(data)
        ):
            fail(f"created {label} metadata differs")
    finally:
        os.close(descriptor)
    created = snapshot(path)
    if created.data != data or created.mode != 0o600:
        fail(f"created {label} bytes or mode differ")
    return created


def must_be_absent(path: Path, label: str) -> None:
    try:
        os.lstat(path)
    except FileNotFoundError:
        return
    fail(f"{label} already exists: {path}")


def load_gate(root: Path) -> tuple[types.ModuleType, Snapshot]:
    gate_snap = snapshot(root / GATE_RELATIVE)
    if (gate_snap.size, gate_snap.sha256) != (GATE_BYTES, GATE_SHA256):
        fail("G14 activation-gate identity differs")
    name = "_waferqeq_frozen_g14_gate"
    module = types.ModuleType(name)
    module.__file__ = str(gate_snap.path)
    module.__package__ = ""
    sys.modules[name] = module
    try:
        code = compile(gate_snap.data, str(gate_snap.path), "exec", dont_inherit=True)
        exec(code, module.__dict__, module.__dict__)  # noqa: S102
    except Exception as exc:
        raise Q4Error("cannot load frozen G14 activation gate") from exc
    finally:
        sys.modules.pop(name, None)
    if Path(module.REPOSITORY_ROOT).absolute() != root:
        fail("activation gate resolved a different repository")
    if FOCUSED_TEST_COUNT <= 0:
        fail("G14 focused-test count is not frozen")
    if module.EXPECTED_FOCUSED_TEST_COUNT != FOCUSED_TEST_COUNT:
        fail("activation gate focused-test count differs")
    return module, gate_snap


def qualification_namespace_contract(
    gate: types.ModuleType,
) -> tuple[str, str, bytes]:
    try:
        evidence_relative, control_path, control_payload = (
            gate._validate_qualification_namespace(
                QUALIFICATION_NAMESPACE,
                GOVERNANCE_COMMIT,
            )
        )
    except ValueError as exc:
        raise Q4Error("frozen Q7 qualification namespace differs") from exc
    if evidence_relative != EVIDENCE_RELATIVE.as_posix():
        fail("derived Q7 evidence namespace differs")
    if control_path != UNBOUND_CONTROL_PATH.as_posix():
        fail("derived Q7 control path differs")
    if control_payload != b"waferqeq-q7-unbound-control-dcddfd803a2a\n":
        fail("derived Q7 control payload differs")
    return evidence_relative, control_path, control_payload


def gate_snapshot(gate: types.ModuleType, snap: Snapshot) -> Any:
    return gate._Snapshot(
        path=snap.path, data=snap.data, sha256=snap.sha256, size=snap.size
    )


_MOUNTINFO_ESCAPES = {
    "040": " ",
    "011": "\t",
    "012": "\n",
    "134": "\\",
}


def decode_mountinfo_field(value: str) -> str:
    for match in re.finditer(r"\\([0-9]{3})", value):
        if match.group(1) not in _MOUNTINFO_ESCAPES:
            fail("mountinfo contains an unsupported kernel escape")
    return re.sub(
        r"\\(040|011|012|134)",
        lambda match: _MOUNTINFO_ESCAPES[match.group(1)],
        value,
    )


def parse_mountinfo_line(raw_line: str) -> dict[str, object]:
    if not raw_line or "\n" in raw_line or "\r" in raw_line or "\x00" in raw_line:
        fail("mountinfo raw line contains a forbidden control or is empty")
    fields = raw_line.split(" ")
    if "" in fields or "-" not in fields:
        fail("mountinfo raw line structure differs")
    separator = fields.index("-")
    if separator < 6 or len(fields) != separator + 4:
        fail("mountinfo raw line structure differs")
    try:
        mount_id = int(fields[0])
        parent_id = int(fields[1])
    except ValueError as exc:
        raise Q4Error("mountinfo identifiers are not decimal integers") from exc
    if (
        mount_id <= 0
        or parent_id < 0
        or str(mount_id) != fields[0]
        or str(parent_id) != fields[1]
        or re.fullmatch(r"[0-9]+:[0-9]+", fields[2]) is None
    ):
        fail("mountinfo identifier fields differ")
    mount_options = fields[5].split(",")
    super_options = fields[separator + 3].split(",")
    if (
        any(not item for item in mount_options)
        or len(set(mount_options)) != len(mount_options)
        or any(not item for item in super_options)
        or len(set(super_options)) != len(super_options)
    ):
        fail("mountinfo option list differs")
    optional_fields = fields[6:separator]
    if any(not item for item in optional_fields):
        fail("mountinfo optional fields differ")
    filesystem_type = fields[separator + 1]
    mount_source = decode_mountinfo_field(fields[separator + 2])
    if not filesystem_type or not mount_source:
        fail("mountinfo filesystem or source is empty")
    return {
        "raw_line": raw_line,
        "raw_line_sha256": hashlib.sha256(raw_line.encode("utf-8")).hexdigest(),
        "mount_id": mount_id,
        "parent_id": parent_id,
        "major_minor": fields[2],
        "root": decode_mountinfo_field(fields[3]),
        "mount_point": decode_mountinfo_field(fields[4]),
        "mount_options": mount_options,
        "optional_fields": optional_fields,
        "filesystem_type": filesystem_type,
        "mount_source": mount_source,
        "super_options": super_options,
    }


def mountinfo_entry_optional(path: Path) -> dict[str, object] | None:
    target = os.fspath(path)
    matches: list[dict[str, object]] = []
    try:
        raw = Path("/proc/self/mountinfo").read_bytes()
        text = raw.decode("utf-8", errors="strict")
    except (OSError, UnicodeError) as exc:
        raise Q4Error("cannot read strict /proc/self/mountinfo") from exc
    if not raw or b"\x00" in raw or b"\r" in raw or not raw.endswith(b"\n"):
        fail("/proc/self/mountinfo framing differs")
    for raw_line in text[:-1].split("\n"):
        entry = parse_mountinfo_line(raw_line)
        if entry["mount_point"] == target:
            matches.append(entry)
    if len(matches) > 1:
        fail(f"path has ambiguous exact mountinfo entries: {path}")
    return matches[0] if matches else None


def require_mount_observation(path: Path, mode: str, label: str) -> dict[str, object]:
    entry = mountinfo_entry_optional(path)
    if entry is None:
        fail(f"{label} lacks an exact mountinfo entry: {path}")
    options = set(entry["mount_options"])
    opposite = "rw" if mode == "ro" else "ro"
    if mode not in options or opposite in options:
        fail(f"{label} mount mode differs: {sorted(options)}")
    return {
        "mountinfo_exact_target": True,
        "mountinfo_options": {
            "ro": "ro" in options,
            "rw": "rw" in options,
        },
    }


def require_existing_open_denied(path: Path, label: str) -> dict[str, object]:
    flags = os.O_WRONLY | getattr(os, "O_CLOEXEC", 0)
    flags |= getattr(os, "O_BINARY", 0)
    flags |= getattr(os, "O_NOFOLLOW", 0)
    try:
        descriptor = os.open(path, flags)
    except OSError as exc:
        number = exc.errno
        name = errno.errorcode.get(number)
        if type(number) is not int or (name, number) not in {
            ("EACCES", errno.EACCES),
            ("EROFS", errno.EROFS),
        }:
            fail(f"{label} write-open failed with disallowed errno {number}")
        return {
            "write_open_rejected": True,
            "write_open_errno": {"name": name, "number": number},
        }
    os.close(descriptor)
    fail(f"{label} unexpectedly allowed write-open")


def timestamp(gate: types.ModuleType) -> str:
    value = datetime.now(UTC).strftime("%Y-%m-%dT%H:%M:%SZ")
    if not gate._qualification_timestamp(value):
        fail("actual UTC is outside the frozen qualification window")
    return value


def validate_ro_inputs(
    gate: types.ModuleType,
    external: Path,
    claim: Path,
    sdk: Path,
) -> None:
    external_snap = snapshot(external)
    if (
        external_snap.size != gate.EXTERNAL_ARCHIVE_BYTES
        or external_snap.sha256 != gate.EXTERNAL_ARCHIVE_SHA256
    ):
        fail("external run-001 archive identity differs")
    claim_root = real_directory(claim, "run-001 claim")
    claim_names = sorted(os.listdir(claim_root))
    expected_names = [item["name"] for item in gate.EXPECTED_RUN001_CLAIM["members"]]
    if claim_names != expected_names:
        fail("run-001 claim inventory differs")
    for expected in gate.EXPECTED_RUN001_CLAIM["members"]:
        item = snapshot(claim_root / expected["name"])
        if (
            item.size != expected["bytes"]
            or item.sha256 != expected["sha256"]
            or f"{item.mode:04o}" != expected["mode"]
        ):
            fail(f"run-001 claim member differs: {expected['name']}")
    if f"{stat.S_IMODE(os.lstat(claim_root).st_mode):04o}" != "0500":
        fail("run-001 claim directory mode differs")
    sdk_root = real_directory(sdk, "SDK directory")
    expected = gate.EXPECTED_PREACTIVATION_ENVIRONMENT
    sif = Path(expected["sdk_artifact_path"])
    if sif.parent != sdk_root:
        fail("SDK directory differs from frozen path")
    digest, size, _mode = digest_large(sif)
    if digest != expected["sdk_artifact_sha256"] or size <= 0:
        fail("SDK SIF identity differs")
    if sorted(
        path.name for path in sdk_root.iterdir() if path.name.endswith(".sif")
    ) != [sif.name]:
        fail("SDK directory does not contain the sole frozen SIF")
    for name, expected_sha in expected["launcher_sha256"].items():
        actual_name = "sdk_debug_shell" if name == "sdk_debug_shell" else name
        item = snapshot(sdk_root / actual_name)
        if item.sha256 != expected_sha or item.mode & 0o111 == 0:
            fail(f"SDK launcher identity differs: {name}")


def run_probe(args: argparse.Namespace) -> int:
    require_isolated_python()
    validate_governance_constants()
    if args.governance_commit != GOVERNANCE_COMMIT:
        fail("probe governance commit differs from frozen G14")
    root = frozen_repository_root(args.repo_root)
    evidence = real_directory(args.evidence_root, "evidence root")
    if evidence != root / EVIDENCE_RELATIVE:
        fail("evidence root differs from the frozen Q7 path")
    if Path.cwd().resolve(strict=True) != root:
        fail("probe working directory must be the repository root")
    records = real_directory(evidence / "records", "evidence records")
    gate, _gate_snap = load_gate(root)
    external = args.external_archive.absolute()
    claim = args.run001_claim.absolute()
    sdk = args.sdk_directory.absolute()
    unbound = args.unbound_control.absolute()
    if external != root.parent / gate.EXTERNAL_ARCHIVE_NAME:
        fail("external archive path differs from the frozen sibling path")
    if claim != Path(gate.EXPECTED_RUN001_CLAIM["path"]):
        fail("run-001 claim path differs from the frozen global path")
    if sdk != Path(gate.EXPECTED_PREACTIVATION_ENVIRONMENT["sdk_artifact_path"]).parent:
        fail("SDK directory path differs from the frozen path")
    if unbound != UNBOUND_CONTROL_PATH:
        fail("unbound control path differs from the frozen Q7 control")
    qualification_namespace_contract(gate)
    for value, label in (
        (external, "external archive"),
        (claim, "run-001 claim"),
        (sdk, "SDK directory"),
    ):
        if value.resolve(strict=True) != value:
            fail(f"{label} path is not canonical")
    must_be_absent(
        unbound,
        "unbound control visible inside the container",
    )
    validate_ro_inputs(gate, external, claim, sdk)
    mount_observations = {
        "external_run001_archive": require_mount_observation(
            external, "ro", "external archive"
        ),
        "run001_claim": require_mount_observation(claim, "ro", "run-001 claim"),
        "sdk_directory": require_mount_observation(sdk, "ro", "SDK directory"),
        "repository_root_pwd_bind": require_mount_observation(
            root, "rw", "repository root"
        ),
    }
    write_denials = {
        "external_run001_archive": require_existing_open_denied(
            external, "external archive"
        ),
        "run001_claim": require_existing_open_denied(
            claim / "claim.txt", "run-001 claim"
        ),
        "sdk_directory": require_existing_open_denied(
            Path(gate.EXPECTED_PREACTIVATION_ENVIRONMENT["sdk_artifact_path"]),
            "SDK SIF",
        ),
    }
    home_mountinfo = mountinfo_entry_optional(Path("/home/ubuntu"))
    if home_mountinfo is None:
        fail("contained /home/ubuntu lacks an exact mountinfo entry")
    home_options = set(home_mountinfo["mount_options"])
    if ("ro" in home_options) == ("rw" in home_options):
        fail("contained /home/ubuntu mount has ambiguous ro/rw state")
    qualified_path = records / "qualified-output-probe.json"
    mount_path = records / "mount-probe.json"
    must_be_absent(qualified_path, "qualified-output probe")
    must_be_absent(mount_path, "mount-probe record")
    observed = timestamp(gate)
    qualified = {
        "schema": "waferqeq.m4-run002-q4-qualified-output-probe-v1",
        "version": 1,
        "status": "repository-root-write-persisted-inside-container",
        "recorded_date_utc": observed,
        "governance_commit": GOVERNANCE_COMMIT,
        "authority": {
            "compiler_authorized": False,
            "simulator_or_runtime_authorized": False,
            "timing_or_outcome_access_authorized": False,
            "physical_wse3_authorized": False,
        },
        "claim_boundary": "Compiler-free repository-root persistence probe only.",
    }
    qualified_snap = write_new(
        qualified_path, canonical(qualified), "qualified-output probe"
    )
    fixed = gate.EXPECTED_CONTAINER_BIND_LEDGER_FIXED
    if (
        fixed.get("schema") != "waferqeq.m4-run002-container-bind-qualification-v3"
        or fixed.get("mount_evidence_schema")
        != "waferqeq.m4-run002-q4-mount-evidence-v3"
    ):
        fail("G14 container-bind ledger schema differs")
    for role, observation in mount_observations.items():
        expected_role = fixed.get(role)
        if type(expected_role) is not dict:
            fail(f"G14 container-bind role is malformed: {role}")
        expected_observation = {
            "mountinfo_exact_target": expected_role.get("mountinfo_exact_target"),
            "mountinfo_options": expected_role.get("mountinfo_options"),
        }
        typed_equal(
            gate,
            observation,
            expected_observation,
            f"observed mountinfo contract: {role}",
        )
    bind_contract = {
        **fixed,
        **{
            role: {
                **fixed[role],
                **mount_observations[role],
                **write_denials[role],
            }
            for role in gate.READ_ONLY_CONTAINER_BIND_ROLES
        },
        "repository_root_pwd_bind": {
            **fixed["repository_root_pwd_bind"],
            **mount_observations["repository_root_pwd_bind"],
        },
        "contained_home_mount": {
            "classification": "containall-private-home",
            "path": "/home/ubuntu",
            "mountinfo_exact_target": True,
            "mountinfo": home_mountinfo,
        },
    }
    mount_record = {
        "schema": "waferqeq.m4-run002-q4-mount-evidence-v3",
        "version": 3,
        "status": "container-bind-probe-passed-awaiting-host-control",
        "recorded_date_utc": observed,
        "governance_commit": GOVERNANCE_COMMIT,
        "container_bind_contract": bind_contract,
        "persistence_inside_container": {
            "qualified_output": {
                "path": os.fspath(qualified_path.relative_to(root)),
                "inside_bytes": qualified_snap.size,
                "inside_sha256": qualified_snap.sha256,
            },
        },
        "unbound_control": {
            "path": unbound.as_posix(),
            "visible_inside_container": False,
        },
        "authority": gate.EXPECTED_PREACTIVATION_AUTHORITY,
        "claim_boundary": gate.PREACTIVATION_CLAIM_BOUNDARY,
    }
    mount_snap = write_new(mount_path, canonical(mount_record), "mount-probe record")
    ensure_unchanged((qualified_snap, mount_snap))
    summary = {
        "status": "mount-probe-created",
        "mount_record_bytes": mount_snap.size,
        "mount_record_sha256": mount_snap.sha256,
        "qualified_output_bytes": qualified_snap.size,
        "qualified_output_sha256": qualified_snap.sha256,
        "governance_commit": GOVERNANCE_COMMIT,
        "governance_tree": GOVERNANCE_TREE,
        "governance_bundle_name": GOVERNANCE_BUNDLE_NAME,
        "governance_bundle_bytes": GOVERNANCE_BUNDLE_BYTES,
        "governance_bundle_sha256": GOVERNANCE_BUNDLE_SHA256,
    }
    sys.stdout.buffer.write(b"RESULT_JSON=" + canonical(summary))
    return 0


def exit_status(snap: Snapshot, expected: int, label: str) -> None:
    if snap.data != f"{expected}\n".encode("ascii"):
        fail(f"{label} exit status differs")


def extract_result(snap: Snapshot, label: str) -> dict[str, Any]:
    try:
        text = snap.data.decode("utf-8", errors="strict")
    except UnicodeDecodeError as exc:
        raise Q4Error(f"{label} is not UTF-8") from exc
    found: list[dict[str, Any]] = []
    for line in text.splitlines():
        candidate = line.split("=", 1)[-1].strip()
        if candidate.startswith("{"):
            found.append(strict_json_bytes(candidate.encode("utf-8"), label))
    if len(found) != 1:
        fail(f"{label} lacks exactly one JSON result")
    return found[0]


def require_exact_result_stdout(
    snap: Snapshot, result: Mapping[str, Any], label: str
) -> None:
    if snap.data != b"RESULT_JSON=" + canonical(result):
        fail(f"{label} stdout is not exact canonical RESULT_JSON")


def junit_totals(snap: Snapshot) -> dict[str, int]:
    if b"<!DOCTYPE" in snap.data or b"<!ENTITY" in snap.data:
        fail("JUnit contains a forbidden declaration")
    try:
        root = ET.fromstring(snap.data)
    except ET.ParseError as exc:
        raise Q4Error("JUnit XML is malformed") from exc
    cases = list(root.iter("testcase"))
    totals = {
        "count": len(cases),
        "failures": sum(len(item.findall("failure")) for item in cases),
        "errors": sum(len(item.findall("error")) for item in cases),
        "skipped": sum(len(item.findall("skipped")) for item in cases),
    }
    if totals != {
        "count": FOCUSED_TEST_COUNT,
        "failures": 0,
        "errors": 0,
        "skipped": 0,
    }:
        fail(f"JUnit totals differ: {totals}")
    return totals


def strict_inventory(directory: Path, names: set[str], label: str) -> None:
    meta = os.lstat(directory)
    if stat.S_ISLNK(meta.st_mode) or not stat.S_ISDIR(meta.st_mode):
        fail(f"{label} is not a real directory")
    if set(os.listdir(directory)) != names:
        fail(f"{label} inventory differs")


def collect_evidence(root: Path) -> dict[str, Snapshot]:
    records = root / "records"
    logs = root / "logs"
    temporary = root / "tmp"
    launch = root / "launch"
    record_names = {
        "focused-tests.junit.xml",
        HOME_CONTROL_HOST_RECORD_NAME,
        "host-machine-identity.json",
        "host-only.json",
        "process-census-pre.json",
        "process-census-post.json",
        "mount-probe.json",
        "qualified-output-probe.json",
        "host-parity.json",
        "one-shot-state-host.json",
    }
    bases = {
        "bash-syntax",
        "pytest",
        "junit-verify",
        "failure-replay",
        "q4-attempt002-failure-replay",
        "q4-attempt003-failure-replay",
        "q4-attempt004-failure-replay",
        "q4-attempt005-failure-replay",
        "q4-attempt006-failure-replay",
        "host-only",
        "inactive-gate",
        "mount-probe",
    }
    log_names = {
        f"{base}.{suffix}"
        for base in bases
        for suffix in ("stdout", "stderr", "exit-status")
    }
    cs_bases = bases - {"bash-syntax"}
    log_names |= {f"{base}.launcher-stderr" for base in cs_bases}
    log_names |= {
        "q4-builder.stdout",
        "q4-builder.stderr",
        "q4-builder.launcher-stderr",
    }
    tmp_names = {
        "g14-changes.actual",
        "g14-changes.expected",
        "g13-changes.actual",
        "g13-changes.expected",
        "g12-changes.actual",
        "g12-changes.expected",
        "g11-changes.actual",
        "g11-changes.expected",
        "g10-changes.actual",
        "g10-changes.expected",
        "g9-changes.actual",
        "g9-changes.expected",
        "g8-changes.actual",
        "g8-changes.expected",
        "g7-changes.actual",
        "g7-changes.expected",
        "g6-changes.actual",
        "g6-changes.expected",
        "g5-changes.actual",
        "g5-changes.expected",
        "g4r-changes.actual",
        "g4r-changes.expected",
        "g4-changes.actual",
        "g4-changes.expected",
        "pe-before.csl",
        "pe-reverse-normalized.csl",
        "pre-builder-utc.txt",
    }
    strict_inventory(records, record_names, "evidence records")
    strict_inventory(logs, log_names, "evidence logs")
    strict_inventory(temporary, tmp_names, "evidence tmp")
    strict_inventory(launch, {BUILDER_NAME}, "evidence launch")
    if set(os.listdir(root)) != {"records", "logs", "tmp", "launch"}:
        fail("evidence root inventory differs")
    out: dict[str, Snapshot] = {}
    for name in sorted(record_names):
        out[f"records/{name}"] = snapshot(records / name)
    for name in sorted(log_names):
        allow_empty = name.endswith((".stdout", ".stderr"))
        out[f"logs/{name}"] = snapshot(logs / name, allow_empty=allow_empty)
    for name in sorted(tmp_names):
        out[f"tmp/{name}"] = snapshot(temporary / name)
    out[f"launch/{BUILDER_NAME}"] = snapshot(launch / BUILDER_NAME)
    return out


def validate_diff_ledgers(ev: Mapping[str, Snapshot]) -> None:
    g14_entries = (
        ("A", "experiments/006_cho105_sparse_wse/M4_RUN002_POST_ACTIVATION_TEST_FIXTURE_ERRATUM_2026-09-02.md"),
        ("M", "experiments/006_cho105_sparse_wse/commands_m4_sparse_multicast_run002.sh"),
        ("M", "experiments/006_cho105_sparse_wse/m4_run002_activation_gate.py"),
        ("A", "tests/fixtures/m4_run002_activation_repair_g13_63b7b66052e0_inactive_v1.json"),
        ("M", "tests/test_experiment006_m4_run002_activation_gate.py"),
        ("M", "tests/test_experiment006_m4_run002_activation_receipt_provenance_erratum.py"),
        ("A", "tests/test_experiment006_m4_run002_post_activation_focused_suite.py"),
        ("M", "tests/test_experiment006_m4_run002_wrapper.py"),
    )
    g13_entries = (
        ("A", "experiments/006_cho105_sparse_wse/M4_RUN002_ENDPOINT_AND_Q7_WINDOW_ERRATUM_2026-09-02.md"),
        ("M", "experiments/006_cho105_sparse_wse/commands_m4_sparse_multicast_run002.sh"),
        ("M", "experiments/006_cho105_sparse_wse/m4_run002_activation_gate.py"),
        ("M", "tests/test_experiment006_m4_run002_activation_gate.py"),
        ("M", "tests/test_experiment006_m4_run002_wrapper.py"),
    )
    g12_entries = (
        (
            "A",
            (
                "experiments/006_cho105_sparse_wse/"
                "M4_RUN002_Q7_QUALIFICATION_NAMESPACE_ERRATUM_2026-08-19.md"
            ),
        ),
        (
            "M",
            "experiments/006_cho105_sparse_wse/commands_m4_sparse_multicast_run002.sh",
        ),
        (
            "M",
            "experiments/006_cho105_sparse_wse/m4_run002_activation_gate.py",
        ),
        ("M", "tests/test_experiment006_m4_run002_activation_gate.py"),
        ("M", "tests/test_experiment006_m4_run002_wrapper.py"),
    )
    g11_entries = (
        (
            "A",
            (
                "experiments/006_cho105_sparse_wse/"
                "M4_RUN002_ACTIVATION_RECEIPT_PROVENANCE_ERRATUM_2026-08-19.md"
            ),
        ),
        (
            "M",
            "experiments/006_cho105_sparse_wse/commands_m4_sparse_multicast_run002.sh",
        ),
        (
            "M",
            "experiments/006_cho105_sparse_wse/m4_run002_activation_gate.py",
        ),
        (
            "A",
            (
                "provenance/protocol_freezes/"
                "m4_sparse_multicast_run002_activation_repair_v1.json"
            ),
        ),
        ("M", "tests/test_experiment006_m4_preregistration_amendment_3.py"),
        ("M", "tests/test_experiment006_m4_run002_activation_gate.py"),
        (
            "A",
            (
                "tests/test_experiment006_m4_run002_"
                "activation_receipt_provenance_erratum.py"
            ),
        ),
        (
            "M",
            "tests/test_experiment006_m4_run002_container_bind_repair_addendum.py",
        ),
        ("M", "tests/test_experiment006_m4_run002_wrapper.py"),
    )
    g10_entries = (
        (
            "M",
            "experiments/006_cho105_sparse_wse/commands_m4_sparse_multicast_run002.sh",
        ),
        (
            "M",
            "experiments/006_cho105_sparse_wse/m4_run002_activation_gate.py",
        ),
        ("M", "tests/test_experiment006_m4_run002_activation_gate.py"),
        ("M", "tests/test_experiment006_m4_run002_wrapper.py"),
    )
    g9_entries = (
        (
            "A",
            (
                "experiments/006_cho105_sparse_wse/"
                "M4_RUN002_CONTAINER_MACHINE_ID_SEMANTICS_ERRATUM_2026-08-18.md"
            ),
        ),
        (
            "M",
            "experiments/006_cho105_sparse_wse/commands_m4_sparse_multicast_run002.sh",
        ),
        (
            "M",
            "experiments/006_cho105_sparse_wse/m4_run002_activation_gate.py",
        ),
        (
            "A",
            (
                "provenance/m4/"
                "m4_run002_q4_attempt006_container_machine_id_failure_closure_v1.json"
            ),
        ),
        ("M", "tests/test_experiment006_m4_run002_activation_gate.py"),
        (
            "A",
            (
                "tests/test_experiment006_m4_run002_"
                "container_machine_id_semantics_erratum.py"
            ),
        ),
        (
            "A",
            "tests/test_experiment006_m4_run002_q4_attempt006_failure_closure.py",
        ),
        ("M", "tests/test_experiment006_m4_run002_wrapper.py"),
        (
            "A",
            (
                "tools/verify_m4_run002_q4_attempt006_"
                "container_machine_id_failure_closure.py"
            ),
        ),
    )
    g8_entries = (
        (
            "A",
            (
                "experiments/006_cho105_sparse_wse/"
                "M4_RUN002_RUN001_REPLAY_ISOLATION_SEMANTICS_ERRATUM_2026-08-18.md"
            ),
        ),
        (
            "M",
            "experiments/006_cho105_sparse_wse/commands_m4_sparse_multicast_run002.sh",
        ),
        (
            "M",
            "experiments/006_cho105_sparse_wse/m4_run002_activation_gate.py",
        ),
        (
            "A",
            (
                "provenance/m4/"
                "m4_run002_q4_attempt005_run001_replay_failure_closure_v1.json"
            ),
        ),
        ("M", "tests/test_experiment006_m4_run002_activation_gate.py"),
        (
            "A",
            "tests/test_experiment006_m4_run002_q4_attempt005_failure_closure.py",
        ),
        (
            "A",
            (
                "tests/test_experiment006_m4_run002_"
                "run001_replay_isolation_semantics_erratum.py"
            ),
        ),
        ("M", "tests/test_experiment006_m4_run002_wrapper.py"),
        (
            "A",
            ("tools/verify_m4_run002_q4_attempt005_run001_replay_failure_closure.py"),
        ),
        ("A", "tools/verify_m4_v2_run001_failure_closure_v2.py"),
    )
    g7_entries = (
        (
            "A",
            (
                "experiments/006_cho105_sparse_wse/"
                "M4_RUN002_HOME_CONTAINMENT_SEMANTICS_ERRATUM_2026-08-17.md"
            ),
        ),
        (
            "M",
            "experiments/006_cho105_sparse_wse/commands_m4_sparse_multicast_run002.sh",
        ),
        (
            "M",
            "experiments/006_cho105_sparse_wse/m4_run002_activation_gate.py",
        ),
        (
            "A",
            (
                "provenance/m4/"
                "m4_run002_q4_attempt004_contained_home_mount_failure_closure_v1.json"
            ),
        ),
        ("M", "tests/test_experiment006_m4_run002_activation_gate.py"),
        (
            "A",
            "tests/test_experiment006_m4_run002_home_containment_semantics_erratum.py",
        ),
        (
            "A",
            "tests/test_experiment006_m4_run002_q4_attempt004_failure_closure.py",
        ),
        ("M", "tests/test_experiment006_m4_run002_wrapper.py"),
        (
            "A",
            (
                "tools/"
                "verify_m4_run002_q4_attempt004_contained_home_mount_failure_closure.py"
            ),
        ),
    )
    g6_entries = (
        (
            "A",
            (
                "experiments/006_cho105_sparse_wse/"
                "M4_RUN002_PYTHON_ISOLATION_SEMANTICS_ERRATUM_2026-08-17.md"
            ),
        ),
        (
            "M",
            "experiments/006_cho105_sparse_wse/commands_m4_sparse_multicast_run002.sh",
        ),
        (
            "M",
            "experiments/006_cho105_sparse_wse/m4_run002_activation_gate.py",
        ),
        (
            "A",
            (
                "provenance/m4/"
                "m4_run002_q4_attempt003_attempt002_replay_failure_closure_v1.json"
            ),
        ),
        ("M", "tests/test_experiment006_m4_run002_activation_gate.py"),
        (
            "A",
            "tests/test_experiment006_m4_run002_python_isolation_semantics_erratum.py",
        ),
        (
            "M",
            "tests/test_experiment006_m4_run002_q4_attempt002_failure_closure.py",
        ),
        (
            "A",
            "tests/test_experiment006_m4_run002_q4_attempt003_failure_closure.py",
        ),
        ("M", "tests/test_experiment006_m4_run002_wrapper.py"),
        (
            "A",
            "tools/verify_m4_run002_q4_attempt002_mount_probe_failure_closure_v2.py",
        ),
        (
            "A",
            (
                "tools/"
                "verify_m4_run002_q4_attempt003_attempt002_replay_failure_closure.py"
            ),
        ),
    )
    g5_entries = (
        (
            "A",
            (
                "experiments/006_cho105_sparse_wse/"
                "M4_RUN002_MOUNT_DENIAL_SEMANTICS_ERRATUM_2026-08-17.md"
            ),
        ),
        (
            "M",
            "experiments/006_cho105_sparse_wse/commands_m4_sparse_multicast_run002.sh",
        ),
        (
            "M",
            "experiments/006_cho105_sparse_wse/m4_run002_activation_gate.py",
        ),
        (
            "A",
            "provenance/m4/m4_run002_q4_attempt002_mount_probe_failure_closure_v1.json",
        ),
        ("M", "tests/test_experiment006_m4_run002_activation_gate.py"),
        (
            "A",
            "tests/test_experiment006_m4_run002_mount_denial_semantics_erratum.py",
        ),
        (
            "A",
            "tests/test_experiment006_m4_run002_q4_attempt002_failure_closure.py",
        ),
        ("M", "tests/test_experiment006_m4_run002_wrapper.py"),
        (
            "A",
            "tools/verify_m4_run002_q4_attempt002_mount_probe_failure_closure.py",
        ),
    )
    g4r_paths = (
        "experiments/006_cho105_sparse_wse/commands_m4_sparse_multicast_run002.sh",
        "experiments/006_cho105_sparse_wse/m4_run002_activation_gate.py",
        "tests/test_experiment006_m4_run002_activation_gate.py",
        "tests/test_experiment006_m4_run002_wrapper.py",
    )
    g4_paths = (
        "experiments/006_cho105_sparse_wse/M4_RUN002_CONTAINER_BIND_REPAIR_ADDENDUM_2026-08-17.md",
        "experiments/006_cho105_sparse_wse/commands_m4_sparse_multicast_run002.sh",
        "experiments/006_cho105_sparse_wse/m4_run002_activation_gate.py",
        "provenance/m4/m4_run002_q3_attempt001_failure_closure_v1.json",
        "tests/test_experiment006_m4_run002_activation_gate.py",
        "tests/test_experiment006_m4_run002_container_bind_repair_addendum.py",
        "tests/test_experiment006_m4_run002_wrapper.py",
    )
    g14 = "".join(f"{status}\t{path}\n" for status, path in g14_entries).encode("utf-8")
    g13 = "".join(f"{status}\t{path}\n" for status, path in g13_entries).encode("utf-8")
    g12 = "".join(f"{status}\t{path}\n" for status, path in g12_entries).encode("utf-8")
    g11 = "".join(f"{status}\t{path}\n" for status, path in g11_entries).encode("utf-8")
    g10 = "".join(f"{status}\t{path}\n" for status, path in g10_entries).encode("utf-8")
    g9 = "".join(f"{status}\t{path}\n" for status, path in g9_entries).encode("utf-8")
    g8 = "".join(f"{status}\t{path}\n" for status, path in g8_entries).encode("utf-8")
    g7 = "".join(f"{status}\t{path}\n" for status, path in g7_entries).encode("utf-8")
    g6 = "".join(f"{status}\t{path}\n" for status, path in g6_entries).encode("utf-8")
    g5 = "".join(f"{status}\t{path}\n" for status, path in g5_entries).encode("utf-8")
    g4r = "".join(f"M\t{path}\n" for path in g4r_paths).encode("utf-8")
    g4_statuses = ("A", "M", "M", "A", "M", "A", "M")
    g4 = "".join(
        f"{status}\t{path}\n"
        for status, path in zip(g4_statuses, g4_paths, strict=True)
    ).encode("utf-8")
    if (
        ev["tmp/g14-changes.actual"].data != g14
        or ev["tmp/g14-changes.expected"].data != g14
    ):
        fail(f"G14 exact eight-path post-activation fixture repair ledger differs from parent {G13_COMMIT}")
    if (
        ev["tmp/g13-changes.actual"].data != g13
        or ev["tmp/g13-changes.expected"].data != g13
    ):
        fail(f"G13 exact five-path endpoint/window repair ledger differs from parent {G12_COMMIT}")
    if (
        ev["tmp/g12-changes.actual"].data != g12
        or ev["tmp/g12-changes.expected"].data != g12
    ):
        fail(f"G12 exact five-path change ledger differs from parent {G11_COMMIT}")
    if (
        ev["tmp/g11-changes.actual"].data != g11
        or ev["tmp/g11-changes.expected"].data != g11
    ):
        fail(
            "G11 exact nine-path change ledger differs from parent "
            f"{PRIOR_ACTIVATION_COMMIT}"
        )
    if (
        ev["tmp/g10-changes.actual"].data != g10
        or ev["tmp/g10-changes.expected"].data != g10
    ):
        fail(f"G10 exact four-path change ledger differs from parent {G9_COMMIT}")
    if (
        ev["tmp/g9-changes.actual"].data != g9
        or ev["tmp/g9-changes.expected"].data != g9
    ):
        fail(f"G9 exact nine-path change ledger differs from parent {G8_COMMIT}")
    if (
        ev["tmp/g8-changes.actual"].data != g8
        or ev["tmp/g8-changes.expected"].data != g8
    ):
        fail(f"G8 exact ten-path change ledger differs from parent {G7_COMMIT}")
    if (
        ev["tmp/g7-changes.actual"].data != g7
        or ev["tmp/g7-changes.expected"].data != g7
    ):
        fail(f"G7 exact nine-path change ledger differs from parent {G6_COMMIT}")
    if (
        ev["tmp/g6-changes.actual"].data != g6
        or ev["tmp/g6-changes.expected"].data != g6
    ):
        fail(f"G6 exact eleven-path change ledger differs from parent {G5_COMMIT}")
    if (
        ev["tmp/g5-changes.actual"].data != g5
        or ev["tmp/g5-changes.expected"].data != g5
    ):
        fail(f"G5 exact nine-path change ledger differs from parent {G4R_COMMIT}")
    if (
        ev["tmp/g4r-changes.actual"].data != g4r
        or ev["tmp/g4r-changes.expected"].data != g4r
    ):
        fail("G4R exact four-path change ledger differs")
    if (
        ev["tmp/g4-changes.actual"].data != g4
        or ev["tmp/g4-changes.expected"].data != g4
    ):
        fail("G4 exact seven-path change ledger differs")
    before = ev["tmp/pe-before.csl"]
    reverse = ev["tmp/pe-reverse-normalized.csl"]
    utc_text = (
        ev["tmp/pre-builder-utc.txt"].data.decode("ascii", errors="strict").strip()
    )
    if (
        re.fullmatch(
            r"2026-09-(?:0[2-4])T(?:[01][0-9]|2[0-3]):"
            r"[0-5][0-9]:[0-5][0-9]Z",
            utc_text,
        )
        is None
    ):
        fail("pre-builder UTC evidence is outside the frozen window")
    if (
        before.size != 30728
        or before.sha256
        != "5d862603da42841788520a76c34a5efc0755e6fdbff846ef5acb9c6feb2c2012"
        or reverse.data != before.data
    ):
        fail("repaired-PE reverse-normalization evidence differs")


def validate_launch_logs(ev: Mapping[str, Snapshot]) -> None:
    if (
        len(LAUNCHER_PREFIX) != 175
        or hashlib.sha256(LAUNCHER_PREFIX).hexdigest() != LAUNCHER_PREFIX_SHA256
    ):
        fail("internal launcher prefix identity differs")
    for base in (
        "bash-syntax",
        "pytest",
        "junit-verify",
        "failure-replay",
        "q4-attempt002-failure-replay",
        "q4-attempt003-failure-replay",
        "q4-attempt004-failure-replay",
        "q4-attempt005-failure-replay",
        "q4-attempt006-failure-replay",
        "host-only",
        "mount-probe",
    ):
        exit_status(ev[f"logs/{base}.exit-status"], 0, base)
    exit_status(ev["logs/inactive-gate.exit-status"], 1, "inactive-gate")
    if ev["logs/bash-syntax.stdout"].data or ev["logs/bash-syntax.stderr"].data:
        fail("Bash syntax output contract differs")
    if ev["logs/pytest.stderr"].data:
        fail("pytest stderr is nonempty")
    for base in (
        "junit-verify",
        "failure-replay",
        "q4-attempt002-failure-replay",
        "q4-attempt003-failure-replay",
        "q4-attempt004-failure-replay",
        "q4-attempt005-failure-replay",
        "q4-attempt006-failure-replay",
        "host-only",
        "mount-probe",
    ):
        if ev[f"logs/{base}.stderr"].data:
            fail(f"{base} stderr is nonempty")
    for base in (
        "pytest",
        "junit-verify",
        "failure-replay",
        "q4-attempt002-failure-replay",
        "q4-attempt003-failure-replay",
        "q4-attempt004-failure-replay",
        "q4-attempt005-failure-replay",
        "q4-attempt006-failure-replay",
        "host-only",
        "inactive-gate",
        "mount-probe",
        "q4-builder",
    ):
        raw = ev[f"logs/{base}.launcher-stderr"].data
        program = ev[f"logs/{base}.stderr"].data
        if raw != LAUNCHER_PREFIX + program:
            fail(f"{base} authenticated launcher stderr differs")
    if ev["logs/q4-builder.stdout"].data or ev["logs/q4-builder.stderr"].data:
        fail("in-progress Q4 builder logs are nonempty")


def typed_equal(gate: types.ModuleType, actual: Any, expected: Any, label: str) -> None:
    if not gate._typed_equal(actual, expected):
        fail(f"{label} differs")


def validate_host_machine_identity_evidence(
    gate: types.ModuleType,
    snap: Snapshot,
    root: Path,
) -> dict[str, Any]:
    expected_path = root / EVIDENCE_RELATIVE / "records/host-machine-identity.json"
    if snap.path != expected_path:
        fail("host machine-identity evidence path differs")
    if snap.mode != 0o600 or snap.nlink != 1:
        fail("host machine-identity evidence mode or link count differs")
    record = strict_json(snap, "host machine-identity evidence")
    try:
        snap.data.decode("ascii", errors="strict")
    except UnicodeDecodeError as exc:
        raise Q4Error("host machine-identity evidence is not ASCII") from exc
    if canonical(record) != snap.data:
        fail("host machine-identity evidence is not canonical JSON plus LF")
    binding = {
        "path": snap.path.relative_to(root).as_posix(),
        "bytes": snap.size,
        "sha256": snap.sha256,
        "host_rehashed": True,
        "record": record,
    }
    evidence_relative, _control_path, _control_payload = (
        qualification_namespace_contract(gate)
    )
    try:
        gate._validate_host_machine_identity_evidence(
            binding,
            GOVERNANCE_COMMIT,
            evidence_relative,
        )
    except ValueError as exc:
        raise Q4Error("host machine-identity evidence contract differs") from exc
    return binding


def validate_host_machine_identity_chronology(
    binding: Mapping[str, Any],
    q4_observed: str,
) -> None:
    observed = binding["record"]["observed_date_utc"]
    if observed > q4_observed:
        fail("host machine-identity evidence is later than the Q4 record")


def validate_probe_bind_contract(
    gate: types.ModuleType, value: object
) -> dict[str, Any]:
    fixed = gate.EXPECTED_CONTAINER_BIND_LEDGER_FIXED
    if type(value) is not dict or set(value) != set(fixed) | {"contained_home_mount"}:
        fail("observed container-bind ledger keys differ")
    record = value
    for key, expected in fixed.items():
        if key in gate.READ_ONLY_CONTAINER_BIND_ROLES:
            try:
                gate._validate_read_only_bind_role(record.get(key), expected, key)
            except ValueError as exc:
                raise Q4Error(f"observed read-only bind role differs: {key}") from exc
        else:
            typed_equal(
                gate,
                record.get(key),
                expected,
                f"observed container-bind field: {key}",
            )
    home = record.get("contained_home_mount")
    if type(home) is not dict or set(home) != {
        "classification",
        "path",
        "mountinfo_exact_target",
        "mountinfo",
    }:
        fail("observed contained-home mount ledger differs")
    if (
        home.get("classification") != "containall-private-home"
        or home.get("path") != "/home/ubuntu"
        or home.get("mountinfo_exact_target") is not True
    ):
        fail("observed contained-home mount classification differs")
    mountinfo = home.get("mountinfo")
    if type(mountinfo) is not dict or type(mountinfo.get("raw_line")) is not str:
        fail("observed contained-home mountinfo differs")
    parsed = parse_mountinfo_line(mountinfo["raw_line"])
    typed_equal(gate, mountinfo, parsed, "observed contained-home raw mountinfo")
    if parsed["mount_point"] != "/home/ubuntu":
        fail("observed contained-home mountpoint differs")
    options = set(parsed["mount_options"])
    if ("ro" in options) == ("rw" in options):
        fail("observed contained-home mount ro/rw state differs")
    return record


def validate_home_control_host_record(
    gate: types.ModuleType,
    snap: Snapshot,
    mount_snap: Snapshot,
    root: Path,
) -> tuple[dict[str, Any], str]:
    record = strict_json(snap, "home-containment host evidence")
    if set(record) != {
        "schema",
        "version",
        "status",
        "recorded_date_utc",
        "governance_commit",
        "explicit_apptainer_bindpath",
        "host_home_control",
        "mount_record",
        "authority",
        "claim_boundary",
    }:
        fail("home-containment host evidence keys differ")
    observed = record.get("recorded_date_utc")
    if (
        record.get("schema")
        != "waferqeq.m4-run002-q4-home-containment-host-evidence-v1"
        or type(record.get("version")) is not int
        or record.get("version") != 1
        or record.get("status")
        != "host-home-control-authenticated-after-container-probe"
        or type(observed) is not str
        or not gate._qualification_timestamp(observed)
        or record.get("governance_commit") != GOVERNANCE_COMMIT
    ):
        fail("home-containment host evidence schema or custody differs")
    expected_bindpath = gate.EXPECTED_CONTAINER_BIND_LEDGER_FIXED.get(
        "explicit_apptainer_bindpath"
    )
    typed_equal(
        gate,
        record.get("explicit_apptainer_bindpath"),
        expected_bindpath,
        "home-containment explicit APPTAINER bindpath",
    )
    expected_mount = {
        "path": os.fspath(mount_snap.path.relative_to(root)),
        "bytes": mount_snap.size,
        "sha256": mount_snap.sha256,
        "host_rehashed": True,
    }
    typed_equal(
        gate,
        record.get("mount_record"),
        expected_mount,
        "home-containment host mount-record binding",
    )
    control = record.get("host_home_control")
    _evidence_relative, expected_control_path, expected_control_payload = (
        qualification_namespace_contract(gate)
    )
    try:
        gate._validate_host_home_control(
            control,
            expected_control_path,
            expected_control_payload,
        )
    except ValueError as exc:
        raise Q4Error("home-containment host control differs") from exc
    if control.get("path") != UNBOUND_CONTROL_PATH.as_posix():
        fail("home-containment host control path differs")
    typed_equal(
        gate,
        record.get("authority"),
        gate.EXPECTED_PREACTIVATION_AUTHORITY,
        "home-containment host authority",
    )
    if record.get("claim_boundary") != gate.PREACTIVATION_CLAIM_BOUNDARY:
        fail("home-containment host claim boundary differs")
    return control, observed


def validate_evidence(
    gate: types.ModuleType,
    ev: Mapping[str, Snapshot],
    root: Path,
) -> dict[str, Any]:
    validate_diff_ledgers(ev)
    validate_launch_logs(ev)
    junit = ev["records/focused-tests.junit.xml"]
    tests = junit_totals(junit)
    pytest_text = ev["logs/pytest.stdout"].data.decode("utf-8", errors="strict")
    if (
        re.search(
            rf"(?:^|\s){FOCUSED_TEST_COUNT} passed(?:\s|,|$)",
            pytest_text,
        )
        is None
    ):
        fail(f"pytest stdout lacks exact {FOCUSED_TEST_COUNT} passed result")
    junit_result = extract_result(ev["logs/junit-verify.stdout"], "JUnit verifier")
    typed_equal(
        gate,
        junit_result,
        {
            "errors": 0,
            "failures": 0,
            "skipped": 0,
            "tests": FOCUSED_TEST_COUNT,
        },
        "JUnit verifier result",
    )
    require_exact_result_stdout(
        ev["logs/junit-verify.stdout"], junit_result, "JUnit verifier"
    )
    replay_out = ev["logs/failure-replay.stdout"]
    if (
        replay_out.size != 613
        or replay_out.sha256 != gate.EXPECTED_FAILURE_REPLAY_STDOUT_SHA256
    ):
        fail("failure replay stdout identity differs")
    replay_result = extract_result(replay_out, "failure replay")
    typed_equal(
        gate, replay_result, gate.EXPECTED_RUN001_FAILURE_REPLAY, "failure replay"
    )
    require_exact_result_stdout(replay_out, replay_result, "failure replay")
    attempt002_out = ev["logs/q4-attempt002-failure-replay.stdout"]
    if (
        attempt002_out.size != 506
        or attempt002_out.sha256
        != gate.EXPECTED_Q4_ATTEMPT002_FAILURE_REPLAY_STDOUT_SHA256
    ):
        fail("Q4 attempt-002 failure replay stdout identity differs")
    attempt002_result = extract_result(attempt002_out, "Q4 attempt-002 failure replay")
    typed_equal(
        gate,
        attempt002_result,
        EXPECTED_Q4_ATTEMPT002_FAILURE_VERIFICATION,
        "Q4 attempt-002 failure replay",
    )
    require_exact_result_stdout(
        attempt002_out,
        attempt002_result,
        "Q4 attempt-002 failure replay",
    )
    attempt003_out = ev["logs/q4-attempt003-failure-replay.stdout"]
    if (
        attempt003_out.size != 586
        or attempt003_out.sha256
        != gate.EXPECTED_Q4_ATTEMPT003_FAILURE_REPLAY_STDOUT_SHA256
    ):
        fail("Q4 attempt-003 failure replay stdout identity differs")
    attempt003_result = extract_result(attempt003_out, "Q4 attempt-003 failure replay")
    typed_equal(
        gate,
        attempt003_result,
        EXPECTED_Q4_ATTEMPT003_FAILURE_VERIFICATION,
        "Q4 attempt-003 failure replay",
    )
    require_exact_result_stdout(
        attempt003_out,
        attempt003_result,
        "Q4 attempt-003 failure replay",
    )
    attempt004_out = ev["logs/q4-attempt004-failure-replay.stdout"]
    if (
        attempt004_out.size != 679
        or attempt004_out.sha256
        != gate.EXPECTED_Q4_ATTEMPT004_FAILURE_REPLAY_STDOUT_SHA256
    ):
        fail("Q4 attempt-004 failure replay stdout identity differs")
    attempt004_result = extract_result(attempt004_out, "Q4 attempt-004 failure replay")
    typed_equal(
        gate,
        attempt004_result,
        gate.EXPECTED_Q4_ATTEMPT004_FAILURE_REPLAY,
        "Q4 attempt-004 failure replay",
    )
    require_exact_result_stdout(
        attempt004_out,
        attempt004_result,
        "Q4 attempt-004 failure replay",
    )
    attempt005_out = ev["logs/q4-attempt005-failure-replay.stdout"]
    if (
        attempt005_out.size != gate.EXPECTED_Q4_ATTEMPT005_FAILURE_REPLAY_STDOUT_BYTES
        or attempt005_out.sha256
        != gate.EXPECTED_Q4_ATTEMPT005_FAILURE_REPLAY_STDOUT_SHA256
    ):
        fail("Q4 attempt-005 failure replay stdout identity differs")
    attempt005_result = extract_result(attempt005_out, "Q4 attempt-005 failure replay")
    typed_equal(
        gate,
        attempt005_result,
        gate.EXPECTED_Q4_ATTEMPT005_FAILURE_REPLAY,
        "Q4 attempt-005 failure replay",
    )
    require_exact_result_stdout(
        attempt005_out,
        attempt005_result,
        "Q4 attempt-005 failure replay",
    )
    attempt006_out = ev["logs/q4-attempt006-failure-replay.stdout"]
    if (
        attempt006_out.size != gate.EXPECTED_Q4_ATTEMPT006_FAILURE_REPLAY_STDOUT_BYTES
        or attempt006_out.sha256
        != gate.EXPECTED_Q4_ATTEMPT006_FAILURE_REPLAY_STDOUT_SHA256
    ):
        fail("Q4 attempt-006 failure replay stdout identity differs")
    attempt006_result = extract_result(attempt006_out, "Q4 attempt-006 failure replay")
    typed_equal(
        gate,
        attempt006_result,
        gate.EXPECTED_Q4_ATTEMPT006_FAILURE_REPLAY,
        "Q4 attempt-006 failure replay",
    )
    require_exact_result_stdout(
        attempt006_out,
        attempt006_result,
        "Q4 attempt-006 failure replay",
    )
    host_machine_identity_evidence = validate_host_machine_identity_evidence(
        gate,
        ev["records/host-machine-identity.json"],
        root,
    )
    host_snap = ev["records/host-only.json"]
    if host_snap.sha256 != gate.EXPECTED_HOST_ONLY_SHA256:
        fail("host-only record identity differs")
    host_record = strict_json(host_snap, "host-only record")
    host_stdout = extract_result(ev["logs/host-only.stdout"], "host-only stdout")
    typed_equal(gate, host_stdout, host_record, "host-only stdout")
    require_exact_result_stdout(ev["logs/host-only.stdout"], host_record, "host-only")
    exact = host_record["arms"]["packed_exact"]["global_audit_sums"]
    sparse = host_record["arms"]["packed_sparse"]["global_audit_sums"]
    host_oracle = {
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
    typed_equal(gate, host_oracle, gate.EXPECTED_HOST_ORACLE, "host oracle")
    inactive_stdout = ev["logs/inactive-gate.stdout"]
    inactive_stderr = ev["logs/inactive-gate.stderr"]
    if inactive_stdout.data:
        fail("inactive gate stdout is nonempty")
    try:
        inactive_text = inactive_stderr.data.decode("utf-8", errors="strict")
    except UnicodeDecodeError as exc:
        raise Q4Error("inactive gate stderr is not UTF-8") from exc
    reason = "ValueError: activation repair receipt is inactive"
    if reason not in inactive_text:
        fail("inactive gate lacks the exact semantic rejection reason")
    mount_record = strict_json(ev["records/mount-probe.json"], "mount-probe record")
    expected_mount_keys = {
        "schema",
        "version",
        "status",
        "recorded_date_utc",
        "governance_commit",
        "container_bind_contract",
        "persistence_inside_container",
        "unbound_control",
        "authority",
        "claim_boundary",
    }
    if set(mount_record) != expected_mount_keys:
        fail("mount-probe record keys differ")
    if (
        mount_record["schema"] != "waferqeq.m4-run002-q4-mount-evidence-v3"
        or type(mount_record["version"]) is not int
        or mount_record["version"] != 3
        or mount_record["status"] != "container-bind-probe-passed-awaiting-host-control"
        or not gate._qualification_timestamp(mount_record["recorded_date_utc"])
        or mount_record["governance_commit"] != GOVERNANCE_COMMIT
    ):
        fail("mount-probe schema or custody differs")
    bind_contract = validate_probe_bind_contract(
        gate, mount_record["container_bind_contract"]
    )
    typed_equal(
        gate,
        mount_record["authority"],
        gate.EXPECTED_PREACTIVATION_AUTHORITY,
        "mount-probe authority",
    )
    if mount_record["claim_boundary"] != gate.PREACTIVATION_CLAIM_BOUNDARY:
        fail("mount-probe claim boundary differs")
    unbound = mount_record["unbound_control"]
    if (
        type(unbound) is not dict
        or set(unbound) != {"path", "visible_inside_container"}
        or unbound["path"] != UNBOUND_CONTROL_PATH.as_posix()
        or unbound["visible_inside_container"] is not False
    ):
        fail("mount-probe unbound-control evidence differs")
    home_host_snap = ev[f"records/{HOME_CONTROL_HOST_RECORD_NAME}"]
    host_control, home_host_observed = validate_home_control_host_record(
        gate,
        home_host_snap,
        ev["records/mount-probe.json"],
        root,
    )
    if host_control.get("inside_visible") is not unbound["visible_inside_container"]:
        fail("container and host home-control visibility evidence differs")
    contained_home = bind_contract["contained_home_mount"]
    combined_home = {
        **contained_home,
        "host_home_control": host_control,
    }
    _evidence_relative, expected_control_path, expected_control_payload = (
        qualification_namespace_contract(gate)
    )
    try:
        gate._validate_contained_home_mount(
            combined_home,
            expected_control_path,
            expected_control_payload,
        )
    except ValueError as exc:
        raise Q4Error("combined contained-home ledger differs") from exc
    bind_contract = {
        **bind_contract,
        "contained_home_mount": combined_home,
    }
    qualified_record = strict_json(
        ev["records/qualified-output-probe.json"], "qualified-output probe"
    )
    if set(qualified_record) != {
        "schema",
        "version",
        "status",
        "recorded_date_utc",
        "governance_commit",
        "authority",
        "claim_boundary",
    }:
        fail("qualified-output probe keys differ")
    if (
        qualified_record["schema"] != "waferqeq.m4-run002-q4-qualified-output-probe-v1"
        or type(qualified_record["version"]) is not int
        or qualified_record["version"] != 1
        or qualified_record["status"]
        != "repository-root-write-persisted-inside-container"
        or not gate._qualification_timestamp(qualified_record["recorded_date_utc"])
        or qualified_record["recorded_date_utc"] != mount_record["recorded_date_utc"]
        or qualified_record["governance_commit"] != GOVERNANCE_COMMIT
        or not gate._typed_equal(
            qualified_record["authority"],
            {
                "compiler_authorized": False,
                "simulator_or_runtime_authorized": False,
                "timing_or_outcome_access_authorized": False,
                "physical_wse3_authorized": False,
            },
        )
        or qualified_record["claim_boundary"]
        != "Compiler-free repository-root persistence probe only."
    ):
        fail("qualified-output probe contract differs")
    parity = strict_json(ev["records/host-parity.json"], "host parity")
    if set(parity) != {
        "schema",
        "version",
        "status",
        "governance_commit",
        "artifacts",
        "both_persisted_and_host_rehashed",
        "authority",
        "claim_boundary",
    }:
        fail("host parity keys differ")
    if (
        parity["schema"] != "waferqeq.m4-run002-q4-host-parity-v1"
        or type(parity["version"]) is not int
        or parity["version"] != 1
        or parity["status"] != "repository-root-host-rehash-passed"
        or parity["governance_commit"] != GOVERNANCE_COMMIT
        or parity["both_persisted_and_host_rehashed"] is not True
    ):
        fail("host parity schema or status differs")
    typed_equal(
        gate,
        parity["authority"],
        gate.EXPECTED_PREACTIVATION_AUTHORITY,
        "host parity authority",
    )
    if parity["claim_boundary"] != gate.PREACTIVATION_CLAIM_BOUNDARY:
        fail("host parity claim boundary differs")
    inside = mount_record["persistence_inside_container"]
    artifacts = parity["artifacts"]
    if type(inside) is not dict or set(inside) != {"qualified_output"}:
        fail("mount persistence-inside ledger differs")
    if type(artifacts) is not dict or set(artifacts) != {
        "qualified_output",
        "focused_tests_junit",
    }:
        fail("host parity artifact ledger differs")
    current = {
        "qualified_output": ev["records/qualified-output-probe.json"],
        "focused_tests_junit": junit,
    }
    path_roles = {
        "qualified_output": "qualified-output-probe",
        "focused_tests_junit": "focused-tests-junit",
    }
    persistence: dict[str, Any] = {}
    for name in ("qualified_output", "focused_tests_junit"):
        outer = artifacts[name]
        snap = current[name]
        expected_path = os.fspath(snap.path.relative_to(root))
        if name == "qualified_output":
            inner = inside[name]
            if type(inner) is not dict or set(inner) != {
                "path",
                "inside_bytes",
                "inside_sha256",
            }:
                fail("inside persistence shape differs: qualified_output")
            if inner != {
                "path": expected_path,
                "inside_bytes": snap.size,
                "inside_sha256": snap.sha256,
            }:
                fail("inside persistence evidence differs: qualified_output")
        if type(outer) is not dict or set(outer) != {
            "path",
            "inside_bytes",
            "inside_sha256",
            "host_bytes",
            "host_sha256",
            "persisted",
            "host_rehashed",
        }:
            fail(f"host parity artifact shape differs: {name}")
        if outer != {
            "path": expected_path,
            "inside_bytes": snap.size,
            "inside_sha256": snap.sha256,
            "host_bytes": snap.size,
            "host_sha256": snap.sha256,
            "persisted": True,
            "host_rehashed": True,
        }:
            fail(f"host parity artifact differs: {name}")
        persistence[name] = {
            "path_role": path_roles[name],
            "inside_bytes": snap.size,
            "inside_sha256": snap.sha256,
            "host_bytes": snap.size,
            "host_sha256": snap.sha256,
            "persisted": True,
            "host_rehashed": True,
        }
    mount_stdout = extract_result(ev["logs/mount-probe.stdout"], "mount-probe stdout")
    require_exact_result_stdout(
        ev["logs/mount-probe.stdout"], mount_stdout, "mount-probe"
    )
    if (
        mount_stdout.get("status") != "mount-probe-created"
        or mount_stdout.get("mount_record_bytes") != ev["records/mount-probe.json"].size
        or mount_stdout.get("mount_record_sha256")
        != ev["records/mount-probe.json"].sha256
        or mount_stdout.get("qualified_output_bytes")
        != current["qualified_output"].size
        or mount_stdout.get("qualified_output_sha256")
        != current["qualified_output"].sha256
        or "junit_bytes" in mount_stdout
        or "junit_sha256" in mount_stdout
        or mount_stdout.get("governance_commit") != GOVERNANCE_COMMIT
    ):
        fail("mount-probe stdout binding differs")
    census: dict[str, Any] = {}
    for phase in ("pre", "post"):
        record = strict_json(
            ev[f"records/process-census-{phase}.json"], f"{phase} census"
        )
        if set(record) != {
            "observed_date_utc",
            "observation_scope",
            "command",
            "relevant_process_count",
            "relevant_processes",
        }:
            fail(f"{phase} census shape differs")
        if (
            not gate._qualification_timestamp(record["observed_date_utc"])
            or record["observation_scope"] != gate.POINT_IN_TIME_PROCESS_SCOPE
            or record["command"] != "ps -ww -eo pid=,ppid=,args="
            or type(record["relevant_process_count"]) is not int
            or record["relevant_process_count"] != 0
            or record["relevant_processes"] != []
        ):
            fail(f"{phase} census is not exact zero-relevant-process evidence")
        census[phase] = record
    host_state_record = strict_json(
        ev["records/one-shot-state-host.json"], "host one-shot state"
    )
    if set(host_state_record) != {
        "schema",
        "version",
        "status",
        "governance_commit",
        "simulator_lock",
        "observations",
        "authority",
        "claim_boundary",
    }:
        fail("host one-shot state keys differ")
    if (
        host_state_record["schema"] != "waferqeq.m4-run002-q4-host-one-shot-state-v1"
        or type(host_state_record["version"]) is not int
        or host_state_record["version"] != 1
        or host_state_record["status"] != "host-one-shot-state-passed"
        or host_state_record["governance_commit"] != GOVERNANCE_COMMIT
        or not gate._typed_equal(
            host_state_record["simulator_lock"],
            {
                "path": "/tmp/waferqeq-wse3-fabric-simulator.lock",
                "held_exclusively": True,
            },
        )
    ):
        fail("host one-shot state custody or lock differs")
    typed_equal(
        gate,
        host_state_record["authority"],
        gate.EXPECTED_PREACTIVATION_AUTHORITY,
        "host one-shot authority",
    )
    if host_state_record["claim_boundary"] != gate.PREACTIVATION_CLAIM_BOUNDARY:
        fail("host one-shot claim boundary differs")
    observations = host_state_record["observations"]
    if type(observations) is not dict or set(observations) != {"pre", "post"}:
        fail("host one-shot observation phases differ")
    for phase in ("pre", "post"):
        state = observations[phase]
        if type(state) is not dict or set(state) != {
            "observed_date_utc",
            "observation_scope",
            "run001_claim",
            "run002_claim",
            "run002_results_root",
        }:
            fail(f"host one-shot {phase} shape differs")
        if (
            not gate._qualification_timestamp(state["observed_date_utc"])
            or state["observation_scope"] != gate.POINT_IN_TIME_FILESYSTEM_SCOPE
        ):
            fail(f"host one-shot {phase} timestamp or scope differs")
        typed_equal(
            gate,
            state["run001_claim"],
            gate.EXPECTED_RUN001_CLAIM,
            f"host one-shot {phase} run-001 claim",
        )
        typed_equal(
            gate,
            state["run002_claim"],
            gate.EXPECTED_RUN002_CLAIM_ABSENCE,
            f"host one-shot {phase} run-002 claim",
        )
        typed_equal(
            gate,
            state["run002_results_root"],
            gate.EXPECTED_RUN002_RESULTS_ABSENCE,
            f"host one-shot {phase} results root",
        )
    if not (
        host_machine_identity_evidence["record"]["observed_date_utc"]
        <= observations["pre"]["observed_date_utc"]
        <= mount_record["recorded_date_utc"]
        <= home_host_observed
        <= observations["post"]["observed_date_utc"]
    ):
        fail(
            "host machine identity, one-shot, mount, and home-control observations "
            "are inconsistent"
        )
    final_bind_contract = {
        **bind_contract,
        "repository_root_persistence": {
            **persistence,
            "both_persisted_and_host_rehashed": True,
        },
    }
    try:
        _evidence_relative, expected_control_path, expected_control_payload = (
            qualification_namespace_contract(gate)
        )
        gate._validate_container_bind_contract(
            final_bind_contract,
            junit.sha256,
            expected_control_path,
            expected_control_payload,
        )
    except ValueError as exc:
        raise Q4Error("final combined container-bind ledger differs") from exc
    return {
        "tests": tests,
        "junit_sha256": junit.sha256,
        "failure_replay": {
            "passed": True,
            "exit_status": 0,
            "stdout_bytes": replay_out.size,
            "stdout_sha256": replay_out.sha256,
            "stderr_sha256": ev["logs/failure-replay.stderr"].sha256,
            "result": replay_result,
        },
        "q4_attempt002_failure_closure_replay": {
            "passed": True,
            "exit_status": 0,
            "stdout_bytes": attempt002_out.size,
            "stdout_sha256": attempt002_out.sha256,
            "stderr_sha256": ev["logs/q4-attempt002-failure-replay.stderr"].sha256,
            "result": attempt002_result,
        },
        "q4_attempt003_failure_closure_replay": {
            "passed": True,
            "exit_status": 0,
            "stdout_bytes": attempt003_out.size,
            "stdout_sha256": attempt003_out.sha256,
            "stderr_sha256": ev["logs/q4-attempt003-failure-replay.stderr"].sha256,
            "result": attempt003_result,
        },
        "q4_attempt004_failure_closure_replay": {
            "passed": True,
            "exit_status": 0,
            "stdout_bytes": attempt004_out.size,
            "stdout_sha256": attempt004_out.sha256,
            "stderr_sha256": ev["logs/q4-attempt004-failure-replay.stderr"].sha256,
            "result": attempt004_result,
        },
        "q4_attempt005_failure_closure_replay": {
            "passed": True,
            "exit_status": 0,
            "stdout_bytes": attempt005_out.size,
            "stdout_sha256": attempt005_out.sha256,
            "stderr_sha256": ev["logs/q4-attempt005-failure-replay.stderr"].sha256,
            "result": attempt005_result,
        },
        "q4_attempt006_failure_closure_replay": {
            "passed": True,
            "exit_status": 0,
            "stdout_bytes": attempt006_out.size,
            "stdout_sha256": attempt006_out.sha256,
            "stderr_sha256": ev["logs/q4-attempt006-failure-replay.stderr"].sha256,
            "result": attempt006_result,
        },
        "host_oracle": host_oracle,
        "host_sha256": host_snap.sha256,
        "host_machine_identity_evidence": host_machine_identity_evidence,
        "inactive": {
            "rejected": True,
            "exit_status": 1,
            "error_contains": reason,
            "stdout_sha256": inactive_stdout.sha256,
            "stderr_sha256": inactive_stderr.sha256,
            "exit_status_sha256": ev["logs/inactive-gate.exit-status"].sha256,
        },
        "census": census,
        "one_shot_state": observations["post"],
        "container_bind_contract": final_bind_contract,
    }


def git_identity(root: Path) -> list[Snapshot]:
    git = real_directory(root / ".git", "Git metadata")
    head = snapshot(git / "HEAD")
    text = head.data.decode("ascii", errors="strict").strip()
    snaps = [head]
    if text == GOVERNANCE_COMMIT:
        fail("detached HEAD is forbidden for Q4 custody")
    elif text == "ref: refs/heads/agent/m4-sparse-multicast-v2":
        ref_name = text[5:]
        ref_path = git / ref_name
        try:
            ref = snapshot(ref_path)
            snaps.append(ref)
            actual = ref.data.decode("ascii", errors="strict").strip()
        except FileNotFoundError:
            packed = snapshot(git / "packed-refs")
            snaps.append(packed)
            values = [
                line.split(" ", 1)[0]
                for line in packed.data.decode("ascii", errors="strict").splitlines()
                if line.endswith(f" {ref_name}")
            ]
            if len(values) != 1:
                fail("packed G14 branch reference differs")
            actual = values[0]
    else:
        fail("repository HEAD is neither detached G14 nor a branch reference")
    if actual != GOVERNANCE_COMMIT:
        fail("repository HEAD differs from frozen G14")
    config = snapshot(git / "config")
    snaps.append(config)
    section = ""
    origins: list[str] = []
    for raw in config.data.decode("utf-8", errors="strict").splitlines():
        line = raw.strip()
        if line.startswith("[") and line.endswith("]"):
            section = line[1:-1]
        elif section == 'remote "origin"' and "=" in line:
            key, value = (item.strip() for item in line.split("=", 1))
            if key == "url":
                origins.append(value)
    if origins != ["https://github.com/eyupbasaran/wafer-qeq.git"]:
        fail("origin remote differs from frozen Git/bundle custody")
    return snaps


def observe_claim(gate: types.ModuleType) -> tuple[dict[str, Any], list[Snapshot]]:
    path = Path(gate.EXPECTED_RUN001_CLAIM["path"])
    before = os.lstat(path)
    if stat.S_ISLNK(before.st_mode) or not stat.S_ISDIR(before.st_mode):
        fail("run-001 claim is not a real directory")
    names = sorted(os.listdir(path))
    expected_names = [item["name"] for item in gate.EXPECTED_RUN001_CLAIM["members"]]
    if names != expected_names:
        fail("run-001 claim members differ")
    members: list[dict[str, Any]] = []
    snaps: list[Snapshot] = []
    for name in names:
        item = snapshot(path / name)
        snaps.append(item)
        members.append(
            {
                "name": name,
                "type": "regular",
                "symlink": False,
                "mode": f"{item.mode:04o}",
                "bytes": item.size,
                "sha256": item.sha256,
            }
        )
    after = os.lstat(path)
    if metadata_key(before) != metadata_key(after) or names != sorted(os.listdir(path)):
        fail("run-001 claim changed while observed")
    result = {
        "path": str(path),
        "present": True,
        "symlink": False,
        "mode": f"{stat.S_IMODE(after.st_mode):04o}",
        "members": members,
    }
    typed_equal(gate, result, gate.EXPECTED_RUN001_CLAIM, "run-001 claim")
    return result, snaps


def environment(gate: types.ModuleType) -> list[Snapshot]:
    expected = gate.EXPECTED_PREACTIVATION_ENVIRONMENT
    if os.uname().nodename != expected["hostname"]:
        fail("authorized hostname differs")
    for name in (
        "PYTHONHOME",
        "PYTHONSTARTUP",
        "PYTHONINSPECT",
        "PYTHONUSERBASE",
        "PYTHONOPTIMIZE",
        "PYTEST_ADDOPTS",
        "PYTEST_PLUGINS",
    ):
        if name in os.environ:
            fail(f"Python/pytest injection variable is set: {name}")
    if os.environ.get("PYTEST_DISABLE_PLUGIN_AUTOLOAD") != "1":
        fail("pytest plugin autoload is not disabled")
    if os.environ.get("PYTHONNOUSERSITE") != "1":
        fail("Python user site is not disabled")
    if os.environ.get("PYTHONDONTWRITEBYTECODE") != "1":
        fail("Python bytecode writes are not disabled")
    sdk = Path(expected["sdk_artifact_path"])
    digest, size, _mode = digest_large(sdk)
    if digest != expected["sdk_artifact_sha256"] or size <= 0:
        fail("SDK artifact identity differs")
    snaps: list[Snapshot] = []
    for name, digest_expected in expected["launcher_sha256"].items():
        actual_name = "sdk_debug_shell" if name == "sdk_debug_shell" else name
        item = snapshot(sdk.parent / actual_name)
        if item.sha256 != digest_expected or item.mode & 0o111 == 0:
            fail(f"SDK launcher differs: {name}")
        snaps.append(item)
    return snaps


def source_inputs(
    root: Path, gate: types.ModuleType, gate_snap: Snapshot
) -> tuple[dict[str, Any], dict[str, Snapshot]]:
    relatives = {
        "a3": gate.AMENDMENT_3_RELATIVE,
        "inactive": gate.RECEIPT_RELATIVE,
        "prior_active": gate.AMENDMENT_3_RECEIPT_RELATIVE,
        "prior_q6": gate.PRIOR_PREACTIVATION_RELATIVE,
        "activation_erratum": gate.ACTIVATION_RECEIPT_PROVENANCE_ERRATUM_RELATIVE,
        "q7_namespace_erratum": gate.Q7_QUALIFICATION_NAMESPACE_ERRATUM_RELATIVE,
        "endpoint_window_erratum": gate.ENDPOINT_AND_Q7_WINDOW_ERRATUM_RELATIVE,
        "post_activation_fixture_erratum": gate.POST_ACTIVATION_TEST_FIXTURE_ERRATUM_RELATIVE,
        "historical_g13_fixture": gate.HISTORICAL_G13_INACTIVE_REPAIR_FIXTURE_RELATIVE,
        "a2": gate.AMENDMENT_2_RECEIPT_RELATIVE,
        "closure": gate.FAILURE_CLOSURE_RELATIVE,
        "manifest": gate.ARCHIVE_MANIFEST_RELATIVE,
        "verifier_v1": gate.FAILURE_VERIFIER_V1_RELATIVE,
        "verifier_v2": gate.FAILURE_VERIFIER_V2_RELATIVE,
        "pe": gate.REPAIRED_PE_RELATIVE,
        "wrapper": gate.WRAPPER_RELATIVE,
        "addendum": gate.CONTAINER_BIND_REPAIR_ADDENDUM_RELATIVE,
        "q3closure": gate.Q3_ATTEMPT001_FAILURE_CLOSURE_RELATIVE,
        "q4closure": gate.Q4_ATTEMPT002_FAILURE_CLOSURE_RELATIVE,
        "q4verifier_v1": gate.Q4_ATTEMPT002_FAILURE_VERIFIER_V1_RELATIVE,
        "q4verifier_v2": gate.Q4_ATTEMPT002_FAILURE_VERIFIER_V2_RELATIVE,
        "q4attempt003closure": gate.Q4_ATTEMPT003_FAILURE_CLOSURE_RELATIVE,
        "q4attempt003verifier": gate.Q4_ATTEMPT003_FAILURE_VERIFIER_RELATIVE,
        "q4attempt004closure": gate.Q4_ATTEMPT004_FAILURE_CLOSURE_RELATIVE,
        "q4attempt004verifier": gate.Q4_ATTEMPT004_FAILURE_VERIFIER_RELATIVE,
        "q4attempt005closure": gate.Q4_ATTEMPT005_FAILURE_CLOSURE_RELATIVE,
        "q4attempt005verifier": gate.Q4_ATTEMPT005_FAILURE_VERIFIER_RELATIVE,
        "q4attempt006closure": gate.Q4_ATTEMPT006_FAILURE_CLOSURE_RELATIVE,
        "q4attempt006verifier": gate.Q4_ATTEMPT006_FAILURE_VERIFIER_RELATIVE,
        "mount_erratum": gate.MOUNT_DENIAL_SEMANTICS_ERRATUM_RELATIVE,
        "python_erratum": gate.PYTHON_ISOLATION_SEMANTICS_ERRATUM_RELATIVE,
        "home_erratum": gate.HOME_CONTAINMENT_SEMANTICS_ERRATUM_RELATIVE,
        "replay_erratum": gate.RUN001_REPLAY_ISOLATION_SEMANTICS_ERRATUM_RELATIVE,
        "machine_id_erratum": gate.CONTAINER_MACHINE_ID_SEMANTICS_ERRATUM_RELATIVE,
    }
    snaps = {name: snapshot(root / relative) for name, relative in relatives.items()}
    snaps["gate"] = gate_snap
    fixed = {
        "a3": gate.KNOWN_AMENDMENT_3_BINDING,
        "inactive": gate.KNOWN_INACTIVE_REPAIR_RECEIPT_BINDING,
        "prior_active": gate.KNOWN_PRIOR_ACTIVE_AMENDMENT_3_RECEIPT_BINDING,
        "prior_q6": gate.KNOWN_PRIOR_PREACTIVATION_BINDING,
        "activation_erratum": (
            gate.KNOWN_ACTIVATION_RECEIPT_PROVENANCE_ERRATUM_BINDING
        ),
        "q7_namespace_erratum": (gate.KNOWN_Q7_QUALIFICATION_NAMESPACE_ERRATUM_BINDING),
        "endpoint_window_erratum": (gate.KNOWN_ENDPOINT_AND_Q7_WINDOW_ERRATUM_BINDING),
        "post_activation_fixture_erratum": (gate.KNOWN_POST_ACTIVATION_TEST_FIXTURE_ERRATUM_BINDING),
        "historical_g13_fixture": (gate.KNOWN_HISTORICAL_G13_INACTIVE_REPAIR_FIXTURE_BINDING),
        "a2": gate.KNOWN_AMENDMENT_2_RECEIPT_BINDING,
        "closure": gate.KNOWN_FAILURE_CLOSURE_BINDING,
        "manifest": gate.KNOWN_ARCHIVE_MANIFEST_BINDING,
        "verifier_v1": gate.KNOWN_FAILURE_VERIFIER_V1_BINDING,
        "verifier_v2": gate.KNOWN_FAILURE_VERIFIER_V2_BINDING,
        "addendum": {
            "path": gate.CONTAINER_BIND_REPAIR_ADDENDUM_RELATIVE,
            "bytes": gate.CONTAINER_BIND_REPAIR_ADDENDUM_BYTES,
            "sha256": gate.CONTAINER_BIND_REPAIR_ADDENDUM_SHA256,
        },
        "q3closure": {
            "path": gate.Q3_ATTEMPT001_FAILURE_CLOSURE_RELATIVE,
            "bytes": gate.Q3_ATTEMPT001_FAILURE_CLOSURE_BYTES,
            "sha256": gate.Q3_ATTEMPT001_FAILURE_CLOSURE_SHA256,
        },
        "q4closure": {
            "path": gate.Q4_ATTEMPT002_FAILURE_CLOSURE_RELATIVE,
            "bytes": gate.Q4_ATTEMPT002_FAILURE_CLOSURE_BYTES,
            "sha256": gate.Q4_ATTEMPT002_FAILURE_CLOSURE_SHA256,
        },
        "q4verifier_v1": {
            "path": gate.Q4_ATTEMPT002_FAILURE_VERIFIER_V1_RELATIVE,
            "bytes": gate.Q4_ATTEMPT002_FAILURE_VERIFIER_V1_BYTES,
            "sha256": gate.Q4_ATTEMPT002_FAILURE_VERIFIER_V1_SHA256,
        },
        "q4verifier_v2": {
            "path": gate.Q4_ATTEMPT002_FAILURE_VERIFIER_V2_RELATIVE,
            "bytes": gate.Q4_ATTEMPT002_FAILURE_VERIFIER_V2_BYTES,
            "sha256": gate.Q4_ATTEMPT002_FAILURE_VERIFIER_V2_SHA256,
        },
        "q4attempt003closure": {
            "path": gate.Q4_ATTEMPT003_FAILURE_CLOSURE_RELATIVE,
            "bytes": gate.Q4_ATTEMPT003_FAILURE_CLOSURE_BYTES,
            "sha256": gate.Q4_ATTEMPT003_FAILURE_CLOSURE_SHA256,
        },
        "q4attempt003verifier": {
            "path": gate.Q4_ATTEMPT003_FAILURE_VERIFIER_RELATIVE,
            "bytes": gate.Q4_ATTEMPT003_FAILURE_VERIFIER_BYTES,
            "sha256": gate.Q4_ATTEMPT003_FAILURE_VERIFIER_SHA256,
        },
        "q4attempt004closure": {
            "path": gate.Q4_ATTEMPT004_FAILURE_CLOSURE_RELATIVE,
            "bytes": gate.Q4_ATTEMPT004_FAILURE_CLOSURE_BYTES,
            "sha256": gate.Q4_ATTEMPT004_FAILURE_CLOSURE_SHA256,
        },
        "q4attempt004verifier": {
            "path": gate.Q4_ATTEMPT004_FAILURE_VERIFIER_RELATIVE,
            "bytes": gate.Q4_ATTEMPT004_FAILURE_VERIFIER_BYTES,
            "sha256": gate.Q4_ATTEMPT004_FAILURE_VERIFIER_SHA256,
        },
        "q4attempt005closure": {
            "path": gate.Q4_ATTEMPT005_FAILURE_CLOSURE_RELATIVE,
            "bytes": gate.Q4_ATTEMPT005_FAILURE_CLOSURE_BYTES,
            "sha256": gate.Q4_ATTEMPT005_FAILURE_CLOSURE_SHA256,
        },
        "q4attempt005verifier": {
            "path": gate.Q4_ATTEMPT005_FAILURE_VERIFIER_RELATIVE,
            "bytes": gate.Q4_ATTEMPT005_FAILURE_VERIFIER_BYTES,
            "sha256": gate.Q4_ATTEMPT005_FAILURE_VERIFIER_SHA256,
        },
        "q4attempt006closure": {
            "path": gate.Q4_ATTEMPT006_FAILURE_CLOSURE_RELATIVE,
            "bytes": gate.Q4_ATTEMPT006_FAILURE_CLOSURE_BYTES,
            "sha256": gate.Q4_ATTEMPT006_FAILURE_CLOSURE_SHA256,
        },
        "q4attempt006verifier": {
            "path": gate.Q4_ATTEMPT006_FAILURE_VERIFIER_RELATIVE,
            "bytes": gate.Q4_ATTEMPT006_FAILURE_VERIFIER_BYTES,
            "sha256": gate.Q4_ATTEMPT006_FAILURE_VERIFIER_SHA256,
        },
        "mount_erratum": {
            "path": gate.MOUNT_DENIAL_SEMANTICS_ERRATUM_RELATIVE,
            "bytes": gate.MOUNT_DENIAL_SEMANTICS_ERRATUM_BYTES,
            "sha256": gate.MOUNT_DENIAL_SEMANTICS_ERRATUM_SHA256,
        },
        "python_erratum": {
            "path": gate.PYTHON_ISOLATION_SEMANTICS_ERRATUM_RELATIVE,
            "bytes": gate.PYTHON_ISOLATION_SEMANTICS_ERRATUM_BYTES,
            "sha256": gate.PYTHON_ISOLATION_SEMANTICS_ERRATUM_SHA256,
        },
        "home_erratum": {
            "path": gate.HOME_CONTAINMENT_SEMANTICS_ERRATUM_RELATIVE,
            "bytes": gate.HOME_CONTAINMENT_SEMANTICS_ERRATUM_BYTES,
            "sha256": gate.HOME_CONTAINMENT_SEMANTICS_ERRATUM_SHA256,
        },
        "replay_erratum": {
            "path": gate.RUN001_REPLAY_ISOLATION_SEMANTICS_ERRATUM_RELATIVE,
            "bytes": gate.RUN001_REPLAY_ISOLATION_SEMANTICS_ERRATUM_BYTES,
            "sha256": gate.RUN001_REPLAY_ISOLATION_SEMANTICS_ERRATUM_SHA256,
        },
        "machine_id_erratum": {
            "path": gate.CONTAINER_MACHINE_ID_SEMANTICS_ERRATUM_RELATIVE,
            "bytes": gate.CONTAINER_MACHINE_ID_SEMANTICS_ERRATUM_BYTES,
            "sha256": gate.CONTAINER_MACHINE_ID_SEMANTICS_ERRATUM_SHA256,
        },
    }
    for name, expected in fixed.items():
        item = snaps[name]
        if item.size != expected["bytes"] or item.sha256 != expected["sha256"]:
            fail(f"source identity differs: {name}")
    if (snaps["wrapper"].size, snaps["wrapper"].sha256) != (
        WRAPPER_BYTES,
        WRAPPER_SHA256,
    ):
        fail("G14 wrapper identity differs")
    receipt = strict_json(snaps["inactive"], "inactive receipt")
    try:
        gate._validate_receipt(receipt)
    except ValueError as exc:
        if str(exc) != "activation repair receipt is inactive":
            raise Q4Error("inactive receipt did not reach semantic rejection") from exc
    else:
        fail("inactive receipt unexpectedly activated")
    gate._validate_repaired_pe(gate_snapshot(gate, snaps["pe"]))
    external = snapshot(root.parent / gate.EXTERNAL_ARCHIVE_NAME)
    if (
        external.size != gate.EXTERNAL_ARCHIVE_BYTES
        or external.sha256 != gate.EXTERNAL_ARCHIVE_SHA256
    ):
        fail("external archive identity differs")
    gate_e = snapshot(root / gate.GATE_E_ARCHIVE_RELATIVE)
    if (
        gate_e.size != gate.GATE_E_ARCHIVE_BYTES
        or gate_e.sha256 != gate.GATE_E_ARCHIVE_SHA256
    ):
        fail("Gate-E archive identity differs")
    snaps["external"] = external
    snaps["gate_e"] = gate_e
    governance_test_expected = (
        (15433, "2f5617d9a520ccabc201658e37269f10d4cc1b529371ef5de0955551fec29568"),
        (70441, "008993024949364e14fb3186c819e12facab7faa42c8b544f776fdf47766ecd1"),
        (12496, "9289e4e0a8d2a6ca0da253693884f4f8b5853113c985d26eb22e43eb218d8a12"),
        (17082, "cd6800b53ca208b2ac1e3db13b1b998b28e171a74272cdcac3e337b215f57c05"),
        (7561, "27234a740d4cd1b3702fdd23ed9526b30345f4397d61dea90c03c839d0d5368d"),
        (19014, "392138b9baf4b2e30f1c3e792fd25fd20cd390070ad526a62d3b60e09cc2145e"),
        (9463, "2dda18a916be567abd68684786ca4e207e9831b5b1d8966a43c6a8052f237081"),
        (18873, "28e806466c02ee9ba2ba02bd4545892e434009f8ed0105da6b49154f772ca1cc"),
        (8435, "32e23eb20a6337b77a88c185ad339475b5c70c81a49f263195b1720cddc2b39e"),
        (17810, "a6fedf06e1d02b2defb757ddb8aaee05d8f02c6fc265f3673d52929f49add8de"),
        (9113, "53253ee53857c7626a84f01121d121708bcf5c6e5f4f9381cf016a7938c392a5"),
        (15582, "2309edddc93ee32ee6dcf6231cbd23550a1ec5bc30b8566c1626f58be4e0f3ce"),
        (7228, "23866390c894c129b499765be6cc12773aba4a020f0da59f1421fc44d34eb547"),
        (5016, "bfbad4d4205947a0502fcd1ee030601a21c57efa1a6bad73ba4e829b7883d509"),
        (5845, "7e48270246fb69628ab0ae31aedf9caa6a56ab3653a0706c832486d3ff9c99fb"),
        (48046, "4d2fcc96d3dc6d2dd6bd7dc6b62a6bd8e57c358ccfd053eb266d26165e16d059"),
    )
    tests: list[Snapshot] = []
    for index, (relative, expected) in enumerate(
        zip(gate.GOVERNANCE_TEST_RELATIVES, governance_test_expected, strict=True)
    ):
        item = snapshot(root / relative)
        if (item.size, item.sha256) != expected:
            fail(f"G14 governance-test identity differs: {relative}")
        tests.append(item)
        snaps[f"governance_test_{index}"] = item
    for index, relative in enumerate(gate.EXPECTED_FOCUSED_MODULES):
        snaps[f"focused_{index}"] = snapshot(root / relative)
    for key, relative in {
        "manifest_sha256": "data/generated/lammps-reaxff-cho105-exact-v1/manifest.json",
        "arrays_sha256": "data/generated/lammps-reaxff-cho105-exact-v1/arrays.npz",
        "source_evidence_sha256": "data/generated/lammps-reaxff-cho105-exact-v1/source-evidence.npz",
    }.items():
        item = snapshot(root / relative)
        if item.sha256 != gate.EXPECTED_DATASET_INPUTS[key]:
            fail(f"dataset identity differs: {key}")
        snaps[f"dataset_{key}"] = item

    def binding(item: Snapshot, relative: str) -> dict[str, Any]:
        return {"path": relative, "sha256": item.sha256, "bytes": item.size}

    inputs = {
        "amendment_3": binding(snaps["a3"], gate.AMENDMENT_3_RELATIVE),
        "historical_inactive_amendment3": (
            gate.EXPECTED_HISTORICAL_INACTIVE_AMENDMENT3_PROVENANCE
        ),
        "inactive_activation_repair_receipt": (
            gate.KNOWN_INACTIVE_REPAIR_RECEIPT_BINDING
        ),
        "prior_active_amendment_3_receipt": binding(
            snaps["prior_active"],
            gate.AMENDMENT_3_RECEIPT_RELATIVE,
        ),
        "activation_receipt_provenance_erratum": binding(
            snaps["activation_erratum"],
            gate.ACTIVATION_RECEIPT_PROVENANCE_ERRATUM_RELATIVE,
        ),
        "q7_qualification_namespace_erratum": binding(
            snaps["q7_namespace_erratum"],
            gate.Q7_QUALIFICATION_NAMESPACE_ERRATUM_RELATIVE,
        ),
        "endpoint_and_q7_window_erratum": binding(
            snaps["endpoint_window_erratum"],
            gate.ENDPOINT_AND_Q7_WINDOW_ERRATUM_RELATIVE,
        ),
        "post_activation_test_fixture_erratum": binding(
            snaps["post_activation_fixture_erratum"],
            gate.POST_ACTIVATION_TEST_FIXTURE_ERRATUM_RELATIVE,
        ),
        "historical_g13_inactive_activation_repair_fixture": binding(
            snaps["historical_g13_fixture"],
            gate.HISTORICAL_G13_INACTIVE_REPAIR_FIXTURE_RELATIVE,
        ),
        "amendment_2_receipt": binding(snaps["a2"], gate.AMENDMENT_2_RECEIPT_RELATIVE),
        "run001_failure_closure": binding(
            snaps["closure"], gate.FAILURE_CLOSURE_RELATIVE
        ),
        "run001_archive_manifest": binding(
            snaps["manifest"], gate.ARCHIVE_MANIFEST_RELATIVE
        ),
        "external_run001_archive": gate.KNOWN_EXTERNAL_ARCHIVE_BINDING,
        "gate_e_archive": gate.KNOWN_GATE_E_ARCHIVE_BINDING,
        "run001_failure_verifier_v1": binding(
            snaps["verifier_v1"], gate.FAILURE_VERIFIER_V1_RELATIVE
        ),
        "run001_failure_verifier_v2": binding(
            snaps["verifier_v2"], gate.FAILURE_VERIFIER_V2_RELATIVE
        ),
        "governance_tests": [
            binding(item, relative)
            for item, relative in zip(
                tests, gate.GOVERNANCE_TEST_RELATIVES, strict=True
            )
        ],
        "repaired_pe": gate.KNOWN_REPAIRED_PE_BINDING,
        "activation_gate": binding(gate_snap, gate.GATE_RELATIVE),
        "wrapper": binding(snaps["wrapper"], gate.WRAPPER_RELATIVE),
        "container_bind_repair_addendum": binding(
            snaps["addendum"], gate.CONTAINER_BIND_REPAIR_ADDENDUM_RELATIVE
        ),
        "q3_attempt001_failure_closure": binding(
            snaps["q3closure"], gate.Q3_ATTEMPT001_FAILURE_CLOSURE_RELATIVE
        ),
        "q4_attempt002_failure_closure": binding(
            snaps["q4closure"],
            gate.Q4_ATTEMPT002_FAILURE_CLOSURE_RELATIVE,
        ),
        "q4_attempt002_failure_verifier_v1": binding(
            snaps["q4verifier_v1"],
            gate.Q4_ATTEMPT002_FAILURE_VERIFIER_V1_RELATIVE,
        ),
        "q4_attempt002_failure_verifier_v2": binding(
            snaps["q4verifier_v2"],
            gate.Q4_ATTEMPT002_FAILURE_VERIFIER_V2_RELATIVE,
        ),
        "q4_attempt003_failure_closure": binding(
            snaps["q4attempt003closure"],
            gate.Q4_ATTEMPT003_FAILURE_CLOSURE_RELATIVE,
        ),
        "q4_attempt003_failure_verifier": binding(
            snaps["q4attempt003verifier"],
            gate.Q4_ATTEMPT003_FAILURE_VERIFIER_RELATIVE,
        ),
        "q4_attempt004_failure_closure": binding(
            snaps["q4attempt004closure"],
            gate.Q4_ATTEMPT004_FAILURE_CLOSURE_RELATIVE,
        ),
        "q4_attempt004_failure_verifier": binding(
            snaps["q4attempt004verifier"],
            gate.Q4_ATTEMPT004_FAILURE_VERIFIER_RELATIVE,
        ),
        "q4_attempt005_failure_closure": binding(
            snaps["q4attempt005closure"],
            gate.Q4_ATTEMPT005_FAILURE_CLOSURE_RELATIVE,
        ),
        "q4_attempt005_failure_verifier": binding(
            snaps["q4attempt005verifier"],
            gate.Q4_ATTEMPT005_FAILURE_VERIFIER_RELATIVE,
        ),
        "q4_attempt006_failure_closure": binding(
            snaps["q4attempt006closure"],
            gate.Q4_ATTEMPT006_FAILURE_CLOSURE_RELATIVE,
        ),
        "q4_attempt006_failure_verifier": binding(
            snaps["q4attempt006verifier"],
            gate.Q4_ATTEMPT006_FAILURE_VERIFIER_RELATIVE,
        ),
        "mount_denial_semantics_erratum": binding(
            snaps["mount_erratum"],
            gate.MOUNT_DENIAL_SEMANTICS_ERRATUM_RELATIVE,
        ),
        "python_isolation_semantics_erratum": binding(
            snaps["python_erratum"],
            gate.PYTHON_ISOLATION_SEMANTICS_ERRATUM_RELATIVE,
        ),
        "home_containment_semantics_erratum": binding(
            snaps["home_erratum"],
            gate.HOME_CONTAINMENT_SEMANTICS_ERRATUM_RELATIVE,
        ),
        "run001_replay_isolation_semantics_erratum": binding(
            snaps["replay_erratum"],
            gate.RUN001_REPLAY_ISOLATION_SEMANTICS_ERRATUM_RELATIVE,
        ),
        "container_machine_id_semantics_erratum": binding(
            snaps["machine_id_erratum"],
            gate.CONTAINER_MACHINE_ID_SEMANTICS_ERRATUM_RELATIVE,
        ),
        "dataset": gate.EXPECTED_DATASET_INPUTS,
    }
    return inputs, snaps


def record_value(
    gate: types.ModuleType,
    observed: str,
    inputs: dict[str, Any],
    ledger: dict[str, Any],
    state: dict[str, Any],
) -> dict[str, Any]:
    return {
        "schema": "waferqeq.m4-sparse-multicast-run002-preactivation-qualification",
        "version": 7,
        "recorded_date_utc": observed,
        "status": "compiler-free-run002-preactivation-passed",
        "source": {
            "branch": "agent/m4-sparse-multicast-v2",
            "remote": "https://github.com/eyupbasaran/wafer-qeq.git",
            "private": True,
            "failure_closure_commit": gate.FAILURE_CLOSURE_COMMIT,
            "source_repair_commit": gate.SOURCE_REPAIR_COMMIT,
            "governance_commit": GOVERNANCE_COMMIT,
        },
        "execution_environment": gate.EXPECTED_PREACTIVATION_ENVIRONMENT,
        "inputs": inputs,
        "qualification": {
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
            "q4_attempt002_failure_closure_replay": ledger[
                "q4_attempt002_failure_closure_replay"
            ],
            "q4_attempt003_failure_closure_replay": ledger[
                "q4_attempt003_failure_closure_replay"
            ],
            "q4_attempt004_failure_closure_replay": ledger[
                "q4_attempt004_failure_closure_replay"
            ],
            "q4_attempt005_failure_closure_replay": ledger[
                "q4_attempt005_failure_closure_replay"
            ],
            "q4_attempt006_failure_closure_replay": ledger[
                "q4_attempt006_failure_closure_replay"
            ],
            "external_run001_archive_verified": True,
            "gate_e_archive_verified": True,
            "repaired_pe_proof": gate.REPAIRED_PE_PROOF,
            "inactive_activation_gate": ledger["inactive"],
            "host_oracle": ledger["host_oracle"],
            "host_only_sha256": ledger["host_sha256"],
            "qualification_namespace": QUALIFICATION_NAMESPACE,
            "host_machine_identity_evidence": ledger["host_machine_identity_evidence"],
            "one_shot_state": state,
            "live_process_census": {
                "pattern_classes": gate.EXPECTED_PROCESS_PATTERN_CLASSES,
                "pre": ledger["census"]["pre"],
                "post": ledger["census"]["post"],
                "both_zero_relevant_processes": True,
            },
            "container_bind_contract": ledger["container_bind_contract"],
        },
        "authority": gate.EXPECTED_PREACTIVATION_AUTHORITY,
        "pre_activation_observations": gate.EXPECTED_PRE_ACTIVATION_OBSERVATIONS,
        "claim_boundary": gate.PREACTIVATION_CLAIM_BOUNDARY,
    }


def validate_candidate(
    gate: types.ModuleType,
    record: dict[str, Any],
    rendered: bytes,
    output: Path,
    src: Mapping[str, Snapshot],
) -> None:
    memory = gate._Snapshot(
        path=output,
        data=rendered,
        sha256=hashlib.sha256(rendered).hexdigest(),
        size=len(rendered),
    )
    parsed = gate._strict_json(memory, "Q7 candidate")
    if not gate._typed_equal(parsed, record) or canonical(parsed) != rendered:
        fail("Q4 candidate is not canonical and round-trip exact")
    try:
        actual = gate._validate_preactivation(
            parsed,
            amendment_snapshot=gate_snapshot(gate, src["a3"]),
            amendment_2_snapshot=gate_snapshot(gate, src["a2"]),
            closure_snapshot=gate_snapshot(gate, src["closure"]),
            archive_manifest_snapshot=gate_snapshot(gate, src["manifest"]),
            external_archive_snapshot=gate_snapshot(gate, src["external"]),
            gate_e_archive_snapshot=gate_snapshot(gate, src["gate_e"]),
            failure_verifier_v1_snapshot=gate_snapshot(gate, src["verifier_v1"]),
            failure_verifier_v2_snapshot=gate_snapshot(gate, src["verifier_v2"]),
            governance_test_snapshots=[
                gate_snapshot(gate, src[f"governance_test_{index}"])
                for index in range(len(gate.GOVERNANCE_TEST_RELATIVES))
            ],
            repaired_pe_snapshot=gate_snapshot(gate, src["pe"]),
            gate_snapshot=gate_snapshot(gate, src["gate"]),
            wrapper_snapshot=gate_snapshot(gate, src["wrapper"]),
            container_bind_repair_addendum_snapshot=gate_snapshot(
                gate, src["addendum"]
            ),
            q3_attempt001_failure_closure_snapshot=gate_snapshot(
                gate, src["q3closure"]
            ),
            q4_attempt002_failure_closure_snapshot=gate_snapshot(
                gate, src["q4closure"]
            ),
            q4_attempt002_failure_verifier_v1_snapshot=gate_snapshot(
                gate, src["q4verifier_v1"]
            ),
            q4_attempt002_failure_verifier_v2_snapshot=gate_snapshot(
                gate, src["q4verifier_v2"]
            ),
            q4_attempt003_failure_closure_snapshot=gate_snapshot(
                gate, src["q4attempt003closure"]
            ),
            q4_attempt003_failure_verifier_snapshot=gate_snapshot(
                gate, src["q4attempt003verifier"]
            ),
            q4_attempt004_failure_closure_snapshot=gate_snapshot(
                gate, src["q4attempt004closure"]
            ),
            q4_attempt004_failure_verifier_snapshot=gate_snapshot(
                gate, src["q4attempt004verifier"]
            ),
            q4_attempt005_failure_closure_snapshot=gate_snapshot(
                gate, src["q4attempt005closure"]
            ),
            q4_attempt005_failure_verifier_snapshot=gate_snapshot(
                gate, src["q4attempt005verifier"]
            ),
            q4_attempt006_failure_closure_snapshot=gate_snapshot(
                gate, src["q4attempt006closure"]
            ),
            q4_attempt006_failure_verifier_snapshot=gate_snapshot(
                gate, src["q4attempt006verifier"]
            ),
            mount_denial_semantics_erratum_snapshot=gate_snapshot(
                gate, src["mount_erratum"]
            ),
            python_isolation_semantics_erratum_snapshot=gate_snapshot(
                gate, src["python_erratum"]
            ),
            home_containment_semantics_erratum_snapshot=gate_snapshot(
                gate, src["home_erratum"]
            ),
            run001_replay_isolation_semantics_erratum_snapshot=gate_snapshot(
                gate, src["replay_erratum"]
            ),
            container_machine_id_semantics_erratum_snapshot=gate_snapshot(
                gate, src["machine_id_erratum"]
            ),
            prior_active_amendment_3_receipt_snapshot=gate_snapshot(
                gate, src["prior_active"]
            ),
            activation_receipt_provenance_erratum_snapshot=gate_snapshot(
                gate, src["activation_erratum"]
            ),
            q7_qualification_namespace_erratum_snapshot=gate_snapshot(
                gate, src["q7_namespace_erratum"]
            ),
            endpoint_and_q7_window_erratum_snapshot=gate_snapshot(
                gate, src["endpoint_window_erratum"]
            ),
            post_activation_test_fixture_erratum_snapshot=gate_snapshot(
                gate, src["post_activation_fixture_erratum"]
            ),
            historical_g13_inactive_repair_fixture_snapshot=gate_snapshot(
                gate, src["historical_g13_fixture"]
            ),
        )
    except Exception as exc:
        raise Q4Error("activation gate rejected Q7 candidate") from exc
    if actual != GOVERNANCE_COMMIT:
        fail("activation gate returned a different governance commit")


def run_build(args: argparse.Namespace) -> int:
    require_isolated_python()
    validate_governance_constants()
    if args.governance_commit != GOVERNANCE_COMMIT:
        fail("build governance commit differs from frozen G14")
    root = frozen_repository_root(args.repo_root)
    evidence_root = real_directory(args.evidence_root, "evidence root")
    if evidence_root != root / EVIDENCE_RELATIVE:
        fail("evidence root differs from the frozen Q7 path")
    raw_host_machine = (
        args.host_machine_identity_evidence
        if args.host_machine_identity_evidence.is_absolute()
        else root / args.host_machine_identity_evidence
    )
    host_machine_path = Path(os.path.abspath(os.fspath(raw_host_machine)))
    expected_host_machine_path = (
        evidence_root / "records" / "host-machine-identity.json"
    )
    if host_machine_path != expected_host_machine_path:
        fail("host machine-identity CLI path differs from frozen evidence path")
    assert_real_parents(
        host_machine_path,
        evidence_root,
        "host machine-identity evidence",
    )
    if Path.cwd().resolve(strict=True) != root:
        fail("build working directory must be the repository root")
    raw_output = args.output if args.output.is_absolute() else root / args.output
    output = Path(os.path.abspath(os.fspath(raw_output)))
    if output != root / OUTPUT_RELATIVE:
        fail("output path differs from frozen Q4 v7 path")
    assert_real_parents(output, root, "Q4 v7 output")
    must_be_absent(output, "Q4 v7 output")
    gate, gate_snap = load_gate(root)
    observed = timestamp(gate)
    git_snaps = git_identity(root)
    environment_snaps = environment(gate)
    ev = collect_evidence(evidence_root)
    if ev["records/host-machine-identity.json"].path != host_machine_path:
        fail("authenticated host machine-identity evidence path differs from CLI")
    if Path(__file__).resolve(strict=True) != ev[f"launch/{BUILDER_NAME}"].path.resolve(
        strict=True
    ):
        fail("builder is not executing from the authenticated evidence launch path")
    inputs, src = source_inputs(root, gate, gate_snap)
    ledger = validate_evidence(
        gate,
        ev,
        root,
    )
    validate_host_machine_identity_chronology(
        ledger["host_machine_identity_evidence"],
        observed,
    )
    state = ledger["one_shot_state"]
    _inside_claim, claim_snaps = observe_claim(gate)
    record = record_value(gate, observed, inputs, ledger, state)
    rendered = canonical(record)
    validate_candidate(gate, record, rendered, output, src)
    tracked = [
        *git_snaps,
        *environment_snaps,
        *claim_snaps,
        *ev.values(),
        *src.values(),
    ]
    ensure_unchanged(tracked)
    environment(gate)
    _inside_claim_before, _ = observe_claim(gate)
    must_be_absent(output, "Q4 v7 output")
    created = write_new(output, rendered, "Q4 v7 record")
    parsed = strict_json(created, "created Q4 v7")
    if not gate._typed_equal(parsed, record) or canonical(parsed) != rendered:
        fail("created Q4 v7 canonical round trip differs")
    validate_candidate(gate, parsed, rendered, output, src)
    ensure_unchanged(tracked)
    environment(gate)
    _inside_claim_after, _ = observe_claim(gate)
    summary = {
        "status": "created",
        "path": os.fspath(OUTPUT_RELATIVE),
        "bytes": created.size,
        "sha256": created.sha256,
        "governance_commit": GOVERNANCE_COMMIT,
        "governance_tree": GOVERNANCE_TREE,
        "governance_bundle_name": GOVERNANCE_BUNDLE_NAME,
        "governance_bundle_bytes": GOVERNANCE_BUNDLE_BYTES,
        "governance_bundle_sha256": GOVERNANCE_BUNDLE_SHA256,
        "tests": FOCUSED_TEST_COUNT,
        "compiler_invoked": False,
        "simulator_or_runtime_invoked": False,
        "physical_wse3_invoked": False,
    }
    sys.stdout.buffer.write(b"RESULT_JSON=" + canonical(summary))
    return 0


def parse_args(argv: Sequence[str]) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="mode", required=True)
    probe = sub.add_parser("probe", help="create compiler-free mount evidence")
    probe.add_argument("--repo-root", required=True, type=Path)
    probe.add_argument("--evidence-root", required=True, type=Path)
    probe.add_argument("--external-archive", required=True, type=Path)
    probe.add_argument("--run001-claim", required=True, type=Path)
    probe.add_argument("--sdk-directory", required=True, type=Path)
    probe.add_argument("--unbound-control", required=True, type=Path)
    probe.add_argument("--governance-commit", required=True)
    build = sub.add_parser("build", help="strictly verify evidence and create Q4")
    build.add_argument("--repo-root", required=True, type=Path)
    build.add_argument("--evidence-root", required=True, type=Path)
    build.add_argument("--output", required=True, type=Path)
    build.add_argument(
        "--host-machine-identity-evidence",
        required=True,
        type=Path,
    )
    build.add_argument("--governance-commit", required=True)
    return parser.parse_args(argv)


def main(argv: Sequence[str] | None = None) -> int:
    args = parse_args(sys.argv[1:] if argv is None else argv)
    if args.mode == "probe":
        return run_probe(args)
    if args.mode == "build":
        return run_build(args)
    fail("unknown builder mode")


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except (Q4Error, OSError, KeyError, TypeError, ValueError) as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        raise SystemExit(1)
