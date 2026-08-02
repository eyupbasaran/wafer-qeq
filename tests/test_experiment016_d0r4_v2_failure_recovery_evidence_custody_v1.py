from __future__ import annotations

import argparse
import copy
import hashlib
import importlib.util
import io
import subprocess
import sys
import tarfile
from types import SimpleNamespace
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
MODULE_PATH = (
    ROOT / "tools/verify_exp016_d0r4_v2_failure_recovery_evidence_custody_v1.py"
)
SPEC = importlib.util.spec_from_file_location(
    "_waferqeq_test_d0r4_v2_failure_recovery_evidence_custody_v1",
    MODULE_PATH,
)
assert SPEC is not None and SPEC.loader is not None
VERIFIER = importlib.util.module_from_spec(SPEC)
sys.modules[SPEC.name] = VERIFIER
SPEC.loader.exec_module(VERIFIER)


def strict_json(path: Path) -> dict[str, object]:
    payload = path.read_bytes()
    value = VERIFIER._strict_json(payload, context=path.name)
    assert isinstance(value, dict)
    assert payload == VERIFIER.canonical_json_bytes(value) + b"\n"
    return value


def retained_records() -> tuple[
    dict[str, object],
    dict[str, object],
    dict[str, object],
    dict[str, object],
]:
    base = ROOT / VERIFIER.EVIDENCE_RELATIVE_ROOT
    return (
        strict_json(base / "closure-inputs/verification-offline.json"),
        strict_json(base / "closure-inputs/verification-same-host.json"),
        strict_json(base / "closure" / VERIFIER.CLOSURE_NAME),
        strict_json(base / "recovery-seal" / VERIFIER.RECOVERY_MANIFEST_NAME),
    )


def retained_inventory_rows() -> list[dict[str, object]]:
    inventory = strict_json(ROOT / VERIFIER.QUARANTINE_INVENTORY_RELATIVE_PATH)
    return VERIFIER._validate_quarantine_inventory(inventory)


def test_exact_five_payload_layout_and_artifact_manifest() -> None:
    expected = [dict(row) for row in VERIFIER.PAYLOAD_IDENTITIES]
    assert len(expected) == 5
    assert [row["path"] for row in expected] == [
        (
            "evidence/experiment016-d0r4-v2-failure-recovery-run-001-20260802/"
            "closure-inputs/verification-offline.json"
        ),
        (
            "evidence/experiment016-d0r4-v2-failure-recovery-run-001-20260802/"
            "closure-inputs/verification-same-host.json"
        ),
        (
            "evidence/experiment016-d0r4-v2-failure-recovery-run-001-20260802/"
            "closure/exp016-d0r4-target-compile-v2-run-001-"
            "failure-closure-repair-v1.json"
        ),
        (
            "evidence/experiment016-d0r4-v2-failure-recovery-run-001-20260802/"
            "closure/exp016-d0r4-target-compile-v2-run-001-"
            "failure-closure-repair-v1.json.sha256"
        ),
        (
            "evidence/experiment016-d0r4-v2-failure-recovery-run-001-20260802/"
            "recovery-seal/exp016-d0r4-target-compile-v2-run-001-"
            "failure-recovery-seal-v1.manifest.json"
        ),
    ]
    for row in expected:
        payload = (ROOT / str(row["path"])).read_bytes()
        assert len(payload) == row["size_bytes"]
        assert hashlib.sha256(payload).hexdigest() == row["sha256"]
    artifacts = (ROOT / VERIFIER.ARTIFACTS_RELATIVE_PATH).read_bytes()
    assert artifacts == VERIFIER._artifact_manifest_bytes()
    assert len(artifacts) == VERIFIER.ARTIFACTS_SIZE
    assert hashlib.sha256(artifacts).hexdigest() == VERIFIER.ARTIFACTS_SHA256


def test_custody_and_schema_are_canonical_pinned_and_schema_valid() -> None:
    jsonschema = pytest.importorskip("jsonschema")
    custody_path = ROOT / VERIFIER.CUSTODY_RELATIVE_PATH
    schema_path = ROOT / VERIFIER.SCHEMA_RELATIVE_PATH
    custody = strict_json(custody_path)
    schema = strict_json(schema_path)
    assert (
        hashlib.sha256(custody_path.read_bytes()).hexdigest() == VERIFIER.CUSTODY_SHA256
    )
    assert (
        hashlib.sha256(schema_path.read_bytes()).hexdigest() == VERIFIER.SCHEMA_SHA256
    )
    jsonschema.Draft202012Validator.check_schema(schema)
    jsonschema.Draft202012Validator(schema).validate(custody)
    assert custody["authority"] == VERIFIER.AUTHORITY
    assert not any(custody["authority"].values())
    assert custody["result"] == {
        "closure_complete": True,
        "compiler_exit_status_recorded": 0,
        "compiler_observation_authenticated": False,
        "failure_only": True,
        "nonadvancing": True,
        "output_custody_authenticated": False,
        "recovery_archive_member_count": 80,
        "status": "closed-quarantined-d0r4-v2-failure-only",
        "target_compile_established": False,
    }
    assert (
        custody["external_artifacts"]["target_source_v1_bundle"]["tree"]
        == "00332b8312a7b14c11a0a2ebb30932a9c4585340"
    )


def test_real_committed_custody_cross_bindings_pass() -> None:
    result = VERIFIER.verify_committed_custody(ROOT)
    assert result["payload_count"] == 5
    assert result["manifest"]["member_count"] == 80
    assert result["closure"]["status"] == ("closed-quarantined-d0r4-v2-failure-only")
    assert result["verification_records"]["status"] == (
        "verified-d0r4-v2-output-permission-failure-only"
    )


