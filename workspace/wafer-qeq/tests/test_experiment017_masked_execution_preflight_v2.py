"""Tests for the privacy-safe Experiment 017 masked preflight v2."""

from __future__ import annotations

from collections.abc import Iterator
import hashlib
import json
from pathlib import Path, PurePosixPath
import shutil
from typing import Any

import pytest

from tools import (
    build_experiment017_primary_sham_causal_followup_protocol_v2 as protocol_builder,
)
from tools import verify_experiment017_masked_execution_preflight_v2 as preflight
from tools import (
    verify_experiment017_primary_sham_causal_followup_protocol_v2 as protocol_verifier,
)


ROOT = Path(__file__).resolve().parents[1]
EXPERIMENT = ROOT / "experiments" / "017_a2_critical_pair_development"
EXPECTED_SOURCE_FILE_COUNT = 65
V1_HASHES = {
    ROOT / "tools/build_experiment017_primary_sham_causal_followup_protocol_v1.py": (
        "be82fce7d1078a222176080a5619a4344cfdce209461eff1adf3bd6f5a09946e"
    ),
    ROOT / "tools/run_experiment017_primary_sham_causal_followups.py": (
        "34616c0f71718b1bffe3625c485a34544a9762324eee5bce25afa95da127e4cf"
    ),
    ROOT / "tools/verify_experiment017_masked_execution_preflight_v1.py": (
        "bae28de30b519c654edd67dd57b0ebc72698c9ccd72efe769d3f9422ac892e07"
    ),
    ROOT / "tools/verify_experiment017_primary_sham_causal_followup_protocol_v1.py": (
        "25ad8486ed5fae4b61c33b848c2b5df4066975952baf1e1f0197f9feeca0bad7"
    ),
    EXPERIMENT / "primary_sham_causal_followup_protocol_v1.json": (
        "709cebf2c09dbc6ed1770775a640d672033b561e1d6a959b2ff25d382ec1c203"
    ),
    EXPERIMENT / "primary_sham_causal_followup_protocol_verification_v1.json": (
        "f511cedccd7fd45a62c2b6f76d65dc8f52e66d4304b2199e1bd428508d883d9b"
    ),
    EXPERIMENT / "primary_sham_masked_execution_preflight_v1.json": (
        "b39552474c1b0e72776b3f8265addb37522235a8e305d71b2e56a165f860b211"
    ),
}
PRIVATE_EXACT_PATHS = frozenset(
    {
        "experiments/017_a2_critical_pair_development/primary_sham_causal_followup_protocol_v1.json",
        "tools/build_experiment017_primary_sham_causal_followup_protocol_v1.py",
        "tools/verify_experiment017_primary_sham_causal_followup_protocol_v1.py",
        "experiments/017_a2_critical_pair_development/hardware_contract_closure_plan_v1.json",
        "docs/hardware/EXPERIMENT017_SIMULATOR_TO_WSE3_LADDER_2026-07-27.md",
        "docs/paper/EXPERIMENT017_PRIMARY_SHAM_CAUSAL_FOLLOWUP_ROADMAP_V1_2026-07-27.md",
        "experiments/009_exact_schedule_oracle/evidence/m4-fixed-tree-19/controller.json",
    }
)
ARTIFACT_CASES = (
    ("disclosure", preflight.DISCLOSURE_RELATIVE_PATH),
    ("protocol-v2", preflight.PROTOCOL_RELATIVE_PATH),
    ("protocol-v2-receipt", preflight.PROTOCOL_RECEIPT_RELATIVE_PATH),
)


def _sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _disclosure_bytes() -> bytes:
    record = protocol_verifier._expected_disclosure_record()
    envelope = {
        "record": record,
        "record_sha256": protocol_verifier.sha256_record(record),
        "record_sha256_scope": protocol_verifier.ENVELOPE_SCOPE,
    }
    raw = protocol_verifier.canonical_json_bytes(envelope) + b"\n"
    assert len(raw) == 6012
    assert hashlib.sha256(raw).hexdigest() == preflight.DISCLOSURE_FILE_SHA256
    assert envelope["record_sha256"] == preflight.DISCLOSURE_RECORD_SHA256
    return raw


