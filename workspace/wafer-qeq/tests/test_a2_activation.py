from __future__ import annotations

from dataclasses import replace
import hashlib
import json
from pathlib import Path

import pytest

from waferqeq_compiler.a2_activation import (
    ACTIVE_STATUS,
    PROTOCOL_BINDING_DIGEST_PATHS,
    REQUIRED_BINDING_NAMES,
    A2ActivationError,
    A2ActivationTrustUnavailable,
    A2Authorization,
    ActivationBinding,
    ActivationClosure,
    SyntheticActivationValidation,
    activation_closure_record,
    activation_closure_sha256,
    authorize_a2_phase,
    encode_activation_closure_bytes,
    load_activation_closure,
    validate_synthetic_a2_activation_fixture,
)


ROOT = Path(__file__).resolve().parents[1]
PROTOCOL_PATH = ROOT / "docs/paper/a2-cmps-evaluation-protocol-v1-freeze-candidate.json"


def _digest(label: str) -> str:
    return hashlib.sha256(label.encode("ascii")).hexdigest()


def _artifact_payloads() -> dict[str, bytes]:
    return {
        name: f"synthetic-artifact-bytes::{name}".encode("ascii")
        for name in REQUIRED_BINDING_NAMES
    }


def _active_protocol(
    artifact_payloads: dict[str, bytes] | None = None,
) -> bytes:
    payloads = _artifact_payloads() if artifact_payloads is None else artifact_payloads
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
    for binding_name, (section, field) in PROTOCOL_BINDING_DIGEST_PATHS:
        record[section][field] = hashlib.sha256(payloads[binding_name]).hexdigest()
    record["activation_blockers"] = []
    return json.dumps(
        record,
        sort_keys=True,
        separators=(",", ":"),
        ensure_ascii=True,
        allow_nan=False,
    ).encode("ascii")


def _closure(
    protocol_payload: bytes,
    artifact_payloads: dict[str, bytes] | None = None,
) -> ActivationClosure:
    payloads = _artifact_payloads() if artifact_payloads is None else artifact_payloads
    resolved = {
        name: hashlib.sha256(payloads[name]).hexdigest()
        for name in REQUIRED_BINDING_NAMES
    }
    protocol_record = json.loads(protocol_payload)
    for binding_name, (section, field) in PROTOCOL_BINDING_DIGEST_PATHS:
        embedded = protocol_record.get(section, {}).get(field)
        if isinstance(embedded, str):
            resolved[binding_name] = embedded
    return ActivationClosure(
        activation_id="synthetic-activation-fixture",
        protocol_sha256=hashlib.sha256(protocol_payload).hexdigest(),
        activated_utc="2026-08-09T12:00:00Z",
        bindings=tuple(
            ActivationBinding(name, resolved[name]) for name in REQUIRED_BINDING_NAMES
        ),
    )


def _bindings(closure: ActivationClosure) -> dict[str, str]:
    return {item.name: item.sha256 for item in closure.bindings}


def test_current_freeze_candidate_allows_development_only() -> None:
    payload = PROTOCOL_PATH.read_bytes()
    authorization = authorize_a2_phase(
        cohort="development",
        protocol_payload=payload,
        closure=None,
        actual_bindings=None,
    )
    assert not authorization.confirmatory_eligible
    assert authorization.activation_closure_sha256 is None
    with pytest.raises(A2ActivationError, match="requires an activation"):
        authorize_a2_phase(
            cohort="validation",
            protocol_payload=payload,
            closure=None,
            actual_bindings=None,
        )
    with pytest.raises(A2ActivationError, match="requires an activation"):
        authorize_a2_phase(
            cohort="held-out",
            protocol_payload=payload,
            closure=None,
            actual_bindings=None,
        )


def test_inactive_protocol_cannot_be_upgraded_by_a_fake_closure() -> None:
    inactive = PROTOCOL_PATH.read_bytes()
    closure = _closure(inactive)
    with pytest.raises(A2ActivationError, match="protocol is inactive"):
        authorize_a2_phase(
            cohort="held-out",
            protocol_payload=inactive,
            closure=closure,
            actual_bindings=_bindings(closure),
        )