@pytest.mark.parametrize(
    ("component", "replacement"),
    (
        (("authority", "advances_to_f0"), True),
        (("authority", "execution"), 0),
        (("artifact_manifest", "payload_count"), 5.0),
        (("campaign", "consumed"), 1),
        (("campaign", "rerun_permitted"), True),
        (("committed_payloads", 0, "sha256"), "0" * 64),
        (("external_artifacts", "recovery_archive", "member_count"), 79),
        (
            ("external_artifacts", "target_source_v1_bundle", "tree"),
            "632cdd60a89e8d812e2339b59829ee96f0ca001e",
        ),
        (("relationships", "closure_sidecar_required"), False),
        (("result", "nonadvancing"), False),
        (("result", "compiler_exit_status_recorded"), False),
        (("result", "target_compile_established"), True),
    ),
)
def test_custody_semantics_reject_neighboring_claims(
    component: tuple[object, ...], replacement: object
) -> None:
    custody = strict_json(ROOT / VERIFIER.CUSTODY_RELATIVE_PATH)
    changed: object = custody
    for key in component[:-1]:
        changed = changed[key]
    changed[component[-1]] = replacement
    with pytest.raises(VERIFIER.EvidenceCustodyError):
        VERIFIER._validate_custody(custody)


def test_strict_json_rejects_duplicate_keys_and_noncanonical_bytes() -> None:
    with pytest.raises(VERIFIER.EvidenceCustodyError, match="strict ASCII JSON"):
        VERIFIER._strict_json(b'{"a":1,"a":2}\n', context="duplicate")
    value = VERIFIER._strict_json(b'{"a": 1}\n', context="spaced")
    assert b'{"a": 1}\n' != VERIFIER.canonical_json_bytes(value) + b"\n"


@pytest.mark.parametrize(
    "mutation",
    ("authority", "member-count", "unsafe-outside-output", "binding"),
)
def test_recovery_manifest_rejects_neighboring_mutations(mutation: str) -> None:
    manifest = strict_json(ROOT / VERIFIER.RECOVERY_MANIFEST_RELATIVE_PATH)
    changed = copy.deepcopy(manifest)
    if mutation == "authority":
        changed["authority"]["target_compile_established"] = True
    elif mutation == "member-count":
        changed["members"].pop()
    elif mutation == "unsafe-outside-output":
        row = next(
            item
            for item in changed["members"]
            if item["path"].startswith("campaign/")
            and not item["path"].startswith(VERIFIER.UNSAFE_PREFIX)
        )
        row["mode_octal"] = "0777"
    elif mutation == "binding":
        changed["input_bindings"][0]["sha256"] = "0" * 64
    else:
        raise AssertionError(mutation)
    with pytest.raises(VERIFIER.EvidenceCustodyError):
        VERIFIER._validate_recovery_manifest(changed)


def test_exact_inventory_campaign_and_host_observation_graph_passes() -> None:
    manifest = strict_json(ROOT / VERIFIER.RECOVERY_MANIFEST_RELATIVE_PATH)
    inventory_rows = retained_inventory_rows()
    VERIFIER._validate_recovery_manifest(
        manifest,
        inventory_rows=inventory_rows,
    )
    campaign_rows = [
        row for row in manifest["members"] if row["path"].startswith("campaign/")
    ]
    assert inventory_rows == [
        {**row, "path": row["path"][len("campaign/") :]} for row in campaign_rows
    ]
    assert [
        row["path"]
        for row in manifest["campaign_capture"]["host_identity_observations"]
    ] == [row["path"] for row in inventory_rows]


@pytest.mark.parametrize(
    "mutation",
    (
        "capture-extra-key",
        "observation-extra-key",
        "continuity-false",
        "triplet-short",
        "triplet-differs",
        "observation-path",
        "mode",
        "file-size",
        "directory-nlink",
        "bool-device",
        "zero-inode",
        "reordered-observations",
        "inventory-correlated-mode",
    ),
)
def test_manifest_capture_graph_rejects_adversarial_mutations(mutation: str) -> None:
    manifest = strict_json(ROOT / VERIFIER.RECOVERY_MANIFEST_RELATIVE_PATH)
    inventory_rows = retained_inventory_rows()
    changed = copy.deepcopy(manifest)
    capture = changed["campaign_capture"]
    observations = capture["host_identity_observations"]
    campaign_rows = [
        row for row in changed["members"] if row["path"].startswith("campaign/")
    ]
    file_index = next(
        index for index, row in enumerate(campaign_rows) if row["type"] == "file"
    )
    directory_index = next(
        index for index, row in enumerate(campaign_rows) if row["type"] == "directory"
    )
    if mutation == "capture-extra-key":
        capture["extra"] = False
    elif mutation == "observation-extra-key":
        observations[0]["extra"] = False
    elif mutation == "continuity-false":
        observations[0]["before_open_after_equal"] = False
    elif mutation == "triplet-short":
        observations[0]["observations"].pop()
    elif mutation == "triplet-differs":
        observations[0]["observations"][1]["inode"] += 1
    elif mutation == "observation-path":
        observations[0]["path"] = "alternate"
    elif mutation == "mode":
        observations[0]["observations"][0]["mode_octal"] = "0600"
    elif mutation == "file-size":
        observations[file_index]["observations"][0]["size_bytes"] += 1
    elif mutation == "directory-nlink":
        observations[directory_index]["observations"][0]["nlink"] = 1
    elif mutation == "bool-device":
        observations[0]["observations"][0]["device"] = True
    elif mutation == "zero-inode":
        observations[0]["observations"][0]["inode"] = 0
    elif mutation == "reordered-observations":
        observations[0], observations[1] = observations[1], observations[0]
    elif mutation == "inventory-correlated-mode":
        campaign_rows[directory_index]["mode_octal"] = "0500"
        for identity in observations[directory_index]["observations"]:
            identity["mode_octal"] = "0500"
    else:
        raise AssertionError(mutation)
    with pytest.raises(VERIFIER.EvidenceCustodyError):
        VERIFIER._validate_recovery_manifest(
            changed,
            inventory_rows=inventory_rows,
        )


