from __future__ import annotations

import copy
import hashlib
import importlib.util
import os
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
MODULE_PATH = ROOT / "tools/build_exp016_d0r1_compat_closure_record.py"
SPEC = importlib.util.spec_from_file_location(
    "_waferqeq_test_exp016_d0r1_compat_closure_builder",
    MODULE_PATH,
)
assert SPEC is not None and SPEC.loader is not None
BUILDER = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(BUILDER)


def canonical(value: object) -> bytes:
    return BUILDER.canonical_json_bytes(value) + b"\n"


def receipt() -> dict[str, object]:
    claim_path = (BUILDER.CAMPAIGN_ROOT / BUILDER.CLAIM_NAME).as_posix()
    return {
        "authority": copy.deepcopy(BUILDER.AUTHORITY),
        "campaign": {
            "campaign_root": BUILDER.CAMPAIGN_ROOT.as_posix(),
            "classification": "compile-only-generic-toolchain-syntax-probe",
            "run_name": "run-001",
        },
        "claim": {
            "mode_octal": "0600",
            "path": claim_path,
            "resolved_path": claim_path,
            "sha256": hashlib.sha256(BUILDER.CLAIM_BYTES).hexdigest(),
            "size_bytes": len(BUILDER.CLAIM_BYTES),
        },
        "errors": [],
        "execution": {
            "compile": {"fully-validated-by": "generic-verifier"},
            "compiler_invocations": 1,
            "runtime_launches": 0,
            "simulator_launches": 0,
            "version_probe": {"fully-validated-by": "generic-verifier"},
            "version_probe_invocations": 1,
            "wse_launches": 0,
        },
        "git": {
            "commit": "a" * 40,
            "detached_head": True,
            "exact_head_tags": [BUILDER.COMPATIBILITY_TAG],
            "message_field_order": [],
            "message_fields": {},
            "message_narrative": "validated by the generic verifier",
            "origin": BUILDER.EXPECTED_ORIGIN,
            "read_only_git_probe_count": 10,
            "tag": BUILDER.COMPATIBILITY_TAG,
            "tag_object": "b" * 40,
            "tagger_identity": "validated by the generic verifier",
            "tree": "c" * 40,
            "worktree_clean": True,
        },
        "outcome": {
            "advances_to_d0r1_target_compile": False,
            "compatibility_established": True,
            "interpretation": "non-authoritative generic syntax compatibility",
            "reason_codes": [],
            "status": "generic-toolchain-syntax-compatible",
        },
        "schema": BUILDER.RECEIPT_SCHEMA,
        "version": 1,
    }


def artifacts() -> tuple[bytes, bytes, bytes, dict[str, object]]:
    receipt_payload = canonical(receipt())
    receipt_sha256 = hashlib.sha256(receipt_payload).hexdigest()
    sidecar_payload = f"{receipt_sha256}  {BUILDER.RECEIPT_NAME}\n".encode("ascii")
    sidecar_sha256 = hashlib.sha256(sidecar_payload).hexdigest()
    verification = {
        "advances_to_d0r1_target_compile": False,
        "authority": copy.deepcopy(BUILDER.AUTHORITY),
        "compatibility_established": True,
        "offline_nonadvancing": False,
        "receipt_sha256": receipt_sha256,
        "same_host_checks_performed": True,
        "same_host_relevant_processes": [],
        "schema": BUILDER.VERIFICATION_SCHEMA,
        "sidecar_sha256": sidecar_sha256,
        "status": "verified-generic-toolchain-syntax-compatible",
        "version": 1,
    }
    return (
        receipt_payload,
        sidecar_payload,
        canonical(verification),
        verification,
    )


def write_mode(path: Path, payload: bytes, mode: int) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(payload)
    if os.name == "posix":
        path.chmod(mode)


