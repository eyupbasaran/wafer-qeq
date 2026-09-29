"""Fail-closed activation firewall for prospective A2 execution.

Development-only synthetic work may proceed against an inactive protocol.
Validation or held-out activity requires an exact active protocol plus a
content-addressed closure over every registered blocker.  This module does
not create, sign, or approve an activation receipt.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
import hashlib
import json
from typing import Any, Mapping


ACTIVATION_SCHEMA = "waferqeq.a2-activation-closure"
ACTIVATION_VERSION = 1
TRUSTED_ACTIVATION_RECEIPT_SCHEMA = (
    "waferqeq.a2-external-activation-receipt"
)
TRUSTED_ACTIVATION_RECEIPT_VERSION = 1
# Deliberately empty. A trust root must be added through an independently
# reviewed source change; it must never be supplied by an experiment caller.
PINNED_ACTIVATION_TRUST_ROOTS: tuple[tuple[str, bytes], ...] = ()
CONFIRMATORY_AUTHORIZATION_IMPLEMENTED = False
PROTOCOL_ID = "waferqeq-a2-cmps-evaluation-v1"
ACTIVE_STATUS = "externally-reviewed-and-activated"
INACTIVE_STATUS = "freeze-candidate-not-activated"
PROTOCOL_SCHEMA = "waferqeq.a2-cmps-evaluation-protocol"
PROTOCOL_SCHEMA_VERSION = 1
PROTOCOL_TOP_LEVEL_FIELDS = frozenset(
    (
        "schema",
        "schema_version",
        "protocol_id",
        "document_status",
        "date_utc",
        "authority_bindings",
        "activation_contract",
        "information_firewall",
        "cohort_contract",
        "method_registry",
        "a2_search_contract",
        "budget_contract",
        "execution_contract",
        "primary_control_selection",
        "control_envelope",
        "analysis_contract",
        "advance_and_kill_gates",
        "evidence_contract",
        "claim_boundary",
        "activation_blockers",
    )
)
PROTOCOL_BINDING_DIGEST_PATHS = (
    ("cohort-manifest", ("cohort_contract", "group_manifest_sha256")),
    ("split-seed-record", ("cohort_contract", "split_seed_record_sha256")),
    ("method-adapter-registry", ("method_registry", "registry_manifest_sha256")),
    ("a2-optimizer-source-closure", ("a2_search_contract", "optimizer_source_sha256")),
    ("price-and-repair-rule", ("a2_search_contract", "price_and_repair_rule_sha256")),
    ("numeric-budget-profiles", ("budget_contract", "numeric_profiles_manifest_sha256")),
    ("host-environment-isolation-manifest", ("execution_contract", "host_environment_manifest_sha256")),
    ("seed-and-restart-manifest", ("execution_contract", "seed_and_restart_manifest_sha256")),
)
ACTIVE_DIGEST_PATHS = tuple(path for _, path in PROTOCOL_BINDING_DIGEST_PATHS)
ACTIVE_COUNT_PATHS = (
    ("cohort_contract", "held_out_group_counts"),
    ("cohort_contract", "validation_group_counts"),
)
CENTRAL_FAMILY_IDS = frozenset(("chemistry-derived", "adversarial"))
REQUIRED_BINDING_NAMES = tuple(
    sorted(
        (
            "a2-optimizer-source-closure",
            "analysis-harness-source",
            "annotated-tag-object",
            "budget-harness-source",
            "cohort-manifest",
            "dependency-closure",
            "external-activation-receipt",
            "external-timestamp-receipt",
            "host-environment-isolation-manifest",
            "independent-fairness-review",
            "method-adapter-registry",
            "numeric-budget-profiles",
            "objective-transduction-pass-receipt",
            "price-and-repair-rule",
            "repository-source-closure",
            "seed-and-restart-manifest",
            "split-seed-record",
            "verifier-source-closure",
        )
    )
)


class A2ActivationError(ValueError):
    """Raised when an A2 phase lacks an exact activation closure."""


class A2ActivationTrustUnavailable(A2ActivationError):
    """Raised because no production activation trust path exists yet."""


def _ascii(name: str, value: object) -> None:
    if type(value) is not str or not value:
        raise A2ActivationError(f"{name} must be a nonempty string")
    try:
        value.encode("ascii")
    except UnicodeEncodeError as error:
        raise A2ActivationError(f"{name} must be ASCII") from error


def _sha256(name: str, value: object) -> None:
    if (
        type(value) is not str
        or len(value) != 64
        or any(character not in "0123456789abcdef" for character in value)
        or value == "0" * 64
    ):
        raise A2ActivationError(f"{name} must be a nonzero lowercase SHA-256 digest")


def _utc_timestamp(value: object) -> None:
    _ascii("activated_utc", value)
    assert isinstance(value, str)
    if not value.endswith("Z"):
        raise A2ActivationError("activated_utc must use UTC Z notation")
    try:
        parsed = datetime.fromisoformat(value[:-1] + "+00:00")
    except ValueError as error:
        raise A2ActivationError("activated_utc is invalid") from error
    if parsed.utcoffset() is None or parsed.utcoffset().total_seconds() != 0:
        raise A2ActivationError("activated_utc must be UTC")


@dataclass(frozen=True, slots=True, order=True)
class ActivationBinding:
    name: str
    sha256: str

    def __post_init__(self) -> None:
        _ascii("binding name", self.name)
        _sha256(f"binding {self.name}", self.sha256)


@dataclass(frozen=True, slots=True)
class ActivationClosure:
    activation_id: str
    protocol_sha256: str
    activated_utc: str
    bindings: tuple[ActivationBinding, ...]
    allowed_cohorts: tuple[str, ...] = ("held-out", "validation")
    status: str = ACTIVE_STATUS
    protocol_id: str = PROTOCOL_ID
    version: int = ACTIVATION_VERSION
    schema: str = ACTIVATION_SCHEMA

    def __post_init__(self) -> None:
        if type(self.schema) is not str or self.schema != ACTIVATION_SCHEMA:
            raise A2ActivationError("unsupported activation schema")
        if type(self.version) is not int or self.version != ACTIVATION_VERSION:
            raise A2ActivationError("unsupported activation version")
        if type(self.protocol_id) is not str or self.protocol_id != PROTOCOL_ID:
            raise A2ActivationError("activation names another protocol")
        if type(self.status) is not str or self.status != ACTIVE_STATUS:
            raise A2ActivationError("activation status is not active")
        _ascii("activation_id", self.activation_id)
        _sha256("protocol_sha256", self.protocol_sha256)
        _utc_timestamp(self.activated_utc)
        if (
            type(self.bindings) is not tuple
            or not all(type(item) is ActivationBinding for item in self.bindings)
            or self.bindings != tuple(sorted(self.bindings))
            or len(self.bindings) != len(set(self.bindings))
        ):
            raise A2ActivationError("activation bindings must be canonical and unique")
        for binding in self.bindings:
            ActivationBinding.__post_init__(binding)
        if tuple(item.name for item in self.bindings) != REQUIRED_BINDING_NAMES:
            raise A2ActivationError(
                "activation bindings differ from the required closure"
            )
        if (
            type(self.allowed_cohorts) is not tuple
            or any(type(item) is not str for item in self.allowed_cohorts)
            or self.allowed_cohorts != ("held-out", "validation")
        ):
            raise A2ActivationError(
                "active closure must authorize validation and held-out only"
            )


@dataclass(frozen=True, slots=True)
class A2Authorization:
    cohort: str
    protocol_sha256: str
    activation_closure_sha256: str | None
    authorization_status: str = "development-only"
    structural_validation_passed: bool = True

    def __post_init__(self) -> None:
        if type(self.cohort) is not str or self.cohort != "development":
            raise A2ActivationError(
                "A2Authorization is currently constructible for development only"
            )
        if (
            type(self.authorization_status) is not str
            or self.authorization_status != "development-only"
        ):
            raise A2ActivationError("development authorization status is invalid")
        if self.structural_validation_passed is not True:
            raise A2ActivationError("development protocol structure was not validated")
        _sha256("protocol_sha256", self.protocol_sha256)
        if self.activation_closure_sha256 is not None:
            raise A2ActivationError(
                "development authorization cannot carry an activation closure"
            )

    @property
    def confirmatory_eligible(self) -> bool:
        """Development authorization can never make evidence confirmatory."""

        return False

    @property
    def evidence_eligible(self) -> bool:
        """Development authorization can never make evidence eligible."""

        return False


@dataclass(frozen=True, slots=True)
class SyntheticActivationValidation:
    """Byte-level structural result for explicitly synthetic test fixtures.

    This is intentionally not an :class:`A2Authorization`. It cannot be used
    to open an evidence-bearing validation or held-out scope.
    """

    cohort: str
    protocol_sha256: str
    activation_closure_sha256: str
    resolved_bindings: tuple[ActivationBinding, ...]
    validation_status: str = "synthetic-structure-only"
    structural_validation_passed: bool = True

    def __post_init__(self) -> None:
        if self.cohort not in {"validation", "held-out"}:
            raise A2ActivationError(
                "synthetic activation validation requires a confirmatory cohort label"
            )
        if self.validation_status != "synthetic-structure-only":
            raise A2ActivationError("synthetic validation status is invalid")
        if self.structural_validation_passed is not True:
            raise A2ActivationError("synthetic protocol structure was not validated")
        _sha256("protocol_sha256", self.protocol_sha256)
        _sha256("activation_closure_sha256", self.activation_closure_sha256)
        if (
            not isinstance(self.resolved_bindings, tuple)
            or self.resolved_bindings != tuple(sorted(self.resolved_bindings))
            or tuple(item.name for item in self.resolved_bindings)
            != REQUIRED_BINDING_NAMES
        ):
            raise A2ActivationError(
                "synthetic resolved bindings differ from the required closure"
            )

    @property
    def confirmatory_eligible(self) -> bool:
        """Synthetic structural validation never authorizes evidence."""

        return False

    @property
    def evidence_eligible(self) -> bool:
        """Synthetic structural validation never authorizes evidence."""

        return False


def _strict_object(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
    result = {}
    for key, value in pairs:
        if key in result:
            raise A2ActivationError(f"duplicate JSON field {key!r}")
        result[key] = value
    return result


def _reject_constant(value: str) -> None:
    raise A2ActivationError(f"non-finite JSON constant {value!r} is forbidden")


def _parse_object(payload: bytes, *, context: str) -> dict[str, Any]:
    if type(payload) is not bytes:
        raise TypeError(f"{context} payload must be bytes")
    try:
        text = payload.decode("ascii")
    except UnicodeDecodeError as error:
        raise A2ActivationError(f"{context} payload must be ASCII") from error
    try:
        record = json.loads(
            text,
            object_pairs_hook=_strict_object,
            parse_constant=_reject_constant,
        )
    except json.JSONDecodeError as error:
        raise A2ActivationError(f"{context} payload is invalid JSON") from error
    if not isinstance(record, dict):
        raise A2ActivationError(f"{context} must be a JSON object")
    return record


def _nested(record: Mapping[str, Any], path: tuple[str, str]) -> object:
    section_name, field_name = path
    try:
        section = record[section_name]
    except KeyError as error:
        raise A2ActivationError(
            f"A2 protocol lacks section {section_name!r}"
        ) from error
    if not isinstance(section, dict):
        raise A2ActivationError(
            f"A2 protocol section {section_name!r} is not an object"
        )
    try:
        return section[field_name]
    except KeyError as error:
        raise A2ActivationError(
            f"A2 protocol lacks field {section_name}.{field_name}"
        ) from error


def _active_group_counts(name: str, value: object) -> None:
    if not isinstance(value, dict) or set(value) != CENTRAL_FAMILY_IDS:
        raise A2ActivationError(
            f"active {name} must name exactly both central families"
        )
    for family_id, count in value.items():
        if not isinstance(count, int) or isinstance(count, bool) or count < 8:
            raise A2ActivationError(
                f"active {name}.{family_id} must be an integer at least eight"
            )


def _validate_protocol_record(record: dict[str, Any]) -> str:
    _require_fields(
        record,
        set(PROTOCOL_TOP_LEVEL_FIELDS),
        context="A2 protocol",
    )
    if record["schema"] != PROTOCOL_SCHEMA:
        raise A2ActivationError("payload is not the registered A2 protocol schema")
    if (
        not isinstance(record["schema_version"], int)
        or isinstance(record["schema_version"], bool)
        or record["schema_version"] != PROTOCOL_SCHEMA_VERSION
    ):
        raise A2ActivationError("A2 protocol schema version is unsupported")
    if record["protocol_id"] != PROTOCOL_ID:
        raise A2ActivationError("payload is not the registered A2 protocol")
    activation_contract = record["activation_contract"]
    if not isinstance(activation_contract, dict):
        raise A2ActivationError("protocol activation_contract is not an object")
    for field_name in ("current_status", "active_status"):
        if field_name not in activation_contract:
            raise A2ActivationError(f"protocol activation_contract lacks {field_name}")
    status = record["document_status"]
    if status != activation_contract["current_status"]:
        raise A2ActivationError("protocol status fields disagree")
    if activation_contract["active_status"] != ACTIVE_STATUS:
        raise A2ActivationError("protocol active status differs from the firewall")
    if status not in {INACTIVE_STATUS, ACTIVE_STATUS}:
        raise A2ActivationError("protocol status is unknown")
    blockers = record["activation_blockers"]
    if not isinstance(blockers, list) or not all(
        isinstance(item, str) and item for item in blockers
    ):
        raise A2ActivationError("protocol activation_blockers must be text records")
    if status == INACTIVE_STATUS:
        if not blockers:
            raise A2ActivationError("inactive protocol must retain activation blockers")
        return status

    if blockers:
        raise A2ActivationError("active protocol retains unresolved blockers")
    for path in ACTIVE_DIGEST_PATHS:
        _sha256(".".join(path), _nested(record, path))
    for path in ACTIVE_COUNT_PATHS:
        _active_group_counts(".".join(path), _nested(record, path))
    return status


def _require_fields(
    record: dict[str, Any],
    expected: set[str],
    *,
    context: str,
) -> None:
    observed = set(record)
    if observed != expected:
        raise A2ActivationError(
            f"{context} fields differ: "
            f"missing={sorted(expected - observed)}, "
            f"unknown={sorted(observed - expected)}"
        )


def _canonical_bytes(record: object) -> bytes:
    return json.dumps(
        record,
        sort_keys=True,
        separators=(",", ":"),
        ensure_ascii=True,
        allow_nan=False,
    ).encode("ascii")


def activation_closure_record(closure: ActivationClosure) -> dict[str, object]:
    if type(closure) is not ActivationClosure:
        raise TypeError("closure must be exactly an ActivationClosure")
    ActivationClosure.__post_init__(closure)
    return {
        "schema": closure.schema,
        "version": closure.version,
        "protocol_id": closure.protocol_id,
        "status": closure.status,
        "activation_id": closure.activation_id,
        "protocol_sha256": closure.protocol_sha256,
        "activated_utc": closure.activated_utc,
        "allowed_cohorts": list(closure.allowed_cohorts),
        "bindings": [
            {"name": item.name, "sha256": item.sha256} for item in closure.bindings
        ],
    }


def encode_activation_closure_bytes(closure: ActivationClosure) -> bytes:
    return _canonical_bytes(activation_closure_record(closure))


def activation_closure_sha256(closure: ActivationClosure) -> str:
    return hashlib.sha256(encode_activation_closure_bytes(closure)).hexdigest()


def load_activation_closure(payload: bytes) -> ActivationClosure:
    record = _parse_object(payload, context="activation closure")
    _require_fields(
        record,
        {
            "schema",
            "version",
            "protocol_id",
            "status",
            "activation_id",
            "protocol_sha256",
            "activated_utc",
            "allowed_cohorts",
            "bindings",
        },
        context="activation closure",
    )
    bindings_value = record["bindings"]
    if not isinstance(bindings_value, list):
        raise A2ActivationError("activation bindings must be an array")
    bindings = []
    for item in bindings_value:
        if not isinstance(item, dict):
            raise A2ActivationError("activation binding must be an object")
        _require_fields(item, {"name", "sha256"}, context="activation binding")
        bindings.append(ActivationBinding(name=item["name"], sha256=item["sha256"]))
    cohorts_value = record["allowed_cohorts"]
    if not isinstance(cohorts_value, list):
        raise A2ActivationError("allowed_cohorts must be an array")
    closure = ActivationClosure(
        schema=record["schema"],
        version=record["version"],
        protocol_id=record["protocol_id"],
        status=record["status"],
        activation_id=record["activation_id"],
        protocol_sha256=record["protocol_sha256"],
        activated_utc=record["activated_utc"],
        allowed_cohorts=tuple(cohorts_value),
        bindings=tuple(bindings),
    )
    if encode_activation_closure_bytes(closure) != payload:
        raise A2ActivationError("activation closure is not canonical JSON")
    return closure


def _protocol_status(
    protocol_payload: bytes,
) -> tuple[str, str, dict[str, str]]:
    record = _parse_object(protocol_payload, context="A2 protocol")
    status = _validate_protocol_record(record)
    embedded_bindings: dict[str, str] = {}
    if status == ACTIVE_STATUS:
        for binding_name, path in PROTOCOL_BINDING_DIGEST_PATHS:
            digest = _nested(record, path)
            assert isinstance(digest, str)
            embedded_bindings[binding_name] = digest
    return PROTOCOL_ID, status, embedded_bindings


def _validate_active_closure_structure(
    *,
    cohort: str,
    protocol_status: str,
    protocol_digest: str,
    embedded_bindings: Mapping[str, str],
    closure: ActivationClosure | None,
    resolved_bindings: Mapping[str, str] | None,
) -> tuple[ActivationBinding, ...]:
    """Check digest structure without making any trust assertion."""

    if closure is None:
        raise A2ActivationError(f"{cohort} execution requires an activation closure")
    if type(closure) is not ActivationClosure:
        raise TypeError("closure must be exactly an ActivationClosure")
    ActivationClosure.__post_init__(closure)
    if protocol_status != ACTIVE_STATUS:
        raise A2ActivationError(
            f"{cohort} execution is forbidden while the protocol is inactive"
        )
    if closure.protocol_sha256 != protocol_digest:
        raise A2ActivationError("activation is bound to different protocol bytes")
    if resolved_bindings is None:
        raise A2ActivationError("resolved activation bindings are required")
    try:
        resolved = dict(resolved_bindings)
    except (TypeError, ValueError) as error:
        raise A2ActivationError("resolved activation bindings are invalid") from error
    expected = {item.name: item.sha256 for item in closure.bindings}
    if set(resolved) != set(expected):
        raise A2ActivationError(
            "resolved binding names differ from the activation closure"
        )
    for name, digest in resolved.items():
        _sha256(f"resolved binding {name}", digest)
        if digest != expected[name]:
            raise A2ActivationError(f"resolved binding {name!r} drifted")
    for name, digest in embedded_bindings.items():
        if resolved[name] != digest:
            raise A2ActivationError(
                f"resolved binding {name!r} differs from its embedded "
                "protocol digest"
            )
    return tuple(ActivationBinding(name, resolved[name]) for name in sorted(resolved))


def validate_synthetic_a2_activation_fixture(
    *,
    cohort: str,
    protocol_payload: bytes,
    closure: ActivationClosure,
    artifact_payloads: Mapping[str, bytes],
) -> SyntheticActivationValidation:
    """Validate an explicitly synthetic fixture by hashing artifact bytes.

    ``artifact_payloads`` contains bytes, not caller-asserted digests. This
    gives unit tests the same content-addressing shape as the future resolver,
    while the distinct return type and status prevent evidence eligibility.
    """

    if cohort not in {"validation", "held-out"}:
        raise A2ActivationError(
            "synthetic activation fixtures require validation or held-out labels"
        )
    _, protocol_status, embedded_bindings = _protocol_status(protocol_payload)
    protocol_digest = hashlib.sha256(protocol_payload).hexdigest()
    try:
        payloads = dict(artifact_payloads)
    except (TypeError, ValueError) as error:
        raise A2ActivationError("synthetic artifact payloads are invalid") from error
    if set(payloads) != set(REQUIRED_BINDING_NAMES):
        raise A2ActivationError(
            "synthetic artifact names differ from the activation closure"
        )
    resolved: dict[str, str] = {}
    for name in REQUIRED_BINDING_NAMES:
        payload = payloads[name]
        if type(payload) is not bytes or not payload:
            raise A2ActivationError(
                f"synthetic artifact {name!r} must be nonempty immutable bytes"
            )
        resolved[name] = hashlib.sha256(payload).hexdigest()
    bindings = _validate_active_closure_structure(
        cohort=cohort,
        protocol_status=protocol_status,
        protocol_digest=protocol_digest,
        embedded_bindings=embedded_bindings,
        closure=closure,
        resolved_bindings=resolved,
    )
    return SyntheticActivationValidation(
        cohort=cohort,
        protocol_sha256=protocol_digest,
        activation_closure_sha256=activation_closure_sha256(closure),
        resolved_bindings=bindings,
    )


def authorize_a2_phase(
    *,
    cohort: str,
    protocol_payload: bytes,
    closure: ActivationClosure | None,
    actual_bindings: Mapping[str, str] | None,
) -> A2Authorization:
    """Authorize development only; fail closed for confirmatory phases.

    Development is explicitly non-confirmatory and needs no closure.
    For migration diagnostics, validation and held-out inputs still receive
    all legacy structural checks. Even exact agreement cannot authorize them:
    caller-supplied digests are not an external trust proof. Production
    authorization remains unreachable until canonical receipts are verified
    against a pinned trust root by code that does not yet exist.
    """

    if cohort not in {"development", "validation", "held-out"}:
        raise A2ActivationError("cohort is invalid")
    _, protocol_status, embedded_bindings = _protocol_status(protocol_payload)
    protocol_digest = hashlib.sha256(protocol_payload).hexdigest()
    if cohort == "development":
        return A2Authorization(
            cohort=cohort,
            protocol_sha256=protocol_digest,
            activation_closure_sha256=None,
        )
    _validate_active_closure_structure(
        cohort=cohort,
        protocol_status=protocol_status,
        protocol_digest=protocol_digest,
        embedded_bindings=embedded_bindings,
        closure=closure,
        resolved_bindings=actual_bindings,
    )
    raise A2ActivationTrustUnavailable(
        "confirmatory A2 authorization is unavailable: no pinned trust root "
        "and no verified external activation-receipt implementation exist"
    )
