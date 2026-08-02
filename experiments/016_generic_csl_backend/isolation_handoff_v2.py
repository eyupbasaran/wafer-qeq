"""Authority-free source model for the disabled Experiment016 Linux handoff.

This module validates bytes.  It cannot open a trust root, construct a child
command, create a namespace or cgroup, spawn a process, or authorize a compile.
The checked-in v2 contract is explicitly unqualified and contains unresolved
requirements.  Static assertions and parsed frames are not runtime evidence.
"""

from __future__ import annotations

from dataclasses import dataclass, field
import hashlib
import json
import re
from typing import Mapping, NoReturn, Sequence


PROTOCOL_VERSION = 2
DEVELOPMENT_CLASSIFICATION = "development-source-model-only"
CONTRACT_SCHEMA = "waferqeq.exp016.external-isolation-contract.v2"
CONTROL_FRAME_SCHEMA = "waferqeq.exp016.isolation-control-frame.v2"

EXTERNAL_ISOLATION_LAUNCH_READY = False
FD_PINNED_EXECUTION_READY = False
PRIVILEGED_HOST_QUALIFIED = False
INERT_PROBE_OPERATION_READY = False
COMPILE_OPERATION_READY = False
REGISTERED_LAUNCH_PROFILE = None
REGISTERED_QUALIFICATION_RECEIPT = None
BOOLEAN_ASSERTIONS_ARE_RUNTIME_PROOF = False

_MAX_JSON_BYTES = 64 * 1024
_MAX_DEPTH = 12
_MAX_ITEMS = 512
_MAX_STRING_BYTES = 8192
_MAX_STREAM_BYTES = 64 * 1024**2
_SHA256_RE = re.compile(r"[0-9a-f]{64}\Z")
_NONCE_RE = re.compile(r"[0-9a-f]{64}\Z")


class IsolationHandoffError(ValueError):
    """Base class for a rejected source-only handoff artifact."""


class CanonicalJsonError(IsolationHandoffError):
    """The input is not bounded canonical JSON."""


class ContractValidationError(IsolationHandoffError):
    """The development contract is incomplete, mutated, or legacy."""


class FrameValidationError(IsolationHandoffError):
    """A control frame or its transcript binding is invalid."""


class ToxicEnvironmentError(IsolationHandoffError):
    """Host-controlled process state attempted to cross the handoff."""


@dataclass(frozen=True, slots=True)
class FdRole:
    """One fixed descriptor role in the prospective native ABI."""

    fd: int
    role: str
    kind: str
    access: str


FIXED_FD_ROLES = (
    FdRole(3, "canonical_request", "regular-file", "read-only-sealed"),
    FdRole(
        4,
        "control_sock_seqpacket",
        "AF_UNIX-SOCK_SEQPACKET",
        "bidirectional",
    ),
    FdRole(5, "sealed_source_root", "O_PATH-directory", "read-only-immutable"),
    FdRole(6, "fresh_campaign_root", "O_PATH-directory", "write-confined"),
    FdRole(
        7,
        "apptainer_executable",
        "ELF-regular-file",
        "execute-held-inode",
    ),
    FdRole(8, "sdk_sif", "SIF-regular-file", "read-only-held-inode"),
    FdRole(
        9,
        "executable_closure_manifest",
        "regular-file",
        "read-only-sealed",
    ),
)

_FALSE_ELIGIBILITY = {
    "compiler_trusted": False,
    "execution_eligible": False,
    "independently_audited": False,
    "production_eligible": False,
    "simulator_launch_authorized": False,
    "timing_eligible": False,
    "wse_launch_authorized": False,
}

_CONTRACT_GATES = {
    "compile_operation_ready": False,
    "external_isolation_launch_ready": False,
    "fd_pinned_execution_ready": False,
    "inert_probe_operation_ready": False,
    "native_launcher_ready": False,
    "observation_invocation_ready": False,
    "privileged_host_qualified": False,
    "registered_launch_profile": None,
    "registered_qualification_receipt": None,
    "registered_trust_roots": None,
    **_FALSE_ELIGIBILITY,
}

