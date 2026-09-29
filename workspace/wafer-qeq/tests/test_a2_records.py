from __future__ import annotations

from dataclasses import FrozenInstanceError, replace
import hashlib
import json

import pytest

from waferqeq_compiler.a2_records import (
    ATTEMPT_MANIFEST_SCHEMA,
    A2AttemptManifest,
    A2EvidenceBinding,
    A2EvidenceError,
    A2GateRecord,
    A2OutcomeRecord,
    GATE_SCHEMA,
    OUTCOME_SCHEMA,
    PROTOCOL_ID,
    attempt_manifest_record,
    attempt_manifest_sha256,
    decode_gate_record_bytes,
    decode_attempt_manifest_bytes,
    decode_outcome_record_bytes,
    decode_record_bytes,
    encode_attempt_manifest_bytes,
    encode_evidence_binding_bytes,
    encode_gate_record_bytes,
    encode_outcome_record_bytes,
    evidence_binding_record,
    evidence_binding_sha256,
    gate_record_sha256,
    outcome_record_sha256,
    record_sha256,
    require_confirmatory_evaluator_receipt,
    require_gate_outcomes,
    require_outcome_context,
)


def _digest(label: str) -> str:
    return hashlib.sha256(label.encode("ascii")).hexdigest()


def _binding(**updates: object) -> A2EvidenceBinding:
    values: dict[str, object] = {
        "protocol_id": PROTOCOL_ID,
        "protocol_sha256": _digest("protocol"),
        "activation_record_sha256": _digest("synthetic-development-authorization"),
        "cohort_id": "development",
        "cohort_manifest_sha256": _digest("synthetic-cohort"),
        "family_id": "chemistry-derived",
        "group_id": "synthetic-group-0",
        "case_id": "synthetic-case-0",
        "case_manifest_sha256": _digest("synthetic-case-manifest-0"),
        "method_id": "synthetic-method",
        "method_registry_sha256": _digest("synthetic-method-registry"),
        "method_spec_sha256": _digest("synthetic-method-spec"),
        "method_configuration_sha256": _digest("synthetic-method-config"),
        "applicability_receipt_sha256": _digest(
            "synthetic-applicability-receipt"
        ),
        "common_preprocessing_sha256": _digest("synthetic-common-preprocessing"),
        "budget_profile_sha256": _digest("synthetic-budget"),
        "objective_source_sha256": _digest("synthetic-objective-source"),
        "verifier_source_sha256": _digest("synthetic-verifier-source"),
        "source_closure_sha256": _digest("synthetic-source-closure"),
        "dependency_closure_sha256": _digest("synthetic-dependency-closure"),
        "host_manifest_sha256": _digest("synthetic-host"),
        "run_order_record_sha256": _digest("synthetic-run-order"),
        "replicate_id": "replicate-0",
        "run_order_index": 0,
        "seed": 20_260_809,
        "seed_record_sha256": _digest("synthetic-seed-record"),
        "attempt_id": "attempt-0",
        "input_artifact_sha256": _digest("synthetic-input-0"),
    }
    values.update(updates)
    return A2EvidenceBinding(**values)


def _verified(
    binding: A2EvidenceBinding | None = None,
    **updates: object,
) -> A2OutcomeRecord:
    values: dict[str, object] = {
        "binding": binding or _binding(),
        "status": "verified",
        "output_artifact_sha256": _digest("synthetic-terminal-output"),
        "budget_ledger_sha256": _digest("synthetic-budget-ledger"),
        "trace_sha256": _digest("synthetic-trace"),
        "verified_schedule_sha256": _digest("synthetic-schedule"),
        "verifier_report_sha256": _digest("synthetic-verifier-report"),
        "objective_record_sha256": _digest("synthetic-objective-record"),
        "failure_code": None,
        "failure_evidence_sha256": None,
    }
    values.update(updates)
    return A2OutcomeRecord(**values)


def _attempt_manifest(
    outcomes: tuple[A2OutcomeRecord, ...],
    **updates: object,
) -> A2AttemptManifest:
    if not outcomes:
        raise ValueError("test attempt manifest requires outcomes")
    bindings = tuple(
        sorted(
            (item.binding for item in outcomes),
            key=encode_evidence_binding_bytes,
        )
    )
    first = bindings[0]
    values: dict[str, object] = {
        "manifest_id": "synthetic-attempt-manifest",
        "protocol_id": first.protocol_id,
        "protocol_sha256": first.protocol_sha256,
        "activation_record_sha256": first.activation_record_sha256,
        "cohort_id": first.cohort_id,
        "cohort_manifest_sha256": first.cohort_manifest_sha256,
        "attempts": bindings,
    }
    values.update(updates)
    return A2AttemptManifest(**values)


