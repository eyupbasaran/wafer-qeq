from __future__ import annotations

from dataclasses import FrozenInstanceError, replace
import hashlib
import json
from pathlib import Path
from typing import Callable

import pytest

from waferqeq_compiler.a2_activation import (
    ACTIVE_STATUS,
    REQUIRED_BINDING_NAMES,
    A2ActivationError,
    ActivationBinding,
    ActivationClosure,
    activation_closure_sha256,
    validate_synthetic_a2_activation_fixture,
)
from waferqeq_compiler.a2_analysis import A2_METHOD_ID, FAMILY_IDS
from waferqeq_compiler.a2_gate_scope import (
    GATE_SCOPE_SCHEMA,
    GATE_SCOPE_VERSION,
    A2GateScope,
    A2GateScopeError,
    encode_gate_scope_bytes,
    open_synthetic_gate_scope_fixture,
    open_gate_scope,
    require_gate_scope_integrity,
)
from waferqeq_compiler.a2_methods import EXACT_EVALUATOR_ID, REQUIRED_METHOD_IDS
from waferqeq_compiler.a2_records import (
    PROTOCOL_ID,
    A2AttemptManifest,
    A2EvidenceBinding,
    A2EvidenceError,
    A2GateRecord,
    A2OutcomeRecord,
    attempt_manifest_sha256,
    encode_evidence_binding_bytes,
    outcome_record_sha256,
    require_gate_outcomes,
)


ROOT = Path(__file__).resolve().parents[1]
PROTOCOL_PATH = ROOT / "docs/paper/a2-cmps-evaluation-protocol-v1-freeze-candidate.json"


def _digest(label: str) -> str:
    return hashlib.sha256(label.encode("ascii")).hexdigest()


def _canonical(record: object) -> bytes:
    return json.dumps(
        record,
        sort_keys=True,
        separators=(",", ":"),
        ensure_ascii=True,
        allow_nan=False,
    ).encode("ascii")


def _scope_record() -> dict[str, object]:
    groups = []
    for family_id in FAMILY_IDS:
        for group_index in range(8):
            case_count = 7 if group_index < 2 else 6
            cases = []
            for case_index in range(case_count):
                identity = f"{family_id}-{group_index:02d}-{case_index:02d}"
                cases.append(
                    {
                        "case_id": f"case-{case_index:02d}",
                        "case_manifest_sha256": _digest(
                            f"case-manifest-{identity}"
                        ),
                        "input_artifact_sha256": _digest(f"input-{identity}"),
                        "required_method_ids": sorted(REQUIRED_METHOD_IDS),
                        "applicable_method_ids": sorted(REQUIRED_METHOD_IDS),
                        "exact_quality_membership": {
                            "certified_optimum_epochs": 10,
                            "optimum_receipt_sha256": _digest(
                                f"optimum-{identity}"
                            ),
                        },
                        "certified_lower_bound": {
                            "certified_lower_bound_epochs": 5,
                            "lower_bound_receipt_sha256": _digest(
                                f"lower-bound-{identity}"
                            ),
                        },
                    }
                )
            groups.append(
                {
                    "family_id": family_id,
                    "group_id": f"{family_id}-group-{group_index:02d}",
                    "grammar_id": (
                        None
                        if family_id == "chemistry-derived"
                        else f"grammar-{group_index % 2}"
                    ),
                    "cases": cases,
                }
            )
    return {
        "schema": GATE_SCOPE_SCHEMA,
        "version": GATE_SCOPE_VERSION,
        "protocol_id": "waferqeq-a2-cmps-evaluation-v1",
        "scope_id": "synthetic-validation-gate-scope",
        "cohort_id": "validation",
        "method_registry_sha256": _digest("method-registry"),
        "split_seed_record_sha256": _digest("split-seed-record"),
        "groups": groups,
    }


