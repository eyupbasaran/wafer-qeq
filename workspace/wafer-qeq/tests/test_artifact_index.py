from __future__ import annotations

from copy import deepcopy
import hashlib
import io
import json
import os
from pathlib import Path
import tarfile

import pytest

import waferqeq_artifacts as artifact_module
from waferqeq_artifacts import (
    ARCHIVE_MANIFEST_COVERAGE,
    ARCHIVE_MANIFEST_FORMAT,
    ArtifactError,
    FILE_SET_INVENTORY_FORMAT,
    fetch_artifact,
    install_artifact,
    load_index,
    parse_index,
    verify_artifact,
)


REPOSITORY = Path(__file__).resolve().parents[1]
NORMATIVE_INDEX = REPOSITORY / "evidence" / "artifact-index-v1.json"


def _sha256(payload: bytes) -> str:
    return hashlib.sha256(payload).hexdigest()


def _availability() -> dict[str, object]:
    return {
        "class": "restricted",
        "public_payload_available": False,
        "redistribution_status": "test-only",
        "payload_spdx": None,
        "review_status": "pending",
    }


def _member(
    path: str,
    payload: bytes,
    *,
    media_type: str,
    format_name: str,
    sources: list[dict[str, str]] | None = None,
) -> dict[str, object]:
    return {
        "path": path,
        "size_bytes": len(payload),
        "sha256": _sha256(payload),
        "media_type": media_type,
        "format": format_name,
        "sources": [] if sources is None else sources,
    }


def _inventory_root(members: list[dict[str, object]]) -> str:
    records = "".join(
        f"{member['path']}\t{member['size_bytes']}\t{member['sha256']}\n"
        for member in sorted(members, key=lambda item: str(item["path"]))
    ).encode("ascii")
    return _sha256(records)


def _file_set_entry(
    payloads: dict[str, bytes],
    *,
    install_path: str = "data/generated/demo-exact-v1",
) -> dict[str, object]:
    members = [
        _member(
            name,
            payload,
            media_type="application/json"
            if name.endswith(".json")
            else "application/octet-stream",
            format_name="json" if name.endswith(".json") else "binary",
        )
        for name, payload in sorted(payloads.items())
    ]
    return {
        "artifact_id": "chemistry.demo-exact-v1",
        "artifact_version": 1,
        "description": "Exact test chemistry payload.",
        "kind": "file-set",
        "roles": ["artifact-required-test-input", "chemistry-input"],
        "claim_ids": ["CHEMISTRY-TEST"],
        "install_path": install_path,
        "availability": _availability(),
        "dependencies": [],
        "provenance": [],
        "content": {
            "total_size_bytes": sum(len(payload) for payload in payloads.values()),
            "inventory_format": FILE_SET_INVENTORY_FORMAT,
            "inventory_root_sha256": _inventory_root(members),
            "members": members,
            "cross_links": [
                {
                    "json_member": "manifest.json",
                    "json_pointer": "/payload_sha256",
                    "target_member": "payload.bin",
                }
            ],
            "semantic_validators": [],
        },
    }


def _write_file_set(root: Path, payloads: dict[str, bytes]) -> None:
    root.mkdir(parents=True)
    for name, payload in payloads.items():
        (root / name).write_bytes(payload)


def _base_payloads() -> dict[str, bytes]:
    payload = b"exact-payload\n"
    manifest = json.dumps(
        {"payload_sha256": _sha256(payload)},
        sort_keys=True,
        separators=(",", ":"),
    ).encode("ascii")
    return {"manifest.json": manifest, "payload.bin": payload}


def _tar_member(name: str, payload: bytes) -> tuple[tarfile.TarInfo, bytes]:
    member = tarfile.TarInfo(name)
    member.size = len(payload)
    member.mode = 0o444
    member.mtime = 0
    return member, payload


