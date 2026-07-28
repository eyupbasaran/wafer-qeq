"""Content-addressed method and applicability contracts for prospective A2.

The registry types make method identity, adapter code, configuration,
applicability predicates, and semantic checks explicit.  They do not provide
the eleven real control implementations and do not activate A2.
"""

from __future__ import annotations

from dataclasses import dataclass
import hashlib
import json

from .a2_analysis import A2_METHOD_ID, FAMILY_IDS


METHOD_REGISTRY_SCHEMA = "waferqeq.a2-method-registry"
METHOD_REGISTRY_VERSION = 1
APPLICABILITY_SCHEMA = "waferqeq.a2-applicability-receipt"
APPLICABILITY_VERSION = 1
PROTOCOL_ID = "waferqeq-a2-cmps-evaluation-v1"
EXACT_EVALUATOR_ID = "exact-cmps-evaluator"
REQUIRED_CONTROL_IDS = (
    "a12-fixed-tree",
    "xy-tree-then-schedule",
    "yx-tree-then-schedule",
    "shortest-path-union",
    "sfc-communication-model",
    "unbatched-congestion-dilation",
    "sun-faithful-sequential",
    "sun-strengthened-concurrent-link",
    "zhuang-broadcast-balance-order",
    "kapre-placement-fanout-synchronization",
    "strongest-expressible-collective-synthesis",
)
FACTORIAL_BINDINGS = (
    ("none", "a2-ablation-none", False, False, False),
    ("T", "a2-ablation-t", True, False, False),
    ("P", "a2-ablation-p", False, True, False),
    ("S", "a2-ablation-s", False, False, True),
    ("TP", "a2-ablation-tp", True, True, False),
    ("TS", "a2-ablation-ts", True, False, True),
    ("PS", "a2-ablation-ps", False, True, True),
    ("TPS", A2_METHOD_ID, True, True, True),
)
ABLATION_METHOD_IDS = tuple(
    method_id
    for _, method_id, _, _, _ in FACTORIAL_BINDINGS
    if method_id != A2_METHOD_ID
)
REQUIRED_METHOD_IDS = frozenset(
    (
        A2_METHOD_ID,
        EXACT_EVALUATOR_ID,
        *REQUIRED_CONTROL_IDS,
        *ABLATION_METHOD_IDS,
    )
)
SEMANTIC_PRESERVATION_CHECKS = tuple(
    sorted(
        (
            "canonical-schedule-verification",
            "causal-precedence",
            "heterogeneous-payloads",
            "resource-profile",
            "source-terminal-sets",
            "topology-placement",
        )
    )
)
UNSUPPORTED_POLICY = "emit-externally-attested-unsupported-receipt-without-transform"
METHOD_ROLES = {"ablation", "control", "evaluator", "proposed"}
ATTESTATION_KINDS = {
    "external-detached-signature",
    "synthetic-test-fixture",
}


class A2MethodError(ValueError):
    """Raised when a method or adapter identity is incomplete."""


def _ascii(name: str, value: object) -> None:
    if not isinstance(value, str) or not value:
        raise A2MethodError(f"{name} must be a nonempty string")
    try:
        value.encode("ascii")
    except UnicodeEncodeError as error:
        raise A2MethodError(f"{name} must be ASCII") from error


def _sha256(name: str, value: object, *, optional: bool = False) -> None:
    if optional and value is None:
        return
    if (
        not isinstance(value, str)
        or len(value) != 64
        or any(character not in "0123456789abcdef" for character in value)
        or value == "0" * 64
    ):
        raise A2MethodError(f"{name} must be a nonzero lowercase SHA-256 digest")


def _canonical_text_tuple(
    name: str,
    values: object,
    *,
    allow_empty: bool = False,
) -> None:
    if not isinstance(values, tuple):
        raise TypeError(f"{name} must be a tuple")
    if not allow_empty and not values:
        raise A2MethodError(f"{name} must be nonempty")
    if values != tuple(sorted(values)) or len(values) != len(set(values)):
        raise A2MethodError(f"{name} must be canonical and unique")
    for value in values:
        _ascii(name, value)


def _canonical_bytes(record: object) -> bytes:
    return json.dumps(
        record,
        sort_keys=True,
        separators=(",", ":"),
        ensure_ascii=True,
        allow_nan=False,
    ).encode("ascii")


