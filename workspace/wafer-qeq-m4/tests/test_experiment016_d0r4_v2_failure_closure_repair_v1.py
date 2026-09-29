from __future__ import annotations

import copy
import hashlib
import importlib.util
import json
import sys
from pathlib import Path
from types import SimpleNamespace

import pytest

ROOT = Path(__file__).resolve().parents[1]
MODULE_PATH = ROOT / "tools/build_exp016_d0r4_v2_failure_closure_repair_v1.py"
SPEC = importlib.util.spec_from_file_location(
    "_waferqeq_test_exp016_d0r4_v2_failure_closure_repair_v1",
    MODULE_PATH,
)
assert SPEC is not None and SPEC.loader is not None
BUILDER = importlib.util.module_from_spec(SPEC)
sys.modules[SPEC.name] = BUILDER
SPEC.loader.exec_module(BUILDER)


def test_closure_dependency_pins_match_exact_bytes() -> None:
    verifier = (ROOT / BUILDER.VERIFIER_RELATIVE_PATH).read_bytes()
    sealer = (ROOT / BUILDER.SEALER_RELATIVE_PATH).read_bytes()
    assert hashlib.sha256(verifier).hexdigest() == BUILDER.VERIFIER_SHA256
    assert hashlib.sha256(sealer).hexdigest() == BUILDER.SEALER_SHA256


def verification(*, same_host: bool) -> dict[str, object]:
    repository = (
        {
            "commit": "a" * 40,
            "detached_head": True,
            "origin": "https://github.com/eyupbasaran/wafer-qeq.git",
            "parent": "6505b9e32a3d93d36a2d0bf220ff047d4af10a34",
            "tag": "private-d0r4-exp016-failure-closure-repair-v1",
            "tag_object": "b" * 40,
            "tree": "c" * 40,
            "worktree_clean": True,
        }
        if same_host
        else None
    )
    return {
        "authority": {
            "advances_to_f0": False,
            "chemistry_claim": False,
            "compiler_observation_authenticated": False,
            "eligible_for_f0_closure": False,
            "execution": False,
            "output_custody_authenticated": False,
            "performance_claim": False,
            "runtime_launch": False,
            "simulator_launch": False,
            "target_compile_established": False,
            "trusted_compile": False,
            "wse_launch": False,
        },
        "claim_sha256": "a7f21de0bbcb0f6f1f17f978c8aee633f1d73e643499c80f80cabc29e1495f8b",
        "failure_predicate": {
            "compile_exit_status": 0,
            "compiler_invocations": 1,
            "failing_path": "/home/ubuntu/wafer-qeq-evidence/exp016-d0r4-target-compile-v2/run-001/source/out/out.json",
            "reason": "file-writable-by-others",
            "step": "identity",
            "version_probe_invocations": 1,
        },
        "frozen_verifier_rejection": {
            "exception_message": "terminal reason does not match recorded stage",
            "exception_type": "VerificationError",
            "frozen_verifier_sha256": "34abcdb535e74f2bebafe08d164197c61f7f1aed67e8f03022f7b8c7242e6924",
            "reproduced": True,
        },
        "mode": "same-host" if same_host else "offline",
        "nonadvancing": True,
        "original_source": {
            "commit": "6505b9e32a3d93d36a2d0bf220ff047d4af10a34",
            "tag": "private-d0r4-exp016-target-source-v2",
            "tag_object": "f38d09275ea9faabf38bad6df7d98d1f23a13b2c",
            "tree": "d5fb587196f57ddd5c1d1d6b9f9cb8b9b92f8124",
        },
        "receipt_sha256": "6cc24139b58166ddb1e1600b77cb9b9d60487338168ea3621ed002a98681d5f3",
        "repair_tool_custody": {
            "controls": [{"path": "tool", "sha256": "d" * 64, "size_bytes": 1}],
            "repository": repository,
        },
        "same_host_checks_performed": same_host,
        "same_host_relevant_processes": [] if same_host else None,
        "schema": "waferqeq.experiment016.d0r4-v2-failure-verification-repair.v1",
        "sidecar_sha256": "73a96b21f865e5e9393434743ebd17d6b77dd31b140ef1c23fa95017b0b38af3",
        "status": "verified-d0r4-v2-output-permission-failure-only",
        "version": 1,
    }