def _gate(
    outcomes: tuple[A2OutcomeRecord, ...],
    *,
    attempt_manifest: A2AttemptManifest | None = None,
    **updates: object,
) -> A2GateRecord:
    if not outcomes:
        raise ValueError("test gate requires outcomes")
    first = outcomes[0].binding
    manifest = attempt_manifest or _attempt_manifest(outcomes)
    values: dict[str, object] = {
        "protocol_id": PROTOCOL_ID,
        "protocol_sha256": first.protocol_sha256,
        "activation_record_sha256": first.activation_record_sha256,
        "cohort_id": first.cohort_id,
        "cohort_manifest_sha256": first.cohort_manifest_sha256,
        "gate_scope_sha256": first.cohort_manifest_sha256,
        "gate_id": "synthetic-co-primary-gate",
        "analysis_id": "synthetic-analysis",
        "analysis_configuration_sha256": _digest("synthetic-analysis-configuration"),
        "analysis_source_sha256": _digest("synthetic-analysis-source"),
        "method_registry_sha256": first.method_registry_sha256,
        "budget_profile_sha256": first.budget_profile_sha256,
        "objective_source_sha256": first.objective_source_sha256,
        "verifier_source_sha256": first.verifier_source_sha256,
        "source_closure_sha256": first.source_closure_sha256,
        "dependency_closure_sha256": first.dependency_closure_sha256,
        "host_manifest_sha256": first.host_manifest_sha256,
        "input_artifact_sha256": _digest("synthetic-analysis-input"),
        "attempt_manifest_sha256": attempt_manifest_sha256(manifest),
        "outcome_record_sha256s": tuple(
            sorted(outcome_record_sha256(item) for item in outcomes)
        ),
        "status": "passed",
        "output_artifact_sha256": _digest("synthetic-gate-output"),
        "failure_code": None,
        "failure_evidence_sha256": None,
        "evaluator_receipt_sha256": _digest("synthetic-evaluator-receipt"),
        "evaluator_closure_sha256": _digest("synthetic-evaluator-closure"),
    }
    values.update(updates)
    return A2GateRecord(**values)


def _canonical_json(record: object) -> bytes:
    return json.dumps(
        record,
        sort_keys=True,
        separators=(",", ":"),
        ensure_ascii=True,
        allow_nan=False,
    ).encode("ascii")


def test_binding_contains_every_frozen_execution_identity_and_is_immutable() -> None:
    binding = _binding()
    expected_fields = {
        "protocol_id",
        "protocol_sha256",
        "activation_record_sha256",
        "cohort_id",
        "cohort_manifest_sha256",
        "family_id",
        "group_id",
        "case_id",
        "case_manifest_sha256",
        "method_id",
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
        "replicate_id",
        "run_order_index",
        "seed",
        "seed_record_sha256",
        "attempt_id",
        "input_artifact_sha256",
        "attempt_index",
        "permitted_retry_count",
    }
    assert set(evidence_binding_record(binding)) == expected_fields
    assert (
        evidence_binding_sha256(binding)
        == hashlib.sha256(encode_evidence_binding_bytes(binding)).hexdigest()
    )
    with pytest.raises(FrozenInstanceError):
        binding.case_id = "replacement"  # type: ignore[misc]


@pytest.mark.parametrize(
    "bad_digest",
    (
        "a" * 63,
        "A" * 64,
        "g" * 64,
        "0" * 64,
    ),
)
def test_every_digest_uses_strict_nonzero_lowercase_sha256(
    bad_digest: str,
) -> None:
    with pytest.raises(A2EvidenceError, match="lowercase SHA-256"):
        _binding(protocol_sha256=bad_digest)
    with pytest.raises(A2EvidenceError, match="lowercase SHA-256"):
        _verified(output_artifact_sha256=bad_digest)


def test_binding_rejects_noncanonical_scalar_identities() -> None:
    with pytest.raises(A2EvidenceError, match="printable ASCII"):
        _binding(case_id="case with space")
    with pytest.raises(A2EvidenceError, match="nonnegative"):
        _binding(run_order_index=True)
    with pytest.raises(A2EvidenceError, match="unsigned 64-bit"):
        _binding(seed=1 << 64)
    with pytest.raises(A2EvidenceError, match="another protocol"):
        _binding(protocol_id="some-other-protocol")
    with pytest.raises(A2EvidenceError, match="exceeds"):
        _binding(attempt_index=1, permitted_retry_count=0)


