"""Build the compact D0R1 generic-compatibility closure record.

The builder is intentionally post-observation and read-only with respect to
the SDK, compiler, simulator, runtime, network, and Git repository.  It
replays the frozen generic verifier in same-host mode, byte-compares that
result with the retained same-host verification record, and then emits a
small non-authoritative cross-binding record.
"""

from __future__ import annotations

import argparse
import hashlib
import importlib.util
import json
import os
import re
import stat
import sys
import tempfile
from collections.abc import Callable
from pathlib import Path
from types import ModuleType
from typing import Final

REPOSITORY_ROOT: Final = Path(__file__).resolve().parents[1]
VERIFIER_PATH: Final = (
    REPOSITORY_ROOT / "tools/verify_exp016_d0r1_generic_compat_receipt.py"
)
CLOSURE_RELATIVE_PATH: Final = (
    "provenance/d0r1/exp016-d0r1-compat-v1-run-001-record-v1.json"
)

SCHEMA: Final = "waferqeq.experiment016.d0r1-generic-compatibility-closure.v1"
VERSION: Final = 1
RECEIPT_SCHEMA: Final = "waferqeq.exp016.d0r1-generic-compatibility-receipt.v1"
VERIFICATION_SCHEMA: Final = (
    "waferqeq.exp016.d0r1-generic-compatibility-verification.v1"
)
COMPATIBILITY_TAG: Final = "private-d0r1-exp016-compat-source-v1"
EXPECTED_ORIGIN: Final = "https://github.com/eyupbasaran/wafer-qeq.git"
CAMPAIGN_ROOT: Final = Path(
    "/home/ubuntu/wafer-qeq-evidence/exp016-d0r1-compat-v1/run-001"
)
RECEIPT_NAME: Final = "exp016-d0r1-generic-compat-receipt.json"
SIDECAR_NAME: Final = "exp016-d0r1-generic-compat-receipt.sha256"
CLAIM_NAME: Final = "attempt.claim"
CLAIM_BYTES: Final = b"waferqeq-exp016-d0r1-compat-v1-attempt run-001\n"

MAX_RECEIPT_BYTES: Final = 64 * 1024 * 1024
MAX_VERIFICATION_BYTES: Final = 1024 * 1024
MAX_SIDECAR_BYTES: Final = 4096
MAX_CLAIM_BYTES: Final = 4096
MAX_VERIFIER_BYTES: Final = 4 * 1024 * 1024
HEX40: Final = re.compile(r"[0-9a-f]{40}")
HEX64: Final = re.compile(r"[0-9a-f]{64}")

AUTHORITY: Final = {
    "chemistry_claim": False,
    "compile_promotion": False,
    "compiler_observation": False,
    "cycle_claim": False,
    "execution": False,
    "independent_scientific_result": False,
    "materialization": False,
    "performance_claim": False,
    "production_claim": False,
    "runtime_launch": False,
    "simulator_launch": False,
    "timing_analysis": False,
    "trusted_compile": False,
    "wse_launch": False,
}


class ClosureBuildError(ValueError):
    """The generic evidence cannot produce the frozen closure record."""


def canonical_json_bytes(value: object) -> bytes:
    """Return deterministic strict-ASCII JSON without a trailing newline."""

    return json.dumps(
        value,
        allow_nan=False,
        ensure_ascii=True,
        separators=(",", ":"),
        sort_keys=True,
    ).encode("ascii")


def _strict_object(pairs: list[tuple[str, object]]) -> dict[str, object]:
    result: dict[str, object] = {}
    for key, value in pairs:
        if key in result:
            raise ClosureBuildError("duplicate JSON object key")
        result[key] = value
    return result


def _reject_constant(_value: str) -> None:
    raise ClosureBuildError("non-finite JSON number")


def _reject_float(_value: str) -> None:
    raise ClosureBuildError("floating-point JSON is forbidden")