def validate_fake_verification(value: dict[str, object], *, same_host: bool) -> object:
    if value["same_host_checks_performed"] is not same_host or value[
        "same_host_relevant_processes"
    ] != ([] if same_host else None):
        raise BUILDER.FailureClosureError("fake verification differs")
    return value


FAKE_VERIFIER = SimpleNamespace(
    AUTHORITY=verification(same_host=False)["authority"],
    EXPECTED_RECEIPT_SHA256="6cc24139b58166ddb1e1600b77cb9b9d60487338168ea3621ed002a98681d5f3",
    FAILING_PATH="/home/ubuntu/wafer-qeq-evidence/exp016-d0r4-target-compile-v2/run-001/source/out/out.json",
    FAILURE_CODE="file-writable-by-others",
    FAILURE_STEP="identity",
    RESULT_SCHEMA="waferqeq.experiment016.d0r4-v2-failure-verification-repair.v1",
    RESULT_STATUS="verified-d0r4-v2-output-permission-failure-only",
    RESULT_VERSION=1,
    _strict_json=lambda payload, **_kwargs: json.loads(payload),
    validate_exact_failure_predicate=lambda _value: {"valid": True},
    validate_verification_result=validate_fake_verification,
)


def artifacts() -> tuple[dict[str, object], dict[str, bytes], dict[str, object]]:
    offline = verification(same_host=False)
    same_host = verification(same_host=True)
    files = {
        "closure-inputs/verification-offline.json": BUILDER.canonical_json_bytes(offline)
        + b"\n",
        "closure-inputs/verification-same-host.json": BUILDER.canonical_json_bytes(
            same_host
        )
        + b"\n",
        "closure-inputs/exp016-d0r4-target-compile-receipt.json": b"{}",
    }
    exact = {
        "closure-inputs/attempt.claim": (
            "a7f21de0bbcb0f6f1f17f978c8aee633f1d73e643499c80f80cabc29e1495f8b",
            55,
        ),
        "closure-inputs/exp016-d0r4-target-compile-receipt.json": (
            "6cc24139b58166ddb1e1600b77cb9b9d60487338168ea3621ed002a98681d5f3",
            533_996,
        ),
        "closure-inputs/exp016-d0r4-target-compile-receipt.sha256": (
            "73a96b21f865e5e9393434743ebd17d6b77dd31b140ef1c23fa95017b0b38af3",
            106,
        ),
        "closure-inputs/frozen-verifier-replay.exit-status": (
            "6b86b273ff34fce19d6b804eff5a3f5747ada4eaa22f1d49c01e52ddb7875b4b",
            1,
        ),
        "closure-inputs/frozen-verifier-replay.stderr": (
            "a93e7bb464ea6d3e2f4704c5f103110eaff0b85ea7c11894b78c9494b89279c3",
            1_230,
        ),
        "closure-inputs/frozen-verifier-replay.stdout": (
            "e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855",
            0,
        ),
        "closure-inputs/quarantine-inventory-v1.json": (
            "669dc0b39484106caf3e452b7509ed1565e6453c09c12ef15c071dac08cbd4dd",
            11_946,
        ),
        "controls/tools/verify_exp016_d0r4_target_compile_receipt_v2.py": (
            "34abcdb535e74f2bebafe08d164197c61f7f1aed67e8f03022f7b8c7242e6924",
            1,
        ),
    }
    bindings = []
    for path in BUILDER.EXPECTED_BINDING_PATHS:
        digest, size = exact.get(path, ("e" * 64, 1))
        bindings.append({"path": path, "sha256": digest, "size_bytes": size})
    manifest = {"input_bindings": bindings}
    identities = {
        "archive": {
            "path": (BUILDER.RECOVERY_SEAL_ROOT / BUILDER.RECOVERY_ARCHIVE_NAME).as_posix(),
            "sha256": "f" * 64,
            "size_bytes": 1,
        },
        "manifest": {
            "path": (BUILDER.RECOVERY_SEAL_ROOT / BUILDER.RECOVERY_MANIFEST_NAME).as_posix(),
            "sha256": "0" * 64,
            "size_bytes": 1,
        },
    }
    return manifest, files, identities


