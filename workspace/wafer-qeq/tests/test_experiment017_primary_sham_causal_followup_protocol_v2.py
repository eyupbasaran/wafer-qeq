"""Tests for the privacy-refrozen Experiment 017 causal protocol v2."""

from __future__ import annotations

import ast
from collections.abc import Iterator
import hashlib
import json
from pathlib import Path
import shutil
from typing import Any, Callable

import pytest

from tools import (
    build_experiment017_primary_sham_causal_followup_protocol_v2 as builder,
)
from tools import (
    verify_experiment017_primary_sham_causal_followup_protocol_v2 as verifier,
)


ROOT = Path(__file__).resolve().parents[1]
EXPERIMENT = ROOT / "experiments" / "017_a2_critical_pair_development"
V1_PROTOCOL_PATH = EXPERIMENT / "primary_sham_causal_followup_protocol_v1.json"
V2_PROTOCOL_PATH = EXPERIMENT / "primary_sham_causal_followup_protocol_v2.json"
V2_RECEIPT_PATH = (
    EXPERIMENT / "primary_sham_causal_followup_protocol_verification_v2.json"
)
V1_SOURCE_HASHES = {
    ROOT / "tools/build_experiment017_primary_sham_causal_followup_protocol_v1.py": (
        "be82fce7d1078a222176080a5619a4344cfdce209461eff1adf3bd6f5a09946e"
    ),
    ROOT / "tools/verify_experiment017_primary_sham_causal_followup_protocol_v1.py": (
        "25ad8486ed5fae4b61c33b848c2b5df4066975952baf1e1f0197f9feeca0bad7"
    ),
    ROOT / "tests/test_experiment017_primary_sham_causal_followup_protocol.py": (
        "6795b8cbff35fa8e9790569ebe46e0b37260f617d147a28f31abfbce2d5f59a2"
    ),
}
V1_PROTOCOL_FILE_SHA256 = (
    "709cebf2c09dbc6ed1770775a640d672033b561e1d6a959b2ff25d382ec1c203"
)
V1_PROTOCOL_SHA256 = "53056253217f70bc31e3141ab705bdaaafcac7ecefe96d549e3bf3458944b34e"
V2_PROTOCOL_FILE_SHA256 = (
    "93b3ee8bed195de057fdcca825bc57d409cf0e687c26630c7ee120d11a9b91a7"
)
V2_PROTOCOL_SHA256 = "3360c294fed20912be6588bcc1e8793a2aeefbe6c7a61f8de8a708a7385fe47f"
V2_RECEIPT_FILE_SHA256 = (
    "ab95aca4cd211906a3afae074596fd69c83cb2ad15247b7a3b0a28a74d9dd656"
)
V2_RECEIPT_RECORD_SHA256 = (
    "85286f1922b740c26d5584969a85fc13ead928b9ce431a3c78e54154a9a31835"
)
PLAN_HASHES = {
    "restricted_four_state_sham": (
        "7fd15b808fbd3e1faa9c3735a49a33d67046b3e0c41b7d247fb1fd39b6e1a9f3"
    ),
    "masked_main_vs_sham_optimizer_intervention": (
        "fa5f65e4025f6f628b69c4aead0e170b44dd0dc19ecc9c9f8b6d51cac862a251"
    ),
    "legacy_main_optimizer_comparator": (
        "1ed6774128e70a6f1d1ed776e31156dd3d7ab5f0f39291c8a8f653972d3c57ab"
    ),
}
CURRENT_PLAN_SHA256 = "e419429df14566c71451ab321882fad69d4da93f5a1c6aaf9731da739084ce00"


def _sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _disclosure_bytes() -> bytes:
    record = verifier._expected_disclosure_record()
    envelope = {
        "record": record,
        "record_sha256": verifier.sha256_record(record),
        "record_sha256_scope": verifier.ENVELOPE_SCOPE,
    }
    raw = verifier.canonical_json_bytes(envelope) + b"\n"
    assert len(raw) == 6012
    assert hashlib.sha256(raw).hexdigest() == builder.DISCLOSURE_FILE_SHA256
    assert envelope["record_sha256"] == builder.DISCLOSURE_RECORD_SHA256
    return raw