def _copy_protocol_inputs(root: Path) -> None:
    for relative in (
        protocol_builder.MANIFEST_RELATIVE_PATH,
        protocol_builder.ANALYSIS_RELATIVE_PATH,
        protocol_builder.CUSTODY_RELATIVE_PATH,
        protocol_builder.EXECUTION_POLICY_RELATIVE_PATH,
    ):
        source = ROOT.joinpath(*relative.parts)
        target = root.joinpath(*relative.parts)
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(source, target)
    disclosure = root.joinpath(*preflight.DISCLOSURE_RELATIVE_PATH.parts)
    disclosure.parent.mkdir(parents=True, exist_ok=True)
    disclosure.write_bytes(_disclosure_bytes())


def _layout(root: Path) -> preflight.PreflightLayout:
    return preflight.PreflightLayout(ROOT.resolve(), root.resolve())


@pytest.fixture(scope="module")
def isolated_layout(
    tmp_path_factory: pytest.TempPathFactory,
) -> preflight.PreflightLayout:
    root = tmp_path_factory.mktemp("experiment017-preflight-v2").resolve()
    _copy_protocol_inputs(root)
    protocol_path = root.joinpath(*preflight.PROTOCOL_RELATIVE_PATH.parts)
    protocol_path.parent.mkdir(parents=True, exist_ok=True)
    protocol_path.write_bytes(
        protocol_builder.build_protocol_candidate_bytes(
            protocol_builder.ProtocolBuildLayout(root=root)
        )
    )
    receipt_path = root.joinpath(*preflight.PROTOCOL_RECEIPT_RELATIVE_PATH.parts)
    receipt_path.write_bytes(
        protocol_verifier.build_verification_candidate_bytes(
            protocol_verifier.ProtocolVerificationLayout(root=root)
        )
    )
    return _layout(root)


@pytest.fixture(scope="module")
def candidate_bytes(isolated_layout: preflight.PreflightLayout) -> bytes:
    return preflight.build_preflight_candidate_bytes(isolated_layout)


def _clone_layout(
    source: preflight.PreflightLayout, target: Path
) -> preflight.PreflightLayout:
    shutil.copytree(source.artifact_root, target)
    return _layout(target)


def _artifact(layout: preflight.PreflightLayout, relative: PurePosixPath) -> Path:
    return layout.artifact_root.joinpath(*relative.parts)


def _relative(path: Path, layout: preflight.PreflightLayout) -> str:
    resolved = path.resolve(strict=True)
    for root in (layout.artifact_root, layout.repository_root):
        try:
            return resolved.relative_to(root).as_posix()
        except ValueError:
            pass
    raise AssertionError(f"source escaped both fixed roots: {path}")


def _leaves(value: Any) -> Iterator[object]:
    if isinstance(value, dict):
        for child in value.values():
            yield from _leaves(child)
    elif isinstance(value, list):
        for child in value:
            yield from _leaves(child)
    else:
        yield value


def _private_absolute(value: str) -> bool:
    normalized = value.replace("\\", "/").lower()
    drive = len(normalized) >= 3 and normalized[0].isalpha() and normalized[1:3] == ":/"
    return drive or normalized.startswith(("~/", "/home/", "/users/"))


def _rewrite(path: Path, envelope: dict[str, Any]) -> bytes:
    raw = preflight.canonical_json_bytes(envelope) + b"\n"
    path.write_bytes(raw)
    return raw


def test_relevant_v1_sources_and_artifacts_remain_exact() -> None:
    for path, expected in V1_HASHES.items():
        assert _sha256(path) == expected


