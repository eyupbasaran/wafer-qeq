from __future__ import annotations

import copy
import hashlib
import importlib.util
import json
import os
import sys
import tarfile
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
MODULE_PATH = ROOT / "tools/build_exp016_d0r4_target_compile_closure_record.py"
SCHEMA_PATH = (
    ROOT / "provenance/d0r4/exp016-d0r4-target-compile-closure-schema-v1.json"
)
MANIFEST_SCHEMA_PATH = (
    ROOT
    / "provenance/d0r4/exp016-d0r4-core-evidence-seal-manifest-schema-v1.json"
)
PLAN_PATH = ROOT / "provenance/d0r4/exp016-d0r4-target-compile-plan-v1.json"
SPEC = importlib.util.spec_from_file_location(
    "_waferqeq_test_exp016_d0r4_target_closure_builder",
    MODULE_PATH,
)
assert SPEC is not None and SPEC.loader is not None
BUILDER = importlib.util.module_from_spec(SPEC)
sys.modules[SPEC.name] = BUILDER
SPEC.loader.exec_module(BUILDER)

TEST_TAG = BUILDER.TARGET_SOURCE_TAG
POLICY = BUILDER.SourcePolicy(target_source_tag=TEST_TAG)
VERIFIER_PATH = ROOT / BUILDER.VERIFIER_RELATIVE_PATH
PRODUCTION_CAMPAIGN_ROOT = BUILDER.CAMPAIGN_ROOT
PRODUCTION_CORE_SEAL_POLICY = copy.deepcopy(BUILDER.CORE_SEAL_POLICY)
VERIFIER_BYTES = VERIFIER_PATH.read_bytes()
VERIFIER_POLICY_READY = (
    b'"compiler_observation": True' in VERIFIER_BYTES
    and b"verified-retained-generic-compiler-rejection" not in VERIFIER_BYTES
    and b"verified-terminal-probe-failure" not in VERIFIER_BYTES
    and b"not any(AUTHORITY.values())" not in VERIFIER_BYTES
)


def canonical(value: object) -> bytes:
    return BUILDER.canonical_json_bytes(value) + b"\n"


def core_binding(values: tuple[object, ...]) -> object:
    return BUILDER.CoreSealBinding(
        archive_sha256="d" * 64,
        archive_size_bytes=1024,
        manifest_sha256="e" * 64,
        manifest_size_bytes=1024,
        member_count=8,
        regular_file_count=5,
        required_closure_inputs=BUILDER._payload_input_rows(
            values[0],
            values[1],
            values[2],
            values[3],
            values[5],
        ),
        total_regular_bytes=1024,
    )


def git_custody() -> dict[str, object]:
    return {
        "commit": "a" * 40,
        "detached_head": True,
        "exact_head_tags": [TEST_TAG],
        "message_field_order": [],
        "message_fields": {},
        "message_narrative": "validated by the target verifier",
        "origin": BUILDER.EXPECTED_ORIGIN,
        "read_only_git_probe_count": 10,
        "tag": TEST_TAG,
        "tag_object": "b" * 40,
        "tagger_identity": "validated by the target verifier",
        "tree": "c" * 40,
        "worktree_clean": True,
    }


def receipt(outcome_class: str) -> dict[str, object]:
    claim_path = (BUILDER.CAMPAIGN_ROOT / BUILDER.CLAIM_NAME).as_posix()
    complete = outcome_class in {
        BUILDER.SUCCESS_CLASS,
        BUILDER.COMPILER_REJECTION_CLASS,
    }
    if outcome_class == BUILDER.SUCCESS_CLASS:
        status = BUILDER.SUCCESS_STATUS
        observation_recorded = True
        output_recorded = True
        eligible = True
        reasons: list[str] = []
        interpretation = "Exact target compile recorded; F0 only."
    elif outcome_class == BUILDER.COMPILER_REJECTION_CLASS:
        status = BUILDER.COMPILER_REJECTION_STATUS
        observation_recorded = False
        output_recorded = False
        eligible = False
        reasons = ["compiler-rejected-waferqeq-target"]
        interpretation = "Compiler rejection retained without advancement."
    elif outcome_class == BUILDER.INFRASTRUCTURE_FAILURE_CLASS:
        status = BUILDER.INFRASTRUCTURE_FAILURE_STATUS
        observation_recorded = False
        output_recorded = False
        eligible = False
        reasons = ["exclusive-lock-busy"]
        interpretation = "Infrastructure failure retained without advancement."
    else:
        raise AssertionError("unknown synthetic outcome")
    return {
        "authority": copy.deepcopy(BUILDER.AUTHORITY),
        "campaign": {
            "campaign_root": BUILDER.CAMPAIGN_ROOT.as_posix(),
            "classification": "compile-only-waferqeq-target-compile",
            "run_name": "run-001",
        },
        "claim": {
            "mode_octal": "0600",
            "path": claim_path,
            "resolved_path": claim_path,
            "sha256": hashlib.sha256(BUILDER.CLAIM_BYTES).hexdigest(),
            "size_bytes": len(BUILDER.CLAIM_BYTES),
        },
        "execution": {
            "compile": {"fully-validated-by": "target-verifier"} if complete else None,
            "compiler_invocations": 1 if complete else 0,
            "runtime_launches": 0,
            "simulator_launches": 0,
            "version_probe": (
                {"fully-validated-by": "target-verifier"} if complete else None
            ),
            "version_probe_invocations": 1 if complete else 0,
            "wse_launches": 0,
        },
        "git": git_custody() if complete else None,
        "outcome": {
            "advances_to_f0": False,
            "compiler_observation_recorded": observation_recorded,
            "eligible_for_f0_closure": eligible,
            "interpretation": interpretation,
            "output_custody_recorded": output_recorded,
            "reason_codes": reasons,
            "status": status,
            "target_compile_established": False,
        },
        "schema": BUILDER.RECEIPT_SCHEMA,
        "version": BUILDER.RECEIPT_VERSION,
    }


def artifacts(
    outcome_class: str,
) -> tuple[
    bytes,
    bytes,
    bytes,
    bytes,
    dict[str, object],
    bytes,
    dict[str, object],
]:
    receipt_payload = canonical(receipt(outcome_class))
    receipt_sha256 = hashlib.sha256(receipt_payload).hexdigest()
    sidecar_payload = f"{receipt_sha256}  {BUILDER.RECEIPT_NAME}\n".encode("ascii")
    sidecar_sha256 = hashlib.sha256(sidecar_payload).hexdigest()
    offline = BUILDER._verification_expected(
        receipt_sha256=receipt_sha256,
        sidecar_sha256=sidecar_sha256,
        same_host=False,
        outcome_class=outcome_class,
    )
    same_host = BUILDER._verification_expected(
        receipt_sha256=receipt_sha256,
        sidecar_sha256=sidecar_sha256,
        same_host=True,
        outcome_class=outcome_class,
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
    values: tuple[
        bytes,
        bytes,
        bytes,
        bytes,
        dict[str, object],
        bytes,
        dict[str, object],
    ],
) -> tuple[bytes, dict[str, object]]:
    return BUILDER.assemble_closure_bytes(
        values[0],
        values[1],
        values[2],
        values[3],
        values[5],
        offline_replay_payload=canonical(values[4]),
        same_host_replay_payload=canonical(values[6]),
        source_policy=POLICY,
        core_seal=core_binding(values),
    )


