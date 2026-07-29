"""Fail-closed Linux supervisor for an Experiment016 observation compile.

This module is deliberately *not* an enabled compiler launcher.  It provides
the host-side admission, identity, one-shot claim, cooperative locking,
bounded-process, and request-bound diagnostic primitives needed by the first
non-qualifying observation compile.  The public entry point refuses before
filesystem mutation or process creation until a reviewed, content-addressed
external isolation launcher and contract are registered in this source.

The external launcher is a hard prerequisite because cleaning an environment,
setting POSIX rlimits, and creating a process group do not prove network
denial, a private user/mount/PID namespace, a read-only source mount, or
whole-campaign cgroup limits.  No object emitted here can authorize execution,
timing, production use, Fabric Simulator launch, or WSE launch.
"""

from __future__ import annotations


from dataclasses import dataclass, field
import hashlib
import json
import math
import os
from pathlib import Path, PurePosixPath
import re
import secrets
import signal
import stat
import subprocess
import threading
import time
from typing import Mapping, NoReturn, Sequence

from .isolation_handoff_v2 import (
    CONTRACT_SCHEMA as ISOLATION_CONTRACT_SCHEMA,
    IsolationHandoffError as IsolationHandoffV2Error,
    ValidatedDevelopmentContract,
    validate_development_contract_bytes,
)


OBSERVATION_INVOCATION_READY = False
# A reviewed pathname digest is not executable custody.  This stays
# false until execution uses a held, verified descriptor or an
# equivalently authenticated external handoff.
FD_PINNED_EXECUTION_READY = False
# Parsing the exact v2 development profile is not evidence that the kernel
# enforced it.  This separate gate cannot change until an independently
# reconstructed disposable-host receipt and per-run attestation are pinned.
ISOLATION_CONTRACT_RUNTIME_PROOF_READY = False
LEGACY_ISOLATION_CONTRACT_SCHEMA = "waferqeq.exp016.external-isolation-contract.v1"
OBSERVATION_CLASSIFICATION = "development-observation-only"
REQUEST_SCHEMA = "waferqeq.exp016.observation-supervisor-request.v1"
DIAGNOSTIC_SCHEMA = "waferqeq.exp016.observation-supervisor-diagnostic.v1"

_RUN_NAME_RE = re.compile(r"[A-Za-z0-9][A-Za-z0-9._-]{0,127}\Z")
_TAG_RE = re.compile(r"[A-Za-z0-9][A-Za-z0-9._/-]{0,127}\Z")
_SHA256_RE = re.compile(r"[0-9a-f]{64}\Z")
_COMMIT_RE = re.compile(r"[0-9a-f]{40}\Z")
_NONCE_RE = re.compile(r"[0-9a-f]{64}\Z")
_MAX_JSON_BYTES = 64 * 1024
_MAX_DETAIL_BYTES = 2048
_MAX_ARG_BYTES = 64 * 1024
_MAX_ARG_COUNT = 256
_GIT_STREAM_LIMIT = 1024 * 1024
_GIT_TIMEOUT_SECONDS = 15.0
# Cleanup time is separate from and cannot extend the experiment
# deadline.  It exists only to prove reap/drain/group absence.
_CLEANUP_RESERVE_SECONDS = 1.0
_CLAIM_SCHEMA = "waferqeq.exp016.observation-campaign-claim.v1"
_LOCK_SCHEMA = "waferqeq.exp016.observation-host-lock.v1"

_ENDPOINT_NAMES = frozenset({"CMADDR", "CS_IP_ADDR"})
_ENDPOINT_PREFIXES = ("APPTAINERENV_", "SINGULARITYENV_")
_LITERAL_ENVIRONMENT = {
    "GIT_CONFIG_GLOBAL": "/dev/null",
    "GIT_CONFIG_NOSYSTEM": "1",
    "GIT_OPTIONAL_LOCKS": "0",
    "GIT_PAGER": "cat",
    "GIT_TERMINAL_PROMPT": "0",
    "HOME": "/nonexistent",
    "LANG": "C",
    "LC_ALL": "C",
    "PAGER": "cat",
    "PATH": "/usr/bin:/bin",
    "PYTHONHASHSEED": "0",
    "TZ": "UTC",
}


class ObservationSupervisorError(RuntimeError):
    """Base class for fail-closed observation-supervisor failures."""


class ObservationInvocationDisabled(ObservationSupervisorError):
    """The observation compiler invocation lacks reviewed trust roots."""


class UnsupportedObservationPlatform(ObservationSupervisorError):
    """Required Linux/POSIX process and descriptor primitives are absent."""


class UnsafeEnvironmentError(ObservationSupervisorError):
    """An endpoint-bearing environment attempted to cross the boundary."""


class UnsafePathError(ObservationSupervisorError):
    """A path is linked, noncanonical, stale, or outside its custody root."""


class IdentityError(ObservationSupervisorError):
    """A required executable, SDK object, or contract has the wrong identity."""


class IsolationContractError(ObservationSupervisorError):
    """The pinned external isolation contract is absent or not exact."""


class GitStateError(ObservationSupervisorError):
    """The source repository is not clean, tagged, remote-bound, and exact."""


class CampaignReplayError(ObservationSupervisorError):
    """A deterministic campaign workspace or one-shot claim already exists."""


class CooperativeLockError(ObservationSupervisorError):
    """Another compiler or simulator campaign owns the cooperative lock."""


class UnsafeArgvError(ObservationSupervisorError):
    """A child argv is not an exact, bounded, shell-free vector."""


class ChildTimeoutError(ObservationSupervisorError):
    """The complete child process group crossed its one total deadline."""


class ChildOutputLimitError(ObservationSupervisorError):
    """At least one child stream crossed its exact cap."""


class ChildProcessGroupError(ObservationSupervisorError):
    """A child left an uncontained descendant or an undrainable stream."""


class DiagnosticError(ObservationSupervisorError):
    """A diagnostic is malformed, noncanonical, or request-unbound."""


@dataclass(frozen=True, slots=True)
class RegularFileIdentity:
    """Reviewed pathname, exact size, and SHA-256 for one regular file."""

    path: str
    size_bytes: int
    sha256: str

    def __post_init__(self) -> None:
        if type(self.path) is not str or not self.path:
            raise TypeError("identity path must be a nonempty exact string")
        if "\x00" in self.path or "\n" in self.path or "\r" in self.path:
            raise ValueError("identity path contains a forbidden character")
        if self.path.startswith("/"):
            if str(PurePosixPath(self.path)) != self.path:
                raise ValueError("POSIX identity path must be normalized")
        elif not os.path.isabs(self.path):
            raise ValueError("identity path must be absolute")
        elif os.path.normpath(self.path) != self.path:
            raise ValueError("identity path must be normalized")
        if type(self.size_bytes) is not int or self.size_bytes < 0:
            raise TypeError("identity size must be a nonnegative exact integer")
        if type(self.sha256) is not str or not _SHA256_RE.fullmatch(self.sha256):
            raise ValueError("identity SHA-256 is not canonical")

    def to_mapping(self) -> dict[str, object]:
        return {
            "path": self.path,
            "sha256": self.sha256,
            "size_bytes": self.size_bytes,
        }