@dataclass(frozen=True, slots=True, order=True)
class SourceBinding:
    path: str
    sha256: str
    role: str

    def __post_init__(self) -> None:
        _ascii("source path", self.path)
        if self.path.startswith(("/", "\\")) or ".." in self.path.split("/"):
            raise A2MethodError("source path must be safe and repository-relative")
        _sha256(f"source {self.path}", self.sha256)
        _ascii("source role", self.role)


@dataclass(frozen=True, slots=True)
class MethodSpec:
    method_id: str
    role: str
    adapter_id: str
    implementation_entrypoint: str
    implementation_sha256: str
    configuration_sha256: str
    applicability_entrypoint: str
    applicability_predicate_sha256: str
    common_input_schema: str
    native_input_schema: str
    native_output_schema: str
    canonical_output_schema: str
    variant_ids: tuple[str, ...]
    applicability_constraint_ids: tuple[str, ...]
    semantic_preservation_checks: tuple[str, ...]
    source_bindings: tuple[SourceBinding, ...]
    unsupported_constraints_policy: str = UNSUPPORTED_POLICY
    deterministic: bool = True

    def __post_init__(self) -> None:
        for name in (
            "method_id",
            "adapter_id",
            "implementation_entrypoint",
            "applicability_entrypoint",
            "common_input_schema",
            "native_input_schema",
            "native_output_schema",
            "canonical_output_schema",
        ):
            _ascii(name, getattr(self, name))
        if self.role not in METHOD_ROLES:
            raise A2MethodError("method role is invalid")
        _sha256("implementation_sha256", self.implementation_sha256)
        _sha256("configuration_sha256", self.configuration_sha256)
        _sha256(
            "applicability_predicate_sha256",
            self.applicability_predicate_sha256,
        )
        _canonical_text_tuple(
            "variant_ids",
            self.variant_ids,
            allow_empty=self.role != "control",
        )
        _canonical_text_tuple(
            "applicability_constraint_ids",
            self.applicability_constraint_ids,
        )
        _canonical_text_tuple(
            "semantic_preservation_checks",
            self.semantic_preservation_checks,
        )
        if self.semantic_preservation_checks != SEMANTIC_PRESERVATION_CHECKS:
            raise A2MethodError("method omits a required semantic-preservation check")
        if (
            not isinstance(self.source_bindings, tuple)
            or not self.source_bindings
            or self.source_bindings != tuple(sorted(self.source_bindings))
            or len(self.source_bindings) != len(set(self.source_bindings))
        ):
            raise A2MethodError(
                "source_bindings must be canonical, unique, and nonempty"
            )
        if self.unsupported_constraints_policy != UNSUPPORTED_POLICY:
            raise A2MethodError("unsupported constraints policy is not frozen")
        if self.deterministic is not True:
            raise A2MethodError("A2 method adapters must be deterministic")


@dataclass(frozen=True, slots=True)
class FactorialCell:
    cell_id: str
    method_id: str
    tree: bool
    packing: bool
    scheduling: bool

    def __post_init__(self) -> None:
        _ascii("cell_id", self.cell_id)
        _ascii("method_id", self.method_id)
        for name in ("tree", "packing", "scheduling"):
            if not isinstance(getattr(self, name), bool):
                raise TypeError(f"{name} must be bool")


