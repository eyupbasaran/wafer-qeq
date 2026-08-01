from __future__ import annotations

import copy
import hashlib
import importlib.util
import json
import os
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
MODULE_PATH = ROOT / "tools/build_exp016_d0r3_compat_closure_record.py"
SCHEMA_PATH = (
    ROOT / "provenance/d0r3/exp016-d0r3-generic-compat-closure-schema-v1.json"
)
DOC_PATH = ROOT / "docs/compiler/EXP016_D0R3_COMPAT_CLOSURE_2026-08-01.md"
RECOVERY_PROTOCOL_PATH = (
    ROOT
    / "experiments/016_generic_csl_backend/"
    "D0R3_GENERIC_COMPATIBILITY_RECOVERY_PROTOCOL_2026-08-01.md"
)
SOURCE_README_PATH = (
    ROOT / "experiments/016_generic_csl_backend/d0r3_compat_v1/README.md"
)
SPEC = importlib.util.spec_from_file_location(
    "_waferqeq_test_exp016_d0r3_compat_closure_builder",
    MODULE_PATH,
)
assert SPEC is not None and SPEC.loader is not None
BUILDER = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(BUILDER)

PLAN_SOURCE_PATH = ROOT / "tools/generate_exp016_d0r3_generic_compat_plan_v1.py"
PLAN_SPEC = importlib.util.spec_from_file_location(
    "_waferqeq_test_exp016_d0r3_plan_v1_source_for_closure",
    PLAN_SOURCE_PATH,
)
assert PLAN_SPEC is not None and PLAN_SPEC.loader is not None
PLAN_SOURCE = importlib.util.module_from_spec(PLAN_SPEC)
PLAN_SPEC.loader.exec_module(PLAN_SOURCE)

TEST_TAG = BUILDER.COMPAT_SOURCE_TAG
POLICY = BUILDER.SourcePolicy(compatibility_tag=TEST_TAG)
VERIFIER_PATH = ROOT / BUILDER.VERIFIER_RELATIVE_PATH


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
            "exact_head_tags": [TEST_TAG],
            "message_field_order": [],
            "message_fields": {},
            "message_narrative": "validated by the generic verifier",
            "origin": BUILDER.EXPECTED_ORIGIN,
            "read_only_git_probe_count": 10,
            "tag": TEST_TAG,
            "tag_object": "b" * 40,
            "tagger_identity": "validated by the generic verifier",
            "tree": "c" * 40,
            "worktree_clean": True,
        },
        "outcome": {
            "advances_to_d0r3_target_compile": False,
            "compatibility_established": True,
            "interpretation": BUILDER.SUCCESS_INTERPRETATION,
            "reason_codes": [],
            "status": "generic-toolchain-syntax-compatible",
        },
        "schema": BUILDER.RECEIPT_SCHEMA,
        "version": BUILDER.RECEIPT_VERSION,
    }


def artifacts() -> tuple[
    bytes,
    bytes,
    bytes,
    bytes,
    dict[str, object],
    bytes,
    dict[str, object],
]:
    receipt_payload = canonical(receipt())
    receipt_sha256 = hashlib.sha256(receipt_payload).hexdigest()
    sidecar_payload = f"{receipt_sha256}  {BUILDER.RECEIPT_NAME}\n".encode("ascii")
    sidecar_sha256 = hashlib.sha256(sidecar_payload).hexdigest()
    offline = BUILDER._verification_expected(
        receipt_sha256=receipt_sha256,
        sidecar_sha256=sidecar_sha256,
        same_host=False,
    )
    same_host = BUILDER._verification_expected(
        receipt_sha256=receipt_sha256,
        sidecar_sha256=sidecar_sha256,
        same_host=True,
    )
    return (
        receipt_payload,
        sidecar_payload,
        BUILDER.CLAIM_BYTES,
        canonical(offline),
        offline,
        canonical(same_host),
        same_host,
    )