def _actual_bindings(scope_payload: bytes) -> dict[str, str]:
    scope = json.loads(scope_payload)
    values = {name: _digest(f"binding-{name}") for name in REQUIRED_BINDING_NAMES}
    values["cohort-manifest"] = hashlib.sha256(scope_payload).hexdigest()
    values["method-adapter-registry"] = scope["method_registry_sha256"]
    values["split-seed-record"] = scope["split_seed_record_sha256"]
    return values


def _artifact_payloads(scope_payload: bytes) -> dict[str, bytes]:
    payloads = {
        name: f"binding-{name}".encode("ascii")
        for name in REQUIRED_BINDING_NAMES
    }
    payloads["cohort-manifest"] = scope_payload
    payloads["method-adapter-registry"] = b"method-registry"
    payloads["split-seed-record"] = b"split-seed-record"
    return payloads


def _active_protocol(
    actual_bindings: dict[str, str],
    *,
    mutate: Callable[[dict[str, object]], None] | None = None,
) -> bytes:
    record = json.loads(PROTOCOL_PATH.read_text(encoding="utf-8"))
    record["document_status"] = ACTIVE_STATUS
    record["activation_contract"]["current_status"] = ACTIVE_STATUS
    record["cohort_contract"]["held_out_group_counts"] = {
        "adversarial": 8,
        "chemistry-derived": 8,
    }
    record["cohort_contract"]["validation_group_counts"] = {
        "adversarial": 8,
        "chemistry-derived": 8,
    }
    for binding_name, section, field in (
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
    ):
        record[section][field] = actual_bindings[binding_name]
    record["activation_blockers"] = []
    if mutate is not None:
        mutate(record)
    return _canonical(record)


def _context(
    scope_payload: bytes,
    *,
    mutate_protocol: Callable[[dict[str, object]], None] | None = None,
) -> tuple[bytes, ActivationClosure, dict[str, str], object]:
    artifact_payloads = _artifact_payloads(scope_payload)
    actual = {
        name: hashlib.sha256(payload).hexdigest()
        for name, payload in artifact_payloads.items()
    }
    protocol = _active_protocol(actual, mutate=mutate_protocol)
    closure = ActivationClosure(
        activation_id="synthetic-gate-scope-activation",
        protocol_sha256=hashlib.sha256(protocol).hexdigest(),
        activated_utc="2026-08-09T12:00:00Z",
        bindings=tuple(
            ActivationBinding(name=name, sha256=actual[name])
            for name in REQUIRED_BINDING_NAMES
        ),
    )
    validation = validate_synthetic_a2_activation_fixture(
        cohort="validation",
        protocol_payload=protocol,
        closure=closure,
        artifact_payloads=artifact_payloads,
    )
    return protocol, closure, actual, validation


def _open(
    scope_payload: bytes,
    *,
    mutate_protocol: Callable[[dict[str, object]], None] | None = None,
) -> A2GateScope:
    protocol, _closure, _actual, validation = _context(
        scope_payload,
        mutate_protocol=mutate_protocol,
    )
    return open_synthetic_gate_scope_fixture(
        validation=validation,
        protocol_payload=protocol,
        scope_payload=scope_payload,
    )


def test_opener_returns_exact_immutable_activation_bound_scope() -> None:
    payload = _canonical(_scope_record())
    protocol, closure, actual, validation = _context(payload)
    scope = open_synthetic_gate_scope_fixture(
        validation=validation,
        protocol_payload=protocol,
        scope_payload=payload,
    )

    assert scope.scope_sha256 == hashlib.sha256(payload).hexdigest()
    assert scope.protocol_sha256 == hashlib.sha256(protocol).hexdigest()
    assert scope.activation_closure_sha256 == activation_closure_sha256(closure)
    assert not scope.evidence_eligible
    assert scope.method_registry_sha256 == actual["method-adapter-registry"]
    assert scope.split_seed_record_sha256 == actual["split-seed-record"]
    assert len(scope.groups) == 16
    assert len(scope.case_identities) == 100
    assert len(scope.exact_quality_identities) == 100
    assert scope.adversarial_grammar_ids == ("grammar-0", "grammar-1")
    assert scope.case_identities[0] == (
        "chemistry-derived",
        "chemistry-derived-group-00",
        "case-00",
    )

    with pytest.raises(FrozenInstanceError):
        scope.scope_id = "changed"  # type: ignore[misc]
    assert hashlib.sha256(encode_gate_scope_bytes(scope)).hexdigest() == (
        scope.scope_sha256
    )
    assert require_gate_scope_integrity(scope) is scope
    with pytest.raises(TypeError, match="only be constructed"):
        A2GateScope(
            scope_id=scope.scope_id,
            cohort_id=scope.cohort_id,
            method_registry_sha256=scope.method_registry_sha256,
            split_seed_record_sha256=scope.split_seed_record_sha256,
            groups=scope.groups,
            scope_sha256=scope.scope_sha256,
            protocol_sha256=scope.protocol_sha256,
            activation_closure_sha256=scope.activation_closure_sha256,
            evidence_eligible=False,
            _token=object(),
        )