def _archive_entry(
    directory: Path,
    *,
    mutation: str | None = None,
    install_path: str = "evidence/demo-campaign.tar.gz",
) -> dict[str, object]:
    directory.mkdir(parents=True, exist_ok=True)
    archive_path = directory / "source.tar.gz"
    root = "demo-campaign"
    result = b'{"status":"passed"}\n'
    verification = b'{"status":"verification-passed"}\n'
    declared_files = {
        "result.json": result,
        "verification.json": verification,
    }
    if mutation == "manifest-omits-member":
        manifest_files = {"result.json": result}
    else:
        manifest_files = declared_files
    manifest = "".join(
        f"{_sha256(payload)}  ./{name}\n"
        for name, payload in sorted(manifest_files.items())
    ).encode("ascii")

    tar_records: list[tuple[tarfile.TarInfo, bytes | None]] = []
    root_member = tarfile.TarInfo(root)
    root_member.type = tarfile.DIRTYPE
    root_member.mode = 0o755
    root_member.mtime = 0
    tar_records.append((root_member, None))
    result_member, result_payload = _tar_member(f"{root}/result.json", result)
    tar_records.append((result_member, result_payload))
    if mutation == "duplicate-member":
        duplicate, duplicate_payload = _tar_member(f"{root}/result.json", result)
        tar_records.append((duplicate, duplicate_payload))
    if mutation == "link-member":
        link = tarfile.TarInfo(f"{root}/verification.json")
        link.type = tarfile.SYMTYPE
        link.linkname = "../outside"
        link.mode = 0o777
        link.mtime = 0
        tar_records.append((link, None))
    else:
        verification_name = (
            f"{root}/../outside.json"
            if mutation == "traversal-member"
            else f"{root}/verification.json"
        )
        verification_member, verification_payload = _tar_member(
            verification_name, verification
        )
        tar_records.append((verification_member, verification_payload))
    manifest_member, manifest_payload = _tar_member(
        f"{root}/ARTIFACTS.sha256", manifest
    )
    tar_records.append((manifest_member, manifest_payload))
    with tarfile.open(archive_path, mode="w:gz", format=tarfile.GNU_FORMAT) as archive:
        for member, payload in tar_records:
            archive.addfile(
                member,
                None if payload is None else io.BytesIO(payload),
            )

    regular_payloads = [
        payload for member, payload in tar_records if member.isfile() and payload
    ]
    regular_count = len(regular_payloads)
    member_count = len(tar_records)
    if mutation == "link-member":
        # The index describes the allowed shape; the actual link must be rejected
        # before count or checksum interpretation can weaken that contract.
        regular_count = 3
    archive_bytes = archive_path.read_bytes()
    return {
        "artifact_id": "evidence.demo-campaign",
        "artifact_version": 1,
        "description": "Exact test evidence archive.",
        "kind": "opaque-archive",
        "roles": ["claim-evidence"],
        "claim_ids": ["E-TEST-001"],
        "install_path": install_path,
        "availability": _availability(),
        "dependencies": ["chemistry.demo-exact-v1@1"],
        "provenance": [
            {
                "name": "producer-input-manifest",
                "kind": "sha256",
                "value": "0" * 64,
            }
        ],
        "content": {
            "size_bytes": len(archive_bytes),
            "sha256": _sha256(archive_bytes),
            "media_type": "application/gzip",
            "format": "tar+gzip",
            "sources": [],
            "archive": {
                "root_prefix": root,
                "member_count": member_count,
                "regular_file_count": regular_count,
                "directory_count": 1,
                "total_regular_size_bytes": sum(
                    len(payload) for payload in regular_payloads
                ),
                "maximum_regular_file_size_bytes": max(
                    len(payload) for payload in regular_payloads
                ),
                "manifest": {
                    "path": f"{root}/ARTIFACTS.sha256",
                    "size_bytes": len(manifest),
                    "sha256": _sha256(manifest),
                    "format": ARCHIVE_MANIFEST_FORMAT,
                    "line_count": len(manifest.splitlines()),
                    "coverage": ARCHIVE_MANIFEST_COVERAGE,
                },
                "critical_members": [
                    {
                        "path": f"{root}/result.json",
                        "size_bytes": len(result),
                        "sha256": _sha256(result),
                    }
                ],
            },
        },
    }