_REQUIRED_MECHANISMS = [
    "active-network-denial-matrix-and-private-netns",
    "complete-apptainer-loader-helper-config-closure",
    "fd-exec-held-launcher-and-apptainer-inodes",
    "fixed-literal-environment-with-toxic-key-rejection",
    "immutable-root-owned-source-and-sdk-custody",
    "independent-raw-kernel-attestation-verifier",
    "private-user-mount-pid-ipc-uts-network-namespaces",
    "ready-go-terminal-request-and-hash-chain",
    "recursive-private-mounts-source-ro-campaign-only-host-rw",
    "worker-born-with-clone3-into-cgroup-and-pidfd",
    "whole-tree-cgroup-kill-reap-populated-zero-cleanup",
]

_UNRESOLVED = [
    "apptainer-execution-closure",
    "cgroup-memory-pid-and-deadline-values",
    "direct-in-sif-python-cslc-argv",
    "immutable-source-and-sdk-custody-location",
    "native-launcher-production-identity",
    "privileged-host-qualification-receipt",
    "runtime-attestation-independent-verifier",
    "sdk-wrapper-semantics-and-in-image-paths",
]

_LITERAL_ENVIRONMENT = {
    "HOME": "/work/home",
    "LANG": "C",
    "LC_ALL": "C",
    "PATH": "/usr/bin:/bin",
    "PYTHONHASHSEED": "0",
    "TZ": "UTC",
}

_TOXIC_EXACT = frozenset(
    {
        "BASH_ENV",
        "CMADDR",
        "CS_IP_ADDR",
        "DOCKER_HOST",
        "ENV",
        "GCONV_PATH",
        "HOME",
        "HTTP_PROXY",
        "HTTPS_PROXY",
        "KUBECONFIG",
        "LD_LIBRARY_PATH",
        "LD_PRELOAD",
        "NO_PROXY",
        "PATH",
        "PYTHONHOME",
        "PYTHONINSPECT",
        "PYTHONPATH",
        "PYTHONSTARTUP",
        "SSH_AUTH_SOCK",
    }
)
_TOXIC_PREFIXES = (
    "APPTAINERENV_",
    "AWS_",
    "AZURE_",
    "GCP_",
    "GOOGLE_",
    "LD_",
    "PYTHON",
    "SINGULARITYENV_",
)


def _fd_role_mapping() -> list[dict[str, object]]:
    return [
        {
            "access": role.access,
            "fd": role.fd,
            "kind": role.kind,
            "role": role.role,
        }
        for role in FIXED_FD_ROLES
    ]


def _expected_contract() -> dict[str, object]:
    return {
        "classification": DEVELOPMENT_CLASSIFICATION,
        "fd_roles": _fd_role_mapping(),
        "gates": dict(_CONTRACT_GATES),
        "profile": "development-unqualified",
        "protocol": {
            "frame_schema": CONTROL_FRAME_SCHEMA,
            "hash_chain": "sha256-of-prior-canonical-frame-bytes",
            "sequence": ["READY", "GO", "TERMINAL"],
            "transport": "AF_UNIX-SOCK_SEQPACKET",
        },
        "required_mechanisms": list(_REQUIRED_MECHANISMS),
        "runtime_proof_present": False,
        "schema": CONTRACT_SCHEMA,
        "unresolved": list(_UNRESOLVED),
        "version": PROTOCOL_VERSION,
    }


def _reject_float(_value: str) -> NoReturn:
    raise CanonicalJsonError("floating-point JSON numbers are forbidden")


def _reject_constant(_value: str) -> NoReturn:
    raise CanonicalJsonError("non-finite JSON constants are forbidden")