def _copy_safe_inputs(root: Path) -> None:
    for relative in (
        builder.MANIFEST_RELATIVE_PATH,
        builder.ANALYSIS_RELATIVE_PATH,
        builder.CUSTODY_RELATIVE_PATH,
        builder.EXECUTION_POLICY_RELATIVE_PATH,
    ):
        source = ROOT.joinpath(*relative.parts)
        target = root.joinpath(*relative.parts)
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(source, target)
    disclosure = root.joinpath(*builder.DISCLOSURE_RELATIVE_PATH.parts)
    disclosure.parent.mkdir(parents=True, exist_ok=True)
    disclosure.write_bytes(_disclosure_bytes())


def _builder_layout(root: Path) -> builder.ProtocolBuildLayout:
    return builder.ProtocolBuildLayout(root=root.resolve())


def _verifier_layout(root: Path) -> verifier.ProtocolVerificationLayout:
    return verifier.ProtocolVerificationLayout(root=root.resolve())


@pytest.fixture(scope="module")
def isolated_root(tmp_path_factory: pytest.TempPathFactory) -> Path:
    root = tmp_path_factory.mktemp("experiment017-protocol-v2-layout").resolve()
    _copy_safe_inputs(root)
    protocol = builder.build_protocol_candidate_bytes(_builder_layout(root))
    path = root.joinpath(*verifier.PROTOCOL_RELATIVE_PATH.parts)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(protocol)
    return root


@pytest.fixture(scope="module")
def protocol_bytes(isolated_root: Path) -> bytes:
    return isolated_root.joinpath(*verifier.PROTOCOL_RELATIVE_PATH.parts).read_bytes()


def _clone_layout(source: Path, target: Path) -> Path:
    shutil.copytree(source, target)
    return target.resolve()


def _tampered_disclosure(
    raw: bytes,
    mutation: Callable[[dict[str, Any]], None],
) -> tuple[bytes, str]:
    envelope = json.loads(raw)
    mutation(envelope["record"])
    envelope["record_sha256"] = verifier.sha256_record(envelope["record"])
    result = verifier.canonical_json_bytes(envelope) + b"\n"
    return result, envelope["record_sha256"]


def _json_leaves(
    value: Any,
    field: str | None = None,
) -> Iterator[tuple[str | None, object]]:
    if isinstance(value, dict):
        for key, child in value.items():
            yield from _json_leaves(child, str(key))
    elif isinstance(value, list):
        for child in value:
            yield from _json_leaves(child, field)
    else:
        yield field, value


def _is_private_local_absolute_path(value: str) -> bool:
    normalized = value.replace("\\", "/")
    has_windows_drive = (
        len(normalized) >= 3
        and normalized[0].isalpha()
        and normalized[1] == ":"
        and normalized[2] == "/"
    )
    return (
        has_windows_drive
        or normalized.startswith("~/")
        or normalized.startswith("/home/")
        or normalized.startswith("/users/")
    )


def test_v1_sources_and_artifacts_remain_exact() -> None:
    for path, expected in V1_SOURCE_HASHES.items():
        assert _sha256(path) == expected
    v1 = json.loads(V1_PROTOCOL_PATH.read_bytes())
    assert _sha256(V1_PROTOCOL_PATH) == V1_PROTOCOL_FILE_SHA256
    assert v1["protocol_sha256"] == V1_PROTOCOL_SHA256


def test_production_v2_artifacts_are_not_retained() -> None:
    assert not V2_PROTOCOL_PATH.exists()
    assert not V2_RECEIPT_PATH.exists()