def parse_canonical_json(payload: bytes, *, context: str) -> dict[str, object]:
    """Load one canonical ASCII JSON object terminated by exactly one LF."""

    if not payload:
        raise ClosureBuildError(f"{context} is empty")
    try:
        text = payload.decode("ascii")
    except UnicodeDecodeError as error:
        raise ClosureBuildError(f"{context} is not ASCII") from error
    try:
        value = json.loads(
            text,
            object_pairs_hook=_strict_object,
            parse_constant=_reject_constant,
            parse_float=_reject_float,
        )
    except (json.JSONDecodeError, RecursionError) as error:
        raise ClosureBuildError(f"{context} is not strict JSON") from error
    if type(value) is not dict:
        raise ClosureBuildError(f"{context} root is not an object")
    if payload != canonical_json_bytes(value) + b"\n":
        raise ClosureBuildError(f"{context} is not canonical ASCII JSON plus one LF")
    return value


def _snapshot(info: os.stat_result) -> tuple[int, int, int, int, int, int, int]:
    return (
        info.st_dev,
        info.st_ino,
        stat.S_IFMT(info.st_mode),
        stat.S_IMODE(info.st_mode),
        info.st_size,
        info.st_mtime_ns,
        info.st_ctime_ns,
    )


def _read_stable_regular(
    path: Path,
    *,
    maximum: int,
    context: str,
    expected_mode: str | None = None,
) -> tuple[bytes, dict[str, object], tuple[int, int, int, int, int, int, int]]:
    """Boundedly read one non-linked regular file with before/after identity."""

    try:
        before = path.lstat()
    except OSError as error:
        raise ClosureBuildError(f"{context} is unavailable") from error
    if stat.S_ISLNK(before.st_mode) or not stat.S_ISREG(before.st_mode):
        raise ClosureBuildError(f"{context} is not a direct regular file")
    if before.st_nlink != 1:
        raise ClosureBuildError(f"{context} is hard-linked")
    if before.st_size < 0 or before.st_size > maximum:
        raise ClosureBuildError(f"{context} exceeds its byte bound")
    mode = f"{stat.S_IMODE(before.st_mode):04o}"
    if os.name == "posix" and expected_mode is not None and mode != expected_mode:
        raise ClosureBuildError(f"{context} mode differs")

    flags = (
        os.O_RDONLY
        | getattr(os, "O_BINARY", 0)
        | getattr(os, "O_CLOEXEC", 0)
        | getattr(os, "O_NOFOLLOW", 0)
    )
    descriptor: int | None = None
    try:
        descriptor = os.open(path, flags)
        opened = os.fstat(descriptor)
        if (
            _snapshot(opened) != _snapshot(before)
            or not stat.S_ISREG(opened.st_mode)
            or opened.st_nlink != 1
        ):
            raise ClosureBuildError(f"{context} identity changed before open")
        chunks: list[bytes] = []
        remaining = before.st_size
        while remaining:
            chunk = os.read(descriptor, min(1024 * 1024, remaining))
            if not chunk:
                raise ClosureBuildError(f"{context} was truncated while read")
            chunks.append(chunk)
            remaining -= len(chunk)
        if os.read(descriptor, 1):
            raise ClosureBuildError(f"{context} grew while read")
        after_open = os.fstat(descriptor)
    except ClosureBuildError:
        raise
    except OSError as error:
        raise ClosureBuildError(f"{context} cannot be read") from error
    finally:
        if descriptor is not None:
            os.close(descriptor)
    try:
        after_path = path.lstat()
    except OSError as error:
        raise ClosureBuildError(f"{context} disappeared") from error
    fingerprint = _snapshot(before)
    if _snapshot(after_open) != fingerprint or _snapshot(after_path) != fingerprint:
        raise ClosureBuildError(f"{context} changed while read")
    payload = b"".join(chunks)
    if len(payload) != before.st_size:
        raise ClosureBuildError(f"{context} size changed while read")
    identity = {
        "mode_octal": mode,
        "path": str(path),
        "resolved_path": str(path.resolve(strict=True)),
        "sha256": hashlib.sha256(payload).hexdigest(),
        "size_bytes": len(payload),
    }
    return payload, identity, fingerprint


def _reread_unchanged(
    path: Path,
    *,
    maximum: int,
    context: str,
    expected_payload: bytes,
    expected_fingerprint: tuple[int, int, int, int, int, int, int],
    expected_mode: str | None = None,
) -> None:
    payload, _identity, fingerprint = _read_stable_regular(
        path,
        maximum=maximum,
        context=context,
        expected_mode=expected_mode,
    )
    if payload != expected_payload or fingerprint != expected_fingerprint:
        raise ClosureBuildError(f"{context} changed during verification")


