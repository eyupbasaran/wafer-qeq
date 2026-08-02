"""Canonical immutable evidence records for prospective A2 evaluation.

This module is a serialization and binding layer only.  Constructing or
decoding a record does not authorize validation or held-out execution, open a
cohort, run a method, or establish that an activation record is valid.

An outcome binds one attempt to every execution-defining artifact.  A gate
binds an aggregate decision to the exact outcome-record digests that informed
it.  Callers must use :func:`require_outcome_context` at trust boundaries:
self-consistent evidence from another case is still a transplant unless its
binding equals the independently expected binding.

Digest equality in this module proves identity only.  It does not prove the
semantics of a budget ledger, objective record, verifier report, host manifest,
source closure, or dependency closure.  Confirmatory ingestion must resolve
those named bytes and run their artifact-specific validators upstream.
"""

from __future__ import annotations

from collections import Counter, defaultdict
from dataclasses import dataclass, fields
import hashlib
import json
from typing import Any, NoReturn

from .a2_gate_scope import A2GateScope, require_gate_scope_integrity


PROTOCOL_ID = "waferqeq-a2-cmps-evaluation-v1"
EVIDENCE_VERSION = 2
OUTCOME_SCHEMA = "waferqeq.a2-outcome-evidence"
GATE_SCHEMA = "waferqeq.a2-gate-evidence"
ATTEMPT_MANIFEST_SCHEMA = "waferqeq.a2-attempt-manifest"
OUTCOME_KIND = "outcome"
GATE_KIND = "gate"
ATTEMPT_MANIFEST_KIND = "attempt-manifest"
COHORT_IDS = ("development", "held-out", "validation")
FAMILY_IDS = ("adversarial", "chemistry-derived")
OUTCOME_STATUSES = ("failed", "verified")
OUTCOME_FAILURE_CODES = (
    "algorithm-crash",
    "artifact-failure",
    "infrastructure-failure",
    "invalid-certificate",
    "memory-cap",
    "no-verified-incumbent",
    "unsupported",
    "wall-cap",
    "work-cap",
)
GATE_STATUSES = ("failed", "passed")
GATE_FAILURE_CODES = (
    "evidence-integrity-failure",
    "gate-condition-not-satisfied",
    "gate-not-evaluable",
)


class A2EvidenceError(ValueError):
    """Raised when evidence is malformed, noncanonical, or transplanted."""


def _is_int(value: object) -> bool:
    return isinstance(value, int) and not isinstance(value, bool)


def _nonnegative_integer(name: str, value: object) -> None:
    if not _is_int(value) or value < 0:
        raise A2EvidenceError(f"{name} must be a nonnegative integer")


def _identifier(name: str, value: object) -> None:
    if not isinstance(value, str) or not value:
        raise A2EvidenceError(f"{name} must be a nonempty string")
    if any(ord(character) < 0x21 or ord(character) > 0x7E for character in value):
        raise A2EvidenceError(
            f"{name} must contain only non-whitespace printable ASCII"
        )


def _sha256(name: str, value: object, *, optional: bool = False) -> None:
    if optional and value is None:
        return
    if (
        not isinstance(value, str)
        or len(value) != 64
        or any(character not in "0123456789abcdef" for character in value)
        or value == "0" * 64
    ):
        raise A2EvidenceError(f"{name} must be a nonzero lowercase SHA-256 digest")