def assemble(
    receipt_payload: bytes,
    sidecar_payload: bytes,
    claim_payload: bytes,
    offline_payload: bytes,
    offline_replay: dict[str, object],
    same_host_payload: bytes,
    same_host_replay: dict[str, object],
) -> tuple[bytes, dict[str, object]]:
    return BUILDER.assemble_closure_bytes(
        receipt_payload,
        sidecar_payload,
        claim_payload,
        offline_payload,
        same_host_payload,
        offline_replay_payload=canonical(offline_replay),
        same_host_replay_payload=canonical(same_host_replay),
        source_policy=POLICY,
    )


def reseal(
    receipt_value: dict[str, object],
    *,
    offline: dict[str, object] | None = None,
    same_host: dict[str, object] | None = None,
) -> tuple[bytes, bytes, bytes, dict[str, object], bytes, dict[str, object]]:
    receipt_payload = canonical(receipt_value)
    receipt_sha256 = hashlib.sha256(receipt_payload).hexdigest()
    sidecar_payload = f"{receipt_sha256}  {BUILDER.RECEIPT_NAME}\n".encode("ascii")
    sidecar_sha256 = hashlib.sha256(sidecar_payload).hexdigest()
    offline_value = (
        BUILDER._verification_expected(
            receipt_sha256=receipt_sha256,
            sidecar_sha256=sidecar_sha256,
            same_host=False,
        )
        if offline is None
        else offline
    )
    same_host_value = (
        BUILDER._verification_expected(
            receipt_sha256=receipt_sha256,
            sidecar_sha256=sidecar_sha256,
            same_host=True,
        )
        if same_host is None
        else same_host
    )
    return (
        receipt_payload,
        sidecar_payload,
        canonical(offline_value),
        offline_value,
        canonical(same_host_value),
        same_host_value,
    )


def write_mode(path: Path, payload: bytes, mode: int) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(payload)
    if os.name == "posix":
        path.chmod(mode)


def test_builder_v1_inputs_match_canonical_plan_source() -> None:
    plan = PLAN_SOURCE.build_plan_v1()
    closure_policy = plan["closure_policy"]

    assert BUILDER.CAMPAIGN_ROOT.as_posix() == PLAN_SOURCE.CAMPAIGN_ROOT_TEXT
    assert BUILDER.CLAIM_BYTES.decode("ascii") == plan["claim_policy"][
        "attempt_claim_text"
    ]
    assert BUILDER.COMPAT_SOURCE_TAG == PLAN_SOURCE.COMPAT_SOURCE_TAG
    assert BUILDER.RECEIPT_SCHEMA == PLAN_SOURCE.RECEIPT_SCHEMA
    assert BUILDER.RECEIPT_VERSION == PLAN_SOURCE.RECEIPT_VERSION == 1
    assert BUILDER.VERIFICATION_SCHEMA == PLAN_SOURCE.VERIFICATION_SCHEMA
    assert BUILDER.VERIFICATION_VERSION == PLAN_SOURCE.VERIFICATION_VERSION == 1
    assert BUILDER.SCHEMA == PLAN_SOURCE.CLOSURE_SCHEMA
    assert BUILDER.VERSION == PLAN_SOURCE.CLOSURE_VERSION == 1
    assert BUILDER.CLOSURE_RELATIVE_PATH.as_posix() == closure_policy["output_path"]
    assert BUILDER.SCHEMA_RELATIVE_PATH.as_posix() == closure_policy["schema_path"]
    assert MODULE_PATH.relative_to(ROOT).as_posix() == closure_policy["builder_path"]


