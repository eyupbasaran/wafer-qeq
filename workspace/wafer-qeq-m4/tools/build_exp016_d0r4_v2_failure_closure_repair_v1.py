"""Close the D0R4 v2 failure repair after validating a pre-existing seal.

The builder never creates or modifies the recovery seal and never touches the
consumed campaign.  It validates the already-published recovery archive and
manifest twice, replays both repair-verifier modes, and can then publish one
nonadvancing failure closure in a distinct external namespace.

No result from this module authenticates a compiler observation, output
custody, target acceptance, F0 eligibility, execution, performance, or WSE
work.  This module launches none of those systems.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import stat
import sys
from pathlib import Path, PurePosixPath
from types import ModuleType
from typing import Final

REPOSITORY_ROOT: Final = Path(__file__).resolve().parents[1]
BUILDER_PATH: Final = Path(__file__).resolve()
VERIFIER_RELATIVE_PATH: Final = Path(
    "tools/verify_exp016_d0r4_v2_failure_repair_v1.py"
)
SEALER_RELATIVE_PATH: Final = Path(
    "tools/seal_exp016_d0r4_v2_failure_recovery_v1.py"
)
VERIFIER_PATH: Final = REPOSITORY_ROOT / VERIFIER_RELATIVE_PATH
SEALER_PATH: Final = REPOSITORY_ROOT / SEALER_RELATIVE_PATH

# Frozen after the verifier and sealer have completed focused qualification.
VERIFIER_SHA256: Final = (
    "3f1594070e1b5d0aa8d736ffebb1ea5080f88bbe44d43dc8f60badacaaf09bba"
)
SEALER_SHA256: Final = (
    "e8695c215cd559336a0675b390e938ac20fd9fdbc01204c40f04d361fe4747e5"
)

RECOVERY_SEAL_ROOT: Final = Path(
    "/home/ubuntu/wafer-qeq-evidence-archives/"
    "exp016-d0r4-target-compile-v2-run-001-failure-recovery-seal-v1"
)
RECOVERY_SEAL_STAGING_ROOT: Final = RECOVERY_SEAL_ROOT.with_name(
    f"{RECOVERY_SEAL_ROOT.name}.staging"
)
RECOVERY_ARCHIVE_NAME: Final = (
    "exp016-d0r4-target-compile-v2-run-001-failure-recovery-seal-v1.tar"
)
RECOVERY_MANIFEST_NAME: Final = (
    "exp016-d0r4-target-compile-v2-run-001-failure-recovery-seal-v1.manifest.json"
)
CAMPAIGN_CONTAINER_ROOT: Final = Path(
    "/home/ubuntu/wafer-qeq-evidence/exp016-d0r4-target-compile-v2"
)
CLOSURE_ROOT: Final = Path(
    "/home/ubuntu/wafer-qeq-evidence-archives/"
    "exp016-d0r4-target-compile-v2-run-001-failure-closure-repair-v1"
)
CLOSURE_STAGING_ROOT: Final = CLOSURE_ROOT.with_name(
    f"{CLOSURE_ROOT.name}.staging"
)
CLOSURE_NAME: Final = (
    "exp016-d0r4-target-compile-v2-run-001-failure-closure-repair-v1.json"
)
CLOSURE_SIDECAR_NAME: Final = f"{CLOSURE_NAME}.sha256"
CLOSURE_PATH: Final = CLOSURE_ROOT / CLOSURE_NAME
CLOSURE_SIDECAR_PATH: Final = CLOSURE_ROOT / CLOSURE_SIDECAR_NAME

SCHEMA: Final = "waferqeq.experiment016.d0r4-v2-failure-closure-repair.v1"
VERSION: Final = 1
STATUS: Final = "closed-quarantined-d0r4-v2-failure-only"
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
HEX40: Final = re.compile(r"[0-9a-f]{40}")
HEX64: Final = re.compile(r"[0-9a-f]{64}")
CONTROL_PATHS: Final = (
    "tools/verify_exp016_d0r4_target_compile_receipt_v2.py",
    "tools/verify_exp016_d0r4_v2_failure_repair_v1.py",
    "tools/seal_exp016_d0r4_v2_failure_recovery_v1.py",
    "tools/build_exp016_d0r4_v2_failure_closure_repair_v1.py",
    "provenance/d0r4/exp016-d0r4-v2-failure-verification-repair-schema-v1.json",
    (
        "provenance/d0r4/"
        "exp016-d0r4-v2-failure-recovery-seal-manifest-schema-v1.json"
    ),
    "provenance/d0r4/exp016-d0r4-v2-failure-closure-repair-schema-v1.json",
)
CLOSURE_INPUT_PATHS: Final = (
    "closure-inputs/attempt.claim",
    "closure-inputs/exp016-d0r4-target-compile-receipt.json",
    "closure-inputs/exp016-d0r4-target-compile-receipt.sha256",
    "closure-inputs/frozen-verifier-replay.exit-status",
    "closure-inputs/frozen-verifier-replay.stderr",
    "closure-inputs/frozen-verifier-replay.stdout",
    "closure-inputs/quarantine-inventory-v1.json",
    "closure-inputs/repair-tool-custody.json",
    "closure-inputs/verification-offline.json",
    "closure-inputs/verification-same-host.json",
)
EXPECTED_BINDING_PATHS: Final = tuple(
    sorted(
        (*CLOSURE_INPUT_PATHS, *(f"controls/{path}" for path in CONTROL_PATHS)),
        key=lambda text: text.encode("ascii"),
    )
)


class FailureClosureError(RuntimeError):
    """Raised when the failure-only closure cannot be established."""


def canonical_json_bytes(value: object) -> bytes:
    return json.dumps(
        value,
        ensure_ascii=True,
        allow_nan=False,
        sort_keys=True,
        separators=(",", ":"),
    ).encode("ascii")


def _sha(payload: bytes) -> str:
    return hashlib.sha256(payload).hexdigest()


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


def _read_stable_file(
    path: Path,
    *,
    maximum: int,
    expected_sha256: str | None = None,
    expected_mode: str | None = None,
) -> tuple[bytes, dict[str, object]]:
    try:
        before = path.lstat()
        if not stat.S_ISREG(before.st_mode) or stat.S_ISLNK(before.st_mode):
            raise FailureClosureError(f"unsafe file type: {path}")
        if before.st_nlink != 1:
            raise FailureClosureError(f"unsafe link count: {path}")
        descriptor = os.open(
            path,
            os.O_RDONLY | getattr(os, "O_CLOEXEC", 0) | getattr(os, "O_NOFOLLOW", 0),
        )
        try:
            opened = os.fstat(descriptor)
            if _fingerprint(before) != _fingerprint(opened):
                raise FailureClosureError(f"file raced before open: {path}")
            chunks: list[bytes] = []
            total = 0
            while True:
                chunk = os.read(descriptor, min(1024 * 1024, maximum + 1 - total))
                if not chunk:
                    break
                total += len(chunk)
                if total > maximum:
                    raise FailureClosureError(f"file exceeds bound: {path}")
                chunks.append(chunk)
            opened_after = os.fstat(descriptor)
        finally:
            os.close(descriptor)
        after = path.lstat()
    except OSError as error:
        raise FailureClosureError(f"cannot read stable file: {path}") from error
    if not (
        _fingerprint(before)
        == _fingerprint(opened)
        == _fingerprint(opened_after)
        == _fingerprint(after)
    ):
        raise FailureClosureError(f"file changed during read: {path}")
    payload = b"".join(chunks)
    digest = _sha(payload)
    if expected_sha256 is not None and digest != expected_sha256:
        raise FailureClosureError(f"file digest differs: {path}")
    if os.name == "posix" and expected_mode is not None and (
        f"{stat.S_IMODE(before.st_mode):04o}" != expected_mode
    ):
        raise FailureClosureError(f"file mode differs: {path}")
    return payload, {
        "path": path.as_posix(),
        "sha256": digest,
        "size_bytes": len(payload),
    }


def _load_module(path: Path, *, expected_sha256: str, name: str) -> ModuleType:
    if len(expected_sha256) != 64:
        raise FailureClosureError("closure tool pins are not frozen")
    payload, _identity_record = _read_stable_file(
        path,
        maximum=4 * 1024 * 1024,
        expected_sha256=expected_sha256,
        expected_mode="0644",
    )
    module = ModuleType(name)
    module.__file__ = str(path)
    module.__package__ = ""
    sys.modules[name] = module
    try:
        code = compile(payload, str(path), "exec", dont_inherit=True)
        exec(code, module.__dict__)  # noqa: S102 - digest/mode-pinned stable-read source bytes
    except Exception as error:
        raise FailureClosureError(f"closure control import failed: {path}") from error
    return module


def _expected_verification(
    verifier: ModuleType,
    files: dict[str, bytes],
    *,
    same_host: bool,
) -> bytes:
    path = (
        "closure-inputs/verification-same-host.json"
        if same_host
        else "closure-inputs/verification-offline.json"
    )
    raw = files.get(path)
    if raw is None:
        raise FailureClosureError("sealed repair verification is absent")
    value = verifier._strict_json(raw, context="sealed repair verification")
    verifier.validate_verification_result(value, same_host=same_host)
    return raw


def assemble_closure(
    *,
    manifest: dict[str, object],
    files: dict[str, bytes],
    seal_identities: dict[str, object],
    verifier: ModuleType,
) -> dict[str, object]:
    offline_raw = _expected_verification(verifier, files, same_host=False)
    same_host_raw = _expected_verification(verifier, files, same_host=True)
    offline = verifier._strict_json(offline_raw, context="offline verification")
    same_host = verifier._strict_json(same_host_raw, context="same-host verification")
    if not isinstance(offline, dict) or not isinstance(same_host, dict):
        raise FailureClosureError("repair verification roots differ")
    stable_fields = {
        "authority",
        "claim_sha256",
        "failure_predicate",
        "frozen_verifier_rejection",
        "nonadvancing",
        "original_source",
        "receipt_sha256",
        "schema",
        "sidecar_sha256",
        "status",
        "version",
    }
    if any(offline.get(field) != same_host.get(field) for field in stable_fields):
        raise FailureClosureError("offline/same-host verification cross-binding differs")
    offline_controls = offline.get("repair_tool_custody", {}).get("controls")
    same_host_custody = same_host.get("repair_tool_custody")
    if (
        not isinstance(same_host_custody, dict)
        or same_host_custody.get("controls") != offline_controls
        or not isinstance(same_host_custody.get("repository"), dict)
    ):
        raise FailureClosureError("repair-tool custody differs")
    repair_repository = same_host_custody["repository"]
    bindings = manifest.get("input_bindings")
    if not isinstance(bindings, list):
        raise FailureClosureError("recovery input bindings differ")
    archive_identity = seal_identities.get("archive")
    manifest_identity = seal_identities.get("manifest")
    if not isinstance(archive_identity, dict) or not isinstance(manifest_identity, dict):
        raise FailureClosureError("recovery seal identities differ")
    sealed_receipt = verifier._strict_json(
        files["closure-inputs/exp016-d0r4-target-compile-receipt.json"],
        context="sealed receipt",
    )
    verifier.validate_exact_failure_predicate(sealed_receipt)
    original_source = dict(same_host["original_source"])
    record = {
        "authority": dict(AUTHORITY),
        "closure_inputs": bindings,
        "failure": {
            "code": verifier.FAILURE_CODE,
            "failing_path": verifier.FAILING_PATH,
            "receipt_sha256": verifier.EXPECTED_RECEIPT_SHA256,
            "step": verifier.FAILURE_STEP,
        },
        "nonadvancing": True,
        "original_source": original_source,
        "recovery_seal": {
            "archive": archive_identity,
            "manifest": manifest_identity,
            "validated_before_close": True,
        },
        "repair_source": {
            key: repair_repository[key]
            for key in ("commit", "origin", "parent", "tag", "tag_object", "tree")
        },
        "schema": SCHEMA,
        "status": STATUS,
        "version": VERSION,
    }
    validate_closure_record(record)
    return record


def build_closure(
    *,
    seal_root: Path,
    campaign_root: Path,
) -> tuple[bytes, dict[str, object]]:
    verifier = _load_module(
        VERIFIER_PATH,
        expected_sha256=VERIFIER_SHA256,
        name="_waferqeq_d0r4_v2_failure_repair_verifier_for_closure",
    )
    sealer = _load_module(
        SEALER_PATH,
        expected_sha256=SEALER_SHA256,
        name="_waferqeq_d0r4_v2_failure_recovery_sealer_for_closure",
    )
    if seal_root != RECOVERY_SEAL_ROOT or campaign_root != CAMPAIGN_CONTAINER_ROOT:
        raise FailureClosureError("failure closure input namespace differs")
    if sealer._path_lexists(RECOVERY_SEAL_STAGING_ROOT):
        raise FailureClosureError("recovery seal staging residue is present")
    first_manifest, first_files, first_identities = sealer.validate_preexisting_seal(
        seal_root,
        current_campaign_root=campaign_root,
    )
    receipt_path = verifier.CAMPAIGN_ROOT / verifier.RECEIPT_NAME
    sidecar_path = verifier.CAMPAIGN_ROOT / verifier.SIDECAR_NAME
    claim_path = verifier.CAMPAIGN_ROOT / verifier.CLAIM_NAME
    offline_expected = verifier.verify_failure_artifacts(
        receipt_path, sidecar_path, claim_path, same_host=False
    )
    same_host_expected = verifier.verify_failure_artifacts(
        receipt_path, sidecar_path, claim_path, same_host=True
    )
    if (
        first_files.get("closure-inputs/verification-offline.json")
        != verifier.canonical_json_bytes(offline_expected) + b"\n"
        or first_files.get("closure-inputs/verification-same-host.json")
        != verifier.canonical_json_bytes(same_host_expected) + b"\n"
    ):
        raise FailureClosureError("sealed repair verification replay differs")
    record = assemble_closure(
        manifest=first_manifest,
        files=first_files,
        seal_identities=first_identities,
        verifier=verifier,
    )
    payload = canonical_json_bytes(record) + b"\n"
    second_manifest, second_files, second_identities = sealer.validate_preexisting_seal(
        seal_root,
        current_campaign_root=campaign_root,
    )
    if (
        second_manifest != first_manifest
        or second_files != first_files
        or second_identities != first_identities
    ):
        raise FailureClosureError("recovery seal changed before close")
    return payload, record


def closure_sidecar_bytes(payload: bytes) -> bytes:
    return f"{_sha(payload)}  {CLOSURE_NAME}\n".encode("ascii")


def validate_closure_record(value: object) -> dict[str, object]:
    if not isinstance(value, dict) or set(value) != {
        "authority",
        "closure_inputs",
        "failure",
        "nonadvancing",
        "original_source",
        "recovery_seal",
        "repair_source",
        "schema",
        "status",
        "version",
    }:
        raise FailureClosureError("closure record root differs")
    if (
        value["schema"] != SCHEMA
        or value["version"] != VERSION
        or value["status"] != STATUS
        or value["authority"] != AUTHORITY
        or value["nonadvancing"] is not True
        or value["failure"]
        != {
            "code": "file-writable-by-others",
            "failing_path": (
                "/home/ubuntu/wafer-qeq-evidence/exp016-d0r4-target-compile-v2/"
                "run-001/source/out/out.json"
            ),
            "receipt_sha256": (
                "6cc24139b58166ddb1e1600b77cb9b9d60487338168ea3621ed002a98681d5f3"
            ),
            "step": "identity",
        }
        or value["original_source"]
        != {
            "commit": "6505b9e32a3d93d36a2d0bf220ff047d4af10a34",
            "tag": "private-d0r4-exp016-target-source-v2",
            "tag_object": "f38d09275ea9faabf38bad6df7d98d1f23a13b2c",
            "tree": "d5fb587196f57ddd5c1d1d6b9f9cb8b9b92f8124",
        }
    ):
        raise FailureClosureError("closure record semantics differ")
    bindings = value["closure_inputs"]
    if not isinstance(bindings, list) or len(bindings) != 17:
        raise FailureClosureError("closure input count differs")
    observed_paths: list[str] = []
    by_path: dict[str, dict[str, object]] = {}
    for row in bindings:
        if not isinstance(row, dict) or set(row) != {"path", "sha256", "size_bytes"}:
            raise FailureClosureError("closure input identity keys differ")
        path = row["path"]
        candidate = PurePosixPath(path) if isinstance(path, str) else None
        if (
            not isinstance(path, str)
            or candidate is None
            or candidate.is_absolute()
            or any(part in {"", ".", ".."} for part in candidate.parts)
            or "\\" in path
            or "\x00" in path
            or not isinstance(row["sha256"], str)
            or HEX64.fullmatch(row["sha256"]) is None
            or type(row["size_bytes"]) is not int
            or row["size_bytes"] < 0
            or row["size_bytes"] > 64 * 1024 * 1024
        ):
            raise FailureClosureError("closure input identity differs")
        observed_paths.append(path)
        by_path[path] = row
    if (
        tuple(observed_paths) != EXPECTED_BINDING_PATHS
        or len(by_path) != len(observed_paths)
    ):
        raise FailureClosureError("closure input paths differ")
    exact_inputs = {
        "closure-inputs/attempt.claim": (
            "a7f21de0bbcb0f6f1f17f978c8aee633f1d73e643499c80f80cabc29e1495f8b",
            55,
        ),
        "closure-inputs/exp016-d0r4-target-compile-receipt.json": (
            "6cc24139b58166ddb1e1600b77cb9b9d60487338168ea3621ed002a98681d5f3",
            533_996,
        ),
        "closure-inputs/exp016-d0r4-target-compile-receipt.sha256": (
            "73a96b21f865e5e9393434743ebd17d6b77dd31b140ef1c23fa95017b0b38af3",
            106,
        ),
        "closure-inputs/frozen-verifier-replay.exit-status": (
            "6b86b273ff34fce19d6b804eff5a3f5747ada4eaa22f1d49c01e52ddb7875b4b",
            1,
        ),
        "closure-inputs/frozen-verifier-replay.stderr": (
            "a93e7bb464ea6d3e2f4704c5f103110eaff0b85ea7c11894b78c9494b89279c3",
            1_230,
        ),
        "closure-inputs/frozen-verifier-replay.stdout": (
            "e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855",
            0,
        ),
        "closure-inputs/quarantine-inventory-v1.json": (
            "669dc0b39484106caf3e452b7509ed1565e6453c09c12ef15c071dac08cbd4dd",
            11_946,
        ),
        "controls/tools/verify_exp016_d0r4_target_compile_receipt_v2.py": (
            "34abcdb535e74f2bebafe08d164197c61f7f1aed67e8f03022f7b8c7242e6924",
            None,
        ),
    }
    for path, (digest, size) in exact_inputs.items():
        row = by_path[path]
        if row["sha256"] != digest or (size is not None and row["size_bytes"] != size):
            raise FailureClosureError("closure pinned input differs")
    for path in EXPECTED_BINDING_PATHS:
        if path.startswith("controls/") and by_path[path]["size_bytes"] > 4 * 1024 * 1024:
            raise FailureClosureError("closure control size differs")

    repair_source = value["repair_source"]
    if (
        not isinstance(repair_source, dict)
        or set(repair_source)
        != {"commit", "origin", "parent", "tag", "tag_object", "tree"}
        or not isinstance(repair_source["commit"], str)
        or HEX40.fullmatch(repair_source["commit"]) is None
        or not isinstance(repair_source["tree"], str)
        or HEX40.fullmatch(repair_source["tree"]) is None
        or not isinstance(repair_source["tag_object"], str)
        or HEX40.fullmatch(repair_source["tag_object"]) is None
        or repair_source["origin"] != "https://github.com/eyupbasaran/wafer-qeq.git"
        or repair_source["parent"]
        != "6505b9e32a3d93d36a2d0bf220ff047d4af10a34"
        or repair_source["tag"]
        != "private-d0r4-exp016-failure-closure-repair-v1"
    ):
        raise FailureClosureError("repair source custody differs")
    recovery = value["recovery_seal"]
    if (
        not isinstance(recovery, dict)
        or set(recovery) != {"archive", "manifest", "validated_before_close"}
        or recovery["validated_before_close"] is not True
    ):
        raise FailureClosureError("recovery seal binding differs")
    expected_recovery_paths = {
        "archive": (RECOVERY_SEAL_ROOT / RECOVERY_ARCHIVE_NAME).as_posix(),
        "manifest": (RECOVERY_SEAL_ROOT / RECOVERY_MANIFEST_NAME).as_posix(),
    }
    for role in ("archive", "manifest"):
        identity = recovery[role]
        if (
            not isinstance(identity, dict)
            or set(identity) != {"path", "sha256", "size_bytes"}
            or identity["path"] != expected_recovery_paths[role]
            or not isinstance(identity["sha256"], str)
            or HEX64.fullmatch(identity["sha256"]) is None
            or type(identity["size_bytes"]) is not int
            or identity["size_bytes"] <= 0
            or identity["size_bytes"] > 64 * 1024 * 1024
        ):
            raise FailureClosureError("recovery seal identity differs")
    return value


def verify_published_closure_pair(
    closure_root: Path,
) -> tuple[dict[str, object], dict[str, object]]:
    """Check structural integrity of a closure and its unkeyed sidecar."""

    if closure_root.name != CLOSURE_ROOT.name:
        raise FailureClosureError("closure verification namespace differs")
    payload, closure_identity = _read_stable_file(
        closure_root / CLOSURE_NAME,
        maximum=4 * 1024 * 1024,
        expected_mode="0600",
    )
    sidecar, sidecar_identity = _read_stable_file(
        closure_root / CLOSURE_SIDECAR_NAME,
        maximum=4096,
        expected_mode="0600",
    )
    if sidecar != closure_sidecar_bytes(payload):
        raise FailureClosureError("closure sidecar binding differs")
    try:
        value = json.loads(payload.decode("ascii"))
    except (UnicodeDecodeError, ValueError, json.JSONDecodeError) as error:
        raise FailureClosureError("closure record is not JSON") from error
    if payload != canonical_json_bytes(value) + b"\n":
        raise FailureClosureError("closure record is not canonical")
    return validate_closure_record(value), {
        "closure": closure_identity,
        "complete": True,
        "sidecar": sidecar_identity,
    }


def publish_closure_pair(
    payload: bytes,
    *,
    sealer: ModuleType,
    closure_root: Path = CLOSURE_ROOT,
    staging_root: Path = CLOSURE_STAGING_ROOT,
) -> dict[str, object]:
    """Atomically publish the exact closure+sidecar namespace once."""

    try:
        value = json.loads(payload.decode("ascii"))
    except (UnicodeDecodeError, ValueError, json.JSONDecodeError) as error:
        raise FailureClosureError("closure payload is not JSON") from error
    if payload != canonical_json_bytes(value) + b"\n":
        raise FailureClosureError("closure payload is not canonical")
    validate_closure_record(value)
    if os.name != "posix":
        raise FailureClosureError("closure publication requires Linux")
    if closure_root != CLOSURE_ROOT or staging_root != CLOSURE_STAGING_ROOT:
        raise FailureClosureError("closure publication namespace differs")
    if closure_root.parent != RECOVERY_SEAL_ROOT.parent:
        raise FailureClosureError("closure parent namespace differs")
    if sealer._path_lexists(closure_root) or sealer._path_lexists(staging_root):
        raise FailureClosureError("closure or staging namespace already exists")
    parent_fd, parent_anchor = sealer._open_secure_directory(
        closure_root.parent, expected_mode="0700"
    )
    staging_fd: int | None = None
    sidecar = closure_sidecar_bytes(payload)
    try:
        if not sealer._entry_absent(parent_fd, closure_root.name) or not sealer._entry_absent(
            parent_fd, staging_root.name
        ):
            raise FailureClosureError("closure publication collision")
        os.mkdir(staging_root.name, 0o700, dir_fd=parent_fd)
        staging_fd = os.open(
            staging_root.name,
            os.O_RDONLY
            | getattr(os, "O_CLOEXEC", 0)
            | getattr(os, "O_DIRECTORY", 0)
            | getattr(os, "O_NOFOLLOW", 0),
            dir_fd=parent_fd,
        )
        staging_anchor = sealer._directory_anchor(os.fstat(staging_fd))
        sealer._write_file_at(staging_fd, CLOSURE_NAME, payload)
        sealer._write_file_at(staging_fd, CLOSURE_SIDECAR_NAME, sidecar)
        os.fsync(staging_fd)
        if (
            sealer._directory_anchor(os.fstat(staging_fd)) != staging_anchor
            or sealer._directory_anchor(os.fstat(parent_fd)) != parent_anchor
        ):
            raise FailureClosureError("closure publication custody changed")
        sealer._rename_no_replace_at(
            parent_fd, staging_root.name, closure_root.name
        )
        os.fsync(parent_fd)
    except (OSError, sealer.RecoverySealError) as error:
        raise FailureClosureError("closure pair publication failed") from error
    finally:
        if staging_fd is not None:
            os.close(staging_fd)
        os.close(parent_fd)
    return {
        "closure": {
            "path": CLOSURE_PATH.as_posix(),
            "sha256": _sha(payload),
            "size_bytes": len(payload),
        },
        "complete": True,
        "sidecar": {
            "path": CLOSURE_SIDECAR_PATH.as_posix(),
            "sha256": _sha(sidecar),
            "size_bytes": len(sidecar),
        },
    }


def revalidate_seal_for_publication(
    *,
    sealer: ModuleType,
    record: dict[str, object],
) -> None:
    """Revalidate live seal custody immediately before closure publication."""

    validate_closure_record(record)
    if sealer._path_lexists(RECOVERY_SEAL_STAGING_ROOT):
        raise FailureClosureError("recovery seal staging residue is present")
    _manifest, _files, identities = sealer.validate_preexisting_seal(
        RECOVERY_SEAL_ROOT,
        current_campaign_root=CAMPAIGN_CONTAINER_ROOT,
    )
    expected = record["recovery_seal"]
    if identities != {
        "archive": expected["archive"],
        "manifest": expected["manifest"],
    }:
        raise FailureClosureError("recovery seal changed before publication")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--verify-published",
        type=Path,
        metavar="CLOSURE_ROOT",
        help="read-only off-host verification of an existing closure pair",
    )
    arguments = parser.parse_args(argv)
    try:
        if sys.flags.isolated != 1 or not sys.dont_write_bytecode:
            raise FailureClosureError("canonical invocation requires python -I -B")
        if arguments.verify_published is not None:
            record, publication = verify_published_closure_pair(
                arguments.verify_published
            )
            sys.stdout.buffer.write(
                canonical_json_bytes({"closure": record, "publication": publication})
                + b"\n"
            )
            return 0
        payload, record = build_closure(
            seal_root=RECOVERY_SEAL_ROOT,
            campaign_root=CAMPAIGN_CONTAINER_ROOT,
        )
        sealer = _load_module(
            SEALER_PATH,
            expected_sha256=SEALER_SHA256,
            name="_waferqeq_d0r4_v2_failure_recovery_sealer_for_publication",
        )
        revalidate_seal_for_publication(sealer=sealer, record=record)
        publication = publish_closure_pair(payload, sealer=sealer)
        sys.stdout.buffer.write(
            canonical_json_bytes({"closure": record, "publication": publication})
            + b"\n"
        )
    except (OSError, FailureClosureError) as error:
        parser.exit(1, f"failure closure repair rejected: {error}\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