def _parse_integer(value: str) -> int:
    if len(value) > 20:
        raise CanonicalJsonError("JSON integer exceeds its lexical bound")
    parsed = int(value, 10)
    if not -(2**63) <= parsed <= 2**63 - 1:
        raise CanonicalJsonError("JSON integer exceeds signed-64 range")
    return parsed


def _reject_duplicate_members(
    pairs: list[tuple[str, object]],
) -> dict[str, object]:
    result: dict[str, object] = {}
    for key, value in pairs:
        if key in result:
            raise CanonicalJsonError(f"duplicate JSON member: {key!r}")
        result[key] = value
    return result


def _walk_bounded_json(
    value: object,
    *,
    depth: int,
    count: list[int],
) -> None:
    if depth > _MAX_DEPTH:
        raise CanonicalJsonError("JSON nesting exceeds its exact bound")
    count[0] += 1
    if count[0] > _MAX_ITEMS:
        raise CanonicalJsonError("JSON item count exceeds its exact bound")
    if value is None or type(value) in (bool, int):
        return
    if type(value) is str:
        encoded = value.encode("utf-8")
        if len(encoded) > _MAX_STRING_BYTES:
            raise CanonicalJsonError("JSON string exceeds its byte bound")
        if any(character < " " or character > "~" for character in value):
            raise CanonicalJsonError("JSON strings must be printable ASCII")
        return
    if type(value) is list:
        for item in value:
            _walk_bounded_json(item, depth=depth + 1, count=count)
        return
    if type(value) is dict:
        for key, item in value.items():
            if type(key) is not str:
                raise CanonicalJsonError("JSON object key is not a string")
            _walk_bounded_json(key, depth=depth + 1, count=count)
            _walk_bounded_json(item, depth=depth + 1, count=count)
        return
    raise CanonicalJsonError(f"unsupported JSON value type: {type(value).__name__}")


def _canonical_json_bytes(value: object) -> bytes:
    _walk_bounded_json(value, depth=0, count=[0])
    try:
        return json.dumps(
            value,
            allow_nan=False,
            ensure_ascii=True,
            separators=(",", ":"),
            sort_keys=True,
        ).encode("ascii")
    except (TypeError, ValueError, RecursionError) as exc:
        raise CanonicalJsonError("value cannot be encoded as canonical JSON") from exc


def _strict_json_object(payload: bytes, *, context: str) -> dict[str, object]:
    if type(payload) is not bytes:
        raise TypeError(f"{context} payload must be exact bytes")
    if not payload or len(payload) > _MAX_JSON_BYTES:
        raise CanonicalJsonError(f"{context} size is outside its exact bound")
    if payload.startswith(b"\xef\xbb\xbf"):
        raise CanonicalJsonError(f"{context} has a forbidden UTF-8 BOM")
    try:
        text = payload.decode("utf-8", errors="strict")
        value = json.loads(
            text,
            object_pairs_hook=_reject_duplicate_members,
            parse_constant=_reject_constant,
            parse_float=_reject_float,
            parse_int=_parse_integer,
        )
    except IsolationHandoffError:
        raise
    except (
        UnicodeDecodeError,
        json.JSONDecodeError,
        RecursionError,
        ValueError,
    ) as exc:
        raise CanonicalJsonError(f"{context} is not strict JSON") from exc
    _walk_bounded_json(value, depth=0, count=[0])
    if type(value) is not dict:
        raise CanonicalJsonError(f"{context} must be a JSON object")
    if _canonical_json_bytes(value) != payload:
        raise CanonicalJsonError(f"{context} is not canonical JSON")
    return value


def _exact_equal(left: object, right: object) -> bool:
    if type(left) is not type(right):
        return False
    if type(left) is dict:
        if set(left) != set(right):
            return False
        return all(_exact_equal(left[key], right[key]) for key in left)
    if type(left) is list:
        return len(left) == len(right) and all(
            _exact_equal(a, b) for a, b in zip(left, right, strict=True)
        )
    return left == right