def test_active_builder_and_runbook_use_only_d0r3_v1_campaign_inputs() -> None:
    builder_text = MODULE_PATH.read_text(encoding="ascii")
    runbook_text = DOC_PATH.read_text(encoding="ascii")
    stale_active_fragments = (
        "exp016-d0r3-compat-v2/run-001",
        "exp016-d0r3-compat-v2-attempt",
        "d0r3-generic-compatibility-receipt.v2",
        "d0r3-generic-compatibility-verification.v2",
        "exp016-d0r3-compat-v2-run-001-record-v1.json",
    )
    for fragment in stale_active_fragments:
        assert fragment not in builder_text
        assert fragment not in runbook_text

    assert "exp016-d0r3-compat-v1/run-001" in builder_text
    assert "exp016-d0r3-compat-v1/run-001" in runbook_text
    assert "private-d0r3-exp016-compat-source-v1" in runbook_text
    assert BUILDER.COMPAT_SOURCE_TAG in runbook_text
    assert BUILDER.SCHEMA_RELATIVE_PATH.as_posix() in runbook_text


def test_assemble_is_deterministic_and_binds_both_verifications() -> None:
    values = artifacts()
    first, first_record = assemble(*values)
    second, second_record = assemble(*values)
    assert first == second
    assert first_record == second_record
    assert first == canonical(first_record)
    assert first.endswith(b"\n")
    assert b"\r" not in first
    first.decode("ascii")
    assert first_record["advances_to_d0r3_target_compile"] is False
    assert first_record["compatibility_established"] is True
    assert first_record["nonadvancing"] is True
    assert not any(first_record["authority"].values())
    assert first_record["source_custody"] == {
        "commit": "a" * 40,
        "origin": BUILDER.EXPECTED_ORIGIN,
        "tag": TEST_TAG,
        "tag_object": "b" * 40,
        "tree": "c" * 40,
    }
    artifacts_record = first_record["artifacts"]
    assert artifacts_record["receipt"]["sha256"] == hashlib.sha256(
        values[0]
    ).hexdigest()
    assert artifacts_record["offline_verification"]["sha256"] == hashlib.sha256(
        values[3]
    ).hexdigest()
    assert artifacts_record["same_host_verification"]["sha256"] == hashlib.sha256(
        values[5]
    ).hexdigest()


@pytest.mark.parametrize(
    ("target", "key", "value"),
    [
        ("authority", "compiler_observation", True),
        ("execution", "runtime_launches", 1),
        ("execution", "compiler_invocations", 2),
        ("outcome", "compatibility_established", False),
        ("outcome", "advances_to_d0r3_target_compile", True),
        ("outcome", "interpretation", "weaker mutable narrative"),
        ("git", "origin", "https://example.invalid/repository.git"),
        ("git", "tag", "private-d0r3-exp016-compat-source-v99"),
        ("git", "tag_object", "not-a-git-object"),
    ],
)
def test_assemble_rejects_receipt_authority_and_custody_mutations(
    target: str,
    key: str,
    value: object,
) -> None:
    changed = receipt()
    changed[target][key] = value
    sealed = reseal(changed)
    with pytest.raises(BUILDER.ClosureBuildError):
        assemble(
            sealed[0],
            sealed[1],
            BUILDER.CLAIM_BYTES,
            sealed[2],
            sealed[3],
            sealed[4],
            sealed[5],
        )


@pytest.mark.parametrize(
    ("same_host", "key", "value"),
    [
        (False, "offline_nonadvancing", False),
        (False, "compatibility_established", False),
        (False, "advances_to_d0r3_target_compile", True),
        (False, "same_host_checks_performed", True),
        (True, "offline_nonadvancing", True),
        (True, "same_host_checks_performed", False),
        (True, "same_host_relevant_processes", [42]),
        (True, "status", "verified-retained-generic-compiler-rejection"),
    ],
)
def test_assemble_rejects_verification_projection_mutations(
    same_host: bool,
    key: str,
    value: object,
) -> None:
    values = list(artifacts())
    record_index = 6 if same_host else 4
    payload_index = 5 if same_host else 3
    changed = copy.deepcopy(values[record_index])
    changed[key] = value
    values[record_index] = changed
    values[payload_index] = canonical(changed)
    with pytest.raises(BUILDER.ClosureBuildError):
        assemble(*values)