@dataclass(frozen=True, slots=True)
class ResourceLimits:
    """Host rlimits and outer stream/deadline bounds for one child group.

    These limits are defense in depth.  They do not replace the registered
    launcher's cgroup, namespace, mount, and network guarantees.
    ``max_processes`` is the external launcher's cgroup ``pids.max`` boundary;
    it is deliberately not mapped to the real-UID-wide POSIX ``RLIMIT_NPROC``.
    """

    timeout_seconds: float
    max_stream_bytes: int
    max_address_space_bytes: int
    max_file_bytes: int
    max_processes: int
    max_open_files: int

    def __post_init__(self) -> None:
        if type(self.timeout_seconds) not in (int, float) or not math.isfinite(
            self.timeout_seconds
        ):
            raise TypeError("timeout must be a finite exact int or float")
        if not 0.05 <= self.timeout_seconds <= 15 * 60:
            raise ValueError("timeout is outside the observation bound")
        bounds = (
            ("max_stream_bytes", self.max_stream_bytes, 64, 16 * 1024**2),
            (
                "max_address_space_bytes",
                self.max_address_space_bytes,
                64 * 1024**2,
                64 * 1024**3,
            ),
            ("max_file_bytes", self.max_file_bytes, 4096, 4 * 1024**3),
            ("max_processes", self.max_processes, 1, 1024),
            ("max_open_files", self.max_open_files, 16, 4096),
        )
        for name, value, minimum, maximum in bounds:
            if type(value) is not int:
                raise TypeError(f"{name} must be an exact integer")
            if not minimum <= value <= maximum:
                raise ValueError(f"{name} is outside the strict bound")

    def to_mapping(self) -> dict[str, object]:
        return {
            "max_address_space_bytes": self.max_address_space_bytes,
            "max_file_bytes": self.max_file_bytes,
            "max_open_files": self.max_open_files,
            "max_processes": self.max_processes,
            "max_stream_bytes": self.max_stream_bytes,
            "timeout_seconds": self.timeout_seconds,
        }


@dataclass(frozen=True, slots=True)
class ObservationTrustRoots:
    """All reviewed external identities needed before a real observation."""

    isolation_launcher: RegularFileIdentity
    isolation_contract: RegularFileIdentity
    apptainer: RegularFileIdentity
    git: RegularFileIdentity
    sdk_sif: RegularFileIdentity
    cslc: RegularFileIdentity
    cs_python: RegularFileIdentity

    def __post_init__(self) -> None:
        for name in (
            "isolation_launcher",
            "isolation_contract",
            "apptainer",
            "git",
            "sdk_sif",
            "cslc",
            "cs_python",
        ):
            if type(getattr(self, name)) is not RegularFileIdentity:
                raise TypeError(f"{name} has the wrong exact identity type")

    def to_mapping(self) -> dict[str, object]:
        return {
            "apptainer": self.apptainer.to_mapping(),
            "cs_python": self.cs_python.to_mapping(),
            "cslc": self.cslc.to_mapping(),
            "git": self.git.to_mapping(),
            "isolation_contract": self.isolation_contract.to_mapping(),
            "isolation_launcher": self.isolation_launcher.to_mapping(),
            "sdk_sif": self.sdk_sif.to_mapping(),
        }

    def sha256(self) -> str:
        return _sha256_bytes(_canonical_json_bytes(self.to_mapping()))


# Candidate SDK identities are source-frozen from the B0 runbook.  They are
# not sufficient to enable the supervisor: Git, Apptainer, the external
# isolation launcher, and the launcher's reviewed contract remain unregistered.
PINNED_SDK_SIF = RegularFileIdentity(
    path=(
        "/home/ubuntu/software/cerebras/sdk/cs_sdk/"
        "sdk-cbcore-2.10.0-sdk-202604101435-4586d3f0d8.sif"
    ),
    size_bytes=3_456_897_024,
    sha256="4700f1f4544e0e30b7751840394c517b18ceaf6f35847790ac0bf46f0bfa6b6a",
)
PINNED_CSLC = RegularFileIdentity(
    path="/home/ubuntu/software/cerebras/sdk/cs_sdk/cslc",
    size_bytes=413,
    sha256="e49dca08a7a77f86269128a44fe7689cae223946c62dbd678e375037517610f3",
)
PINNED_CS_PYTHON = RegularFileIdentity(
    path="/home/ubuntu/software/cerebras/sdk/cs_sdk/cs_python",
    size_bytes=881,
    sha256="62ae6c68371b453c45b0913bb68c820f8dd4662255c12d15d6d82237da5551c6",
)

# This is intentionally None.  It can only become a concrete reviewed object
# in a source change that pins every missing identity and the exact external
# isolation contract.  Callers cannot supply or override this trust root.
REGISTERED_TRUST_ROOTS: ObservationTrustRoots | None = None


@dataclass(frozen=True, slots=True)
class ObservationRequest:
    """Canonical authority-free request for one nonpromotable observation."""

    nonce: str
    campaign_id: str
    run_name: str
    repo_root: str
    repo_commit: str
    repo_tag: str
    origin_url: str
    workspace_root: str
    campaign_root: str
    claim_path: str
    issued_unix_ns: int
    expires_unix_ns: int
    trust_roots_sha256: str
    isolation_contract_sha256: str
    limits: ResourceLimits

    def __post_init__(self) -> None:
        if type(self.nonce) is not str or not _NONCE_RE.fullmatch(self.nonce):
            raise ValueError("request nonce is not canonical")
        if type(self.campaign_id) is not str or not _SHA256_RE.fullmatch(
            self.campaign_id
        ):
            raise ValueError("campaign ID is not canonical")
        _require_safe_run_name(self.run_name)
        _require_canonical_absolute_path(self.repo_root, "repo_root")
        _require_canonical_absolute_path(self.workspace_root, "workspace_root")
        _require_canonical_absolute_path(self.campaign_root, "campaign_root")
        _require_canonical_absolute_path(self.claim_path, "claim_path")
        _require_commit(self.repo_commit)
        _require_tag(self.repo_tag)
        _require_origin_url(self.origin_url)
        for name, value in (
            ("issued_unix_ns", self.issued_unix_ns),
            ("expires_unix_ns", self.expires_unix_ns),
        ):
            if type(value) is not int or value <= 0:
                raise TypeError(f"{name} must be a positive exact integer")
        if self.expires_unix_ns <= self.issued_unix_ns:
            raise ValueError("request expiry must follow issuance")
        for name, value in (
            ("trust_roots_sha256", self.trust_roots_sha256),
            (
                "isolation_contract_sha256",
                self.isolation_contract_sha256,
            ),
        ):
            if type(value) is not str or not _SHA256_RE.fullmatch(value):
                raise ValueError(f"{name} is not canonical")
        if type(self.limits) is not ResourceLimits:
            raise TypeError("limits has the wrong exact type")

    def to_mapping(self) -> dict[str, object]:
        return {
            "campaign_id": self.campaign_id,
            "campaign_root": self.campaign_root,
            "claim_path": self.claim_path,
            "classification": OBSERVATION_CLASSIFICATION,
            "execution_eligible": False,
            "expires_unix_ns": self.expires_unix_ns,
            "independently_audited": False,
            "isolation_contract_sha256": self.isolation_contract_sha256,
            "issued_unix_ns": self.issued_unix_ns,
            "limits": self.limits.to_mapping(),
            "network_denial_proven_by_python_supervisor": False,
            "nonce": self.nonce,
            "origin_url": self.origin_url,
            "production_eligible": False,
            "repo_commit": self.repo_commit,
            "repo_root": self.repo_root,
            "repo_tag": self.repo_tag,
            "run_name": self.run_name,
            "schema": REQUEST_SCHEMA,
            "simulator_launch_authorized": False,
            "timing_eligible": False,
            "trust_roots_sha256": self.trust_roots_sha256,
            "version": 1,
            "workspace_root": self.workspace_root,
            "wse_launch_authorized": False,
        }

    def to_bytes(self) -> bytes:
        return _canonical_json_bytes(self.to_mapping())


@dataclass(frozen=True, slots=True)
class SupervisedProcessResult:
    """Bounded process observation that is ineligible for scientific use."""

    returncode: int
    stdout: bytes
    stderr: bytes
    duration_ns: int
    execution_evidence_eligible: bool = field(default=False, init=False)
    timing_eligible: bool = field(default=False, init=False)
    production_eligible: bool = field(default=False, init=False)