def _require_sha256(value: object, name: str) -> str:
    if type(value) is not str or not _SHA256_RE.fullmatch(value):
        raise FrameValidationError(f"{name} is not a canonical SHA-256")
    return value


def _require_nonce(value: object) -> str:
    if type(value) is not str or not _NONCE_RE.fullmatch(value):
        raise FrameValidationError("frame nonce is not canonical")
    return value


def _require_exact_keys(
    value: Mapping[str, object],
    expected: set[str],
    *,
    context: str,
) -> None:
    if set(value) != expected:
        raise FrameValidationError(f"{context} members are not exact")


def _validate_false_eligibility(value: object) -> None:
    if type(value) is not dict or not _exact_equal(value, _FALSE_ELIGIBILITY):
        raise FrameValidationError("frame eligibility is not exact and false")


@dataclass(frozen=True, slots=True)
class ValidatedDevelopmentContract:
    """Hash of the exact unqualified contract; never an execution grant."""

    sha256: str
    runtime_proof_present: bool = field(default=False, init=False)
    execution_eligible: bool = field(default=False, init=False)
    production_eligible: bool = field(default=False, init=False)


@dataclass(frozen=True, slots=True)
class ValidatedFrame:
    """One canonical request-bound control frame."""

    kind: str
    sequence: int
    sha256: str
    outcome: str | None
    execution_eligible: bool = field(default=False, init=False)


@dataclass(frozen=True, slots=True)
class ValidatedTranscript:
    """A complete hash-chained inert-probe transcript."""

    ready_sha256: str
    go_sha256: str
    terminal_sha256: str
    outcome: str
    execution_eligible: bool = field(default=False, init=False)
    timing_eligible: bool = field(default=False, init=False)
    production_eligible: bool = field(default=False, init=False)


def development_contract_bytes() -> bytes:
    """Return the only exact v2 development contract accepted by this source."""

    return _canonical_json_bytes(_expected_contract())


def fixed_fd_roles() -> tuple[FdRole, ...]:
    """Return the immutable prospective FD role tuple."""

    return FIXED_FD_ROLES


def literal_environment() -> dict[str, str]:
    """Return a fresh copy of the fixed child environment."""

    return dict(_LITERAL_ENVIRONMENT)


def validate_development_contract_bytes(
    payload: bytes,
) -> ValidatedDevelopmentContract:
    """Accept only the exact unqualified v2 contract.

    A successfully parsed result still states that no runtime proof exists.
    """

    value = _strict_json_object(payload, context="isolation contract")
    if not _exact_equal(value, _expected_contract()):
        schema = value.get("schema")
        if schema == "waferqeq.exp016.external-isolation-contract.v1":
            raise ContractValidationError(
                "legacy Boolean isolation assertions are not runtime proof"
            )
        raise ContractValidationError("isolation contract differs from exact v2")
    return ValidatedDevelopmentContract(
        sha256=hashlib.sha256(payload).hexdigest(),
    )


def _validate_ready_payload(value: object) -> None:
    if type(value) is not dict:
        raise FrameValidationError("READY payload must be an object")
    _require_exact_keys(
        value,
        {
            "contract_sha256",
            "eligibility",
            "fd_bundle_sha256",
            "kernel_attestation_sha256",
            "operation",
            "source_manifest_sha256",
            "trust_roots_sha256",
        },
        context="READY payload",
    )
    for name in (
        "contract_sha256",
        "fd_bundle_sha256",
        "kernel_attestation_sha256",
        "source_manifest_sha256",
        "trust_roots_sha256",
    ):
        _require_sha256(value[name], name)
    if value["operation"] != "inert-probe-only":
        raise FrameValidationError("READY operation is not inert-probe-only")
    _validate_false_eligibility(value["eligibility"])


