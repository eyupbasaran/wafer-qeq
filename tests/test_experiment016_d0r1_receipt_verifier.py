from __future__ import annotations

import base64
import copy
import hashlib
import json
import os
from pathlib import Path
from types import SimpleNamespace

import pytest

from tools import verify_exp016_d0r1_compiler_observation_receipt as verify


def _payload(value: object) -> bytes:
    return verify.canonical_json_bytes(value) + b"\n"


def _artifact_read(
    payload: bytes,
    *,
    sidecar: bytes | None = None,
):
    expected_sidecar = (
        f"{hashlib.sha256(payload).hexdigest()}  {verify.CONTRACT.RECEIPT_NAME}\n"
    ).encode("ascii")

    def read(path: Path, **_kwargs: object) -> tuple[bytes, dict[str, object]]:
        selected = sidecar if sidecar is not None else expected_sidecar
        value = (
            selected if path.name == verify.CONTRACT.RECEIPT_SIDECAR_NAME else payload
        )
        return value, {
            "mode_octal": "0600",
            "path": str(path.resolve()),
            "sha256": hashlib.sha256(value).hexdigest(),
            "size_bytes": len(value),
        }

    return read


def test_canonical_parser_rejects_duplicates_non_ascii_and_missing_lf() -> None:
    with pytest.raises(verify.D0R1ReceiptVerificationError) as duplicate:
        verify._parse_canonical(b'{"a":1,"a":2}\n', "duplicate")
    assert duplicate.value.code == "E101"
    with pytest.raises(verify.D0R1ReceiptVerificationError):
        verify._parse_canonical('{"name":"Eyüp"}\n'.encode(), "non-ASCII")
    with pytest.raises(verify.D0R1ReceiptVerificationError):
        verify._parse_canonical(b'{"a":1}', "missing LF")


def test_embedded_payload_binds_exact_size_and_sha256() -> None:
    payload = b"authenticated bytes\n"
    evidence = {
        "payload_b64": base64.b64encode(payload).decode("ascii"),
        "sha256": hashlib.sha256(payload).hexdigest(),
        "size_bytes": len(payload),
    }
    assert verify._embedded_payload(evidence, "fixture") == payload
    bad = copy.deepcopy(evidence)
    bad["size_bytes"] += 1
    with pytest.raises(verify.D0R1ReceiptVerificationError) as error:
        verify._embedded_payload(bad, "fixture")
    assert error.value.code == "E120"


@pytest.mark.parametrize(
    ("status", "expected_status"),
    (
        (
            verify.CONTRACT.PASS_STATUS,
            "verified-structural-compiler-observation",
        ),
        (
            verify.CONTRACT.RETAINED_FAILURE_STATUS,
            "verified-terminal-nonadvancing",
        ),
        (
            verify.CONTRACT.COLLECTION_FAILURE_STATUS,
            "verified-terminal-nonadvancing",
        ),
    ),
)
def test_receipt_bytes_never_advances_without_live_checks(
    monkeypatch: pytest.MonkeyPatch,
    status: str,
    expected_status: str,
) -> None:
    monkeypatch.setattr(
        verify.CONTRACT,
        "validate_receipt",
        lambda _receipt: None,
    )
    payload = _payload(
        {
            "errors": [],
            "outcome": {"status": status},
            "worker_evidence": {"stage": "not-started"},
        }
    )
    result = verify.verify_receipt_bytes(payload)
    assert result["advances_to_f0"] is False
    assert result["compiler_observation_recorded"] is False
    assert result["same_host_live_checks_performed"] is False
    assert result["status"] == expected_status
    assert result["verification_mode"] == verify.RECEIPT_BYTES_MODE