def test_candidate_is_deterministic_canonical_and_self_consistent(
    isolated_layout: preflight.PreflightLayout,
    candidate_bytes: bytes,
) -> None:
    assert preflight.build_preflight_candidate_bytes(isolated_layout) == candidate_bytes
    assert candidate_bytes.endswith(b"\n")
    assert not candidate_bytes.endswith(b"\n\n")
    envelope = json.loads(candidate_bytes)
    assert preflight.canonical_json_bytes(envelope) + b"\n" == candidate_bytes
    assert envelope["record_sha256"] == preflight.sha256_record(envelope["record"])
    assert envelope["record_sha256_scope"] == (
        "sha256-of-canonical-ascii-json-of-record-field-v1"
    )
    assert envelope["record"]["schema"] == preflight.RECEIPT_SCHEMA
    assert envelope["record"]["version"] == 2


def test_exact_65_file_closure_reconstructs_from_current_bytes(
    isolated_layout: preflight.PreflightLayout,
    candidate_bytes: bytes,
) -> None:
    binding = json.loads(candidate_bytes)["record"]["source_binding"]
    paths = preflight.preflight_source_paths(isolated_layout)
    expected = [
        {
            "byte_count": path.stat().st_size,
            "path": _relative(path, isolated_layout),
            "sha256": _sha256(path),
        }
        for path in paths
    ]
    assert len(paths) == EXPECTED_SOURCE_FILE_COUNT
    assert binding["file_count"] == EXPECTED_SOURCE_FILE_COUNT
    assert binding["files"] == expected
    observed = [item["path"] for item in binding["files"]]
    assert observed == sorted(observed)
    assert len(set(observed)) == EXPECTED_SOURCE_FILE_COUNT
    assert binding["primary_execution_source_file_count"] == len(
        preflight.primary_execution_source_paths(isolated_layout)
    )
    digest_payload = {
        "files": binding["files"],
        "schema": binding["schema"],
        "version": binding["version"],
    }
    assert binding["source_binding_sha256"] == preflight.sha256_record(digest_payload)


def test_exact_protocol_receipt_and_disclosure_bindings(candidate_bytes: bytes) -> None:
    record = json.loads(candidate_bytes)["record"]
    assert record["protocol"] == {
        "file_sha256": preflight.PROTOCOL_FILE_SHA256,
        "receipt_file_sha256": preflight.PROTOCOL_RECEIPT_FILE_SHA256,
        "sha256": preflight.PROTOCOL_SHA256,
        "verifier_source_sha256": preflight.PROTOCOL_VERIFIER_SOURCE_SHA256,
    }
    assert record["campaign_a_custody"] == {
        "disclosure_file_sha256": preflight.DISCLOSURE_FILE_SHA256,
        "disclosure_record_sha256": preflight.DISCLOSURE_RECORD_SHA256,
        "raw_lifecycle_receipt_read_count": 0,
        "raw_outcome_shard_read_count": 0,
        "redaction_pointer_count": 13,
        "sanitized_disclosure_verified": True,
        "scientific_outcome_inspection_declaration_evidence_class": (
            "inherited-operator-declaration-from-v1-protocol-not-proven-by-"
            "disclosure-or-lifecycle-receipts"
        ),
    }
    files = {item["path"]: item for item in record["source_binding"]["files"]}
    expected = {
        preflight.DISCLOSURE_RELATIVE_PATH.as_posix(): preflight.DISCLOSURE_FILE_SHA256,
        preflight.PROTOCOL_RELATIVE_PATH.as_posix(): preflight.PROTOCOL_FILE_SHA256,
        preflight.PROTOCOL_RECEIPT_RELATIVE_PATH.as_posix(): preflight.PROTOCOL_RECEIPT_FILE_SHA256,
        preflight.PROTOCOL_VERIFIER_PATH.relative_to(
            ROOT
        ).as_posix(): preflight.PROTOCOL_VERIFIER_SOURCE_SHA256,
    }
    for path, digest in expected.items():
        assert files[path]["sha256"] == digest