@dataclass(frozen=True, slots=True)
class MethodRegistry:
    registry_id: str
    methods: tuple[MethodSpec, ...]
    factorial_cells: tuple[FactorialCell, ...]
    required_control_ids: tuple[str, ...] = REQUIRED_CONTROL_IDS
    a2_method_id: str = A2_METHOD_ID
    exact_evaluator_id: str = EXACT_EVALUATOR_ID
    protocol_id: str = PROTOCOL_ID
    version: int = METHOD_REGISTRY_VERSION
    schema: str = METHOD_REGISTRY_SCHEMA

    def __post_init__(self) -> None:
        if (
            self.schema != METHOD_REGISTRY_SCHEMA
            or self.version != METHOD_REGISTRY_VERSION
        ):
            raise A2MethodError("unsupported method registry schema or version")
        if self.protocol_id != PROTOCOL_ID:
            raise A2MethodError("registry names another protocol")
        _ascii("registry_id", self.registry_id)
        if self.a2_method_id != A2_METHOD_ID:
            raise A2MethodError("registry A2 method ID differs")
        if self.exact_evaluator_id != EXACT_EVALUATOR_ID:
            raise A2MethodError("registry exact evaluator ID differs")
        if self.required_control_ids != REQUIRED_CONTROL_IDS:
            raise A2MethodError("required control registry differs")
        if not isinstance(self.methods, tuple) or self.methods != tuple(
            sorted(self.methods, key=lambda item: item.method_id)
        ):
            raise A2MethodError("methods must be in canonical method-ID order")
        method_ids = tuple(item.method_id for item in self.methods)
        if len(method_ids) != len(set(method_ids)):
            raise A2MethodError("method IDs must be unique")
        if set(method_ids) != REQUIRED_METHOD_IDS:
            raise A2MethodError("registry does not close every required method")
        roles = {item.method_id: item.role for item in self.methods}
        if roles[A2_METHOD_ID] != "proposed":
            raise A2MethodError("A2 method must have proposed role")
        if roles[EXACT_EVALUATOR_ID] != "evaluator":
            raise A2MethodError("exact evaluator has the wrong role")
        if any(roles[item] != "control" for item in REQUIRED_CONTROL_IDS):
            raise A2MethodError("required control has the wrong role")
        if any(roles[item] != "ablation" for item in ABLATION_METHOD_IDS):
            raise A2MethodError("factorial ablation has the wrong role")
        expected_cells = tuple(
            FactorialCell(*binding) for binding in FACTORIAL_BINDINGS
        )
        if self.factorial_cells != expected_cells:
            raise A2MethodError("factorial cell registry differs")


@dataclass(frozen=True, slots=True)
class ApplicabilityReceipt:
    registry_sha256: str
    method_id: str
    family_id: str
    group_id: str
    common_input_sha256: str
    applicable: bool
    checked_constraint_ids: tuple[str, ...]
    predicate_trace_sha256: str
    unsupported_reason_ids: tuple[str, ...]
    attestation_kind: str
    attestation_sha256: str | None
    evidence_eligible: bool
    protocol_id: str = PROTOCOL_ID
    version: int = APPLICABILITY_VERSION
    schema: str = APPLICABILITY_SCHEMA

    def __post_init__(self) -> None:
        if self.schema != APPLICABILITY_SCHEMA or self.version != APPLICABILITY_VERSION:
            raise A2MethodError("unsupported applicability receipt schema or version")
        if self.protocol_id != PROTOCOL_ID:
            raise A2MethodError("receipt names another protocol")
        _sha256("registry_sha256", self.registry_sha256)
        _ascii("method_id", self.method_id)
        if self.family_id not in FAMILY_IDS:
            raise A2MethodError("applicability family is invalid")
        _ascii("group_id", self.group_id)
        _sha256("common_input_sha256", self.common_input_sha256)
        if not isinstance(self.applicable, bool):
            raise TypeError("applicable must be bool")
        _canonical_text_tuple(
            "checked_constraint_ids",
            self.checked_constraint_ids,
        )
        _sha256("predicate_trace_sha256", self.predicate_trace_sha256)
        _canonical_text_tuple(
            "unsupported_reason_ids",
            self.unsupported_reason_ids,
            allow_empty=self.applicable,
        )
        if self.applicable and self.unsupported_reason_ids:
            raise A2MethodError("applicable receipt cannot contain unsupported reasons")
        if self.attestation_kind not in ATTESTATION_KINDS:
            raise A2MethodError("attestation kind is invalid")
        if self.attestation_kind == "external-detached-signature":
            _sha256("attestation_sha256", self.attestation_sha256)
            if self.evidence_eligible is not True:
                raise A2MethodError("external attestation must be evidence eligible")
        else:
            if self.attestation_sha256 is not None:
                raise A2MethodError("synthetic receipt cannot name an attestation")
            if self.evidence_eligible is not False:
                raise A2MethodError("synthetic receipt cannot be evidence eligible")


def source_binding_record(binding: SourceBinding) -> dict[str, str]:
    return {
        "path": binding.path,
        "sha256": binding.sha256,
        "role": binding.role,
    }