def _validate_go_payload(value: object, *, prior_sha256: str) -> None:
    if type(value) is not dict:
        raise FrameValidationError("GO payload must be an object")
    _require_exact_keys(
        value,
        {
            "eligibility",
            "operation",
            "parent_validation",
            "ready_frame_sha256",
        },
        context="GO payload",
    )
    if value["operation"] != "inert-probe-only":
        raise FrameValidationError("GO operation is not inert-probe-only")
    if value["parent_validation"] != "accepted-for-inert-probe-only":
        raise FrameValidationError("GO parent validation is not exact")
    if _require_sha256(value["ready_frame_sha256"], "ready_frame_sha256") != (
        prior_sha256
    ):
        raise FrameValidationError("GO payload is not READY-bound")
    _validate_false_eligibility(value["eligibility"])


def _validate_terminal_payload(
    value: object,
    *,
    prior_sha256: str,
) -> str:
    if type(value) is not dict:
        raise FrameValidationError("TERMINAL payload must be an object")
    _require_exact_keys(
        value,
        {
            "cleanup_record_sha256",
            "eligibility",
            "go_frame_sha256",
            "operation",
            "outcome",
            "returncode",
            "stderr_bytes",
            "stderr_sha256",
            "stdout_bytes",
            "stdout_sha256",
        },
        context="TERMINAL payload",
    )
    for name in (
        "cleanup_record_sha256",
        "go_frame_sha256",
        "stderr_sha256",
        "stdout_sha256",
    ):
        _require_sha256(value[name], name)
    if value["go_frame_sha256"] != prior_sha256:
        raise FrameValidationError("TERMINAL payload is not GO-bound")
    if value["operation"] != "inert-probe-only":
        raise FrameValidationError("TERMINAL operation is not inert-probe-only")
    outcome = value["outcome"]
    if outcome not in {"failed-closed", "inert-probe-returned"}:
        raise FrameValidationError("TERMINAL outcome is not allowed")
    returncode = value["returncode"]
    if returncode is not None and (
        type(returncode) is not int or not -255 <= returncode <= 255
    ):
        raise FrameValidationError("TERMINAL returncode is outside its bound")
    for name in ("stdout_bytes", "stderr_bytes"):
        size = value[name]
        if type(size) is not int or not 0 <= size <= _MAX_STREAM_BYTES:
            raise FrameValidationError(f"{name} is outside its exact bound")
    _validate_false_eligibility(value["eligibility"])
    return outcome


def _validate_frame(
    payload: bytes,
    *,
    expected_kind: str,
    expected_sequence: int,
    expected_nonce: str,
    expected_request_sha256: str,
    expected_prior_sha256: str | None,
) -> ValidatedFrame:
    value = _strict_json_object(payload, context=f"{expected_kind} frame")
    _require_exact_keys(
        value,
        {
            "classification",
            "kind",
            "nonce",
            "payload",
            "prior_frame_sha256",
            "request_sha256",
            "schema",
            "sequence",
            "version",
        },
        context=f"{expected_kind} frame",
    )
    fixed = {
        "classification": DEVELOPMENT_CLASSIFICATION,
        "kind": expected_kind,
        "schema": CONTROL_FRAME_SCHEMA,
        "sequence": expected_sequence,
        "version": PROTOCOL_VERSION,
    }
    for name, expected in fixed.items():
        if type(value[name]) is not type(expected) or value[name] != expected:
            raise FrameValidationError(f"frame fixed field {name!r} differs")
    if _require_nonce(value["nonce"]) != expected_nonce:
        raise FrameValidationError("frame nonce is request-unbound")
    if _require_sha256(value["request_sha256"], "request_sha256") != (
        expected_request_sha256
    ):
        raise FrameValidationError("frame request SHA-256 is request-unbound")
    prior = value["prior_frame_sha256"]
    if prior is not None:
        _require_sha256(prior, "prior_frame_sha256")
    if prior != expected_prior_sha256:
        raise FrameValidationError("frame prior hash is not transcript-bound")
    outcome: str | None = None
    if expected_kind == "READY":
        _validate_ready_payload(value["payload"])
    elif expected_kind == "GO":
        assert expected_prior_sha256 is not None
        _validate_go_payload(value["payload"], prior_sha256=expected_prior_sha256)
    elif expected_kind == "TERMINAL":
        assert expected_prior_sha256 is not None
        outcome = _validate_terminal_payload(
            value["payload"],
            prior_sha256=expected_prior_sha256,
        )
    else:
        raise FrameValidationError("unknown expected control-frame kind")
    return ValidatedFrame(
        kind=expected_kind,
        sequence=expected_sequence,
        sha256=hashlib.sha256(payload).hexdigest(),
        outcome=outcome,
    )