@pytest.mark.parametrize("same_host", (False, True))
def test_collection_failure_with_null_gates_verifies_without_source_dereference(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    same_host: bool,
) -> None:
    receipt = {
        "gates": None,
        "outcome": {"status": verify.CONTRACT.COLLECTION_FAILURE_STATUS},
    }
    payload = _payload(receipt)
    monkeypatch.setattr(verify, "_read_regular", _artifact_read(payload))
    monkeypatch.setattr(
        verify,
        "load_receipt_bytes",
        lambda _payload_value: (receipt, False),
    )
    monkeypatch.setattr(
        verify,
        "_verify_explicit_source",
        lambda *_args, **_kwargs: pytest.fail(
            "null gates must not dereference explicit source evidence"
        ),
    )
    monkeypatch.setattr(
        verify,
        "_verify_same_host",
        lambda *_args, **_kwargs: pytest.fail(
            "collection failure must not claim same-host live verification"
        ),
    )
    result = verify.verify_receipt_artifacts(
        tmp_path / verify.CONTRACT.RECEIPT_NAME,
        tmp_path / verify.CONTRACT.RECEIPT_SIDECAR_NAME,
        tmp_path / "absent-source.json",
        tmp_path / "absent-outer.json",
        same_host=same_host,
    )
    assert result["advances_to_f0"] is False
    assert result["same_host_live_checks_performed"] is False


@pytest.mark.parametrize("same_host", (False, True))
def test_normal_receipt_advances_only_after_exact_same_host_chain(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    same_host: bool,
) -> None:
    receipt = {
        "gates": {"source": {}},
        "outcome": {"status": verify.CONTRACT.PASS_STATUS},
    }
    payload = _payload(receipt)
    calls: list[str] = []
    monkeypatch.setattr(verify, "_read_regular", _artifact_read(payload))
    monkeypatch.setattr(
        verify,
        "load_receipt_bytes",
        lambda _payload_value: (receipt, True),
    )

    def explicit(*_args: object, **_kwargs: object):
        calls.append("source")
        return {}, {"verified": True}

    def live(*_args: object, **_kwargs: object) -> None:
        calls.append("live")

    monkeypatch.setattr(verify, "_verify_explicit_source", explicit)
    monkeypatch.setattr(verify, "_verify_same_host", live)
    result = verify.verify_receipt_artifacts(
        tmp_path / verify.CONTRACT.RECEIPT_NAME,
        tmp_path / verify.CONTRACT.RECEIPT_SIDECAR_NAME,
        tmp_path / verify.CONTRACT.SOURCE_GATE_RECEIPT_BASENAME,
        tmp_path / verify.CONTRACT.SOURCE_GATE_OUTER_BASENAME,
        same_host=same_host,
    )
    assert calls == (["source", "live"] if same_host else ["source"])
    assert result["advances_to_f0"] is same_host
    assert result["same_host_live_checks_performed"] is same_host


