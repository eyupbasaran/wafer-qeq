from __future__ import annotations

import hashlib
import importlib.util
import json
import sys
from pathlib import Path
from types import SimpleNamespace

import pytest

ROOT = Path(__file__).resolve().parents[1]
MODULE_PATH = ROOT / "tools/verify_exp016_d0r4_v2_failure_repair_v1.py"
EVIDENCE = ROOT / "provenance/d0r4/failure-repair-v1/evidence-inputs"
SPEC = importlib.util.spec_from_file_location(
    "_waferqeq_test_exp016_d0r4_v2_failure_repair_verifier_v1",
    MODULE_PATH,
)
assert SPEC is not None and SPEC.loader is not None
VERIFIER = importlib.util.module_from_spec(SPEC)
sys.modules[SPEC.name] = VERIFIER
SPEC.loader.exec_module(VERIFIER)


def receipt_bytes() -> bytes:
    return (EVIDENCE / VERIFIER.RECEIPT_NAME).read_bytes()


def receipt() -> dict[str, object]:
    value = json.loads(receipt_bytes())
    assert isinstance(value, dict)
    return value


def set_path(value: object, path: tuple[object, ...], replacement: object) -> None:
    current = value
    for component in path[:-1]:
        current = current[component]  # type: ignore[index]
    current[path[-1]] = replacement  # type: ignore[index]


def test_compact_evidence_has_exact_frozen_identities() -> None:
    expected = {
        "attempt.claim": (55, VERIFIER.EXPECTED_CLAIM_SHA256),
        VERIFIER.RECEIPT_NAME: (
            VERIFIER.EXPECTED_RECEIPT_SIZE,
            VERIFIER.EXPECTED_RECEIPT_SHA256,
        ),
        VERIFIER.SIDECAR_NAME: (
            VERIFIER.EXPECTED_SIDECAR_SIZE,
            VERIFIER.EXPECTED_SIDECAR_SHA256,
        ),
        "campaign-raw-inventory-v1.json": (
            11_946,
            VERIFIER.QUARANTINE_INVENTORY_SHA256,
        ),
        "frozen-verifier-replay.stdout": (
            VERIFIER.FROZEN_REPLAY_STDOUT_SIZE,
            VERIFIER.FROZEN_REPLAY_STDOUT_SHA256,
        ),
        "frozen-verifier-replay.stderr": (
            VERIFIER.FROZEN_REPLAY_STDERR_SIZE,
            VERIFIER.FROZEN_REPLAY_STDERR_SHA256,
        ),
        "frozen-verifier-replay.exit-status": (
            1,
            VERIFIER.FROZEN_REPLAY_EXIT_SHA256,
        ),
    }
    assert {path.name for path in EVIDENCE.iterdir()} == set(expected)
    for name, (size, digest) in expected.items():
        payload = (EVIDENCE / name).read_bytes()
        assert len(payload) == size
        assert hashlib.sha256(payload).hexdigest() == digest


def test_live_receipt_satisfies_exact_narrow_predicate() -> None:
    assert VERIFIER.validate_exact_failure_predicate(receipt()) == {
        "compile_exit_status": 0,
        "compiler_invocations": 1,
        "failing_path": VERIFIER.FAILING_PATH,
        "reason": VERIFIER.FAILURE_CODE,
        "step": VERIFIER.FAILURE_STEP,
        "version_probe_invocations": 1,
    }