def _load_verifier(
    workspace: Path,
) -> tuple[
    ModuleType,
    Path,
    bytes,
    tuple[int, int, int, int, int, int, int],
]:
    path = workspace / "tools/verify_exp016_d0r1_generic_compat_receipt.py"
    try:
        resolved = path.resolve(strict=True)
        resolved.relative_to(workspace)
    except (OSError, ValueError) as error:
        raise ClosureBuildError("generic verifier is unavailable") from error
    if resolved != path:
        raise ClosureBuildError("generic verifier traverses a link")
    payload, _identity, fingerprint = _read_stable_regular(
        path,
        maximum=MAX_VERIFIER_BYTES,
        context="generic verifier",
        expected_mode="0644",
    )
    spec = importlib.util.spec_from_file_location(
        "_waferqeq_exp016_d0r1_generic_verifier_for_closure",
        path,
    )
    if spec is None or spec.loader is None:
        raise ClosureBuildError("generic verifier cannot be path-loaded")
    module = importlib.util.module_from_spec(spec)
    previous = sys.dont_write_bytecode
    sys.dont_write_bytecode = True
    try:
        spec.loader.exec_module(module)
    except Exception as error:
        raise ClosureBuildError("generic verifier import failed") from error
    finally:
        sys.dont_write_bytecode = previous
    if not callable(getattr(module, "verify_receipt_artifacts", None)):
        raise ClosureBuildError("generic verifier interface is absent")
    return module, path, payload, fingerprint


def _require_keys(
    value: object,
    expected: set[str],
    *,
    context: str,
) -> dict[str, object]:
    if type(value) is not dict or set(value) != expected:
        raise ClosureBuildError(f"{context} fields differ")
    return value


def _sha256_text(value: object, *, context: str) -> str:
    if type(value) is not str or HEX64.fullmatch(value) is None:
        raise ClosureBuildError(f"{context} is not lowercase SHA-256")
    return value


def _git_id(value: object, *, context: str) -> str:
    if type(value) is not str or HEX40.fullmatch(value) is None:
        raise ClosureBuildError(f"{context} is not a Git object ID")
    return value