def test_artifact_sidecar_is_exact(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    payload = _payload(
        {
            "gates": None,
            "outcome": {"status": verify.CONTRACT.COLLECTION_FAILURE_STATUS},
        }
    )
    monkeypatch.setattr(
        verify,
        "_read_regular",
        _artifact_read(payload, sidecar=b"0" * 64 + b"  wrong.json\n"),
    )
    with pytest.raises(verify.D0R1ReceiptVerificationError) as error:
        verify.verify_receipt_artifacts(
            tmp_path / verify.CONTRACT.RECEIPT_NAME,
            tmp_path / verify.CONTRACT.RECEIPT_SIDECAR_NAME,
            tmp_path / "unused-source.json",
            tmp_path / "unused-outer.json",
            same_host=False,
        )
    assert error.value.code == "E600"


def test_external_live_uses_bash_visible_sif_glob_semantics(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    sdk = tmp_path / "sdk"
    frozen = sdk / "frozen.sif"
    monkeypatch.setattr(verify.CONTRACT, "SDK_DIRECTORY", sdk)
    monkeypatch.setattr(verify.CONTRACT, "SDK_SIF_PATH", frozen)
    monkeypatch.setattr(verify.CONTRACT, "expected_external_tcb", list)
    names = ["frozen.sif", ".hidden.sif"]
    monkeypatch.setattr(
        verify,
        "_safe_sdk_directory_state",
        lambda _path: ({}, list(names)),
    )
    receipt = {"external_tcb": {"pre": []}}
    verify._verify_external_live(receipt)
    names.append("second.sif")
    with pytest.raises(verify.D0R1ReceiptVerificationError) as error:
        verify._verify_external_live(receipt)
    assert error.value.code == "E510"


def test_external_live_rejects_sdk_path_shadow_from_same_snapshot(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    sdk = tmp_path / "sdk"
    monkeypatch.setattr(verify.CONTRACT, "SDK_DIRECTORY", sdk)
    monkeypatch.setattr(
        verify.CONTRACT,
        "SDK_SIF_PATH",
        sdk / "frozen.sif",
    )
    monkeypatch.setattr(verify.CONTRACT, "expected_external_tcb", list)
    monkeypatch.setattr(
        verify,
        "_safe_sdk_directory_state",
        lambda _path: ({}, ["frozen.sif", "bash"]),
    )
    with pytest.raises(verify.D0R1ReceiptVerificationError) as error:
        verify._verify_external_live({"external_tcb": {"pre": []}})
    assert error.value.code == "E510"


@pytest.mark.skipif(os.name != "posix", reason="POSIX directory custody semantics")
def test_safe_sdk_directory_state_rejects_group_write(tmp_path: Path) -> None:
    sdk = tmp_path / "sdk"
    sdk.mkdir(mode=0o755)
    os.chmod(tmp_path, 0o755)
    os.chmod(sdk, 0o755)
    identity, names = verify._safe_sdk_directory_state(sdk.resolve())
    assert identity["mode_octal"] == "0755"
    assert names == []
    os.chmod(sdk, 0o775)
    with pytest.raises(verify.D0R1ReceiptVerificationError) as error:
        verify._safe_sdk_directory_state(sdk.resolve())
    assert error.value.code == "E520"


def test_g1l_whole_external_object_digest_is_independently_recomputed(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    external = {"pre": [{"role": "bound"}], "qualified": True}
    payload = _payload({"external_tcb": external})
    digest = hashlib.sha256(verify.canonical_json_bytes(external)).hexdigest()
    result = {"verified": True}
    monkeypatch.setattr(
        verify.CONTRACT,
        "G1L_RECEIPT_SHA256",
        hashlib.sha256(payload).hexdigest(),
    )
    monkeypatch.setattr(
        verify.CONTRACT,
        "G1L_EXTERNAL_TCB_SHA256",
        digest,
    )
    monkeypatch.setattr(
        verify,
        "_read_regular",
        lambda *_args, **_kwargs: (
            payload,
            {"sha256": hashlib.sha256(payload).hexdigest()},
        ),
    )
    monkeypatch.setattr(
        verify.importlib,
        "import_module",
        lambda _name: SimpleNamespace(
            verify_receipt_artifacts=lambda *_args, **_kwargs: result
        ),
    )
    receipt = {
        "external_tcb": {"g1l_external_tcb_sha256": digest},
        "g1l_evidence": {"live_verification_result": result},
    }
    verify._verify_g1l_live(receipt)
    receipt["external_tcb"]["g1l_external_tcb_sha256"] = "0" * 64
    with pytest.raises(verify.D0R1ReceiptVerificationError) as error:
        verify._verify_g1l_live(receipt)
    assert error.value.code == "E430"


def test_retained_importer_is_replayed_and_compared_exactly(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    expected = {"record": "exact"}
    monkeypatch.setattr(
        verify.importlib,
        "import_module",
        lambda _name: SimpleNamespace(
            build_observation=lambda *_args, **_kwargs: expected
        ),
    )
    receipt = {
        "worker_evidence": {
            "importer": {"record": expected},
            "stage": "complete-success",
        }
    }
    verify._verify_importer_replay(receipt)
    receipt["worker_evidence"]["importer"]["record"] = {"record": "mutated"}
    with pytest.raises(verify.D0R1ReceiptVerificationError) as error:
        verify._verify_importer_replay(receipt)
    assert error.value.code == "E530"


def test_verifier_result_is_canonical_ascii_json() -> None:
    value = {
        "authority": verify.CONTRACT.AUTHORITY,
        "schema": verify.RESULT_SCHEMA,
        "status": "verified-terminal-nonadvancing",
    }
    payload = verify.canonical_json_bytes(value)
    assert payload == json.dumps(
        value,
        allow_nan=False,
        ensure_ascii=True,
        separators=(",", ":"),
        sort_keys=True,
    ).encode("ascii")


def _tree_failure_receipt(
    stage: str,
    trees: list[dict[str, object] | None],
) -> dict[str, object]:
    post_import = stage.startswith("post-import-")
    message = {
        "post-import-tree-observation-failed": (
            "post-import worker inventory failed: OSError"
        ),
        "pre-import-tree-observation-failed": (
            "one or more pre-import worker inventories failed: OSError"
        ),
    }.get(stage, "two authenticated worker inventories differ")
    phases = ["pre-import-1", "pre-import-2"]
    if post_import:
        phases.append("post-import")
    return {
        "errors": [
            {
                "code": stage,
                "message": message,
                "stage": stage,
            }
        ],
        "outcome": {
            "reason_codes": [stage],
            "status": verify.CONTRACT.COLLECTION_FAILURE_STATUS,
        },
        "worker_evidence": {
            "importer": {"record": "retained"} if post_import else None,
            "stage": stage,
            "tree": trees[0] if post_import else None,
            "tree_observations": [
                {"phase": phase, "tree": tree}
                for phase, tree in zip(phases, trees, strict=True)
            ],
        },
    }


@pytest.mark.parametrize(
    "trees",
    (
        [None, None],
        [None, {"tree": "a"}],
        [{"tree": "a"}, None],
    ),
)
def test_independent_verifier_accepts_pre_observation_failure_null_union(
    trees: list[dict[str, object] | None],
) -> None:
    receipt = _tree_failure_receipt(
        "pre-import-tree-observation-failed",
        trees,
    )
    verify._verify_bounded_failure_error(receipt)
    verify._verify_tree_failure_binding(receipt)


def test_independent_verifier_separates_pre_failure_from_race() -> None:
    first = {"tree": "a"}
    second = {"tree": "b"}
    race = _tree_failure_receipt(
        "pre-import-tree-race",
        [first, second],
    )
    verify._verify_tree_failure_binding(race)
    with pytest.raises(verify.D0R1ReceiptVerificationError):
        verify._verify_tree_failure_binding(
            _tree_failure_receipt(
                "pre-import-tree-race",
                [first, None],
            )
        )
    with pytest.raises(verify.D0R1ReceiptVerificationError):
        verify._verify_tree_failure_binding(
            _tree_failure_receipt(
                "pre-import-tree-observation-failed",
                [first, second],
            )
        )


def test_independent_verifier_separates_post_failure_from_race() -> None:
    accepted = {"tree": "a"}
    different = {"tree": "b"}
    failed = _tree_failure_receipt(
        "post-import-tree-observation-failed",
        [accepted, accepted, None],
    )
    verify._verify_bounded_failure_error(failed)
    verify._verify_tree_failure_binding(failed)
    race = _tree_failure_receipt(
        "post-import-tree-race",
        [accepted, accepted, different],
    )
    verify._verify_tree_failure_binding(race)
    race["worker_evidence"]["tree_observations"][2]["tree"] = None
    with pytest.raises(verify.D0R1ReceiptVerificationError):
        verify._verify_tree_failure_binding(race)


@pytest.mark.parametrize(
    ("code", "stage", "message"),
    (
        (
            "pre-census-failed",
            "exclusivity",
            "preflight process census failed: RuntimeError",
        ),
        (
            "pre-import-tree-observation-failed",
            "pre-import-tree-observation-failed",
            "one or more pre-import worker inventories failed: OSError",
        ),
        (
            "post-import-tree-observation-failed",
            "post-import-tree-observation-failed",
            "post-import worker inventory failed: ValueError",
        ),
    ),
)
def test_independent_verifier_binds_bounded_failure_messages(
    code: str,
    stage: str,
    message: str,
) -> None:
    receipt = {"errors": [{"code": code, "message": message, "stage": stage}]}
    verify._verify_bounded_failure_error(receipt)
    receipt["errors"][0]["message"] += ": leaked diagnostic"
    with pytest.raises(verify.D0R1ReceiptVerificationError) as error:
        verify._verify_bounded_failure_error(receipt)
    assert error.value.code == "E210"
