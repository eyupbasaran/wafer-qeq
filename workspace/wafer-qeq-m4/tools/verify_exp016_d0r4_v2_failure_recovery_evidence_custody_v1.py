"""Verify the retained D0R4 v2 failure-recovery evidence custody package.

This verifier is read-only and compiler-free.  It authenticates the five
vendored payloads, their nonadvancing custody record, and their semantic
cross-bindings.  When supplied, it also validates the external recovery tar
as byte-exact canonical USTAR, hashes the non-authoritative raw quarantine tar
and three Git bundles, and checks the eventual annotated release-tag custody.

It never invokes a compiler, simulator, runtime, or WSE workload and cannot
promote the consumed D0R4 v2 attempt.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import stat
import subprocess
import sys
import tarfile
from pathlib import Path, PurePosixPath, PureWindowsPath
from types import ModuleType
from typing import Final

REPOSITORY_ROOT: Final = Path(__file__).resolve().parents[1]
EVIDENCE_RELATIVE_ROOT: Final = Path(
    "evidence/experiment016-d0r4-v2-failure-recovery-run-001-20260802"
)
CUSTODY_RELATIVE_PATH: Final = EVIDENCE_RELATIVE_ROOT / "CUSTODY.json"
ARTIFACTS_RELATIVE_PATH: Final = EVIDENCE_RELATIVE_ROOT / "ARTIFACTS.sha256"
SCHEMA_RELATIVE_PATH: Final = Path(
    "provenance/d0r4/exp016-d0r4-v2-failure-recovery-evidence-custody-schema-v1.json"
)
OFFLINE_RELATIVE_PATH: Final = (
    EVIDENCE_RELATIVE_ROOT / "closure-inputs/verification-offline.json"
)
SAME_HOST_RELATIVE_PATH: Final = (
    EVIDENCE_RELATIVE_ROOT / "closure-inputs/verification-same-host.json"
)
CLOSURE_NAME: Final = (
    "exp016-d0r4-target-compile-v2-run-001-failure-closure-repair-v1.json"
)
CLOSURE_RELATIVE_PATH: Final = EVIDENCE_RELATIVE_ROOT / "closure" / CLOSURE_NAME
CLOSURE_SIDECAR_RELATIVE_PATH: Final = CLOSURE_RELATIVE_PATH.with_name(
    f"{CLOSURE_NAME}.sha256"
)
RECOVERY_ARCHIVE_NAME: Final = (
    "exp016-d0r4-target-compile-v2-run-001-failure-recovery-seal-v1.tar"
)
RECOVERY_ARCHIVE_REMOTE_PATH: Final = (
    "/home/ubuntu/wafer-qeq-evidence-archives/"
    "exp016-d0r4-target-compile-v2-run-001-failure-recovery-seal-v1/"
    f"{RECOVERY_ARCHIVE_NAME}"
)
RECOVERY_MANIFEST_NAME: Final = (
    "exp016-d0r4-target-compile-v2-run-001-failure-recovery-seal-v1.manifest.json"
)
RECOVERY_MANIFEST_RELATIVE_PATH: Final = (
    EVIDENCE_RELATIVE_ROOT / "recovery-seal" / RECOVERY_MANIFEST_NAME
)
QUARANTINE_INVENTORY_RELATIVE_PATH: Final = Path(
    "provenance/d0r4/failure-repair-v1/evidence-inputs/campaign-raw-inventory-v1.json"
)
QUARANTINE_INVENTORY_SHA256: Final = (
    "669dc0b39484106caf3e452b7509ed1565e6453c09c12ef15c071dac08cbd4dd"
)
QUARANTINE_INVENTORY_SIZE: Final = 11_946

CUSTODY_SHA256: Final = (
    "050e9820d065b2295152c146d32fe4d7ddfa659f16f38349e1c727a38ff6dda3"
)
CUSTODY_SIZE: Final = 5_871
ARTIFACTS_SHA256: Final = (
    "c7f4669244d9e0c840c7aea02e3863d2ce1f41de9883c2e989756bc46b4ce4b0"
)
ARTIFACTS_SIZE: Final = 991
SCHEMA_SHA256: Final = (
    "4104186d37ebf8da43f8889d5224567c452a0a191bb5220f1e8610f6a0880750"
)
SCHEMA_SIZE: Final = 6_522

PAYLOAD_IDENTITIES: Final = (
    {
        "path": OFFLINE_RELATIVE_PATH.as_posix(),
        "sha256": "43f803fe3d67ff4cef68be84b105ba1309335dedf8134f292592e3c8deebfcab",
        "size_bytes": 2_799,
    },
    {
        "path": SAME_HOST_RELATIVE_PATH.as_posix(),
        "sha256": "ce5a315af03f40c0f142824528e3f033ed606596051e6c51cb99d5f8bc06e983",
        "size_bytes": 3_158,
    },
    {
        "path": CLOSURE_RELATIVE_PATH.as_posix(),
        "sha256": "52921363dac44cfe23e64aed67d8307139549d8b904b904de766ce6c9bae8b9c",
        "size_bytes": 4_689,
    },
    {
        "path": CLOSURE_SIDECAR_RELATIVE_PATH.as_posix(),
        "sha256": "6578416cafe94eaebe97d49a8694027a115a5fedec3a91e4251714bdaf164e07",
        "size_bytes": 135,
    },
    {
        "path": RECOVERY_MANIFEST_RELATIVE_PATH.as_posix(),
        "sha256": "5dacf68a0907293c82feb495be3c77453d72352cef0f7b158616d949ba9bd99e",
        "size_bytes": 46_523,
    },
)

AUTHORITY: Final = {
    "advances_to_f0": False,
    "chemistry_claim": False,
    "compiler_observation_authenticated": False,
    "eligible_for_f0_closure": False,
    "execution": False,
    "output_custody_authenticated": False,
    "performance_claim": False,
    "runtime_launch": False,
    "simulator_launch": False,
    "target_compile_established": False,
    "trusted_compile": False,
    "wse_launch": False,
}
ORIGINAL_SOURCE: Final = {
    "commit": "6505b9e32a3d93d36a2d0bf220ff047d4af10a34",
    "tag": "private-d0r4-exp016-target-source-v2",
    "tag_object": "f38d09275ea9faabf38bad6df7d98d1f23a13b2c",
    "tree": "d5fb587196f57ddd5c1d1d6b9f9cb8b9b92f8124",
}
REPAIR_SOURCE: Final = {
    "commit": "3fe3cf7385a0a6e066465144ebb939e0a34ac5a9",
    "origin": "https://github.com/eyupbasaran/wafer-qeq.git",
    "parent": "6505b9e32a3d93d36a2d0bf220ff047d4af10a34",
    "tag": "private-d0r4-exp016-failure-closure-repair-v1",
    "tag_object": "3bd76a989b427cbab166c8e1f2ba3d714c3f5945",
    "tree": "b7ed301c2d99127d7480c813cdeaf50697cd86ce",
}
RECOVERY_ARCHIVE_IDENTITY: Final = {
    "path": RECOVERY_ARCHIVE_NAME,
    "sha256": "0d8f0e5ccef902dc69bd75dd4f8e89b846960169a78fef27bc71adc33fa10138",
    "size_bytes": 1_853_440,
}
RAW_ARCHIVE_IDENTITY: Final = {
    "path": "campaign-raw-nonauthoritative-v1.tar",
    "sha256": "f8a11b521addee2fb423b15a4e98de803bf14cb4515e51c243034d4269599350",
    "size_bytes": 952_320,
}
BUNDLE_IDENTITIES: Final = {
    "repair_bundle": {
        "commit": "3fe3cf7385a0a6e066465144ebb939e0a34ac5a9",
        "path": "wafer-qeq-d0r4-failure-closure-repair-v1-3fe3cf73.bundle",
        "sha256": "a1b6679dd0208e916900659c29024a07ff55256c2e0cccde2ed2677f1f732d46",
        "size_bytes": 3_189_769,
        "tag": "private-d0r4-exp016-failure-closure-repair-v1",
        "tag_object": "3bd76a989b427cbab166c8e1f2ba3d714c3f5945",
        "tree": "b7ed301c2d99127d7480c813cdeaf50697cd86ce",
    },
    "target_source_v1_bundle": {
        "commit": "97c23abc41634bedcbcaea1c17d8842ea04a4200",
        "path": "wafer-qeq-d0r4-target-source-v1-97c23abc.bundle",
        "sha256": "d4525a4dbd3c9961236d884ef014cfb4f430b3308136e862ae51f31912b8dfe3",
        "size_bytes": 2_948_429,
        "superseded": True,
        "tag": "private-d0r4-exp016-target-source-v1",
        "tag_object": "9e074d378144848719869cbbb82e72cf2662c52e",
        "tree": "00332b8312a7b14c11a0a2ebb30932a9c4585340",
    },
    "target_source_v2_bundle": {
        "commit": "6505b9e32a3d93d36a2d0bf220ff047d4af10a34",
        "path": "wafer-qeq-d0r4-target-source-v2-6505b9e3.bundle",
        "sha256": "44eeaae331e86d991afdfbe2cf77b8ed2e108fb167708c9c650a168b84ce4b6c",
        "size_bytes": 3_151_753,
        "tag": "private-d0r4-exp016-target-source-v2",
        "tag_object": "f38d09275ea9faabf38bad6df7d98d1f23a13b2c",
        "tree": "d5fb587196f57ddd5c1d1d6b9f9cb8b9b92f8124",
    },
}

REPAIR_VERIFIER_RELATIVE_PATH: Final = Path(
    "tools/verify_exp016_d0r4_v2_failure_repair_v1.py"
)
REPAIR_VERIFIER_SHA256: Final = (
    "3f1594070e1b5d0aa8d736ffebb1ea5080f88bbe44d43dc8f60badacaaf09bba"
)
CLOSURE_BUILDER_RELATIVE_PATH: Final = Path(
    "tools/build_exp016_d0r4_v2_failure_closure_repair_v1.py"
)
CLOSURE_BUILDER_SHA256: Final = (
    "80243579552b208e4adbe29f50986dca6aabf0b471ed940538ae1f4784aad099"
)

RESULT_SCHEMA: Final = (
    "waferqeq.experiment016.d0r4-v2-failure-recovery-evidence-verification.v1"
)
RESULT_STATUS_PARTIAL: Final = (
    "verified-partial-d0r4-v2-failure-recovery-evidence-custody"
)
RESULT_STATUS_COMPLETE: Final = (
    "verified-complete-d0r4-v2-failure-recovery-evidence-custody"
)
CUSTODY_SCHEMA: Final = (
    "waferqeq.experiment016.d0r4-v2-failure-recovery-evidence-custody.v1"
)
CUSTODY_STATUS: Final = "retained-nonadvancing-d0r4-v2-failure-recovery-evidence"
MANIFEST_SCHEMA: Final = (
    "waferqeq.experiment016.d0r4-v2-failure-recovery-seal-manifest.v1"
)
MANIFEST_STATUS: Final = "sealed-quarantined-d0r4-v2-failure-only"
MANIFEST_PROFILE: Final = "waferqeq.d0r4-v2-failure-recovery-ustar.v1"
EXPECTED_MEMBER_COUNT: Final = 80
EXPECTED_CAMPAIGN_MEMBER_COUNT: Final = 63
EXPECTED_INPUT_COUNT: Final = 17
EXPECTED_UNSAFE_MEMBER_COUNT: Final = 18
UNSAFE_PREFIX: Final = "campaign/exp016-d0r4-target-compile-v2/run-001/source/out"

RELEASE_TAG: Final = "private-d0r4-exp016-failure-recovery-evidence-v1"
RELEASE_PARENT: Final = "3fe3cf7385a0a6e066465144ebb939e0a34ac5a9"
EXPECTED_ORIGIN: Final = "https://github.com/eyupbasaran/wafer-qeq.git"
TAGGER_NAME: Final = "Eyüp Başaran"
TAGGER_EMAIL: Final = "ebasaran21@ku.edu.tr"
TAGGER_IDENTITY: Final = f"{TAGGER_NAME} <{TAGGER_EMAIL}>"
TAG_NARRATIVE: Final = (
    "WaferQEq Experiment016 D0R4 v2 failure-recovery evidence custody v1"
)
EXPECTED_ADDED_PATHS: Final = tuple(
    sorted(
        (
            ARTIFACTS_RELATIVE_PATH.as_posix(),
            CUSTODY_RELATIVE_PATH.as_posix(),
            (EVIDENCE_RELATIVE_ROOT / "README.md").as_posix(),
            *(row["path"] for row in PAYLOAD_IDENTITIES),
            SCHEMA_RELATIVE_PATH.as_posix(),
            "tests/test_experiment016_d0r4_v2_failure_recovery_evidence_custody_v1.py",
            "tools/verify_exp016_d0r4_v2_failure_recovery_evidence_custody_v1.py",
        ),
        key=lambda value: value.encode("ascii"),
    )
)

MAX_JSON_BYTES: Final = 4 * 1024 * 1024
MAX_EXTERNAL_BYTES: Final = 8 * 1024 * 1024
HEX40: Final = re.compile(r"[0-9a-f]{40}")
HEX64: Final = re.compile(r"[0-9a-f]{64}")
GIT_EXECUTABLE: Final = (
    Path("C:/Program Files/Git/cmd/git.exe")
    if os.name == "nt"
    else Path("/usr/bin/git")
)
GIT_NULL_DEVICE: Final = "NUL" if os.name == "nt" else "/dev/null"
GIT_CONFIG_OVERRIDES: Final = (
    "--no-pager",
    "--no-replace-objects",
    "-c",
    f"core.hooksPath={GIT_NULL_DEVICE}",
    "-c",
    f"core.attributesFile={GIT_NULL_DEVICE}",
    "-c",
    f"core.excludesFile={GIT_NULL_DEVICE}",
    "-c",
    "core.fsmonitor=false",
    "-c",
    "core.untrackedCache=false",
    "-c",
    "core.preloadIndex=false",
    "-c",
    "credential.helper=",
    "-c",
    "submodule.recurse=false",
    "-c",
    "fetch.recurseSubmodules=false",
    "-c",
    "diff.external=",
    "-c",
    "diff.trustExitCode=false",
    "-c",
    "color.ui=false",
    "-c",
    "core.quotePath=true",
)


class EvidenceCustodyError(RuntimeError):
    """Raised when the retained evidence custody cannot be established."""


def _sha(payload: bytes) -> str:
    return hashlib.sha256(payload).hexdigest()


def canonical_json_bytes(value: object) -> bytes:
    return json.dumps(
        value,
        ensure_ascii=True,
        allow_nan=False,
        sort_keys=True,
        separators=(",", ":"),
    ).encode("ascii")


def _exact_json_value(value: object, expected: object) -> bool:
    if type(value) is not type(expected):
        return False
    if isinstance(expected, dict):
        return set(value) == set(expected) and all(
            _exact_json_value(value[key], expected[key]) for key in expected
        )
    if isinstance(expected, list):
        return len(value) == len(expected) and all(
            _exact_json_value(observed, wanted)
            for observed, wanted in zip(value, expected, strict=True)
        )
    return value == expected


def _strict_json(payload: bytes, *, context: str) -> object:
    def pairs(items: list[tuple[str, object]]) -> dict[str, object]:
        result: dict[str, object] = {}
        for key, value in items:
            if key in result:
                raise ValueError(f"duplicate key {key!r}")
            result[key] = value
        return result

    try:
        return json.loads(
            payload.decode("ascii"),
            object_pairs_hook=pairs,
            parse_constant=lambda token: (_ for _ in ()).throw(
                ValueError(f"non-finite token {token}")
            ),
        )
    except (UnicodeDecodeError, ValueError, json.JSONDecodeError) as error:
        raise EvidenceCustodyError(f"{context} is not strict ASCII JSON") from error


def _fingerprint(value: os.stat_result) -> tuple[int, ...]:
    return (
        value.st_dev,
        value.st_ino,
        value.st_mode,
        value.st_uid,
        value.st_gid,
        value.st_nlink,
        value.st_size,
        value.st_mtime_ns,
        value.st_ctime_ns,
    )


def _open_stable_regular(path: Path, *, maximum: int) -> tuple[int, os.stat_result]:
    try:
        before = path.lstat()
        if not stat.S_ISREG(before.st_mode) or stat.S_ISLNK(before.st_mode):
            raise EvidenceCustodyError(f"unsafe file type: {path}")
        if before.st_nlink != 1 or before.st_size < 0 or before.st_size > maximum:
            raise EvidenceCustodyError(f"unsafe file custody: {path}")
        descriptor = os.open(
            path,
            os.O_RDONLY
            | getattr(os, "O_CLOEXEC", 0)
            | getattr(os, "O_NOFOLLOW", 0)
            | getattr(os, "O_BINARY", 0),
        )
        opened = os.fstat(descriptor)
    except OSError as error:
        raise EvidenceCustodyError(f"cannot open stable file: {path}") from error
    if _fingerprint(before) != _fingerprint(opened):
        os.close(descriptor)
        raise EvidenceCustodyError(f"file raced before open: {path}")
    return descriptor, before


def _finish_stable_file(path: Path, descriptor: int, before: os.stat_result) -> None:
    try:
        opened_after = os.fstat(descriptor)
        after = path.lstat()
    except OSError as error:
        raise EvidenceCustodyError(f"cannot close stable custody: {path}") from error
    if not (_fingerprint(before) == _fingerprint(opened_after) == _fingerprint(after)):
        raise EvidenceCustodyError(f"file changed during read: {path}")


def _read_stable_file(
    path: Path,
    *,
    maximum: int,
    expected_sha256: str | None = None,
    expected_size: int | None = None,
) -> tuple[bytes, dict[str, object]]:
    descriptor, before = _open_stable_regular(path, maximum=maximum)
    chunks: list[bytes] = []
    total = 0
    try:
        while True:
            chunk = os.read(descriptor, min(1024 * 1024, maximum + 1 - total))
            if not chunk:
                break
            total += len(chunk)
            if total > maximum:
                raise EvidenceCustodyError(f"file exceeds bound: {path}")
            chunks.append(chunk)
        _finish_stable_file(path, descriptor, before)
    finally:
        os.close(descriptor)
    payload = b"".join(chunks)
    digest = _sha(payload)
    if expected_sha256 is not None and digest != expected_sha256:
        raise EvidenceCustodyError(f"file digest differs: {path}")
    if expected_size is not None and len(payload) != expected_size:
        raise EvidenceCustodyError(f"file size differs: {path}")
    return payload, {
        "path": path.as_posix(),
        "sha256": digest,
        "size_bytes": len(payload),
    }


def _stream_identity(
    path: Path,
    *,
    expected_sha256: str,
    expected_size: int,
) -> dict[str, object]:
    descriptor, before = _open_stable_regular(path, maximum=MAX_EXTERNAL_BYTES)
    digest = hashlib.sha256()
    total = 0
    try:
        while True:
            chunk = os.read(descriptor, 1024 * 1024)
            if not chunk:
                break
            digest.update(chunk)
            total += len(chunk)
            if total > MAX_EXTERNAL_BYTES:
                raise EvidenceCustodyError(f"external file exceeds bound: {path}")
        _finish_stable_file(path, descriptor, before)
    finally:
        os.close(descriptor)
    if digest.hexdigest() != expected_sha256 or total != expected_size:
        raise EvidenceCustodyError(f"external file identity differs: {path}")
    return {
        "checked": True,
        "sha256": digest.hexdigest(),
        "size_bytes": total,
    }


def _load_authenticated_module(
    repository_root: Path,
    relative_path: Path,
    *,
    expected_sha256: str,
    name: str,
) -> ModuleType:
    payload, _identity = _read_stable_file(
        repository_root / relative_path,
        maximum=2 * 1024 * 1024,
        expected_sha256=expected_sha256,
    )
    module = ModuleType(name)
    module.__file__ = str(repository_root / relative_path)
    try:
        code = compile(payload, str(repository_root / relative_path), "exec")
        exec(code, module.__dict__)  # noqa: S102 - digest-pinned stable-read bytes
    except Exception as error:
        raise EvidenceCustodyError(
            f"cannot load authenticated control: {relative_path}"
        ) from error
    return module


def _artifact_manifest_bytes() -> bytes:
    return "".join(
        f"{row['sha256']}  {row['path']}\n" for row in PAYLOAD_IDENTITIES
    ).encode("ascii")


def _validate_custody_impl(value: object) -> dict[str, object]:
    expected_keys = {
        "artifact_manifest",
        "authority",
        "campaign",
        "committed_payloads",
        "external_artifacts",
        "original_source",
        "relationships",
        "repair_source",
        "result",
        "schema",
        "status",
        "verification_scope",
        "version",
    }
    if not isinstance(value, dict) or set(value) != expected_keys:
        raise EvidenceCustodyError("custody record root differs")
    if (
        value["schema"] != CUSTODY_SCHEMA
        or type(value["version"]) is not int
        or value["version"] != 1
        or value["status"] != CUSTODY_STATUS
        or not _exact_json_value(value["authority"], AUTHORITY)
        or not _exact_json_value(value["committed_payloads"], list(PAYLOAD_IDENTITIES))
        or not _exact_json_value(value["original_source"], ORIGINAL_SOURCE)
        or not _exact_json_value(value["repair_source"], REPAIR_SOURCE)
        or not _exact_json_value(
            value["artifact_manifest"],
            {
                "path": ARTIFACTS_RELATIVE_PATH.as_posix(),
                "payload_count": len(PAYLOAD_IDENTITIES),
                "sha256": ARTIFACTS_SHA256,
                "size_bytes": ARTIFACTS_SIZE,
            },
        )
    ):
        raise EvidenceCustodyError("custody record identity differs")
    campaign = value["campaign"]
    if not _exact_json_value(
        campaign,
        {
            "claim_sha256": (
                "a7f21de0bbcb0f6f1f17f978c8aee633f1d73e643499c80f80cabc29e1495f8b"
            ),
            "consumed": True,
            "failure": {
                "code": "file-writable-by-others",
                "failing_path": (
                    "/home/ubuntu/wafer-qeq-evidence/"
                    "exp016-d0r4-target-compile-v2/run-001/source/out/out.json"
                ),
                "step": "identity",
            },
            "receipt_sha256": (
                "6cc24139b58166ddb1e1600b77cb9b9d60487338168ea3621ed002a98681d5f3"
            ),
            "remote_root": (
                "/home/ubuntu/wafer-qeq-evidence/exp016-d0r4-target-compile-v2/run-001"
            ),
            "rerun_permitted": False,
            "run_name": "run-001",
            "sidecar_sha256": (
                "73a96b21f865e5e9393434743ebd17d6b77dd31b140ef1c23fa95017b0b38af3"
            ),
        },
    ):
        raise EvidenceCustodyError("campaign custody differs")
    external = value["external_artifacts"]
    if not isinstance(external, dict) or set(external) != {
        "raw_quarantine_archive",
        "recovery_archive",
        "repair_bundle",
        "target_source_v1_bundle",
        "target_source_v2_bundle",
    }:
        raise EvidenceCustodyError("external artifact custody differs")
    expected_external = {
        "raw_quarantine_archive": {
            "authority": "non-authoritative-emergency-preservation-only",
            "optional_verification": True,
            **RAW_ARCHIVE_IDENTITY,
            "vendored": False,
        },
        "recovery_archive": {
            "format": "canonical-ustar",
            "member_count": EXPECTED_MEMBER_COUNT,
            **RECOVERY_ARCHIVE_IDENTITY,
            "required_for_full_archive_verification": True,
            "vendored": False,
        },
        **{
            role: {**expected, "vendored": False}
            for role, expected in BUNDLE_IDENTITIES.items()
        },
    }
    if not _exact_json_value(external, expected_external):
        raise EvidenceCustodyError("external artifact custody differs")
    if (
        not _exact_json_value(
            value["relationships"],
            {
                "artifact_manifest_exact": True,
                "closure_input_bindings_equal_manifest_input_bindings": True,
                "closure_sidecar_required": True,
                "closure_to_recovery_manifest_bound": True,
                "recovery_manifest_to_external_archive_bound": True,
                "verification_records_cross_bound": True,
            },
        )
        or not _exact_json_value(
            value["result"],
            {
                "closure_complete": True,
                "compiler_exit_status_recorded": 0,
                "compiler_observation_authenticated": False,
                "failure_only": True,
                "nonadvancing": True,
                "output_custody_authenticated": False,
                "recovery_archive_member_count": EXPECTED_MEMBER_COUNT,
                "status": "closed-quarantined-d0r4-v2-failure-only",
                "target_compile_established": False,
            },
        )
        or not _exact_json_value(
            value["verification_scope"],
            {
                "committed_payloads": "required-byte-and-semantic-validation",
                "external_bundles": "optional-byte-identity-validation",
                "external_raw_quarantine": "optional-byte-identity-only-nonauthoritative",
                "external_recovery_archive": (
                    "optional-full-streaming-canonical-ustar-validation"
                ),
                "git_tag_custody": (
                    "required-for-release-not-required-for-working-tree-qualification"
                ),
            },
        )
    ):
        raise EvidenceCustodyError("custody relationship declaration differs")
    return value


def _validate_custody(value: object) -> dict[str, object]:
    try:
        return _validate_custody_impl(value)
    except EvidenceCustodyError:
        raise
    except (KeyError, TypeError, ValueError, OverflowError, UnicodeError) as error:
        raise EvidenceCustodyError("malformed custody record") from error


def _canonical_relative_posix_path(value: object, *, context: str) -> str:
    if not isinstance(value, str) or not value:
        raise EvidenceCustodyError(f"{context} path differs")
    try:
        value.encode("ascii")
        candidate = PurePosixPath(value)
        windows_candidate = PureWindowsPath(value)
    except (UnicodeError, TypeError, ValueError) as error:
        raise EvidenceCustodyError(f"{context} path differs") from error
    windows_reserved = {"aux", "con", "nul", "prn"} | {
        f"{prefix}{number}" for prefix in ("com", "lpt") for number in range(1, 10)
    }
    windows_unsafe = any(
        part.endswith((" ", "."))
        or part.split(".", 1)[0].casefold() in windows_reserved
        or any(ord(character) < 32 or character in '<>:"|?*' for character in part)
        for part in candidate.parts
    )
    if (
        candidate.is_absolute()
        or bool(windows_candidate.drive)
        or windows_unsafe
        or candidate.as_posix() != value
        or any(part in {"", ".", ".."} for part in candidate.parts)
        or "\\" in value
        or "\x00" in value
    ):
        raise EvidenceCustodyError(f"{context} path differs")
    return value


def _validate_identity_binding(row: object, *, context: str) -> dict[str, object]:
    if not isinstance(row, dict) or set(row) != {"path", "sha256", "size_bytes"}:
        raise EvidenceCustodyError(f"{context} binding differs")
    _canonical_relative_posix_path(row["path"], context=context)
    if (
        not isinstance(row["sha256"], str)
        or HEX64.fullmatch(row["sha256"]) is None
        or type(row["size_bytes"]) is not int
        or row["size_bytes"] < 0
    ):
        raise EvidenceCustodyError(f"{context} binding differs")
    return row


def _validate_member_row(row: object) -> dict[str, object]:
    if not isinstance(row, dict):
        raise EvidenceCustodyError("recovery manifest member is not an object")
    member_type = row.get("type")
    if not isinstance(member_type, str) or member_type not in {
        "directory",
        "file",
    }:
        raise EvidenceCustodyError("recovery manifest member differs")
    expected_keys = (
        {"mode_octal", "path", "sha256", "size_bytes", "type"}
        if member_type == "file"
        else {"mode_octal", "path", "size_bytes", "type"}
    )
    if set(row) != expected_keys:
        raise EvidenceCustodyError("recovery manifest member differs")
    _canonical_relative_posix_path(row["path"], context="recovery member")
    if (
        not isinstance(row["mode_octal"], str)
        or re.fullmatch(r"0[0-7]{3}", row["mode_octal"]) is None
        or type(row["size_bytes"]) is not int
        or row["size_bytes"] < 0
    ):
        raise EvidenceCustodyError("recovery manifest member differs")
    if member_type == "directory" and row["size_bytes"] != 0:
        raise EvidenceCustodyError("recovery directory member has data")
    if member_type == "file" and (
        not isinstance(row["sha256"], str) or HEX64.fullmatch(row["sha256"]) is None
    ):
        raise EvidenceCustodyError("recovery file member identity differs")
    return row


def _validate_host_observation(
    row: object,
    campaign_member: dict[str, object],
) -> dict[str, object]:
    if not isinstance(row, dict) or set(row) != {
        "before_open_after_equal",
        "observations",
        "path",
    }:
        raise EvidenceCustodyError("recovery host observation differs")
    expected_path = str(campaign_member["path"])[len("campaign/") :]
    if (
        _canonical_relative_posix_path(row["path"], context="host observation")
        != expected_path
        or row["before_open_after_equal"] is not True
        or not isinstance(row["observations"], list)
        or len(row["observations"]) != 3
    ):
        raise EvidenceCustodyError("recovery host observation differs")
    triplet = row["observations"]
    expected_keys = {
        "device",
        "gid",
        "inode",
        "mode_octal",
        "nlink",
        "size_bytes",
        "uid",
    }
    for identity in triplet:
        if not isinstance(identity, dict) or set(identity) != expected_keys:
            raise EvidenceCustodyError("recovery host identity differs")
        if (
            any(
                type(identity[key]) is not int or identity[key] < 0
                for key in ("device", "gid", "inode", "nlink", "size_bytes", "uid")
            )
            or identity["inode"] == 0
            or identity["nlink"] == 0
            or not isinstance(identity["mode_octal"], str)
            or re.fullmatch(r"0[0-7]{3}", identity["mode_octal"]) is None
            or identity["mode_octal"] != campaign_member["mode_octal"]
        ):
            raise EvidenceCustodyError("recovery host identity differs")
        if campaign_member["type"] == "file":
            if (
                identity["size_bytes"] != campaign_member["size_bytes"]
                or identity["nlink"] != 1
            ):
                raise EvidenceCustodyError("recovery host file size differs")
        elif identity["nlink"] < 2:
            raise EvidenceCustodyError("recovery host directory identity differs")
    if triplet[0] != triplet[1] or triplet[1] != triplet[2]:
        raise EvidenceCustodyError("recovery host identity triplet differs")
    return row


def _validate_quarantine_inventory_impl(value: object) -> list[dict[str, object]]:
    if not isinstance(value, dict) or set(value) != {
        "archive_sha256",
        "archive_size_bytes",
        "authoritative_core_seal",
        "authority",
        "campaign_receipt_sha256",
        "label",
        "members",
        "schema",
    }:
        raise EvidenceCustodyError("quarantine inventory root differs")
    if (
        not _exact_json_value(value["archive_sha256"], RAW_ARCHIVE_IDENTITY["sha256"])
        or not _exact_json_value(
            value["archive_size_bytes"], RAW_ARCHIVE_IDENTITY["size_bytes"]
        )
        or value["authoritative_core_seal"] is not False
        or not _exact_json_value(
            value["authority"],
            {"compiler_observation": False, "target_compile_established": False},
        )
        or value["campaign_receipt_sha256"]
        != "6cc24139b58166ddb1e1600b77cb9b9d60487338168ea3621ed002a98681d5f3"
        or value["label"]
        != (
            "non-authoritative emergency preservation snapshot; not canonical "
            "closure evidence"
        )
        or value["schema"] != "waferqeq.exp016.d0r4-v2-raw-quarantine-snapshot.v1"
        or not isinstance(value["members"], list)
        or len(value["members"]) != EXPECTED_CAMPAIGN_MEMBER_COUNT
    ):
        raise EvidenceCustodyError("quarantine inventory identity differs")
    rows = [_validate_member_row(row) for row in value["members"]]
    paths = [str(row["path"]) for row in rows]
    if paths != sorted(paths, key=lambda text: text.encode("ascii")) or len(
        set(paths)
    ) != len(paths):
        raise EvidenceCustodyError("quarantine inventory path order differs")
    return rows


def _validate_quarantine_inventory(value: object) -> list[dict[str, object]]:
    try:
        return _validate_quarantine_inventory_impl(value)
    except EvidenceCustodyError:
        raise
    except (KeyError, TypeError, ValueError, OverflowError, UnicodeError) as error:
        raise EvidenceCustodyError("malformed quarantine inventory") from error


def _validate_recovery_manifest_impl(
    value: object,
    *,
    inventory_rows: list[dict[str, object]] | None = None,
) -> dict[str, object]:
    if not isinstance(value, dict) or set(value) != {
        "archive",
        "authority",
        "campaign_capture",
        "external_raw_quarantine",
        "input_bindings",
        "members",
        "profile",
        "schema",
        "status",
        "version",
    }:
        raise EvidenceCustodyError("recovery manifest root differs")
    archive = value["archive"]
    if (
        value["schema"] != MANIFEST_SCHEMA
        or type(value["version"]) is not int
        or value["version"] != 1
        or value["status"] != MANIFEST_STATUS
        or value["profile"] != MANIFEST_PROFILE
        or not _exact_json_value(value["authority"], AUTHORITY)
        or not isinstance(archive, dict)
        or set(archive) != {"path", "sha256", "size_bytes"}
        or not _exact_json_value(
            archive,
            {
                "path": RECOVERY_ARCHIVE_REMOTE_PATH,
                "sha256": RECOVERY_ARCHIVE_IDENTITY["sha256"],
                "size_bytes": RECOVERY_ARCHIVE_IDENTITY["size_bytes"],
            },
        )
        or not _exact_json_value(
            value["external_raw_quarantine"],
            {
                "archive_rehashed": True,
                "sha256": RAW_ARCHIVE_IDENTITY["sha256"],
                "size_bytes": RAW_ARCHIVE_IDENTITY["size_bytes"],
                "vendored_in_recovery_seal": False,
            },
        )
    ):
        raise EvidenceCustodyError("recovery manifest identity differs")
    bindings = value["input_bindings"]
    members = value["members"]
    if (
        not isinstance(bindings, list)
        or len(bindings) != EXPECTED_INPUT_COUNT
        or not isinstance(members, list)
        or len(members) != EXPECTED_MEMBER_COUNT
    ):
        raise EvidenceCustodyError("recovery manifest count differs")
    validated_bindings = [
        _validate_identity_binding(row, context="recovery input") for row in bindings
    ]
    binding_paths = [str(row["path"]) for row in validated_bindings]
    if binding_paths != sorted(
        binding_paths, key=lambda text: text.encode("ascii")
    ) or len(set(binding_paths)) != len(binding_paths):
        raise EvidenceCustodyError("recovery input binding order differs")
    validated = [_validate_member_row(row) for row in members]
    paths = [str(row["path"]) for row in validated]
    if paths != sorted(paths, key=lambda text: text.encode("ascii")) or len(
        set(paths)
    ) != len(paths):
        raise EvidenceCustodyError("recovery manifest path order differs")
    campaign_rows = [
        row for row in validated if str(row["path"]).startswith("campaign/")
    ]
    compact_rows = [
        row for row in validated if not str(row["path"]).startswith("campaign/")
    ]
    if (
        len(campaign_rows) != EXPECTED_CAMPAIGN_MEMBER_COUNT
        or len(compact_rows) != EXPECTED_INPUT_COUNT
    ):
        raise EvidenceCustodyError("recovery manifest partition differs")
    unsafe = [row for row in campaign_rows if int(str(row["mode_octal"]), 8) & 0o022]
    if len(unsafe) != EXPECTED_UNSAFE_MEMBER_COUNT or any(
        not (
            row["path"] == UNSAFE_PREFIX
            or str(row["path"]).startswith(f"{UNSAFE_PREFIX}/")
        )
        for row in unsafe
    ):
        raise EvidenceCustodyError("recovery unsafe-member boundary differs")
    expected_compact = [
        {
            "mode_octal": "0600",
            "path": row["path"],
            "sha256": row["sha256"],
            "size_bytes": row["size_bytes"],
            "type": "file",
        }
        for row in validated_bindings
    ]
    expected_compact.sort(key=lambda row: str(row["path"]).encode("ascii"))
    if compact_rows != expected_compact:
        raise EvidenceCustodyError("recovery compact-member bindings differ")
    capture = value["campaign_capture"]
    expected_capture_keys = {
        "host_identity_observations",
        "inventory_sha256",
        "member_count",
        "scan_count",
        "stable_direct_reads",
        "unsafe_member_count",
        "unsafe_member_prefix",
    }
    if (
        not isinstance(capture, dict)
        or set(capture) != expected_capture_keys
        or capture["inventory_sha256"] != QUARANTINE_INVENTORY_SHA256
        or type(capture["member_count"]) is not int
        or capture["member_count"] != EXPECTED_CAMPAIGN_MEMBER_COUNT
        or type(capture["scan_count"]) is not int
        or capture["scan_count"] != 3
        or capture["stable_direct_reads"] is not True
        or type(capture["unsafe_member_count"]) is not int
        or capture["unsafe_member_count"] != EXPECTED_UNSAFE_MEMBER_COUNT
        or capture["unsafe_member_prefix"]
        != "exp016-d0r4-target-compile-v2/run-001/source/out"
        or not isinstance(capture["host_identity_observations"], list)
        or len(capture["host_identity_observations"]) != EXPECTED_CAMPAIGN_MEMBER_COUNT
    ):
        raise EvidenceCustodyError("recovery campaign capture differs")
    for observation, campaign_member in zip(
        capture["host_identity_observations"], campaign_rows, strict=True
    ):
        _validate_host_observation(observation, campaign_member)
    if inventory_rows is not None:
        expected_inventory_rows = [
            {**row, "path": str(row["path"])[len("campaign/") :]}
            for row in campaign_rows
        ]
        if inventory_rows != expected_inventory_rows:
            raise EvidenceCustodyError("sealed quarantine inventory differs")
    return value


def _validate_recovery_manifest(
    value: object,
    *,
    inventory_rows: list[dict[str, object]] | None = None,
) -> dict[str, object]:
    try:
        return _validate_recovery_manifest_impl(
            value,
            inventory_rows=inventory_rows,
        )
    except EvidenceCustodyError:
        raise
    except (KeyError, TypeError, ValueError, OverflowError, UnicodeError) as error:
        raise EvidenceCustodyError("malformed recovery manifest") from error


def _validate_retained_cross_bindings_impl(
    repository_root: Path,
    offline: dict[str, object],
    same_host: dict[str, object],
    closure: dict[str, object],
    manifest: dict[str, object],
) -> None:
    same_host_tool_custody = same_host["repair_tool_custody"]
    if not isinstance(same_host_tool_custody, dict) or set(same_host_tool_custody) != {
        "controls",
        "repository",
    }:
        raise EvidenceCustodyError("same-host repair-tool custody differs")
    same_host_repository = same_host_tool_custody["repository"]
    if not isinstance(same_host_repository, dict):
        raise EvidenceCustodyError("same-host repair repository custody is absent")
    same_host_repair_source = {
        key: same_host_repository[key]
        for key in ("commit", "origin", "parent", "tag", "tag_object", "tree")
    }
    if (
        offline["repair_tool_custody"]["controls"] != same_host_tool_custody["controls"]
        or offline["original_source"] != same_host["original_source"]
        or closure["original_source"] != offline["original_source"]
        or same_host_repair_source != REPAIR_SOURCE
        or closure["repair_source"] != REPAIR_SOURCE
        or closure["closure_inputs"] != manifest["input_bindings"]
        or closure["recovery_seal"]["archive"] != manifest["archive"]
        or closure["recovery_seal"]["manifest"]
        != {
            "path": closure["recovery_seal"]["manifest"]["path"],
            "sha256": PAYLOAD_IDENTITIES[4]["sha256"],
            "size_bytes": PAYLOAD_IDENTITIES[4]["size_bytes"],
        }
    ):
        raise EvidenceCustodyError("retained artifact cross-binding differs")
    closure_inputs = closure["closure_inputs"]
    if (
        not isinstance(closure_inputs, list)
        or len(closure_inputs) != EXPECTED_INPUT_COUNT
    ):
        raise EvidenceCustodyError("failure closure input count differs")
    validated_inputs = [
        _validate_identity_binding(row, context="failure closure input")
        for row in closure_inputs
    ]
    input_paths = [str(row["path"]) for row in validated_inputs]
    if input_paths != sorted(input_paths, key=lambda text: text.encode("ascii")) or len(
        set(input_paths)
    ) != len(input_paths):
        raise EvidenceCustodyError("failure closure input order differs")
    by_input = {str(row["path"]): row for row in validated_inputs}
    if by_input.get("closure-inputs/verification-offline.json") != {
        "path": "closure-inputs/verification-offline.json",
        "sha256": PAYLOAD_IDENTITIES[0]["sha256"],
        "size_bytes": PAYLOAD_IDENTITIES[0]["size_bytes"],
    } or by_input.get("closure-inputs/verification-same-host.json") != {
        "path": "closure-inputs/verification-same-host.json",
        "sha256": PAYLOAD_IDENTITIES[1]["sha256"],
        "size_bytes": PAYLOAD_IDENTITIES[1]["size_bytes"],
    }:
        raise EvidenceCustodyError("retained verification binding differs")
    repair_tool_payload = canonical_json_bytes(same_host_tool_custody) + b"\n"
    if by_input.get("closure-inputs/repair-tool-custody.json") != {
        "path": "closure-inputs/repair-tool-custody.json",
        "sha256": _sha(repair_tool_payload),
        "size_bytes": len(repair_tool_payload),
    }:
        raise EvidenceCustodyError("sealed repair-tool custody differs")
    if by_input.get("closure-inputs/quarantine-inventory-v1.json") != {
        "path": "closure-inputs/quarantine-inventory-v1.json",
        "sha256": QUARANTINE_INVENTORY_SHA256,
        "size_bytes": QUARANTINE_INVENTORY_SIZE,
    }:
        raise EvidenceCustodyError("sealed quarantine inventory binding differs")
    controls = same_host_tool_custody["controls"]
    if not isinstance(controls, list) or len(controls) != 7:
        raise EvidenceCustodyError("same-host repair controls differ")
    control_paths: list[str] = []
    for control in controls:
        validated_control = _validate_identity_binding(
            control,
            context="same-host repair control",
        )
        control_path = str(validated_control["path"])
        control_paths.append(control_path)
        sealed_path = f"controls/{control_path}"
        if by_input.get(sealed_path) != {
            "path": sealed_path,
            "sha256": validated_control["sha256"],
            "size_bytes": validated_control["size_bytes"],
        }:
            raise EvidenceCustodyError(
                f"sealed control binding differs: {control_path}"
            )
        _read_stable_file(
            repository_root / Path(control_path),
            maximum=MAX_JSON_BYTES,
            expected_sha256=str(validated_control["sha256"]),
            expected_size=int(validated_control["size_bytes"]),
        )
    if len(set(control_paths)) != len(control_paths):
        raise EvidenceCustodyError("same-host repair control set differs")


def _validate_retained_cross_bindings(
    repository_root: Path,
    offline: dict[str, object],
    same_host: dict[str, object],
    closure: dict[str, object],
    manifest: dict[str, object],
) -> None:
    try:
        _validate_retained_cross_bindings_impl(
            repository_root,
            offline,
            same_host,
            closure,
            manifest,
        )
    except EvidenceCustodyError:
        raise
    except (KeyError, TypeError, ValueError, OverflowError, UnicodeError) as error:
        raise EvidenceCustodyError("malformed retained cross-binding") from error


def verify_committed_custody(repository_root: Path) -> dict[str, object]:
    custody_payload, custody_identity = _read_stable_file(
        repository_root / CUSTODY_RELATIVE_PATH,
        maximum=MAX_JSON_BYTES,
        expected_sha256=CUSTODY_SHA256,
        expected_size=CUSTODY_SIZE,
    )
    custody = _strict_json(custody_payload, context="custody record")
    if custody_payload != canonical_json_bytes(custody) + b"\n":
        raise EvidenceCustodyError("custody record is not canonical JSON+LF")
    _validate_custody(custody)
    schema_payload, schema_identity = _read_stable_file(
        repository_root / SCHEMA_RELATIVE_PATH,
        maximum=MAX_JSON_BYTES,
        expected_sha256=SCHEMA_SHA256,
        expected_size=SCHEMA_SIZE,
    )
    schema = _strict_json(schema_payload, context="custody schema")
    if schema_payload != canonical_json_bytes(schema) + b"\n":
        raise EvidenceCustodyError("custody schema is not canonical JSON+LF")
    inventory_payload, _inventory_identity = _read_stable_file(
        repository_root / QUARANTINE_INVENTORY_RELATIVE_PATH,
        maximum=MAX_JSON_BYTES,
        expected_sha256=QUARANTINE_INVENTORY_SHA256,
        expected_size=QUARANTINE_INVENTORY_SIZE,
    )
    inventory = _strict_json(inventory_payload, context="quarantine inventory")
    if inventory_payload != canonical_json_bytes(inventory) + b"\n":
        raise EvidenceCustodyError("quarantine inventory is not canonical JSON+LF")
    inventory_rows = _validate_quarantine_inventory(inventory)
    artifacts_payload, artifacts_identity = _read_stable_file(
        repository_root / ARTIFACTS_RELATIVE_PATH,
        maximum=64 * 1024,
        expected_sha256=ARTIFACTS_SHA256,
        expected_size=ARTIFACTS_SIZE,
    )
    if artifacts_payload != _artifact_manifest_bytes():
        raise EvidenceCustodyError("ARTIFACTS manifest differs")

    payloads: dict[str, bytes] = {}
    identities: list[dict[str, object]] = []
    for expected in PAYLOAD_IDENTITIES:
        relative = Path(str(expected["path"]))
        payload, identity = _read_stable_file(
            repository_root / relative,
            maximum=MAX_JSON_BYTES,
            expected_sha256=str(expected["sha256"]),
            expected_size=int(expected["size_bytes"]),
        )
        payloads[relative.as_posix()] = payload
        identities.append(
            {
                "path": relative.as_posix(),
                "sha256": identity["sha256"],
                "size_bytes": identity["size_bytes"],
            }
        )
    if identities != list(PAYLOAD_IDENTITIES):
        raise EvidenceCustodyError("committed payload identities differ")

    def parse_canonical(relative: Path, context: str) -> dict[str, object]:
        raw = payloads[relative.as_posix()]
        parsed = _strict_json(raw, context=context)
        if not isinstance(parsed, dict) or raw != canonical_json_bytes(parsed) + b"\n":
            raise EvidenceCustodyError(f"{context} is not canonical JSON+LF")
        return parsed

    offline = parse_canonical(OFFLINE_RELATIVE_PATH, "offline verification")
    same_host = parse_canonical(SAME_HOST_RELATIVE_PATH, "same-host verification")
    closure = parse_canonical(CLOSURE_RELATIVE_PATH, "failure closure")
    manifest = parse_canonical(RECOVERY_MANIFEST_RELATIVE_PATH, "recovery manifest")
    sidecar = payloads[CLOSURE_SIDECAR_RELATIVE_PATH.as_posix()]
    expected_sidecar = f"{PAYLOAD_IDENTITIES[2]['sha256']}  {CLOSURE_NAME}\n".encode(
        "ascii"
    )
    if sidecar != expected_sidecar:
        raise EvidenceCustodyError("failure closure sidecar differs")

    verifier = _load_authenticated_module(
        repository_root,
        REPAIR_VERIFIER_RELATIVE_PATH,
        expected_sha256=REPAIR_VERIFIER_SHA256,
        name="_waferqeq_d0r4_failure_repair_verifier_for_evidence_custody",
    )
    builder = _load_authenticated_module(
        repository_root,
        CLOSURE_BUILDER_RELATIVE_PATH,
        expected_sha256=CLOSURE_BUILDER_SHA256,
        name="_waferqeq_d0r4_failure_closure_builder_for_evidence_custody",
    )
    try:
        verifier.validate_verification_result(offline, same_host=False)
        verifier.validate_verification_result(same_host, same_host=True)
        builder.validate_closure_record(closure)
    except Exception as error:
        raise EvidenceCustodyError(
            "retained repair artifact semantics differ"
        ) from error
    _validate_recovery_manifest(manifest, inventory_rows=inventory_rows)
    _validate_retained_cross_bindings(
        repository_root,
        offline,
        same_host,
        closure,
        manifest,
    )
    return {
        "artifacts": {
            "path": ARTIFACTS_RELATIVE_PATH.as_posix(),
            "sha256": artifacts_identity["sha256"],
            "size_bytes": artifacts_identity["size_bytes"],
        },
        "closure": {
            "sha256": PAYLOAD_IDENTITIES[2]["sha256"],
            "sidecar_sha256": PAYLOAD_IDENTITIES[3]["sha256"],
            "status": closure["status"],
        },
        "custody": {
            "path": CUSTODY_RELATIVE_PATH.as_posix(),
            "sha256": custody_identity["sha256"],
            "size_bytes": custody_identity["size_bytes"],
        },
        "manifest": {
            "member_count": len(manifest["members"]),
            "sha256": PAYLOAD_IDENTITIES[4]["sha256"],
            "status": manifest["status"],
        },
        "payload_count": len(identities),
        "schema": {
            "path": SCHEMA_RELATIVE_PATH.as_posix(),
            "sha256": schema_identity["sha256"],
            "size_bytes": schema_identity["size_bytes"],
        },
        "verification_records": {
            "offline_sha256": PAYLOAD_IDENTITIES[0]["sha256"],
            "same_host_sha256": PAYLOAD_IDENTITIES[1]["sha256"],
            "status": offline["status"],
        },
    }


def _read_exact(stream: object, count: int, *, context: str) -> bytes:
    chunks: list[bytes] = []
    total = 0
    while total < count:
        chunk = stream.read(count - total)
        if not chunk:
            raise EvidenceCustodyError(f"truncated recovery archive {context}")
        chunks.append(chunk)
        total += len(chunk)
    return b"".join(chunks)


def _canonical_ustar_header(row: dict[str, object]) -> bytes:
    path = str(row["path"])
    is_directory = row["type"] == "directory"
    info = tarfile.TarInfo(path + ("/" if is_directory else ""))
    info.mode = int(str(row["mode_octal"]), 8)
    info.uid = 0
    info.gid = 0
    info.uname = ""
    info.gname = ""
    info.mtime = 0
    info.type = tarfile.DIRTYPE if is_directory else tarfile.REGTYPE
    info.size = 0 if is_directory else int(row["size_bytes"])
    try:
        return info.tobuf(
            format=tarfile.USTAR_FORMAT,
            encoding="ascii",
            errors="strict",
        )
    except (UnicodeError, ValueError) as error:
        raise EvidenceCustodyError("manifest member is not canonical USTAR") from error


def _validate_canonical_recovery_archive_impl(
    archive_path: Path,
    manifest: dict[str, object],
) -> dict[str, object]:
    """Stream-validate the exact external archive without extracting it."""

    descriptor, before = _open_stable_regular(
        archive_path,
        maximum=int(RECOVERY_ARCHIVE_IDENTITY["size_bytes"]),
    )
    raw_digest = hashlib.sha256()
    raw_size = 0
    try:
        while True:
            chunk = os.read(descriptor, 1024 * 1024)
            if not chunk:
                break
            raw_digest.update(chunk)
            raw_size += len(chunk)
        if (
            raw_digest.hexdigest() != RECOVERY_ARCHIVE_IDENTITY["sha256"]
            or raw_size != RECOVERY_ARCHIVE_IDENTITY["size_bytes"]
        ):
            raise EvidenceCustodyError("external recovery archive identity differs")
        os.lseek(descriptor, 0, os.SEEK_SET)
        consumed = 0
        duplicate = os.dup(descriptor)
        try:
            with os.fdopen(duplicate, "rb", closefd=True) as stream:
                duplicate = -1
                for row in manifest["members"]:
                    header = _read_exact(stream, 512, context="header")
                    consumed += 512
                    if header != _canonical_ustar_header(row):
                        raise EvidenceCustodyError(
                            f"noncanonical USTAR header: {row['path']}"
                        )
                    size = int(row["size_bytes"])
                    member_digest = hashlib.sha256()
                    remaining = size
                    while remaining:
                        chunk = _read_exact(
                            stream,
                            min(1024 * 1024, remaining),
                            context=f"member {row['path']}",
                        )
                        member_digest.update(chunk)
                        consumed += len(chunk)
                        remaining -= len(chunk)
                    padding_size = (-size) % 512
                    if padding_size:
                        padding = _read_exact(
                            stream,
                            padding_size,
                            context=f"padding {row['path']}",
                        )
                        consumed += padding_size
                        if padding != b"\0" * padding_size:
                            raise EvidenceCustodyError(
                                f"nonzero USTAR member padding: {row['path']}"
                            )
                    if (
                        row["type"] == "file"
                        and member_digest.hexdigest() != row["sha256"]
                    ):
                        raise EvidenceCustodyError(
                            f"recovery archive member digest differs: {row['path']}"
                        )
                member_end = consumed
                tail_size = 0
                while True:
                    tail = stream.read(1024 * 1024)
                    if not tail:
                        break
                    tail_size += len(tail)
                    if any(tail):
                        raise EvidenceCustodyError("recovery archive has nonzero tail")
                consumed += tail_size
        finally:
            if duplicate >= 0:
                os.close(duplicate)
        record_size = 20 * 512
        expected_size = (
            (member_end + 1024 + record_size - 1) // record_size
        ) * record_size
        expected_tail_size = expected_size - member_end
        if (
            consumed != raw_size
            or raw_size != expected_size
            or tail_size != expected_tail_size
        ):
            raise EvidenceCustodyError("recovery archive record padding differs")
        _finish_stable_file(archive_path, descriptor, before)
    finally:
        os.close(descriptor)
    return {
        "checked": True,
        "format": "canonical-ustar",
        "member_count": len(manifest["members"]),
        "sha256": raw_digest.hexdigest(),
        "size_bytes": raw_size,
    }


def validate_canonical_recovery_archive(
    archive_path: Path,
    manifest: dict[str, object],
) -> dict[str, object]:
    """Stream-validate the exact external archive without extracting it."""

    if not isinstance(archive_path, Path):
        raise EvidenceCustodyError("malformed recovery archive path")
    try:
        return _validate_canonical_recovery_archive_impl(archive_path, manifest)
    except EvidenceCustodyError:
        raise
    except (KeyError, TypeError, ValueError, OverflowError, UnicodeError) as error:
        raise EvidenceCustodyError("malformed recovery archive input") from error


def _git_environment() -> dict[str, str]:
    environment = {
        "GIT_ATTR_NOSYSTEM": "1",
        "GIT_ATTR_SOURCE": "HEAD",
        "GIT_CONFIG_GLOBAL": GIT_NULL_DEVICE,
        "GIT_CONFIG_NOSYSTEM": "1",
        "GIT_LITERAL_PATHSPECS": "1",
        "GIT_NO_REPLACE_OBJECTS": "1",
        "GIT_OPTIONAL_LOCKS": "0",
        "GIT_TERMINAL_PROMPT": "0",
        "LANG": "C",
        "LC_ALL": "C",
        "TZ": "UTC",
    }
    if os.name == "nt":
        environment.update(
            {
                "SYSTEMROOT": r"C:\Windows",
                "WINDIR": r"C:\Windows",
            }
        )
    return environment


def _git_executable_fingerprint() -> tuple[int, ...]:
    try:
        observed = GIT_EXECUTABLE.lstat()
    except OSError as error:
        raise EvidenceCustodyError("fixed Git executable is unavailable") from error
    if (
        not GIT_EXECUTABLE.is_absolute()
        or not stat.S_ISREG(observed.st_mode)
        or stat.S_ISLNK(observed.st_mode)
        or observed.st_size <= 0
        or (os.name != "nt" and observed.st_mode & 0o022 != 0)
    ):
        raise EvidenceCustodyError("fixed Git executable custody differs")
    return _fingerprint(observed)


def _git_bytes(repository_root: Path, *arguments: str) -> bytes:
    executable_before = _git_executable_fingerprint()
    try:
        root = repository_root.resolve(strict=True)
        process = subprocess.run(
            [
                str(GIT_EXECUTABLE),
                *GIT_CONFIG_OVERRIDES,
                "-C",
                str(root),
                *arguments,
            ],
            stdin=subprocess.DEVNULL,
            stdout=subprocess.PIPE,
            stderr=subprocess.DEVNULL,
            check=False,
            timeout=15,
            env=_git_environment(),
            shell=False,
            close_fds=True,
            creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
        )
    except (OSError, subprocess.TimeoutExpired) as error:
        raise EvidenceCustodyError("Git custody command failed") from error
    if executable_before != _git_executable_fingerprint():
        raise EvidenceCustodyError("fixed Git executable changed during command")
    if process.returncode != 0:
        raise EvidenceCustodyError("Git custody command rejected the checkout")
    return process.stdout


def _git_text(repository_root: Path, *arguments: str) -> str:
    payload = _git_bytes(repository_root, *arguments)
    if b"\r" in payload or b"\0" in payload:
        raise EvidenceCustodyError("Git custody text is not canonical LF text")
    try:
        return payload.decode("utf-8")
    except UnicodeDecodeError as error:
        raise EvidenceCustodyError("Git custody output is not UTF-8") from error


def _git_local_config_entries(repository_root: Path) -> dict[str, list[str]]:
    payload = _git_bytes(
        repository_root,
        "config",
        "--local",
        "--no-includes",
        "--null",
        "--list",
    )
    if b"\r" in payload or not payload.endswith(b"\0"):
        raise EvidenceCustodyError("local Git configuration is not canonical")
    entries: dict[str, list[str]] = {}
    try:
        for record in payload[:-1].split(b"\0"):
            key_bytes, separator, value_bytes = record.partition(b"\n")
            if separator != b"\n" or not key_bytes or b"\n" in key_bytes:
                raise EvidenceCustodyError("local Git configuration differs")
            key = key_bytes.decode("ascii").casefold()
            value = value_bytes.decode("utf-8")
            entries.setdefault(key, []).append(value)
    except (UnicodeDecodeError, ValueError) as error:
        raise EvidenceCustodyError("local Git configuration differs") from error
    dangerous = {
        key
        for key in entries
        if key.startswith(("filter.", "include.", "includeif.", "tag."))
        or key
        in {
            "core.fsmonitor",
            "core.hookspath",
            "diff.external",
            "extensions.worktreeconfig",
            "interactive.difffilter",
        }
        or (key.startswith("diff.") and key.endswith((".command", ".textconv")))
    }
    if dangerous:
        raise EvidenceCustodyError("executable or tag-affecting Git config exists")
    if entries.get("user.name") != [TAGGER_NAME] or entries.get("user.email") != [
        TAGGER_EMAIL
    ]:
        raise EvidenceCustodyError("prospective release tagger identity differs")
    return entries


def _validate_git_attribute_safety(repository_root: Path) -> None:
    common_text = _git_text(
        repository_root,
        "rev-parse",
        "--path-format=absolute",
        "--git-common-dir",
    )
    attributes_text = _git_text(
        repository_root,
        "rev-parse",
        "--path-format=absolute",
        "--git-path",
        "info/attributes",
    )
    if not common_text.endswith("\n") or not attributes_text.endswith("\n"):
        raise EvidenceCustodyError("Git attribute path output differs")
    common = Path(common_text[:-1]).resolve(strict=True)
    attributes = Path(attributes_text[:-1])
    expected = common / "info" / "attributes"
    if not attributes.is_absolute() or os.path.normcase(
        str(attributes.resolve(strict=False))
    ) != os.path.normcase(str(expected.resolve(strict=False))):
        raise EvidenceCustodyError("Git info attributes path differs")
    try:
        attributes.lstat()
    except FileNotFoundError:
        return
    except OSError as error:
        raise EvidenceCustodyError("cannot inspect Git info attributes") from error
    raise EvidenceCustodyError("Git info attributes must be absent")


def _normal_index_debug(path: str, output: str) -> bool:
    return (
        re.fullmatch(
            re.escape(path)
            + r"\n  ctime: [0-9]+:[0-9]+"
            + r"\n  mtime: [0-9]+:[0-9]+"
            + r"\n  dev: [0-9]+\tino: [0-9]+"
            + r"\n  uid: [0-9]+\tgid: [0-9]+"
            + r"\n  size: [0-9]+\tflags: 0\n",
            output,
        )
        is not None
    )


def _release_file_identities(repository_root: Path) -> list[dict[str, object]]:
    identities: list[dict[str, object]] = []
    for path in EXPECTED_ADDED_PATHS:
        tree_row = _git_text(
            repository_root,
            "ls-tree",
            "--full-tree",
            "HEAD",
            "--",
            path,
        )
        match = re.fullmatch(
            rf"100644 blob ([0-9a-f]{{40}})\t{re.escape(path)}\n",
            tree_row,
        )
        if match is None:
            raise EvidenceCustodyError(f"release HEAD blob differs: {path}")
        object_id = match.group(1)
        blob = _git_bytes(repository_root, "cat-file", "blob", object_id)
        blob_object_id = hashlib.sha1(
            b"blob " + str(len(blob)).encode("ascii") + b"\0" + blob,
            usedforsecurity=False,
        ).hexdigest()
        live, _live_identity = _read_stable_file(
            repository_root / Path(path),
            maximum=MAX_JSON_BYTES,
        )
        if (
            blob_object_id != object_id
            or live != blob
            or b"\r" in blob
            or b"\0" in blob
        ):
            raise EvidenceCustodyError(f"release live bytes differ from HEAD: {path}")
        expected_stage = f"H 100644 {object_id} 0\t{path}\n"
        if (
            _git_text(
                repository_root,
                "ls-files",
                "-v",
                "--stage",
                "--",
                path,
            )
            != expected_stage
            or _git_text(
                repository_root,
                "ls-files",
                "-f",
                "--stage",
                "--",
                path,
            )
            != expected_stage
            or not _normal_index_debug(
                path,
                _git_text(
                    repository_root,
                    "ls-files",
                    "--debug",
                    "--",
                    path,
                ),
            )
        ):
            raise EvidenceCustodyError(f"release index flags differ: {path}")
        identities.append(
            {
                "path": path,
                "sha256": _sha(blob),
                "size_bytes": len(blob),
            }
        )
    return identities


def release_tag_message(file_identities: list[dict[str, object]]) -> str:
    if not isinstance(file_identities, list) or any(
        not isinstance(row, dict) for row in file_identities
    ):
        raise EvidenceCustodyError("release-tag file identities differ")
    paths = [str(row.get("path")) for row in file_identities]
    if paths != list(EXPECTED_ADDED_PATHS):
        raise EvidenceCustodyError("release-tag file set differs")
    for row in file_identities:
        if (
            set(row) != {"path", "sha256", "size_bytes"}
            or not isinstance(row["sha256"], str)
            or HEX64.fullmatch(row["sha256"]) is None
            or type(row["size_bytes"]) is not int
            or row["size_bytes"] < 0
        ):
            raise EvidenceCustodyError("release-tag file identity differs")
    return (
        TAG_NARRATIVE
        + "\n\n"
        + "authority: nonadvancing-failure-evidence-only\n"
        + f"parent: {RELEASE_PARENT}\n"
        + "".join(
            f"file-sha256: {row['sha256']} {row['size_bytes']} {row['path']}\n"
            for row in file_identities
        )
    )


def _validate_release_head_custody(
    repository_root: Path,
    *,
    require_detached: bool,
    require_release_tag_absent: bool,
) -> dict[str, object]:
    _git_local_config_entries(repository_root)
    _validate_git_attribute_safety(repository_root)
    head_text = _git_text(repository_root, "rev-parse", "--verify", "HEAD^{commit}")
    tree_text = _git_text(repository_root, "rev-parse", "--verify", "HEAD^{tree}")
    if (
        re.fullmatch(r"[0-9a-f]{40}\n", head_text) is None
        or re.fullmatch(r"[0-9a-f]{40}\n", tree_text) is None
    ):
        raise EvidenceCustodyError("release HEAD identity differs")
    head = head_text[:-1]
    tree = tree_text[:-1]
    expected_diff = "".join(f"A\t{path}\n" for path in EXPECTED_ADDED_PATHS)
    branch = _git_text(repository_root, "rev-parse", "--abbrev-ref", "HEAD")
    if (
        _git_text(
            repository_root,
            "rev-list",
            "--parents",
            "-n",
            "1",
            "HEAD",
        )
        != f"{head} {RELEASE_PARENT}\n"
        or (require_detached and branch != "HEAD\n")
        or _git_text(
            repository_root,
            "status",
            "--porcelain=v1",
            "--untracked-files=all",
        )
        != ""
        or _git_text(
            repository_root,
            "config",
            "--local",
            "--no-includes",
            "--get-all",
            "remote.origin.url",
        )
        != f"{EXPECTED_ORIGIN}\n"
        or _git_text(
            repository_root,
            "diff-tree",
            "--no-commit-id",
            "--name-status",
            "--no-renames",
            "--no-ext-diff",
            "-r",
            "HEAD^",
            "HEAD",
        )
        != expected_diff
    ):
        raise EvidenceCustodyError("release HEAD custody differs")
    if (
        require_release_tag_absent
        and _git_text(
            repository_root,
            "for-each-ref",
            "--format=%(refname)",
            f"refs/tags/{RELEASE_TAG}",
        )
        != ""
    ):
        raise EvidenceCustodyError("release tag already exists")
    return {
        "commit": head,
        "file_identities": _release_file_identities(repository_root),
        "tree": tree,
    }


def validate_pre_tag_head_custody(repository_root: Path) -> dict[str, object]:
    """Validate the committed release candidate before a tag can be created."""

    candidate = _validate_release_head_custody(
        repository_root,
        require_detached=False,
        require_release_tag_absent=True,
    )
    return {
        **candidate,
        "prospective_tag": {
            "annotated": True,
            "cleanup": "verbatim",
            "commit": candidate["commit"],
            "explicit_commit_required": True,
            "sign": False,
            "tag": RELEASE_TAG,
            "tagger": TAGGER_IDENTITY,
            "tagger_environment": {
                "GIT_COMMITTER_EMAIL": TAGGER_EMAIL,
                "GIT_COMMITTER_NAME": TAGGER_NAME,
            },
        },
    }


def validate_git_tag_custody(repository_root: Path) -> dict[str, object]:
    head_custody = _validate_release_head_custody(
        repository_root,
        require_detached=True,
        require_release_tag_absent=False,
    )
    head = str(head_custody["commit"])
    tree = str(head_custody["tree"])
    tags = _git_text(
        repository_root,
        "for-each-ref",
        "--format=%(refname)",
        "--points-at=HEAD",
        "refs/tags",
    ).splitlines()
    tag_object_text = _git_text(
        repository_root,
        "rev-parse",
        "--verify",
        f"refs/tags/{RELEASE_TAG}",
    )
    if re.fullmatch(r"[0-9a-f]{40}\n", tag_object_text) is None:
        raise EvidenceCustodyError("release tag object identity differs")
    tag_object = tag_object_text[:-1]
    if (
        tags != [f"refs/tags/{RELEASE_TAG}"]
        or _git_text(repository_root, "cat-file", "-t", f"refs/tags/{RELEASE_TAG}")
        != "tag\n"
        or _git_text(
            repository_root,
            "rev-parse",
            "--verify",
            f"refs/tags/{RELEASE_TAG}^{{commit}}",
        )
        != f"{head}\n"
    ):
        raise EvidenceCustodyError("release Git tag custody differs")
    raw_tag = _git_text(repository_root, "cat-file", "tag", tag_object)
    header, separator, message = raw_tag.partition("\n\n")
    headers = header.splitlines()
    expected_message = release_tag_message(head_custody["file_identities"])
    if (
        separator != "\n\n"
        or len(headers) != 4
        or headers[0] != f"object {head}"
        or headers[1] != "type commit"
        or headers[2] != f"tag {RELEASE_TAG}"
        or re.fullmatch(
            rf"tagger {re.escape(TAGGER_IDENTITY)} [1-9][0-9]* [+-][0-9]{{4}}",
            headers[3],
        )
        is None
        or message != expected_message
    ):
        raise EvidenceCustodyError("release annotated tag differs")
    return {
        "checked": True,
        "commit": head,
        "origin": EXPECTED_ORIGIN,
        "parent": RELEASE_PARENT,
        "tag": RELEASE_TAG,
        "tag_object": tag_object,
        "tree": tree,
    }


def _unchecked_external(expected: dict[str, object]) -> dict[str, object]:
    return {
        "checked": False,
        "expected_sha256": expected["sha256"],
        "expected_size_bytes": expected["size_bytes"],
    }


def build_verification_result(
    *,
    committed: dict[str, object],
    recovery_archive: dict[str, object] | None,
    raw_archive: dict[str, object] | None,
    bundles: dict[str, dict[str, object] | None],
    git_custody: dict[str, object] | None,
) -> dict[str, object]:
    if not isinstance(bundles, dict) or set(bundles) != set(BUNDLE_IDENTITIES):
        raise EvidenceCustodyError("external bundle result set differs")
    supplied_checks = {
        "git release custody": git_custody,
        "raw quarantine archive": raw_archive,
        "recovery archive": recovery_archive,
        **{role: bundles[role] for role in BUNDLE_IDENTITIES},
    }
    for context, value in supplied_checks.items():
        if value is not None and (
            not isinstance(value, dict) or value.get("checked") is not True
        ):
            raise EvidenceCustodyError(f"supplied {context} result is not checked")
    external_bundles = {
        role: (
            bundles[role]
            if bundles[role] is not None
            else _unchecked_external(BUNDLE_IDENTITIES[role])
        )
        for role in BUNDLE_IDENTITIES
    }
    partial_reasons: list[str] = []
    if recovery_archive is None:
        partial_reasons.append("external-recovery-archive-not-checked")
    if raw_archive is None:
        partial_reasons.append("external-raw-quarantine-archive-not-checked")
    for role in BUNDLE_IDENTITIES:
        if bundles[role] is None:
            partial_reasons.append(f"external-{role.replace('_', '-')}-not-checked")
    if git_custody is None:
        partial_reasons.append("git-release-custody-not-checked")
    external_checks_complete = (
        recovery_archive is not None
        and raw_archive is not None
        and all(bundles[role] is not None for role in BUNDLE_IDENTITIES)
    )
    complete = external_checks_complete and git_custody is not None
    return {
        "authority": dict(AUTHORITY),
        "committed": committed,
        "external": {
            "bundles": external_bundles,
            "raw_quarantine_archive": (
                raw_archive
                if raw_archive is not None
                else _unchecked_external(RAW_ARCHIVE_IDENTITY)
            ),
            "recovery_archive": (
                recovery_archive
                if recovery_archive is not None
                else _unchecked_external(RECOVERY_ARCHIVE_IDENTITY)
            ),
        },
        "git_custody": (
            git_custody
            if git_custody is not None
            else {"checked": False, "required_for_release": True}
        ),
        "nonadvancing": True,
        "schema": RESULT_SCHEMA,
        "scope": {
            "committed_payloads_checked": len(PAYLOAD_IDENTITIES),
            "complete": complete,
            "external_checks_complete": external_checks_complete,
            "git_release_custody_checked": git_custody is not None,
            "partial_reasons": partial_reasons,
        },
        "status": RESULT_STATUS_COMPLETE if complete else RESULT_STATUS_PARTIAL,
        "version": 1,
    }


def _validate_cli_options(arguments: argparse.Namespace) -> None:
    if arguments.print_tag_message and (
        arguments.recovery_tar is not None
        or arguments.raw_quarantine_tar is not None
        or arguments.repair_bundle is not None
        or arguments.target_source_v1_bundle is not None
        or arguments.target_source_v2_bundle is not None
        or arguments.git_custody
    ):
        raise EvidenceCustodyError(
            "--print-tag-message cannot be combined with verification options"
        )


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--recovery-tar", type=Path)
    parser.add_argument("--raw-quarantine-tar", type=Path)
    parser.add_argument("--repair-bundle", type=Path)
    parser.add_argument("--target-source-v1-bundle", type=Path)
    parser.add_argument("--target-source-v2-bundle", type=Path)
    parser.add_argument("--git-custody", action="store_true")
    parser.add_argument("--print-tag-message", action="store_true")
    arguments = parser.parse_args(argv)
    try:
        _validate_cli_options(arguments)
        if sys.flags.isolated != 1 or not sys.dont_write_bytecode:
            raise EvidenceCustodyError("canonical invocation requires python -I -B")
        committed = verify_committed_custody(REPOSITORY_ROOT)
        if arguments.print_tag_message:
            head_custody = validate_pre_tag_head_custody(REPOSITORY_ROOT)
            sys.stdout.buffer.write(
                release_tag_message(head_custody["file_identities"]).encode("utf-8")
            )
            return 0
        manifest_payload, _identity = _read_stable_file(
            REPOSITORY_ROOT / RECOVERY_MANIFEST_RELATIVE_PATH,
            maximum=MAX_JSON_BYTES,
            expected_sha256=str(PAYLOAD_IDENTITIES[4]["sha256"]),
            expected_size=int(PAYLOAD_IDENTITIES[4]["size_bytes"]),
        )
        manifest = _strict_json(manifest_payload, context="recovery manifest")
        if not isinstance(manifest, dict):
            raise EvidenceCustodyError("recovery manifest root differs")
        recovery = (
            validate_canonical_recovery_archive(arguments.recovery_tar, manifest)
            if arguments.recovery_tar is not None
            else None
        )
        raw = (
            _stream_identity(
                arguments.raw_quarantine_tar,
                expected_sha256=str(RAW_ARCHIVE_IDENTITY["sha256"]),
                expected_size=int(RAW_ARCHIVE_IDENTITY["size_bytes"]),
            )
            if arguments.raw_quarantine_tar is not None
            else None
        )
        bundle_arguments = {
            "repair_bundle": arguments.repair_bundle,
            "target_source_v1_bundle": arguments.target_source_v1_bundle,
            "target_source_v2_bundle": arguments.target_source_v2_bundle,
        }
        bundles = {
            role: (
                _stream_identity(
                    path,
                    expected_sha256=str(BUNDLE_IDENTITIES[role]["sha256"]),
                    expected_size=int(BUNDLE_IDENTITIES[role]["size_bytes"]),
                )
                if path is not None
                else None
            )
            for role, path in bundle_arguments.items()
        }
        git_custody = (
            validate_git_tag_custody(REPOSITORY_ROOT) if arguments.git_custody else None
        )
        result = build_verification_result(
            committed=committed,
            recovery_archive=recovery,
            raw_archive=raw,
            bundles=bundles,
            git_custody=git_custody,
        )
        sys.stdout.buffer.write(canonical_json_bytes(result) + b"\n")
    except (OSError, EvidenceCustodyError) as error:
        parser.exit(1, f"failure-recovery evidence custody rejected: {error}\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
