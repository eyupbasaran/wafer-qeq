"""Strict, authority-free protocol for the Experiment016 production child.

The protocol carries only filesystem locations, freshness, and the exact
phase plan.  It cannot represent an audit authorization, SDK binding,
endpoint, compiler fact, or evidence-eligibility assertion.  Child responses
are diagnostic-only and cryptographically bind the exact canonical request.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum
import hashlib
import json
import os
from pathlib import Path
import re
import time
from typing import Any


REQUEST_SCHEMA = "waferqeq.exp016.production-runtime-request.v1"
DIAGNOSTIC_SCHEMA = "waferqeq.exp016.production-runtime-diagnostic.v2"
MAX_REQUEST_BYTES = 16 * 1024
MAX_DIAGNOSTIC_BYTES = 8 * 1024
MAX_JSON_DEPTH = 4
MAX_REQUEST_AGE_NS = 30 * 1_000_000_000
MAX_FUTURE_SKEW_NS = 5 * 1_000_000_000
MAX_VALIDITY_NS = 15 * 60 * 1_000_000_000
MIN_UNIX_NS = 1_577_836_800 * 1_000_000_000  # 2020-01-01 UTC
MAX_UNIX_NS = 4_102_444_800 * 1_000_000_000  # 2100-01-01 UTC
NONCE_RE = re.compile(r"[0-9a-f]{64}\Z")
HASH_RE = re.compile(r"[0-9a-f]{64}\Z")
FAILURE_CLASS_RE = re.compile(r"[A-Za-z][A-Za-z0-9_]{0,127}\Z")


class ProtocolError(ValueError):
    """The parent/child protocol bytes are not exactly admissible."""


class ChildPhase(str, Enum):
    """The only legal same-child transaction phases, in exact order."""

    REQUEST_VALIDATED = "request-validated"
    PRISTINE_AUDITED = "pristine-audited"
    INITIAL_MATERIALIZED = "initial-materialized"
    LINEAGE_AUDITED = "lineage-audited"
    VERIFY_AUDITED = "verify-audited"
    VERIFY_MATERIALIZED = "verify-materialized"
    EXECUTION_AUDITED = "execution-audited"
    UNTIMED_EXECUTED = "untimed-executed"
    FINAL_AUDITED = "final-audited"
    STOPPED = "stopped"


PHASE_PLAN = (
    ChildPhase.PRISTINE_AUDITED,
    ChildPhase.INITIAL_MATERIALIZED,
    ChildPhase.LINEAGE_AUDITED,
    ChildPhase.VERIFY_AUDITED,
    ChildPhase.VERIFY_MATERIALIZED,
    ChildPhase.EXECUTION_AUDITED,
    ChildPhase.UNTIMED_EXECUTED,
    ChildPhase.FINAL_AUDITED,
    ChildPhase.STOPPED,
)


def _reject_json_constant(value: str) -> None:
    raise ProtocolError(f"non-finite JSON number is forbidden: {value}")


def _strict_object(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
    result: dict[str, Any] = {}
    for key, value in pairs:
        if key in result:
            raise ProtocolError(f"duplicate JSON member: {key}")
        result[key] = value
    return result


def _check_json_depth(payload: bytes) -> None:
    """Bound container nesting before invoking the JSON decoder."""

    depth = 0
    in_string = False
    escaped = False
    for byte in payload:
        if in_string:
            if escaped:
                escaped = False
            elif byte == 0x5C:
                escaped = True
            elif byte == 0x22:
                in_string = False
            continue
        if byte == 0x22:
            in_string = True
        elif byte in (0x5B, 0x7B):
            depth += 1
            if depth > MAX_JSON_DEPTH:
                raise ProtocolError("JSON nesting exceeds the strict maximum")
        elif byte in (0x5D, 0x7D):
            depth -= 1
            if depth < 0:
                raise ProtocolError("JSON container close is unbalanced")
    if depth != 0 or in_string:
        raise ProtocolError("JSON containers or strings are unbalanced")


def canonical_json_bytes(value: object) -> bytes:
    """Return the sole accepted UTF-8 JSON representation."""

    return (
        json.dumps(
            value,
            allow_nan=False,
            ensure_ascii=True,
            separators=(",", ":"),
            sort_keys=True,
        )
        + "\n"
    ).encode("ascii")


def _parse_strict_json(
    payload: bytes,
    *,
    maximum_bytes: int,
    record_name: str,
) -> dict[str, Any]:
    if type(payload) is not bytes:
        raise ProtocolError(f"{record_name} payload must be exact bytes")
    if not payload or len(payload) > maximum_bytes:
        raise ProtocolError(
            f"{record_name} byte length is outside the strict bound"
        )
    _check_json_depth(payload)
    try:
        text = payload.decode("utf-8", errors="strict")
    except UnicodeDecodeError as exc:
        raise ProtocolError(f"{record_name} is not strict UTF-8") from exc
    try:
        value = json.loads(
            text,
            object_pairs_hook=_strict_object,
            parse_constant=_reject_json_constant,
        )
    except (json.JSONDecodeError, RecursionError) as exc:
        raise ProtocolError(f"{record_name} is not strict JSON") from exc
    if type(value) is not dict:
        raise ProtocolError(f"{record_name} root must be an object")
    try:
        canonical = canonical_json_bytes(value)
    except (TypeError, ValueError, OverflowError) as exc:
        raise ProtocolError(
            f"{record_name} cannot be canonically encoded"
        ) from exc
    if canonical != payload:
        raise ProtocolError(f"{record_name} bytes are not canonical JSON")
    return value


def _require_exact_int(value: object, name: str) -> int:
    if type(value) is not int:
        raise ProtocolError(f"{name} must be an exact integer")
    return value


def _require_timestamp(value: object, name: str) -> int:
    timestamp = _require_exact_int(value, name)
    if not MIN_UNIX_NS <= timestamp < MAX_UNIX_NS:
        raise ProtocolError(f"{name} is outside the accepted Unix-ns era")
    return timestamp


def _require_canonical_absolute_path(value: object, name: str) -> str:
    if type(value) is not str or not value or "\x00" in value:
        raise ProtocolError(f"{name} must be a nonempty path string")
    path = Path(value)
    if not path.is_absolute() or os.path.normpath(value) != value:
        raise ProtocolError(f"{name} must be an absolute normalized path")
    return value


def request_sha256(payload: bytes) -> str:
    """Hash exact canonical request bytes for response binding."""

    if type(payload) is not bytes:
        raise TypeError("request payload must be exact bytes")
    return hashlib.sha256(payload).hexdigest()


@dataclass(frozen=True, slots=True)
class ProductionRequest:
    """Canonical request data that contains no launch authority."""

    nonce: str
    run_root: str
    campaign_root: str
    issued_unix_ns: int
    expires_unix_ns: int
    schema: str = field(default=REQUEST_SCHEMA, init=False)
    phases: tuple[str, ...] = field(
        default=tuple(phase.value for phase in PHASE_PLAN),
        init=False,
    )

    def __post_init__(self) -> None:
        if type(self.nonce) is not str or NONCE_RE.fullmatch(self.nonce) is None:
            raise ProtocolError("nonce must be exactly 32 lowercase hex bytes")
        _require_canonical_absolute_path(self.run_root, "run_root")
        _require_canonical_absolute_path(self.campaign_root, "campaign_root")
        _require_timestamp(self.issued_unix_ns, "issued_unix_ns")
        _require_timestamp(self.expires_unix_ns, "expires_unix_ns")
        if self.expires_unix_ns <= self.issued_unix_ns:
            raise ProtocolError("request expiry must follow issuance")
        validity = self.expires_unix_ns - self.issued_unix_ns
        if validity > MAX_VALIDITY_NS:
            raise ProtocolError("request validity exceeds the strict maximum")

    def to_mapping(self) -> dict[str, object]:
        """Return the exact wire mapping."""

        return {
            "campaign_root": self.campaign_root,
            "expires_unix_ns": self.expires_unix_ns,
            "issued_unix_ns": self.issued_unix_ns,
            "nonce": self.nonce,
            "phases": list(self.phases),
            "run_root": self.run_root,
            "schema": self.schema,
        }

    def to_bytes(self) -> bytes:
        """Serialize to the only accepted wire representation."""

        return canonical_json_bytes(self.to_mapping())

    @classmethod
    def from_bytes(
        cls,
        payload: bytes,
        *,
        now_unix_ns: int | None = None,
    ) -> ProductionRequest:
        """Parse canonical JSON and enforce exact schema and freshness."""

        mapping = _parse_strict_json(
            payload,
            maximum_bytes=MAX_REQUEST_BYTES,
            record_name="request",
        )
        expected = {
            "campaign_root",
            "expires_unix_ns",
            "issued_unix_ns",
            "nonce",
            "phases",
            "run_root",
            "schema",
        }
        if set(mapping) != expected:
            missing = sorted(expected - set(mapping))
            extra = sorted(set(mapping) - expected)
            raise ProtocolError(
                f"request members differ: missing={missing}, extra={extra}"
            )
        if type(mapping["schema"]) is not str:
            raise ProtocolError("request schema must be an exact string")
        if mapping["schema"] != REQUEST_SCHEMA:
            raise ProtocolError("request schema is not exact")
        phases = mapping["phases"]
        if (
            type(phases) is not list
            or any(type(value) is not str for value in phases)
            or tuple(phases) != tuple(phase.value for phase in PHASE_PLAN)
        ):
            raise ProtocolError("request phase plan is not exact")
        request = cls(
            nonce=mapping["nonce"],
            run_root=_require_canonical_absolute_path(
                mapping["run_root"], "run_root"
            ),
            campaign_root=_require_canonical_absolute_path(
                mapping["campaign_root"], "campaign_root"
            ),
            issued_unix_ns=_require_timestamp(
                mapping["issued_unix_ns"], "issued_unix_ns"
            ),
            expires_unix_ns=_require_timestamp(
                mapping["expires_unix_ns"], "expires_unix_ns"
            ),
        )
        now = time.time_ns() if now_unix_ns is None else now_unix_ns
        _require_timestamp(now, "now_unix_ns")
        if request.issued_unix_ns > now + MAX_FUTURE_SKEW_NS:
            raise ProtocolError("request issuance is too far in the future")
        if now - request.issued_unix_ns > MAX_REQUEST_AGE_NS:
            raise ProtocolError("request is stale")
        if now >= request.expires_unix_ns:
            raise ProtocolError("request has expired")
        return request


@dataclass(slots=True)
class ChildStateMachine:
    """Enforce exact phase order with no caller-initializable state."""

    _index: int = field(default=0, init=False, repr=False)

    @property
    def current(self) -> ChildPhase:
        """Return the immutable view of the current phase."""

        if self._index == 0:
            return ChildPhase.REQUEST_VALIDATED
        return PHASE_PLAN[self._index - 1]

    @property
    def completed(self) -> tuple[ChildPhase, ...]:
        """Return a tuple snapshot; callers cannot mutate internal state."""

        return PHASE_PLAN[: self._index]

    def advance(self, phase: ChildPhase) -> None:
        """Advance by exactly one phase or fail without changing state."""

        if type(phase) is not ChildPhase:
            raise ProtocolError("phase must have exact ChildPhase type")
        if self._index >= len(PHASE_PLAN):
            raise ProtocolError("state machine is already terminal")
        expected = PHASE_PLAN[self._index]
        if phase is not expected:
            raise ProtocolError(
                f"illegal phase transition: expected {expected.value}, "
                f"received {phase.value}"
            )
        self._index += 1


@dataclass(frozen=True, slots=True)
class ChildDiagnostic:
    """Request-bound checkpoint/failure record, never passing evidence."""

    nonce: str
    request_sha256: str
    status: str
    completed_phases: tuple[str, ...]
    failure_class: str
    detail: str
    schema: str = field(default=DIAGNOSTIC_SCHEMA, init=False)
    checkpoint_only: bool = field(default=True, init=False)
    execution_evidence_eligible: bool = field(default=False, init=False)
    timing_eligible: bool = field(default=False, init=False)

    def __post_init__(self) -> None:
        if type(self.nonce) is not str or NONCE_RE.fullmatch(self.nonce) is None:
            raise ProtocolError("diagnostic nonce is not exact")
        if (
            type(self.request_sha256) is not str
            or HASH_RE.fullmatch(self.request_sha256) is None
        ):
            raise ProtocolError("diagnostic request hash is not exact")
        if type(self.status) is not str or self.status != "failed-closed":
            raise ProtocolError("diagnostic status must be failed-closed")
        if type(self.completed_phases) is not tuple or any(
            type(value) is not str for value in self.completed_phases
        ):
            raise ProtocolError("completed phases must be an exact tuple")
        plan = tuple(phase.value for phase in PHASE_PLAN)
        if self.completed_phases != plan[: len(self.completed_phases)]:
            raise ProtocolError("completed phases are not an exact plan prefix")
        if (
            type(self.failure_class) is not str
            or FAILURE_CLASS_RE.fullmatch(self.failure_class) is None
        ):
            raise ProtocolError("failure class is not bounded ASCII")
        if (
            type(self.detail) is not str
            or len(self.detail.encode("utf-8")) > 1024
            or any(ord(character) < 0x20 for character in self.detail)
        ):
            raise ProtocolError("diagnostic detail is not bounded printable text")

    def to_mapping(self) -> dict[str, object]:
        """Return the exact non-eligible response mapping."""

        return {
            "checkpoint_only": self.checkpoint_only,
            "completed_phases": list(self.completed_phases),
            "detail": self.detail,
            "execution_evidence_eligible": (
                self.execution_evidence_eligible
            ),
            "failure_class": self.failure_class,
            "nonce": self.nonce,
            "request_sha256": self.request_sha256,
            "schema": self.schema,
            "status": self.status,
            "timing_eligible": self.timing_eligible,
        }

    def to_bytes(self) -> bytes:
        """Serialize while forcing all eligibility fields false."""

        return canonical_json_bytes(self.to_mapping())

    @classmethod
    def from_bytes(
        cls,
        payload: bytes,
        *,
        expected_nonce: str,
        expected_request_sha256: str,
    ) -> ChildDiagnostic:
        """Parse and authenticate one diagnostic response."""

        mapping = _parse_strict_json(
            payload,
            maximum_bytes=MAX_DIAGNOSTIC_BYTES,
            record_name="diagnostic",
        )
        expected = {
            "checkpoint_only",
            "completed_phases",
            "detail",
            "execution_evidence_eligible",
            "failure_class",
            "nonce",
            "request_sha256",
            "schema",
            "status",
            "timing_eligible",
        }
        if set(mapping) != expected:
            missing = sorted(expected - set(mapping))
            extra = sorted(set(mapping) - expected)
            raise ProtocolError(
                f"diagnostic members differ: missing={missing}, extra={extra}"
            )
        if mapping["schema"] != DIAGNOSTIC_SCHEMA:
            raise ProtocolError("diagnostic schema is not exact")
        if type(mapping["checkpoint_only"]) is not bool or (
            mapping["checkpoint_only"] is not True
        ):
            raise ProtocolError("diagnostic must be checkpoint-only")
        for name in ("execution_evidence_eligible", "timing_eligible"):
            if type(mapping[name]) is not bool or mapping[name] is not False:
                raise ProtocolError(f"diagnostic {name} must be exact false")
        phases = mapping["completed_phases"]
        if type(phases) is not list:
            raise ProtocolError("diagnostic phases must be an exact list")
        diagnostic = cls(
            nonce=mapping["nonce"],
            request_sha256=mapping["request_sha256"],
            status=mapping["status"],
            completed_phases=tuple(phases),
            failure_class=mapping["failure_class"],
            detail=mapping["detail"],
        )
        if diagnostic.nonce != expected_nonce:
            raise ProtocolError("diagnostic nonce does not bind the request")
        if diagnostic.request_sha256 != expected_request_sha256:
            raise ProtocolError("diagnostic hash does not bind the request")
        return diagnostic


__all__ = [
    "ChildDiagnostic",
    "ChildPhase",
    "ChildStateMachine",
    "DIAGNOSTIC_SCHEMA",
    "MAX_DIAGNOSTIC_BYTES",
    "MAX_FUTURE_SKEW_NS",
    "MAX_JSON_DEPTH",
    "MAX_REQUEST_AGE_NS",
    "MAX_REQUEST_BYTES",
    "MAX_VALIDITY_NS",
    "PHASE_PLAN",
    "ProductionRequest",
    "ProtocolError",
    "REQUEST_SCHEMA",
    "canonical_json_bytes",
    "request_sha256",
]