def test_failure_closure_is_deterministic_and_all_authority_is_false() -> None:
    manifest, files, identities = artifacts()
    first = BUILDER.assemble_closure(
        manifest=manifest,
        files=files,
        seal_identities=identities,
        verifier=FAKE_VERIFIER,
    )
    second = BUILDER.assemble_closure(
        manifest=copy.deepcopy(manifest),
        files=copy.deepcopy(files),
        seal_identities=copy.deepcopy(identities),
        verifier=FAKE_VERIFIER,
    )
    assert first == second
    assert BUILDER.canonical_json_bytes(first) == BUILDER.canonical_json_bytes(second)
    assert first["status"] == BUILDER.STATUS
    assert first["nonadvancing"] is True
    assert first["authority"] == BUILDER.AUTHORITY
    assert not any(first["authority"].values())
    assert first["recovery_seal"]["validated_before_close"] is True


@pytest.mark.parametrize(
    ("mode", "path", "replacement"),
    (
        ("offline", ("authority", "advances_to_f0"), True),
        ("offline", ("failure_predicate", "reason"), "compiler-rejected-waferqeq-target"),
        ("offline", ("receipt_sha256",), "0" * 64),
        ("offline", ("original_source", "commit"), "0" * 40),
        ("offline", ("frozen_verifier_rejection", "reproduced"), False),
        ("same-host", ("repair_tool_custody", "controls"), []),
        ("same-host", ("repair_tool_custody", "repository"), None),
        ("same-host", ("same_host_relevant_processes",), [1]),
    ),
)
def test_closure_rejects_neighboring_verification_fields(
    mode: str, path: tuple[str, ...], replacement: object
) -> None:
    manifest, files, identities = artifacts()
    key = f"closure-inputs/verification-{mode}.json"
    value = json.loads(files[key])
    current = value
    for component in path[:-1]:
        current = current[component]
    current[path[-1]] = replacement
    files[key] = BUILDER.canonical_json_bytes(value) + b"\n"
    with pytest.raises(BUILDER.FailureClosureError):
        BUILDER.assemble_closure(
            manifest=manifest,
            files=files,
            seal_identities=identities,
            verifier=FAKE_VERIFIER,
        )


def test_closure_sidecar_is_exact_and_off_host_pair_is_complete(tmp_path: Path) -> None:
    manifest, files, identities = artifacts()
    record = BUILDER.assemble_closure(
        manifest=manifest,
        files=files,
        seal_identities=identities,
        verifier=FAKE_VERIFIER,
    )
    payload = BUILDER.canonical_json_bytes(record) + b"\n"
    closure_root = tmp_path / BUILDER.CLOSURE_ROOT.name
    closure_root.mkdir()
    (closure_root / BUILDER.CLOSURE_NAME).write_bytes(payload)
    sidecar = BUILDER.closure_sidecar_bytes(payload)
    (closure_root / BUILDER.CLOSURE_SIDECAR_NAME).write_bytes(sidecar)
    verified, publication = BUILDER.verify_published_closure_pair(closure_root)
    assert verified == record
    assert publication["complete"] is True
    assert sidecar == (
        f"{publication['closure']['sha256']}  {BUILDER.CLOSURE_NAME}\n".encode(
            "ascii"
        )
    )