@dataclass(frozen=True, slots=True)
class ObservationDiagnostic:
    """Canonical request-bound result with immutable negative eligibility."""

    nonce: str
    request_sha256: str
    status: str
    process_kind: str
    outcome: str
    failure_class: str
    detail: str
    returncode: int | None
    stdout_bytes: int
    stdout_sha256: str
    stderr_bytes: int
    stderr_sha256: str

    def __post_init__(self) -> None:
        if type(self.nonce) is not str or not _NONCE_RE.fullmatch(self.nonce):
            raise DiagnosticError("diagnostic nonce is not canonical")
        if type(self.request_sha256) is not str or not _SHA256_RE.fullmatch(
            self.request_sha256
        ):
            raise DiagnosticError("diagnostic request SHA-256 is not canonical")
        if self.status not in {
            "failed-closed",
            "returned-noneligible",
        }:
            raise DiagnosticError("diagnostic status is not allowed")
        if self.process_kind not in {
            "inert-supervisor-test",
            "external-isolation-launcher",
        }:
            raise DiagnosticError("diagnostic process kind is not allowed")
        for name, value in (
            ("outcome", self.outcome),
            ("failure_class", self.failure_class),
            ("detail", self.detail),
        ):
            if type(value) is not str:
                raise DiagnosticError(f"{name} must be an exact string")
            if "\x00" in value:
                raise DiagnosticError(f"{name} contains NUL")
        if len(self.detail.encode("utf-8")) > _MAX_DETAIL_BYTES:
            raise DiagnosticError("diagnostic detail exceeds its byte bound")
        if self.returncode is not None and type(self.returncode) is not int:
            raise DiagnosticError("returncode must be an exact integer or null")
        for name, value in (
            ("stdout_bytes", self.stdout_bytes),
            ("stderr_bytes", self.stderr_bytes),
        ):
            if type(value) is not int or value < 0:
                raise DiagnosticError(f"{name} is not a nonnegative integer")
        for name, value in (
            ("stdout_sha256", self.stdout_sha256),
            ("stderr_sha256", self.stderr_sha256),
        ):
            if type(value) is not str or not _SHA256_RE.fullmatch(value):
                raise DiagnosticError(f"{name} is not a canonical SHA-256")

    def to_mapping(self) -> dict[str, object]:
        return {
            "classification": OBSERVATION_CLASSIFICATION,
            "compiler_trusted": False,
            "detail": self.detail,
            "execution_eligible": False,
            "failure_class": self.failure_class,
            "independently_audited": False,
            "nonce": self.nonce,
            "outcome": self.outcome,
            "process_kind": self.process_kind,
            "production_eligible": False,
            "request_sha256": self.request_sha256,
            "returncode": self.returncode,
            "schema": DIAGNOSTIC_SCHEMA,
            "simulator_launch_authorized": False,
            "status": self.status,
            "stderr_bytes": self.stderr_bytes,
            "stderr_sha256": self.stderr_sha256,
            "stdout_bytes": self.stdout_bytes,
            "stdout_sha256": self.stdout_sha256,
            "timing_eligible": False,
            "version": 1,
            "wse_launch_authorized": False,
        }

    def to_bytes(self) -> bytes:
        return _canonical_json_bytes(self.to_mapping())

    @classmethod
    def from_bytes(
        cls,
        payload: bytes,
        *,
        expected_nonce: str,
        expected_request_sha256: str,
    ) -> ObservationDiagnostic:
        value = _strict_json_object(payload, context="diagnostic")
        if _canonical_json_bytes(value) != payload:
            raise DiagnosticError("diagnostic is not canonical JSON")
        exact_keys = {
            "classification",
            "compiler_trusted",
            "detail",
            "execution_eligible",
            "failure_class",
            "independently_audited",
            "nonce",
            "outcome",
            "process_kind",
            "production_eligible",
            "request_sha256",
            "returncode",
            "schema",
            "simulator_launch_authorized",
            "status",
            "stderr_bytes",
            "stderr_sha256",
            "stdout_bytes",
            "stdout_sha256",
            "timing_eligible",
            "version",
            "wse_launch_authorized",
        }
        if set(value) != exact_keys:
            raise DiagnosticError("diagnostic members are not exact")
        fixed = {
            "classification": OBSERVATION_CLASSIFICATION,
            "compiler_trusted": False,
            "execution_eligible": False,
            "independently_audited": False,
            "production_eligible": False,
            "schema": DIAGNOSTIC_SCHEMA,
            "simulator_launch_authorized": False,
            "timing_eligible": False,
            "version": 1,
            "wse_launch_authorized": False,
        }
        for name, expected in fixed.items():
            if type(value[name]) is not type(expected) or value[name] != expected:
                raise DiagnosticError(f"diagnostic fixed field {name!r} differs")
        if value["nonce"] != expected_nonce:
            raise DiagnosticError("diagnostic nonce is request-unbound")
        if value["request_sha256"] != expected_request_sha256:
            raise DiagnosticError("diagnostic SHA-256 is request-unbound")
        return cls(
            nonce=value["nonce"],
            request_sha256=value["request_sha256"],
            status=value["status"],
            process_kind=value["process_kind"],
            outcome=value["outcome"],
            failure_class=value["failure_class"],
            detail=value["detail"],
            returncode=value["returncode"],
            stdout_bytes=value["stdout_bytes"],
            stdout_sha256=value["stdout_sha256"],
            stderr_bytes=value["stderr_bytes"],
            stderr_sha256=value["stderr_sha256"],
        )


@dataclass(frozen=True, slots=True)
class CampaignAdmission:
    """Paths and canonical request created by one exclusive admission."""

    request: ObservationRequest
    request_path: Path
    claim_path: Path
    campaign_root: Path
    request_sha256: str


class _BoundedCollector:
    def __init__(self, maximum: int, overflow: threading.Event) -> None:
        self._maximum = maximum
        self._overflow = overflow
        self._data = bytearray()
        self.error: BaseException | None = None

    def consume(self, stream: object) -> None:
        reader = getattr(stream, "read", None)
        if not callable(reader):
            self.error = TypeError("child stream is not readable")
            self._overflow.set()
            return
        try:
            while True:
                chunk = reader(min(64 * 1024, self._maximum + 1))
                if not chunk:
                    return
                remaining = self._maximum - len(self._data)
                if len(chunk) > remaining:
                    if remaining:
                        self._data.extend(chunk[:remaining])
                    self._overflow.set()
                    return
                self._data.extend(chunk)
        except BaseException as exc:
            self.error = exc
            self._overflow.set()

    def bytes(self) -> bytes:
        return bytes(self._data)


def _canonical_json_bytes(value: object) -> bytes:
    try:
        return json.dumps(
            value,
            sort_keys=True,
            separators=(",", ":"),
            ensure_ascii=True,
            allow_nan=False,
        ).encode("ascii")
    except (TypeError, ValueError) as exc:
        raise DiagnosticError("value is not canonical-JSON encodable") from exc


def _strict_object(pairs: list[tuple[str, object]]) -> dict[str, object]:
    result: dict[str, object] = {}
    for key, value in pairs:
        if key in result:
            raise DiagnosticError(f"duplicate JSON member {key!r}")
        result[key] = value
    return result


def _reject_json_constant(value: str) -> None:
    raise DiagnosticError(f"non-finite JSON value {value!r}")


def _strict_json_object(payload: bytes, *, context: str) -> dict[str, object]:
    if type(payload) is not bytes:
        raise DiagnosticError(f"{context} must be exact bytes")
    if len(payload) > _MAX_JSON_BYTES:
        raise DiagnosticError(f"{context} exceeds its JSON byte bound")
    try:
        text = payload.decode("ascii")
        value = json.loads(
            text,
            object_pairs_hook=_strict_object,
            parse_constant=_reject_json_constant,
        )
    except (UnicodeDecodeError, json.JSONDecodeError, TypeError) as exc:
        raise DiagnosticError(f"{context} is invalid strict JSON") from exc
    if type(value) is not dict:
        raise DiagnosticError(f"{context} must be a JSON object")
    return value


def _sha256_bytes(payload: bytes) -> str:
    return hashlib.sha256(payload).hexdigest()


def _require_safe_run_name(value: object) -> str:
    if type(value) is not str or not _RUN_NAME_RE.fullmatch(value):
        raise UnsafePathError("run_name is not a safe exact component")
    if value in {".", ".."}:
        raise UnsafePathError("run_name is a traversal component")
    return value