PREDICATE_MUTATIONS = (
    ("error-code", ("errors", 0, "code"), "file-owner-mismatch"),
    ("error-message", ("errors", 0, "message"), "unsafe permissions"),
    ("error-step", ("errors", 0, "step"), "output"),
    ("status", ("outcome", "status"), "exact-waferqeq-target-compile-recorded"),
    ("reason", ("outcome", "reason_codes"), ["compiler-rejected-waferqeq-target"]),
    ("observation", ("outcome", "compiler_observation_recorded"), True),
    ("custody", ("outcome", "output_custody_recorded"), True),
    ("eligible", ("outcome", "eligible_for_f0_closure"), True),
    ("established", ("outcome", "target_compile_established"), True),
    ("advances", ("outcome", "advances_to_f0"), True),
    ("output", ("output",), {}),
    ("version-count", ("execution", "version_probe_invocations"), 0),
    ("compiler-count", ("execution", "compiler_invocations"), 0),
    ("runtime-count", ("execution", "runtime_launches"), 1),
    ("simulator-count", ("execution", "simulator_launches"), 1),
    ("wse-count", ("execution", "wse_launches"), 1),
    ("compile-exit", ("execution", "compile", "exit_status"), 1),
    (
        "version-stdout",
        ("execution", "version_probe", "stdout", "captured_base64"),
        "",
    ),
    ("plan-pre", ("plan", "identity"), None),
    ("git-pre", ("git",), None),
    ("repository-pre", ("source", "repository_before"), None),
    ("working-copy-pre", ("source", "working_copy_before"), None),
    ("control-pre", ("controls", "before"), None),
    ("repository-control-pre", ("repository_controls", "before"), None),
    ("environment-pre", ("environment", "literal"), None),
    ("tmpdir-pre", ("environment", "tmpdir", "before"), None),
    ("launcher-pre", ("launcher_custody", "before"), None),
    ("repository-post", ("source", "repository_after"), []),
    ("working-copy-post", ("source", "working_copy_after"), []),
    ("control-post", ("controls", "after"), []),
    ("repository-control-post", ("repository_controls", "after"), []),
    ("tmpdir-post", ("environment", "tmpdir", "after"), {}),
    ("launcher-post", ("launcher_custody", "after"), {}),
    ("last-stage", ("diagnostics", "last_completed_stage"), "post-census-complete"),
    ("exception", ("diagnostics", "unexpected_exception_type"), "RuntimeError"),
    ("lock-attempt", ("exclusivity", "lock", "release_attempted"), False),
    ("lock-complete", ("exclusivity", "lock", "release_completed"), False),
    ("lock-result", ("exclusivity", "lock", "release_result"), "error"),
    ("monitor-complete", ("exclusivity", "monitor", "complete"), False),
    ("monitor-anomaly", ("exclusivity", "monitor", "anomalies"), [{}]),
    ("census-post", ("exclusivity", "census_post"), None),
    ("unexpected-post", ("exclusivity", "unexpected_post"), [{}]),
    ("source-commit", ("git", "commit"), "0" * 40),
    ("source-tree", ("git", "tree"), "0" * 40),
    ("source-tag", ("git", "tag"), "private-d0r4-exp016-target-source-v3"),
    ("source-tag-object", ("git", "tag_object"), "0" * 40),
    ("frozen-verifier", ("git", "message_fields", "verifier-sha256"), "0" * 64),
    (
        "frozen-builder",
        ("git", "message_fields", "closure-builder-sha256"),
        "0" * 64,
    ),
)


@pytest.mark.parametrize(("name", "path", "replacement"), PREDICATE_MUTATIONS)
def test_narrow_predicate_rejects_every_neighboring_field(
    name: str,
    path: tuple[object, ...],
    replacement: object,
) -> None:
    del name
    changed = receipt()
    set_path(changed, path, replacement)
    with pytest.raises(VERIFIER.RepairVerificationError):
        VERIFIER.validate_exact_failure_predicate(changed)