def test_status_flip_cannot_hide_unresolved_protocol_blockers() -> None:
    record = json.loads(PROTOCOL_PATH.read_text(encoding="utf-8"))
    record["document_status"] = ACTIVE_STATUS
    record["activation_contract"]["current_status"] = ACTIVE_STATUS
    unresolved = json.dumps(
        record,
        sort_keys=True,
        separators=(",", ":"),
        ensure_ascii=True,
    ).encode("ascii")
    closure = _closure(unresolved)
    with pytest.raises(A2ActivationError, match="unresolved blockers"):
        authorize_a2_phase(
            cohort="held-out",
            protocol_payload=unresolved,
            closure=closure,
            actual_bindings=_bindings(closure),
        )


def test_active_protocol_requires_resolved_counts_and_digests() -> None:
    active = json.loads(_active_protocol())
    active["cohort_contract"]["held_out_group_counts"] = {
        "adversarial": 7,
        "chemistry-derived": 8,
    }
    malformed = json.dumps(
        active,
        sort_keys=True,
        separators=(",", ":"),
        ensure_ascii=True,
    ).encode("ascii")
    closure = _closure(malformed)
    with pytest.raises(A2ActivationError, match="at least eight"):
        authorize_a2_phase(
            cohort="validation",
            protocol_payload=malformed,
            closure=closure,
            actual_bindings=_bindings(closure),
        )

    active = json.loads(_active_protocol())
    active["method_registry"]["registry_manifest_sha256"] = None
    malformed = json.dumps(
        active,
        sort_keys=True,
        separators=(",", ":"),
        ensure_ascii=True,
    ).encode("ascii")
    closure = _closure(malformed)
    with pytest.raises(A2ActivationError, match="lowercase SHA-256"):
        authorize_a2_phase(
            cohort="held-out",
            protocol_payload=malformed,
            closure=closure,
            actual_bindings=_bindings(closure),
        )


def test_protocol_top_level_is_closed_at_authorization_boundary() -> None:
    inactive = json.loads(PROTOCOL_PATH.read_text(encoding="utf-8"))
    inactive["unknown"] = True
    payload = json.dumps(
        inactive,
        sort_keys=True,
        separators=(",", ":"),
        ensure_ascii=True,
    ).encode("ascii")
    with pytest.raises(A2ActivationError, match="unknown=.*unknown"):
        authorize_a2_phase(
            cohort="development",
            protocol_payload=payload,
            closure=None,
            actual_bindings=None,
        )


@pytest.mark.parametrize("cohort", ["validation", "held-out"])
def test_caller_generated_closure_cannot_self_authorize(cohort: str) -> None:
    artifacts = _artifact_payloads()
    protocol = _active_protocol(artifacts)
    closure = _closure(protocol, artifacts)
    with pytest.raises(A2ActivationTrustUnavailable, match="no pinned trust root"):
        authorize_a2_phase(
            cohort=cohort,
            protocol_payload=protocol,
            closure=closure,
            actual_bindings=_bindings(closure),
        )


@pytest.mark.parametrize("cohort", ["validation", "held-out"])
def test_synthetic_byte_validation_is_explicitly_evidence_ineligible(
    cohort: str,
) -> None:
    artifacts = _artifact_payloads()
    protocol = _active_protocol(artifacts)
    closure = _closure(protocol, artifacts)
    result = validate_synthetic_a2_activation_fixture(
        cohort=cohort,
        protocol_payload=protocol,
        closure=closure,
        artifact_payloads=artifacts,
    )
    assert isinstance(result, SyntheticActivationValidation)
    assert not isinstance(result, A2Authorization)
    assert result.validation_status == "synthetic-structure-only"
    assert result.structural_validation_passed
    assert not result.confirmatory_eligible
    assert not result.evidence_eligible
    assert result.protocol_sha256 == closure.protocol_sha256
    assert result.activation_closure_sha256 == activation_closure_sha256(closure)


def test_synthetic_validation_hashes_bytes_instead_of_trusting_a_digest_map() -> None:
    artifacts = _artifact_payloads()
    protocol = _active_protocol(artifacts)
    closure = _closure(protocol, artifacts)
    artifacts[REQUIRED_BINDING_NAMES[0]] += b"-mutated"
    with pytest.raises(A2ActivationError, match="drifted"):
        validate_synthetic_a2_activation_fixture(
            cohort="validation",
            protocol_payload=protocol,
            closure=closure,
            artifact_payloads=artifacts,
        )