def method_spec_record(spec: MethodSpec) -> dict[str, object]:
    return {
        "method_id": spec.method_id,
        "role": spec.role,
        "adapter_id": spec.adapter_id,
        "implementation_entrypoint": spec.implementation_entrypoint,
        "implementation_sha256": spec.implementation_sha256,
        "configuration_sha256": spec.configuration_sha256,
        "applicability_entrypoint": spec.applicability_entrypoint,
        "applicability_predicate_sha256": (spec.applicability_predicate_sha256),
        "common_input_schema": spec.common_input_schema,
        "native_input_schema": spec.native_input_schema,
        "native_output_schema": spec.native_output_schema,
        "canonical_output_schema": spec.canonical_output_schema,
        "variant_ids": list(spec.variant_ids),
        "applicability_constraint_ids": list(spec.applicability_constraint_ids),
        "semantic_preservation_checks": list(spec.semantic_preservation_checks),
        "source_bindings": [
            source_binding_record(item) for item in spec.source_bindings
        ],
        "unsupported_constraints_policy": (spec.unsupported_constraints_policy),
        "deterministic": spec.deterministic,
    }


def method_registry_record(registry: MethodRegistry) -> dict[str, object]:
    return {
        "schema": registry.schema,
        "version": registry.version,
        "protocol_id": registry.protocol_id,
        "registry_id": registry.registry_id,
        "a2_method_id": registry.a2_method_id,
        "exact_evaluator_id": registry.exact_evaluator_id,
        "required_control_ids": list(registry.required_control_ids),
        "factorial_cells": [
            {
                "cell_id": item.cell_id,
                "method_id": item.method_id,
                "tree": item.tree,
                "packing": item.packing,
                "scheduling": item.scheduling,
            }
            for item in registry.factorial_cells
        ],
        "methods": [method_spec_record(item) for item in registry.methods],
    }


def encode_method_registry_bytes(registry: MethodRegistry) -> bytes:
    return _canonical_bytes(method_registry_record(registry))


def method_registry_sha256(registry: MethodRegistry) -> str:
    return hashlib.sha256(encode_method_registry_bytes(registry)).hexdigest()


def applicability_receipt_record(
    receipt: ApplicabilityReceipt,
) -> dict[str, object]:
    return {
        "schema": receipt.schema,
        "version": receipt.version,
        "protocol_id": receipt.protocol_id,
        "registry_sha256": receipt.registry_sha256,
        "method_id": receipt.method_id,
        "family_id": receipt.family_id,
        "group_id": receipt.group_id,
        "common_input_sha256": receipt.common_input_sha256,
        "applicable": receipt.applicable,
        "checked_constraint_ids": list(receipt.checked_constraint_ids),
        "predicate_trace_sha256": receipt.predicate_trace_sha256,
        "unsupported_reason_ids": list(receipt.unsupported_reason_ids),
        "attestation_kind": receipt.attestation_kind,
        "attestation_sha256": receipt.attestation_sha256,
        "evidence_eligible": receipt.evidence_eligible,
    }


def encode_applicability_receipt_bytes(
    receipt: ApplicabilityReceipt,
) -> bytes:
    return _canonical_bytes(applicability_receipt_record(receipt))


def applicability_receipt_sha256(receipt: ApplicabilityReceipt) -> str:
    return hashlib.sha256(encode_applicability_receipt_bytes(receipt)).hexdigest()


def verify_applicability_receipt(
    receipt: ApplicabilityReceipt,
    *,
    registry: MethodRegistry,
    expected_family_id: str,
    expected_group_id: str,
    expected_common_input_sha256: str,
    require_evidence_eligible: bool,
) -> str:
    if receipt.registry_sha256 != method_registry_sha256(registry):
        raise A2MethodError("receipt is bound to another method registry")
    methods = {item.method_id: item for item in registry.methods}
    try:
        spec = methods[receipt.method_id]
    except KeyError as error:
        raise A2MethodError("receipt names an unregistered method") from error
    if receipt.family_id != expected_family_id or receipt.group_id != expected_group_id:
        raise A2MethodError("receipt is bound to another whole group")
    _sha256("expected_common_input_sha256", expected_common_input_sha256)
    if receipt.common_input_sha256 != expected_common_input_sha256:
        raise A2MethodError("receipt is bound to another common input")
    if receipt.checked_constraint_ids != spec.applicability_constraint_ids:
        raise A2MethodError(
            "receipt did not execute the exact frozen applicability predicate"
        )
    if require_evidence_eligible and not receipt.evidence_eligible:
        raise A2MethodError("synthetic applicability receipt is not central evidence")
    return applicability_receipt_sha256(receipt)