def test_attempt_manifest_is_canonical_and_freezes_every_retry_slot() -> None:
    first_binding = _binding(permitted_retry_count=1)
    retry_binding = replace(
        first_binding,
        attempt_id="attempt-1",
        attempt_index=1,
        run_order_index=1,
    )
    attempts = (
        _verified(first_binding),
        _verified(
            retry_binding,
            output_artifact_sha256=_digest("retry-output"),
            budget_ledger_sha256=_digest("retry-budget-ledger"),
            trace_sha256=_digest("retry-trace"),
            verified_schedule_sha256=_digest("retry-schedule"),
            verifier_report_sha256=_digest("retry-verifier-report"),
            objective_record_sha256=_digest("retry-objective-record"),
        ),
    )
    manifest = _attempt_manifest(attempts)
    payload = encode_attempt_manifest_bytes(manifest)
    assert payload == _canonical_json(attempt_manifest_record(manifest))
    assert decode_attempt_manifest_bytes(payload) == manifest
    assert attempt_manifest_sha256(manifest) == hashlib.sha256(payload).hexdigest()

    with pytest.raises(A2EvidenceError, match="exact retry slots"):
        _attempt_manifest((attempts[0],))
    with pytest.raises(A2EvidenceError, match="canonical sorted order"):
        replace(manifest, attempts=tuple(reversed(manifest.attempts)))
    with pytest.raises(A2EvidenceError, match="run_order_index"):
        _attempt_manifest(
            (
                attempts[0],
                replace(
                    attempts[1],
                    binding=replace(retry_binding, run_order_index=0),
                ),
            )
        )


def test_verified_outcome_round_trip_is_canonical_immutable_and_hashed() -> None:
    outcome = _verified()
    payload = encode_outcome_record_bytes(outcome)
    assert payload == _canonical_json(json.loads(payload))
    assert decode_outcome_record_bytes(payload) == outcome
    assert decode_record_bytes(payload) == outcome
    assert outcome_record_sha256(outcome) == hashlib.sha256(payload).hexdigest()
    assert record_sha256(outcome) == outcome_record_sha256(outcome)
    with pytest.raises(FrozenInstanceError):
        outcome.status = "failed"  # type: ignore[misc]


def test_outcome_decoder_rejects_duplicate_unknown_missing_and_noncanonical_json() -> (
    None
):
    outcome = _verified()
    payload = encode_outcome_record_bytes(outcome)
    text = payload.decode("ascii")

    duplicate_top_level = (text[:-1] + f',"schema":"{OUTCOME_SCHEMA}"' + "}").encode(
        "ascii"
    )
    with pytest.raises(A2EvidenceError, match="duplicate JSON field"):
        decode_outcome_record_bytes(duplicate_top_level)

    protocol_fragment = f'"protocol_id":"{PROTOCOL_ID}"'
    duplicate_nested = text.replace(
        protocol_fragment,
        f"{protocol_fragment},{protocol_fragment}",
        1,
    ).encode("ascii")
    with pytest.raises(A2EvidenceError, match="duplicate JSON field"):
        decode_outcome_record_bytes(duplicate_nested)

    unknown = json.loads(payload)
    unknown["unexpected"] = "field"
    with pytest.raises(A2EvidenceError, match="unknown=.*unexpected"):
        decode_outcome_record_bytes(_canonical_json(unknown))

    missing = json.loads(payload)
    del missing["trace_sha256"]
    with pytest.raises(A2EvidenceError, match="missing=.*trace_sha256"):
        decode_outcome_record_bytes(_canonical_json(missing))

    with pytest.raises(A2EvidenceError, match="not canonical JSON"):
        decode_outcome_record_bytes(b" " + payload)

    nonfinite = json.loads(payload)
    nonfinite["unexpected"] = float("nan")
    nonfinite_payload = json.dumps(
        nonfinite,
        sort_keys=True,
        separators=(",", ":"),
        allow_nan=True,
    ).encode("ascii")
    with pytest.raises(A2EvidenceError, match="non-finite"):
        decode_outcome_record_bytes(nonfinite_payload)