def test_assemble_is_deterministic_and_exactly_non_authoritative() -> None:
    receipt_payload, sidecar_payload, verification_payload, verification = artifacts()
    first, first_record = BUILDER.assemble_closure_bytes(
        receipt_payload,
        sidecar_payload,
        verification_payload,
        verifier_result=copy.deepcopy(verification),
    )
    second, second_record = BUILDER.assemble_closure_bytes(
        receipt_payload,
        sidecar_payload,
        verification_payload,
        verifier_result=copy.deepcopy(verification),
    )
    assert first == second
    assert first_record == second_record
    assert first == canonical(first_record)
    assert first.endswith(b"\n")
    assert b"\r" not in first
    first.decode("ascii")
    assert first_record == {
        "authority": BUILDER.AUTHORITY,
        "commit_a": "a" * 40,
        "compatibility_established": True,
        "compatibility_tag": BUILDER.COMPATIBILITY_TAG,
        "compatibility_tag_object": "b" * 40,
        "receipt_sha256": hashlib.sha256(receipt_payload).hexdigest(),
        "receipt_sidecar_sha256": hashlib.sha256(sidecar_payload).hexdigest(),
        "same_host_checks_performed": True,
        "same_host_verification_sha256": hashlib.sha256(
            verification_payload
        ).hexdigest(),
        "schema": BUILDER.SCHEMA,
        "tree_a": "c" * 40,
        "version": 1,
    }
    assert not any(first_record["authority"].values())


@pytest.mark.parametrize(
    ("target", "key", "value"),
    [
        ("receipt_authority", "compiler_observation", True),
        ("execution", "runtime_launches", 1),
        ("execution", "compiler_invocations", 2),
        ("outcome", "compatibility_established", False),
        ("outcome", "advances_to_d0r1_target_compile", True),
        ("git", "origin", "https://example.invalid/repository.git"),
        ("git", "tag", "wrong-tag"),
        ("git", "tag_object", "not-a-git-object"),
        ("verification", "same_host_checks_performed", False),
        ("verification", "offline_nonadvancing", True),
        ("verification", "advances_to_d0r1_target_compile", True),
    ],
)
def test_assemble_rejects_authority_and_cross_binding_mutations(
    target: str,
    key: str,
    value: object,
) -> None:
    receipt_payload, sidecar_payload, verification_payload, verification = artifacts()
    receipt_value = BUILDER.parse_canonical_json(
        receipt_payload,
        context="fixture receipt",
    )
    verification_value = copy.deepcopy(verification)
    if target == "receipt_authority":
        receipt_value["authority"][key] = value
    elif target == "verification":
        verification_value[key] = value
        verification_payload = canonical(verification_value)
    else:
        receipt_value[target][key] = value
    receipt_payload = canonical(receipt_value)
    sidecar_payload = (
        f"{hashlib.sha256(receipt_payload).hexdigest()}  {BUILDER.RECEIPT_NAME}\n"
    ).encode("ascii")
    if target != "verification":
        verification_value["receipt_sha256"] = hashlib.sha256(
            receipt_payload
        ).hexdigest()
        verification_value["sidecar_sha256"] = hashlib.sha256(
            sidecar_payload
        ).hexdigest()
        verification_payload = canonical(verification_value)
    with pytest.raises(BUILDER.ClosureBuildError):
        BUILDER.assemble_closure_bytes(
            receipt_payload,
            sidecar_payload,
            verification_payload,
            verifier_result=verification_value,
        )


def test_assemble_rejects_sidecar_and_replay_mismatch() -> None:
    receipt_payload, sidecar_payload, verification_payload, verification = artifacts()
    with pytest.raises(BUILDER.ClosureBuildError, match="sidecar"):
        BUILDER.assemble_closure_bytes(
            receipt_payload,
            sidecar_payload + b"x",
            verification_payload,
            verifier_result=verification,
        )
    replay = copy.deepcopy(verification)
    replay["same_host_checks_performed"] = False
    with pytest.raises(BUILDER.ClosureBuildError, match="live verifier replay"):
        BUILDER.assemble_closure_bytes(
            receipt_payload,
            sidecar_payload,
            verification_payload,
            verifier_result=replay,
        )


@pytest.mark.parametrize(
    "payload",
    [
        b'{"a":1,"a":2}\n',
        b'{"a":NaN}\n',
        b'{"a":Infinity}\n',
        b'{"a":1.0}\n',
        b"\xef\xbb\xbf{}\n",
        b"{}\r\n",
        b"{} \n",
        b"{}\n\n",
        b"{}",
    ],
)
def test_strict_json_rejects_noncanonical_encodings(payload: bytes) -> None:
    with pytest.raises(BUILDER.ClosureBuildError):
        BUILDER.parse_canonical_json(payload, context="adversarial fixture")


def test_atomic_publish_succeeds_with_single_link_then_refuses_overwrite(
    tmp_path: Path,
) -> None:
    output = tmp_path / "closure.json"
    payload = b'{"status":"ok"}\n'
    BUILDER._atomic_publish_no_replace(output, payload)
    assert output.read_bytes() == payload
    if os.name == "posix":
        assert output.stat().st_nlink == 1
        assert output.stat().st_mode & 0o777 == 0o644
    with pytest.raises(BUILDER.ClosureBuildError, match="already exists"):
        BUILDER._atomic_publish_no_replace(output, b"replacement\n")
    assert output.read_bytes() == payload


