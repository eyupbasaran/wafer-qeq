"""Activation-bound authoritative cohort scope for prospective A2 gates.

The scope is the canonical cohort-manifest payload named by an externally
activated A2 closure.  It contains identities and prospective facts only; it
contains no method outcomes, selected comparator, or gate result.

An :class:`A2GateScope` cannot be created through its public constructor.
Call :func:`open_gate_scope`, which re-authorizes the phase, checks the exact
activation-bound cohort-manifest digest, validates protocol/closure
cross-bindings, and strictly decodes the canonical scope bytes.
"""

from __future__ import annotations

from dataclasses import dataclass
import hashlib
import json
from typing import Any, Mapping, NoReturn

from .a2_activation import (
    PROTOCOL_ID,
    A2Authorization,
    ActivationClosure,
    SyntheticActivationValidation,
    authorize_a2_phase,
)
from .a2_analysis import A2_METHOD_ID, FAMILY_IDS
from .a2_methods import (
    ABLATION_METHOD_IDS,
    EXACT_EVALUATOR_ID,
    REQUIRED_CONTROL_IDS,
)


GATE_SCOPE_SCHEMA = "waferqeq.a2-gate-scope"
GATE_SCOPE_VERSION = 1
EXACT_QUALITY_CASES_PER_FAMILY = 50
CONFIRMATORY_COHORT_IDS = ("held-out", "validation")
SCOPE_REQUIRED_BASE_METHOD_IDS = tuple(
    sorted((A2_METHOD_ID, *ABLATION_METHOD_IDS, *REQUIRED_CONTROL_IDS))
)

_TOP_LEVEL_FIELDS = frozenset(
    (
        "cohort_id",
        "groups",
        "method_registry_sha256",
        "protocol_id",
        "schema",
        "scope_id",
        "split_seed_record_sha256",
        "version",
    )
)
_GROUP_FIELDS = frozenset(("cases", "family_id", "grammar_id", "group_id"))
_CASE_FIELDS = frozenset(
    (
        "applicable_method_ids",
        "case_id",
        "case_manifest_sha256",
        "certified_lower_bound",
        "exact_quality_membership",
        "input_artifact_sha256",
        "required_method_ids",
    )
)
_EXACT_QUALITY_FIELDS = frozenset(
    ("certified_optimum_epochs", "optimum_receipt_sha256")
)
_LOWER_BOUND_FIELDS = frozenset(
    ("certified_lower_bound_epochs", "lower_bound_receipt_sha256")
)

# These are the activation-closure names for the non-circular digests embedded
# in active protocol bytes.  In particular, the scope does not contain the
# active protocol digest: the protocol contains the scope digest.
_PROTOCOL_BINDING_PATHS = (
    (
        "cohort-manifest",
        "cohort_contract",
        "group_manifest_sha256",
    ),
    (
        "split-seed-record",
        "cohort_contract",
        "split_seed_record_sha256",
    ),
    (
        "method-adapter-registry",
        "method_registry",
        "registry_manifest_sha256",
    ),
    (
        "a2-optimizer-source-closure",
        "a2_search_contract",
        "optimizer_source_sha256",
    ),
    (
        "price-and-repair-rule",
        "a2_search_contract",
        "price_and_repair_rule_sha256",
    ),
    (
        "numeric-budget-profiles",
        "budget_contract",
        "numeric_profiles_manifest_sha256",
    ),
    (
        "host-environment-isolation-manifest",
        "execution_contract",
        "host_environment_manifest_sha256",
    ),
    (
        "seed-and-restart-manifest",
        "execution_contract",
        "seed_and_restart_manifest_sha256",
    ),
)

_OPEN_SCOPE_TOKEN = object()


class A2GateScopeError(ValueError):
    """The authoritative gate scope is malformed or context-incompatible."""


def _is_int(value: object) -> bool:
    return isinstance(value, int) and not isinstance(value, bool)


def _nonnegative_integer(name: str, value: object) -> None:
    if not _is_int(value) or value < 0:
        raise A2GateScopeError(f"{name} must be a nonnegative integer")