@pytest.mark.parametrize(
    "mutation",
    (
        "version-bool",
        "archive-size-float",
        "external-bool-int",
        "capture-count-float",
        "inventory-size-float",
        "inventory-authority-int",
    ),
)
def test_recovery_semantics_reject_python_scalar_aliases(mutation: str) -> None:
    manifest = strict_json(ROOT / VERIFIER.RECOVERY_MANIFEST_RELATIVE_PATH)
    inventory = strict_json(ROOT / VERIFIER.QUARANTINE_INVENTORY_RELATIVE_PATH)
    if mutation == "version-bool":
        manifest["version"] = True
    elif mutation == "archive-size-float":
        manifest["archive"]["size_bytes"] = float(manifest["archive"]["size_bytes"])
    elif mutation == "external-bool-int":
        manifest["external_raw_quarantine"]["archive_rehashed"] = 1
    elif mutation == "capture-count-float":
        manifest["campaign_capture"]["member_count"] = float(
            manifest["campaign_capture"]["member_count"]
        )
    elif mutation == "inventory-size-float":
        inventory["archive_size_bytes"] = float(inventory["archive_size_bytes"])
    elif mutation == "inventory-authority-int":
        inventory["authority"]["compiler_observation"] = 0
    else:
        raise AssertionError(mutation)
    if mutation.startswith("inventory-"):
        with pytest.raises(VERIFIER.EvidenceCustodyError):
            VERIFIER._validate_quarantine_inventory(inventory)
    else:
        with pytest.raises(VERIFIER.EvidenceCustodyError):
            VERIFIER._validate_recovery_manifest(manifest)


@pytest.mark.parametrize(
    "path",
    (
        "a//b",
        "a/",
        "./a",
        "a/./b",
        "a/../b",
        "a\\b",
        "/a",
        "C:/escape",
        "C:escape",
        "dir/file:stream",
        "CON",
        "dir/NUL.txt",
        "dir/name.",
        "dir/name ",
        "dir/name\x1f",
        "a\x00b",
        "caf\N{LATIN SMALL LETTER E WITH ACUTE}",
    ),
)
def test_manifest_rows_reject_noncanonical_path_spellings(path: str) -> None:
    member = {
        "mode_octal": "0600",
        "path": path,
        "sha256": "a" * 64,
        "size_bytes": 1,
        "type": "file",
    }
    binding = {"path": path, "sha256": "a" * 64, "size_bytes": 1}
    with pytest.raises(VERIFIER.EvidenceCustodyError):
        VERIFIER._validate_member_row(member)
    with pytest.raises(VERIFIER.EvidenceCustodyError):
        VERIFIER._validate_identity_binding(binding, context="test")


@pytest.mark.parametrize(
    "mutation",
    (
        "repair-source",
        "correlated-repair-source",
        "repair-tool-binding",
        "inventory-binding",
        "sealed-control-binding",
        "correlated-control-identity",
    ),
)
def test_retained_cross_bindings_reject_correlated_tampering(mutation: str) -> None:
    offline, same_host, closure, manifest = retained_records()
    offline = copy.deepcopy(offline)
    same_host = copy.deepcopy(same_host)
    closure = copy.deepcopy(closure)
    manifest = copy.deepcopy(manifest)
    if mutation == "repair-source":
        closure["repair_source"]["tree"] = "0" * 40
    elif mutation == "correlated-repair-source":
        same_host["repair_tool_custody"]["repository"]["tree"] = "0" * 40
        closure["repair_source"]["tree"] = "0" * 40
    elif mutation == "repair-tool-binding":
        binding = next(
            row
            for row in closure["closure_inputs"]
            if row["path"] == "closure-inputs/repair-tool-custody.json"
        )
        binding["sha256"] = "0" * 64
        manifest["input_bindings"] = copy.deepcopy(closure["closure_inputs"])
    elif mutation == "inventory-binding":
        binding = next(
            row
            for row in closure["closure_inputs"]
            if row["path"] == "closure-inputs/quarantine-inventory-v1.json"
        )
        binding["size_bytes"] += 1
        manifest["input_bindings"] = copy.deepcopy(closure["closure_inputs"])
    elif mutation in {"sealed-control-binding", "correlated-control-identity"}:
        control = same_host["repair_tool_custody"]["controls"][0]
        sealed = next(
            row
            for row in closure["closure_inputs"]
            if row["path"] == f"controls/{control['path']}"
        )
        sealed["sha256"] = "0" * 64
        if mutation == "correlated-control-identity":
            control["sha256"] = "0" * 64
            offline["repair_tool_custody"]["controls"][0]["sha256"] = "0" * 64
            repair_payload = (
                VERIFIER.canonical_json_bytes(same_host["repair_tool_custody"]) + b"\n"
            )
            repair_binding = next(
                row
                for row in closure["closure_inputs"]
                if row["path"] == "closure-inputs/repair-tool-custody.json"
            )
            repair_binding["sha256"] = hashlib.sha256(repair_payload).hexdigest()
            repair_binding["size_bytes"] = len(repair_payload)
        manifest["input_bindings"] = copy.deepcopy(closure["closure_inputs"])
    else:
        raise AssertionError(mutation)
    with pytest.raises(VERIFIER.EvidenceCustodyError):
        VERIFIER._validate_retained_cross_bindings(
            ROOT,
            offline,
            same_host,
            closure,
            manifest,
        )