def _require_tag(value: object) -> str:
    if type(value) is not str or not _TAG_RE.fullmatch(value):
        raise GitStateError("tag is not a conservative exact ref component")
    if (
        value.startswith("/")
        or value.endswith("/")
        or "//" in value
        or ".." in value
        or value.endswith(".lock")
    ):
        raise GitStateError("tag contains a forbidden ref construction")
    return value


def _require_commit(value: object) -> str:
    if type(value) is not str or not _COMMIT_RE.fullmatch(value):
        raise GitStateError("commit must be a canonical 40-hex object ID")
    return value


def _require_origin_url(value: object) -> str:
    if type(value) is not str or not value:
        raise GitStateError("origin URL must be a nonempty exact string")
    if (
        len(value.encode("utf-8")) > 4096
        or "\x00" in value
        or "\n" in value
        or "\r" in value
    ):
        raise GitStateError("origin URL is unsafe or unbounded")
    return value


def _require_canonical_absolute_path(value: object, name: str) -> str:
    if type(value) is not str or not value:
        raise UnsafePathError(f"{name} must be a nonempty exact string")
    if "\x00" in value or "\n" in value or "\r" in value:
        raise UnsafePathError(f"{name} contains a forbidden character")
    if not os.path.isabs(value) or os.path.normpath(value) != value:
        raise UnsafePathError(f"{name} must be canonical and absolute")
    return value


def _is_reparse(info: os.stat_result) -> bool:
    attributes = getattr(info, "st_file_attributes", 0)
    marker = getattr(stat, "FILE_ATTRIBUTE_REPARSE_POINT", 0)
    return bool(attributes & marker)


def _reject_linked_components(path: Path) -> None:
    for component in (path, *path.parents):
        try:
            info = component.lstat()
        except FileNotFoundError:
            continue
        if stat.S_ISLNK(info.st_mode) or _is_reparse(info):
            raise UnsafePathError(f"linked path component is forbidden: {component}")


def _canonical_real_directory(path: str | Path, name: str) -> Path:
    if type(path) not in (str, type(Path())):
        raise TypeError(f"{name} must be an exact str or Path")
    candidate = Path(path)
    if not candidate.is_absolute():
        raise UnsafePathError(f"{name} must be absolute")
    _reject_linked_components(candidate)
    try:
        info = candidate.lstat()
    except FileNotFoundError as exc:
        raise UnsafePathError(f"{name} does not exist") from exc
    if not stat.S_ISDIR(info.st_mode):
        raise UnsafePathError(f"{name} must be a real directory")
    resolved = candidate.resolve(strict=True)
    if os.path.normpath(str(resolved)) != str(resolved):
        raise UnsafePathError(f"{name} does not have a canonical path")
    return resolved


def _canonical_private_directory(path: str | Path, name: str) -> Path:
    """Require a current-UID writable custody root with private mode."""

    if os.name != "posix":
        raise UnsupportedObservationPlatform(
            f"{name} private-owner custody requires POSIX"
        )
    resolved = _canonical_real_directory(path, name)
    info = resolved.lstat()
    if (
        info.st_uid != os.geteuid()
        or info.st_nlink < 1
        or stat.S_IMODE(info.st_mode) & 0o077
    ):
        raise UnsafePathError(
            f"{name} must be current-UID owned with no group/other access"
        )
    return resolved


def _roots_overlap(first: Path, second: Path) -> bool:
    return first == second or first in second.parents or second in first.parents


def _require_pairwise_disjoint_roots(**roots: Path) -> None:
    """Reject equality and every ancestor/descendant custody overlap."""

    items = tuple(roots.items())
    for index, (first_name, first) in enumerate(items):
        for second_name, second in items[index + 1 :]:
            if _roots_overlap(first, second):
                raise UnsafePathError(
                    f"{first_name} and {second_name} custody roots overlap"
                )


def _open_posix_directory_chain(path: Path) -> int:
    """Open every absolute path component with descriptor-relative no-follow."""

    if os.name != "posix":
        raise UnsupportedObservationPlatform(
            "descriptor-relative observation custody requires POSIX"
        )
    text = str(path)
    if not text.startswith("/") or str(PurePosixPath(text)) != text:
        raise UnsafePathError("directory path is not canonical POSIX")
    flags = os.O_RDONLY | os.O_DIRECTORY
    if hasattr(os, "O_CLOEXEC"):
        flags |= os.O_CLOEXEC
    if hasattr(os, "O_NOFOLLOW"):
        flags |= os.O_NOFOLLOW
    descriptor = os.open("/", flags)
    try:
        for component in PurePosixPath(text).parts[1:]:
            next_descriptor = os.open(component, flags, dir_fd=descriptor)
            os.close(descriptor)
            descriptor = next_descriptor
        info = os.fstat(descriptor)
        if not stat.S_ISDIR(info.st_mode):
            raise UnsafePathError("opened custody root is not a directory")
        return descriptor
    except BaseException:
        os.close(descriptor)
        raise


def _read_verified_regular_file(
    identity: RegularFileIdentity,
    *,
    capture_limit: int | None,
) -> tuple[tuple[int, int, int, int], bytes | None]:
    """Hash and optionally capture bytes from the same no-follow descriptor."""

    if type(identity) is not RegularFileIdentity:
        raise TypeError("identity has the wrong exact type")
    if capture_limit is not None:
        if type(capture_limit) is not int or capture_limit < 0:
            raise TypeError("capture_limit must be a nonnegative exact integer")
        if identity.size_bytes > capture_limit:
            raise IdentityError("identity file exceeds its capture byte bound")
    path = Path(identity.path)
    _reject_linked_components(path)
    flags = os.O_RDONLY
    if hasattr(os, "O_CLOEXEC"):
        flags |= os.O_CLOEXEC
    if hasattr(os, "O_NOFOLLOW"):
        flags |= os.O_NOFOLLOW

    parent_descriptor: int | None = None
    descriptor: int | None = None
    try:
        if os.name == "posix":
            parent = _canonical_real_directory(path.parent, "identity parent")
            parent_descriptor = _open_posix_directory_chain(parent)
            before = os.stat(
                path.name,
                dir_fd=parent_descriptor,
                follow_symlinks=False,
            )
            descriptor = os.open(
                path.name,
                flags,
                dir_fd=parent_descriptor,
            )
        else:
            before = path.lstat()
            descriptor = os.open(path, flags)

        if (
            stat.S_ISLNK(before.st_mode)
            or _is_reparse(before)
            or not stat.S_ISREG(before.st_mode)
            or before.st_size != identity.size_bytes
        ):
            raise IdentityError(f"identity path is not the exact regular file: {path}")
        opened = os.fstat(descriptor)
        if (
            not stat.S_ISREG(opened.st_mode)
            or opened.st_dev != before.st_dev
            or opened.st_ino != before.st_ino
            or opened.st_size != identity.size_bytes
        ):
            raise IdentityError(f"identity inode changed during admission: {path}")
        digest = hashlib.sha256()
        total = 0
        captured: list[bytes] | None = [] if capture_limit is not None else None
        while True:
            chunk = os.read(descriptor, 1024 * 1024)
            if not chunk:
                break
            total += len(chunk)
            if total > identity.size_bytes:
                raise IdentityError(f"identity file grew while hashing: {path}")
            digest.update(chunk)
            if captured is not None:
                captured.append(chunk)
        after = os.fstat(descriptor)
        if (
            after.st_dev != opened.st_dev
            or after.st_ino != opened.st_ino
            or after.st_size != opened.st_size
            or after.st_mtime_ns != opened.st_mtime_ns
        ):
            raise IdentityError(f"identity file changed while hashing: {path}")
        if parent_descriptor is not None:
            final_path = os.stat(
                path.name,
                dir_fd=parent_descriptor,
                follow_symlinks=False,
            )
        else:
            final_path = path.lstat()
        if final_path.st_dev != opened.st_dev or final_path.st_ino != opened.st_ino:
            raise IdentityError(f"identity pathname changed while hashing: {path}")
        if total != identity.size_bytes or digest.hexdigest() != identity.sha256:
            raise IdentityError(f"identity SHA-256 differs: {path}")
        facts = (
            int(opened.st_dev),
            int(opened.st_ino),
            int(opened.st_size),
            int(opened.st_mtime_ns),
        )
        captured_payload = None if captured is None else b"".join(captured)
        return facts, captured_payload
    except FileNotFoundError as exc:
        raise IdentityError(
            f"identity pathname is absent or disappeared: {path}"
        ) from exc
    except OSError as exc:
        raise IdentityError(
            f"identity descriptor custody operation failed: {path}"
        ) from exc
    finally:
        if descriptor is not None:
            os.close(descriptor)
        if parent_descriptor is not None:
            os.close(parent_descriptor)