def _identifier(name: str, value: object) -> None:
    if not isinstance(value, str) or not value:
        raise A2GateScopeError(f"{name} must be a nonempty string")
    if any(ord(character) < 0x21 or ord(character) > 0x7E for character in value):
        raise A2GateScopeError(
            f"{name} must contain only non-whitespace printable ASCII"
        )


def _sha256(name: str, value: object) -> None:
    if (
        not isinstance(value, str)
        or len(value) != 64
        or any(character not in "0123456789abcdef" for character in value)
        or value == "0" * 64
    ):
        raise A2GateScopeError(
            f"{name} must be a nonzero lowercase SHA-256 digest"
        )


def _strict_object(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
    result: dict[str, Any] = {}
    for key, value in pairs:
        if key in result:
            raise A2GateScopeError(f"duplicate JSON field {key!r}")
        result[key] = value
    return result


def _reject_constant(value: str) -> NoReturn:
    raise A2GateScopeError(f"non-finite JSON constant {value!r} is forbidden")


def _parse_object(payload: bytes, *, context: str) -> dict[str, Any]:
    if not isinstance(payload, bytes):
        raise TypeError(f"{context} payload must be bytes")
    try:
        text = payload.decode("ascii")
    except UnicodeDecodeError as error:
        raise A2GateScopeError(f"{context} payload must be ASCII") from error
    try:
        record = json.loads(
            text,
            object_pairs_hook=_strict_object,
            parse_constant=_reject_constant,
        )
    except json.JSONDecodeError as error:
        raise A2GateScopeError(f"{context} payload is invalid JSON") from error
    if not isinstance(record, dict):
        raise A2GateScopeError(f"{context} must be a JSON object")
    return record


def _canonical_bytes(record: object) -> bytes:
    return json.dumps(
        record,
        sort_keys=True,
        separators=(",", ":"),
        ensure_ascii=True,
        allow_nan=False,
    ).encode("ascii")


def _require_fields(
    record: dict[str, Any],
    expected: frozenset[str],
    *,
    context: str,
) -> None:
    observed = set(record)
    if observed != expected:
        raise A2GateScopeError(
            f"{context} fields differ: "
            f"missing={sorted(expected - observed)}, "
            f"unknown={sorted(observed - expected)}"
        )


def _string_tuple(
    name: str,
    value: object,
    *,
    nonempty: bool,
) -> tuple[str, ...]:
    if not isinstance(value, list):
        raise A2GateScopeError(f"{name} must be an array")
    result = tuple(value)
    if not all(isinstance(item, str) for item in result):
        raise A2GateScopeError(f"{name} must contain strings")
    for item in result:
        _identifier(f"{name} item", item)
    if nonempty and not result:
        raise A2GateScopeError(f"{name} must be nonempty")
    if result != tuple(sorted(result)) or len(result) != len(set(result)):
        raise A2GateScopeError(f"{name} must be sorted and unique")
    return result


@dataclass(frozen=True, slots=True)
class A2CertifiedExactOptimum:
    certified_optimum_epochs: int
    optimum_receipt_sha256: str

    def __post_init__(self) -> None:
        _nonnegative_integer(
            "certified_optimum_epochs",
            self.certified_optimum_epochs,
        )
        _sha256("optimum_receipt_sha256", self.optimum_receipt_sha256)


@dataclass(frozen=True, slots=True)
class A2CertifiedLowerBound:
    certified_lower_bound_epochs: int
    lower_bound_receipt_sha256: str

    def __post_init__(self) -> None:
        _nonnegative_integer(
            "certified_lower_bound_epochs",
            self.certified_lower_bound_epochs,
        )
        _sha256("lower_bound_receipt_sha256", self.lower_bound_receipt_sha256)


@dataclass(frozen=True, slots=True)
class A2GateScopeCase:
    case_id: str
    case_manifest_sha256: str
    input_artifact_sha256: str
    required_method_ids: tuple[str, ...]
    applicable_method_ids: tuple[str, ...]
    exact_quality_membership: A2CertifiedExactOptimum | None
    certified_lower_bound: A2CertifiedLowerBound

    def __post_init__(self) -> None:
        _identifier("case_id", self.case_id)
        _sha256("case_manifest_sha256", self.case_manifest_sha256)
        _sha256("input_artifact_sha256", self.input_artifact_sha256)
        for name, values, nonempty in (
            ("required_method_ids", self.required_method_ids, True),
            ("applicable_method_ids", self.applicable_method_ids, True),
        ):
            if (
                not isinstance(values, tuple)
                or (nonempty and not values)
                or values != tuple(sorted(values))
                or len(values) != len(set(values))
            ):
                raise A2GateScopeError(f"{name} must be nonempty, sorted, and unique")
            for method_id in values:
                _identifier(f"{name} item", method_id)
        if not set(self.applicable_method_ids) <= set(self.required_method_ids):
            raise A2GateScopeError(
                "applicable_method_ids must be a subset of required_method_ids"
            )
        if A2_METHOD_ID not in self.required_method_ids:
            raise A2GateScopeError("required_method_ids must contain the A2 method")
        if A2_METHOD_ID not in self.applicable_method_ids:
            raise A2GateScopeError("the A2 method must be prospectively applicable")
        if (
            self.exact_quality_membership is not None
            and not isinstance(
                self.exact_quality_membership,
                A2CertifiedExactOptimum,
            )
        ):
            raise TypeError(
                "exact_quality_membership must be an A2CertifiedExactOptimum or None"
            )
        expected_required = set(SCOPE_REQUIRED_BASE_METHOD_IDS)
        always_applicable = {A2_METHOD_ID, *ABLATION_METHOD_IDS}
        if self.exact_quality_membership is not None:
            expected_required.add(EXACT_EVALUATOR_ID)
            always_applicable.add(EXACT_EVALUATOR_ID)
        if self.required_method_ids != tuple(sorted(expected_required)):
            raise A2GateScopeError(
                "required_method_ids must close every frozen central method "
                "and the exact evaluator exactly on exact-quality cases"
            )
        if not always_applicable <= set(self.applicable_method_ids):
            raise A2GateScopeError(
                "A2, every factorial cell, and an exact-case evaluator must "
                "be prospectively applicable"
            )
        if not isinstance(self.certified_lower_bound, A2CertifiedLowerBound):
            raise TypeError(
                "certified_lower_bound must be an A2CertifiedLowerBound"
            )
        if (
            self.exact_quality_membership is not None
            and self.certified_lower_bound.certified_lower_bound_epochs
            > self.exact_quality_membership.certified_optimum_epochs
        ):
            raise A2GateScopeError(
                "certified lower bound exceeds the certified exact optimum"
            )


@dataclass(frozen=True, slots=True)
class A2GateScopeGroup:
    family_id: str
    group_id: str
    grammar_id: str | None
    cases: tuple[A2GateScopeCase, ...]

    def __post_init__(self) -> None:
        if self.family_id not in FAMILY_IDS:
            raise A2GateScopeError("gate-scope family_id is invalid")
        _identifier("group_id", self.group_id)
        if self.family_id == "adversarial":
            _identifier("grammar_id", self.grammar_id)
        elif self.grammar_id is not None:
            raise A2GateScopeError(
                "chemistry-derived groups cannot name an adversarial grammar"
            )
        if (
            not isinstance(self.cases, tuple)
            or not self.cases
            or not all(isinstance(item, A2GateScopeCase) for item in self.cases)
        ):
            raise A2GateScopeError(
                "gate-scope group cases must be a nonempty tuple of cases"
            )
        case_ids = tuple(item.case_id for item in self.cases)
        if case_ids != tuple(sorted(case_ids)) or len(case_ids) != len(set(case_ids)):
            raise A2GateScopeError("gate-scope cases must be sorted and unique")
        applicability_profiles = {
            tuple(
                method_id
                for method_id in case.applicable_method_ids
                if method_id != EXACT_EVALUATOR_ID
            )
            for case in self.cases
        }
        if len(applicability_profiles) != 1:
            raise A2GateScopeError(
                "method applicability must be identical across every case in "
                "one parent group"
            )


@dataclass(frozen=True, slots=True, init=False)
class A2GateScope:
    """Opaque immutable result of successfully opening authoritative scope."""

    scope_id: str
    cohort_id: str
    method_registry_sha256: str
    split_seed_record_sha256: str
    groups: tuple[A2GateScopeGroup, ...]
    scope_sha256: str
    protocol_sha256: str
    activation_closure_sha256: str
    evidence_eligible: bool

    def __init__(
        self,
        *,
        scope_id: str,
        cohort_id: str,
        method_registry_sha256: str,
        split_seed_record_sha256: str,
        groups: tuple[A2GateScopeGroup, ...],
        scope_sha256: str,
        protocol_sha256: str,
        activation_closure_sha256: str,
        evidence_eligible: bool,
        _token: object,
    ) -> None:
        if _token is not _OPEN_SCOPE_TOKEN:
            raise TypeError("A2GateScope can only be constructed by open_gate_scope")
        object.__setattr__(self, "scope_id", scope_id)
        object.__setattr__(self, "cohort_id", cohort_id)
        object.__setattr__(
            self,
            "method_registry_sha256",
            method_registry_sha256,
        )
        object.__setattr__(
            self,
            "split_seed_record_sha256",
            split_seed_record_sha256,
        )
        object.__setattr__(self, "groups", groups)
        object.__setattr__(self, "scope_sha256", scope_sha256)
        object.__setattr__(self, "protocol_sha256", protocol_sha256)
        object.__setattr__(
            self,
            "activation_closure_sha256",
            activation_closure_sha256,
        )
        if type(evidence_eligible) is not bool:
            raise TypeError("evidence_eligible must be bool")
        object.__setattr__(self, "evidence_eligible", evidence_eligible)

    @property
    def case_identities(self) -> tuple[tuple[str, str, str], ...]:
        return tuple(
            (group.family_id, group.group_id, case.case_id)
            for group in self.groups
            for case in group.cases
        )

    @property
    def exact_quality_identities(self) -> tuple[tuple[str, str, str], ...]:
        return tuple(
            (group.family_id, group.group_id, case.case_id)
            for group in self.groups
            for case in group.cases
            if case.exact_quality_membership is not None
        )

    @property
    def adversarial_grammar_ids(self) -> tuple[str, ...]:
        return tuple(
            sorted(
                {
                    group.grammar_id
                    for group in self.groups
                    if group.family_id == "adversarial"
                    and group.grammar_id is not None
                }
            )
        )


def _exact_quality_record(
    value: A2CertifiedExactOptimum | None,
) -> dict[str, object] | None:
    if value is None:
        return None
    return {
        "certified_optimum_epochs": value.certified_optimum_epochs,
        "optimum_receipt_sha256": value.optimum_receipt_sha256,
    }


def _lower_bound_record(value: A2CertifiedLowerBound) -> dict[str, object]:
    return {
        "certified_lower_bound_epochs": value.certified_lower_bound_epochs,
        "lower_bound_receipt_sha256": value.lower_bound_receipt_sha256,
    }


def gate_scope_record(scope: A2GateScope) -> dict[str, object]:
    """Reconstruct the exact canonical record represented by an opened scope."""

    if not isinstance(scope, A2GateScope):
        raise TypeError("scope must be an A2GateScope")
    return {
        "schema": GATE_SCOPE_SCHEMA,
        "version": GATE_SCOPE_VERSION,
        "protocol_id": PROTOCOL_ID,
        "scope_id": scope.scope_id,
        "cohort_id": scope.cohort_id,
        "method_registry_sha256": scope.method_registry_sha256,
        "split_seed_record_sha256": scope.split_seed_record_sha256,
        "groups": [
            {
                "family_id": group.family_id,
                "group_id": group.group_id,
                "grammar_id": group.grammar_id,
                "cases": [
                    {
                        "case_id": case.case_id,
                        "case_manifest_sha256": case.case_manifest_sha256,
                        "input_artifact_sha256": case.input_artifact_sha256,
                        "required_method_ids": list(case.required_method_ids),
                        "applicable_method_ids": list(case.applicable_method_ids),
                        "exact_quality_membership": _exact_quality_record(
                            case.exact_quality_membership
                        ),
                        "certified_lower_bound": _lower_bound_record(
                            case.certified_lower_bound
                        ),
                    }
                    for case in group.cases
                ],
            }
            for group in scope.groups
        ],
    }


def encode_gate_scope_bytes(scope: A2GateScope) -> bytes:
    return _canonical_bytes(gate_scope_record(scope))


def require_gate_scope_integrity(scope: A2GateScope) -> A2GateScope:
    """Revalidate an in-memory scope; never treat its constructor token as trust."""

    if not isinstance(scope, A2GateScope):
        raise TypeError("scope must be an A2GateScope")
    payload = encode_gate_scope_bytes(scope)
    if hashlib.sha256(payload).hexdigest() != scope.scope_sha256:
        raise A2GateScopeError(
            "in-memory gate scope differs from its activation-opened digest"
        )
    decoded = _decode_scope(payload)
    represented = (
        scope.scope_id,
        scope.cohort_id,
        scope.method_registry_sha256,
        scope.split_seed_record_sha256,
        scope.groups,
    )
    reopened = (
        decoded.scope_id,
        decoded.cohort_id,
        decoded.method_registry_sha256,
        decoded.split_seed_record_sha256,
        decoded.groups,
    )
    if represented != reopened:
        raise A2GateScopeError(
            "in-memory gate scope does not round-trip through strict decoding"
        )
    _sha256("protocol_sha256", scope.protocol_sha256)
    _sha256("activation_closure_sha256", scope.activation_closure_sha256)
    if type(scope.evidence_eligible) is not bool:
        raise A2GateScopeError("gate-scope evidence eligibility is invalid")
    return scope


@dataclass(frozen=True, slots=True)
class _DecodedScope:
    scope_id: str
    cohort_id: str
    method_registry_sha256: str
    split_seed_record_sha256: str
    groups: tuple[A2GateScopeGroup, ...]


def _decode_exact_quality(value: object) -> A2CertifiedExactOptimum | None:
    if value is None:
        return None
    if not isinstance(value, dict):
        raise A2GateScopeError(
            "exact_quality_membership must be an object or null"
        )
    _require_fields(
        value,
        _EXACT_QUALITY_FIELDS,
        context="exact-quality membership",
    )
    return A2CertifiedExactOptimum(
        certified_optimum_epochs=value["certified_optimum_epochs"],
        optimum_receipt_sha256=value["optimum_receipt_sha256"],
    )


def _decode_lower_bound(value: object) -> A2CertifiedLowerBound:
    if not isinstance(value, dict):
        raise A2GateScopeError("certified_lower_bound must be an object")
    _require_fields(
        value,
        _LOWER_BOUND_FIELDS,
        context="certified lower bound",
    )
    return A2CertifiedLowerBound(
        certified_lower_bound_epochs=value["certified_lower_bound_epochs"],
        lower_bound_receipt_sha256=value["lower_bound_receipt_sha256"],
    )


def _decode_case(value: object) -> A2GateScopeCase:
    if not isinstance(value, dict):
        raise A2GateScopeError("gate-scope case must be an object")
    _require_fields(value, _CASE_FIELDS, context="gate-scope case")
    return A2GateScopeCase(
        case_id=value["case_id"],
        case_manifest_sha256=value["case_manifest_sha256"],
        input_artifact_sha256=value["input_artifact_sha256"],
        required_method_ids=_string_tuple(
            "required_method_ids",
            value["required_method_ids"],
            nonempty=True,
        ),
        applicable_method_ids=_string_tuple(
            "applicable_method_ids",
            value["applicable_method_ids"],
            nonempty=True,
        ),
        exact_quality_membership=_decode_exact_quality(
            value["exact_quality_membership"]
        ),
        certified_lower_bound=_decode_lower_bound(
            value["certified_lower_bound"]
        ),
    )


def _decode_group(value: object) -> A2GateScopeGroup:
    if not isinstance(value, dict):
        raise A2GateScopeError("gate-scope group must be an object")
    _require_fields(value, _GROUP_FIELDS, context="gate-scope group")
    cases_value = value["cases"]
    if not isinstance(cases_value, list):
        raise A2GateScopeError("gate-scope group cases must be an array")
    return A2GateScopeGroup(
        family_id=value["family_id"],
        group_id=value["group_id"],
        grammar_id=value["grammar_id"],
        cases=tuple(_decode_case(item) for item in cases_value),
    )


def _family_rank(family_id: str) -> int:
    try:
        return FAMILY_IDS.index(family_id)
    except ValueError as error:
        raise A2GateScopeError(f"unknown family {family_id!r}") from error


def _decode_scope(payload: bytes) -> _DecodedScope:
    record = _parse_object(payload, context="A2 gate scope")
    _require_fields(record, _TOP_LEVEL_FIELDS, context="A2 gate scope")
    if record["schema"] != GATE_SCOPE_SCHEMA:
        raise A2GateScopeError("payload is not the A2 gate-scope schema")
    if (
        not _is_int(record["version"])
        or record["version"] != GATE_SCOPE_VERSION
    ):
        raise A2GateScopeError("A2 gate-scope version is unsupported")
    if record["protocol_id"] != PROTOCOL_ID:
        raise A2GateScopeError("A2 gate scope names another protocol")
    _identifier("scope_id", record["scope_id"])
    if record["cohort_id"] not in CONFIRMATORY_COHORT_IDS:
        raise A2GateScopeError("A2 gate scope must name a confirmatory cohort")
    _sha256("method_registry_sha256", record["method_registry_sha256"])
    _sha256(
        "split_seed_record_sha256",
        record["split_seed_record_sha256"],
    )
    groups_value = record["groups"]
    if not isinstance(groups_value, list):
        raise A2GateScopeError("gate-scope groups must be an array")
    groups = tuple(_decode_group(item) for item in groups_value)
    if not groups:
        raise A2GateScopeError("gate-scope groups must be nonempty")
    canonical_groups = tuple(
        sorted(
            groups,
            key=lambda item: (_family_rank(item.family_id), item.group_id),
        )
    )
    if groups != canonical_groups:
        raise A2GateScopeError("gate-scope groups are not in canonical order")
    group_ids = tuple(item.group_id for item in groups)
    if len(group_ids) != len(set(group_ids)):
        raise A2GateScopeError("gate-scope group IDs must be globally unique")
    if set(item.family_id for item in groups) != set(FAMILY_IDS):
        raise A2GateScopeError("gate scope must contain both central families")

    case_manifest_digests = tuple(
        case.case_manifest_sha256 for group in groups for case in group.cases
    )
    if len(case_manifest_digests) != len(set(case_manifest_digests)):
        raise A2GateScopeError(
            "case manifest digests must be globally unique within a gate scope"
        )
    input_artifact_digests = tuple(
        case.input_artifact_sha256 for group in groups for case in group.cases
    )
    if len(input_artifact_digests) != len(set(input_artifact_digests)):
        raise A2GateScopeError(
            "input artifact digests must be globally unique within a gate scope"
        )

    exact_counts = {
        family_id: sum(
            case.exact_quality_membership is not None
            for group in groups
            if group.family_id == family_id
            for case in group.cases
        )
        for family_id in FAMILY_IDS
    }
    if any(
        count != EXACT_QUALITY_CASES_PER_FAMILY
        for count in exact_counts.values()
    ):
        raise A2GateScopeError(
            "gate scope must identify exactly 50 exact-quality cases per family"
        )
    grammar_ids = {
        group.grammar_id
        for group in groups
        if group.family_id == "adversarial"
    }
    if None in grammar_ids or len(grammar_ids) < 2:
        raise A2GateScopeError(
            "gate scope must contain at least two adversarial grammars"
        )
    if _canonical_bytes(record) != payload:
        raise A2GateScopeError("A2 gate scope is not canonical JSON")
    return _DecodedScope(
        scope_id=record["scope_id"],
        cohort_id=record["cohort_id"],
        method_registry_sha256=record["method_registry_sha256"],
        split_seed_record_sha256=record["split_seed_record_sha256"],
        groups=groups,
    )


def _protocol_section(
    record: dict[str, Any],
    section_name: str,
) -> dict[str, Any]:
    value = record.get(section_name)
    if not isinstance(value, dict):
        raise A2GateScopeError(
            f"A2 protocol section {section_name!r} is not an object"
        )
    return value


def _protocol_field(
    record: dict[str, Any],
    section_name: str,
    field_name: str,
) -> object:
    section = _protocol_section(record, section_name)
    if field_name not in section:
        raise A2GateScopeError(
            f"A2 protocol lacks field {section_name}.{field_name}"
        )
    return section[field_name]


def _validate_protocol_bindings(
    *,
    protocol_payload: bytes,
    actual_bindings: Mapping[str, str],
    cohort_id: str,
    groups: tuple[A2GateScopeGroup, ...],
) -> None:
    protocol = _parse_object(protocol_payload, context="A2 protocol")
    for binding_name, section_name, field_name in _PROTOCOL_BINDING_PATHS:
        embedded = _protocol_field(protocol, section_name, field_name)
        if embedded != actual_bindings[binding_name]:
            raise A2GateScopeError(
                f"active protocol field {section_name}.{field_name} "
                f"differs from activation binding {binding_name!r}"
            )

    count_field = (
        "held_out_group_counts"
        if cohort_id == "held-out"
        else "validation_group_counts"
    )
    expected_counts = _protocol_field(
        protocol,
        "cohort_contract",
        count_field,
    )
    if (
        not isinstance(expected_counts, dict)
        or set(expected_counts) != set(FAMILY_IDS)
    ):
        raise A2GateScopeError(
            f"active protocol {count_field} does not name both central families"
        )
    observed_counts = {
        family_id: sum(group.family_id == family_id for group in groups)
        for family_id in FAMILY_IDS
    }
    for family_id in FAMILY_IDS:
        expected = expected_counts[family_id]
        if not _is_int(expected) or expected < 0:
            raise A2GateScopeError(
                f"active protocol {count_field}.{family_id} is invalid"
            )
        if observed_counts[family_id] != expected:
            raise A2GateScopeError(
                f"gate-scope {family_id} group count differs from "
                f"active protocol {count_field}"
            )


def open_synthetic_gate_scope_fixture(
    *,
    validation: SyntheticActivationValidation,
    protocol_payload: bytes,
    scope_payload: bytes,
) -> A2GateScope:
    """Open an explicitly synthetic, permanently evidence-ineligible scope.

    This supports adversarial unit tests after production confirmatory
    authorization became fail-closed.  It hashes and rechecks the exact bytes
    represented by ``validation``; it is not an activation or evidence API.
    """

    if not isinstance(validation, SyntheticActivationValidation):
        raise TypeError("validation must be a SyntheticActivationValidation")
    if validation.confirmatory_eligible or validation.evidence_eligible:
        raise A2GateScopeError("synthetic validation cannot authorize evidence")
    if not isinstance(protocol_payload, bytes):
        raise TypeError("A2 protocol payload must be bytes")
    if hashlib.sha256(protocol_payload).hexdigest() != validation.protocol_sha256:
        raise A2GateScopeError(
            "synthetic protocol bytes differ from their structural validation"
        )
    if not isinstance(scope_payload, bytes):
        raise TypeError("A2 gate scope payload must be bytes")
    actual_bindings = {
        item.name: item.sha256 for item in validation.resolved_bindings
    }
    observed_digest = hashlib.sha256(scope_payload).hexdigest()
    if observed_digest != actual_bindings["cohort-manifest"]:
        raise A2GateScopeError(
            "synthetic gate-scope payload differs from the validated cohort "
            "manifest bytes"
        )
    decoded = _decode_scope(scope_payload)
    if decoded.cohort_id != validation.cohort:
        raise A2GateScopeError(
            "synthetic gate-scope cohort differs from structural validation"
        )
    if decoded.method_registry_sha256 != actual_bindings[
        "method-adapter-registry"
    ]:
        raise A2GateScopeError(
            "synthetic gate-scope method registry differs from validated bytes"
        )
    if decoded.split_seed_record_sha256 != actual_bindings["split-seed-record"]:
        raise A2GateScopeError(
            "synthetic gate-scope split seed differs from validated bytes"
        )
    _validate_protocol_bindings(
        protocol_payload=protocol_payload,
        actual_bindings=actual_bindings,
        cohort_id=validation.cohort,
        groups=decoded.groups,
    )
    return A2GateScope(
        scope_id=decoded.scope_id,
        cohort_id=decoded.cohort_id,
        method_registry_sha256=decoded.method_registry_sha256,
        split_seed_record_sha256=decoded.split_seed_record_sha256,
        groups=decoded.groups,
        scope_sha256=observed_digest,
        protocol_sha256=validation.protocol_sha256,
        activation_closure_sha256=validation.activation_closure_sha256,
        evidence_eligible=False,
        _token=_OPEN_SCOPE_TOKEN,
    )


def open_gate_scope(
    *,
    cohort: str,
    protocol_payload: bytes,
    closure: ActivationClosure | None,
    actual_bindings: Mapping[str, str] | None,
    scope_payload: bytes,
) -> A2GateScope:
    """Open one exact activation-bound cohort scope.

    The independently activated ``cohort-manifest`` digest is the authority.
    A digest calculated by the caller over an unregistered subset is never an
    expected value accepted by this API.
    """

    if not isinstance(scope_payload, bytes):
        raise TypeError("A2 gate scope payload must be bytes")
    authorization: A2Authorization = authorize_a2_phase(
        cohort=cohort,
        protocol_payload=protocol_payload,
        closure=closure,
        actual_bindings=actual_bindings,
    )
    if not authorization.confirmatory_eligible:
        raise A2GateScopeError(
            "an authoritative gate scope requires confirmatory authorization"
        )
    if actual_bindings is None:
        raise A2GateScopeError("resolved activation bindings are required")
    authoritative_digest = actual_bindings["cohort-manifest"]
    observed_digest = hashlib.sha256(scope_payload).hexdigest()
    if observed_digest != authoritative_digest:
        raise A2GateScopeError(
            "gate-scope payload differs from the activated cohort manifest"
        )

    decoded = _decode_scope(scope_payload)
    if decoded.cohort_id != cohort:
        raise A2GateScopeError(
            "gate-scope cohort differs from the authorized phase"
        )
    if decoded.method_registry_sha256 != actual_bindings[
        "method-adapter-registry"
    ]:
        raise A2GateScopeError(
            "gate-scope method registry differs from the activation binding"
        )
    if decoded.split_seed_record_sha256 != actual_bindings["split-seed-record"]:
        raise A2GateScopeError(
            "gate-scope split seed differs from the activation binding"
        )
    _validate_protocol_bindings(
        protocol_payload=protocol_payload,
        actual_bindings=actual_bindings,
        cohort_id=cohort,
        groups=decoded.groups,
    )
    activation_digest = authorization.activation_closure_sha256
    if activation_digest is None:
        raise AssertionError("confirmatory authorization lacks a closure digest")
    return A2GateScope(
        scope_id=decoded.scope_id,
        cohort_id=decoded.cohort_id,
        method_registry_sha256=decoded.method_registry_sha256,
        split_seed_record_sha256=decoded.split_seed_record_sha256,
        groups=decoded.groups,
        scope_sha256=observed_digest,
        protocol_sha256=authorization.protocol_sha256,
        activation_closure_sha256=activation_digest,
        evidence_eligible=True,
        _token=_OPEN_SCOPE_TOKEN,
    )