def test_receipt_has_zero_outcomes_and_exact_denominators(
    candidate_bytes: bytes,
) -> None:
    record = json.loads(candidate_bytes)["record"]
    assert record["execution_census"] == {
        "certifier_invocation_count": 0,
        "frozen_masked_outcome_count": 0,
        "gate_evaluation_count": 0,
        "gate_instantiation_count": 0,
        "masked_producer_invocation_count": 0,
        "solver_invocation_count": 0,
    }
    adapter = record["adapter"]
    assert adapter["cell_count"] == 1120
    assert adapter["condition_counts"] == {"main-A0": 560, "sham-S0": 560}
    assert adapter["move_arm_counts"] == {"A1": 560, "A2": 560}
    assert len(adapter["ordered_spec_template_hashes"]) == 1120
    checks = record["checks"]
    assert checks["all_1120_frozen_cells_adapted"] is True
    assert checks["no_raw_campaign_a_receipt_or_shard_read"] is True
    assert checks["no_gate_instantiated_or_evaluated"] is True
    assert checks["no_masked_producer_or_certifier_imported_or_called"] is True
    assert checks["no_solver_directly_imported_or_called"] is True
    assert not any(record["nonclaims"].values())


def test_closure_and_receipt_contain_no_private_paths(candidate_bytes: bytes) -> None:
    envelope = json.loads(candidate_bytes)
    paths = [item["path"] for item in envelope["record"]["source_binding"]["files"]]
    private_prefix = (
        "diagnostics/experiment017-primary-sham-local-windows-campaign-a-v1/"
    )
    assert not any(path.startswith(private_prefix) for path in paths)
    assert not (set(paths) & PRIVATE_EXACT_PATHS)
    assert not any(
        part in {"diagnostics", "shards"}
        for path in paths
        for part in PurePosixPath(path).parts
    )
    assert all(not _private_absolute(path) for path in paths)
    strings = (value for value in _leaves(envelope) if isinstance(value, str))
    assert not any(_private_absolute(value) for value in strings)


def test_candidate_is_stdout_only_and_retain_flag_is_rejected(
    isolated_layout: preflight.PreflightLayout,
    capsys: pytest.CaptureFixture[str],
) -> None:
    assert not hasattr(preflight, "retain_preflight_candidate")
    production = preflight.DEFAULT_RECEIPT_PATH
    isolated = _artifact(isolated_layout, preflight.DEFAULT_RECEIPT_RELATIVE_PATH)
    assert not production.exists()
    assert not isolated.exists()
    before = {
        path.relative_to(isolated_layout.artifact_root)
        for path in isolated_layout.artifact_root.rglob("*")
    }
    preflight.build_preflight_candidate_bytes(isolated_layout)
    after = {
        path.relative_to(isolated_layout.artifact_root)
        for path in isolated_layout.artifact_root.rglob("*")
    }
    assert after == before
    with pytest.raises(SystemExit) as raised:
        preflight.main(["--retain"])
    assert raised.value.code == 2
    assert "unrecognized arguments: --retain" in capsys.readouterr().err
    assert not production.exists()
    assert not isolated.exists()


@pytest.mark.parametrize(
    ("name", "relative"), ARTIFACT_CASES, ids=[x[0] for x in ARTIFACT_CASES]
)
def test_missing_frozen_artifact_fails_closed(
    isolated_layout: preflight.PreflightLayout,
    tmp_path: Path,
    name: str,
    relative: PurePosixPath,
) -> None:
    layout = _clone_layout(isolated_layout, tmp_path / f"missing-{name}")
    _artifact(layout, relative).unlink()
    with pytest.raises(
        preflight.MaskedExecutionPreflightError, match="regular nonsymlink file"
    ):
        preflight.build_preflight_candidate_bytes(layout)