def reseal(
    receipt_value: dict[str, object],
    *,
    outcome_class: str,
) -> tuple[
    bytes,
    bytes,
    bytes,
    bytes,
    dict[str, object],
    bytes,
    dict[str, object],
]:
    receipt_payload = canonical(receipt_value)
    receipt_sha256 = hashlib.sha256(receipt_payload).hexdigest()
    sidecar_payload = f"{receipt_sha256}  {BUILDER.RECEIPT_NAME}\n".encode("ascii")
    sidecar_sha256 = hashlib.sha256(sidecar_payload).hexdigest()
    offline = BUILDER._verification_expected(
        receipt_sha256=receipt_sha256,
        sidecar_sha256=sidecar_sha256,
        same_host=False,
        outcome_class=outcome_class,
    )
    same_host = BUILDER._verification_expected(
        receipt_sha256=receipt_sha256,
        sidecar_sha256=sidecar_sha256,
        same_host=True,
        outcome_class=outcome_class,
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


def write_mode(path: Path, payload: bytes, mode: int) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(payload)
    if os.name == "posix":
        path.chmod(mode)


def replace_with_same_bytes(path: Path, mode: int = 0o600) -> None:
    replacement = path.with_name(f".{path.name}.same-bytes-replacement")
    write_mode(replacement, path.read_bytes(), mode)
    os.replace(replacement, path)


def test_builder_paths_and_semantics_match_canonical_plan() -> None:
    plan = json.loads(PLAN_PATH.read_bytes())
    closure = plan["closure_policy"]
    assert BUILDER.CAMPAIGN_ROOT.as_posix() == plan["campaign_root"]
    assert BUILDER.CLAIM_BYTES.decode("ascii") == plan["claim_policy"][
        "attempt_claim_text"
    ]
    assert BUILDER.SCHEMA == closure["schema"]
    assert BUILDER.VERSION == closure["version"] == 1
    assert BUILDER.CLOSURE_RELATIVE_PATH.as_posix() == closure["output_path"]
    assert BUILDER.SCHEMA_RELATIVE_PATH.as_posix() == closure["schema_path"]
    assert MODULE_PATH.relative_to(ROOT).as_posix() == closure["builder_path"]
    assert closure["positive_advances_to_f0"] is True
    assert closure["failure_nonadvancing"] is True
    assert closure["successful_receipt_required_for_positive_closure"] is True
    assert "successful_receipt_required" not in closure
    assert closure["core_seal"] == BUILDER.CORE_SEAL_POLICY


def test_seal_resource_caps_have_explicit_boundary_arithmetic() -> None:
    expected_regular = (
        BUILDER.RUNNER_MAX_OUTPUT_BYTES
        + BUILDER.MAX_AUXILIARY_CAMPAIGN_BYTES
        + 2 * BUILDER.MAX_RECEIPT_BYTES
        + 4 * BUILDER.MAX_VERIFICATION_BYTES
        + 2 * BUILDER.MAX_SIDECAR_BYTES
        + 2 * BUILDER.MAX_CLAIM_BYTES
    )
    assert BUILDER.MAX_SEAL_MEMBERS > BUILDER.RUNNER_MAX_OUTPUT_ENTRIES
    assert BUILDER.MAX_SEAL_REGULAR_BYTES == expected_regular == 4_433_395_712
    assert BUILDER.MAX_SEAL_ARCHIVE_BYTES == (
        expected_regular
        + BUILDER.MAX_SEAL_MEMBERS * (2 * BUILDER.USTAR_BLOCK_BYTES - 1)
        + 2 * BUILDER.USTAR_BLOCK_BYTES
    )
    assert BUILDER.MAX_SEAL_MANIFEST_BYTES == (
        BUILDER.MAX_SEAL_MEMBERS
        * BUILDER.MAX_SEAL_MANIFEST_BYTES_PER_MEMBER
        + BUILDER.MAX_SEAL_MANIFEST_FIXED_BYTES
    )
    assert BUILDER.CORE_SEAL_POLICY["max_members"] == 500_000
    assert BUILDER.CORE_SEAL_POLICY["max_total_regular_bytes"] == expected_regular


@pytest.mark.parametrize(
    "outcome_class",
    [
        BUILDER.SUCCESS_CLASS,
        BUILDER.COMPILER_REJECTION_CLASS,
        BUILDER.INFRASTRUCTURE_FAILURE_CLASS,
    ],
)
def test_assemble_is_deterministic_and_outcome_sensitive(
    outcome_class: str,
) -> None:
    values = artifacts(outcome_class)
    first, first_record = assemble(values)
    second, second_record = assemble(values)
    binding = core_binding(values)
    success = outcome_class == BUILDER.SUCCESS_CLASS
    assert first == second
    assert first_record == second_record
    assert first == canonical(first_record)
    assert first.endswith(b"\n")
    assert b"\r" not in first
    first.decode("ascii")
    assert first_record["advances_to_f0"] is success
    assert first_record["nonadvancing"] is (not success)
    assert first_record["outcome"]["class"] == outcome_class
    assert first_record["outcome"]["target_compile_established"] is success
    assert first_record["compiled_output"] == {
        "output_custody_established": success,
        "quarantine_status": (
            "quarantined-observation-only"
            if success
            else "not-established-runtime-ineligible"
        ),
        "runtime_eligible": False,
    }
    assert first_record["verification"]["raw_advances_to_f0"] is False
    assert first_record["verification"]["raw_target_compile_established"] is False
    assert first_record["verification"][
        "compiler_observation_authenticated"
    ] is success
    assert first_record["verification"]["output_custody_authenticated"] is success
    assert first_record["verification"]["eligible_for_f0_closure"] is success
    assert first_record["core_seal"] == {
        "archive_format": "ustar",
        "canonical_profile": BUILDER.CORE_SEAL_PROFILE,
        "closure_inputs_bound": True,
        "complete_campaign_bound": True,
        "manifest_schema": BUILDER.CORE_SEAL_MANIFEST_SCHEMA,
        "required_closure_inputs_sha256": hashlib.sha256(
            BUILDER.canonical_json_bytes(binding.required_closure_inputs)
        ).hexdigest(),
        "member_count": binding.member_count,
        "regular_file_count": binding.regular_file_count,
        "total_regular_bytes": binding.total_regular_bytes,
    }
    assert first_record["artifacts"]["sealed_archive"]["sha256"] == (
        binding.archive_sha256
    )
    assert first_record["artifacts"]["sealed_manifest"]["sha256"] == (
        binding.manifest_sha256
    )
    assert first_record["authority"]["compiler_observation"] is True
    for key in (
        "chemistry_claim",
        "execution",
        "performance_claim",
        "runtime_launch",
        "simulator_launch",
        "trusted_compile",
        "wse_launch",
    ):
        assert first_record["authority"][key] is False
    if outcome_class == BUILDER.INFRASTRUCTURE_FAILURE_CLASS:
        assert first_record["source_custody"] is None
    else:
        assert first_record["source_custody"] == {
            "commit": "a" * 40,
            "origin": BUILDER.EXPECTED_ORIGIN,
            "tag": TEST_TAG,
            "tag_object": "b" * 40,
            "tree": "c" * 40,
        }


@pytest.mark.parametrize(
    ("target", "key", "value"),
    [
        ("authority", "runtime_launch", True),
        ("authority", "chemistry_claim", True),
        ("authority", "performance_claim", True),
        ("execution", "runtime_launches", 1),
        ("execution", "simulator_launches", 1),
        ("execution", "wse_launches", 1),
        ("execution", "compiler_invocations", 2),
        ("outcome", "target_compile_established", True),
        ("outcome", "advances_to_f0", True),
        ("outcome", "compiler_observation_recorded", False),
        ("outcome", "output_custody_recorded", False),
        ("outcome", "eligible_for_f0_closure", False),
        ("outcome", "status", "invocation-failed-retained"),
        ("git", "origin", "https://example.invalid/repository.git"),
        ("git", "tag", "private-d0r4-exp016-target-source-v99"),
        ("git", "tag_object", "not-a-git-object"),
    ],
)
def test_success_rejects_authority_execution_outcome_and_custody_mutations(
    target: str,
    key: str,
    value: object,
) -> None:
    changed = receipt(BUILDER.SUCCESS_CLASS)
    changed[target][key] = value
    values = reseal(changed, outcome_class=BUILDER.SUCCESS_CLASS)
    with pytest.raises(BUILDER.ClosureBuildError):
        assemble(values)


def test_complete_failure_requires_source_and_exact_invocation_counts() -> None:
    changed = receipt(BUILDER.COMPILER_REJECTION_CLASS)
    changed["git"] = None
    values = reseal(changed, outcome_class=BUILDER.COMPILER_REJECTION_CLASS)
    with pytest.raises(BUILDER.ClosureBuildError, match="source custody"):
        assemble(values)

    changed = receipt(BUILDER.COMPILER_REJECTION_CLASS)
    changed["execution"]["compiler_invocations"] = 0
    values = reseal(changed, outcome_class=BUILDER.COMPILER_REJECTION_CLASS)
    with pytest.raises(BUILDER.ClosureBuildError, match="invocation counts"):
        assemble(values)


@pytest.mark.parametrize(
    ("same_host", "key", "value"),
    [
        (False, "advances_to_f0", True),
        (False, "target_compile_established", True),
        (False, "compiler_observation_authenticated", False),
        (False, "output_custody_authenticated", False),
        (False, "eligible_for_f0_closure", False),
        (False, "offline_nonadvancing", False),
        (False, "same_host_checks_performed", True),
        (True, "advances_to_f0", True),
        (True, "same_host_checks_performed", False),
        (True, "same_host_relevant_processes", [42]),
        (True, "status", "verified-invocation-failed-retained"),
        (True, "authority", {**BUILDER.AUTHORITY, "runtime_launch": True}),
    ],
)
def test_assemble_rejects_verification_projection_mutations(
    same_host: bool,
    key: str,
    value: object,
) -> None:
    values = list(artifacts(BUILDER.SUCCESS_CLASS))
    record_index = 6 if same_host else 4
    payload_index = 5 if same_host else 3
    changed = copy.deepcopy(values[record_index])
    changed[key] = value
    values[record_index] = changed
    values[payload_index] = canonical(changed)
    with pytest.raises(BUILDER.ClosureBuildError):
        assemble(tuple(values))


def test_assemble_rejects_sidecar_claim_and_each_replay_byte_mismatch() -> None:
    values = list(artifacts(BUILDER.SUCCESS_CLASS))
    with pytest.raises(BUILDER.ClosureBuildError, match="sidecar"):
        changed = copy.deepcopy(values)
        changed[1] += b"x"
        assemble(tuple(changed))
    with pytest.raises(BUILDER.ClosureBuildError, match="claim"):
        changed = copy.deepcopy(values)
        changed[2] = b"wrong claim\n"
        assemble(tuple(changed))

    with pytest.raises(BUILDER.ClosureBuildError, match="offline.*replay bytes"):
        BUILDER.assemble_closure_bytes(
            values[0],
            values[1],
            values[2],
            values[3],
            values[5],
            offline_replay_payload=values[3] + b"x",
            same_host_replay_payload=values[5],
            source_policy=POLICY,
            core_seal=core_binding(tuple(values)),
        )
    with pytest.raises(BUILDER.ClosureBuildError, match="same-host.*replay bytes"):
        BUILDER.assemble_closure_bytes(
            values[0],
            values[1],
            values[2],
            values[3],
            values[5],
            offline_replay_payload=values[3],
            same_host_replay_payload=values[5] + b"x",
            source_policy=POLICY,
            core_seal=core_binding(tuple(values)),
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


def test_atomic_publish_rename_fault_never_exposes_authoritative_output(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    output = tmp_path / "closure.json"

    def fail_rename(_source: Path, _target: Path, *, context: str) -> None:
        raise BUILDER.ClosureBuildError(f"injected {context} rename failure")

    monkeypatch.setattr(BUILDER, "_rename_no_replace", fail_rename)
    with pytest.raises(BUILDER.ClosureBuildError, match="injected"):
        BUILDER._atomic_publish_no_replace(output, b"complete-closure\n")
    assert not output.exists()
    assert list(tmp_path.iterdir()) == []


@pytest.mark.skipif(os.name != "posix", reason="POSIX ownership and mode semantics")
@pytest.mark.parametrize("mode", [0o720, 0o702])
def test_closure_staging_rejects_group_or_other_writable_parent(
    mode: int,
    tmp_path: Path,
) -> None:
    parent = tmp_path / "closure-parent"
    parent.mkdir()
    parent.chmod(mode)
    output = parent / "closure.json"
    with pytest.raises(BUILDER.ClosureBuildError, match="writable"):
        BUILDER._stage_payload_no_replace(output, b"closure\n")
    assert list(parent.iterdir()) == []


@pytest.mark.skipif(os.name != "posix", reason="POSIX ownership semantics")
def test_closure_staging_rejects_parent_not_owned_by_current_uid(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    parent = tmp_path / "closure-parent"
    parent.mkdir()
    parent.chmod(0o755)
    monkeypatch.setattr(BUILDER.os, "getuid", lambda: parent.stat().st_uid + 1)
    output = parent / "closure.json"
    with pytest.raises(BUILDER.ClosureBuildError, match="owner differs"):
        BUILDER._stage_payload_no_replace(output, b"closure\n")
    assert list(parent.iterdir()) == []


@pytest.mark.skipif(
    not VERIFIER_POLICY_READY,
    reason="D0R4 verifier semantic repair and final digest pin are pending",
)
def test_verifier_digest_pin_matches_exact_source() -> None:
    expected = VERIFIER_PATH.read_bytes()
    assert hashlib.sha256(expected).hexdigest() == BUILDER.VERIFIER_SHA256


@pytest.mark.skipif(
    not VERIFIER_POLICY_READY,
    reason="D0R4 verifier authority repair and final digest pin are pending",
)
def test_verifier_loader_policy_matches_exact_source() -> None:
    expected = VERIFIER_PATH.read_bytes()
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
    monkeypatch.setattr(
        BUILDER,
        "VERIFIER_SHA256",
        hashlib.sha256(authenticated).hexdigest(),
    )
    monkeypatch.setattr(
        BUILDER,
        "_source_policy_from_verifier",
        lambda _verifier: POLICY,
    )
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
    *,
    outcome_class: str = BUILDER.SUCCESS_CLASS,
) -> tuple[
    Path,
    Path,
    Path,
    Path,
    Path,
    Path,
    Path,
    Path,
    Path,
    tuple[object, ...],
]:
    workspace = tmp_path / "workspace"
    output = workspace / BUILDER.CLOSURE_RELATIVE_PATH
    output.parent.mkdir(parents=True)
    campaign = tmp_path / "campaign" / "run-001"
    campaign.mkdir(parents=True)
    verification_root = tmp_path / "verification"
    verification_root.mkdir()
    seal_parent = tmp_path / "evidence-archives"
    seal_parent.mkdir()
    for directory in (campaign, verification_root, seal_parent):
        if os.name == "posix":
            directory.chmod(0o700)
    seal_root = seal_parent / "core-seal-v1"
    staging_root = seal_parent / "core-seal-v1.staging"
    archive = seal_root / BUILDER.CORE_SEAL_ARCHIVE_NAME
    manifest = seal_root / BUILDER.CORE_SEAL_MANIFEST_NAME
    monkeypatch.setattr(BUILDER, "CAMPAIGN_ROOT", campaign)
    monkeypatch.setattr(BUILDER, "CORE_SEAL_ROOT", seal_root)
    monkeypatch.setattr(BUILDER, "CORE_SEAL_STAGING_ROOT", staging_root)
    monkeypatch.setattr(BUILDER, "CORE_SEAL_ARCHIVE_PATH", archive)
    monkeypatch.setattr(BUILDER, "CORE_SEAL_MANIFEST_PATH", manifest)
    seal_policy = copy.deepcopy(BUILDER.CORE_SEAL_POLICY)
    seal_policy["archive_path"] = archive.as_posix()
    seal_policy["manifest_path"] = manifest.as_posix()
    seal_policy["seal_root"] = seal_root.as_posix()
    seal_policy["staging_root"] = staging_root.as_posix()
    monkeypatch.setattr(BUILDER, "CORE_SEAL_POLICY", seal_policy)
    values = artifacts(outcome_class)
    receipt_path = campaign / BUILDER.RECEIPT_NAME
    sidecar_path = campaign / BUILDER.SIDECAR_NAME
    offline_path = verification_root / BUILDER.OFFLINE_VERIFICATION_NAME
    same_host_path = verification_root / BUILDER.SAME_HOST_VERIFICATION_NAME
    write_mode(receipt_path, values[0], 0o600)
    write_mode(sidecar_path, values[1], 0o600)
    write_mode(campaign / BUILDER.CLAIM_NAME, values[2], 0o600)
    write_mode(offline_path, values[3], 0o600)
    write_mode(same_host_path, values[5], 0o600)
    write_mode(campaign / "source" / "target.bin", b"target-bytes\n", 0o600)
    if os.name == "posix":
        (campaign / "source").chmod(0o700)
    return (
        workspace,
        output,
        receipt_path,
        sidecar_path,
        offline_path,
        same_host_path,
        seal_root,
        archive,
        manifest,
        values,
    )


def seal_prepared(
    prepared: tuple[object, ...],
    verify: object,
) -> dict[str, object]:
    (
        workspace,
        _output,
        receipt_path,
        sidecar_path,
        offline_path,
        same_host_path,
        seal_root,
        archive,
        manifest,
        _values,
    ) = prepared
    return BUILDER.seal_core_evidence(
        workspace=workspace,
        receipt_path=receipt_path,
        sidecar_path=sidecar_path,
        offline_verification_path=offline_path,
        same_host_verification_path=same_host_path,
        seal_root=seal_root,
        archive=archive,
        manifest=manifest,
        _verify=verify,
        _source_policy=POLICY,
    )


def exact_verifier(values: tuple[object, ...]) -> object:
    def verify(
        _receipt: Path,
        _sidecar: Path | None,
        same_host: bool,
    ) -> dict[str, object]:
        return copy.deepcopy(values[6] if same_host else values[4])

    return verify


def close_prepared(
    prepared: tuple[object, ...],
    verify: object,
) -> dict[str, object]:
    (
        workspace,
        output,
        receipt_path,
        sidecar_path,
        offline_path,
        same_host_path,
        _seal_root,
        archive,
        manifest,
        _values,
    ) = prepared
    return BUILDER.build_closure_record(
        workspace=workspace,
        receipt_path=receipt_path,
        sidecar_path=sidecar_path,
        offline_verification_path=offline_path,
        same_host_verification_path=same_host_path,
        sealed_archive_path=archive,
        sealed_manifest_path=manifest,
        output=output,
        _verify=verify,
        _source_policy=POLICY,
    )

def test_build_replays_offline_then_same_host_and_publishes_exact_path(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    prepared = prepare_build(tmp_path, monkeypatch)
    (
        workspace,
        output,
        receipt_path,
        sidecar_path,
        offline_path,
        same_host_path,
        _seal_root,
        archive,
        manifest,
        values,
    ) = prepared
    calls: list[tuple[Path, Path | None, bool]] = []

    def verify(
        path: Path,
        sidecar: Path | None,
        same_host: bool,
    ) -> dict[str, object]:
        calls.append((path, sidecar, same_host))
        return copy.deepcopy(values[6] if same_host else values[4])

    seal_prepared(
        prepared,
        lambda _path, _sidecar, same_host: copy.deepcopy(
            values[6] if same_host else values[4]
        ),
    )
    result = BUILDER.build_closure_record(
        workspace=workspace,
        receipt_path=receipt_path,
        sidecar_path=sidecar_path,
        offline_verification_path=offline_path,
        same_host_verification_path=same_host_path,
        sealed_archive_path=archive,
        sealed_manifest_path=manifest,
        output=output,
        _verify=verify,
        _source_policy=POLICY,
    )
    assert calls == [
        (receipt_path, sidecar_path, False),
        (receipt_path, sidecar_path, True),
    ]
    assert result["status"] == "built"
    assert result["advances_to_f0"] is True
    assert result["target_compile_established"] is True
    assert result["runtime_eligible"] is False
    assert output.read_bytes().endswith(b"\n")
    with pytest.raises(BUILDER.ClosureBuildError, match="already exists"):
        BUILDER.build_closure_record(
            workspace=workspace,
            receipt_path=receipt_path,
            sidecar_path=sidecar_path,
            offline_verification_path=offline_path,
            same_host_verification_path=same_host_path,
            sealed_archive_path=archive,
            sealed_manifest_path=manifest,
            output=output,
            _verify=verify,
            _source_policy=POLICY,
        )


@pytest.mark.parametrize(
    "outcome_class",
    [BUILDER.COMPILER_REJECTION_CLASS, BUILDER.INFRASTRUCTURE_FAILURE_CLASS],
)
def test_build_retains_failure_without_advancement(
    outcome_class: str,
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    prepared = prepare_build(tmp_path, monkeypatch, outcome_class=outcome_class)
    (
        workspace,
        output,
        receipt_path,
        sidecar_path,
        offline_path,
        same_host_path,
        _seal_root,
        archive,
        manifest,
        values,
    ) = prepared
    def verifier(
        _receipt: Path,
        _sidecar: Path | None,
        same_host: bool,
    ) -> dict[str, object]:
        return copy.deepcopy(values[6] if same_host else values[4])
    seal_prepared(prepared, verifier)
    result = BUILDER.build_closure_record(
        workspace=workspace,
        receipt_path=receipt_path,
        sidecar_path=sidecar_path,
        offline_verification_path=offline_path,
        same_host_verification_path=same_host_path,
        sealed_archive_path=archive,
        sealed_manifest_path=manifest,
        output=output,
        _verify=verifier,
        _source_policy=POLICY,
    )
    assert result["outcome_class"] == outcome_class
    assert result["advances_to_f0"] is False
    assert result["target_compile_established"] is False
    assert result["runtime_eligible"] is False


def test_production_build_requires_co_resident_repository_workspace(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    prepared = prepare_build(tmp_path, monkeypatch)
    (
        workspace,
        output,
        receipt_path,
        sidecar_path,
        offline_path,
        same_host_path,
        _seal_root,
        archive,
        manifest,
        _values,
    ) = prepared
    with pytest.raises(BUILDER.ClosureBuildError, match="co-resident"):
        BUILDER.build_closure_record(
            workspace=workspace,
            receipt_path=receipt_path,
            sidecar_path=sidecar_path,
            offline_verification_path=offline_path,
            same_host_verification_path=same_host_path,
            sealed_archive_path=archive,
            sealed_manifest_path=manifest,
            output=output,
        )


def test_build_rejects_wrong_output_residency_and_evidence_race(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    prepared = prepare_build(tmp_path, monkeypatch)
    (
        workspace,
        output,
        receipt_path,
        sidecar_path,
        offline_path,
        same_host_path,
        _seal_root,
        archive,
        manifest,
        values,
    ) = prepared
    def verifier(
        _receipt: Path,
        _sidecar: Path | None,
        same_host: bool,
    ) -> dict[str, object]:
        return copy.deepcopy(values[6] if same_host else values[4])
    with pytest.raises(BUILDER.ClosureBuildError, match="exact workspace"):
        BUILDER.build_closure_record(
            workspace=workspace,
            receipt_path=receipt_path,
            sidecar_path=sidecar_path,
            offline_verification_path=offline_path,
            same_host_verification_path=same_host_path,
            sealed_archive_path=archive,
            sealed_manifest_path=manifest,
            output=tmp_path / "wrong.json",
            _verify=verifier,
            _source_policy=POLICY,
        )

    seal_prepared(prepared, verifier)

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
            sealed_archive_path=archive,
            sealed_manifest_path=manifest,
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
    (
        workspace,
        output,
        receipt_path,
        sidecar_path,
        offline_path,
        same_host_path,
        _seal_root,
        archive,
        manifest,
        values,
    ) = prepared
    with pytest.raises(BUILDER.ClosureBuildError, match="source policy"):
        BUILDER.build_closure_record(
            workspace=workspace,
            receipt_path=receipt_path,
            sidecar_path=sidecar_path,
            offline_verification_path=offline_path,
            same_host_verification_path=same_host_path,
            sealed_archive_path=archive,
            sealed_manifest_path=manifest,
            output=output,
            _verify=lambda _receipt, _sidecar, same_host: (
                values[6] if same_host else values[4]
            ),
        )


def test_core_seal_is_canonical_ustar_and_standard_reader_interoperable(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    prepared = prepare_build(tmp_path, monkeypatch)
    values = prepared[9]
    result = seal_prepared(prepared, exact_verifier(values))
    archive = prepared[7]
    manifest_path = prepared[8]
    staging_root = BUILDER.CORE_SEAL_STAGING_ROOT
    assert result["status"] == "sealed"
    assert prepared[6].is_dir()
    assert not staging_root.exists()
    archive_payload = archive.read_bytes()
    manifest = json.loads(manifest_path.read_bytes())
    rows = manifest["members"]
    assert [row["path"] for row in rows] == sorted(
        (row["path"] for row in rows), key=lambda path: path.encode("ascii")
    )
    expected_size = 2 * BUILDER.USTAR_BLOCK_BYTES + sum(
        BUILDER.USTAR_BLOCK_BYTES
        + (
            (row["size_bytes"] + BUILDER.USTAR_BLOCK_BYTES - 1)
            // BUILDER.USTAR_BLOCK_BYTES
        )
        * BUILDER.USTAR_BLOCK_BYTES
        for row in rows
    )
    assert len(archive_payload) == expected_size
    assert archive_payload[-1024:] == b"\0" * 1024
    with tarfile.open(archive, mode="r:") as stream:
        infos = stream.getmembers()
        normalized_names = [
            info.name + ("/" if info.isdir() and not info.name.endswith("/") else "")
            for info in infos
        ]
        assert normalized_names == [row["path"] for row in rows]
        for info, row in zip(infos, rows, strict=True):
            assert info.uid == info.gid == 0
            assert info.uname == info.gname == ""
            assert info.mtime == 0
            assert info.mode == int(row["mode_octal"], 8)
            assert info.size == row["size_bytes"]
            assert info.isdir() is (row["kind"] == "directory")
            assert info.isfile() is (row["kind"] == "file")
            assert info.pax_headers == {}


def test_archive_and_manifest_bytes_are_deterministic_across_output_roots(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    prepared = prepare_build(tmp_path, monkeypatch)
    input_sources = BUILDER._closure_input_sources(
        receipt_path=prepared[2],
        sidecar_path=prepared[3],
        offline_verification_path=prepared[4],
        same_host_verification_path=prepared[5],
    )
    inventory = BUILDER._core_seal_inventory(BUILDER.CAMPAIGN_ROOT, input_sources)
    outputs = []
    manifests = []
    for version in ("v1", "v2"):
        root = tmp_path / version
        root.mkdir()
        archive = root / "seal.tar"
        digest, size = BUILDER._emit_archive_pending(archive, inventory.members)
        outputs.append(archive.read_bytes())
        manifests.append(
            canonical(
                BUILDER._manifest_value(
                    inventory.members,
                    archive_sha256=digest,
                    archive_size_bytes=size,
                )
            )
        )
    assert outputs[0] == outputs[1]
    assert manifests[0] == manifests[1]


def test_generated_manifest_validates_against_frozen_schema(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    jsonschema = pytest.importorskip("jsonschema")
    prepared = prepare_build(tmp_path, monkeypatch)
    seal_prepared(prepared, exact_verifier(prepared[9]))
    manifest = json.loads(prepared[8].read_bytes())
    frozen_schema = json.loads(MANIFEST_SCHEMA_PATH.read_bytes())
    jsonschema.Draft202012Validator.check_schema(frozen_schema)
    assert frozen_schema["properties"]["campaign_root"]["const"] == (
        PRODUCTION_CAMPAIGN_ROOT.as_posix()
    )
    assert frozen_schema["properties"]["policy"]["const"] == (
        PRODUCTION_CORE_SEAL_POLICY
    )
    test_schema = copy.deepcopy(frozen_schema)
    test_schema["properties"]["campaign_root"]["const"] = (
        BUILDER.CAMPAIGN_ROOT.as_posix()
    )
    test_schema["properties"]["policy"]["const"] = BUILDER.CORE_SEAL_POLICY
    jsonschema.Draft202012Validator(test_schema).validate(manifest)


@pytest.mark.parametrize(
    "unsafe",
    [
        "../escape",
        "campaign/../escape",
        "/absolute",
        "campaign\\escape",
        "campa\u00efgn/x",
        "campaign/new\nline",
        "campaign/control-\x01",
        "campaign/del-\x7f",
    ],
)
def test_archive_paths_reject_unsafe_or_nonprintable_names(
    unsafe: str,
) -> None:
    with pytest.raises(BUILDER.ClosureBuildError):
        BUILDER._archive_path(unsafe, directory=False)


def test_long_ustar_paths_are_split_without_extensions() -> None:
    path = "campaign/" + "a" * 120 + "/" + "b" * 90
    safe = BUILDER._archive_path(path, directory=False)
    name, prefix = BUILDER._ustar_name(safe)
    assert len(name) <= 100
    assert len(prefix) <= 155
    assert prefix + b"/" + name == safe.encode("ascii")
    impossible = "campaign/" + "a" * 101
    with pytest.raises(BUILDER.ClosureBuildError, match="USTAR"):
        BUILDER._ustar_name(impossible)


def test_assemble_rejects_core_seal_input_crossbinding_drift() -> None:
    values = artifacts(BUILDER.SUCCESS_CLASS)
    binding = core_binding(values)
    changed_inputs = copy.deepcopy(binding.required_closure_inputs)
    changed_inputs["receipt"]["sha256"] = "0" * 64
    changed = binding._replace(required_closure_inputs=changed_inputs)
    with pytest.raises(BUILDER.ClosureBuildError, match="closure-inputs"):
        BUILDER.assemble_closure_bytes(
            values[0],
            values[1],
            values[2],
            values[3],
            values[5],
            offline_replay_payload=values[3],
            same_host_replay_payload=values[5],
            source_policy=POLICY,
            core_seal=changed,
        )


@pytest.mark.parametrize("tamper", ["header-byte", "trailing-byte"])
def test_close_rejects_archive_byte_and_trailing_tamper(
    tamper: str,
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    prepared = prepare_build(tmp_path, monkeypatch)
    verifier = exact_verifier(prepared[9])
    seal_prepared(prepared, verifier)
    archive = prepared[7]
    payload = bytearray(archive.read_bytes())
    if tamper == "header-byte":
        payload[0] ^= 1
    else:
        payload.extend(b"x")
    write_mode(archive, bytes(payload), 0o600)
    with pytest.raises(BUILDER.ClosureBuildError):
        close_prepared(prepared, verifier)
    assert not prepared[1].exists()


@pytest.mark.parametrize(
    "tamper",
    [
        "archive-hash",
        "extra-key",
        "input-hash",
        "member-count",
        "member-mode",
        "member-order",
        "members-hash",
        "noncanonical",
    ],
)
def test_close_rejects_manifest_semantic_and_encoding_tamper(
    tamper: str,
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    prepared = prepare_build(tmp_path, monkeypatch)
    verifier = exact_verifier(prepared[9])
    seal_prepared(prepared, verifier)
    manifest_path = prepared[8]
    manifest = json.loads(manifest_path.read_bytes())
    if tamper == "archive-hash":
        manifest["archive"]["sha256"] = "0" * 64
    elif tamper == "extra-key":
        manifest["unexpected"] = False
    elif tamper == "input-hash":
        manifest["required_closure_inputs"]["receipt"]["sha256"] = "0" * 64
    elif tamper == "member-count":
        manifest["member_count"] += 1
    elif tamper == "member-mode":
        current_mode = manifest["members"][0]["mode_octal"]
        manifest["members"][0]["mode_octal"] = (
            "0000" if current_mode != "0000" else "0001"
        )
    elif tamper == "member-order":
        manifest["members"] = list(reversed(manifest["members"]))
    elif tamper == "members-hash":
        manifest["members_sha256"] = "0" * 64
    if tamper == "noncanonical":
        payload = prepared[8].read_bytes() + b" "
    else:
        payload = canonical(manifest)
    write_mode(manifest_path, payload, 0o600)
    with pytest.raises(BUILDER.ClosureBuildError):
        close_prepared(prepared, verifier)
    assert not prepared[1].exists()


@pytest.mark.parametrize("case", ["extra", "missing-archive", "missing-manifest"])
def test_close_rejects_incomplete_or_residual_seal_namespace(
    case: str,
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    prepared = prepare_build(tmp_path, monkeypatch)
    verifier = exact_verifier(prepared[9])
    seal_prepared(prepared, verifier)
    if case == "extra":
        write_mode(prepared[6] / "unexpected", b"residue\n", 0o600)
    elif case == "missing-archive":
        prepared[7].unlink()
    else:
        prepared[8].unlink()
    with pytest.raises(BUILDER.ClosureBuildError, match="namespace|unavailable"):
        close_prepared(prepared, verifier)
    assert not prepared[1].exists()


def test_close_without_seal_does_not_create_or_repair_it(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    prepared = prepare_build(tmp_path, monkeypatch)
    with pytest.raises(BUILDER.ClosureBuildError):
        close_prepared(prepared, exact_verifier(prepared[9]))
    assert not prepared[6].exists()
    assert not BUILDER.CORE_SEAL_STAGING_ROOT.exists()
    assert not prepared[1].exists()


@pytest.mark.parametrize(
    "phase",
    [
        "_atomic_publish_no_replace",
        "_compare_canonical_archive",
        "_core_seal_validation",
        "_emit_archive_pending",
        "_publish_staging_directory_no_replace",
    ],
)
def test_failed_staging_is_retained_and_never_retried_automatically(
    phase: str,
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    prepared = prepare_build(tmp_path, monkeypatch)
    verifier = exact_verifier(prepared[9])
    original = getattr(BUILDER, phase)

    def fail(*args: object, **kwargs: object) -> object:
        del args, kwargs
        raise BUILDER.ClosureBuildError(f"injected {phase} failure")

    monkeypatch.setattr(BUILDER, phase, fail)
    with pytest.raises(BUILDER.ClosureBuildError, match="injected"):
        seal_prepared(prepared, verifier)
    assert not prepared[6].exists()
    assert BUILDER.CORE_SEAL_STAGING_ROOT.is_dir()
    with pytest.raises(BUILDER.ClosureBuildError, match="staging namespace"):
        seal_prepared(prepared, verifier)
    monkeypatch.setattr(BUILDER, phase, original)


def test_final_seal_root_collision_fails_without_replacement(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    prepared = prepare_build(tmp_path, monkeypatch)
    prepared[6].mkdir()
    if os.name == "posix":
        prepared[6].chmod(0o700)
    sentinel = prepared[6] / "sentinel"
    write_mode(sentinel, b"keep\n", 0o600)
    with pytest.raises(BUILDER.ClosureBuildError, match="final namespace"):
        seal_prepared(prepared, exact_verifier(prepared[9]))
    assert sentinel.read_bytes() == b"keep\n"
    assert not BUILDER.CORE_SEAL_STAGING_ROOT.exists()


def test_external_verification_records_are_exactly_duplicated_in_seal(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    prepared = prepare_build(tmp_path, monkeypatch)
    assert prepared[4].parent != BUILDER.CAMPAIGN_ROOT
    assert prepared[5].parent != BUILDER.CAMPAIGN_ROOT
    seal_prepared(prepared, exact_verifier(prepared[9]))
    manifest = json.loads(prepared[8].read_bytes())
    by_path = {row["path"]: row for row in manifest["members"]}
    for role, binding in manifest["required_closure_inputs"].items():
        row = by_path[binding["archive_path"]]
        assert row["sha256"] == binding["sha256"], role
        assert row["size_bytes"] == binding["size_bytes"], role


def test_verification_path_alias_is_rejected(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    prepared = prepare_build(tmp_path, monkeypatch)
    alias_root = tmp_path / "alias"
    alias_root.mkdir()
    alias = alias_root / BUILDER.OFFLINE_VERIFICATION_NAME
    try:
        alias.symlink_to(prepared[4])
    except OSError:
        pytest.skip("symbolic-link creation is unavailable")
    with pytest.raises(BUILDER.ClosureBuildError, match="traverses a link"):
        BUILDER.seal_core_evidence(
            workspace=prepared[0],
            receipt_path=prepared[2],
            sidecar_path=prepared[3],
            offline_verification_path=alias,
            same_host_verification_path=prepared[5],
            seal_root=prepared[6],
            archive=prepared[7],
            manifest=prepared[8],
            _verify=exact_verifier(prepared[9]),
            _source_policy=POLICY,
        )
    assert not prepared[6].exists()


def test_cli_requires_explicit_separate_seal_and_close_modes() -> None:
    parser = BUILDER._parser()
    with pytest.raises(SystemExit):
        parser.parse_args([])
    common = [
        "--workspace",
        "w",
        "--receipt",
        "r",
        "--sidecar",
        "s",
        "--offline-verification",
        "o",
        "--same-host-verification",
        "h",
    ]
    sealed = parser.parse_args(
        ["seal-core", *common, "--seal-root", "z", "--archive", "a", "--manifest", "m"]
    )
    closed = parser.parse_args(
        ["close", *common, "--sealed-archive", "a", "--sealed-manifest", "m", "--output", "c"]
    )
    assert sealed.mode == "seal-core" and not hasattr(sealed, "output")
    assert closed.mode == "close" and not hasattr(closed, "seal_root")
    with pytest.raises(SystemExit):
        parser.parse_args(["close", *common, "--archive", "a", "--manifest", "m"])


@pytest.mark.parametrize(
    "kind",
    [
        "add",
        "remove",
        "rename",
        pytest.param(
            "mode",
            marks=pytest.mark.skipif(os.name != "posix", reason="POSIX mode semantics"),
        ),
    ],
)
def test_seal_rejects_add_remove_rename_and_mode_races(
    kind: str,
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    prepared = prepare_build(tmp_path, monkeypatch)
    target = prepared[2].parent / "source" / "target.bin"
    original = BUILDER._emit_archive_pending

    def emit(path: Path, members: list[object]) -> tuple[str, int]:
        result = original(path, members)
        if kind == "add":
            write_mode(prepared[2].parent / "race-added", b"race\n", 0o600)
        elif kind == "remove":
            target.unlink()
        elif kind == "rename":
            target.rename(target.with_name("renamed.bin"))
        else:
            target.chmod(0o400)
        return result

    monkeypatch.setattr(BUILDER, "_emit_archive_pending", emit)
    with pytest.raises(BUILDER.ClosureBuildError, match="changed|binding"):
        seal_prepared(prepared, exact_verifier(prepared[9]))
    assert not prepared[6].exists()
    assert BUILDER.CORE_SEAL_STAGING_ROOT.exists()


@pytest.mark.parametrize("boundary", ["before-rename", "after-rename"])
@pytest.mark.parametrize("member", ["archive", "manifest"])
def test_seal_rejects_member_mutation_across_directory_rename_boundary(
    boundary: str,
    member: str,
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    prepared = prepare_build(tmp_path, monkeypatch)
    original = BUILDER._publish_staging_directory_no_replace

    def publish(staging_root: Path, final_root: Path, **kwargs: object) -> object:
        root = staging_root if boundary == "before-rename" else final_root
        name = (
            BUILDER.CORE_SEAL_ARCHIVE_NAME
            if member == "archive"
            else BUILDER.CORE_SEAL_MANIFEST_NAME
        )
        if boundary == "before-rename":
            target = root / name
            write_mode(target, target.read_bytes() + b"x", 0o600)
        result = original(staging_root, final_root, **kwargs)
        if boundary == "after-rename":
            target = root / name
            write_mode(target, target.read_bytes() + b"x", 0o600)
        return result

    monkeypatch.setattr(BUILDER, "_publish_staging_directory_no_replace", publish)
    with pytest.raises(BUILDER.ClosureBuildError):
        seal_prepared(prepared, exact_verifier(prepared[9]))
    assert prepared[6].exists()
    assert not BUILDER.CORE_SEAL_STAGING_ROOT.exists()


def test_seal_rejects_whole_staging_root_swap_before_rename(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    prepared = prepare_build(tmp_path, monkeypatch)
    original = BUILDER._publish_staging_directory_no_replace

    def publish(staging_root: Path, final_root: Path, **kwargs: object) -> object:
        displaced = staging_root.with_name(f"{staging_root.name}.displaced")
        staging_root.rename(displaced)
        staging_root.mkdir()
        if os.name == "posix":
            staging_root.chmod(0o700)
        return original(staging_root, final_root, **kwargs)

    monkeypatch.setattr(BUILDER, "_publish_staging_directory_no_replace", publish)
    with pytest.raises(BUILDER.ClosureBuildError, match="identity changed"):
        seal_prepared(prepared, exact_verifier(prepared[9]))
    assert not prepared[6].exists()
    assert BUILDER.CORE_SEAL_STAGING_ROOT.exists()


def test_seal_rejects_staging_residue_created_during_final_validation(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    prepared = prepare_build(tmp_path, monkeypatch)
    original = BUILDER._validate_complete_seal_namespace

    def validate(seal_root: Path, *args: object, **kwargs: object) -> object:
        result = original(seal_root, *args, **kwargs)
        if seal_root == prepared[6]:
            BUILDER.CORE_SEAL_STAGING_ROOT.mkdir()
            if os.name == "posix":
                BUILDER.CORE_SEAL_STAGING_ROOT.chmod(0o700)
        return result

    monkeypatch.setattr(BUILDER, "_validate_complete_seal_namespace", validate)
    with pytest.raises(BUILDER.ClosureBuildError, match="staging residue"):
        seal_prepared(prepared, exact_verifier(prepared[9]))
    assert prepared[6].exists()
    assert BUILDER.CORE_SEAL_STAGING_ROOT.exists()


@pytest.mark.parametrize(
    "kind",
    [
        "add",
        "remove",
        "rename",
        pytest.param(
            "mode",
            marks=pytest.mark.skipif(os.name != "posix", reason="POSIX mode semantics"),
        ),
    ],
)
def test_close_rejects_add_remove_rename_and_mode_races(
    kind: str,
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    prepared = prepare_build(tmp_path, monkeypatch)
    verifier = exact_verifier(prepared[9])
    seal_prepared(prepared, verifier)
    target = prepared[2].parent / "source" / "target.bin"
    original = BUILDER._core_seal_validation
    calls = 0

    def validate(**kwargs: object) -> object:
        nonlocal calls
        result = original(**kwargs)
        calls += 1
        if calls == 1:
            if kind == "add":
                write_mode(prepared[2].parent / "race-added", b"race\n", 0o600)
            elif kind == "remove":
                target.unlink()
            elif kind == "rename":
                target.rename(target.with_name("renamed.bin"))
            else:
                target.chmod(0o400)
        return result

    monkeypatch.setattr(BUILDER, "_core_seal_validation", validate)
    with pytest.raises(BUILDER.ClosureBuildError):
        close_prepared(prepared, verifier)
    assert not prepared[1].exists()


@pytest.mark.parametrize(
    "mutation",
    [
        "campaign-add",
        "campaign-remove",
        pytest.param(
            "campaign-mode",
            marks=pytest.mark.skipif(os.name != "posix", reason="POSIX mode semantics"),
        ),
        "archive-replace",
        "manifest-replace",
        "seal-residue",
    ],
)
def test_close_stages_and_fsyncs_before_terminal_evidence_checks(
    mutation: str,
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    prepared = prepare_build(tmp_path, monkeypatch)
    verifier = exact_verifier(prepared[9])
    seal_prepared(prepared, verifier)
    original = BUILDER._stage_payload_no_replace
    target = prepared[2].parent / "source" / "target.bin"

    def stage(*args: object, **kwargs: object) -> object:
        staged = original(*args, **kwargs)
        if mutation == "campaign-add":
            write_mode(prepared[2].parent / "late-add", b"late\n", 0o600)
        elif mutation == "campaign-remove":
            target.unlink()
        elif mutation == "campaign-mode":
            target.chmod(0o400)
        elif mutation == "archive-replace":
            replace_with_same_bytes(prepared[7])
        elif mutation == "manifest-replace":
            replace_with_same_bytes(prepared[8])
        else:
            write_mode(prepared[6] / "late-residue", b"late\n", 0o600)
        return staged

    monkeypatch.setattr(BUILDER, "_stage_payload_no_replace", stage)
    with pytest.raises(BUILDER.ClosureBuildError):
        close_prepared(prepared, verifier)
    assert not prepared[1].exists()
    assert list(prepared[1].parent.glob(f".{prepared[1].name}.*")) == []


def test_close_rejects_late_staging_root_appearance_before_commit(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    prepared = prepare_build(tmp_path, monkeypatch)
    verifier = exact_verifier(prepared[9])
    seal_prepared(prepared, verifier)
    original = BUILDER._require_staged_publication_fingerprint

    def continuity(*args: object, **kwargs: object) -> None:
        original(*args, **kwargs)
        BUILDER.CORE_SEAL_STAGING_ROOT.mkdir()
        if os.name == "posix":
            BUILDER.CORE_SEAL_STAGING_ROOT.chmod(0o700)

    monkeypatch.setattr(BUILDER, "_require_staged_publication_fingerprint", continuity)
    with pytest.raises(BUILDER.ClosureBuildError, match="staging residue"):
        close_prepared(prepared, verifier)
    assert not prepared[1].exists()


@pytest.mark.parametrize("mode", ["seal", "close"])
def test_authenticated_input_replacement_before_inventory_fails_crossbinding(
    mode: str,
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    prepared = prepare_build(tmp_path, monkeypatch)
    verifier = exact_verifier(prepared[9])
    if mode == "close":
        seal_prepared(prepared, verifier)
    original = BUILDER._core_seal_inventory
    calls = 0

    def inventory(*args: object, **kwargs: object) -> object:
        nonlocal calls
        calls += 1
        if calls == 1:
            write_mode(prepared[4], prepared[4].read_bytes() + b"x", 0o600)
        return original(*args, **kwargs)

    monkeypatch.setattr(BUILDER, "_core_seal_inventory", inventory)
    with pytest.raises(BUILDER.ClosureBuildError, match="closure-input binding"):
        if mode == "seal":
            seal_prepared(prepared, verifier)
        else:
            close_prepared(prepared, verifier)
    assert not prepared[1].exists()
    if mode == "seal":
        assert not prepared[6].exists()


@pytest.mark.parametrize("mode", ["seal", "close"])
def test_same_byte_authenticated_input_replacement_fails_path_custody(
    mode: str,
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    prepared = prepare_build(tmp_path, monkeypatch)
    verifier = exact_verifier(prepared[9])
    if mode == "close":
        seal_prepared(prepared, verifier)
    original = BUILDER._core_seal_inventory
    calls = 0

    def inventory(*args: object, **kwargs: object) -> object:
        nonlocal calls
        calls += 1
        if calls == 1:
            replace_with_same_bytes(prepared[4])
        return original(*args, **kwargs)

    monkeypatch.setattr(BUILDER, "_core_seal_inventory", inventory)
    with pytest.raises(BUILDER.ClosureBuildError, match="path identity"):
        if mode == "seal":
            seal_prepared(prepared, verifier)
        else:
            close_prepared(prepared, verifier)
    assert not prepared[1].exists()
    if mode == "seal":
        assert not prepared[6].exists()


@pytest.mark.parametrize("target_name", ["archive", "manifest"])
def test_close_rejects_seal_replacement_between_initial_and_final_validation(
    target_name: str,
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    prepared = prepare_build(tmp_path, monkeypatch)
    verifier = exact_verifier(prepared[9])
    seal_prepared(prepared, verifier)
    original = BUILDER._core_seal_validation
    calls = 0

    def validate(**kwargs: object) -> object:
        nonlocal calls
        result = original(**kwargs)
        calls += 1
        if calls == 1:
            target = prepared[7] if target_name == "archive" else prepared[8]
            write_mode(target, target.read_bytes() + b"x", 0o600)
        return result

    monkeypatch.setattr(BUILDER, "_core_seal_validation", validate)
    with pytest.raises(BUILDER.ClosureBuildError):
        close_prepared(prepared, verifier)
    assert not prepared[1].exists()


def test_close_rejects_late_campaign_add_during_final_binding(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    prepared = prepare_build(tmp_path, monkeypatch)
    verifier = exact_verifier(prepared[9])
    seal_prepared(prepared, verifier)
    original = BUILDER._core_seal_validation
    calls = 0

    def validate(**kwargs: object) -> object:
        nonlocal calls
        result = original(**kwargs)
        calls += 1
        if calls == 2:
            write_mode(prepared[2].parent / "late-add", b"late\n", 0o600)
        return result

    monkeypatch.setattr(BUILDER, "_core_seal_validation", validate)
    with pytest.raises(BUILDER.ClosureBuildError, match="census"):
        close_prepared(prepared, verifier)
    assert not prepared[1].exists()


def test_close_rejects_seal_replacement_during_final_census(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    prepared = prepare_build(tmp_path, monkeypatch)
    verifier = exact_verifier(prepared[9])
    seal_prepared(prepared, verifier)
    original = BUILDER._require_cheap_inventory_continuity

    def census(*args: object, **kwargs: object) -> None:
        original(*args, **kwargs)
        write_mode(prepared[7], prepared[7].read_bytes() + b"x", 0o600)

    monkeypatch.setattr(BUILDER, "_require_cheap_inventory_continuity", census)
    with pytest.raises(BUILDER.ClosureBuildError, match="seal path identity"):
        close_prepared(prepared, verifier)
    assert not prepared[1].exists()


def test_close_rejects_extra_seal_member_added_at_final_namespace_boundary(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    prepared = prepare_build(tmp_path, monkeypatch)
    verifier = exact_verifier(prepared[9])
    seal_prepared(prepared, verifier)
    original = BUILDER._require_seal_path_continuity

    def continuity(*args: object, **kwargs: object) -> None:
        original(*args, **kwargs)
        write_mode(prepared[6] / "late-residue", b"late\n", 0o600)

    monkeypatch.setattr(BUILDER, "_require_seal_path_continuity", continuity)
    with pytest.raises(BUILDER.ClosureBuildError, match="residue"):
        close_prepared(prepared, verifier)
    assert not prepared[1].exists()


@pytest.mark.parametrize("member", ["archive", "manifest"])
def test_close_rejects_same_name_seal_replacement_at_final_namespace_boundary(
    member: str,
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    prepared = prepare_build(tmp_path, monkeypatch)
    verifier = exact_verifier(prepared[9])
    seal_prepared(prepared, verifier)
    original = BUILDER._require_seal_path_continuity

    def continuity(*args: object, **kwargs: object) -> None:
        original(*args, **kwargs)
        replace_with_same_bytes(prepared[7] if member == "archive" else prepared[8])

    monkeypatch.setattr(BUILDER, "_require_seal_path_continuity", continuity)
    with pytest.raises(BUILDER.ClosureBuildError, match="member identity"):
        close_prepared(prepared, verifier)
    assert not prepared[1].exists()


def test_seal_rejects_staged_manifest_replacement_during_final_census(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    prepared = prepare_build(tmp_path, monkeypatch)
    original = BUILDER._require_cheap_inventory_continuity

    def census(*args: object, **kwargs: object) -> None:
        original(*args, **kwargs)
        staged_manifest = (
            BUILDER.CORE_SEAL_STAGING_ROOT / BUILDER.CORE_SEAL_MANIFEST_NAME
        )
        write_mode(staged_manifest, staged_manifest.read_bytes() + b"x", 0o600)

    monkeypatch.setattr(BUILDER, "_require_cheap_inventory_continuity", census)
    with pytest.raises(BUILDER.ClosureBuildError, match="seal path identity"):
        seal_prepared(prepared, exact_verifier(prepared[9]))
    assert not prepared[6].exists()
    assert BUILDER.CORE_SEAL_STAGING_ROOT.exists()


@pytest.mark.parametrize(
    "kind",
    [
        "hardlink",
        "symlink",
        pytest.param(
            "fifo",
            marks=pytest.mark.skipif(os.name != "posix", reason="POSIX FIFO"),
        ),
    ],
)
def test_seal_rejects_hardlink_symlink_and_special_file(
    kind: str,
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    prepared = prepare_build(tmp_path, monkeypatch)
    campaign = prepared[2].parent
    target = campaign / "source" / "target.bin"
    candidate = campaign / f"unsafe-{kind}"
    if kind == "hardlink":
        os.link(target, candidate)
    elif kind == "symlink":
        try:
            candidate.symlink_to(target)
        except OSError:
            pytest.skip("symbolic-link creation is unavailable")
    else:
        os.mkfifo(candidate)
    with pytest.raises(BUILDER.ClosureBuildError):
        seal_prepared(prepared, exact_verifier(prepared[9]))
    assert not prepared[6].exists()


def test_remaining_regular_byte_budget_is_passed_before_hash(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    campaign = tmp_path / "campaign"
    campaign.mkdir()
    if os.name == "posix":
        campaign.chmod(0o700)
    target = campaign / "only.bin"
    write_mode(target, b"1234", 0o600)
    monkeypatch.setattr(BUILDER, "MAX_SEAL_REGULAR_BYTES", 4)
    original = BUILDER._hash_stable_regular

    def grow(path: Path, **kwargs: object) -> object:
        if path == target:
            write_mode(target, b"12345", 0o600)
        return original(path, **kwargs)

    monkeypatch.setattr(BUILDER, "_hash_stable_regular", grow)
    with pytest.raises(BUILDER.ClosureBuildError, match="byte bound"):
        BUILDER._inventory_campaign(campaign)


def test_member_bound_is_checked_before_file_hash(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    campaign = tmp_path / "campaign"
    campaign.mkdir()
    write_mode(campaign / "file", b"x", 0o600)
    monkeypatch.setattr(BUILDER, "MAX_SEAL_MEMBERS", 1)
    calls = 0

    def unexpected_hash(*args: object, **kwargs: object) -> object:
        nonlocal calls
        calls += 1
        raise AssertionError("hash must not run beyond member budget")

    monkeypatch.setattr(BUILDER, "_hash_stable_regular", unexpected_hash)
    with pytest.raises(BUILDER.ClosureBuildError, match="member bound"):
        BUILDER._inventory_campaign(campaign)
    assert calls == 0


@pytest.mark.parametrize("mode", ["full", "cheap"])
def test_directory_enumeration_stops_at_member_bound_before_sort_or_hash(
    mode: str,
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    campaign = tmp_path / "campaign"
    campaign.mkdir()
    if os.name == "posix":
        campaign.chmod(0o700)
    for index in range(6):
        write_mode(campaign / f"file-{index}", b"x", 0o600)
    expected = BUILDER._inventory_campaign(campaign)
    original_scandir = BUILDER.os.scandir
    yielded = 0
    hash_calls = 0

    class CountingScandir:
        def __init__(self, path: Path) -> None:
            self._iterator = original_scandir(path)

        def __enter__(self) -> "CountingScandir":
            self._iterator.__enter__()
            return self

        def __exit__(self, *args: object) -> object:
            return self._iterator.__exit__(*args)

        def __iter__(self) -> "CountingScandir":
            return self

        def __next__(self) -> os.DirEntry[str]:
            nonlocal yielded
            entry = next(self._iterator)
            yielded += 1
            return entry

    def count_scandir(path: Path) -> CountingScandir:
        return CountingScandir(path)

    def unexpected_hash(*args: object, **kwargs: object) -> object:
        nonlocal hash_calls
        hash_calls += 1
        raise AssertionError("hash must not run after enumeration exceeds cap")

    monkeypatch.setattr(BUILDER, "MAX_SEAL_MEMBERS", 2)
    monkeypatch.setattr(BUILDER.os, "scandir", count_scandir)
    monkeypatch.setattr(BUILDER, "_hash_stable_regular", unexpected_hash)
    with pytest.raises(BUILDER.ClosureBuildError, match="member bound"):
        if mode == "full":
            BUILDER._inventory_campaign(campaign)
        else:
            BUILDER._require_cheap_inventory_continuity(
                expected,
                campaign_root=campaign,
                input_sources={},
                context="bounded test",
            )
    assert yielded == 2
    assert hash_calls == 0


@pytest.mark.parametrize("mode", ["full", "cheap"])
def test_nested_directory_enumeration_shares_one_global_pending_budget(
    mode: str,
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    campaign = tmp_path / "campaign"
    for name in ("a", "b", "c"):
        (campaign / name).mkdir(parents=True, exist_ok=True)
    write_mode(campaign / "a" / "child", b"x", 0o600)
    if os.name == "posix":
        campaign.chmod(0o700)
        for name in ("a", "b", "c"):
            (campaign / name).chmod(0o700)
    expected = BUILDER._inventory_campaign(campaign)
    monkeypatch.setattr(BUILDER, "MAX_SEAL_MEMBERS", 4)
    with pytest.raises(BUILDER.ClosureBuildError, match="member bound"):
        if mode == "full":
            BUILDER._inventory_campaign(campaign)
        else:
            BUILDER._require_cheap_inventory_continuity(
                expected,
                campaign_root=campaign,
                input_sources={},
                context="nested bounded test",
            )


def test_cumulative_regular_byte_bound_fails_before_second_hash(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    campaign = tmp_path / "campaign"
    campaign.mkdir()
    if os.name == "posix":
        campaign.chmod(0o700)
    write_mode(campaign / "a", b"123", 0o600)
    write_mode(campaign / "b", b"456", 0o600)
    monkeypatch.setattr(BUILDER, "MAX_SEAL_REGULAR_BYTES", 5)
    original_hash = BUILDER._hash_stable_regular
    hashed: list[Path] = []

    def count_hash(path: Path, **kwargs: object) -> object:
        hashed.append(path)
        return original_hash(path, **kwargs)

    monkeypatch.setattr(BUILDER, "_hash_stable_regular", count_hash)
    with pytest.raises(BUILDER.ClosureBuildError, match="byte budget"):
        BUILDER._inventory_campaign(campaign)
    assert hashed == [campaign / "a"]


def test_pending_archive_no_replace_publication_preserves_identity(
    tmp_path: Path,
) -> None:
    pending = tmp_path / ".archive.pending"
    output = tmp_path / "archive.tar"
    write_mode(pending, b"archive-bytes", 0o600)
    before = pending.stat()
    BUILDER._publish_pending_no_replace(pending, output)
    assert not pending.exists()
    assert output.read_bytes() == b"archive-bytes"
    assert output.stat().st_ino == before.st_ino
    assert output.stat().st_nlink == 1


@pytest.mark.parametrize("outcome_class", sorted(BUILDER.OUTCOME_CLASSES))
def test_every_outcome_requires_a_preexisting_seal(
    outcome_class: str,
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    prepared = prepare_build(tmp_path, monkeypatch, outcome_class=outcome_class)
    with pytest.raises(BUILDER.ClosureBuildError):
        close_prepared(prepared, exact_verifier(prepared[9]))
    assert not prepared[1].exists()


def test_schema_is_closed_outcome_sensitive_and_runtime_ineligible() -> None:
    schema = json.loads(SCHEMA_PATH.read_bytes())
    assert schema["$schema"] == "https://json-schema.org/draft/2020-12/schema"
    assert schema["additionalProperties"] is False
    assert schema["properties"]["schema"]["const"] == BUILDER.SCHEMA
    authority = schema["$defs"]["authority"]["properties"]
    assert authority["compiler_observation"] == {"const": True}
    for key in (
        "chemistry_claim",
        "execution",
        "performance_claim",
        "runtime_launch",
        "simulator_launch",
        "trusted_compile",
        "wse_launch",
    ):
        assert authority[key] == {"const": False}
    assert schema["properties"]["compiled_output"]["properties"][
        "runtime_eligible"
    ] == {"const": False}
    verification = schema["properties"]["verification"]["properties"]
    assert verification["raw_advances_to_f0"] == {"const": False}
    assert verification["raw_target_compile_established"] == {"const": False}
    success_then = schema["allOf"][0]["then"]["properties"]
    rejection_then = schema["allOf"][1]["then"]["properties"]
    infrastructure_then = schema["allOf"][2]["then"]["properties"]
    assert success_then["advances_to_f0"] == {"const": True}
    assert success_then["nonadvancing"] == {"const": False}
    assert rejection_then["advances_to_f0"] == {"const": False}
    assert rejection_then["nonadvancing"] == {"const": True}
    assert infrastructure_then["advances_to_f0"] == {"const": False}
    assert infrastructure_then["nonadvancing"] == {"const": True}


def test_schema_validates_all_three_exact_builder_records() -> None:
    jsonschema = pytest.importorskip("jsonschema")
    schema = json.loads(SCHEMA_PATH.read_bytes())
    validator = jsonschema.Draft202012Validator(schema)
    validator.check_schema(schema)
    for outcome_class in BUILDER.OUTCOME_CLASSES:
        _payload, record = assemble(artifacts(outcome_class))
        validator.validate(record)


def test_new_builder_test_and_schema_have_canonical_text_bytes() -> None:
    for path in (MODULE_PATH, Path(__file__), SCHEMA_PATH, MANIFEST_SCHEMA_PATH):
        payload = path.read_bytes()
        assert payload.endswith(b"\n")
        assert not payload.startswith(b"\xef\xbb\xbf")
        assert b"\r" not in payload
        payload.decode("ascii")
        assert all(line == line.rstrip(b" \t") for line in payload.splitlines())