def _verify_regular_file_identity(
    identity: RegularFileIdentity,
) -> tuple[int, int, int, int]:
    facts, payload = _read_verified_regular_file(
        identity,
        capture_limit=None,
    )
    assert payload is None
    return facts


def _read_verified_regular_file_bytes(
    identity: RegularFileIdentity,
    *,
    maximum: int,
) -> bytes:
    _facts, payload = _read_verified_regular_file(
        identity,
        capture_limit=maximum,
    )
    assert payload is not None
    return payload


def _identity_for_inert_test(path: Path) -> RegularFileIdentity:
    """Create a test-only identity; never use this as a production trust root."""

    resolved = path.resolve(strict=True)
    payload = resolved.read_bytes()
    return RegularFileIdentity(
        path=os.path.normpath(str(resolved)),
        size_bytes=len(payload),
        sha256=_sha256_bytes(payload),
    )


def _literal_environment(source: Mapping[str, str]) -> dict[str, str]:
    if not isinstance(source, Mapping):
        raise TypeError("source environment must be a mapping")
    for key, value in source.items():
        if type(key) is not str or type(value) is not str:
            raise UnsafeEnvironmentError(
                "environment keys and values must be exact strings"
            )
        upper = key.upper()
        if upper in _ENDPOINT_NAMES:
            raise UnsafeEnvironmentError(
                f"forbidden endpoint environment variable: {key}"
            )
        for prefix in _ENDPOINT_PREFIXES:
            if upper.startswith(prefix) and upper[len(prefix) :] in _ENDPOINT_NAMES:
                raise UnsafeEnvironmentError(
                    f"forbidden endpoint alias environment variable: {key}"
                )
    return dict(_LITERAL_ENVIRONMENT)


def _parse_development_isolation_contract(
    contract: RegularFileIdentity,
    launcher: RegularFileIdentity,
) -> ValidatedDevelopmentContract:
    """Parse exact v2 bytes without treating them as runtime evidence."""

    _verify_regular_file_identity(launcher)
    payload = _read_verified_regular_file_bytes(
        contract,
        maximum=_MAX_JSON_BYTES,
    )
    try:
        return validate_development_contract_bytes(payload)
    except IsolationHandoffV2Error as exc:
        raise IsolationContractError(
            "isolation contract is not the exact unqualified v2 source model"
        ) from exc


def _validate_isolation_contract(
    contract: RegularFileIdentity,
    launcher: RegularFileIdentity,
) -> NoReturn:
    """Always refuse: a parsed static contract is not kernel isolation proof."""

    _parse_development_isolation_contract(contract, launcher)
    raise IsolationContractError(
        "the exact v2 development contract remains unqualified; static "
        "requirements and Boolean assertions are not runtime proof"
    )


def _verify_trust_roots(roots: ObservationTrustRoots) -> str:
    if type(roots) is not ObservationTrustRoots:
        raise TypeError("trust roots have the wrong exact type")
    if roots.sdk_sif != PINNED_SDK_SIF:
        raise IdentityError("SDK SIF differs from the reviewed candidate")
    if roots.cslc != PINNED_CSLC:
        raise IdentityError("cslc differs from the reviewed candidate")
    if roots.cs_python != PINNED_CS_PYTHON:
        raise IdentityError("cs_python differs from the reviewed candidate")
    for identity in (
        roots.apptainer,
        roots.git,
        roots.sdk_sif,
        roots.cslc,
        roots.cs_python,
    ):
        _verify_regular_file_identity(identity)
    _validate_isolation_contract(
        roots.isolation_contract,
        roots.isolation_launcher,
    )
    return roots.sha256()


def _validate_argv(argv: Sequence[str]) -> tuple[str, ...]:
    if type(argv) is not tuple or not argv:
        raise UnsafeArgvError("argv must be a nonempty exact tuple")
    if len(argv) > _MAX_ARG_COUNT:
        raise UnsafeArgvError("argv has too many entries")
    total = 0
    for item in argv:
        if type(item) is not str or not item:
            raise UnsafeArgvError("argv entries must be nonempty exact strings")
        encoded = item.encode("utf-8")
        total += len(encoded)
        if "\x00" in item or len(encoded) > 16 * 1024:
            raise UnsafeArgvError("argv contains an unsafe or oversized entry")
    if total > _MAX_ARG_BYTES:
        raise UnsafeArgvError("argv exceeds its aggregate byte bound")
    if not os.path.isabs(argv[0]) or os.path.normpath(argv[0]) != argv[0]:
        raise UnsafeArgvError("argv executable must be canonical and absolute")
    return argv


def _set_child_rlimits(limits: ResourceLimits) -> None:
    """Apply portable per-process POSIX defense-in-depth limits before exec."""

    import resource

    resource.setrlimit(resource.RLIMIT_CORE, (0, 0))
    resource.setrlimit(
        resource.RLIMIT_AS,
        (limits.max_address_space_bytes, limits.max_address_space_bytes),
    )
    resource.setrlimit(
        resource.RLIMIT_FSIZE,
        (limits.max_file_bytes, limits.max_file_bytes),
    )
    resource.setrlimit(
        resource.RLIMIT_NOFILE,
        (limits.max_open_files, limits.max_open_files),
    )
    # Linux enforces RLIMIT_NPROC across every task with the same real UID,
    # rather than within this child process group.  The exact process-tree
    # bound belongs to the external launcher's fresh cgroup-v2 pids.max leaf.
    cpu_seconds = max(1, math.ceil(limits.timeout_seconds) + 1)
    resource.setrlimit(resource.RLIMIT_CPU, (cpu_seconds, cpu_seconds))


def _posix_group_exists(process_group: int) -> bool:
    try:
        os.killpg(process_group, 0)
    except ProcessLookupError:
        return False
    except PermissionError:
        return True
    return True


def _terminate_posix_group(
    process_group: int,
    process: subprocess.Popen[bytes],
    *,
    cleanup_deadline: float,
    allow_term_grace: bool,
) -> bool:
    """Terminate, reap, and prove group absence within a cleanup-only reserve."""

    if allow_term_grace and time.monotonic() < cleanup_deadline:
        try:
            os.killpg(process_group, signal.SIGTERM)
        except ProcessLookupError:
            pass
        grace_end = min(cleanup_deadline, time.monotonic() + 0.2)
        while time.monotonic() < grace_end:
            process.poll()
            if not _posix_group_exists(process_group):
                break
            time.sleep(min(0.01, grace_end - time.monotonic()))
    if _posix_group_exists(process_group):
        try:
            os.killpg(process_group, signal.SIGKILL)
        except ProcessLookupError:
            pass

    while time.monotonic() < cleanup_deadline:
        if process.poll() is None:
            remaining = cleanup_deadline - time.monotonic()
            try:
                process.wait(timeout=min(0.05, remaining))
            except subprocess.TimeoutExpired:
                pass
        if process.poll() is not None and not _posix_group_exists(process_group):
            return True
        time.sleep(min(0.01, max(0.0, cleanup_deadline - time.monotonic())))
    process.poll()
    return process.returncode is not None and not _posix_group_exists(process_group)