def test_builder_candidate_is_deterministic_and_exact(
    isolated_root: Path,
    protocol_bytes: bytes,
) -> None:
    first = builder.build_protocol_candidate_bytes(_builder_layout(isolated_root))
    second = builder.build_protocol_candidate_bytes(_builder_layout(isolated_root))
    assert first == second == protocol_bytes
    assert len(first) == 4_900_210
    assert hashlib.sha256(first).hexdigest() == V2_PROTOCOL_FILE_SHA256
    envelope = json.loads(first)
    assert envelope["protocol_sha256"] == V2_PROTOCOL_SHA256
    assert builder.sha256_record(envelope["protocol"]) == V2_PROTOCOL_SHA256
    assert envelope["protocol"]["version"] == 2


def test_all_scientific_plans_are_recursively_identical_to_v1(
    protocol_bytes: bytes,
) -> None:
    v1 = json.loads(V1_PROTOCOL_PATH.read_bytes())["protocol"]
    v2 = json.loads(protocol_bytes)["protocol"]
    assert v2["designs"] == v1["designs"]
    assert v2["strata"] == v1["strata"]
    assert v2["objective_and_endpoints"] == v1["objective_and_endpoints"]
    assert v2["predictions_and_estimands"] == v1["predictions_and_estimands"]
    for name, expected in PLAN_HASHES.items():
        assert v2["designs"][name]["plan_sha256"] == expected
        assert v2["designs"][name]["version"] == 1
    assert v2["bindings"]["current_sham_enabled_plan_sha256"] == CURRENT_PLAN_SHA256


def test_amendment_and_inherited_operator_declaration_are_explicit(
    protocol_bytes: bytes,
) -> None:
    protocol = json.loads(protocol_bytes)["protocol"]
    amendment = protocol["amendment"]
    assert amendment["scope"] == "custody-privacy-only-no-scientific-design-change"
    assert amendment["scientific_commitments_changed"] is False
    assert amendment["predecessor_protocol_file_sha256"] == V1_PROTOCOL_FILE_SHA256
    assert amendment["predecessor_protocol_sha256"] == V1_PROTOCOL_SHA256
    custody = protocol["custody_disclosure"]
    assert (
        custody["scientific_outcome_values_inspected_before_protocol_freeze"] is False
    )
    provenance = custody[
        "scientific_outcome_values_inspected_before_protocol_freeze_provenance"
    ]
    assert provenance["evidence_class"] == (
        "inherited-operator-declaration-from-v1-protocol-not-proven-by-"
        "disclosure-or-lifecycle-receipts"
    )
    assert custody["strict_external_preregistration_claim_allowed"] is False


def test_protocol_contains_only_compact_sanitized_disclosure_binding(
    protocol_bytes: bytes,
) -> None:
    protocol = json.loads(protocol_bytes)["protocol"]
    retained = protocol["custody_disclosure"]["prior_retained_campaign_a"]
    assert retained == {
        "custody_source": "sanitized-derived-disclosure-v1",
        "disclosure_file_byte_count": 6012,
        "disclosure_file_sha256": builder.DISCLOSURE_FILE_SHA256,
        "disclosure_path": builder.DISCLOSURE_RELATIVE_PATH.as_posix(),
        "disclosure_record_sha256": builder.DISCLOSURE_RECORD_SHA256,
        "disclosure_schema": builder.DISCLOSURE_SCHEMA,
        "disclosure_status": builder.DISCLOSURE_STATUS,
        "disclosure_version": 1,
        "raw_lifecycle_receipts_read_by_v2_builder": False,
        "raw_outcome_shards_read_by_v2_builder": False,
        "redaction_pointer_count": 13,
    }
    private_metadata_fields = {
        "cwd",
        "interpreter_path",
        "owner_name",
        "owner_profile",
        "pid",
        "process_id",
        "python_executable",
        "timezone",
        "working_directory",
    }
    for field, value in _json_leaves(protocol):
        assert field not in private_metadata_fields
        if (
            field is not None
            and (field == "path" or field.endswith("_path"))
            and isinstance(value, str)
        ):
            assert not _is_private_local_absolute_path(value)