def _index_record(
    file_entry: dict[str, object],
    archive_entry: dict[str, object] | None = None,
) -> dict[str, object]:
    artifacts = [file_entry]
    if archive_entry is not None:
        artifacts.append(archive_entry)
    return {
        "schema": "waferqeq.artifact-index",
        "schema_version": 1,
        "index_id": "waferqeq-test-artifacts-v1",
        "release_state": "draft",
        "hash_algorithm": "sha256",
        "source_seal": {
            "mode": "external-receipt",
            "required_for_registered_runs": True,
        },
        "artifacts": artifacts,
    }


def _write_index(path: Path, record: dict[str, object]) -> None:
    path.write_text(
        json.dumps(record, sort_keys=True, indent=2) + "\n",
        encoding="utf-8",
    )


def test_valid_index_parses_and_normative_index_is_compatible_if_present(
    tmp_path: Path,
) -> None:
    payloads = _base_payloads()
    archive = _archive_entry(tmp_path / "archive")
    record = _index_record(_file_set_entry(payloads), archive)
    index = parse_index(record)
    assert [entry.artifact_id for entry in index.artifacts] == [
        "chemistry.demo-exact-v1",
        "evidence.demo-campaign",
    ]

    if NORMATIVE_INDEX.exists():
        normative = load_index(NORMATIVE_INDEX)
        assert {entry.artifact_id for entry in normative.artifacts} == {
            "chemistry.lammps-reaxff-cho105-exact-v1",
            "evidence.gate-e.geometry-batching-campaign-v4",
        }


def test_index_rejects_duplicate_and_unknown_keys(tmp_path: Path) -> None:
    record = _index_record(_file_set_entry(_base_payloads()))
    path = tmp_path / "index.json"
    payload = json.dumps(record, separators=(",", ":")).encode("ascii")
    duplicate = payload.replace(
        b'{"schema":',
        b'{"schema":"duplicate","schema":',
        1,
    )
    path.write_bytes(duplicate)
    with pytest.raises(ArtifactError, match="duplicate JSON object key"):
        load_index(path)

    unknown = deepcopy(record)
    unknown["artifacts"][0]["unreviewed_extension"] = True
    with pytest.raises(ArtifactError, match="unknown"):
        parse_index(unknown)


@pytest.mark.parametrize(
    ("field_path", "bad_value"),
    [
        (("artifacts", 0, "install_path"), "../outside"),
        (("artifacts", 0, "install_path"), "C:/outside"),
        (
            ("artifacts", 0, "content", "members", 0, "path"),
            "../manifest.json",
        ),
        (
            ("artifacts", 0, "content", "members", 0, "path"),
            "nested/manifest.json",
        ),
    ],
)
def test_index_rejects_noncanonical_paths(
    field_path: tuple[object, ...],
    bad_value: object,
) -> None:
    record: object = _index_record(_file_set_entry(_base_payloads()))
    current = record
    for component in field_path[:-1]:
        current = current[component]  # type: ignore[index]
    current[field_path[-1]] = bad_value  # type: ignore[index]
    with pytest.raises(ArtifactError, match="path|flat"):
        parse_index(record)


@pytest.mark.parametrize(
    "bad_path",
    [
        "data/generated/bad\tname",
        "data/generated/trailing.",
        "data/CON/payload",
        "data/nul.txt/payload",
    ],
)
def test_index_rejects_control_ambiguous_and_windows_reserved_paths(
    bad_path: str,
) -> None:
    record = _index_record(_file_set_entry(_base_payloads(), install_path=bad_path))
    with pytest.raises(ArtifactError, match="portable|ambiguous|reserved"):
        parse_index(record)


@pytest.mark.parametrize("field", ["roles", "claim_ids"])
def test_index_requires_nonempty_roles_and_claims(field: str) -> None:
    record = _index_record(_file_set_entry(_base_payloads()))
    record["artifacts"][0][field] = []
    with pytest.raises(ArtifactError, match="at least 1"):
        parse_index(record)


def test_index_requires_nonempty_archive_critical_members(tmp_path: Path) -> None:
    file_entry = _file_set_entry(_base_payloads())
    archive_entry = _archive_entry(tmp_path / "archive")
    archive_entry["content"]["archive"]["critical_members"] = []
    with pytest.raises(ArtifactError, match="critical_members.*nonempty"):
        parse_index(_index_record(file_entry, archive_entry))


