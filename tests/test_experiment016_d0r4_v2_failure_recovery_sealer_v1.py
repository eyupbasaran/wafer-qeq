from __future__ import annotations

import copy
import hashlib
import importlib.util
import io
import json
import os
import sys
import tarfile
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
MODULE_PATH = ROOT / "tools/seal_exp016_d0r4_v2_failure_recovery_v1.py"
EVIDENCE = ROOT / "provenance/d0r4/failure-repair-v1/evidence-inputs"
SPEC = importlib.util.spec_from_file_location(
    "_waferqeq_test_exp016_d0r4_v2_failure_recovery_sealer_v1",
    MODULE_PATH,
)
assert SPEC is not None and SPEC.loader is not None
SEALER = importlib.util.module_from_spec(SPEC)
sys.modules[SPEC.name] = SEALER
SPEC.loader.exec_module(SEALER)


def inventory_bytes() -> bytes:
    return (EVIDENCE / "campaign-raw-inventory-v1.json").read_bytes()


def inventory() -> dict[str, object]:
    value = json.loads(inventory_bytes())
    assert isinstance(value, dict)
    return value


def test_repair_verifier_dependency_pin_matches_exact_bytes() -> None:
    payload = (ROOT / SEALER.VERIFIER_RELATIVE_PATH).read_bytes()
    assert hashlib.sha256(payload).hexdigest() == SEALER.VERIFIER_SHA256


def reseal_inventory(
    value: dict[str, object], monkeypatch: pytest.MonkeyPatch
) -> bytes:
    payload = SEALER.canonical_json_bytes(value) + b"\n"
    monkeypatch.setattr(SEALER, "INVENTORY_SHA256", hashlib.sha256(payload).hexdigest())
    monkeypatch.setattr(SEALER, "INVENTORY_SIZE", len(payload))
    return payload


def test_pinned_inventory_is_complete_and_contains_only_bounded_unsafe_output() -> None:
    _root, rows = SEALER.validate_inventory(inventory_bytes())
    assert len(rows) == SEALER.EXPECTED_MEMBER_COUNT == 63
    unsafe = [row for row in rows if int(row["mode_octal"], 8) & 0o022]
    assert len(unsafe) == SEALER.EXPECTED_UNSAFE_MEMBER_COUNT == 18
    assert all(
        row["path"] == SEALER.UNSAFE_PREFIX
        or str(row["path"]).startswith(f"{SEALER.UNSAFE_PREFIX}/")
        for row in unsafe
    )
    failing = next(
        row
        for row in rows
        if row["path"]
        == "exp016-d0r4-target-compile-v2/run-001/source/out/out.json"
    )
    assert failing == {
        "mode_octal": "0664",
        "path": "exp016-d0r4-target-compile-v2/run-001/source/out/out.json",
        "sha256": "70ea3b9d155cc35799eeddf81dc335a892bad7f2b3859b764dee50b3b5bd7970",
        "size_bytes": 71,
        "type": "file",
    }