def _strict_object(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
    result: dict[str, Any] = {}
    for key, value in pairs:
        if key in result:
            raise A2EvidenceError(f"duplicate JSON field {key!r}")
        result[key] = value
    return result


def _reject_constant(value: str) -> NoReturn:
    raise A2EvidenceError(f"non-finite JSON constant {value!r} is forbidden")


def _parse_object(payload: bytes, *, context: str) -> dict[str, Any]:
    if not isinstance(payload, bytes):
        raise TypeError(f"{context} payload must be bytes")
    try:
        text = payload.decode("ascii")
    except UnicodeDecodeError as error:
        raise A2EvidenceError(f"{context} payload must be ASCII") from error
    try:
        record = json.loads(
            text,
            object_pairs_hook=_strict_object,
            parse_constant=_reject_constant,
        )
    except json.JSONDecodeError as error:
        raise A2EvidenceError(f"{context} payload is invalid JSON") from error
    if not isinstance(record, dict):
        raise A2EvidenceError(f"{context} must be a JSON object")
    return record


def _require_fields(
    record: dict[str, Any],
    expected: frozenset[str],
    *,
    context: str,
) -> None:
    observed = set(record)
    if observed != expected:
        raise A2EvidenceError(
            f"{context} fields differ: "
            f"missing={sorted(expected - observed)}, "
            f"unknown={sorted(observed - expected)}"
        )


def _canonical_json_bytes(record: object) -> bytes:
    return json.dumps(
        record,
        sort_keys=True,
        separators=(",", ":"),
        ensure_ascii=True,
        allow_nan=False,
    ).encode("ascii")


def _record_sha256(payload: bytes) -> str:
    return hashlib.sha256(payload).hexdigest()


@dataclass(frozen=True, slots=True)
class A2EvidenceBinding:
    """Exact execution context expected for one method attempt.

    ``activation_record_sha256`` names an external activation or
    development-authorization record.  This module deliberately does not
    interpret that record or upgrade development evidence to confirmatory
    evidence.
    """

    protocol_id: str
    protocol_sha256: str
    activation_record_sha256: str
    cohort_id: str
    cohort_manifest_sha256: str
    family_id: str
    group_id: str
    case_id: str
    case_manifest_sha256: str
    method_id: str
    method_registry_sha256: str
    method_spec_sha256: str
    method_configuration_sha256: str
    applicability_receipt_sha256: str
    common_preprocessing_sha256: str
    budget_profile_sha256: str
    objective_source_sha256: str
    verifier_source_sha256: str
    source_closure_sha256: str
    dependency_closure_sha256: str
    host_manifest_sha256: str
    run_order_record_sha256: str
    replicate_id: str
    run_order_index: int
    seed: int
    seed_record_sha256: str
    attempt_id: str
    input_artifact_sha256: str
    attempt_index: int = 0
    permitted_retry_count: int = 0

    def __post_init__(self) -> None:
        if self.protocol_id != PROTOCOL_ID:
            raise A2EvidenceError("binding names another protocol")
        if self.cohort_id not in COHORT_IDS:
            raise A2EvidenceError("cohort_id is invalid")
        if self.family_id not in FAMILY_IDS:
            raise A2EvidenceError("family_id is invalid")
        for name in (
            "protocol_id",
            "cohort_id",
            "family_id",
            "group_id",
            "case_id",
            "method_id",
            "replicate_id",
            "attempt_id",
        ):
            _identifier(name, getattr(self, name))
        for name in (
            "protocol_sha256",
            "activation_record_sha256",
            "cohort_manifest_sha256",
            "case_manifest_sha256",
            "method_registry_sha256",
            "method_spec_sha256",
            "method_configuration_sha256",
            "applicability_receipt_sha256",
            "common_preprocessing_sha256",
            "budget_profile_sha256",
            "objective_source_sha256",
            "verifier_source_sha256",
            "source_closure_sha256",
            "dependency_closure_sha256",
            "host_manifest_sha256",
            "run_order_record_sha256",
            "seed_record_sha256",
            "input_artifact_sha256",
        ):
            _sha256(name, getattr(self, name))
        _nonnegative_integer("run_order_index", self.run_order_index)
        _nonnegative_integer("seed", self.seed)
        _nonnegative_integer("attempt_index", self.attempt_index)
        _nonnegative_integer(
            "permitted_retry_count",
            self.permitted_retry_count,
        )
        if self.seed > (1 << 64) - 1:
            raise A2EvidenceError("seed must fit in an unsigned 64-bit integer")
        if self.attempt_index > self.permitted_retry_count:
            raise A2EvidenceError(
                "attempt_index exceeds the permitted retry count"
            )


_BINDING_FIELDS = frozenset(field.name for field in fields(A2EvidenceBinding))


def evidence_binding_record(binding: A2EvidenceBinding) -> dict[str, object]:
    if not isinstance(binding, A2EvidenceBinding):
        raise TypeError("binding must be an A2EvidenceBinding")
    return {
        field.name: getattr(binding, field.name) for field in fields(A2EvidenceBinding)
    }


def encode_evidence_binding_bytes(binding: A2EvidenceBinding) -> bytes:
    return _canonical_json_bytes(evidence_binding_record(binding))


def evidence_binding_sha256(binding: A2EvidenceBinding) -> str:
    return _record_sha256(encode_evidence_binding_bytes(binding))


def _decode_binding(value: object) -> A2EvidenceBinding:
    if not isinstance(value, dict):
        raise A2EvidenceError("outcome binding must be an object")
    _require_fields(value, _BINDING_FIELDS, context="outcome binding")
    return A2EvidenceBinding(**value)


@dataclass(frozen=True, slots=True)
class A2AttemptManifest:
    """Canonical, exact pre-execution attempt ledger.

    Every retry slot is explicit.  For one case/method/replicate identity the
    manifest must contain attempt indices ``0..permitted_retry_count`` exactly
    once.  This deliberately forbids a post-hoc "best retry only" ledger.

    A manifest object and a syntactically valid digest do not prove that the
    bytes were preregistered.  A confirmatory trust boundary must additionally
    compare :func:`attempt_manifest_sha256` with an independently resolved
    activation binding.
    """

    manifest_id: str
    protocol_id: str
    protocol_sha256: str
    activation_record_sha256: str
    cohort_id: str
    cohort_manifest_sha256: str
    attempts: tuple[A2EvidenceBinding, ...]
    kind: str = ATTEMPT_MANIFEST_KIND
    version: int = EVIDENCE_VERSION
    schema: str = ATTEMPT_MANIFEST_SCHEMA

    def __post_init__(self) -> None:
        if self.schema != ATTEMPT_MANIFEST_SCHEMA:
            raise A2EvidenceError("unsupported attempt-manifest schema")
        if not _is_int(self.version) or self.version != EVIDENCE_VERSION:
            raise A2EvidenceError("unsupported attempt-manifest version")
        if self.kind != ATTEMPT_MANIFEST_KIND:
            raise A2EvidenceError("attempt-manifest kind is invalid")
        if self.protocol_id != PROTOCOL_ID:
            raise A2EvidenceError("attempt manifest names another protocol")
        if self.cohort_id not in COHORT_IDS:
            raise A2EvidenceError("attempt-manifest cohort_id is invalid")
        for name in ("manifest_id", "protocol_id", "cohort_id"):
            _identifier(name, getattr(self, name))
        for name in (
            "protocol_sha256",
            "activation_record_sha256",
            "cohort_manifest_sha256",
        ):
            _sha256(name, getattr(self, name))
        if (
            not isinstance(self.attempts, tuple)
            or not self.attempts
            or not all(
                isinstance(item, A2EvidenceBinding) for item in self.attempts
            )
        ):
            raise A2EvidenceError(
                "attempt manifest must contain a nonempty tuple of bindings"
            )
        canonical = tuple(
            sorted(
                self.attempts,
                key=encode_evidence_binding_bytes,
            )
        )
        if self.attempts != canonical:
            raise A2EvidenceError(
                "attempt-manifest bindings must be in canonical sorted order"
            )
        binding_digests = tuple(
            evidence_binding_sha256(item) for item in self.attempts
        )
        if len(binding_digests) != len(set(binding_digests)):
            raise A2EvidenceError(
                "attempt manifest contains a duplicate exact binding"
            )

        context = {
            "protocol_id": self.protocol_id,
            "protocol_sha256": self.protocol_sha256,
            "activation_record_sha256": self.activation_record_sha256,
            "cohort_id": self.cohort_id,
            "cohort_manifest_sha256": self.cohort_manifest_sha256,
        }
        retry_groups: dict[
            tuple[str, str, str, str, str],
            list[A2EvidenceBinding],
        ] = defaultdict(list)
        run_order_indices: set[int] = set()
        for binding in self.attempts:
            mismatched = tuple(
                name
                for name, expected in context.items()
                if getattr(binding, name) != expected
            )
            if mismatched:
                raise A2EvidenceError(
                    "attempt-manifest binding context mismatch: "
                    + ",".join(mismatched)
                )
            if binding.run_order_index in run_order_indices:
                raise A2EvidenceError(
                    "attempt manifest repeats a global run_order_index"
                )
            run_order_indices.add(binding.run_order_index)
            retry_groups[
                (
                    binding.family_id,
                    binding.group_id,
                    binding.case_id,
                    binding.method_id,
                    binding.replicate_id,
                )
            ].append(binding)

        for identity, bindings in retry_groups.items():
            permitted = {item.permitted_retry_count for item in bindings}
            if len(permitted) != 1:
                raise A2EvidenceError(
                    "retry slots disagree on permitted_retry_count for "
                    + "/".join(identity)
                )
            retry_count = next(iter(permitted))
            observed_indices = tuple(
                sorted(item.attempt_index for item in bindings)
            )
            expected_indices = tuple(range(retry_count + 1))
            if observed_indices != expected_indices:
                raise A2EvidenceError(
                    "attempt manifest does not contain the exact retry slots for "
                    + "/".join(identity)
                )


_ATTEMPT_MANIFEST_FIELDS = frozenset(
    (
        "activation_record_sha256",
        "attempts",
        "cohort_id",
        "cohort_manifest_sha256",
        "kind",
        "manifest_id",
        "protocol_id",
        "protocol_sha256",
        "schema",
        "version",
    )
)


def attempt_manifest_record(
    manifest: A2AttemptManifest,
) -> dict[str, object]:
    if not isinstance(manifest, A2AttemptManifest):
        raise TypeError("manifest must be an A2AttemptManifest")
    return {
        "schema": manifest.schema,
        "version": manifest.version,
        "kind": manifest.kind,
        "manifest_id": manifest.manifest_id,
        "protocol_id": manifest.protocol_id,
        "protocol_sha256": manifest.protocol_sha256,
        "activation_record_sha256": manifest.activation_record_sha256,
        "cohort_id": manifest.cohort_id,
        "cohort_manifest_sha256": manifest.cohort_manifest_sha256,
        "attempts": [
            evidence_binding_record(binding) for binding in manifest.attempts
        ],
    }


def encode_attempt_manifest_bytes(manifest: A2AttemptManifest) -> bytes:
    return _canonical_json_bytes(attempt_manifest_record(manifest))


def attempt_manifest_sha256(manifest: A2AttemptManifest) -> str:
    return _record_sha256(encode_attempt_manifest_bytes(manifest))


def decode_attempt_manifest_bytes(payload: bytes) -> A2AttemptManifest:
    parsed = _parse_object(payload, context="A2 attempt manifest")
    _require_fields(
        parsed,
        _ATTEMPT_MANIFEST_FIELDS,
        context="A2 attempt manifest",
    )
    if (
        parsed["schema"] != ATTEMPT_MANIFEST_SCHEMA
        or parsed["kind"] != ATTEMPT_MANIFEST_KIND
    ):
        raise A2EvidenceError("payload is not an A2 attempt manifest")
    attempts = parsed["attempts"]
    if not isinstance(attempts, list):
        raise A2EvidenceError("attempt-manifest attempts must be an array")
    manifest = A2AttemptManifest(
        schema=parsed["schema"],
        version=parsed["version"],
        kind=parsed["kind"],
        manifest_id=parsed["manifest_id"],
        protocol_id=parsed["protocol_id"],
        protocol_sha256=parsed["protocol_sha256"],
        activation_record_sha256=parsed["activation_record_sha256"],
        cohort_id=parsed["cohort_id"],
        cohort_manifest_sha256=parsed["cohort_manifest_sha256"],
        attempts=tuple(_decode_binding(value) for value in attempts),
    )
    if encode_attempt_manifest_bytes(manifest) != payload:
        raise A2EvidenceError("A2 attempt manifest is not canonical JSON")
    return manifest


@dataclass(frozen=True, slots=True)
class A2OutcomeRecord:
    """Terminal evidence for one bound attempt.

    ``output_artifact_sha256`` is required for both successful and failed
    attempts and names the worker's immutable terminal output envelope.  A
    failed attempt may retain an independently verified incumbent; schedule
    and verifier-report digests therefore form an optional pair on failures.
    """

    binding: A2EvidenceBinding
    status: str
    output_artifact_sha256: str
    budget_ledger_sha256: str
    trace_sha256: str
    verified_schedule_sha256: str | None
    verifier_report_sha256: str | None
    objective_record_sha256: str | None
    failure_code: str | None
    failure_evidence_sha256: str | None
    kind: str = OUTCOME_KIND
    version: int = EVIDENCE_VERSION
    schema: str = OUTCOME_SCHEMA

    def __post_init__(self) -> None:
        if self.schema != OUTCOME_SCHEMA:
            raise A2EvidenceError("unsupported outcome schema")
        if not _is_int(self.version) or self.version != EVIDENCE_VERSION:
            raise A2EvidenceError("unsupported outcome version")
        if self.kind != OUTCOME_KIND:
            raise A2EvidenceError("outcome kind is invalid")
        if not isinstance(self.binding, A2EvidenceBinding):
            raise TypeError("binding must be an A2EvidenceBinding")
        if self.status not in OUTCOME_STATUSES:
            raise A2EvidenceError("outcome status is invalid")
        for name in (
            "output_artifact_sha256",
            "budget_ledger_sha256",
            "trace_sha256",
        ):
            _sha256(name, getattr(self, name))
        _sha256(
            "verified_schedule_sha256",
            self.verified_schedule_sha256,
            optional=True,
        )
        _sha256(
            "verifier_report_sha256",
            self.verifier_report_sha256,
            optional=True,
        )
        _sha256(
            "objective_record_sha256",
            self.objective_record_sha256,
            optional=True,
        )
        schedule_pair = (
            self.verified_schedule_sha256 is not None,
            self.verifier_report_sha256 is not None,
        )
        if schedule_pair[0] != schedule_pair[1]:
            raise A2EvidenceError(
                "schedule and verifier-report digests must be present together"
            )
        if schedule_pair[0] != (self.objective_record_sha256 is not None):
            raise A2EvidenceError(
                "a retained verified schedule requires its exact objective record"
            )
        if self.status == "verified":
            if not all(schedule_pair):
                raise A2EvidenceError(
                    "verified outcome requires schedule and verifier-report digests"
                )
            if (
                self.failure_code is not None
                or self.failure_evidence_sha256 is not None
            ):
                raise A2EvidenceError(
                    "verified outcome cannot contain failure evidence"
                )
            return
        if self.failure_code not in OUTCOME_FAILURE_CODES:
            raise A2EvidenceError("failed outcome requires a registered failure code")
        _sha256("failure_evidence_sha256", self.failure_evidence_sha256)
        if self.failure_code in {"no-verified-incumbent", "unsupported"} and any(
            schedule_pair
        ):
            raise A2EvidenceError(
                f"{self.failure_code} cannot retain a verified schedule"
            )


_OUTCOME_FIELDS = frozenset(
    (
        "binding",
        "binding_sha256",
        "budget_ledger_sha256",
        "failure_code",
        "failure_evidence_sha256",
        "kind",
        "output_artifact_sha256",
        "objective_record_sha256",
        "schema",
        "status",
        "trace_sha256",
        "verified_schedule_sha256",
        "verifier_report_sha256",
        "version",
    )
)


def outcome_record(record: A2OutcomeRecord) -> dict[str, object]:
    if not isinstance(record, A2OutcomeRecord):
        raise TypeError("record must be an A2OutcomeRecord")
    return {
        "schema": record.schema,
        "version": record.version,
        "kind": record.kind,
        "binding": evidence_binding_record(record.binding),
        "binding_sha256": evidence_binding_sha256(record.binding),
        "status": record.status,
        "output_artifact_sha256": record.output_artifact_sha256,
        "budget_ledger_sha256": record.budget_ledger_sha256,
        "trace_sha256": record.trace_sha256,
        "verified_schedule_sha256": record.verified_schedule_sha256,
        "verifier_report_sha256": record.verifier_report_sha256,
        "objective_record_sha256": record.objective_record_sha256,
        "failure_code": record.failure_code,
        "failure_evidence_sha256": record.failure_evidence_sha256,
    }


def encode_outcome_record_bytes(record: A2OutcomeRecord) -> bytes:
    return _canonical_json_bytes(outcome_record(record))


def outcome_record_sha256(record: A2OutcomeRecord) -> str:
    return _record_sha256(encode_outcome_record_bytes(record))


def decode_outcome_record_bytes(payload: bytes) -> A2OutcomeRecord:
    parsed = _parse_object(payload, context="A2 outcome evidence")
    _require_fields(parsed, _OUTCOME_FIELDS, context="A2 outcome evidence")
    if parsed["schema"] != OUTCOME_SCHEMA or parsed["kind"] != OUTCOME_KIND:
        raise A2EvidenceError("payload is not A2 outcome evidence")
    binding = _decode_binding(parsed["binding"])
    expected_binding_digest = evidence_binding_sha256(binding)
    if parsed["binding_sha256"] != expected_binding_digest:
        raise A2EvidenceError("embedded outcome binding digest mismatch")
    record = A2OutcomeRecord(
        schema=parsed["schema"],
        version=parsed["version"],
        kind=parsed["kind"],
        binding=binding,
        status=parsed["status"],
        output_artifact_sha256=parsed["output_artifact_sha256"],
        budget_ledger_sha256=parsed["budget_ledger_sha256"],
        trace_sha256=parsed["trace_sha256"],
        verified_schedule_sha256=parsed["verified_schedule_sha256"],
        verifier_report_sha256=parsed["verifier_report_sha256"],
        objective_record_sha256=parsed["objective_record_sha256"],
        failure_code=parsed["failure_code"],
        failure_evidence_sha256=parsed["failure_evidence_sha256"],
    )
    if encode_outcome_record_bytes(record) != payload:
        raise A2EvidenceError("A2 outcome evidence is not canonical JSON")
    return record


@dataclass(frozen=True, slots=True)
class A2GateRecord:
    """Canonical aggregate decision bound to exact outcome records.

    This is a serialization object, not an evaluator capability.  In
    particular, setting ``status="passed"`` and supplying digest-shaped
    strings does not make a confirmatory pass evidence-eligible.
    """

    protocol_id: str
    protocol_sha256: str
    activation_record_sha256: str
    cohort_id: str
    cohort_manifest_sha256: str
    gate_scope_sha256: str
    gate_id: str
    analysis_id: str
    analysis_configuration_sha256: str
    analysis_source_sha256: str
    method_registry_sha256: str
    budget_profile_sha256: str
    objective_source_sha256: str
    verifier_source_sha256: str
    source_closure_sha256: str
    dependency_closure_sha256: str
    host_manifest_sha256: str
    input_artifact_sha256: str
    attempt_manifest_sha256: str
    outcome_record_sha256s: tuple[str, ...]
    status: str
    output_artifact_sha256: str
    failure_code: str | None
    failure_evidence_sha256: str | None
    evaluator_receipt_sha256: str | None
    evaluator_closure_sha256: str | None
    kind: str = GATE_KIND
    version: int = EVIDENCE_VERSION
    schema: str = GATE_SCHEMA

    def __post_init__(self) -> None:
        if self.schema != GATE_SCHEMA:
            raise A2EvidenceError("unsupported gate schema")
        if not _is_int(self.version) or self.version != EVIDENCE_VERSION:
            raise A2EvidenceError("unsupported gate version")
        if self.kind != GATE_KIND:
            raise A2EvidenceError("gate kind is invalid")
        if self.protocol_id != PROTOCOL_ID:
            raise A2EvidenceError("gate names another protocol")
        if self.cohort_id not in COHORT_IDS:
            raise A2EvidenceError("gate cohort_id is invalid")
        for name in (
            "protocol_id",
            "cohort_id",
            "gate_id",
            "analysis_id",
        ):
            _identifier(name, getattr(self, name))
        for name in (
            "protocol_sha256",
            "activation_record_sha256",
            "cohort_manifest_sha256",
            "gate_scope_sha256",
            "analysis_configuration_sha256",
            "analysis_source_sha256",
            "method_registry_sha256",
            "budget_profile_sha256",
            "objective_source_sha256",
            "verifier_source_sha256",
            "source_closure_sha256",
            "dependency_closure_sha256",
            "host_manifest_sha256",
            "input_artifact_sha256",
            "attempt_manifest_sha256",
            "output_artifact_sha256",
        ):
            _sha256(name, getattr(self, name))
        _sha256(
            "evaluator_receipt_sha256",
            self.evaluator_receipt_sha256,
            optional=True,
        )
        _sha256(
            "evaluator_closure_sha256",
            self.evaluator_closure_sha256,
            optional=True,
        )
        if (self.evaluator_receipt_sha256 is None) != (
            self.evaluator_closure_sha256 is None
        ):
            raise A2EvidenceError(
                "evaluator receipt and closure digests must be present together"
            )
        if self.gate_scope_sha256 != self.cohort_manifest_sha256:
            raise A2EvidenceError(
                "gate_scope_sha256 must equal the authoritative "
                "cohort_manifest_sha256"
            )
        if (
            not isinstance(self.outcome_record_sha256s, tuple)
            or not self.outcome_record_sha256s
            or self.outcome_record_sha256s != tuple(sorted(self.outcome_record_sha256s))
            or len(self.outcome_record_sha256s) != len(set(self.outcome_record_sha256s))
        ):
            raise A2EvidenceError(
                "outcome_record_sha256s must be nonempty, sorted, and unique"
            )
        for digest in self.outcome_record_sha256s:
            _sha256("outcome record digest", digest)
        if self.status not in GATE_STATUSES:
            raise A2EvidenceError("gate status is invalid")
        if self.status == "passed":
            if (
                self.failure_code is not None
                or self.failure_evidence_sha256 is not None
            ):
                raise A2EvidenceError("passed gate cannot contain failure evidence")
            if self.evaluator_receipt_sha256 is None:
                raise A2EvidenceError(
                    "passed gate requires evaluator receipt and closure digests"
                )
            return
        if self.failure_code not in GATE_FAILURE_CODES:
            raise A2EvidenceError("failed gate requires a registered failure code")
        _sha256("failure_evidence_sha256", self.failure_evidence_sha256)


_GATE_FIELDS = frozenset(field.name for field in fields(A2GateRecord))


def gate_record(record: A2GateRecord) -> dict[str, object]:
    if not isinstance(record, A2GateRecord):
        raise TypeError("record must be an A2GateRecord")
    values: dict[str, object] = {
        field.name: getattr(record, field.name) for field in fields(A2GateRecord)
    }
    values["outcome_record_sha256s"] = list(record.outcome_record_sha256s)
    return values


def encode_gate_record_bytes(record: A2GateRecord) -> bytes:
    return _canonical_json_bytes(gate_record(record))


def gate_record_sha256(record: A2GateRecord) -> str:
    return _record_sha256(encode_gate_record_bytes(record))


def decode_gate_record_bytes(payload: bytes) -> A2GateRecord:
    parsed = _parse_object(payload, context="A2 gate evidence")
    _require_fields(parsed, _GATE_FIELDS, context="A2 gate evidence")
    if parsed["schema"] != GATE_SCHEMA or parsed["kind"] != GATE_KIND:
        raise A2EvidenceError("payload is not A2 gate evidence")
    outcome_hashes = parsed["outcome_record_sha256s"]
    if not isinstance(outcome_hashes, list):
        raise A2EvidenceError("outcome_record_sha256s must be an array")
    record = A2GateRecord(
        schema=parsed["schema"],
        version=parsed["version"],
        kind=parsed["kind"],
        protocol_id=parsed["protocol_id"],
        protocol_sha256=parsed["protocol_sha256"],
        activation_record_sha256=parsed["activation_record_sha256"],
        cohort_id=parsed["cohort_id"],
        cohort_manifest_sha256=parsed["cohort_manifest_sha256"],
        gate_scope_sha256=parsed["gate_scope_sha256"],
        gate_id=parsed["gate_id"],
        analysis_id=parsed["analysis_id"],
        analysis_configuration_sha256=parsed["analysis_configuration_sha256"],
        analysis_source_sha256=parsed["analysis_source_sha256"],
        method_registry_sha256=parsed["method_registry_sha256"],
        budget_profile_sha256=parsed["budget_profile_sha256"],
        objective_source_sha256=parsed["objective_source_sha256"],
        verifier_source_sha256=parsed["verifier_source_sha256"],
        source_closure_sha256=parsed["source_closure_sha256"],
        dependency_closure_sha256=parsed["dependency_closure_sha256"],
        host_manifest_sha256=parsed["host_manifest_sha256"],
        input_artifact_sha256=parsed["input_artifact_sha256"],
        attempt_manifest_sha256=parsed["attempt_manifest_sha256"],
        outcome_record_sha256s=tuple(outcome_hashes),
        status=parsed["status"],
        output_artifact_sha256=parsed["output_artifact_sha256"],
        failure_code=parsed["failure_code"],
        failure_evidence_sha256=parsed["failure_evidence_sha256"],
        evaluator_receipt_sha256=parsed["evaluator_receipt_sha256"],
        evaluator_closure_sha256=parsed["evaluator_closure_sha256"],
    )
    if encode_gate_record_bytes(record) != payload:
        raise A2EvidenceError("A2 gate evidence is not canonical JSON")
    return record


A2Record = A2OutcomeRecord | A2GateRecord


def encode_record_bytes(record: A2Record) -> bytes:
    if isinstance(record, A2OutcomeRecord):
        return encode_outcome_record_bytes(record)
    if isinstance(record, A2GateRecord):
        return encode_gate_record_bytes(record)
    raise TypeError("record must be an A2OutcomeRecord or A2GateRecord")


def record_sha256(record: A2Record) -> str:
    return _record_sha256(encode_record_bytes(record))


def decode_record_bytes(payload: bytes) -> A2Record:
    parsed = _parse_object(payload, context="A2 evidence")
    schema = parsed.get("schema")
    kind = parsed.get("kind")
    if schema == OUTCOME_SCHEMA and kind == OUTCOME_KIND:
        return decode_outcome_record_bytes(payload)
    if schema == GATE_SCHEMA and kind == GATE_KIND:
        return decode_gate_record_bytes(payload)
    raise A2EvidenceError("unknown A2 evidence schema or kind")


def require_outcome_context(
    record: A2OutcomeRecord,
    expected_binding: A2EvidenceBinding,
    *,
    expected_output_artifact_sha256: str | None = None,
    expected_record_sha256: str | None = None,
) -> None:
    """Reject valid but context-incompatible evidence at a trust boundary."""

    if not isinstance(record, A2OutcomeRecord):
        raise TypeError("record must be an A2OutcomeRecord")
    if not isinstance(expected_binding, A2EvidenceBinding):
        raise TypeError("expected_binding must be an A2EvidenceBinding")
    if record.binding != expected_binding:
        mismatched = tuple(
            field.name
            for field in fields(A2EvidenceBinding)
            if getattr(record.binding, field.name)
            != getattr(expected_binding, field.name)
        )
        raise A2EvidenceError(
            "outcome evidence binding mismatch: " + ",".join(mismatched)
        )
    if expected_output_artifact_sha256 is not None:
        _sha256(
            "expected_output_artifact_sha256",
            expected_output_artifact_sha256,
        )
        if record.output_artifact_sha256 != expected_output_artifact_sha256:
            raise A2EvidenceError("outcome output artifact digest mismatch")
    if expected_record_sha256 is not None:
        _sha256("expected_record_sha256", expected_record_sha256)
        if outcome_record_sha256(record) != expected_record_sha256:
            raise A2EvidenceError("outcome record digest mismatch")


def require_confirmatory_evaluator_receipt(gate: A2GateRecord) -> None:
    """Fail closed until evaluator receipt *bytes* have a trusted resolver.

    The two evaluator digests in :class:`A2GateRecord` are names only.  They
    cannot establish that a deterministic evaluator produced ``status`` or
    that the evaluator belongs to the frozen source closure.  A future
    implementation must accept canonical receipt bytes, replay/recompute the
    decision, and compare an independently resolved evaluator closure before
    this boundary can return for a confirmatory pass.
    """

    if not isinstance(gate, A2GateRecord):
        raise TypeError("gate must be an A2GateRecord")
    if gate.cohort_id == "development" or gate.status != "passed":
        return
    raise A2EvidenceError(
        "confirmatory passed gate is not evidence-eligible until the "
        "deterministic evaluator receipt bytes and evaluator source "
        "closure are independently resolved"
    )


def require_gate_outcomes(
    gate: A2GateRecord,
    outcomes: tuple[A2OutcomeRecord, ...],
    *,
    scope: A2GateScope | None = None,
    attempt_manifest: A2AttemptManifest | None = None,
    expected_attempt_manifest_sha256: str | None = None,
    structural_only: bool = False,
) -> None:
    """Require a gate to name exact records from its authoritative scope.

    Development evidence may be checked without an opened scope because it is
    never confirmatory.  Validation and held-out evidence require an opened
    scope, the exact canonical attempt manifest, and its independently
    resolved activation digest.

    This function currently cannot resolve evaluator receipt bytes or prove
    their source closure.  Consequently no confirmatory ``passed`` record is
    evidence-eligible yet, even if its two evaluator fields contain valid
    digest syntax.  This is an intentional fail-closed boundary.

    ``structural_only=True`` exists only for synthetic fixtures.  It exercises
    every structural/context check below but does not make a confirmatory gate
    evidence-eligible.
    """

    if not isinstance(gate, A2GateRecord):
        raise TypeError("gate must be an A2GateRecord")
    if not isinstance(outcomes, tuple):
        raise TypeError("outcomes must be a tuple")
    if not all(isinstance(item, A2OutcomeRecord) for item in outcomes):
        raise TypeError("outcomes must contain A2OutcomeRecord objects")
    if scope is not None and not isinstance(scope, A2GateScope):
        raise TypeError("scope must be an A2GateScope or None")
    if scope is not None:
        require_gate_scope_integrity(scope)
    if not isinstance(structural_only, bool):
        raise TypeError("structural_only must be a bool")
    if attempt_manifest is not None and not isinstance(
        attempt_manifest,
        A2AttemptManifest,
    ):
        raise TypeError(
            "attempt_manifest must be an A2AttemptManifest or None"
        )
    if expected_attempt_manifest_sha256 is not None:
        _sha256(
            "expected_attempt_manifest_sha256",
            expected_attempt_manifest_sha256,
        )
        if attempt_manifest is None:
            raise A2EvidenceError(
                "an expected attempt-manifest digest requires resolved "
                "attempt-manifest bytes"
            )
    if gate.status == "passed" and not any(
        outcome.status == "verified" for outcome in outcomes
    ):
        raise A2EvidenceError(
            "a passed gate cannot be supported when every attempt failed"
        )
    if gate.cohort_id != "development" and scope is None:
        raise A2EvidenceError(
            "confirmatory gate evidence requires an opened gate scope"
        )
    if (
        gate.cohort_id != "development"
        and scope is not None
        and not getattr(scope, "evidence_eligible", False)
        and not structural_only
    ):
        raise A2EvidenceError(
            "synthetic gate scope is not eligible for confirmatory evidence"
        )
    observed = tuple(sorted(outcome_record_sha256(item) for item in outcomes))
    if len(observed) != len(set(observed)):
        raise A2EvidenceError("supplied outcomes contain duplicate record digests")
    if observed != gate.outcome_record_sha256s:
        raise A2EvidenceError("gate outcome-record digest set mismatch")
    expected_context = {
        "protocol_id": gate.protocol_id,
        "protocol_sha256": gate.protocol_sha256,
        "activation_record_sha256": gate.activation_record_sha256,
        "cohort_id": gate.cohort_id,
        "cohort_manifest_sha256": gate.cohort_manifest_sha256,
        "method_registry_sha256": gate.method_registry_sha256,
        "budget_profile_sha256": gate.budget_profile_sha256,
        "objective_source_sha256": gate.objective_source_sha256,
        "verifier_source_sha256": gate.verifier_source_sha256,
        "source_closure_sha256": gate.source_closure_sha256,
        "dependency_closure_sha256": gate.dependency_closure_sha256,
        "host_manifest_sha256": gate.host_manifest_sha256,
    }
    for outcome in outcomes:
        mismatched = tuple(
            name
            for name, expected in expected_context.items()
            if getattr(outcome.binding, name) != expected
        )
        if mismatched:
            raise A2EvidenceError(
                "gate/outcome execution context mismatch: " + ",".join(mismatched)
            )
    if attempt_manifest is not None:
        observed_manifest_digest = attempt_manifest_sha256(attempt_manifest)
        if observed_manifest_digest != gate.attempt_manifest_sha256:
            raise A2EvidenceError(
                "gate attempt-manifest digest differs from resolved bytes"
            )
        if (
            expected_attempt_manifest_sha256 is not None
            and observed_manifest_digest
            != expected_attempt_manifest_sha256
        ):
            raise A2EvidenceError(
                "attempt manifest differs from the independently expected "
                "activation binding"
            )
        manifest_context = {
            "protocol_id": gate.protocol_id,
            "protocol_sha256": gate.protocol_sha256,
            "activation_record_sha256": gate.activation_record_sha256,
            "cohort_id": gate.cohort_id,
            "cohort_manifest_sha256": gate.cohort_manifest_sha256,
        }
        manifest_mismatches = tuple(
            name
            for name, expected in manifest_context.items()
            if getattr(attempt_manifest, name) != expected
        )
        if manifest_mismatches:
            raise A2EvidenceError(
                "gate/attempt-manifest context mismatch: "
                + ",".join(manifest_mismatches)
            )
        expected_attempts = Counter(
            evidence_binding_sha256(binding)
            for binding in attempt_manifest.attempts
        )
        observed_attempts = Counter(
            evidence_binding_sha256(outcome.binding) for outcome in outcomes
        )
        if observed_attempts != expected_attempts:
            missing = sum((expected_attempts - observed_attempts).values())
            extra = sum((observed_attempts - expected_attempts).values())
            raise A2EvidenceError(
                "outcomes differ from the exact attempt-manifest multiset: "
                f"{missing} missing, {extra} extra"
            )
    elif gate.cohort_id != "development":
        raise A2EvidenceError(
            "confirmatory evidence requires resolved attempt-manifest bytes"
        )
    if (
        gate.cohort_id != "development"
        and expected_attempt_manifest_sha256 is None
    ):
        raise A2EvidenceError(
            "confirmatory evidence requires an independently expected "
            "attempt-manifest digest"
        )
    if scope is None:
        return

    scope_context = {
        "protocol_sha256": scope.protocol_sha256,
        "activation_record_sha256": scope.activation_closure_sha256,
        "cohort_id": scope.cohort_id,
        "cohort_manifest_sha256": scope.scope_sha256,
        "gate_scope_sha256": scope.scope_sha256,
    }
    gate_mismatches = tuple(
        name
        for name, expected in scope_context.items()
        if getattr(gate, name) != expected
    )
    if gate_mismatches:
        raise A2EvidenceError(
            "gate/scope execution context mismatch: "
            + ",".join(gate_mismatches)
        )

    scope_cases = {
        (group.family_id, group.group_id, case.case_id): case
        for group in scope.groups
        for case in group.cases
    }
    observed_cases: set[tuple[str, str, str]] = set()
    observed_methods: dict[tuple[str, str, str], set[str]] = {
        identity: set() for identity in scope_cases
    }
    binding_digests: set[str] = set()
    for outcome in outcomes:
        binding = outcome.binding
        binding_digest = evidence_binding_sha256(binding)
        if binding_digest in binding_digests:
            raise A2EvidenceError(
                "supplied outcomes contain duplicate attempt bindings"
            )
        binding_digests.add(binding_digest)
        identity = (binding.family_id, binding.group_id, binding.case_id)
        case = scope_cases.get(identity)
        if case is None:
            raise A2EvidenceError("outcome references a case outside gate scope")
        observed_cases.add(identity)
        observed_methods[identity].add(binding.method_id)
        if binding.case_manifest_sha256 != case.case_manifest_sha256:
            raise A2EvidenceError("outcome case-manifest digest differs from gate scope")
        if binding.input_artifact_sha256 != case.input_artifact_sha256:
            raise A2EvidenceError("outcome input-artifact digest differs from gate scope")
        if binding.method_registry_sha256 != scope.method_registry_sha256:
            raise A2EvidenceError("outcome method-registry digest differs from gate scope")
        if binding.method_id not in case.required_method_ids:
            raise A2EvidenceError("outcome method is not required by gate scope")
        applicable = binding.method_id in case.applicable_method_ids
        if applicable and outcome.failure_code == "unsupported":
            raise A2EvidenceError(
                "applicable gate-scope method emitted unsupported evidence"
            )
        if not applicable and not (
            outcome.status == "failed" and outcome.failure_code == "unsupported"
        ):
            raise A2EvidenceError(
                "inapplicable gate-scope method lacks explicit unsupported evidence"
            )

    if observed_cases != set(scope_cases):
        raise A2EvidenceError(
            "gate outcomes do not cover every authoritative scope case"
        )
    for identity, case in scope_cases.items():
        if observed_methods[identity] != set(case.required_method_ids):
            raise A2EvidenceError(
                "gate outcomes do not cover every required method for "
                + "/".join(identity)
            )

    if not structural_only:
        require_confirmatory_evaluator_receipt(gate)
