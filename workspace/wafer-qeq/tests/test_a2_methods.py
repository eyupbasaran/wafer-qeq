from __future__ import annotations

from dataclasses import replace
import hashlib
import json
from pathlib import Path

import pytest

from waferqeq_compiler.a2_analysis import A2_METHOD_ID
from waferqeq_compiler.a2_methods import (
    ABLATION_METHOD_IDS,
    EXACT_EVALUATOR_ID,
    FACTORIAL_BINDINGS,
    REQUIRED_CONTROL_IDS,
    REQUIRED_METHOD_IDS,
    SEMANTIC_PRESERVATION_CHECKS,
    A2MethodError,
    ApplicabilityReceipt,
    FactorialCell,
    MethodRegistry,
    MethodSpec,
    SourceBinding,
    applicability_receipt_sha256,
    encode_applicability_receipt_bytes,
    encode_method_registry_bytes,
    method_registry_sha256,
    verify_applicability_receipt,
)


ROOT = Path(__file__).resolve().parents[1]
PROTOCOL_PATH = ROOT / "docs/paper/a2-cmps-evaluation-protocol-v1-freeze-candidate.json"


def _digest(label: str) -> str:
    return hashlib.sha256(label.encode("ascii")).hexdigest()


def _role(method_id: str) -> str:
    if method_id == A2_METHOD_ID:
        return "proposed"
    if method_id == EXACT_EVALUATOR_ID:
        return "evaluator"
    if method_id in REQUIRED_CONTROL_IDS:
        return "control"
    assert method_id in ABLATION_METHOD_IDS
    return "ablation"


def _spec(method_id: str) -> MethodSpec:
    role = _role(method_id)
    return MethodSpec(
        method_id=method_id,
        role=role,
        adapter_id=f"adapter-{method_id}",
        implementation_entrypoint=f"synthetic.{method_id}:run",
        implementation_sha256=_digest(f"implementation-{method_id}"),
        configuration_sha256=_digest(f"configuration-{method_id}"),
        applicability_entrypoint=f"synthetic.{method_id}:applicable",
        applicability_predicate_sha256=_digest(f"predicate-{method_id}"),
        common_input_schema="waferqeq.cmps-common-input",
        native_input_schema=f"synthetic.{method_id}.input",
        native_output_schema=f"synthetic.{method_id}.output",
        canonical_output_schema="waferqeq.wse-schedule-ir-v1",
        variant_ids=(f"{method_id}-variant",) if role == "control" else (),
        applicability_constraint_ids=(
            "causal-precedence",
            "heterogeneous-payloads",
            "source-specific-terminals",
        ),
        semantic_preservation_checks=SEMANTIC_PRESERVATION_CHECKS,
        source_bindings=(
            SourceBinding(
                path=f"synthetic/{method_id}.py",
                sha256=_digest(f"source-{method_id}"),
                role="adapter-source",
            ),
        ),
    )


def _registry() -> MethodRegistry:
    return MethodRegistry(
        registry_id="synthetic-full-registry",
        methods=tuple(
            sorted(
                (_spec(item) for item in REQUIRED_METHOD_IDS),
                key=lambda item: item.method_id,
            )
        ),
        factorial_cells=tuple(
            FactorialCell(*binding) for binding in FACTORIAL_BINDINGS
        ),
    )


def _receipt(
    registry: MethodRegistry,
    *,
    method_id: str = "a12-fixed-tree",
    applicable: bool = True,
    evidence_eligible: bool = False,
) -> ApplicabilityReceipt:
    spec = next(item for item in registry.methods if item.method_id == method_id)
    if evidence_eligible:
        kind = "external-detached-signature"
        attestation = _digest("attestation")
    else:
        kind = "synthetic-test-fixture"
        attestation = None
    return ApplicabilityReceipt(
        registry_sha256=method_registry_sha256(registry),
        method_id=method_id,
        family_id="chemistry-derived",
        group_id="group-0",
        common_input_sha256=_digest("common-input"),
        applicable=applicable,
        checked_constraint_ids=spec.applicability_constraint_ids,
        predicate_trace_sha256=_digest("predicate-trace"),
        unsupported_reason_ids=() if applicable else ("unsupported-precedence",),
        attestation_kind=kind,
        attestation_sha256=attestation,
        evidence_eligible=evidence_eligible,
    )