def _cleanup_child_group(
    process_group: int,
    process: subprocess.Popen[bytes],
    threads: tuple[threading.Thread, threading.Thread],
    *,
    allow_term_grace: bool,
) -> bool:
    """Use a bounded non-scientific reserve to prove reap, drain, and absence."""

    cleanup_deadline = time.monotonic() + _CLEANUP_RESERVE_SECONDS
    group_clean = _terminate_posix_group(
        process_group,
        process,
        cleanup_deadline=cleanup_deadline,
        allow_term_grace=allow_term_grace,
    )
    for thread in threads:
        thread.join(timeout=max(0.0, cleanup_deadline - time.monotonic()))
    if any(thread.is_alive() for thread in threads):
        process.stdout.close()
        process.stderr.close()
        for thread in threads:
            thread.join(timeout=max(0.0, cleanup_deadline - time.monotonic()))
    else:
        process.stdout.close()
        process.stderr.close()
    if process.poll() is None:
        try:
            process.wait(timeout=max(0.0, cleanup_deadline - time.monotonic()))
        except subprocess.TimeoutExpired:
            pass
    while _posix_group_exists(process_group) and time.monotonic() < cleanup_deadline:
        time.sleep(min(0.01, cleanup_deadline - time.monotonic()))
    return (
        group_clean
        and process.poll() is not None
        and not _posix_group_exists(process_group)
        and all(not thread.is_alive() for thread in threads)
    )


def _run_supervised(
    argv: Sequence[str],
    *,
    cwd: Path,
    environment: Mapping[str, str],
    limits: ResourceLimits,
) -> SupervisedProcessResult:
    """Run one inert/test or future fixed child under one POSIX group deadline."""

    if os.name != "posix":
        raise UnsupportedObservationPlatform(
            "observation process supervision is POSIX-only"
        )
    vector = _validate_argv(argv)
    if type(limits) is not ResourceLimits:
        raise TypeError("limits has the wrong exact type")
    canonical_cwd = _canonical_real_directory(cwd, "cwd")
    clean_environment = _literal_environment(environment)
    experiment_deadline = time.monotonic() + limits.timeout_seconds
    started_ns = time.monotonic_ns()
    process = subprocess.Popen(
        list(vector),
        cwd=str(canonical_cwd),
        env=clean_environment,
        stdin=subprocess.DEVNULL,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        shell=False,
        close_fds=True,
        start_new_session=True,
        preexec_fn=lambda: _set_child_rlimits(limits),
    )
    process_group = process.pid
    assert process.stdout is not None
    assert process.stderr is not None
    overflow = threading.Event()
    stdout = _BoundedCollector(limits.max_stream_bytes, overflow)
    stderr = _BoundedCollector(limits.max_stream_bytes, overflow)
    threads = (
        threading.Thread(target=stdout.consume, args=(process.stdout,), daemon=True),
        threading.Thread(target=stderr.consume, args=(process.stderr,), daemon=True),
    )
    for thread in threads:
        thread.start()

    failure: ObservationSupervisorError | None = None
    try:
        while True:
            if overflow.is_set():
                failure = ChildOutputLimitError(
                    "child output crossed an exact per-stream cap"
                )
                break
            if process.poll() is not None and all(
                not thread.is_alive() for thread in threads
            ):
                break
            if time.monotonic() >= experiment_deadline:
                failure = ChildTimeoutError(
                    "child group exceeded its single total deadline"
                )
                break
            overflow.wait(min(0.01, max(0.0, experiment_deadline - time.monotonic())))
    except BaseException:
        if not _cleanup_child_group(
            process_group,
            process,
            threads,
            allow_term_grace=False,
        ):
            raise ChildProcessGroupError(
                "unexpected parent error and child cleanup was not proven"
            )
        raise

    if failure is None and _posix_group_exists(process_group):
        failure = ChildProcessGroupError(
            "direct child exited while an unexpected descendant remained"
        )
    if failure is not None:
        if not _cleanup_child_group(
            process_group,
            process,
            threads,
            allow_term_grace=not isinstance(failure, ChildTimeoutError),
        ):
            raise ChildProcessGroupError(
                "child failure cleanup did not prove reap/drain/group absence"
            ) from failure
        raise failure

    for thread in threads:
        thread.join(timeout=0)
    process.stdout.close()
    process.stderr.close()
    if stdout.error is not None or stderr.error is not None:
        raise ChildProcessGroupError("bounded child stream reader failed")
    if process.poll() is None or _posix_group_exists(process_group):
        if not _cleanup_child_group(
            process_group,
            process,
            threads,
            allow_term_grace=False,
        ):
            raise ChildProcessGroupError(
                "successful child cleanup state could not be proven"
            )
        raise ChildProcessGroupError("successful child left an invalid group state")
    returncode = process.returncode
    if type(returncode) is not int:
        raise ChildProcessGroupError("direct child was not reaped")
    return SupervisedProcessResult(
        returncode=returncode,
        stdout=stdout.bytes(),
        stderr=stderr.bytes(),
        duration_ns=time.monotonic_ns() - started_ns,
    )


def _git_output(
    git: RegularFileIdentity,
    repo_root: Path,
    arguments: tuple[str, ...],
) -> bytes:
    vector = (git.path, "-C", str(repo_root), *arguments)
    limits = ResourceLimits(
        timeout_seconds=_GIT_TIMEOUT_SECONDS,
        max_stream_bytes=_GIT_STREAM_LIMIT,
        max_address_space_bytes=1024 * 1024**2,
        max_file_bytes=16 * 1024**2,
        max_processes=32,
        max_open_files=128,
    )
    result = _run_supervised(
        vector,
        cwd=repo_root,
        environment=os.environ,
        limits=limits,
    )
    if result.returncode != 0 or result.stderr:
        detail = result.stderr.decode("utf-8", errors="backslashreplace").strip()
        raise GitStateError(
            f"Git preflight command failed closed: {arguments[0]}: {detail}"
        )
    return result.stdout


def _verify_clean_git_repository(
    *,
    repo_root: str | Path,
    git: RegularFileIdentity,
    expected_commit: str,
    expected_tag: str,
    expected_origin_url: str,
) -> Path:
    """Require one exact HEAD, annotated tag, origin, clean tree, and fsck."""

    if os.name != "posix":
        raise UnsupportedObservationPlatform("Git custody preflight is POSIX-only")
    commit = _require_commit(expected_commit)
    tag = _require_tag(expected_tag)
    origin = _require_origin_url(expected_origin_url)
    _verify_regular_file_identity(git)
    repo = _canonical_real_directory(repo_root, "repo_root")
    git_dir = repo / ".git"
    _reject_linked_components(git_dir)
    try:
        git_info = git_dir.lstat()
    except FileNotFoundError as exc:
        raise GitStateError("repository has no .git directory") from exc
    if not stat.S_ISDIR(git_info.st_mode):
        raise GitStateError(".git must be a real directory, not an indirection")

    head = _git_output(git, repo, ("rev-parse", "--verify", "HEAD^{commit}"))
    if head != f"{commit}\n".encode("ascii"):
        raise GitStateError("HEAD differs from the expected exact commit")
    tag_type = _git_output(
        git,
        repo,
        ("cat-file", "-t", f"refs/tags/{tag}"),
    )
    if tag_type != b"tag\n":
        raise GitStateError("required tag is absent or is not annotated")
    tag_commit = _git_output(
        git,
        repo,
        ("rev-parse", "--verify", f"refs/tags/{tag}^{{commit}}"),
    )
    if tag_commit != f"{commit}\n".encode("ascii"):
        raise GitStateError("annotated tag does not resolve to expected HEAD")
    points_at = _git_output(git, repo, ("tag", "--points-at", "HEAD"))
    if points_at != f"{tag}\n".encode("utf-8"):
        raise GitStateError("HEAD tag set is not the single expected tag")
    remote = _git_output(git, repo, ("remote", "get-url", "--all", "origin"))
    if remote != f"{origin}\n".encode("utf-8"):
        raise GitStateError("origin URL differs or is not singular")
    status = _git_output(
        git,
        repo,
        ("status", "--porcelain=v1", "--untracked-files=all"),
    )
    if status != b"":
        raise GitStateError("repository has tracked or untracked changes")
    _git_output(git, repo, ("fsck", "--full", "--no-dangling"))
    final_head = _git_output(
        git,
        repo,
        ("rev-parse", "--verify", "HEAD^{commit}"),
    )
    final_status = _git_output(
        git,
        repo,
        ("status", "--porcelain=v1", "--untracked-files=all"),
    )
    if final_head != head or final_status != b"":
        raise GitStateError("repository changed during immutable preflight")
    # This catches ordinary replacement but is not fd-pinned exec.
    # The public gate remains closed until Git and launcher execution
    # consume held verified descriptors or an equivalent custody proof.
    _verify_regular_file_identity(git)
    return repo