class _BytesSubclass(bytes):
    pass


def test_activation_payload_boundaries_reject_bytes_subclasses() -> None:
    artifacts = _artifact_payloads()
    protocol = _active_protocol(artifacts)
    closure = _closure(protocol, artifacts)

    with pytest.raises(TypeError, match="activation closure payload must be bytes"):
        load_activation_closure(
            _BytesSubclass(encode_activation_closure_bytes(closure))
        )
    with pytest.raises(TypeError, match="A2 protocol payload must be bytes"):
        authorize_a2_phase(
            cohort="development",
            protocol_payload=_BytesSubclass(protocol),
            closure=None,
            actual_bindings=None,
        )
    with pytest.raises(TypeError, match="A2 protocol payload must be bytes"):
        validate_synthetic_a2_activation_fixture(
            cohort="validation",
            protocol_payload=_BytesSubclass(protocol),
            closure=closure,
            artifact_payloads=artifacts,
        )

    artifacts[REQUIRED_BINDING_NAMES[0]] = _BytesSubclass(
        artifacts[REQUIRED_BINDING_NAMES[0]]
    )
    with pytest.raises(A2ActivationError, match="nonempty immutable bytes"):
        validate_synthetic_a2_activation_fixture(
            cohort="validation",
            protocol_payload=protocol,
            closure=closure,
            artifact_payloads=artifacts,
        )


def test_closure_record_and_synthetic_validation_reject_nested_mutation() -> None:
    artifacts = _artifact_payloads()
    protocol = _active_protocol(artifacts)
    closure = _closure(protocol, artifacts)
    object.__setattr__(closure.bindings[0], "sha256", "0" * 64)

    with pytest.raises(A2ActivationError, match="nonzero lowercase SHA-256"):
        activation_closure_record(closure)
    with pytest.raises(A2ActivationError, match="nonzero lowercase SHA-256"):
        validate_synthetic_a2_activation_fixture(
            cohort="validation",
            protocol_payload=protocol,
            closure=closure,
            artifact_payloads=artifacts,
        )

@pytest.mark.parametrize(
    "binding_name,_path",
    PROTOCOL_BINDING_DIGEST_PATHS,
)
def test_active_closure_must_match_each_embedded_protocol_digest(
    binding_name: str,
    _path: tuple[str, str],
) -> None:
    protocol = _active_protocol()
    closure = _closure(protocol)
    mismatched = tuple(
        ActivationBinding(
            item.name,
            _digest(f"mismatched-{item.name}")
            if item.name == binding_name
            else item.sha256,
        )
        for item in closure.bindings
    )
    drifted_closure = replace(closure, bindings=mismatched)
    with pytest.raises(A2ActivationError, match="embedded protocol digest"):
        authorize_a2_phase(
            cohort="held-out",
            protocol_payload=protocol,
            closure=drifted_closure,
            actual_bindings=_bindings(drifted_closure),
        )


def test_binding_drift_and_name_drift_fail_closed() -> None:
    protocol = _active_protocol()
    closure = _closure(protocol)
    drifted = _bindings(closure)
    drifted[REQUIRED_BINDING_NAMES[0]] = _digest("changed")
    with pytest.raises(A2ActivationError, match="drifted"):
        authorize_a2_phase(
            cohort="held-out",
            protocol_payload=protocol,
            closure=closure,
            actual_bindings=drifted,
        )
    missing = _bindings(closure)
    missing.pop(REQUIRED_BINDING_NAMES[0])
    with pytest.raises(A2ActivationError, match="names differ"):
        authorize_a2_phase(
            cohort="held-out",
            protocol_payload=protocol,
            closure=closure,
            actual_bindings=missing,
        )


def test_protocol_transplant_is_rejected() -> None:
    protocol = _active_protocol()
    closure = _closure(protocol)
    record = json.loads(protocol)
    record["claim_boundary"] += " mutated"
    mutated = json.dumps(
        record,
        sort_keys=True,
        separators=(",", ":"),
        ensure_ascii=True,
    ).encode("ascii")
    with pytest.raises(A2ActivationError, match="different protocol bytes"):
        authorize_a2_phase(
            cohort="held-out",
            protocol_payload=mutated,
            closure=closure,
            actual_bindings=_bindings(closure),
        )