def test_build_replays_verifier_and_publishes_only_exact_workspace_path(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    workspace = tmp_path / "workspace"
    output = workspace / BUILDER.CLOSURE_RELATIVE_PATH
    output.parent.mkdir(parents=True)
    campaign = tmp_path / "campaign" / "run-001"
    campaign.mkdir(parents=True)
    monkeypatch.setattr(BUILDER, "CAMPAIGN_ROOT", campaign)
    receipt_payload, sidecar_payload, verification_payload, verification = artifacts()
    receipt_path = campaign / BUILDER.RECEIPT_NAME
    sidecar_path = campaign / BUILDER.SIDECAR_NAME
    verification_path = campaign / "same-host-verification.json"
    write_mode(receipt_path, receipt_payload, 0o600)
    write_mode(sidecar_path, sidecar_payload, 0o600)
    write_mode(verification_path, verification_payload, 0o600)
    write_mode(campaign / BUILDER.CLAIM_NAME, BUILDER.CLAIM_BYTES, 0o600)

    calls: list[tuple[Path, Path | None]] = []

    def verify(path: Path, sidecar: Path | None) -> dict[str, object]:
        calls.append((path, sidecar))
        return copy.deepcopy(verification)

    result = BUILDER.build_closure_record(
        workspace=workspace,
        receipt_path=receipt_path,
        sidecar_path=sidecar_path,
        same_host_verification_path=verification_path,
        output=output,
        _verify_same_host=verify,
    )
    assert calls == [(receipt_path, sidecar_path)]
    assert result["status"] == "built"
    assert output.read_bytes().endswith(b"\n")
    with pytest.raises(BUILDER.ClosureBuildError, match="already exists"):
        BUILDER.build_closure_record(
            workspace=workspace,
            receipt_path=receipt_path,
            sidecar_path=sidecar_path,
            same_host_verification_path=verification_path,
            output=output,
            _verify_same_host=verify,
        )


def test_build_rejects_wrong_output_residency_and_input_race(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    workspace = tmp_path / "workspace"
    (workspace / "provenance/d0r1").mkdir(parents=True)
    campaign = tmp_path / "campaign" / "run-001"
    campaign.mkdir(parents=True)
    monkeypatch.setattr(BUILDER, "CAMPAIGN_ROOT", campaign)
    receipt_payload, sidecar_payload, verification_payload, verification = artifacts()
    receipt_path = campaign / BUILDER.RECEIPT_NAME
    sidecar_path = campaign / BUILDER.SIDECAR_NAME
    verification_path = campaign / "same-host-verification.json"
    write_mode(receipt_path, receipt_payload, 0o600)
    write_mode(sidecar_path, sidecar_payload, 0o600)
    write_mode(verification_path, verification_payload, 0o600)
    write_mode(campaign / BUILDER.CLAIM_NAME, BUILDER.CLAIM_BYTES, 0o600)
    with pytest.raises(BUILDER.ClosureBuildError, match="exact workspace"):
        BUILDER.build_closure_record(
            workspace=workspace,
            receipt_path=receipt_path,
            sidecar_path=sidecar_path,
            same_host_verification_path=verification_path,
            output=tmp_path / "wrong.json",
            _verify_same_host=lambda _receipt, _sidecar: verification,
        )

    def race(_receipt: Path, _sidecar: Path | None) -> dict[str, object]:
        receipt_path.write_bytes(receipt_payload + b"x")
        return verification

    output = workspace / BUILDER.CLOSURE_RELATIVE_PATH
    with pytest.raises(BUILDER.ClosureBuildError, match="changed"):
        BUILDER.build_closure_record(
            workspace=workspace,
            receipt_path=receipt_path,
            sidecar_path=sidecar_path,
            same_host_verification_path=verification_path,
            output=output,
            _verify_same_host=race,
        )
    assert not output.exists()


def test_builder_and_test_sources_are_canonical_lf() -> None:
    for path in (MODULE_PATH, Path(__file__)):
        payload = path.read_bytes()
        assert payload.endswith(b"\n")
        assert not payload.startswith(b"\xef\xbb\xbf")
        assert b"\r" not in payload
        payload.decode("ascii")
        assert all(line == line.rstrip(b" \t") for line in payload.splitlines())