def test_private_token_subset_forgery_fails_scope_integrity() -> None:
    import waferqeq_compiler.a2_gate_scope as scope_module

    scope = _open(_canonical(_scope_record()))
    first_group = scope.groups[0]
    forged = A2GateScope(
        scope_id=scope.scope_id,
        cohort_id=scope.cohort_id,
        method_registry_sha256=scope.method_registry_sha256,
        split_seed_record_sha256=scope.split_seed_record_sha256,
        groups=(replace(first_group, cases=first_group.cases[:1]),),
        scope_sha256=scope.scope_sha256,
        protocol_sha256=scope.protocol_sha256,
        activation_closure_sha256=scope.activation_closure_sha256,
        evidence_eligible=False,
        _token=scope_module._OPEN_SCOPE_TOKEN,
    )
    with pytest.raises(A2GateScopeError, match="activation-opened digest"):
        require_gate_scope_integrity(forged)


def test_caller_cannot_bless_a_substitute_or_subset_scope() -> None:
    original = _canonical(_scope_record())
    protocol, _closure, _actual, validation = _context(original)

    substituted_record = _scope_record()
    substituted_record["groups"][0]["cases"][0]["case_id"] = "case-substitute"
    substituted_record["groups"][0]["cases"].sort(key=lambda item: item["case_id"])
    substituted = _canonical(substituted_record)
    with pytest.raises(A2GateScopeError, match="validated cohort manifest"):
        open_synthetic_gate_scope_fixture(
            validation=validation,
            protocol_payload=protocol,
            scope_payload=substituted,
        )

    subset_record = _scope_record()
    subset_record["groups"][0]["cases"].pop()
    subset = _canonical(subset_record)
    with pytest.raises(A2GateScopeError, match="validated cohort manifest"):
        open_synthetic_gate_scope_fixture(
            validation=validation,
            protocol_payload=protocol,
            scope_payload=subset,
        )


@pytest.mark.parametrize(
    ("mutator", "message"),
    [
        (
            lambda record: record.update({"unknown": True}),
            "unknown=.*unknown",
        ),
        (
            lambda record: record.pop("scope_id"),
            "missing=.*scope_id",
        ),
        (
            lambda record: record["groups"].reverse(),
            "canonical order",
        ),
        (
            lambda record: record["groups"][0]["cases"].reverse(),
            "cases must be sorted",
        ),
        (
            lambda record: record["groups"][0]["cases"][0].update(
                {"required_method_ids": [A2_METHOD_ID, A2_METHOD_ID]}
            ),
            "sorted and unique",
        ),
        (
            lambda record: record["groups"][0]["cases"][0].update(
                {
                    "exact_quality_membership": None,
                    "required_method_ids": [
                        method_id
                        for method_id in sorted(REQUIRED_METHOD_IDS)
                        if method_id != EXACT_EVALUATOR_ID
                    ],
                    "applicable_method_ids": [
                        method_id
                        for method_id in sorted(REQUIRED_METHOD_IDS)
                        if method_id != EXACT_EVALUATOR_ID
                    ],
                }
            ),
            "exactly 50",
        ),
        (
            lambda record: [
                group.update({"grammar_id": "one-grammar"})
                for group in record["groups"]
                if group["family_id"] == "adversarial"
            ],
            "at least two adversarial grammars",
        ),
        (
            lambda record: record.update({"version": True}),
            "version is unsupported",
        ),
    ],
)
def test_scope_rejects_noncanonical_or_incomplete_identities(
    mutator: Callable[[dict[str, object]], object],
    message: str,
) -> None:
    record = _scope_record()
    mutator(record)
    with pytest.raises(A2GateScopeError, match=message):
        _open(_canonical(record))