def _exclusive_write_at(
    directory_descriptor: int,
    name: str,
    payload: bytes,
    *,
    mode: int = 0o600,
) -> None:
    _require_safe_run_name(name)
    flags = os.O_WRONLY | os.O_CREAT | os.O_EXCL
    if hasattr(os, "O_CLOEXEC"):
        flags |= os.O_CLOEXEC
    if hasattr(os, "O_NOFOLLOW"):
        flags |= os.O_NOFOLLOW
    try:
        descriptor = os.open(
            name,
            flags,
            mode,
            dir_fd=directory_descriptor,
        )
    except FileExistsError as exc:
        raise CampaignReplayError(f"exclusive file already exists: {name}") from exc
    try:
        opened = os.fstat(descriptor)
        if (
            not stat.S_ISREG(opened.st_mode)
            or opened.st_uid != os.geteuid()
            or opened.st_nlink != 1
            or stat.S_IMODE(opened.st_mode) != mode
        ):
            raise UnsafePathError("exclusive file lacks private single-link custody")
        offset = 0
        while offset < len(payload):
            count = os.write(descriptor, payload[offset:])
            if count <= 0:
                raise UnsafePathError("exclusive file write made no progress")
            offset += count
        os.fsync(descriptor)
    finally:
        os.close(descriptor)
    os.fsync(directory_descriptor)


def _mkdir_at(directory_descriptor: int, name: str) -> int:
    _require_safe_run_name(name)
    try:
        os.mkdir(name, mode=0o700, dir_fd=directory_descriptor)
    except FileExistsError as exc:
        raise CampaignReplayError(f"campaign path already exists: {name}") from exc
    flags = os.O_RDONLY | os.O_DIRECTORY
    if hasattr(os, "O_CLOEXEC"):
        flags |= os.O_CLOEXEC
    if hasattr(os, "O_NOFOLLOW"):
        flags |= os.O_NOFOLLOW
    descriptor = os.open(name, flags, dir_fd=directory_descriptor)
    info = os.fstat(descriptor)
    if (
        not stat.S_ISDIR(info.st_mode)
        or info.st_uid != os.geteuid()
        or info.st_nlink < 1
        or stat.S_IMODE(info.st_mode) != 0o700
    ):
        os.close(descriptor)
        raise UnsafePathError("new campaign entry lacks private directory custody")
    os.fsync(directory_descriptor)
    return descriptor


def _campaign_id(
    *,
    run_name: str,
    repo_commit: str,
    repo_tag: str,
    origin_url: str,
) -> str:
    return _sha256_bytes(
        _canonical_json_bytes(
            {
                "origin_url": _require_origin_url(origin_url),
                "repo_commit": _require_commit(repo_commit),
                "repo_tag": _require_tag(repo_tag),
                "run_name": _require_safe_run_name(run_name),
                "schema": "waferqeq.exp016.observation-campaign-id.v1",
            }
        )
    )


def _prepare_campaign(
    *,
    repo_root: str | Path,
    workspace_root: str | Path,
    claim_root: str | Path,
    run_name: str,
    repo_commit: str,
    repo_tag: str,
    origin_url: str,
    trust_roots_sha256: str,
    isolation_contract_sha256: str,
    limits: ResourceLimits,
    now_unix_ns: int | None = None,
    nonce: str | None = None,
) -> CampaignAdmission:
    """Create a descriptor-relative fresh workspace, request, and durable claim."""

    if os.name != "posix":
        raise UnsupportedObservationPlatform("campaign admission is POSIX-only")
    repo = _canonical_real_directory(repo_root, "repo_root")
    workspace_parent = _canonical_private_directory(
        workspace_root,
        "workspace_root",
    )
    claim_parent = _canonical_private_directory(claim_root, "claim_root")
    _require_pairwise_disjoint_roots(
        repo_root=repo,
        workspace_root=workspace_parent,
        claim_root=claim_parent,
    )
    name = _require_safe_run_name(run_name)
    campaign_id = _campaign_id(
        run_name=name,
        repo_commit=repo_commit,
        repo_tag=repo_tag,
        origin_url=origin_url,
    )
    if type(trust_roots_sha256) is not str or not _SHA256_RE.fullmatch(
        trust_roots_sha256
    ):
        raise IdentityError("trust-root closure hash is not canonical")
    if type(isolation_contract_sha256) is not str or not _SHA256_RE.fullmatch(
        isolation_contract_sha256
    ):
        raise IdentityError("isolation-contract hash is not canonical")
    issued = time.time_ns() if now_unix_ns is None else now_unix_ns
    if type(issued) is not int or issued <= 0:
        raise TypeError("now_unix_ns must be a positive exact integer")
    request_nonce = secrets.token_hex(32) if nonce is None else nonce
    if type(request_nonce) is not str or not _NONCE_RE.fullmatch(request_nonce):
        raise ValueError("nonce must be canonical")

    workspace_fd: int | None = None
    claim_fd: int | None = None
    campaign_fd: int | None = None
    try:
        workspace_fd = _open_posix_directory_chain(workspace_parent)
        claim_fd = _open_posix_directory_chain(claim_parent)
        for descriptor, root, label in (
            (workspace_fd, workspace_parent, "workspace_root"),
            (claim_fd, claim_parent, "claim_root"),
        ):
            opened = os.fstat(descriptor)
            observed = root.lstat()
            if (
                opened.st_dev != observed.st_dev
                or opened.st_ino != observed.st_ino
                or opened.st_uid != os.geteuid()
                or stat.S_IMODE(opened.st_mode) & 0o077
            ):
                raise UnsafePathError(f"{label} changed during custody admission")
        campaign_fd = _mkdir_at(workspace_fd, name)
        campaign_path = workspace_parent / name
        claim_name = f"{campaign_id}.claim"
        claim_path = claim_parent / claim_name
        request = ObservationRequest(
            nonce=request_nonce,
            campaign_id=campaign_id,
            run_name=name,
            repo_root=str(repo),
            repo_commit=repo_commit,
            repo_tag=repo_tag,
            origin_url=origin_url,
            workspace_root=str(workspace_parent),
            campaign_root=str(campaign_path),
            claim_path=str(claim_path),
            issued_unix_ns=issued,
            expires_unix_ns=issued + int(limits.timeout_seconds * 1_000_000_000),
            trust_roots_sha256=trust_roots_sha256,
            isolation_contract_sha256=isolation_contract_sha256,
            limits=limits,
        )
        request_payload = request.to_bytes()
        request_hash = _sha256_bytes(request_payload)
        claim_payload = _canonical_json_bytes(
            {
                "campaign_id": campaign_id,
                "request_sha256": request_hash,
                "schema": _CLAIM_SCHEMA,
            }
        )
        _exclusive_write_at(claim_fd, claim_name, claim_payload)
        for directory_name in ("home", "output", "tmp"):
            child_fd = _mkdir_at(campaign_fd, directory_name)
            os.close(child_fd)
        _exclusive_write_at(campaign_fd, "request.json", request_payload)
    finally:
        if campaign_fd is not None:
            os.close(campaign_fd)
        if claim_fd is not None:
            os.close(claim_fd)
        if workspace_fd is not None:
            os.close(workspace_fd)
    return CampaignAdmission(
        request=request,
        request_path=campaign_path / "request.json",
        claim_path=claim_path,
        campaign_root=campaign_path,
        request_sha256=request_hash,
    )