def test_outcome_decoder_rejects_noncanonical_types_and_binding_digest_drift() -> None:
    outcome = _verified()
    parsed = json.loads(encode_outcome_record_bytes(outcome))
    parsed["version"] = True
    with pytest.raises(A2EvidenceError, match="version"):
        decode_outcome_record_bytes(_canonical_json(parsed))

    parsed = json.loads(encode_outcome_record_bytes(outcome))
    parsed["binding"]["case_id"] = "synthetic-case-transplanted"
    with pytest.raises(A2EvidenceError, match="binding digest mismatch"):
        decode_outcome_record_bytes(_canonical_json(parsed))

    parsed = json.loads(encode_outcome_record_bytes(outcome))
    parsed["binding_sha256"] = parsed["binding_sha256"].upper()
    with pytest.raises(A2EvidenceError, match="binding digest mismatch"):
        decode_outcome_record_bytes(_canonical_json(parsed))


def test_explicit_failed_outcome_round_trip_and_invariants() -> None:
    failed = _verified(
        status="failed",
        verified_schedule_sha256=None,
        verifier_report_sha256=None,
        objective_record_sha256=None,
        failure_code="no-verified-incumbent",
        failure_evidence_sha256=_digest("synthetic-failure-evidence"),
    )
    assert decode_outcome_record_bytes(encode_outcome_record_bytes(failed)) == failed
    assert failed.output_artifact_sha256 == _digest("synthetic-terminal-output")

    retained = _verified(
        status="failed",
        failure_code="wall-cap",
        failure_evidence_sha256=_digest("synthetic-wall-cap-evidence"),
    )
    assert retained.verified_schedule_sha256 is not None

    with pytest.raises(A2EvidenceError, match="registered failure code"):
        _verified(
            status="failed",
            verified_schedule_sha256=None,
            verifier_report_sha256=None,
            objective_record_sha256=None,
            failure_code="invented-failure",
            failure_evidence_sha256=_digest("failure"),
        )
    with pytest.raises(A2EvidenceError, match="lowercase SHA-256"):
        _verified(
            status="failed",
            verified_schedule_sha256=None,
            verifier_report_sha256=None,
            objective_record_sha256=None,
            failure_code="artifact-failure",
            failure_evidence_sha256=None,
        )
    with pytest.raises(A2EvidenceError, match="cannot retain"):
        _verified(
            status="failed",
            failure_code="unsupported",
            failure_evidence_sha256=_digest("unsupported-evidence"),
        )
    with pytest.raises(A2EvidenceError, match="present together"):
        _verified(verifier_report_sha256=None)
    with pytest.raises(A2EvidenceError, match="exact objective record"):
        _verified(objective_record_sha256=None)
    with pytest.raises(A2EvidenceError, match="requires schedule"):
        _verified(
            verified_schedule_sha256=None,
            verifier_report_sha256=None,
            objective_record_sha256=None,
        )


def test_valid_evidence_from_another_case_is_rejected_as_a_transplant() -> None:
    expected_binding = _binding()
    transplanted_binding = replace(
        expected_binding,
        case_id="synthetic-case-1",
        case_manifest_sha256=_digest("synthetic-case-manifest-1"),
        input_artifact_sha256=_digest("synthetic-input-1"),
    )
    transplanted = _verified(transplanted_binding)
    assert (
        decode_outcome_record_bytes(encode_outcome_record_bytes(transplanted))
        == transplanted
    )
    with pytest.raises(A2EvidenceError, match="case_id.*case_manifest.*input"):
        require_outcome_context(transplanted, expected_binding)
    with pytest.raises(A2EvidenceError, match="output artifact"):
        require_outcome_context(
            _verified(expected_binding),
            expected_binding,
            expected_output_artifact_sha256=_digest("different-output"),
        )
    with pytest.raises(A2EvidenceError, match="record digest"):
        require_outcome_context(
            _verified(expected_binding),
            expected_binding,
            expected_record_sha256=_digest("different-record"),
        )