def test_scope_codec_rejects_duplicate_nonfinite_and_pretty_json() -> None:
    canonical = _canonical(_scope_record())
    duplicate = canonical.replace(
        b'"cohort_id":"validation"',
        b'"cohort_id":"validation","cohort_id":"validation"',
        1,
    )
    with pytest.raises(A2GateScopeError, match="duplicate JSON field"):
        _open(duplicate)

    nonfinite = canonical.replace(b'"version":1', b'"version":NaN', 1)
    with pytest.raises(A2GateScopeError, match="non-finite"):
        _open(nonfinite)

    pretty = json.dumps(json.loads(canonical), indent=2).encode("ascii")
    with pytest.raises(A2GateScopeError, match="not canonical JSON"):
        _open(pretty)


def test_scope_checks_nested_value_and_method_invariants() -> None:
    lower_above_optimum = _scope_record()
    lower_above_optimum["groups"][0]["cases"][0][
        "certified_lower_bound"
    ]["certified_lower_bound_epochs"] = 11
    with pytest.raises(A2GateScopeError, match="exceeds.*exact optimum"):
        _open(_canonical(lower_above_optimum))

    nonapplicable_a2 = _scope_record()
    nonapplicable_a2["groups"][0]["cases"][0]["applicable_method_ids"] = [
        method_id
        for method_id in sorted(REQUIRED_METHOD_IDS)
        if method_id != A2_METHOD_ID
    ]
    with pytest.raises(A2GateScopeError, match="A2 method must be.*applicable"):
        _open(_canonical(nonapplicable_a2))

    casewise_applicability = _scope_record()
    casewise_applicability["groups"][0]["cases"][0][
        "applicable_method_ids"
    ] = [
        method_id
        for method_id in sorted(REQUIRED_METHOD_IDS)
        if method_id != "xy-tree-then-schedule"
    ]
    with pytest.raises(A2GateScopeError, match="identical across every case"):
        _open(_canonical(casewise_applicability))


@pytest.mark.parametrize(
    ("field", "message"),
    (
        ("case_manifest_sha256", "case manifest digests.*globally unique"),
        ("input_artifact_sha256", "input artifact digests.*globally unique"),
    ),
)
def test_scope_rejects_duplicate_counted_case_artifacts(
    field: str,
    message: str,
) -> None:
    duplicated = _scope_record()
    cases = duplicated["groups"][0]["cases"]
    cases[1][field] = cases[0][field]
    with pytest.raises(A2GateScopeError, match=message):
        _open(_canonical(duplicated))


def test_scope_cross_checks_protocol_bindings_and_exact_group_counts() -> None:
    payload = _canonical(_scope_record())

    def drift_manifest(protocol: dict[str, object]) -> None:
        protocol["cohort_contract"]["group_manifest_sha256"] = _digest(
            "different-manifest"
        )

    with pytest.raises(A2ActivationError, match="embedded protocol digest"):
        _open(payload, mutate_protocol=drift_manifest)

    def drift_counts(protocol: dict[str, object]) -> None:
        protocol["cohort_contract"]["validation_group_counts"][
            "chemistry-derived"
        ] = 9

    with pytest.raises(A2GateScopeError, match="group count differs"):
        _open(payload, mutate_protocol=drift_counts)


def test_development_authorization_cannot_open_authoritative_scope() -> None:
    payload = _canonical(_scope_record())
    protocol = PROTOCOL_PATH.read_bytes()
    with pytest.raises(A2GateScopeError, match="confirmatory authorization"):
        open_gate_scope(
            cohort="development",
            protocol_payload=protocol,
            closure=None,
            actual_bindings=None,
            scope_payload=payload,
        )