def _validate_success_projection(
    receipt: dict[str, object],
    verification: dict[str, object],
    *,
    receipt_sha256: str,
    sidecar_sha256: str,
) -> tuple[str, str, str]:
    if (
        receipt.get("schema") != RECEIPT_SCHEMA
        or receipt.get("version") != 1
        or receipt.get("authority") != AUTHORITY
        or receipt.get("errors") != []
    ):
        raise ClosureBuildError("generic receipt root or authority differs")
    campaign = _require_keys(
        receipt.get("campaign"),
        {"campaign_root", "classification", "run_name"},
        context="generic campaign",
    )
    if campaign != {
        "campaign_root": CAMPAIGN_ROOT.as_posix(),
        "classification": "compile-only-generic-toolchain-syntax-probe",
        "run_name": "run-001",
    }:
        raise ClosureBuildError("generic campaign identity differs")
    claim = _require_keys(
        receipt.get("claim"),
        {"mode_octal", "path", "resolved_path", "sha256", "size_bytes"},
        context="generic one-shot claim",
    )
    expected_claim_path = (CAMPAIGN_ROOT / CLAIM_NAME).as_posix()
    if (
        claim["mode_octal"] != "0600"
        or claim["path"] != expected_claim_path
        or claim["resolved_path"] != expected_claim_path
        or claim["sha256"] != hashlib.sha256(CLAIM_BYTES).hexdigest()
        or claim["size_bytes"] != len(CLAIM_BYTES)
    ):
        raise ClosureBuildError("generic one-shot claim binding differs")
    execution = _require_keys(
        receipt.get("execution"),
        {
            "compile",
            "compiler_invocations",
            "runtime_launches",
            "simulator_launches",
            "version_probe",
            "version_probe_invocations",
            "wse_launches",
        },
        context="generic execution",
    )
    if (
        execution["compiler_invocations"] != 1
        or execution["version_probe_invocations"] != 1
        or execution["runtime_launches"] != 0
        or execution["simulator_launches"] != 0
        or execution["wse_launches"] != 0
    ):
        raise ClosureBuildError("generic invocation counts differ")
    outcome = _require_keys(
        receipt.get("outcome"),
        {
            "advances_to_d0r1_target_compile",
            "compatibility_established",
            "interpretation",
            "reason_codes",
            "status",
        },
        context="generic outcome",
    )
    if (
        outcome["status"] != "generic-toolchain-syntax-compatible"
        or outcome["compatibility_established"] is not True
        or outcome["advances_to_d0r1_target_compile"] is not False
        or outcome["reason_codes"] != []
        or type(outcome["interpretation"]) is not str
    ):
        raise ClosureBuildError("generic compatibility success differs")

    git = _require_keys(
        receipt.get("git"),
        {
            "commit",
            "detached_head",
            "exact_head_tags",
            "message_field_order",
            "message_fields",
            "message_narrative",
            "origin",
            "read_only_git_probe_count",
            "tag",
            "tag_object",
            "tagger_identity",
            "tree",
            "worktree_clean",
        },
        context="generic Git custody",
    )
    commit = _git_id(git["commit"], context="commit A")
    tree = _git_id(git["tree"], context="tree A")
    tag_object = _git_id(
        git["tag_object"],
        context="compatibility tag object",
    )
    if (
        git["origin"] != EXPECTED_ORIGIN
        or git["tag"] != COMPATIBILITY_TAG
        or git["exact_head_tags"] != [COMPATIBILITY_TAG]
        or git["detached_head"] is not True
        or git["worktree_clean"] is not True
    ):
        raise ClosureBuildError("generic Git custody differs")

    verified = _require_keys(
        verification,
        {
            "advances_to_d0r1_target_compile",
            "authority",
            "compatibility_established",
            "offline_nonadvancing",
            "receipt_sha256",
            "same_host_checks_performed",
            "same_host_relevant_processes",
            "schema",
            "sidecar_sha256",
            "status",
            "version",
        },
        context="same-host verification",
    )
    if verified != {
        "advances_to_d0r1_target_compile": False,
        "authority": AUTHORITY,
        "compatibility_established": True,
        "offline_nonadvancing": False,
        "receipt_sha256": receipt_sha256,
        "same_host_checks_performed": True,
        "same_host_relevant_processes": [],
        "schema": VERIFICATION_SCHEMA,
        "sidecar_sha256": sidecar_sha256,
        "status": "verified-generic-toolchain-syntax-compatible",
        "version": 1,
    }:
        raise ClosureBuildError("same-host compatibility verification differs")
    return commit, tree, tag_object


def assemble_closure_bytes(
    receipt_payload: bytes,
    sidecar_payload: bytes,
    verification_payload: bytes,
    *,
    verifier_result: dict[str, object],
) -> tuple[bytes, dict[str, object]]:
    """Assemble deterministic closure bytes from fully verified artifacts."""

    receipt = parse_canonical_json(receipt_payload, context="generic receipt")
    verification = parse_canonical_json(
        verification_payload,
        context="same-host verification",
    )
    receipt_sha256 = hashlib.sha256(receipt_payload).hexdigest()
    sidecar_sha256 = hashlib.sha256(sidecar_payload).hexdigest()
    verification_sha256 = hashlib.sha256(verification_payload).hexdigest()
    expected_sidecar = f"{receipt_sha256}  {RECEIPT_NAME}\n".encode("ascii")
    if sidecar_payload != expected_sidecar:
        raise ClosureBuildError("generic receipt sidecar differs")
    if verifier_result != verification:
        raise ClosureBuildError(
            "retained same-host verification differs from live verifier replay"
        )
    commit, tree, tag_object = _validate_success_projection(
        receipt,
        verification,
        receipt_sha256=receipt_sha256,
        sidecar_sha256=sidecar_sha256,
    )
    record: dict[str, object] = {
        "authority": dict(AUTHORITY),
        "commit_a": commit,
        "compatibility_established": True,
        "compatibility_tag": COMPATIBILITY_TAG,
        "compatibility_tag_object": tag_object,
        "receipt_sha256": receipt_sha256,
        "receipt_sidecar_sha256": sidecar_sha256,
        "same_host_checks_performed": True,
        "same_host_verification_sha256": verification_sha256,
        "schema": SCHEMA,
        "tree_a": tree,
        "version": VERSION,
    }
    return canonical_json_bytes(record) + b"\n", record