def test_assemble_rejects_sidecar_claim_and_each_replay_byte_mismatch() -> None:
    values = list(artifacts())
    with pytest.raises(BUILDER.ClosureBuildError, match="sidecar"):
        assemble(values[0], values[1] + b"x", *values[2:])
    with pytest.raises(BUILDER.ClosureBuildError, match="claim"):
        assemble(values[0], values[1], b"wrong claim\n", *values[3:])

    offline_replay = copy.deepcopy(values[4])
    offline_replay["same_host_relevant_processes"] = []
    with pytest.raises(BUILDER.ClosureBuildError, match="offline.*replay bytes"):
        assemble(
            values[0],
            values[1],
            values[2],
            values[3],
            offline_replay,
            values[5],
            values[6],
        )
    same_host_replay = copy.deepcopy(values[6])
    same_host_replay["same_host_relevant_processes"] = None
    with pytest.raises(BUILDER.ClosureBuildError, match="same-host.*replay bytes"):
        assemble(
            values[0],
            values[1],
            values[2],
            values[3],
            values[4],
            values[5],
            same_host_replay,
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


def test_atomic_publish_refuses_overwrite(tmp_path: Path) -> None:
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


def test_verifier_loader_pin_matches_exact_source() -> None:
    expected = VERIFIER_PATH.read_bytes()
    assert hashlib.sha256(expected).hexdigest() == BUILDER.VERIFIER_SHA256

    verifier, policy, path, payload, _fingerprint = BUILDER._load_verifier(ROOT)

    assert path == VERIFIER_PATH
    assert payload == expected
    assert policy == POLICY
    assert callable(verifier.verify_receipt_artifacts)


def test_verifier_digest_rejection_precedes_code_execution(tmp_path: Path) -> None:
    workspace = tmp_path / "workspace"
    verifier_path = workspace / BUILDER.VERIFIER_RELATIVE_PATH
    marker = tmp_path / "untrusted-verifier-executed"
    payload = (
        "from pathlib import Path\n"
        f"Path({str(marker)!r}).write_text('executed', encoding='ascii')\n"
    ).encode("ascii")
    write_mode(verifier_path, payload, 0o644)

    with pytest.raises(BUILDER.ClosureBuildError, match="digest differs"):
        BUILDER._load_verifier(workspace)

    assert not marker.exists()


def test_verifier_loader_executes_authenticated_bytes_not_reopened_path(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    workspace = tmp_path / "workspace"
    verifier_path = workspace / BUILDER.VERIFIER_RELATIVE_PATH
    authenticated = VERIFIER_PATH.read_bytes()
    write_mode(verifier_path, authenticated, 0o644)
    marker = tmp_path / "reopened-verifier-executed"
    replacement = (
        "from pathlib import Path\n"
        f"Path({str(marker)!r}).write_text('executed', encoding='ascii')\n"
    ).encode("ascii")
    original_read = BUILDER._read_stable_regular

    def read_then_replace(path: Path, **kwargs: object) -> object:
        result = original_read(path, **kwargs)
        write_mode(path, replacement, 0o644)
        return result

    monkeypatch.setattr(BUILDER, "_read_stable_regular", read_then_replace)
    verifier, policy, path, payload, _fingerprint = BUILDER._load_verifier(workspace)

    assert path == verifier_path
    assert payload == authenticated
    assert policy == POLICY
    assert callable(verifier.verify_receipt_artifacts)
    assert verifier_path.read_bytes() == replacement
    assert not marker.exists()


def prepare_build(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> tuple[Path, Path, Path, Path, Path, Path, tuple[object, ...]]:
    workspace = tmp_path / "workspace"
    output = workspace / BUILDER.CLOSURE_RELATIVE_PATH
    output.parent.mkdir(parents=True)
    campaign = tmp_path / "campaign" / "run-001"
    campaign.mkdir(parents=True)
    monkeypatch.setattr(BUILDER, "CAMPAIGN_ROOT", campaign)
    values = artifacts()
    receipt_path = campaign / BUILDER.RECEIPT_NAME
    sidecar_path = campaign / BUILDER.SIDECAR_NAME
    offline_path = campaign / BUILDER.OFFLINE_VERIFICATION_NAME
    same_host_path = campaign / BUILDER.SAME_HOST_VERIFICATION_NAME
    write_mode(receipt_path, values[0], 0o600)
    write_mode(sidecar_path, values[1], 0o600)
    write_mode(campaign / BUILDER.CLAIM_NAME, values[2], 0o600)
    write_mode(offline_path, values[3], 0o600)
    write_mode(same_host_path, values[5], 0o600)
    return (
        workspace,
        output,
        receipt_path,
        sidecar_path,
        offline_path,
        same_host_path,
        values,
    )


def test_build_replays_offline_then_same_host_and_publishes_exact_path(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    prepared = prepare_build(tmp_path, monkeypatch)
    workspace, output, receipt_path, sidecar_path, offline_path, same_host_path, values = (
        prepared
    )
    calls: list[tuple[Path, Path | None, bool]] = []

    def verify(
        path: Path,
        sidecar: Path | None,
        same_host: bool,
    ) -> dict[str, object]:
        calls.append((path, sidecar, same_host))
        return copy.deepcopy(values[6] if same_host else values[4])

    result = BUILDER.build_closure_record(
        workspace=workspace,
        receipt_path=receipt_path,
        sidecar_path=sidecar_path,
        offline_verification_path=offline_path,
        same_host_verification_path=same_host_path,
        output=output,
        _verify=verify,
        _source_policy=POLICY,
    )
    assert calls == [
        (receipt_path, sidecar_path, False),
        (receipt_path, sidecar_path, True),
    ]
    assert result["status"] == "built"
    assert result["nonadvancing"] is True
    assert output.read_bytes().endswith(b"\n")
    with pytest.raises(BUILDER.ClosureBuildError, match="already exists"):
        BUILDER.build_closure_record(
            workspace=workspace,
            receipt_path=receipt_path,
            sidecar_path=sidecar_path,
            offline_verification_path=offline_path,
            same_host_verification_path=same_host_path,
            output=output,
            _verify=verify,
            _source_policy=POLICY,
        )


def test_production_build_requires_co_resident_repository_workspace(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    prepared = prepare_build(tmp_path, monkeypatch)
    workspace, output, receipt_path, sidecar_path, offline_path, same_host_path, _ = (
        prepared
    )

    with pytest.raises(BUILDER.ClosureBuildError, match="co-resident"):
        BUILDER.build_closure_record(
            workspace=workspace,
            receipt_path=receipt_path,
            sidecar_path=sidecar_path,
            offline_verification_path=offline_path,
            same_host_verification_path=same_host_path,
            output=output,
        )


def test_build_rejects_wrong_output_residency_and_evidence_race(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    prepared = prepare_build(tmp_path, monkeypatch)
    workspace, output, receipt_path, sidecar_path, offline_path, same_host_path, values = (
        prepared
    )
    with pytest.raises(BUILDER.ClosureBuildError, match="exact workspace"):
        BUILDER.build_closure_record(
            workspace=workspace,
            receipt_path=receipt_path,
            sidecar_path=sidecar_path,
            offline_verification_path=offline_path,
            same_host_verification_path=same_host_path,
            output=tmp_path / "wrong.json",
            _verify=lambda _receipt, _sidecar, same_host: (
                values[6] if same_host else values[4]
            ),
            _source_policy=POLICY,
        )

    def race(
        _receipt: Path,
        _sidecar: Path | None,
        same_host: bool,
    ) -> dict[str, object]:
        if same_host:
            offline_path.write_bytes(values[3] + b"x")
        return copy.deepcopy(values[6] if same_host else values[4])

    with pytest.raises(BUILDER.ClosureBuildError, match="changed"):
        BUILDER.build_closure_record(
            workspace=workspace,
            receipt_path=receipt_path,
            sidecar_path=sidecar_path,
            offline_verification_path=offline_path,
            same_host_verification_path=same_host_path,
            output=output,
            _verify=race,
            _source_policy=POLICY,
        )
    assert not output.exists()


def test_injected_verifier_requires_exact_source_policy(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    prepared = prepare_build(tmp_path, monkeypatch)
    workspace, output, receipt_path, sidecar_path, offline_path, same_host_path, values = (
        prepared
    )
    with pytest.raises(BUILDER.ClosureBuildError, match="source policy"):
        BUILDER.build_closure_record(
            workspace=workspace,
            receipt_path=receipt_path,
            sidecar_path=sidecar_path,
            offline_verification_path=offline_path,
            same_host_verification_path=same_host_path,
            output=output,
            _verify=lambda _receipt, _sidecar, same_host: (
                values[6] if same_host else values[4]
            ),
        )


def test_schema_is_closed_and_does_not_invent_future_git_ids() -> None:
    schema = json.loads(SCHEMA_PATH.read_bytes())
    assert schema["$schema"] == "https://json-schema.org/draft/2020-12/schema"
    assert schema["additionalProperties"] is False
    assert schema["properties"]["schema"]["const"] == BUILDER.SCHEMA
    source = schema["properties"]["source_custody"]
    assert source["additionalProperties"] is False
    assert source["properties"]["origin"]["const"] == BUILDER.EXPECTED_ORIGIN
    assert source["properties"]["tag"] == {"const": BUILDER.COMPAT_SOURCE_TAG}
    assert source["properties"]["commit"] == {"$ref": "#/$defs/gitObjectId"}
    assert source["properties"]["tree"] == {"$ref": "#/$defs/gitObjectId"}
    assert source["properties"]["tag_object"] == {"$ref": "#/$defs/gitObjectId"}
    assert "const" not in source["properties"]["commit"]
    assert schema["properties"]["advances_to_d0r3_target_compile"] == {
        "const": False
    }


def test_protocol_documents_bind_namespace_predecessor_and_exec_states() -> None:
    protocol = RECOVERY_PROTOCOL_PATH.read_text(encoding="ascii")
    readme = SOURCE_README_PATH.read_text(encoding="ascii")
    for fragment in (
        "private-d0r3-exp016-compat-source-v1",
        "cbc8dd150e69332c08b47a0567dc5b2958bb1e99",
        "process-monitor-anomaly",
        "/usr/bin/env python /cbcore/bin/sdk_debug_shell compile",
        "python /cbcore/bin/sdk_debug_shell compile",
        "sdk-debug-shell-descendant-not-observed",
    ):
        assert fragment in protocol
    for fragment in (
        "private-d0r3-exp016-compat-source-v1",
        "provenance/d0r3/exp016-d0r3-generic-compat-probe-plan-v1.json",
        "waferqeq-exp016-d0r3-compat-v1-attempt run-001\\n",
        "byte-identical to the consumed D0R2 v2 controls",
    ):
        assert fragment in readme


def test_new_builder_test_schema_and_docs_have_canonical_text_bytes() -> None:
    for path in (
        MODULE_PATH,
        Path(__file__),
        SCHEMA_PATH,
        DOC_PATH,
        RECOVERY_PROTOCOL_PATH,
        SOURCE_README_PATH,
    ):
        payload = path.read_bytes()
        assert payload.endswith(b"\n")
        assert not payload.startswith(b"\xef\xbb\xbf")
        assert b"\r" not in payload
        payload.decode("ascii")
        assert all(line == line.rstrip(b" \t") for line in payload.splitlines())