def test_top_level_offline_record_is_nonadvancing(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    for name in (VERIFIER.RECEIPT_NAME, VERIFIER.SIDECAR_NAME, "attempt.claim"):
        (tmp_path / name).write_bytes((EVIDENCE / name).read_bytes())
    monkeypatch.setattr(
        VERIFIER,
        "_load_frozen_verifier",
        lambda _path: (SimpleNamespace(), {"sha256": VERIFIER.FROZEN_VERIFIER_SHA256}),
    )
    monkeypatch.setattr(
        VERIFIER,
        "_frozen_rejection",
        lambda *_args: {
            "exception_message": VERIFIER.FROZEN_REJECTION_MESSAGE,
            "exception_type": "VerificationError",
            "frozen_verifier_sha256": VERIFIER.FROZEN_VERIFIER_SHA256,
            "reproduced": True,
        },
    )
    result = VERIFIER.verify_failure_artifacts(
        tmp_path / VERIFIER.RECEIPT_NAME,
        tmp_path / VERIFIER.SIDECAR_NAME,
        tmp_path / "attempt.claim",
        same_host=False,
    )
    assert result["status"] == VERIFIER.RESULT_STATUS
    assert result["authority"] == VERIFIER.AUTHORITY
    assert not any(result["authority"].values())
    assert result["nonadvancing"] is True
    assert result["same_host_checks_performed"] is False
    assert result["same_host_relevant_processes"] is None


def test_recomputed_sidecar_cannot_widen_exact_receipt_pin(
    tmp_path: Path,
) -> None:
    changed = receipt()
    changed["outcome"]["compiler_observation_recorded"] = True
    payload = VERIFIER.canonical_json_bytes(changed) + b"\n"
    digest = hashlib.sha256(payload).hexdigest()
    (tmp_path / VERIFIER.RECEIPT_NAME).write_bytes(payload)
    (tmp_path / VERIFIER.SIDECAR_NAME).write_bytes(
        f"{digest}  {VERIFIER.RECEIPT_NAME}\n".encode("ascii")
    )
    (tmp_path / "attempt.claim").write_bytes(VERIFIER.CLAIM_BYTES)
    with pytest.raises(VERIFIER.RepairVerificationError, match="digest differs"):
        VERIFIER.verify_failure_artifacts(
            tmp_path / VERIFIER.RECEIPT_NAME,
            tmp_path / VERIFIER.SIDECAR_NAME,
            tmp_path / "attempt.claim",
            same_host=False,
        )


def test_frozen_verifier_must_reject_with_one_exact_exception() -> None:
    class VerificationError(RuntimeError):
        pass

    rejecting = SimpleNamespace(
        VerificationError=VerificationError,
        verify_receipt_artifacts=lambda *_args, **_kwargs: (_ for _ in ()).throw(
            VerificationError(VERIFIER.FROZEN_REJECTION_MESSAGE)
        ),
    )
    assert VERIFIER._frozen_rejection(
        rejecting, Path("receipt"), Path("sidecar")
    )["reproduced"] is True
    accepting = SimpleNamespace(
        VerificationError=VerificationError,
        verify_receipt_artifacts=lambda *_args, **_kwargs: {},
    )
    with pytest.raises(VERIFIER.RepairVerificationError, match="unexpectedly accepted"):
        VERIFIER._frozen_rejection(accepting, Path("receipt"), Path("sidecar"))
    wrong = SimpleNamespace(
        VerificationError=VerificationError,
        verify_receipt_artifacts=lambda *_args, **_kwargs: (_ for _ in ()).throw(
            VerificationError("different rejection")
        ),
    )
    with pytest.raises(VERIFIER.RepairVerificationError, match="rejection differs"):
        VERIFIER._frozen_rejection(wrong, Path("receipt"), Path("sidecar"))


def test_repair_controls_are_distinct_and_original_v2_is_immutable() -> None:
    paths = {path.as_posix() for path in VERIFIER.CONTROL_RELATIVE_PATHS}
    assert VERIFIER.FROZEN_VERIFIER_RELATIVE_PATH.as_posix() in paths
    assert "tools/verify_exp016_d0r4_v2_failure_repair_v1.py" in paths
    assert "tools/seal_exp016_d0r4_v2_failure_recovery_v1.py" in paths
    assert "tools/build_exp016_d0r4_v2_failure_closure_repair_v1.py" in paths
    assert hashlib.sha256(
        (ROOT / VERIFIER.FROZEN_VERIFIER_RELATIVE_PATH).read_bytes()
    ).hexdigest() == VERIFIER.FROZEN_VERIFIER_SHA256