def _atomic_publish_no_replace(
    output: Path,
    payload: bytes,
    *,
    mode: int = 0o644,
) -> None:
    """Publish through an O_EXCL temporary and atomic no-replace hard link."""

    try:
        parent_info = output.parent.lstat()
    except OSError as error:
        raise ClosureBuildError("output parent is unavailable") from error
    if stat.S_ISLNK(parent_info.st_mode) or not stat.S_ISDIR(parent_info.st_mode):
        raise ClosureBuildError("output parent is not a direct directory")
    if output.exists() or output.is_symlink():
        raise ClosureBuildError("output already exists")
    descriptor, name = tempfile.mkstemp(
        dir=output.parent,
        prefix=f".{output.name}.",
    )
    temporary = Path(name)
    try:
        if os.name == "posix":
            os.fchmod(descriptor, mode)
        with os.fdopen(descriptor, "wb") as stream:
            descriptor = -1
            stream.write(payload)
            stream.flush()
            os.fsync(stream.fileno())
        try:
            os.link(temporary, output, follow_symlinks=False)
        except (FileExistsError, OSError) as error:
            if output.exists() or output.is_symlink():
                raise ClosureBuildError("output already exists") from error
            raise ClosureBuildError(
                "output cannot be atomically published without replacement"
            ) from error
        temporary.unlink()
        published, _identity, _fingerprint = _read_stable_regular(
            output,
            maximum=len(payload),
            context="published closure record",
            expected_mode="0644",
        )
        if published != payload:
            raise ClosureBuildError("published closure bytes differ")
        if os.name == "posix":
            directory = os.open(output.parent, os.O_RDONLY)
            try:
                os.fsync(directory)
            finally:
                os.close(directory)
    finally:
        if descriptor >= 0:
            os.close(descriptor)
        temporary.unlink(missing_ok=True)


VerifierCallable = Callable[[Path, Path | None], dict[str, object]]