def test_index_rejects_dot_leading_and_casefold_colliding_flat_members() -> None:
    payloads = _base_payloads()
    dot_entry = _file_set_entry(payloads)
    dot_members = dot_entry["content"]["members"]
    dot_members[0]["path"] = ".manifest.json"
    dot_entry["content"]["cross_links"][0]["json_member"] = ".manifest.json"
    dot_entry["content"]["inventory_root_sha256"] = _inventory_root(dot_members)
    with pytest.raises(ArtifactError, match="portable flat"):
        parse_index(_index_record(dot_entry))

    collision_entry = _file_set_entry(payloads)
    collision_members = collision_entry["content"]["members"]
    collision_members.append(
        _member(
            "PAYLOAD.bin",
            payloads["payload.bin"],
            media_type="application/octet-stream",
            format_name="binary",
        )
    )
    collision_members.sort(key=lambda item: str(item["path"]))
    collision_entry["content"]["total_size_bytes"] += len(payloads["payload.bin"])
    collision_entry["content"]["inventory_root_sha256"] = _inventory_root(
        collision_members
    )
    with pytest.raises(ArtifactError, match="case-fold-colliding"):
        parse_index(_index_record(collision_entry))


def test_index_requires_unique_sorted_cross_links() -> None:
    duplicate = _index_record(_file_set_entry(_base_payloads()))
    links = duplicate["artifacts"][0]["content"]["cross_links"]
    links.append(deepcopy(links[0]))
    with pytest.raises(ArtifactError, match="unique and sorted"):
        parse_index(duplicate)

    unsorted = _index_record(_file_set_entry(_base_payloads()))
    links = unsorted["artifacts"][0]["content"]["cross_links"]
    links.append(
        {
            "json_member": "manifest.json",
            "json_pointer": "/alpha",
            "target_member": "payload.bin",
        }
    )
    with pytest.raises(ArtifactError, match="unique and sorted"):
        parse_index(unsorted)


@pytest.mark.parametrize(
    "archive_install_path",
    [
        "DATA/GENERATED/DEMO-EXACT-V1",
        "data/generated/demo-exact-v1/archive.tar.gz",
    ],
)
def test_index_rejects_casefold_and_hierarchical_install_collisions(
    tmp_path: Path,
    archive_install_path: str,
) -> None:
    file_entry = _file_set_entry(_base_payloads())
    archive_entry = _archive_entry(
        tmp_path / "archive", install_path=archive_install_path
    )
    with pytest.raises(ArtifactError, match="collision|overlap"):
        parse_index(_index_record(file_entry, archive_entry))


def test_index_rejects_wrong_file_set_size_hash_and_inventory_root() -> None:
    baseline = _index_record(_file_set_entry(_base_payloads()))
    for key, value, pattern in (
        ("total_size_bytes", 1, "total_size_bytes"),
        ("inventory_root_sha256", "0" * 64, "inventory_root_sha256"),
    ):
        record = deepcopy(baseline)
        record["artifacts"][0]["content"][key] = value
        with pytest.raises(ArtifactError, match=pattern):
            parse_index(record)

    uppercase = deepcopy(baseline)
    uppercase["artifacts"][0]["content"]["members"][0]["sha256"] = "A" * 64
    with pytest.raises(ArtifactError, match="lowercase SHA-256"):
        parse_index(uppercase)


def test_file_set_verification_rejects_partial_extra_and_wrong_content(
    tmp_path: Path,
) -> None:
    payloads = _base_payloads()
    entry = _file_set_entry(payloads)
    index = parse_index(_index_record(entry))
    target = tmp_path / entry["install_path"]
    target.mkdir(parents=True)
    (target / "manifest.json").write_bytes(payloads["manifest.json"])
    with pytest.raises(ArtifactError, match="member set differs"):
        verify_artifact(index, "chemistry.demo-exact-v1", root=tmp_path)

    (target / "payload.bin").write_bytes(b"wrong")
    with pytest.raises(ArtifactError, match="size differs|SHA-256 differs"):
        verify_artifact(index, "chemistry.demo-exact-v1", root=tmp_path)

    (target / "payload.bin").write_bytes(payloads["payload.bin"])
    (target / "extra.bin").write_bytes(b"extra")
    with pytest.raises(ArtifactError, match="member set differs"):
        verify_artifact(index, "chemistry.demo-exact-v1", root=tmp_path)