@pytest.mark.parametrize(
    ("name", "relative"), ARTIFACT_CASES, ids=[x[0] for x in ARTIFACT_CASES]
)
def test_byte_tampered_frozen_artifact_fails_closed(
    isolated_layout: preflight.PreflightLayout,
    tmp_path: Path,
    name: str,
    relative: PurePosixPath,
) -> None:
    layout = _clone_layout(isolated_layout, tmp_path / f"tampered-{name}")
    path = _artifact(layout, relative)
    raw = bytearray(path.read_bytes())
    raw[0] = ord("[") if raw[0] != ord("[") else ord("{")
    path.write_bytes(bytes(raw))
    with pytest.raises(
        preflight.MaskedExecutionPreflightError, match="frozen file digest changed"
    ):
        preflight.build_preflight_candidate_bytes(layout)


@pytest.mark.parametrize("name", ("disclosure", "protocol-v2", "protocol-v2-receipt"))
def test_rehashed_semantic_tamper_still_fails_closed(
    isolated_layout: preflight.PreflightLayout,
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    name: str,
) -> None:
    layout = _clone_layout(isolated_layout, tmp_path / f"rehashed-{name}")
    if name == "disclosure":
        path = _artifact(layout, preflight.DISCLOSURE_RELATIVE_PATH)
        envelope = json.loads(path.read_bytes())
        envelope["record"]["prior_exposure"][
            "known_prior_sham_enabled_cell_execution_count"
        ] = 10
        envelope["record_sha256"] = preflight.sha256_record(envelope["record"])
        raw = _rewrite(path, envelope)
        monkeypatch.setattr(
            preflight, "DISCLOSURE_FILE_SHA256", hashlib.sha256(raw).hexdigest()
        )
        monkeypatch.setattr(
            preflight, "DISCLOSURE_RECORD_SHA256", envelope["record_sha256"]
        )
        message = "sanitized Campaign-A disclosure identity or boundary changed"
    elif name == "protocol-v2":
        path = _artifact(layout, preflight.PROTOCOL_RELATIVE_PATH)
        envelope = json.loads(path.read_bytes())
        envelope["protocol"]["version"] = 3
        envelope["protocol_sha256"] = preflight.sha256_record(envelope["protocol"])
        raw = _rewrite(path, envelope)
        monkeypatch.setattr(
            preflight, "PROTOCOL_FILE_SHA256", hashlib.sha256(raw).hexdigest()
        )
        monkeypatch.setattr(preflight, "PROTOCOL_SHA256", envelope["protocol_sha256"])
        message = "frozen causal protocol identity or digest changed"
    else:
        path = _artifact(layout, preflight.PROTOCOL_RECEIPT_RELATIVE_PATH)
        envelope = json.loads(path.read_bytes())
        envelope["record"]["checks"]["no_optimizer_or_solver_executed"] = False
        envelope["record_sha256"] = preflight.sha256_record(envelope["record"])
        raw = _rewrite(path, envelope)
        monkeypatch.setattr(
            preflight, "PROTOCOL_RECEIPT_FILE_SHA256", hashlib.sha256(raw).hexdigest()
        )
        message = "frozen causal verification receipt binding changed"
    with pytest.raises(preflight.MaskedExecutionPreflightError, match=message):
        preflight.build_preflight_candidate_bytes(layout)


def test_source_byte_drift_after_snapshot_fails_closed(
    isolated_layout: preflight.PreflightLayout,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    target = preflight.CAUSAL_RUNNER_PATH.resolve(strict=True)
    original = preflight._read_regular
    target_reads = 0

    def drifting_read(
        path: Path, *, byte_limit: int = preflight.MAX_JSON_BYTES
    ) -> bytes:
        nonlocal target_reads
        raw = original(path, byte_limit=byte_limit)
        if path.resolve(strict=True) == target:
            target_reads += 1
            if target_reads > 1:
                return raw + b"\n# synthetic in-memory drift"
        return raw

    monkeypatch.setattr(preflight, "_read_regular", drifting_read)
    with pytest.raises(
        preflight.MaskedExecutionPreflightError,
        match="preflight source bytes changed during verification",
    ):
        preflight.build_preflight_candidate_bytes(isolated_layout)
    assert target_reads == 2