def test_verification_candidate_is_deterministic_and_exact(
    isolated_root: Path,
) -> None:
    first = verifier.build_verification_candidate_bytes(_verifier_layout(isolated_root))
    second = verifier.build_verification_candidate_bytes(
        _verifier_layout(isolated_root)
    )
    assert first == second
    assert len(first) == 2847
    assert hashlib.sha256(first).hexdigest() == V2_RECEIPT_FILE_SHA256
    envelope = json.loads(first)
    assert envelope["record_sha256"] == V2_RECEIPT_RECORD_SHA256
    assert envelope["record"]["version"] == 2
    checks = envelope["record"]["checks"]
    assert checks["campaign_a_raw_lifecycle_receipts_read"] is False
    assert checks["campaign_a_raw_outcome_shards_read"] is False
    assert checks["no_optimizer_or_solver_executed"] is True
    custody = envelope["record"]["campaign_a_custody"]
    assert custody["raw_lifecycle_receipt_read_count"] == 0
    assert custody["raw_outcome_shard_read_count"] == 0
    assert custody["redaction_pointer_count"] == 13


def test_builder_read_trace_is_exactly_the_five_safe_inputs(
    isolated_root: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    observed: list[Path] = []
    original = Path.read_bytes

    def traced(path: Path) -> bytes:
        observed.append(path.resolve(strict=False))
        return original(path)

    monkeypatch.setattr(Path, "read_bytes", traced)
    builder.build_protocol_candidate_bytes(_builder_layout(isolated_root))
    expected = {
        isolated_root.joinpath(*relative.parts).resolve()
        for relative in (
            builder.MANIFEST_RELATIVE_PATH,
            builder.ANALYSIS_RELATIVE_PATH,
            builder.CUSTODY_RELATIVE_PATH,
            builder.EXECUTION_POLICY_RELATIVE_PATH,
            builder.DISCLOSURE_RELATIVE_PATH,
        )
    }
    assert set(observed) == expected
    assert all("diagnostics" not in path.parts for path in observed)
    assert all("shards" not in path.parts for path in observed)


def test_verifier_read_trace_is_exactly_the_six_safe_inputs(
    isolated_root: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    observed: list[Path] = []
    original = Path.read_bytes

    def traced(path: Path) -> bytes:
        observed.append(path.resolve(strict=False))
        return original(path)

    monkeypatch.setattr(Path, "read_bytes", traced)
    verifier.build_verification_candidate_bytes(_verifier_layout(isolated_root))
    expected = {
        isolated_root.joinpath(*relative.parts).resolve()
        for relative in (
            verifier.PROTOCOL_RELATIVE_PATH,
            verifier.MANIFEST_RELATIVE_PATH,
            verifier.ANALYSIS_RELATIVE_PATH,
            verifier.CUSTODY_RELATIVE_PATH,
            verifier.EXECUTION_POLICY_RELATIVE_PATH,
            verifier.DISCLOSURE_RELATIVE_PATH,
        )
    }
    assert set(observed) == expected
    assert all("diagnostics" not in path.parts for path in observed)
    assert all("shards" not in path.parts for path in observed)


@pytest.mark.parametrize(
    "mutation",
    [
        lambda record: record["claim_boundary"].__setitem__("causal_evidence", True),
        lambda record: record["concurrency_and_timing"].__setitem__(
            "administrative_timing_eligible", True
        ),
        lambda record: record["historical_receipt_identities"][0].__setitem__(
            "byte_count", 4512
        ),
        lambda record: record["lifecycle_linkage"].__setitem__("sequence", 1),
        lambda record: record["prior_exposure"].__setitem__(
            "known_prior_sham_enabled_cell_execution_count", 10
        ),
        lambda record: record["redaction_manifest"]["pointers"].pop(),
    ],
    ids=(
        "claim-boundary",
        "timing",
        "receipt-identity",
        "lifecycle-linkage",
        "prior-exposure",
        "redaction-manifest",
    ),
)
def test_verifier_rejects_every_tampered_projection_class_even_with_rehashed_envelope(
    isolated_root: Path,
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    mutation: Callable[[dict[str, Any]], None],
) -> None:
    root = _clone_layout(isolated_root, tmp_path / "tampered-layout")
    path = root.joinpath(*verifier.DISCLOSURE_RELATIVE_PATH.parts)
    tampered, record_sha256 = _tampered_disclosure(path.read_bytes(), mutation)
    path.write_bytes(tampered)
    monkeypatch.setattr(
        verifier,
        "DISCLOSURE_FILE_SHA256",
        hashlib.sha256(tampered).hexdigest(),
    )
    monkeypatch.setattr(verifier, "DISCLOSURE_RECORD_SHA256", record_sha256)
    with pytest.raises(
        verifier.ProtocolVerificationError,
        match="full frozen safe projection",
    ):
        verifier.verify_protocol(_verifier_layout(root))


def test_builder_rejects_any_disclosure_byte_change(
    isolated_root: Path,
    tmp_path: Path,
) -> None:
    root = _clone_layout(isolated_root, tmp_path / "builder-tamper")
    path = root.joinpath(*builder.DISCLOSURE_RELATIVE_PATH.parts)
    raw = bytearray(path.read_bytes())
    raw[-2] = ord("0") if raw[-2] != ord("0") else ord("1")
    path.write_bytes(bytes(raw))
    with pytest.raises(builder.ProtocolBuildError, match="digest changed"):
        builder.build_protocol(_builder_layout(root))


def test_disclosure_symlink_fails_closed(
    isolated_root: Path,
    tmp_path: Path,
) -> None:
    root = _clone_layout(isolated_root, tmp_path / "symlink-layout")
    path = root.joinpath(*builder.DISCLOSURE_RELATIVE_PATH.parts)
    target = tmp_path / "outside-disclosure.json"
    target.write_bytes(path.read_bytes())
    path.unlink()
    try:
        path.symlink_to(target)
    except OSError:
        pytest.skip("symlink creation is not available")
    with pytest.raises(builder.ProtocolBuildError, match="regular file"):
        builder.build_protocol(_builder_layout(root))
    with pytest.raises(verifier.ProtocolVerificationError, match="regular file"):
        verifier.verify_protocol(_verifier_layout(root))


def test_candidate_operations_create_no_files_and_import_no_outcome_code(
    isolated_root: Path,
) -> None:
    before = {
        path.relative_to(isolated_root).as_posix()
        for path in isolated_root.rglob("*")
        if path.is_file() or path.is_symlink()
    }
    builder.build_protocol_candidate_bytes(_builder_layout(isolated_root))
    verifier.build_verification_candidate_bytes(_verifier_layout(isolated_root))
    after = {
        path.relative_to(isolated_root).as_posix()
        for path in isolated_root.rglob("*")
        if path.is_file() or path.is_symlink()
    }
    assert after == before
    for source in (
        Path(builder.__file__).read_text(encoding="utf-8"),
        Path(verifier.__file__).read_text(encoding="utf-8"),
    ):
        tree = ast.parse(source)
        imports = {
            node.module or ""
            for node in ast.walk(tree)
            if isinstance(node, ast.ImportFrom)
        }
        imports.update(
            alias.name
            for node in ast.walk(tree)
            if isinstance(node, ast.Import)
            for alias in node.names
        )
        assert not any(
            fragment in imported
            for imported in imports
            for fragment in (
                "run_experiment017",
                "optimizer",
                "solver",
                "campaign_a_administrative_custody_disclosure",
                "primary_sham_causal_followup_protocol_v1",
            )
        )


def test_source_text_has_no_private_history_or_raw_paths() -> None:
    for path in (Path(builder.__file__), Path(verifier.__file__)):
        tree = ast.parse(path.read_text(encoding="utf-8"))
        string_literals = (
            node.value
            for node in ast.walk(tree)
            if isinstance(node, ast.Constant) and isinstance(node.value, str)
        )
        assert not any(
            _is_private_local_absolute_path(value) for value in string_literals
        )