def validate_control_transcript(
    frames: Sequence[bytes],
    *,
    expected_nonce: str,
    expected_request_sha256: str,
) -> ValidatedTranscript:
    """Validate exactly READY -> GO -> TERMINAL for one inert probe."""

    if type(frames) is not tuple or len(frames) != 3:
        raise FrameValidationError("control transcript must be an exact 3-tuple")
    _require_nonce(expected_nonce)
    _require_sha256(expected_request_sha256, "expected_request_sha256")
    ready = _validate_frame(
        frames[0],
        expected_kind="READY",
        expected_sequence=0,
        expected_nonce=expected_nonce,
        expected_request_sha256=expected_request_sha256,
        expected_prior_sha256=None,
    )
    go = _validate_frame(
        frames[1],
        expected_kind="GO",
        expected_sequence=1,
        expected_nonce=expected_nonce,
        expected_request_sha256=expected_request_sha256,
        expected_prior_sha256=ready.sha256,
    )
    terminal = _validate_frame(
        frames[2],
        expected_kind="TERMINAL",
        expected_sequence=2,
        expected_nonce=expected_nonce,
        expected_request_sha256=expected_request_sha256,
        expected_prior_sha256=go.sha256,
    )
    assert terminal.outcome is not None
    return ValidatedTranscript(
        ready_sha256=ready.sha256,
        go_sha256=go.sha256,
        terminal_sha256=terminal.sha256,
        outcome=terminal.outcome,
    )


def _is_toxic_environment_key(key: str) -> bool:
    upper = key.upper()
    return upper in _TOXIC_EXACT or any(
        upper.startswith(prefix) for prefix in _TOXIC_PREFIXES
    )


def _reject_toxic_host_environment(source: Mapping[str, str]) -> dict[str, str]:
    if not isinstance(source, Mapping):
        raise TypeError("host environment must be a mapping")
    for key, value in source.items():
        if type(key) is not str or type(value) is not str:
            raise ToxicEnvironmentError(
                "environment keys and values must be exact strings"
            )
        if not key or "=" in key or "\x00" in key or "\n" in key or "\r" in key:
            raise ToxicEnvironmentError("environment key is malformed")
        if _is_toxic_environment_key(key):
            raise ToxicEnvironmentError(f"toxic environment key: {key}")
    return literal_environment()


__all__ = [
    "BOOLEAN_ASSERTIONS_ARE_RUNTIME_PROOF",
    "COMPILE_OPERATION_READY",
    "CONTRACT_SCHEMA",
    "CONTROL_FRAME_SCHEMA",
    "DEVELOPMENT_CLASSIFICATION",
    "EXTERNAL_ISOLATION_LAUNCH_READY",
    "FD_PINNED_EXECUTION_READY",
    "FIXED_FD_ROLES",
    "INERT_PROBE_OPERATION_READY",
    "PRIVILEGED_HOST_QUALIFIED",
    "PROTOCOL_VERSION",
    "REGISTERED_LAUNCH_PROFILE",
    "REGISTERED_QUALIFICATION_RECEIPT",
    "ContractValidationError",
    "FdRole",
    "FrameValidationError",
    "IsolationHandoffError",
    "ValidatedDevelopmentContract",
    "ValidatedTranscript",
    "development_contract_bytes",
    "fixed_fd_roles",
    "literal_environment",
    "validate_control_transcript",
    "validate_development_contract_bytes",
]