def test_confirmatory_evidence_is_complete_against_the_opened_scope() -> None:
    scope = _open(_canonical(_scope_record()))
    source_closure = _digest("evidence-source-closure")
    dependency_closure = _digest("evidence-dependency-closure")
    host_manifest = _digest("evidence-host-manifest")
    outcomes = []
    for group in scope.groups:
        for case in group.cases:
            for method_id in case.required_method_ids:
                global_run_index = len(outcomes)
                binding = A2EvidenceBinding(
                    protocol_id=PROTOCOL_ID,
                    protocol_sha256=scope.protocol_sha256,
                    activation_record_sha256=scope.activation_closure_sha256,
                    cohort_id=scope.cohort_id,
                    cohort_manifest_sha256=scope.scope_sha256,
                    family_id=group.family_id,
                    group_id=group.group_id,
                    case_id=case.case_id,
                    case_manifest_sha256=case.case_manifest_sha256,
                    method_id=method_id,
                    method_registry_sha256=scope.method_registry_sha256,
                    method_spec_sha256=_digest(f"method-spec-{method_id}"),
                    method_configuration_sha256=_digest(
                        f"method-configuration-{method_id}"
                    ),
                    applicability_receipt_sha256=_digest(
                        f"applicability-{group.group_id}-{case.case_id}-{method_id}"
                    ),
                    common_preprocessing_sha256=_digest(
                        f"preprocessing-{group.group_id}-{case.case_id}"
                    ),
                    budget_profile_sha256=_digest("evidence-budget-profile"),
                    objective_source_sha256=_digest("evidence-objective-source"),
                    verifier_source_sha256=_digest("evidence-verifier-source"),
                    source_closure_sha256=source_closure,
                    dependency_closure_sha256=dependency_closure,
                    host_manifest_sha256=host_manifest,
                    run_order_record_sha256=_digest(
                        f"run-order-{group.group_id}-{case.case_id}"
                    ),
                    replicate_id="replicate-0",
                    run_order_index=global_run_index,
                    seed=20_260_809,
                    seed_record_sha256=_digest("evidence-seed-record"),
                    attempt_id=f"attempt-{global_run_index}",
                    input_artifact_sha256=case.input_artifact_sha256,
                )
                outcomes.append(
                    A2OutcomeRecord(
                        binding=binding,
                        status="verified",
                        output_artifact_sha256=_digest(
                            f"output-{group.group_id}-{case.case_id}-{method_id}"
                        ),
                        budget_ledger_sha256=_digest(
                            f"budget-{group.group_id}-{case.case_id}-{method_id}"
                        ),
                        trace_sha256=_digest(
                            f"trace-{group.group_id}-{case.case_id}-{method_id}"
                        ),
                        verified_schedule_sha256=_digest(
                            f"schedule-{group.group_id}-{case.case_id}-{method_id}"
                        ),
                        verifier_report_sha256=_digest(
                            f"verify-{group.group_id}-{case.case_id}-{method_id}"
                        ),
                        objective_record_sha256=_digest(
                            f"objective-{group.group_id}-{case.case_id}-{method_id}"
                        ),
                        failure_code=None,
                        failure_evidence_sha256=None,
                    )
                )
    canonical_outcomes = tuple(outcomes)

    def manifest_for(
        records: tuple[A2OutcomeRecord, ...],
        *,
        manifest_id: str,
    ) -> A2AttemptManifest:
        return A2AttemptManifest(
            manifest_id=manifest_id,
            protocol_id=PROTOCOL_ID,
            protocol_sha256=scope.protocol_sha256,
            activation_record_sha256=scope.activation_closure_sha256,
            cohort_id=scope.cohort_id,
            cohort_manifest_sha256=scope.scope_sha256,
            attempts=tuple(
                sorted(
                    (record.binding for record in records),
                    key=encode_evidence_binding_bytes,
                )
            ),
        )

    full_manifest = manifest_for(
        canonical_outcomes,
        manifest_id="synthetic-full-attempt-manifest",
    )
    full_manifest_digest = attempt_manifest_sha256(full_manifest)

    def gate_for(
        records: tuple[A2OutcomeRecord, ...],
        *,
        manifest: A2AttemptManifest = full_manifest,
    ) -> A2GateRecord:
        return A2GateRecord(
            protocol_id=PROTOCOL_ID,
            protocol_sha256=scope.protocol_sha256,
            activation_record_sha256=scope.activation_closure_sha256,
            cohort_id=scope.cohort_id,
            cohort_manifest_sha256=scope.scope_sha256,
            gate_scope_sha256=scope.scope_sha256,
            gate_id="synthetic-scope-integration-gate",
            analysis_id="synthetic-scope-integration-analysis",
            analysis_configuration_sha256=_digest("analysis-configuration"),
            analysis_source_sha256=_digest("analysis-source"),
            method_registry_sha256=scope.method_registry_sha256,
            budget_profile_sha256=_digest("evidence-budget-profile"),
            objective_source_sha256=_digest("evidence-objective-source"),
            verifier_source_sha256=_digest("evidence-verifier-source"),
            source_closure_sha256=source_closure,
            dependency_closure_sha256=dependency_closure,
            host_manifest_sha256=host_manifest,
            input_artifact_sha256=_digest("analysis-input"),
            attempt_manifest_sha256=attempt_manifest_sha256(manifest),
            outcome_record_sha256s=tuple(
                sorted(outcome_record_sha256(item) for item in records)
            ),
            status="passed",
            output_artifact_sha256=_digest("analysis-output"),
            failure_code=None,
            failure_evidence_sha256=None,
            evaluator_receipt_sha256=_digest("synthetic-evaluator-receipt"),
            evaluator_closure_sha256=_digest("synthetic-evaluator-closure"),
        )

    require_gate_outcomes(
        gate_for(canonical_outcomes),
        canonical_outcomes,
        scope=scope,
        attempt_manifest=full_manifest,
        expected_attempt_manifest_sha256=full_manifest_digest,
        structural_only=True,
    )

    subset = canonical_outcomes[1:]
    with pytest.raises(A2EvidenceError, match="exact attempt-manifest multiset"):
        require_gate_outcomes(
            gate_for(subset),
            subset,
            scope=scope,
            attempt_manifest=full_manifest,
            expected_attempt_manifest_sha256=full_manifest_digest,
            structural_only=True,
        )

    duplicate_attempt = replace(
        canonical_outcomes[0],
        output_artifact_sha256=_digest("alternate-output"),
    )
    duplicate_records = (
        canonical_outcomes[0],
        duplicate_attempt,
        *canonical_outcomes[1:],
    )
    with pytest.raises(A2EvidenceError, match="exact attempt-manifest multiset"):
        require_gate_outcomes(
            gate_for(duplicate_records),
            duplicate_records,
            scope=scope,
            attempt_manifest=full_manifest,
            expected_attempt_manifest_sha256=full_manifest_digest,
            structural_only=True,
        )

    transplanted = replace(
        canonical_outcomes[0],
        binding=replace(
            canonical_outcomes[0].binding,
            case_manifest_sha256=_digest("transplanted-case-manifest"),
        ),
    )
    transplanted_records = (transplanted, *canonical_outcomes[1:])
    transplanted_manifest = manifest_for(
        transplanted_records,
        manifest_id="synthetic-transplanted-attempt-manifest",
    )
    transplanted_manifest_digest = attempt_manifest_sha256(
        transplanted_manifest
    )
    with pytest.raises(A2EvidenceError, match="case-manifest digest"):
        require_gate_outcomes(
            gate_for(transplanted_records, manifest=transplanted_manifest),
            transplanted_records,
            scope=scope,
            attempt_manifest=transplanted_manifest,
            expected_attempt_manifest_sha256=transplanted_manifest_digest,
            structural_only=True,
        )