@pytest.mark.parametrize(
    "mutation",
    (
        "archive-hash",
        "archive-size",
        "authority",
        "receipt",
        "label",
        "schema",
        "duplicate-path",
        "reordered",
        "unsafe-outside-output",
        "extra-member",
        "file-hash",
        "file-size",
        "directory-size",
        "member-type",
    ),
)
def test_inventory_semantics_reject_neighboring_mutations(
    mutation: str, monkeypatch: pytest.MonkeyPatch
) -> None:
    value = inventory()
    members = value["members"]
    if mutation == "archive-hash":
        value["archive_sha256"] = "0" * 64
    elif mutation == "archive-size":
        value["archive_size_bytes"] += 1
    elif mutation == "authority":
        value["authority"]["compiler_observation"] = True
    elif mutation == "receipt":
        value["campaign_receipt_sha256"] = "0" * 64
    elif mutation == "label":
        value["label"] = "authoritative"
    elif mutation == "schema":
        value["schema"] = "waferqeq.invalid"
    elif mutation == "duplicate-path":
        members[1]["path"] = members[0]["path"]
    elif mutation == "reordered":
        members[0], members[1] = members[1], members[0]
    elif mutation == "unsafe-outside-output":
        unsafe = next(row for row in members if row["mode_octal"] == "0664")
        unsafe["path"] = "exp016-d0r4-target-compile-v2/run-001/source/evil.json"
        members.sort(key=lambda row: row["path"].encode("ascii"))
    elif mutation == "extra-member":
        members.append(
            {
                "mode_octal": "0600",
                "path": "exp016-d0r4-target-compile-v2/run-001/extra",
                "sha256": hashlib.sha256(b"").hexdigest(),
                "size_bytes": 0,
                "type": "file",
            }
        )
        members.sort(key=lambda row: row["path"].encode("ascii"))
    elif mutation == "file-hash":
        next(row for row in members if row["type"] == "file")["sha256"] = "0" * 64
    elif mutation == "file-size":
        next(row for row in members if row["type"] == "file")["size_bytes"] += 1
    elif mutation == "directory-size":
        next(row for row in members if row["type"] == "directory")["size_bytes"] = 1
    elif mutation == "member-type":
        next(row for row in members if row["type"] == "file")["type"] = "symlink"
    else:
        raise AssertionError(mutation)
    payload = SEALER.canonical_json_bytes(value) + b"\n"
    if mutation not in {"file-hash", "file-size"}:
        payload = reseal_inventory(value, monkeypatch)
    with pytest.raises(SEALER.RecoverySealError):
        SEALER.validate_inventory(payload)


def test_archive_is_deterministic_ustar_and_preserves_quarantine_modes() -> None:
    rows = [
        {"mode_octal": "0700", "path": "root", "size_bytes": 0, "type": "directory"},
        {
            "mode_octal": "0664",
            "path": "root/source/out/out.json",
            "sha256": hashlib.sha256(b"{}\n").hexdigest(),
            "size_bytes": 3,
            "type": "file",
        },
    ]
    payloads = {"root/source/out/out.json": b"{}\n"}
    compact = {"closure-inputs/receipt.json": b"receipt\n"}
    first, first_rows = SEALER.assemble_archive(rows, payloads, compact)
    second, second_rows = SEALER.assemble_archive(rows, payloads, compact)
    assert first == second
    assert first_rows == second_rows
    assert not any("raw-quarantine" in row["path"] for row in first_rows)
    with tarfile.open(fileobj=io.BytesIO(first), mode="r:") as archive:
        members = archive.getmembers()
    assert [member.name.rstrip("/") for member in members] == sorted(
        member.name.rstrip("/") for member in members
    )
    output = next(
        member for member in members if member.name == "campaign/root/source/out/out.json"
    )
    assert output.mode == 0o664
    assert output.uid == output.gid == output.mtime == 0
    assert output.uname == output.gname == ""


@pytest.mark.parametrize(
    "field",
    ("device", "gid", "inode", "mode_octal", "nlink", "size_bytes", "uid"),
)
def test_cross_scan_host_continuity_rejects_every_identity_neighbor(field: str) -> None:
    identity = {
        "device": 1,
        "gid": 1000,
        "inode": 2,
        "mode_octal": "0664",
        "nlink": 1,
        "size_bytes": 71,
        "uid": 1000,
    }
    row = {
        "before_open_after_equal": True,
        "identity": identity,
        "path": "campaign/source/out/out.json",
    }
    scans = [[copy.deepcopy(row)] for _ in range(3)]
    changed = scans[2][0]["identity"]
    changed[field] = "0600" if field == "mode_octal" else changed[field] + 1
    with pytest.raises(SEALER.RecoverySealError, match="changed across"):
        SEALER._same_host_observations(scans)