def test_activation_closure_round_trip_is_canonical_and_content_addressed() -> None:
    closure = _closure(_active_protocol())
    payload = encode_activation_closure_bytes(closure)
    assert load_activation_closure(payload) == closure
    assert activation_closure_sha256(closure) == hashlib.sha256(payload).hexdigest()
    pretty = json.dumps(json.loads(payload), indent=2).encode("ascii")
    with pytest.raises(A2ActivationError, match="not canonical"):
        load_activation_closure(pretty)


def test_duplicate_unknown_and_missing_closure_fields_fail() -> None:
    closure = _closure(_active_protocol())
    payload = encode_activation_closure_bytes(closure)
    duplicate = payload.replace(
        b'"activation_id":',
        b'"activation_id":"duplicate","activation_id":',
        1,
    )
    with pytest.raises(A2ActivationError, match="duplicate"):
        load_activation_closure(duplicate)
    record = json.loads(payload)
    record["unknown"] = True
    with pytest.raises(A2ActivationError, match="unknown"):
        load_activation_closure(
            json.dumps(record, separators=(",", ":"), sort_keys=True).encode("ascii")
        )
    record = json.loads(payload)
    del record["bindings"]
    with pytest.raises(A2ActivationError, match="missing"):
        load_activation_closure(
            json.dumps(record, separators=(",", ":"), sort_keys=True).encode("ascii")
        )


def test_closure_requires_every_nonzero_binding_and_valid_timestamp() -> None:
    closure = _closure(_active_protocol())
    with pytest.raises(A2ActivationError, match="required closure"):
        replace(closure, bindings=closure.bindings[:-1])
    first = closure.bindings[0]
    with pytest.raises(A2ActivationError, match="nonzero"):
        replace(
            closure,
            bindings=(
                ActivationBinding(first.name, "0" * 64),
                *closure.bindings[1:],
            ),
        )
    with pytest.raises(A2ActivationError, match="UTC Z"):
        replace(closure, activated_utc="2026-08-09T12:00:00+00:00")


def test_bool_is_not_an_activation_or_protocol_version() -> None:
    closure = _closure(_active_protocol())
    with pytest.raises(A2ActivationError, match="activation version"):
        replace(closure, version=True)

    record = json.loads(_active_protocol())
    record["schema_version"] = True
    payload = json.dumps(
        record,
        sort_keys=True,
        separators=(",", ":"),
        ensure_ascii=True,
    ).encode("ascii")
    with pytest.raises(A2ActivationError, match="schema version"):
        authorize_a2_phase(
            cohort="development",
            protocol_payload=payload,
            closure=None,
            actual_bindings=None,
        )


def test_authorization_value_cannot_be_forged_for_confirmatory_cohort() -> None:
    protocol_digest = hashlib.sha256(_active_protocol()).hexdigest()
    with pytest.raises(A2ActivationError, match="development only"):
        A2Authorization(
            cohort="held-out",
            protocol_sha256=protocol_digest,
            activation_closure_sha256=_digest("forged-closure"),
        )
    with pytest.raises(TypeError, match="confirmatory_eligible"):
        A2Authorization(
            cohort="development",
            protocol_sha256=protocol_digest,
            activation_closure_sha256=None,
            confirmatory_eligible=True,
        )


def test_self_authored_external_receipt_bytes_remain_synthetic_only() -> None:
    artifacts = _artifact_payloads()
    artifacts["external-activation-receipt"] = (
        b'{"issuer":"caller","signature":"caller-generated"}'
    )
    protocol = _active_protocol(artifacts)
    closure = _closure(protocol, artifacts)

    result = validate_synthetic_a2_activation_fixture(
        cohort="held-out",
        protocol_payload=protocol,
        closure=closure,
        artifact_payloads=artifacts,
    )
    assert not result.evidence_eligible
    with pytest.raises(A2ActivationTrustUnavailable, match="verified external"):
        authorize_a2_phase(
            cohort="held-out",
            protocol_payload=protocol,
            closure=closure,
            actual_bindings=_bindings(closure),
        )