def test_passed_and_explicit_failed_gate_records_are_canonical() -> None:
    outcome = _verified()
    passed = _gate((outcome,))
    passed_payload = encode_gate_record_bytes(passed)
    assert decode_gate_record_bytes(passed_payload) == passed
    assert decode_record_bytes(passed_payload) == passed
    assert gate_record_sha256(passed) == hashlib.sha256(passed_payload).hexdigest()
    assert record_sha256(passed) == gate_record_sha256(passed)

    failed = replace(
        passed,
        status="failed",
        failure_code="gate-condition-not-satisfied",
        failure_evidence_sha256=_digest("synthetic-gate-failure"),
    )
    assert decode_gate_record_bytes(encode_gate_record_bytes(failed)) == failed

    with pytest.raises(A2EvidenceError, match="cannot contain failure"):
        replace(
            passed,
            failure_code="gate-condition-not-satisfied",
            failure_evidence_sha256=_digest("unexpected-failure"),
        )
    with pytest.raises(A2EvidenceError, match="registered failure code"):
        replace(
            passed,
            status="failed",
            failure_code=None,
            failure_evidence_sha256=None,
        )


def test_gate_decoder_is_strict_and_outcome_set_rejects_transplants() -> None:
    first = _verified()
    second_binding = replace(
        first.binding,
        case_id="synthetic-case-1",
        case_manifest_sha256=_digest("synthetic-case-manifest-1"),
        input_artifact_sha256=_digest("synthetic-input-1"),
    )
    second = _verified(
        second_binding,
        output_artifact_sha256=_digest("synthetic-terminal-output-1"),
    )
    gate = _gate((first,))
    require_gate_outcomes(gate, (first,))
    with pytest.raises(A2EvidenceError, match="digest set mismatch"):
        require_gate_outcomes(gate, (second,))

    wrong_cohort = _verified(
        replace(
            first.binding,
            cohort_id="held-out",
            cohort_manifest_sha256=_digest("held-out-cohort"),
        ),
        output_artifact_sha256=_digest("held-out-output"),
    )
    context_mismatched_gate = _gate(
        (wrong_cohort,),
        cohort_id="development",
        cohort_manifest_sha256=_digest("synthetic-cohort"),
        gate_scope_sha256=_digest("synthetic-cohort"),
    )
    with pytest.raises(
        A2EvidenceError,
        match="execution context mismatch: cohort_id,cohort_manifest_sha256",
    ):
        require_gate_outcomes(context_mismatched_gate, (wrong_cohort,))

    with pytest.raises(A2EvidenceError, match="sorted, and unique"):
        replace(
            gate,
            outcome_record_sha256s=(
                outcome_record_sha256(second),
                outcome_record_sha256(first),
            ),
        )
    with pytest.raises(A2EvidenceError, match="sorted, and unique"):
        replace(
            gate,
            outcome_record_sha256s=(
                outcome_record_sha256(first),
                outcome_record_sha256(first),
            ),
        )

    parsed = json.loads(encode_gate_record_bytes(gate))
    parsed["unknown"] = True
    with pytest.raises(A2EvidenceError, match="unknown=.*unknown"):
        decode_gate_record_bytes(_canonical_json(parsed))
    with pytest.raises(A2EvidenceError, match="not canonical JSON"):
        decode_gate_record_bytes(b"\n" + encode_gate_record_bytes(gate))


def test_confirmatory_gate_requires_opened_scope_and_scope_digest_identity() -> None:
    binding = replace(
        _binding(),
        cohort_id="held-out",
        cohort_manifest_sha256=_digest("held-out-scope"),
    )
    outcome = _verified(binding)
    gate = _gate(
        (outcome,),
        cohort_id="held-out",
        cohort_manifest_sha256=_digest("held-out-scope"),
        gate_scope_sha256=_digest("held-out-scope"),
    )
    with pytest.raises(A2EvidenceError, match="requires an opened gate scope"):
        require_gate_outcomes(gate, (outcome,))
    with pytest.raises(A2EvidenceError, match="must equal"):
        replace(gate, gate_scope_sha256=_digest("different-scope"))


def test_all_crash_outcomes_cannot_support_a_caller_asserted_pass() -> None:
    binding = replace(
        _binding(),
        cohort_id="held-out",
        cohort_manifest_sha256=_digest("held-out-scope"),
    )
    crashed = _verified(
        binding,
        status="failed",
        verified_schedule_sha256=None,
        verifier_report_sha256=None,
        objective_record_sha256=None,
        failure_code="algorithm-crash",
        failure_evidence_sha256=_digest("crash-evidence"),
    )
    forged_pass = _gate((crashed,))
    with pytest.raises(A2EvidenceError, match="every attempt failed"):
        require_gate_outcomes(forged_pass, (crashed,))