def test_manifest_is_strictly_nonadvancing_and_binds_external_raw_tar() -> None:
    host = [
        {
            "before_open_after_equal": True,
            "observations": [
                {
                    "device": 1,
                    "gid": 1000,
                    "inode": 2,
                    "mode_octal": "0700",
                    "nlink": 2,
                    "size_bytes": 0,
                    "uid": 1000,
                }
            ]
            * 3,
            "path": "campaign",
        }
    ]
    manifest = SEALER.assemble_manifest(
        archive_path=Path("/seal/recovery.tar"),
        archive_payload=b"tar",
        member_rows=[],
        input_bindings=[],
        host_observations=host,
    )
    assert manifest["authority"] == SEALER.AUTHORITY
    assert not any(manifest["authority"].values())
    assert manifest["external_raw_quarantine"] == {
        "archive_rehashed": True,
        "sha256": SEALER.RAW_ARCHIVE_SHA256,
        "size_bytes": SEALER.RAW_ARCHIVE_SIZE,
        "vendored_in_recovery_seal": False,
    }


def test_manifest_schema_freezes_exact_counts_and_full_false_authority() -> None:
    schema = json.loads(
        (
            ROOT
            / "provenance/d0r4/exp016-d0r4-v2-failure-recovery-seal-manifest-schema-v1.json"
        ).read_bytes()
    )
    bindings = schema["properties"]["input_bindings"]
    members = schema["properties"]["members"]
    authority = schema["$defs"]["falseAuthority"]
    assert bindings["minItems"] == bindings["maxItems"] == 17
    assert members["minItems"] == members["maxItems"] == 80
    assert set(authority["required"]) == set(SEALER.AUTHORITY)
    assert set(authority["properties"]) == set(SEALER.AUTHORITY)
    assert all(value == {"const": False} for value in authority["properties"].values())


@pytest.mark.skipif(os.name != "posix", reason="Linux no-follow directory semantics")
def test_secure_parent_rejects_symlink(tmp_path: Path) -> None:
    real = tmp_path / "real"
    real.mkdir(mode=0o700)
    link = tmp_path / "link"
    link.symlink_to(real, target_is_directory=True)
    with pytest.raises(SEALER.RecoverySealError, match="unsafe directory type"):
        SEALER._open_secure_directory(link, expected_mode="0700")


@pytest.mark.skipif(os.name != "posix", reason="Linux owner/mode custody semantics")
def test_preexisting_seal_rejects_non_owner_only_root(tmp_path: Path) -> None:
    seal_root = tmp_path / "seal"
    seal_root.mkdir(mode=0o700)
    seal_root.chmod(0o750)
    with pytest.raises(SEALER.RecoverySealError, match="directory custody differs"):
        SEALER.validate_preexisting_seal(seal_root)


@pytest.mark.skipif(os.name != "posix", reason="Linux dirfd no-follow semantics")
def test_preexisting_seal_rejects_symlink_archive_child(tmp_path: Path) -> None:
    seal_root = tmp_path / "seal"
    seal_root.mkdir(mode=0o700)
    target = tmp_path / "archive"
    target.write_bytes(b"not-an-archive")
    (seal_root / SEALER.RECOVERY_ARCHIVE_NAME).symlink_to(target)
    with pytest.raises(SEALER.RecoverySealError, match="unsafe file type"):
        SEALER.validate_preexisting_seal(seal_root)


@pytest.mark.skipif(os.name != "posix", reason="Linux renameat2 semantics")
def test_atomic_no_replace_refuses_racing_destination(tmp_path: Path) -> None:
    tmp_path.chmod(0o700)
    source = tmp_path / "source"
    target = tmp_path / "target"
    source.mkdir(mode=0o700)
    target.mkdir(mode=0o700)
    parent_fd, _ = SEALER._open_secure_directory(tmp_path, expected_mode="0700")
    try:
        with pytest.raises(SEALER.RecoverySealError, match="already exists"):
            SEALER._rename_no_replace_at(parent_fd, source.name, target.name)
    finally:
        os.close(parent_fd)