def test_missing_or_recomputed_wrong_sidecar_never_completes(tmp_path: Path) -> None:
    manifest, files, identities = artifacts()
    record = BUILDER.assemble_closure(
        manifest=manifest,
        files=files,
        seal_identities=identities,
        verifier=FAKE_VERIFIER,
    )
    payload = BUILDER.canonical_json_bytes(record) + b"\n"
    closure_root = tmp_path / BUILDER.CLOSURE_ROOT.name
    closure_root.mkdir()
    (closure_root / BUILDER.CLOSURE_NAME).write_bytes(payload)
    with pytest.raises(BUILDER.FailureClosureError):
        BUILDER.verify_published_closure_pair(closure_root)
    (closure_root / BUILDER.CLOSURE_SIDECAR_NAME).write_bytes(
        f"{'0' * 64}  {BUILDER.CLOSURE_NAME}\n".encode("ascii")
    )
    with pytest.raises(BUILDER.FailureClosureError, match="sidecar"):
        BUILDER.verify_published_closure_pair(closure_root)


def test_canonical_cli_has_one_fixed_publication_namespace() -> None:
    assert BUILDER.CLOSURE_PATH == BUILDER.CLOSURE_ROOT / BUILDER.CLOSURE_NAME
    assert BUILDER.CLOSURE_SIDECAR_PATH == (
        BUILDER.CLOSURE_ROOT / BUILDER.CLOSURE_SIDECAR_NAME
    )
    assert BUILDER.CLOSURE_ROOT != BUILDER.RECOVERY_SEAL_ROOT
    assert BUILDER.CLOSURE_STAGING_ROOT.name == f"{BUILDER.CLOSURE_ROOT.name}.staging"


