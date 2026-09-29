"""Build the nonadvancing D0R2 generic-compatibility closure record.

The builder consumes an already-retained successful receipt, its sidecar,
and two independently retained verifier records.  It replays the frozen
verifier in both offline and same-host modes and requires the canonical replay
bytes to equal the corresponding retained bytes before publishing one compact
cross-binding record.  It never launches the compiler, simulator, runtime, or
WSE workload.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import stat
import sys
import tempfile
from collections.abc import Callable
from pathlib import Path
from types import ModuleType
from typing import Final, NamedTuple

REPOSITORY_ROOT: Final = Path(__file__).resolve().parents[1]
VERIFIER_RELATIVE_PATH: Final = Path(
    "tools/verify_exp016_d0r2_generic_compat_receipt.py"
)
VERIFIER_SHA256: Final = (
    "eefabd745ba140a9132b09c22009ae194c0b6ffc8227eedc5aa07e166dc659f5"
)
CLOSURE_RELATIVE_PATH: Final = Path(
    "provenance/d0r2/exp016-d0r2-compat-v2-run-001-record-v1.json"
)
SCHEMA_RELATIVE_PATH: Final = Path(
    "provenance/d0r2/exp016-d0r2-generic-compat-closure-schema-v1.json"
)

SCHEMA: Final = "waferqeq.experiment016.d0r2-generic-compatibility-closure.v1"
VERSION: Final = 1
RECEIPT_SCHEMA: Final = "waferqeq.exp016.d0r2-generic-compatibility-receipt.v2"
RECEIPT_VERSION: Final = 2
VERIFICATION_SCHEMA: Final = (
    "waferqeq.exp016.d0r2-generic-compatibility-verification.v2"
)
VERIFICATION_VERSION: Final = 2
EXPECTED_ORIGIN: Final = "https://github.com/eyupbasaran/wafer-qeq.git"
CAMPAIGN_ROOT: Final = Path(
    "/home/ubuntu/wafer-qeq-evidence/exp016-d0r2-compat-v2/run-001"
)
RECEIPT_NAME: Final = "exp016-d0r2-generic-compat-receipt.json"
SIDECAR_NAME: Final = "exp016-d0r2-generic-compat-receipt.sha256"
OFFLINE_VERIFICATION_NAME: Final = (
    "exp016-d0r2-generic-compat-verification-offline.json"
)
SAME_HOST_VERIFICATION_NAME: Final = (
    "exp016-d0r2-generic-compat-verification-same-host.json"
)
CLAIM_NAME: Final = "attempt.claim"
CLAIM_BYTES: Final = b"waferqeq-exp016-d0r2-compat-v2-attempt run-001\n"
COMPAT_SOURCE_TAG: Final = "private-d0r2-exp016-compat-source-v2"
SUCCESS_INTERPRETATION: Final = (
    "Success establishes only syntax compatibility for this exact independent "
    "1x1 program and toolchain; neither outcome authorizes a WaferQEq target "
    "compile, F0, science, performance, runtime, simulation, or WSE execution."
)

MAX_RECEIPT_BYTES: Final = 64 * 1024 * 1024
MAX_VERIFICATION_BYTES: Final = 1024 * 1024
MAX_SIDECAR_BYTES: Final = 4096
MAX_CLAIM_BYTES: Final = 4096
MAX_VERIFIER_BYTES: Final = 4 * 1024 * 1024
HEX40: Final = re.compile(r"[0-9a-f]{40}")
HEX64: Final = re.compile(r"[0-9a-f]{64}")
TAG_NAME: Final = re.compile(
    r"private-d0r2-exp016-compat-source-v[1-9][0-9]*(?:-[a-z0-9][a-z0-9-]*)?"
)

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
    """The retained D0R2 evidence cannot produce the closure record."""


class SourcePolicy(NamedTuple):
    """Source identity constants supplied by the exact frozen verifier."""

    compatibility_tag: str
    expected_origin: str = EXPECTED_ORIGIN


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


FileFingerprint = tuple[int, int, int, int, int, int, int]


def _snapshot(info: os.stat_result) -> FileFingerprint:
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
) -> tuple[bytes, dict[str, object], FileFingerprint]:
    """Boundedly read one non-linked regular file with stable identity."""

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
    expected_fingerprint: FileFingerprint,
    expected_mode: str | None = None,
) -> None:
    payload, _identity, fingerprint = _read_stable_regular(
        path,
        maximum=maximum,
        context=context,
        expected_mode=expected_mode,
    )
    if payload != expected_payload or fingerprint != expected_fingerprint:
        raise ClosureBuildError(f"{context} changed during verifier replay")


def _require_keys(
    value: object,
    expected: set[str],
    *,
    context: str,
) -> dict[str, object]:
    if type(value) is not dict or set(value) != expected:
        raise ClosureBuildError(f"{context} fields differ")
    return value


def _git_id(value: object, *, context: str) -> str:
    if type(value) is not str or HEX40.fullmatch(value) is None:
        raise ClosureBuildError(f"{context} is not a Git object ID")
    return value


def _verification_expected(
    *,
    receipt_sha256: str,
    sidecar_sha256: str,
    same_host: bool,
) -> dict[str, object]:
    return {
        "advances_to_d0r2_target_compile": False,
        "authority": AUTHORITY,
        "compatibility_established": True,
        "offline_nonadvancing": not same_host,
        "receipt_sha256": receipt_sha256,
        "same_host_checks_performed": same_host,
        "same_host_relevant_processes": [] if same_host else None,
        "schema": VERIFICATION_SCHEMA,
        "sidecar_sha256": sidecar_sha256,
        "status": "verified-generic-toolchain-syntax-compatible",
        "version": VERIFICATION_VERSION,
    }


def _validate_success_receipt(
    receipt: dict[str, object],
    *,
    source_policy: SourcePolicy,
) -> dict[str, str]:
    if (
        receipt.get("schema") != RECEIPT_SCHEMA
        or receipt.get("version") != RECEIPT_VERSION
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
    if claim != {
        "mode_octal": "0600",
        "path": expected_claim_path,
        "resolved_path": expected_claim_path,
        "sha256": hashlib.sha256(CLAIM_BYTES).hexdigest(),
        "size_bytes": len(CLAIM_BYTES),
    }:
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
            "advances_to_d0r2_target_compile",
            "compatibility_established",
            "interpretation",
            "reason_codes",
            "status",
        },
        context="generic outcome",
    )
    if outcome != {
        "advances_to_d0r2_target_compile": False,
        "compatibility_established": True,
        "interpretation": SUCCESS_INTERPRETATION,
        "reason_codes": [],
        "status": "generic-toolchain-syntax-compatible",
    }:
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
    commit = _git_id(git["commit"], context="source commit")
    tree = _git_id(git["tree"], context="source tree")
    tag_object = _git_id(git["tag_object"], context="source tag object")
    if (
        git["origin"] != source_policy.expected_origin
        or git["tag"] != source_policy.compatibility_tag
        or git["exact_head_tags"] != [source_policy.compatibility_tag]
        or git["detached_head"] is not True
        or git["worktree_clean"] is not True
    ):
        raise ClosureBuildError("generic Git custody differs")
    return {
        "commit": commit,
        "origin": source_policy.expected_origin,
        "tag": source_policy.compatibility_tag,
        "tag_object": tag_object,
        "tree": tree,
    }


def assemble_closure_bytes(
    receipt_payload: bytes,
    sidecar_payload: bytes,
    claim_payload: bytes,
    offline_verification_payload: bytes,
    same_host_verification_payload: bytes,
    *,
    offline_replay_payload: bytes,
    same_host_replay_payload: bytes,
    source_policy: SourcePolicy,
) -> tuple[bytes, dict[str, object]]:
    """Assemble deterministic closure bytes from fully verified artifacts."""

    receipt = parse_canonical_json(receipt_payload, context="generic receipt")
    offline = parse_canonical_json(
        offline_verification_payload,
        context="offline verification",
    )
    same_host = parse_canonical_json(
        same_host_verification_payload,
        context="same-host verification",
    )
    if claim_payload != CLAIM_BYTES:
        raise ClosureBuildError("generic one-shot claim bytes differ")
    receipt_sha256 = hashlib.sha256(receipt_payload).hexdigest()
    sidecar_sha256 = hashlib.sha256(sidecar_payload).hexdigest()
    expected_sidecar = f"{receipt_sha256}  {RECEIPT_NAME}\n".encode("ascii")
    if sidecar_payload != expected_sidecar:
        raise ClosureBuildError("generic receipt sidecar differs")
    if offline_verification_payload != offline_replay_payload:
        raise ClosureBuildError(
            "retained offline verification differs from live verifier replay bytes"
        )
    if same_host_verification_payload != same_host_replay_payload:
        raise ClosureBuildError(
            "retained same-host verification differs from live verifier replay bytes"
        )
    if offline_verification_payload == same_host_verification_payload:
        raise ClosureBuildError("offline and same-host verification records coincide")
    if offline != _verification_expected(
        receipt_sha256=receipt_sha256,
        sidecar_sha256=sidecar_sha256,
        same_host=False,
    ):
        raise ClosureBuildError("offline compatibility verification differs")
    if same_host != _verification_expected(
        receipt_sha256=receipt_sha256,
        sidecar_sha256=sidecar_sha256,
        same_host=True,
    ):
        raise ClosureBuildError("same-host compatibility verification differs")
    source = _validate_success_receipt(receipt, source_policy=source_policy)
    artifact_rows = {
        "attempt_claim": {
            "filename": CLAIM_NAME,
            "sha256": hashlib.sha256(claim_payload).hexdigest(),
            "size_bytes": len(claim_payload),
        },
        "offline_verification": {
            "filename": OFFLINE_VERIFICATION_NAME,
            "sha256": hashlib.sha256(offline_verification_payload).hexdigest(),
            "size_bytes": len(offline_verification_payload),
        },
        "receipt": {
            "filename": RECEIPT_NAME,
            "sha256": receipt_sha256,
            "size_bytes": len(receipt_payload),
        },
        "receipt_sidecar": {
            "filename": SIDECAR_NAME,
            "sha256": sidecar_sha256,
            "size_bytes": len(sidecar_payload),
        },
        "same_host_verification": {
            "filename": SAME_HOST_VERIFICATION_NAME,
            "sha256": hashlib.sha256(same_host_verification_payload).hexdigest(),
            "size_bytes": len(same_host_verification_payload),
        },
    }
    record: dict[str, object] = {
        "advances_to_d0r2_target_compile": False,
        "artifacts": artifact_rows,
        "authority": dict(AUTHORITY),
        "compatibility_established": True,
        "nonadvancing": True,
        "schema": SCHEMA,
        "source_custody": source,
        "verification": {
            "offline_nonadvancing": True,
            "offline_status": offline["status"],
            "same_host_checks_performed": True,
            "same_host_status": same_host["status"],
        },
        "version": VERSION,
    }
    return canonical_json_bytes(record) + b"\n", record


def _source_policy_from_verifier(verifier: ModuleType) -> SourcePolicy:
    checks = {
        "CAMPAIGN_ROOT": CAMPAIGN_ROOT,
        "CLAIM_BYTES": CLAIM_BYTES,
        "CLAIM_NAME": CLAIM_NAME,
        "EXPECTED_ORIGIN": EXPECTED_ORIGIN,
        "RECEIPT_NAME": RECEIPT_NAME,
        "RECEIPT_SCHEMA": RECEIPT_SCHEMA,
        "RECEIPT_VERSION": RECEIPT_VERSION,
        "RESULT_SCHEMA": VERIFICATION_SCHEMA,
        "RESULT_VERSION": VERIFICATION_VERSION,
        "SIDECAR_NAME": SIDECAR_NAME,
    }
    for name, expected in checks.items():
        if getattr(verifier, name, None) != expected:
            raise ClosureBuildError(f"generic verifier constant differs: {name}")
    tag = getattr(verifier, "COMPAT_SOURCE_TAG", None)
    if (
        tag != COMPAT_SOURCE_TAG
        or type(tag) is not str
        or TAG_NAME.fullmatch(tag) is None
    ):
        raise ClosureBuildError("generic verifier compatibility tag is invalid")
    return SourcePolicy(compatibility_tag=tag)


def _load_verifier(
    workspace: Path,
) -> tuple[ModuleType, SourcePolicy, Path, bytes, FileFingerprint]:
    path = workspace / VERIFIER_RELATIVE_PATH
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
    if hashlib.sha256(payload).hexdigest() != VERIFIER_SHA256:
        raise ClosureBuildError("generic verifier digest differs")
    module = ModuleType("_waferqeq_exp016_d0r2_generic_verifier_for_closure")
    module.__file__ = str(path)
    module.__package__ = ""
    try:
        code = compile(payload, str(path), "exec", dont_inherit=True, optimize=0)
        exec(code, module.__dict__)  # noqa: S102 - authenticated frozen bytes
    except Exception as error:
        raise ClosureBuildError("generic verifier import failed") from error
    if not callable(getattr(module, "verify_receipt_artifacts", None)):
        raise ClosureBuildError("generic verifier interface is absent")
    return module, _source_policy_from_verifier(module), path, payload, fingerprint


def _atomic_publish_no_replace(
    output: Path,
    payload: bytes,
    *,
    mode: int = 0o644,
) -> None:
    """Publish by O_EXCL temporary creation and atomic no-replace hard link."""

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


VerifierCallable = Callable[[Path, Path | None, bool], dict[str, object]]


def build_closure_record(
    *,
    workspace: Path,
    receipt_path: Path,
    sidecar_path: Path,
    offline_verification_path: Path,
    same_host_verification_path: Path,
    output: Path,
    _verify: VerifierCallable | None = None,
    _source_policy: SourcePolicy | None = None,
) -> dict[str, object]:
    """Replay both verifier modes and exclusively create one closure file."""

    try:
        root = workspace.resolve(strict=True)
    except OSError as error:
        raise ClosureBuildError("workspace is unavailable") from error
    if not stat.S_ISDIR(root.lstat().st_mode):
        raise ClosureBuildError("workspace is not a directory")
    if _verify is None:
        try:
            exact_root = REPOSITORY_ROOT.resolve(strict=True)
        except OSError as error:
            raise ClosureBuildError("co-resident repository root is unavailable") from error
        if root != exact_root:
            raise ClosureBuildError(
                "production closure requires the co-resident repository workspace"
            )
    expected_output = root / CLOSURE_RELATIVE_PATH
    if output.resolve(strict=False) != expected_output:
        raise ClosureBuildError(
            "closure output is not the exact workspace provenance path"
        )
    expected_paths = {
        receipt_path: RECEIPT_NAME,
        sidecar_path: SIDECAR_NAME,
        offline_verification_path: OFFLINE_VERIFICATION_NAME,
        same_host_verification_path: SAME_HOST_VERIFICATION_NAME,
    }
    for path, name in expected_paths.items():
        if path.name != name or path.resolve(strict=False).parent != CAMPAIGN_ROOT:
            raise ClosureBuildError(f"{name} is not retained at the campaign root")

    evidence_specs = (
        (receipt_path, MAX_RECEIPT_BYTES, "generic receipt"),
        (sidecar_path, MAX_SIDECAR_BYTES, "generic receipt sidecar"),
        (
            offline_verification_path,
            MAX_VERIFICATION_BYTES,
            "offline verification",
        ),
        (
            same_host_verification_path,
            MAX_VERIFICATION_BYTES,
            "same-host verification",
        ),
        (receipt_path.with_name(CLAIM_NAME), MAX_CLAIM_BYTES, "one-shot claim"),
    )
    snapshots: dict[Path, tuple[bytes, FileFingerprint, int, str]] = {}
    for path, maximum, context in evidence_specs:
        payload, _identity, fingerprint = _read_stable_regular(
            path,
            maximum=maximum,
            context=context,
            expected_mode="0600",
        )
        snapshots[path] = (payload, fingerprint, maximum, context)
    claim_path = receipt_path.with_name(CLAIM_NAME)
    if snapshots[claim_path][0] != CLAIM_BYTES:
        raise ClosureBuildError("generic one-shot claim bytes differ")

    verifier_continuity: tuple[Path, bytes, FileFingerprint] | None = None
    if _verify is None:
        verifier, policy, verifier_path, verifier_payload, verifier_fingerprint = (
            _load_verifier(root)
        )
        verifier_continuity = (
            verifier_path,
            verifier_payload,
            verifier_fingerprint,
        )

        def verify(
            receipt: Path,
            sidecar: Path | None,
            same_host: bool,
        ) -> dict[str, object]:
            result = verifier.verify_receipt_artifacts(
                receipt,
                sidecar,
                same_host=same_host,
            )
            if type(result) is not dict:
                raise ClosureBuildError("generic verifier result is not an object")
            return result

    else:
        if _source_policy is None:
            raise ClosureBuildError("injected verifier lacks an exact source policy")
        verify = _verify
        policy = _source_policy

    replay_payloads: dict[bool, bytes] = {}
    for same_host in (False, True):
        try:
            result = verify(receipt_path, sidecar_path, same_host)
        except ClosureBuildError:
            raise
        except Exception as error:
            mode = "same-host" if same_host else "offline"
            raise ClosureBuildError(f"{mode} generic verifier replay failed") from error
        if type(result) is not dict:
            raise ClosureBuildError("generic verifier result is not an object")
        try:
            replay_payloads[same_host] = canonical_json_bytes(result) + b"\n"
        except (TypeError, ValueError) as error:
            raise ClosureBuildError(
                "generic verifier result is not canonicalizable"
            ) from error

    for path, (payload, fingerprint, maximum, context) in snapshots.items():
        _reread_unchanged(
            path,
            maximum=maximum,
            context=context,
            expected_payload=payload,
            expected_fingerprint=fingerprint,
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
        snapshots[receipt_path][0],
        snapshots[sidecar_path][0],
        snapshots[claim_path][0],
        snapshots[offline_verification_path][0],
        snapshots[same_host_verification_path][0],
        offline_replay_payload=replay_payloads[False],
        same_host_replay_payload=replay_payloads[True],
        source_policy=policy,
    )
    _atomic_publish_no_replace(output, payload)
    source = record["source_custody"]
    assert isinstance(source, dict)
    return {
        "closure_sha256": hashlib.sha256(payload).hexdigest(),
        "commit": source["commit"],
        "compatibility_established": True,
        "nonadvancing": True,
        "output": str(output),
        "size_bytes": len(payload),
        "status": "built",
        "tree": source["tree"],
    }


def _parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description=(
            "Replay offline and same-host D0R2 verifiers and build the "
            "nonadvancing generic-compatibility closure."
        )
    )
    parser.add_argument("--workspace", required=True, type=Path)
    parser.add_argument("--receipt", required=True, type=Path)
    parser.add_argument("--sidecar", required=True, type=Path)
    parser.add_argument("--offline-verification", required=True, type=Path)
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
            offline_verification_path=arguments.offline_verification,
            same_host_verification_path=arguments.same_host_verification,
            output=arguments.output,
        )
    except (ClosureBuildError, OSError, ValueError) as error:
        message = " ".join(str(error).split())[:512]
        print(f"D0R2 compatibility closure rejected: {message}", file=sys.stderr)
        return 2
    print(canonical_json_bytes(result).decode("ascii"))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