def test_digest_shaped_evaluator_names_do_not_authorize_confirmatory_pass() -> None:
    binding = replace(
        _binding(),
        cohort_id="held-out",
        cohort_manifest_sha256=_digest("held-out-scope"),
    )
    forged_pass = _gate(( _verified(binding), ))
    assert forged_pass.evaluator_receipt_sha256 == _digest(
        "synthetic-evaluator-receipt"
    )
    with pytest.raises(A2EvidenceError, match="receipt bytes"):
        require_confirmatory_evaluator_receipt(forged_pass)
    with pytest.raises(A2EvidenceError, match="requires evaluator"):
        replace(
            forged_pass,
            evaluator_receipt_sha256=None,
            evaluator_closure_sha256=None,
        )


def test_exact_attempt_multiset_rejects_favorable_retry_omission() -> None:
    first_binding = _binding(permitted_retry_count=1)
    failed_first = _verified(
        first_binding,
        status="failed",
        verified_schedule_sha256=None,
        verifier_report_sha256=None,
        objective_record_sha256=None,
        failure_code="algorithm-crash",
        failure_evidence_sha256=_digest("first-attempt-crash"),
    )
    retry_binding = replace(
        first_binding,
        attempt_id="attempt-1",
        attempt_index=1,
        run_order_index=1,
    )
    favorable_retry = _verified(
        retry_binding,
        output_artifact_sha256=_digest("favorable-retry-output"),
    )
    full_manifest = _attempt_manifest((failed_first, favorable_retry))
    manifest_digest = attempt_manifest_sha256(full_manifest)
    cherry_picked_gate = _gate(
        (favorable_retry,),
        attempt_manifest=full_manifest,
    )
    with pytest.raises(A2EvidenceError, match="multiset: 1 missing, 0 extra"):
        require_gate_outcomes(
            cherry_picked_gate,
            (favorable_retry,),
            attempt_manifest=full_manifest,
            expected_attempt_manifest_sha256=manifest_digest,
        )


@pytest.mark.parametrize(
    "field_name",
    (
        "host_manifest_sha256",
        "source_closure_sha256",
        "dependency_closure_sha256",
        "budget_profile_sha256",
        "objective_source_sha256",
        "verifier_source_sha256",
    ),
)
def test_gate_rejects_cross_context_transplants(field_name: str) -> None:
    expected = _binding()
    transplanted_binding = replace(
        expected,
        **{field_name: _digest(f"transplanted-{field_name}")},
    )
    transplanted = _verified(
        transplanted_binding,
        output_artifact_sha256=_digest(f"transplanted-{field_name}-output"),
    )
    gate = _gate(
        (transplanted,),
        **{field_name: getattr(expected, field_name)},
    )
    with pytest.raises(A2EvidenceError, match=field_name):
        require_gate_outcomes(gate, (transplanted,))


def test_attempt_manifest_rejects_lenient_budget_and_config_transplant() -> None:
    frozen_outcome = _verified()
    frozen_manifest = _attempt_manifest((frozen_outcome,))
    manifest_digest = attempt_manifest_sha256(frozen_manifest)
    lenient_binding = replace(
        frozen_outcome.binding,
        budget_profile_sha256=_digest("lenient-budget"),
        method_configuration_sha256=_digest("lenient-method-configuration"),
    )
    transplanted = replace(
        frozen_outcome,
        binding=lenient_binding,
        output_artifact_sha256=_digest("lenient-output"),
    )
    self_rehashed_gate = _gate(
        (transplanted,),
        attempt_manifest_sha256=manifest_digest,
    )
    with pytest.raises(A2EvidenceError, match="multiset: 1 missing, 1 extra"):
        require_gate_outcomes(
            self_rehashed_gate,
            (transplanted,),
            attempt_manifest=frozen_manifest,
            expected_attempt_manifest_sha256=manifest_digest,
        )


def test_generic_decoder_fails_closed_on_unknown_schema_or_kind() -> None:
    payload = _canonical_json(
        {
            "kind": "outcome",
            "schema": "waferqeq.unknown",
            "version": 1,
        }
    )
    with pytest.raises(A2EvidenceError, match="unknown A2 evidence"):
        decode_record_bytes(payload)

    parsed = json.loads(encode_outcome_record_bytes(_verified()))
    parsed["kind"] = "other"
    with pytest.raises(A2EvidenceError, match="unknown A2 evidence"):
        decode_record_bytes(_canonical_json(parsed))


def test_gate_schema_is_distinct_from_attempt_schema() -> None:
    assert GATE_SCHEMA != OUTCOME_SCHEMA
    assert GATE_SCHEMA != ATTEMPT_MANIFEST_SCHEMA