def build_closure_record(
    *,
    workspace: Path,
    receipt_path: Path,
    sidecar_path: Path,
    same_host_verification_path: Path,
    output: Path,
    _verify_same_host: VerifierCallable | None = None,
) -> dict[str, object]:
    """Replay same-host verification and exclusively create one closure file."""

    try:
        root = workspace.resolve(strict=True)
    except OSError as error:
        raise ClosureBuildError("workspace is unavailable") from error
    if not stat.S_ISDIR(root.lstat().st_mode):
        raise ClosureBuildError("workspace is not a directory")
    expected_output = root / Path(CLOSURE_RELATIVE_PATH)
    if output.resolve(strict=False) != expected_output:
        raise ClosureBuildError(
            "closure output is not the exact workspace provenance path"
        )
    if receipt_path.resolve(strict=False) != CAMPAIGN_ROOT / RECEIPT_NAME:
        raise ClosureBuildError("generic receipt is not at the campaign path")
    if sidecar_path.resolve(strict=False) != CAMPAIGN_ROOT / SIDECAR_NAME:
        raise ClosureBuildError("generic sidecar is not at the campaign path")
    try:
        verification_parent = same_host_verification_path.parent.resolve(strict=True)
    except OSError as error:
        raise ClosureBuildError(
            "same-host verification parent is unavailable"
        ) from error
    if verification_parent != CAMPAIGN_ROOT:
        raise ClosureBuildError(
            "same-host verification is not retained at the campaign root"
        )

    receipt_payload, _receipt_identity, receipt_fingerprint = _read_stable_regular(
        receipt_path,
        maximum=MAX_RECEIPT_BYTES,
        context="generic receipt",
        expected_mode="0600",
    )
    sidecar_payload, _sidecar_identity, sidecar_fingerprint = _read_stable_regular(
        sidecar_path,
        maximum=MAX_SIDECAR_BYTES,
        context="generic receipt sidecar",
        expected_mode="0600",
    )
    verification_payload, _verification_identity, verification_fingerprint = (
        _read_stable_regular(
            same_host_verification_path,
            maximum=MAX_VERIFICATION_BYTES,
            context="same-host verification",
            expected_mode="0600",
        )
    )
    claim_path = receipt_path.with_name(CLAIM_NAME)
    claim_payload, _claim_identity, claim_fingerprint = _read_stable_regular(
        claim_path,
        maximum=MAX_CLAIM_BYTES,
        context="generic one-shot claim",
        expected_mode="0600",
    )
    if claim_payload != CLAIM_BYTES:
        raise ClosureBuildError("generic one-shot claim bytes differ")

    verifier_continuity: (
        tuple[Path, bytes, tuple[int, int, int, int, int, int, int]] | None
    ) = None
    if _verify_same_host is None:
        verifier, verifier_path, verifier_payload, verifier_fingerprint = (
            _load_verifier(root)
        )
        verifier_continuity = (
            verifier_path,
            verifier_payload,
            verifier_fingerprint,
        )

        def verify(receipt: Path, sidecar: Path | None) -> dict[str, object]:
            result = verifier.verify_receipt_artifacts(
                receipt,
                sidecar,
                same_host=True,
            )
            if type(result) is not dict:
                raise ClosureBuildError("generic verifier result is not an object")
            return result

    else:
        verify = _verify_same_host
    try:
        verifier_result = verify(receipt_path, sidecar_path)
    except ClosureBuildError:
        raise
    except Exception as error:
        raise ClosureBuildError("same-host generic verifier replay failed") from error
    if type(verifier_result) is not dict:
        raise ClosureBuildError("same-host generic verifier result is not an object")

    _reread_unchanged(
        receipt_path,
        maximum=MAX_RECEIPT_BYTES,
        context="generic receipt",
        expected_payload=receipt_payload,
        expected_fingerprint=receipt_fingerprint,
        expected_mode="0600",
    )
    _reread_unchanged(
        sidecar_path,
        maximum=MAX_SIDECAR_BYTES,
        context="generic receipt sidecar",
        expected_payload=sidecar_payload,
        expected_fingerprint=sidecar_fingerprint,
        expected_mode="0600",
    )
    _reread_unchanged(
        same_host_verification_path,
        maximum=MAX_VERIFICATION_BYTES,
        context="same-host verification",
        expected_payload=verification_payload,
        expected_fingerprint=verification_fingerprint,
        expected_mode="0600",
    )
    _reread_unchanged(
        claim_path,
        maximum=MAX_CLAIM_BYTES,
        context="generic one-shot claim",
        expected_payload=claim_payload,
        expected_fingerprint=claim_fingerprint,
        expected_mode="0600",
    )
    if verifier_continuity is not None:
        verifier_path, verifier_payload, verifier_fingerprint = verifier_continuity
        _reread_unchanged(
            verifier_path,
            maximum=MAX_VERIFIER_BYTES,
            context="generic verifier",
            expected_payload=verifier_payload,
            expected_fingerprint=verifier_fingerprint,
            expected_mode="0644",
        )

    payload, record = assemble_closure_bytes(
        receipt_payload,
        sidecar_payload,
        verification_payload,
        verifier_result=verifier_result,
    )
    _atomic_publish_no_replace(output, payload)
    return {
        "closure_sha256": hashlib.sha256(payload).hexdigest(),
        "commit_a": record["commit_a"],
        "compatibility_established": True,
        "output": str(output),
        "size_bytes": len(payload),
        "status": "built",
        "tree_a": record["tree_a"],
    }


def _parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description=(
            "Replay the same-host generic verifier and build the compact "
            "D0R1 compatibility closure."
        )
    )
    parser.add_argument("--workspace", required=True, type=Path)
    parser.add_argument("--receipt", required=True, type=Path)
    parser.add_argument("--sidecar", required=True, type=Path)
    parser.add_argument("--same-host-verification", required=True, type=Path)
    parser.add_argument("--output", required=True, type=Path)
    return parser


def main(argv: list[str] | None = None) -> int:
    arguments = _parser().parse_args(argv)
    try:
        result = build_closure_record(
            workspace=arguments.workspace,
            receipt_path=arguments.receipt,
            sidecar_path=arguments.sidecar,
            same_host_verification_path=arguments.same_host_verification,
            output=arguments.output,
        )
    except (ClosureBuildError, OSError, ValueError) as error:
        message = " ".join(str(error).split())[:512]
        print(f"D0R1 compatibility closure rejected: {message}", file=sys.stderr)
        return 2
    print(canonical_json_bytes(result).decode("ascii"))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