def test_file_set_cross_link_must_match_even_when_all_file_hashes_match(
    tmp_path: Path,
) -> None:
    payloads = _base_payloads()
    wrong_manifest = b'{"payload_sha256":"' + b"0" * 64 + b'"}'
    payloads["manifest.json"] = wrong_manifest
    entry = _file_set_entry(payloads)
    index = parse_index(_index_record(entry))
    target = tmp_path / entry["install_path"]
    _write_file_set(target, payloads)
    with pytest.raises(ArtifactError, match="does not bind"):
        verify_artifact(index, "chemistry.demo-exact-v1", root=tmp_path)


def test_file_set_semantics_use_private_snapshot_and_detect_source_mutation(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    payloads = _base_payloads()
    entry = _file_set_entry(payloads)
    index = parse_index(_index_record(entry))
    target = tmp_path / entry["install_path"]
    _write_file_set(target, payloads)
    original_cross_links = artifact_module._verify_cross_links
    state = {"cross_links": False, "semantics": False}

    def observe_cross_links(snapshot: Path, content: object) -> None:
        assert snapshot != target
        assert (snapshot / "payload.bin").read_bytes() == payloads["payload.bin"]
        original_cross_links(snapshot, content)
        state["cross_links"] = True

    def mutate_during_semantics(snapshot: Path, validators: object) -> None:
        assert snapshot != target
        assert (snapshot / "manifest.json").read_bytes() == payloads["manifest.json"]
        changed = bytearray(payloads["payload.bin"])
        changed[0] ^= 1
        (target / "payload.bin").write_bytes(changed)
        state["semantics"] = True

    monkeypatch.setattr(artifact_module, "_verify_cross_links", observe_cross_links)
    monkeypatch.setattr(artifact_module, "_verify_semantics", mutate_during_semantics)
    with pytest.raises(ArtifactError, match="changed during snapshot verification"):
        verify_artifact(index, "chemistry.demo-exact-v1", root=tmp_path)
    assert state == {"cross_links": True, "semantics": True}


def test_file_set_binds_root_identity_through_semantic_completion(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    payloads = _base_payloads()
    entry = _file_set_entry(payloads)
    index = parse_index(_index_record(entry))
    target = tmp_path / entry["install_path"]
    _write_file_set(target, payloads)

    def mutate_root(snapshot: Path, validators: object) -> None:
        assert snapshot != target
        (target / "late-extra.bin").write_bytes(b"late mutation\n")

    monkeypatch.setattr(artifact_module, "_verify_semantics", mutate_root)
    with pytest.raises(ArtifactError, match="directory changed during verification"):
        verify_artifact(index, "chemistry.demo-exact-v1", root=tmp_path)


def test_file_set_member_symlink_is_rejected_when_supported(
    tmp_path: Path,
) -> None:
    payloads = _base_payloads()
    entry = _file_set_entry(payloads)
    index = parse_index(_index_record(entry))
    target = tmp_path / entry["install_path"]
    target.mkdir(parents=True)
    (target / "manifest.json").write_bytes(payloads["manifest.json"])
    outside = tmp_path / "outside.bin"
    outside.write_bytes(payloads["payload.bin"])
    try:
        os.symlink(outside, target / "payload.bin")
    except OSError as error:
        pytest.skip(f"host cannot create symlinks: {error}")
    with pytest.raises(ArtifactError, match="link or reparse"):
        verify_artifact(index, "chemistry.demo-exact-v1", root=tmp_path)


def test_local_file_set_install_is_exact_atomic_and_nonmerging(
    tmp_path: Path,
) -> None:
    payloads = _base_payloads()
    entry = _file_set_entry(payloads)
    index = parse_index(_index_record(entry))
    source = tmp_path / "source"
    root = tmp_path / "repository"
    source.mkdir()
    root.mkdir()
    for name, payload in payloads.items():
        (source / name).write_bytes(payload)

    installed = install_artifact(
        index,
        "chemistry.demo-exact-v1",
        source=source,
        root=root,
    )
    assert installed == root / entry["install_path"]
    assert verify_artifact(index, "chemistry.demo-exact-v1", root=root) == installed
    with pytest.raises(ArtifactError, match="already exists"):
        install_artifact(
            index,
            "chemistry.demo-exact-v1",
            source=source,
            root=root,
        )
    assert not any(
        child.name.startswith(".waferqeq-artifact-stage-")
        for child in installed.parent.iterdir()
    )


def test_install_rejects_partial_target_without_modifying_it(
    tmp_path: Path,
) -> None:
    payloads = _base_payloads()
    entry = _file_set_entry(payloads)
    index = parse_index(_index_record(entry))
    source = tmp_path / "source"
    root = tmp_path / "repository"
    _write_file_set(source, payloads)
    root.mkdir()
    target = root / entry["install_path"]
    target.mkdir(parents=True)
    sentinel = target / "sentinel"
    sentinel.write_bytes(b"keep")
    with pytest.raises(ArtifactError, match="already exists"):
        install_artifact(
            index,
            "chemistry.demo-exact-v1",
            source=source,
            root=root,
        )
    assert sentinel.read_bytes() == b"keep"


def test_failed_local_install_leaves_no_target_or_staging(tmp_path: Path) -> None:
    payloads = _base_payloads()
    entry = _file_set_entry(payloads)
    index = parse_index(_index_record(entry))
    source = tmp_path / "source"
    root = tmp_path / "repository"
    _write_file_set(source, payloads)
    root.mkdir()
    (source / "payload.bin").write_bytes(b"tampered")
    with pytest.raises(ArtifactError, match="size differs|SHA-256 differs"):
        install_artifact(
            index,
            "chemistry.demo-exact-v1",
            source=source,
            root=root,
        )
    target = root / entry["install_path"]
    assert not target.exists()
    if target.parent.exists():
        assert not any(
            child.name.startswith(".waferqeq-artifact-stage-")
            for child in target.parent.iterdir()
        )


def test_fetch_without_index_bound_https_source_fails_closed(
    tmp_path: Path,
) -> None:
    payloads = _base_payloads()
    entry = _file_set_entry(payloads)
    index = parse_index(_index_record(entry))
    with pytest.raises(ArtifactError, match="no index-bound HTTPS source"):
        fetch_artifact(
            index,
            "chemistry.demo-exact-v1",
            root=tmp_path,
        )
    assert not (tmp_path / entry["install_path"]).exists()


@pytest.mark.parametrize("review_status", ["pending", "denied"])
def test_fetch_with_url_but_without_approved_review_fails_before_network(
    tmp_path: Path,
    review_status: str,
) -> None:
    payloads = _base_payloads()
    entry = _file_set_entry(payloads)
    entry["availability"]["review_status"] = review_status
    for member in entry["content"]["members"]:
        member["sources"] = [{"url": f"https://example.invalid/{member['path']}"}]
    index = parse_index(_index_record(entry))
    with pytest.raises(ArtifactError, match="retrieval review is not approved"):
        fetch_artifact(index, "chemistry.demo-exact-v1", root=tmp_path)
    assert not (tmp_path / entry["install_path"]).exists()


@pytest.mark.parametrize(
    "artifact_id",
    [
        "chemistry.lammps-reaxff-cho105-exact-v1",
        "evidence.gate-e.geometry-batching-campaign-v4",
    ],
)
def test_normative_restricted_entries_fail_fetch_closed(
    tmp_path: Path,
    artifact_id: str,
) -> None:
    if not NORMATIVE_INDEX.exists():
        return
    index = load_index(NORMATIVE_INDEX)
    with pytest.raises(ArtifactError, match="no index-bound HTTPS source"):
        fetch_artifact(index, artifact_id, root=tmp_path)


def test_check_index_cli_uses_the_same_strict_parser(
    tmp_path: Path,
    capsys: pytest.CaptureFixture[str],
) -> None:
    from waferqeq_artifacts import main

    path = tmp_path / "index.json"
    _write_index(path, _index_record(_file_set_entry(_base_payloads())))
    assert main(["check-index", "--index", str(path)]) == 0
    assert capsys.readouterr().out.splitlines() == [
        "index_id=waferqeq-test-artifacts-v1",
        "release_state=draft",
        "artifact_count=1",
    ]


def test_exact_opaque_archive_verifies_and_installs(tmp_path: Path) -> None:
    payloads = _base_payloads()
    file_entry = _file_set_entry(payloads)
    archive_entry = _archive_entry(tmp_path / "archive-source")
    index = parse_index(_index_record(file_entry, archive_entry))
    source = tmp_path / "archive-source" / "source.tar.gz"
    root = tmp_path / "repository"
    root.mkdir()
    installed = install_artifact(
        index,
        "evidence.demo-campaign",
        source=source,
        root=root,
    )
    assert installed == root / archive_entry["install_path"]
    assert verify_artifact(index, "evidence.demo-campaign", root=root) == installed


def test_archive_swap_after_outer_hash_is_detected(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    file_entry = _file_set_entry(_base_payloads())
    archive_entry = _archive_entry(tmp_path / "archive-source")
    index = parse_index(_index_record(file_entry, archive_entry))
    source = tmp_path / "archive-source" / "source.tar.gz"
    root = tmp_path / "repository"
    root.mkdir()
    target = root / archive_entry["install_path"]
    target.parent.mkdir(parents=True)
    original_bytes = source.read_bytes()
    target.write_bytes(original_bytes)
    tampered = bytearray(original_bytes)
    tampered[4] ^= 1  # gzip MTIME is outside the decompressed tar payload.
    replacement = tmp_path / "replacement.tar.gz"
    replacement.write_bytes(tampered)
    original_tar_open = artifact_module.tarfile.open
    state = {"swapped": False}

    def swap_before_tar_parse(*args: object, **kwargs: object) -> tarfile.TarFile:
        if not state["swapped"]:
            try:
                os.replace(replacement, target)
            except PermissionError:
                # Windows may deny rename over an open file; an in-place change
                # exercises the post-parse hash on the same held descriptor.
                target.write_bytes(tampered)
            state["swapped"] = True
        return original_tar_open(*args, **kwargs)

    monkeypatch.setattr(artifact_module.tarfile, "open", swap_before_tar_parse)
    with pytest.raises(ArtifactError, match="outer bytes changed|path changed"):
        verify_artifact(index, "evidence.demo-campaign", root=root)
    assert state["swapped"]


@pytest.mark.parametrize(
    ("mutation", "pattern"),
    [
        ("link-member", "forbidden member type"),
        ("duplicate-member", "duplicate member paths"),
        ("traversal-member", "escapes its logical root"),
        ("manifest-omits-member", "manifest coverage differs"),
    ],
)
def test_archive_rejects_links_duplicates_and_manifest_coverage(
    tmp_path: Path,
    mutation: str,
    pattern: str,
) -> None:
    payloads = _base_payloads()
    file_entry = _file_set_entry(payloads)
    archive_entry = _archive_entry(tmp_path / mutation, mutation=mutation)
    index = parse_index(_index_record(file_entry, archive_entry))
    root = tmp_path / f"repository-{mutation}"
    root.mkdir()
    target = root / archive_entry["install_path"]
    target.parent.mkdir(parents=True)
    target.write_bytes((tmp_path / mutation / "source.tar.gz").read_bytes())
    with pytest.raises(ArtifactError, match=pattern):
        verify_artifact(index, "evidence.demo-campaign", root=root)


def test_archive_outer_hash_and_size_are_checked_before_tar(tmp_path: Path) -> None:
    file_entry = _file_set_entry(_base_payloads())
    archive_entry = _archive_entry(tmp_path / "archive")
    index = parse_index(_index_record(file_entry, archive_entry))
    root = tmp_path / "repository"
    root.mkdir()
    target = root / archive_entry["install_path"]
    target.parent.mkdir(parents=True)
    target.write_bytes(b"not a tar")
    with pytest.raises(ArtifactError, match="size differs"):
        verify_artifact(index, "evidence.demo-campaign", root=root)