def test_build_rejects_staging_residue_via_lexists(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    modules = iter(
        (
            SimpleNamespace(),
            SimpleNamespace(_path_lexists=lambda _path: True),
        )
    )
    monkeypatch.setattr(BUILDER, "_load_module", lambda *_args, **_kwargs: next(modules))
    with pytest.raises(BUILDER.FailureClosureError, match="staging residue"):
        BUILDER.build_closure(
            seal_root=BUILDER.RECOVERY_SEAL_ROOT,
            campaign_root=BUILDER.CAMPAIGN_CONTAINER_ROOT,
        )


def test_direct_publish_rejects_unvalidated_payload_before_platform_access() -> None:
    with pytest.raises(BUILDER.FailureClosureError, match="closure record root differs"):
        BUILDER.publish_closure_pair(b"{}\n", sealer=SimpleNamespace())


def test_prepublication_revalidation_rejects_changed_seal_identity() -> None:
    manifest, files, identities = artifacts()
    record = BUILDER.assemble_closure(
        manifest=manifest,
        files=files,
        seal_identities=identities,
        verifier=FAKE_VERIFIER,
    )
    changed = copy.deepcopy(identities)
    changed["archive"]["sha256"] = "1" * 64
    sealer = SimpleNamespace(
        _path_lexists=lambda _path: False,
        validate_preexisting_seal=lambda *_args, **_kwargs: ({}, {}, changed),
    )
    with pytest.raises(BUILDER.FailureClosureError, match="changed before publication"):
        BUILDER.revalidate_seal_for_publication(sealer=sealer, record=record)


def test_malformed_self_hashed_closure_poc_is_rejected() -> None:
    malformed = {
        "authority": copy.deepcopy(BUILDER.AUTHORITY),
        "closure_inputs": [None] * 17,
        "failure": {
            "code": "file-writable-by-others",
            "failing_path": "/home/ubuntu/wafer-qeq-evidence/exp016-d0r4-target-compile-v2/run-001/source/out/out.json",
            "receipt_sha256": "6cc24139b58166ddb1e1600b77cb9b9d60487338168ea3621ed002a98681d5f3",
            "step": "identity",
        },
        "nonadvancing": True,
        "original_source": {
            "commit": "6505b9e32a3d93d36a2d0bf220ff047d4af10a34",
            "tag": "private-d0r4-exp016-target-source-v2",
            "tag_object": "f38d09275ea9faabf38bad6df7d98d1f23a13b2c",
            "tree": "d5fb587196f57ddd5c1d1d6b9f9cb8b9b92f8124",
        },
        "recovery_seal": {"validated_before_close": True},
        "repair_source": {
            "parent": "6505b9e32a3d93d36a2d0bf220ff047d4af10a34",
            "tag": "private-d0r4-exp016-failure-closure-repair-v1",
        },
        "schema": BUILDER.SCHEMA,
        "status": BUILDER.STATUS,
        "version": BUILDER.VERSION,
    }
    with pytest.raises(BUILDER.FailureClosureError):
        BUILDER.validate_closure_record(malformed)


@pytest.mark.parametrize(
    ("component", "replacement"),
    (
        ("binding-path", "closure-inputs/../escape"),
        ("binding-digest", "x" * 64),
        ("binding-size-bool", True),
        ("binding-duplicate", None),
        ("binding-order", None),
        ("recovery-archive", {}),
        ("recovery-manifest", {}),
        ("repair-commit", "x" * 40),
        ("repair-tree", "x" * 40),
        ("repair-tag-object", "x" * 40),
        ("repair-origin", "https://example.invalid/repo.git"),
    ),
)
def test_off_host_validator_rejects_every_neighboring_binding(
    component: str, replacement: object
) -> None:
    manifest, files, identities = artifacts()
    record = BUILDER.assemble_closure(
        manifest=manifest,
        files=files,
        seal_identities=identities,
        verifier=FAKE_VERIFIER,
    )
    changed = copy.deepcopy(record)
    if component == "binding-path":
        changed["closure_inputs"][0]["path"] = replacement
    elif component == "binding-digest":
        changed["closure_inputs"][0]["sha256"] = replacement
    elif component == "binding-size-bool":
        changed["closure_inputs"][0]["size_bytes"] = replacement
    elif component == "binding-duplicate":
        changed["closure_inputs"][1] = copy.deepcopy(changed["closure_inputs"][0])
    elif component == "binding-order":
        changed["closure_inputs"][0], changed["closure_inputs"][1] = (
            changed["closure_inputs"][1],
            changed["closure_inputs"][0],
        )
    elif component == "recovery-archive":
        changed["recovery_seal"]["archive"] = replacement
    elif component == "recovery-manifest":
        changed["recovery_seal"]["manifest"] = replacement
    elif component == "repair-commit":
        changed["repair_source"]["commit"] = replacement
    elif component == "repair-tree":
        changed["repair_source"]["tree"] = replacement
    elif component == "repair-tag-object":
        changed["repair_source"]["tag_object"] = replacement
    elif component == "repair-origin":
        changed["repair_source"]["origin"] = replacement
    else:
        raise AssertionError(component)
    with pytest.raises(BUILDER.FailureClosureError):
        BUILDER.validate_closure_record(changed)


def test_closure_record_and_schema_agree_on_exact_nonadvancing_surface() -> None:
    jsonschema = pytest.importorskip("jsonschema")
    manifest, files, identities = artifacts()
    record = BUILDER.assemble_closure(
        manifest=manifest,
        files=files,
        seal_identities=identities,
        verifier=FAKE_VERIFIER,
    )
    schema = json.loads(
        (
            ROOT
            / "provenance/d0r4/exp016-d0r4-v2-failure-closure-repair-schema-v1.json"
        ).read_bytes()
    )
    jsonschema.Draft202012Validator(schema).validate(record)
    inputs = schema["properties"]["closure_inputs"]
    authority = schema["$defs"]["falseAuthority"]
    assert inputs["minItems"] == inputs["maxItems"] == 17
    assert set(authority["required"]) == set(BUILDER.AUTHORITY)
    assert set(authority["properties"]) == set(BUILDER.AUTHORITY)