def test_malformed_public_validation_inputs_are_contained(tmp_path: Path) -> None:
    custody = strict_json(ROOT / VERIFIER.CUSTODY_RELATIVE_PATH)
    custody["campaign"] = {"consumed": []}
    with pytest.raises(VERIFIER.EvidenceCustodyError):
        VERIFIER._validate_custody(custody)
    manifest = strict_json(ROOT / VERIFIER.RECOVERY_MANIFEST_RELATIVE_PATH)
    manifest["campaign_capture"]["host_identity_observations"][0]["observations"] = [
        None,
        None,
        None,
    ]
    with pytest.raises(VERIFIER.EvidenceCustodyError):
        VERIFIER._validate_recovery_manifest(manifest)
    inventory = strict_json(ROOT / VERIFIER.QUARANTINE_INVENTORY_RELATIVE_PATH)
    inventory["members"][0]["type"] = []
    with pytest.raises(VERIFIER.EvidenceCustodyError):
        VERIFIER._validate_quarantine_inventory(inventory)
    with pytest.raises(VERIFIER.EvidenceCustodyError):
        VERIFIER._validate_member_row(
            {
                "mode_octal": "0600",
                "path": "member",
                "size_bytes": 0,
                "type": [],
            }
        )
    with pytest.raises(VERIFIER.EvidenceCustodyError):
        VERIFIER.validate_canonical_recovery_archive(None, {"members": []})
    rows, payload = synthetic_archive()
    path = tmp_path / "malformed.tar"
    path.write_bytes(payload)
    with pytest.MonkeyPatch.context() as monkeypatch:
        pin_synthetic_archive(monkeypatch, payload)
        with pytest.raises(VERIFIER.EvidenceCustodyError):
            VERIFIER.validate_canonical_recovery_archive(path, {"members": None})
    with pytest.raises(VERIFIER.EvidenceCustodyError):
        VERIFIER.release_tag_message([None])


def synthetic_archive() -> tuple[list[dict[str, object]], bytes]:
    payload = b"payload\r\n\x1a\x00"
    rows = [
        {
            "mode_octal": "0700",
            "path": "campaign/root",
            "size_bytes": 0,
            "type": "directory",
        },
        {
            "mode_octal": "0600",
            "path": "closure-inputs/input.bin",
            "sha256": hashlib.sha256(payload).hexdigest(),
            "size_bytes": len(payload),
            "type": "file",
        },
    ]
    output = io.BytesIO()
    with tarfile.open(fileobj=output, mode="w", format=tarfile.USTAR_FORMAT) as archive:
        for row in rows:
            directory = row["type"] == "directory"
            info = tarfile.TarInfo(str(row["path"]) + ("/" if directory else ""))
            info.mode = int(str(row["mode_octal"]), 8)
            info.uid = info.gid = info.mtime = 0
            info.uname = info.gname = ""
            info.type = tarfile.DIRTYPE if directory else tarfile.REGTYPE
            info.size = 0 if directory else len(payload)
            archive.addfile(info, None if directory else io.BytesIO(payload))
    return rows, output.getvalue()


def pin_synthetic_archive(monkeypatch: pytest.MonkeyPatch, payload: bytes) -> None:
    monkeypatch.setattr(
        VERIFIER,
        "RECOVERY_ARCHIVE_IDENTITY",
        {
            "path": "synthetic.tar",
            "sha256": hashlib.sha256(payload).hexdigest(),
            "size_bytes": len(payload),
        },
    )