def test_registry_closes_exact_protocol_controls_and_factorial() -> None:
    registry = _registry()
    protocol = json.loads(PROTOCOL_PATH.read_text(encoding="utf-8"))
    assert tuple(protocol["method_registry"]["required_control_ids"]) == (
        REQUIRED_CONTROL_IDS
    )
    assert {item.method_id for item in registry.methods} == REQUIRED_METHOD_IDS
    assert (
        tuple(
            (
                item.cell_id,
                item.method_id,
                item.tree,
                item.packing,
                item.scheduling,
            )
            for item in registry.factorial_cells
        )
        == FACTORIAL_BINDINGS
    )


def test_registry_is_canonical_and_content_addressed() -> None:
    first = _registry()
    second = _registry()
    assert first == second
    assert encode_method_registry_bytes(first) == encode_method_registry_bytes(second)
    assert (
        method_registry_sha256(first)
        == hashlib.sha256(encode_method_registry_bytes(first)).hexdigest()
    )


def test_registry_rejects_missing_method_wrong_role_or_semantic_check() -> None:
    registry = _registry()
    with pytest.raises(A2MethodError, match="every required method"):
        replace(registry, methods=registry.methods[:-1])
    proposed = next(item for item in registry.methods if item.method_id == A2_METHOD_ID)
    changed = replace(proposed, role="control", variant_ids=("fake",))
    methods = tuple(
        sorted(
            (changed if item == proposed else item for item in registry.methods),
            key=lambda item: item.method_id,
        )
    )
    with pytest.raises(A2MethodError, match="proposed role"):
        replace(registry, methods=methods)
    with pytest.raises(A2MethodError, match="semantic-preservation"):
        replace(
            proposed,
            semantic_preservation_checks=SEMANTIC_PRESERVATION_CHECKS[:-1],
        )


def test_applicability_receipt_is_bound_to_registry_predicate_and_input() -> None:
    registry = _registry()
    receipt = _receipt(registry)
    digest = verify_applicability_receipt(
        receipt,
        registry=registry,
        expected_family_id="chemistry-derived",
        expected_group_id="group-0",
        expected_common_input_sha256=_digest("common-input"),
        require_evidence_eligible=False,
    )
    assert digest == applicability_receipt_sha256(receipt)
    assert encode_applicability_receipt_bytes(receipt).startswith(b"{")
    with pytest.raises(A2MethodError, match="another common input"):
        verify_applicability_receipt(
            receipt,
            registry=registry,
            expected_family_id="chemistry-derived",
            expected_group_id="group-0",
            expected_common_input_sha256=_digest("other-input"),
            require_evidence_eligible=False,
        )


def test_applicability_receipt_rejects_predicate_or_registry_transplant() -> None:
    registry = _registry()
    receipt = _receipt(registry)
    with pytest.raises(A2MethodError, match="exact frozen"):
        verify_applicability_receipt(
            replace(receipt, checked_constraint_ids=("different",)),
            registry=registry,
            expected_family_id="chemistry-derived",
            expected_group_id="group-0",
            expected_common_input_sha256=_digest("common-input"),
            require_evidence_eligible=False,
        )
    with pytest.raises(A2MethodError, match="another method registry"):
        verify_applicability_receipt(
            replace(receipt, registry_sha256=_digest("another-registry")),
            registry=registry,
            expected_family_id="chemistry-derived",
            expected_group_id="group-0",
            expected_common_input_sha256=_digest("common-input"),
            require_evidence_eligible=False,
        )


def test_unsupported_receipt_is_explicit_and_cannot_transform() -> None:
    registry = _registry()
    unsupported = _receipt(registry, applicable=False)
    assert unsupported.unsupported_reason_ids == ("unsupported-precedence",)
    with pytest.raises(A2MethodError, match="unsupported reasons"):
        replace(unsupported, applicable=True)
    with pytest.raises(A2MethodError, match="must be nonempty"):
        replace(unsupported, unsupported_reason_ids=())


def test_synthetic_receipt_is_never_central_evidence() -> None:
    registry = _registry()
    receipt = _receipt(registry)
    with pytest.raises(A2MethodError, match="not central evidence"):
        verify_applicability_receipt(
            receipt,
            registry=registry,
            expected_family_id="chemistry-derived",
            expected_group_id="group-0",
            expected_common_input_sha256=_digest("common-input"),
            require_evidence_eligible=True,
        )
    central = _receipt(registry, evidence_eligible=True)
    assert verify_applicability_receipt(
        central,
        registry=registry,
        expected_family_id="chemistry-derived",
        expected_group_id="group-0",
        expected_common_input_sha256=_digest("common-input"),
        require_evidence_eligible=True,
    ) == applicability_receipt_sha256(central)