class CooperativeHostLock:
    """Nonblocking advisory lock held across one compiler/simulator campaign."""

    def __init__(self, descriptor: int, path: Path) -> None:
        self._descriptor = descriptor
        self.path = path
        self._released = False

    @classmethod
    def acquire(
        cls,
        *,
        lock_root: str | Path,
        owner: str,
    ) -> CooperativeHostLock:
        if os.name != "posix":
            raise UnsupportedObservationPlatform("host flock requires POSIX")
        import fcntl

        safe_owner = _require_safe_run_name(owner)
        root = _canonical_private_directory(lock_root, "lock_root")
        root_fd = _open_posix_directory_chain(root)
        opened_root = os.fstat(root_fd)
        observed_root = root.lstat()
        if (
            opened_root.st_dev != observed_root.st_dev
            or opened_root.st_ino != observed_root.st_ino
            or opened_root.st_uid != os.geteuid()
            or stat.S_IMODE(opened_root.st_mode) & 0o077
        ):
            os.close(root_fd)
            raise CooperativeLockError(
                "lock_root changed during private descriptor admission"
            )
        descriptor: int | None = None
        locked = False
        flags = os.O_RDWR | os.O_CREAT
        if hasattr(os, "O_CLOEXEC"):
            flags |= os.O_CLOEXEC
        if hasattr(os, "O_NOFOLLOW"):
            flags |= os.O_NOFOLLOW
        try:
            descriptor = os.open(
                "compiler-simulator.lock",
                flags,
                0o600,
                dir_fd=root_fd,
            )
            info = os.fstat(descriptor)
            path_info = os.stat(
                "compiler-simulator.lock",
                dir_fd=root_fd,
                follow_symlinks=False,
            )
            if (
                not stat.S_ISREG(info.st_mode)
                or info.st_uid != os.geteuid()
                or info.st_nlink != 1
                or stat.S_IMODE(info.st_mode) != 0o600
                or path_info.st_dev != info.st_dev
                or path_info.st_ino != info.st_ino
            ):
                raise CooperativeLockError(
                    "host lock lacks private single-link inode custody"
                )
            try:
                fcntl.flock(descriptor, fcntl.LOCK_EX | fcntl.LOCK_NB)
            except BlockingIOError as exc:
                raise CooperativeLockError(
                    "another compiler or simulator campaign owns the host lock"
                ) from exc
            locked = True
            payload = _canonical_json_bytes(
                {
                    "owner": safe_owner,
                    "pid": os.getpid(),
                    "schema": _LOCK_SCHEMA,
                }
            )
            os.ftruncate(descriptor, 0)
            offset = 0
            while offset < len(payload):
                count = os.write(descriptor, payload[offset:])
                if count <= 0:
                    raise CooperativeLockError("host-lock write made no progress")
                offset += count
            os.fsync(descriptor)
            final_path = os.stat(
                "compiler-simulator.lock",
                dir_fd=root_fd,
                follow_symlinks=False,
            )
            if (
                final_path.st_dev != info.st_dev
                or final_path.st_ino != info.st_ino
                or final_path.st_nlink != 1
            ):
                raise CooperativeLockError(
                    "host-lock pathname changed while lock was held"
                )
            os.fsync(root_fd)
            result = cls(descriptor, root / "compiler-simulator.lock")
            descriptor = None
            locked = False
            return result
        finally:
            if descriptor is not None:
                if locked:
                    fcntl.flock(descriptor, fcntl.LOCK_UN)
                os.close(descriptor)
            os.close(root_fd)

    def release(self) -> None:
        if self._released:
            return
        import fcntl

        fcntl.flock(self._descriptor, fcntl.LOCK_UN)
        os.close(self._descriptor)
        self._released = True

    def __enter__(self) -> CooperativeHostLock:
        if self._released:
            raise CooperativeLockError("released host lock cannot be reused")
        return self

    def __exit__(
        self,
        _exc_type: object,
        _exc: object,
        _traceback: object,
    ) -> None:
        self.release()


def _diagnostic_for_result(
    request: ObservationRequest,
    result: SupervisedProcessResult,
    *,
    process_kind: str = "inert-supervisor-test",
) -> ObservationDiagnostic:
    if type(request) is not ObservationRequest:
        raise TypeError("request has the wrong exact type")
    if type(result) is not SupervisedProcessResult:
        raise TypeError("result has the wrong exact type")
    return ObservationDiagnostic(
        nonce=request.nonce,
        request_sha256=_sha256_bytes(request.to_bytes()),
        status="returned-noneligible",
        process_kind=process_kind,
        outcome="child-returned-observation-only",
        failure_class="",
        detail="process result is diagnostic-only and nonpromotable",
        returncode=result.returncode,
        stdout_bytes=len(result.stdout),
        stdout_sha256=_sha256_bytes(result.stdout),
        stderr_bytes=len(result.stderr),
        stderr_sha256=_sha256_bytes(result.stderr),
    )


def _diagnostic_for_failure(
    request: ObservationRequest,
    error: BaseException,
) -> ObservationDiagnostic:
    detail = " ".join(str(error).split()) or type(error).__name__
    while len(detail.encode("utf-8")) > _MAX_DETAIL_BYTES:
        detail = detail[:-1]
    return ObservationDiagnostic(
        nonce=request.nonce,
        request_sha256=_sha256_bytes(request.to_bytes()),
        status="failed-closed",
        process_kind="external-isolation-launcher",
        outcome="supervisor-failed-closed",
        failure_class=type(error).__name__,
        detail=detail,
        returncode=None,
        stdout_bytes=0,
        stdout_sha256=_sha256_bytes(b""),
        stderr_bytes=0,
        stderr_sha256=_sha256_bytes(b""),
    )


def run_observation_compile(
    *,
    repo_root: str | Path,
    workspace_root: str | Path,
    claim_root: str | Path,
    lock_root: str | Path,
    run_name: str,
    expected_commit: str,
    expected_tag: str,
    expected_origin_url: str,
) -> NoReturn:
    """Refuse until a reviewed external isolation trust root is checked in.

    There is intentionally no command, runner, environment, endpoint,
    eligibility, or authorization injection parameter.  A later reviewed
    implementation must verify the registered identities, clean Git state,
    lock, claim, and request before constructing one fixed external-launcher
    argv.  Merely changing ``OBSERVATION_INVOCATION_READY`` is insufficient.
    """

    del (
        repo_root,
        workspace_root,
        claim_root,
        lock_root,
        run_name,
        expected_commit,
        expected_tag,
        expected_origin_url,
    )
    if os.name != "posix":
        raise UnsupportedObservationPlatform(
            "Experiment016 observation supervision requires Linux/POSIX"
        )
    if (
        OBSERVATION_INVOCATION_READY is not True
        or FD_PINNED_EXECUTION_READY is not True
        or ISOLATION_CONTRACT_RUNTIME_PROOF_READY is not True
        or type(REGISTERED_TRUST_ROOTS) is not ObservationTrustRoots
    ):
        raise ObservationInvocationDisabled(
            "observation invocation is disabled until reviewed Git, "
            "Apptainer, SDK, external isolation-launcher, and canonical "
            "network/mount/user/PID/cgroup identities, an independently "
            "reconstructed host-qualification receipt, and per-run kernel "
            "attestation are registered, and every executable is launched "
            "from fd-pinned custody"
        )
    raise ObservationInvocationDisabled(
        "fixed external-launcher argv and result-retention integration are "
        "intentionally absent from this first safe slice"
    )


__all__ = [
    "FD_PINNED_EXECUTION_READY",
    "ISOLATION_CONTRACT_RUNTIME_PROOF_READY",
    "ISOLATION_CONTRACT_SCHEMA",
    "OBSERVATION_INVOCATION_READY",
    "REGISTERED_TRUST_ROOTS",
    "ObservationInvocationDisabled",
    "ObservationSupervisorError",
    "UnsupportedObservationPlatform",
    "run_observation_compile",
]