def test_streaming_canonical_ustar_validation_passes_binary_payload(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    rows, payload = synthetic_archive()
    path = tmp_path / "synthetic.tar"
    path.write_bytes(payload)
    pin_synthetic_archive(monkeypatch, payload)
    result = VERIFIER.validate_canonical_recovery_archive(path, {"members": rows})
    assert result == {
        "checked": True,
        "format": "canonical-ustar",
        "member_count": 2,
        "sha256": hashlib.sha256(payload).hexdigest(),
        "size_bytes": len(payload),
    }


@pytest.mark.parametrize("mutation", ("header", "content", "tail"))
def test_streaming_ustar_rejects_self_rehashed_noncanonical_mutations(
    mutation: str, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    rows, original = synthetic_archive()
    payload = bytearray(original)
    if mutation == "header":
        payload[100] = ord("6")
    elif mutation == "content":
        payload[1024] ^= 1
    elif mutation == "tail":
        payload[-1] = 1
    else:
        raise AssertionError(mutation)
    changed = bytes(payload)
    path = tmp_path / "synthetic.tar"
    path.write_bytes(changed)
    pin_synthetic_archive(monkeypatch, changed)
    with pytest.raises(VERIFIER.EvidenceCustodyError):
        VERIFIER.validate_canonical_recovery_archive(path, {"members": rows})


def test_streaming_ustar_rejects_extra_complete_zero_record(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    rows, original = synthetic_archive()
    changed = original + b"\0" * (20 * 512)
    path = tmp_path / "extra-record.tar"
    path.write_bytes(changed)
    pin_synthetic_archive(monkeypatch, changed)
    with pytest.raises(
        VERIFIER.EvidenceCustodyError,
        match="record padding differs",
    ):
        VERIFIER.validate_canonical_recovery_archive(path, {"members": rows})


def test_optional_external_identity_is_binary_safe(tmp_path: Path) -> None:
    payload = b"a\r\n\x1a\x00b"
    path = tmp_path / "opaque.bundle"
    path.write_bytes(payload)
    result = VERIFIER._stream_identity(
        path,
        expected_sha256=hashlib.sha256(payload).hexdigest(),
        expected_size=len(payload),
    )
    assert result["checked"] is True
    with pytest.raises(VERIFIER.EvidenceCustodyError):
        VERIFIER._stream_identity(
            path,
            expected_sha256="0" * 64,
            expected_size=len(payload),
        )


def test_release_tag_message_binds_exact_added_file_set() -> None:
    rows = [
        {"path": path, "sha256": "a" * 64, "size_bytes": index}
        for index, path in enumerate(VERIFIER.EXPECTED_ADDED_PATHS)
    ]
    message = VERIFIER.release_tag_message(rows)
    assert message.startswith(f"{VERIFIER.TAG_NARRATIVE}\n\n")
    assert f"parent: {VERIFIER.RELEASE_PARENT}\n" in message
    assert message.count("file-sha256: ") == len(VERIFIER.EXPECTED_ADDED_PATHS)
    with pytest.raises(VERIFIER.EvidenceCustodyError):
        VERIFIER.release_tag_message(list(reversed(rows)))


def test_release_identities_come_from_normal_head_blobs_and_live_bytes(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    path = "release.txt"
    blob = b"canonical\n"
    object_id = hashlib.sha1(
        b"blob " + str(len(blob)).encode("ascii") + b"\0" + blob,
        usedforsecurity=False,
    ).hexdigest()
    monkeypatch.setattr(VERIFIER, "EXPECTED_ADDED_PATHS", (path,))

    def git_text(_root: Path, *arguments: str) -> str:
        if arguments[0] == "ls-tree":
            return f"100644 blob {object_id}\t{path}\n"
        if arguments[:3] == ("ls-files", "-v", "--stage"):
            return f"H 100644 {object_id} 0\t{path}\n"
        if arguments[:3] == ("ls-files", "-f", "--stage"):
            return f"H 100644 {object_id} 0\t{path}\n"
        if arguments[:2] == ("ls-files", "--debug"):
            return (
                f"{path}\n"
                "  ctime: 1:2\n"
                "  mtime: 3:4\n"
                "  dev: 5\tino: 6\n"
                "  uid: 7\tgid: 8\n"
                f"  size: {len(blob)}\tflags: 0\n"
            )
        raise AssertionError(arguments)

    monkeypatch.setattr(VERIFIER, "_git_text", git_text)
    monkeypatch.setattr(VERIFIER, "_git_bytes", lambda *_args: blob)
    monkeypatch.setattr(
        VERIFIER,
        "_read_stable_file",
        lambda *_args, **_kwargs: (
            blob,
            {"sha256": hashlib.sha256(blob).hexdigest(), "size_bytes": len(blob)},
        ),
    )
    assert VERIFIER._release_file_identities(ROOT) == [
        {
            "path": path,
            "sha256": hashlib.sha256(blob).hexdigest(),
            "size_bytes": len(blob),
        }
    ]


@pytest.mark.parametrize(
    "mutation",
    (
        "tree-mode",
        "tree-object-id",
        "assume-unchanged",
        "fsmonitor-valid",
        "debug-flags",
        "live-mismatch",
        "carriage-return",
    ),
)
def test_release_head_blob_and_index_custody_rejects_abnormal_state(
    mutation: str,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    path = "release.txt"
    blob = b"canonical\r\n" if mutation == "carriage-return" else b"canonical\n"
    object_id = hashlib.sha1(
        b"blob " + str(len(blob)).encode("ascii") + b"\0" + blob,
        usedforsecurity=False,
    ).hexdigest()
    tree_object_id = "0" * 40 if mutation == "tree-object-id" else object_id
    mode = "100755" if mutation == "tree-mode" else "100644"
    v_prefix = "h" if mutation == "assume-unchanged" else "H"
    f_prefix = "h" if mutation == "fsmonitor-valid" else "H"
    flags = "4000" if mutation == "debug-flags" else "0"
    live = b"different\n" if mutation == "live-mismatch" else blob
    monkeypatch.setattr(VERIFIER, "EXPECTED_ADDED_PATHS", (path,))

    def git_text(_root: Path, *arguments: str) -> str:
        if arguments[0] == "ls-tree":
            return f"{mode} blob {tree_object_id}\t{path}\n"
        if arguments[:3] == ("ls-files", "-v", "--stage"):
            return f"{v_prefix} 100644 {tree_object_id} 0\t{path}\n"
        if arguments[:3] == ("ls-files", "-f", "--stage"):
            return f"{f_prefix} 100644 {tree_object_id} 0\t{path}\n"
        if arguments[:2] == ("ls-files", "--debug"):
            return (
                f"{path}\n"
                "  ctime: 1:2\n"
                "  mtime: 3:4\n"
                "  dev: 5\tino: 6\n"
                "  uid: 7\tgid: 8\n"
                f"  size: {len(blob)}\tflags: {flags}\n"
            )
        raise AssertionError(arguments)

    monkeypatch.setattr(VERIFIER, "_git_text", git_text)
    monkeypatch.setattr(VERIFIER, "_git_bytes", lambda *_args: blob)
    monkeypatch.setattr(
        VERIFIER,
        "_read_stable_file",
        lambda *_args, **_kwargs: (live, {"size_bytes": len(live)}),
    )
    with pytest.raises(VERIFIER.EvidenceCustodyError):
        VERIFIER._release_file_identities(ROOT)


def test_sterile_git_runner_uses_fixed_executable_and_allowlisted_environment(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    executable = tmp_path / "git.exe"
    executable.write_bytes(b"fixed executable")
    observed: dict[str, object] = {}

    def run(argv: list[str], **kwargs: object) -> object:
        observed["argv"] = argv
        observed["kwargs"] = kwargs
        return SimpleNamespace(returncode=0, stdout=b"ok\n")

    monkeypatch.setattr(VERIFIER, "GIT_EXECUTABLE", executable)
    monkeypatch.setattr(VERIFIER.subprocess, "run", run)
    assert VERIFIER._git_text(ROOT, "rev-parse", "HEAD") == "ok\n"
    argv = observed["argv"]
    kwargs = observed["kwargs"]
    assert argv[0] == str(executable)
    assert "--no-replace-objects" in argv
    assert argv[-2:] == ["rev-parse", "HEAD"]
    assert kwargs["shell"] is False
    assert kwargs["stderr"] is subprocess.DEVNULL
    assert kwargs["stdin"] is subprocess.DEVNULL
    assert kwargs["close_fds"] is True
    environment = kwargs["env"]
    assert "PATH" not in environment
    assert "HOME" not in environment
    assert environment["GIT_CONFIG_NOSYSTEM"] == "1"
    assert environment["GIT_ATTR_SOURCE"] == "HEAD"
    assert environment["GIT_NO_REPLACE_OBJECTS"] == "1"
    assert environment["GIT_LITERAL_PATHSPECS"] == "1"


@pytest.mark.parametrize(
    ("stdout", "returncode"),
    (
        (b"bad\r\n", 0),
        (b"bad\0text", 0),
        (b"\xff", 0),
        (b"", 1),
    ),
)
def test_sterile_git_text_rejects_noncanonical_or_failed_output(
    stdout: bytes,
    returncode: int,
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    executable = tmp_path / "git.exe"
    executable.write_bytes(b"fixed executable")
    monkeypatch.setattr(VERIFIER, "GIT_EXECUTABLE", executable)
    monkeypatch.setattr(
        VERIFIER.subprocess,
        "run",
        lambda *_args, **_kwargs: SimpleNamespace(
            returncode=returncode,
            stdout=stdout,
        ),
    )
    with pytest.raises(VERIFIER.EvidenceCustodyError):
        VERIFIER._git_text(ROOT, "status")


def test_sterile_git_runner_rejects_executable_change_during_command(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    executable = tmp_path / "git.exe"
    executable.write_bytes(b"fixed executable")

    def run(*_args: object, **_kwargs: object) -> object:
        executable.write_bytes(b"changed executable")
        return SimpleNamespace(returncode=0, stdout=b"ok\n")

    monkeypatch.setattr(VERIFIER, "GIT_EXECUTABLE", executable)
    monkeypatch.setattr(VERIFIER.subprocess, "run", run)
    with pytest.raises(
        VERIFIER.EvidenceCustodyError,
        match="changed during command",
    ):
        VERIFIER._git_text(ROOT, "status")


@pytest.mark.parametrize(
    "record",
    (
        b"filter.attack.clean\nmalicious",
        b"include.path\nC:/malicious.gitconfig",
        b"includeif.gitdir:C:/repo.path\nC:/malicious.gitconfig",
        b"tag.gpgsign\ntrue",
        b"extensions.worktreeconfig\ntrue",
        b"core.fsmonitor\nmalicious",
        b"diff.attack.textconv\nmalicious",
    ),
)
def test_local_git_configuration_rejects_executable_and_tag_affecting_keys(
    record: bytes,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    payload = (
        (
            f"user.name\n{VERIFIER.TAGGER_NAME}\0user.email\n{VERIFIER.TAGGER_EMAIL}\0"
        ).encode("utf-8")
        + record
        + b"\0"
    )
    monkeypatch.setattr(VERIFIER, "_git_bytes", lambda *_args: payload)
    with pytest.raises(VERIFIER.EvidenceCustodyError):
        VERIFIER._git_local_config_entries(ROOT)


def test_local_git_configuration_requires_exact_prospective_tagger(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    wrong = b"user.name\nWrong Name\0user.email\nwrong@example.invalid\0"
    monkeypatch.setattr(VERIFIER, "_git_bytes", lambda *_args: wrong)
    with pytest.raises(
        VERIFIER.EvidenceCustodyError,
        match="tagger identity differs",
    ):
        VERIFIER._git_local_config_entries(ROOT)


def test_git_info_attributes_must_be_absent(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    common = tmp_path / "git-common"
    info = common / "info"
    info.mkdir(parents=True)
    attributes = info / "attributes"

    def git_text(_root: Path, *arguments: str) -> str:
        if arguments[-1] == "--git-common-dir":
            return f"{common.as_posix()}\n"
        if arguments[-2:] == ("--git-path", "info/attributes"):
            return f"{attributes.as_posix()}\n"
        raise AssertionError(arguments)

    monkeypatch.setattr(VERIFIER, "_git_text", git_text)
    VERIFIER._validate_git_attribute_safety(ROOT)
    attributes.write_bytes(b"*.bin filter=attack\n")
    with pytest.raises(VERIFIER.EvidenceCustodyError):
        VERIFIER._validate_git_attribute_safety(ROOT)


@pytest.mark.parametrize(
    "mutation",
    ("parent", "diff", "origin", "dirty", "preexisting-tag"),
)
def test_pre_tag_head_custody_rejects_invalid_release_candidate(
    mutation: str,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    head = "1" * 40
    tree = "2" * 40
    expected_diff = "".join(f"A\t{path}\n" for path in VERIFIER.EXPECTED_ADDED_PATHS)

    def git_text(_root: Path, *arguments: str) -> str:
        if arguments == ("rev-parse", "--verify", "HEAD^{commit}"):
            return f"{head}\n"
        if arguments == ("rev-parse", "--verify", "HEAD^{tree}"):
            return f"{tree}\n"
        if arguments[0] == "rev-list":
            parent = "0" * 40 if mutation == "parent" else VERIFIER.RELEASE_PARENT
            return f"{head} {parent}\n"
        if arguments == ("rev-parse", "--abbrev-ref", "HEAD"):
            return "release-branch\n"
        if arguments[0] == "status":
            return " M README.md\n" if mutation == "dirty" else ""
        if arguments[0] == "config":
            return (
                "https://invalid.example/repo.git\n"
                if mutation == "origin"
                else f"{VERIFIER.EXPECTED_ORIGIN}\n"
            )
        if arguments[0] == "diff-tree":
            return "" if mutation == "diff" else expected_diff
        if arguments[0] == "for-each-ref":
            return (
                f"refs/tags/{VERIFIER.RELEASE_TAG}\n"
                if mutation == "preexisting-tag"
                else ""
            )
        raise AssertionError(arguments)

    monkeypatch.setattr(VERIFIER, "_git_text", git_text)
    monkeypatch.setattr(VERIFIER, "_git_local_config_entries", lambda _root: {})
    monkeypatch.setattr(VERIFIER, "_validate_git_attribute_safety", lambda _root: None)
    monkeypatch.setattr(VERIFIER, "_release_file_identities", lambda _root: [])
    with pytest.raises(VERIFIER.EvidenceCustodyError):
        VERIFIER.validate_pre_tag_head_custody(ROOT)


def test_valid_pre_tag_head_custody_allows_attached_head(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    head = "1" * 40
    tree = "2" * 40
    identities = [
        {"path": path, "sha256": "a" * 64, "size_bytes": 1}
        for path in VERIFIER.EXPECTED_ADDED_PATHS
    ]

    def git_text(_root: Path, *arguments: str) -> str:
        if arguments == ("rev-parse", "--verify", "HEAD^{commit}"):
            return f"{head}\n"
        if arguments == ("rev-parse", "--verify", "HEAD^{tree}"):
            return f"{tree}\n"
        if arguments[0] == "rev-list":
            return f"{head} {VERIFIER.RELEASE_PARENT}\n"
        if arguments == ("rev-parse", "--abbrev-ref", "HEAD"):
            return "release-branch\n"
        if arguments[0] in {"status", "for-each-ref"}:
            return ""
        if arguments[0] == "config":
            return f"{VERIFIER.EXPECTED_ORIGIN}\n"
        if arguments[0] == "diff-tree":
            return "".join(f"A\t{path}\n" for path in VERIFIER.EXPECTED_ADDED_PATHS)
        raise AssertionError(arguments)

    monkeypatch.setattr(VERIFIER, "_git_text", git_text)
    monkeypatch.setattr(VERIFIER, "_git_local_config_entries", lambda _root: {})
    monkeypatch.setattr(VERIFIER, "_validate_git_attribute_safety", lambda _root: None)
    monkeypatch.setattr(
        VERIFIER,
        "_release_file_identities",
        lambda _root: identities,
    )
    assert VERIFIER.validate_pre_tag_head_custody(ROOT) == {
        "commit": head,
        "file_identities": identities,
        "prospective_tag": {
            "annotated": True,
            "cleanup": "verbatim",
            "commit": head,
            "explicit_commit_required": True,
            "sign": False,
            "tag": VERIFIER.RELEASE_TAG,
            "tagger": VERIFIER.TAGGER_IDENTITY,
            "tagger_environment": {
                "GIT_COMMITTER_EMAIL": VERIFIER.TAGGER_EMAIL,
                "GIT_COMMITTER_NAME": VERIFIER.TAGGER_NAME,
            },
        },
        "tree": tree,
    }


@pytest.mark.parametrize(
    "option",
    (
        "recovery_tar",
        "raw_quarantine_tar",
        "repair_bundle",
        "target_source_v1_bundle",
        "target_source_v2_bundle",
        "git_custody",
    ),
)
def test_print_tag_message_rejects_every_incompatible_option(option: str) -> None:
    values = {
        "git_custody": False,
        "print_tag_message": True,
        "raw_quarantine_tar": None,
        "recovery_tar": None,
        "repair_bundle": None,
        "target_source_v1_bundle": None,
        "target_source_v2_bundle": None,
    }
    values[option] = True if option == "git_custody" else Path("supplied")
    with pytest.raises(VERIFIER.EvidenceCustodyError):
        VERIFIER._validate_cli_options(argparse.Namespace(**values))


def test_incompatible_print_cli_is_rejected_before_evidence_reads(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    called = {"verify": False}

    def verify(_root: Path) -> dict[str, object]:
        called["verify"] = True
        return {}

    monkeypatch.setattr(VERIFIER, "verify_committed_custody", verify)
    with pytest.raises(SystemExit):
        VERIFIER.main(["--print-tag-message", "--git-custody"])
    assert called["verify"] is False


def test_print_tag_message_uses_pre_tag_custody_and_raw_utf8_output(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    identities = [
        {"path": path, "sha256": "a" * 64, "size_bytes": 1}
        for path in VERIFIER.EXPECTED_ADDED_PATHS
    ]
    output = io.BytesIO()
    fake_sys = SimpleNamespace(
        dont_write_bytecode=True,
        flags=SimpleNamespace(isolated=1),
        stdout=SimpleNamespace(buffer=output),
    )
    called = {"pre_tag": False}

    def pre_tag(_root: Path) -> dict[str, object]:
        called["pre_tag"] = True
        return {"file_identities": identities}

    monkeypatch.setattr(VERIFIER, "sys", fake_sys)
    monkeypatch.setattr(VERIFIER, "verify_committed_custody", lambda _root: {})
    monkeypatch.setattr(VERIFIER, "validate_pre_tag_head_custody", pre_tag)
    assert VERIFIER.main(["--print-tag-message"]) == 0
    expected = VERIFIER.release_tag_message(identities).encode("utf-8")
    assert called["pre_tag"] is True
    assert output.getvalue() == expected
    assert b"\r" not in output.getvalue()


def test_verification_result_is_explicitly_nonadvancing() -> None:
    result = VERIFIER.build_verification_result(
        committed={"payload_count": 5},
        recovery_archive=None,
        raw_archive=None,
        bundles={role: None for role in VERIFIER.BUNDLE_IDENTITIES},
        git_custody=None,
    )
    assert result["authority"] == VERIFIER.AUTHORITY
    assert not any(result["authority"].values())
    assert result["nonadvancing"] is True
    assert result["external"]["recovery_archive"]["checked"] is False
    assert result["git_custody"] == {
        "checked": False,
        "required_for_release": True,
    }
    assert result["status"] == VERIFIER.RESULT_STATUS_PARTIAL
    assert result["scope"] == {
        "committed_payloads_checked": 5,
        "complete": False,
        "external_checks_complete": False,
        "git_release_custody_checked": False,
        "partial_reasons": [
            "external-recovery-archive-not-checked",
            "external-raw-quarantine-archive-not-checked",
            "external-repair-bundle-not-checked",
            "external-target-source-v1-bundle-not-checked",
            "external-target-source-v2-bundle-not-checked",
            "git-release-custody-not-checked",
        ],
    }


def test_verification_result_is_complete_only_when_every_scope_is_checked() -> None:
    checked = {"checked": True}
    external_only = VERIFIER.build_verification_result(
        committed={"payload_count": 5},
        recovery_archive=checked,
        raw_archive=checked,
        bundles={role: checked for role in VERIFIER.BUNDLE_IDENTITIES},
        git_custody=None,
    )
    assert external_only["status"] == VERIFIER.RESULT_STATUS_PARTIAL
    assert external_only["scope"]["external_checks_complete"] is True
    assert external_only["scope"]["partial_reasons"] == [
        "git-release-custody-not-checked"
    ]
    complete = VERIFIER.build_verification_result(
        committed={"payload_count": 5},
        recovery_archive=checked,
        raw_archive=checked,
        bundles={role: checked for role in VERIFIER.BUNDLE_IDENTITIES},
        git_custody=checked,
    )
    assert complete["status"] == VERIFIER.RESULT_STATUS_COMPLETE
    assert complete["scope"] == {
        "committed_payloads_checked": 5,
        "complete": True,
        "external_checks_complete": True,
        "git_release_custody_checked": True,
        "partial_reasons": [],
    }


@pytest.mark.parametrize("role", ("recovery", "raw", "bundle", "git"))
def test_verification_result_rejects_false_checked_supplied_rows(role: str) -> None:
    checked = {"checked": True}
    recovery: dict[str, object] = checked
    raw: dict[str, object] = checked
    bundles = {name: checked for name in VERIFIER.BUNDLE_IDENTITIES}
    git: dict[str, object] = checked
    if role == "recovery":
        recovery = {"checked": False}
    elif role == "raw":
        raw = {"checked": False}
    elif role == "bundle":
        bundles["repair_bundle"] = {"checked": False}
    elif role == "git":
        git = {"checked": False}
    else:
        raise AssertionError(role)
    with pytest.raises(VERIFIER.EvidenceCustodyError):
        VERIFIER.build_verification_result(
            committed={"payload_count": 5},
            recovery_archive=recovery,
            raw_archive=raw,
            bundles=bundles,
            git_custody=git,
        )


def test_release_diff_allowlist_is_exact_and_parent_is_repair_commit() -> None:
    assert len(VERIFIER.EXPECTED_ADDED_PATHS) == 11
    assert list(VERIFIER.EXPECTED_ADDED_PATHS) == sorted(
        VERIFIER.EXPECTED_ADDED_PATHS, key=lambda value: value.encode("ascii")
    )
    assert VERIFIER.RELEASE_PARENT == VERIFIER.REPAIR_SOURCE["commit"]
    assert VERIFIER.RELEASE_TAG == ("private-d0r4-exp016-failure-recovery-evidence-v1")
