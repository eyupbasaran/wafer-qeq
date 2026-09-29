from __future__ import annotations

import hashlib
import json
import os
import re
import tarfile
from pathlib import Path, PurePosixPath
from typing import Any

import pytest


ROOT = Path(__file__).resolve().parents[1]
INVENTORY_PATH = ROOT / "THIRD_PARTY.json"
SHA256_RE = re.compile(r"^[0-9a-f]{64}$")

ROOT_KEYS = {
    "schema",
    "schema_version",
    "audit_date_utc",
    "release_state",
    "project_license",
    "third_party_components",
    "source_reviews",
    "restricted_artifacts",
    "release_blockers",
}
PROJECT_LICENSE_KEYS = {
    "status",
    "path",
    "cleared_for_external_distribution",
}
COMPONENT_KEYS = {
    "id",
    "kind",
    "review_status",
    "release_blocking",
    "upstream",
    "files",
    "repository_policy",
}
UPSTREAM_KEYS = {
    "project",
    "repository",
    "release",
    "release_tag",
    "source_paths",
    "license_expression",
}
REVIEW_KEYS = {
    "id",
    "kind",
    "review_status",
    "release_blocking",
    "local_files",
    "evidence",
    "required_resolution",
}
ARTIFACT_KEYS = {
    "id",
    "kind",
    "availability",
    "review_status",
    "release_blocking",
    "files",
    "evidence",
    "required_resolution",
}
FILE_KEYS = {
    "path",
    "role",
    "presence_policy",
    "bytes",
    "sha256",
}
BLOCKER_KEYS = {"id", "status", "summary"}

REVIEW_EVIDENCE_KEYS = {
    "cerebras-sdk-2.10-four-neighbor-stencil-fragment": {
        "local_claim",
        "upstream_repository",
        "immutable_release_tag",
        "immutable_commit",
        "mutable_release_branch",
        "observed_branch_commit",
        "relevant_blobs_identical_across_tag_and_observed_branch",
        "upstream_sources",
        "upstream_license",
        "upstream_notice_present",
        "upstream_fragments",
        "local_canonical_fragments",
        "comparison_conclusion",
        "propagated_fragments",
    },
    "lammps-gpl-separated-exporter-boundary": {
        "pinned_lammps_commit",
        "pinned_lammps_tree",
        "interchange_format",
        "local_module_claim",
        "exporter_source_present",
        "source_presence_scope",
        "local_repository_path",
        "repository_state",
        "repository_branch",
        "repository_remote",
        "repository_commit",
        "exporter_license_expression",
        "license_text_review_status",
        "external_repository",
        "external_commit",
        "external_file_inventory",
        "prepared_source_boundary",
    },
    "lammps-reaxff-qeq-reconstruction-authorship": {
        "local_module_claim",
        "exact_lammps_conventions_implemented",
        "authoring_history_present",
        "generate_copies_force_field_and_parameter_file",
        "generated_dataset_status",
    },
}
ARTIFACT_EVIDENCE_KEYS = {
    "lammps-reaxff-cho105-exact-v1": {
        "manifest_generated_dataset_redistribution_status",
        "manifest_source_exporter_spdx",
        "pinned_lammps_commit",
        "force_field_sha256",
    },
    "gate-e-campaign-v4": {
        "archive_members",
        "elf_members",
        "npz_members",
        "csl_source_members",
        "python_source_members",
        "license_notice_eula_members",
        "chemistry_named_members",
        "sdk_release",
        "sdk_image",
        "sdk_image_bytes",
        "sdk_image_sha256",
        "eula_inventory_name",
        "eula_inventory_bytes",
        "eula_in_archive",
        "eula_sha256",
    },
    "wafer-qeq-m4-v2-local-dist-bundle": {
        "archive_members",
        "contains_complete_cho105_closure",
        "contains_apache_allreduce_license_and_notice",
        "contains_root_project_license",
        "embedded_cho105_status",
    },
}


def _object_without_duplicates(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
    result: dict[str, Any] = {}
    for key, value in pairs:
        if key in result:
            raise ValueError(f"duplicate JSON key: {key}")
        result[key] = value
    return result


def _strict_loads(text: str) -> Any:
    return json.loads(text, object_pairs_hook=_object_without_duplicates)


def _strict_load(path: Path) -> dict[str, Any]:
    value = _strict_loads(path.read_text(encoding="utf-8"))
    if not isinstance(value, dict):
        raise ValueError("inventory root must be an object")
    return value


def _assert_exact_keys(value: dict[str, Any], expected: set[str], context: str) -> None:
    actual = set(value)
    assert actual == expected, (
        f"{context} keys differ: missing={sorted(expected - actual)}, "
        f"unknown={sorted(actual - expected)}"
    )


def _validate_file_record(record: dict[str, Any], context: str) -> None:
    _assert_exact_keys(record, FILE_KEYS, context)
    path = record["path"]
    assert isinstance(path, str) and path
    assert "\\" not in path
    pure = PurePosixPath(path)
    assert not pure.is_absolute()
    assert ".." not in pure.parts
    assert str(pure) == path
    assert record["presence_policy"] in {"required-source", "optional-external"}
    assert isinstance(record["role"], str) and record["role"]
    assert isinstance(record["bytes"], int) and record["bytes"] >= 0
    assert isinstance(record["sha256"], str)
    assert SHA256_RE.fullmatch(record["sha256"])


def _validate_schema(inventory: dict[str, Any]) -> None:
    _assert_exact_keys(inventory, ROOT_KEYS, "root")
    _assert_exact_keys(
        inventory["project_license"], PROJECT_LICENSE_KEYS, "project_license"
    )

    components = inventory["third_party_components"]
    assert isinstance(components, list) and components
    for index, component in enumerate(components):
        _assert_exact_keys(component, COMPONENT_KEYS, f"component[{index}]")
        _assert_exact_keys(
            component["upstream"], UPSTREAM_KEYS, f"component[{index}].upstream"
        )
        assert isinstance(component["files"], list) and component["files"]
        for file_index, record in enumerate(component["files"]):
            _validate_file_record(record, f"component[{index}].files[{file_index}]")
        assert isinstance(component["repository_policy"], list)
        assert component["repository_policy"]

    reviews = inventory["source_reviews"]
    assert isinstance(reviews, list)
    assert {review["id"] for review in reviews} == set(REVIEW_EVIDENCE_KEYS)
    for index, review in enumerate(reviews):
        _assert_exact_keys(review, REVIEW_KEYS, f"review[{index}]")
        _assert_exact_keys(
            review["evidence"],
            REVIEW_EVIDENCE_KEYS[review["id"]],
            f"review[{index}].evidence",
        )
        assert isinstance(review["local_files"], list) and review["local_files"]
        for file_index, record in enumerate(review["local_files"]):
            _validate_file_record(record, f"review[{index}].local_files[{file_index}]")
        assert isinstance(review["required_resolution"], list)
        assert review["required_resolution"]

    artifacts = inventory["restricted_artifacts"]
    assert isinstance(artifacts, list)
    assert {artifact["id"] for artifact in artifacts} == set(ARTIFACT_EVIDENCE_KEYS)
    for index, artifact in enumerate(artifacts):
        _assert_exact_keys(artifact, ARTIFACT_KEYS, f"artifact[{index}]")
        _assert_exact_keys(
            artifact["evidence"],
            ARTIFACT_EVIDENCE_KEYS[artifact["id"]],
            f"artifact[{index}].evidence",
        )
        assert isinstance(artifact["files"], list) and artifact["files"]
        for file_index, record in enumerate(artifact["files"]):
            _validate_file_record(record, f"artifact[{index}].files[{file_index}]")
        assert isinstance(artifact["required_resolution"], list)
        assert artifact["required_resolution"]

    blockers = inventory["release_blockers"]
    assert isinstance(blockers, list) and blockers
    for index, blocker in enumerate(blockers):
        _assert_exact_keys(blocker, BLOCKER_KEYS, f"blocker[{index}]")


def _sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for block in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def _all_file_records(inventory: dict[str, Any]) -> list[dict[str, Any]]:
    records: list[dict[str, Any]] = []
    for component in inventory["third_party_components"]:
        records.extend(component["files"])
    for review in inventory["source_reviews"]:
        records.extend(review["local_files"])
    for artifact in inventory["restricted_artifacts"]:
        records.extend(artifact["files"])
    return records


def _by_id(values: list[dict[str, Any]], identifier: str) -> dict[str, Any]:
    matches = [value for value in values if value["id"] == identifier]
    assert len(matches) == 1
    return matches[0]


def test_inventory_is_strict_json_with_closed_schema() -> None:
    inventory = _strict_load(INVENTORY_PATH)
    _validate_schema(inventory)

    with pytest.raises(ValueError, match="duplicate JSON key"):
        _strict_loads('{"schema": 1, "schema": 2}')

    with_unknown = dict(inventory)
    with_unknown["unexpected"] = True
    with pytest.raises(AssertionError, match="unknown"):
        _validate_schema(with_unknown)


def test_all_inventory_paths_are_unique_and_byte_bound() -> None:
    inventory = _strict_load(INVENTORY_PATH)
    records = _all_file_records(inventory)
    paths = [record["path"] for record in records]
    assert len(paths) == len(set(paths))

    for record in records:
        path = ROOT / PurePosixPath(record["path"])
        present = os.path.lexists(path)
        if not present:
            assert record["presence_policy"] == "optional-external", record["path"]
            continue
        assert not path.is_symlink(), record["path"]
        assert path.is_file(), record["path"]
        assert path.stat().st_size == record["bytes"], record["path"]
        assert _sha256(path) == record["sha256"], record["path"]


def test_project_license_is_selected_while_other_gates_fail_closed() -> None:
    inventory = _strict_load(INVENTORY_PATH)
    assert inventory["schema_version"] == 2
    assert inventory["release_state"] == "blocked"
    assert inventory["project_license"] == {
        "status": "selected-owner-approved",
        "path": "LICENSE",
        "cleared_for_external_distribution": True,
    }
    license_path = ROOT / inventory["project_license"]["path"]
    assert license_path.is_file()
    assert license_path.stat().st_size == 11_358
    assert _sha256(license_path) == (
        "cfc7749b96f63bd31c3c42b5c471bf756814053e847c10f3eb003417bc523d30"
    )
    license_text = license_path.read_text(encoding="utf-8")
    assert license_text.startswith(
        "\n                                 Apache License\n"
    )
    assert "Version 2.0, January 2004" in license_text
    assert "END OF TERMS AND CONDITIONS" in license_text

    reviews = inventory["source_reviews"]
    sdk = _by_id(reviews, "cerebras-sdk-2.10-four-neighbor-stencil-fragment")
    assert sdk["review_status"] == "provenance-documented-not-legal-clearance"
    assert sdk["release_blocking"] is False
    unresolved = [review for review in reviews if review is not sdk]
    assert all(review["review_status"] == "unresolved" for review in unresolved)
    assert all(review["release_blocking"] is True for review in unresolved)
    for review in reviews:
        serialized = json.dumps(review, sort_keys=True).lower()
        assert '"cleared": true' not in serialized
        assert '"approved": true' not in serialized

    artifacts = inventory["restricted_artifacts"]
    assert {artifact["review_status"] for artifact in artifacts} == {
        "restricted-local-only-pending-review",
        "restricted-sdk-eula-review-required",
        "excluded-do-not-release",
    }
    assert all(artifact["release_blocking"] is True for artifact in artifacts)

    expected_blockers = {
        "lammps-exporter-boundary-unresolved",
        "lammps-reconstruction-authorship-unresolved",
        "cho105-redistribution-restricted",
        "gate-e-sdk-eula-review-unresolved",
        "mixed-dist-bundle-excluded",
    }
    blockers = inventory["release_blockers"]
    assert {blocker["id"] for blocker in blockers} == expected_blockers
    assert all(blocker["status"] == "open" for blocker in blockers)


def test_vendored_cerebras_allreduce_provenance_and_notices_are_bound() -> None:
    inventory = _strict_load(INVENTORY_PATH)
    component = _by_id(
        inventory["third_party_components"],
        "cerebras-sdk-examples-allreduce-v2.10.0",
    )
    assert component["kind"] == "vendored-source"
    assert component["review_status"] == ("provenance-documented-not-legal-clearance")
    assert component["release_blocking"] is False
    assert component["upstream"] == {
        "project": "Cerebras sdk-examples",
        "repository": "https://github.com/Cerebras/sdk-examples",
        "release": "2.10.0",
        "release_tag": "rel-sdk-2.10.0",
        "source_paths": [
            "benchmarks/benchmark-libs/allreduce/layout.csl",
            "benchmarks/benchmark-libs/allreduce/pe.csl",
        ],
        "license_expression": "Apache-2.0",
    }

    roles = {record["role"] for record in component["files"]}
    assert roles == {"vendored-source", "upstream-license", "upstream-notice"}
    vendor = ROOT / "experiments/006_cho105_sparse_wse/third_party/cerebras_allreduce"
    for source_name in ("layout.csl", "pe.csl"):
        text = (vendor / source_name).read_text(encoding="utf-8")
        assert "Copyright 2025 Cerebras Systems." in text
        assert "Licensed under the Apache License, Version 2.0" in text

    notice = (vendor / "NOTICE").read_text(encoding="utf-8")
    assert "sdk-examples-v2.10.0/benchmarks/benchmark-libs/allreduce" in notice
    assert "c8cfc8e1ac6dbdffd35fb59d8b615f007ba7988a8e8958bb9dbe44957a0af6d3" in notice
    assert "6263e528ce2ad37e39b116d6ea348f9852cf45d19401b59602a631431c61c8fb" in notice
    assert "Apache License" in (vendor / "LICENSE").read_text(encoding="utf-8")


def _line_fragment(path: Path, line_range: str) -> bytes:
    match = re.fullmatch(r"(\d+)-(\d+)", line_range)
    assert match is not None
    first, last = (int(value) for value in match.groups())
    lines = path.read_bytes().splitlines(keepends=True)
    assert 1 <= first <= last <= len(lines)
    return b"".join(lines[first - 1 : last])


def test_sdk_stencil_fragment_provenance_is_immutable_and_complete() -> None:
    inventory = _strict_load(INVENTORY_PATH)
    review = _by_id(
        inventory["source_reviews"],
        "cerebras-sdk-2.10-four-neighbor-stencil-fragment",
    )
    evidence = review["evidence"]
    assert review["review_status"] == "provenance-documented-not-legal-clearance"
    assert review["release_blocking"] is False
    assert evidence["immutable_release_tag"] == "v2.10.0"
    assert evidence["immutable_commit"] == ("4866cf330333446cb5e529e10f36be4600d1df29")
    assert evidence["mutable_release_branch"] == "rel-sdk-2.10.0"
    assert evidence["observed_branch_commit"] == (
        "06ffd5961e8d35b6324e0ebf6595fe4a5a87c2e1"
    )
    assert evidence["relevant_blobs_identical_across_tag_and_observed_branch"] is True
    assert evidence["upstream_sources"] == [
        {
            "path": "benchmarks/benchmark-libs/stencil_3d_7pts/layout.csl",
            "bytes": 3895,
            "sha256": (
                "3c08ef35172565394a22681a47a1377271711548186500e7d679f68c4732004c"
            ),
            "git_blob": "00ceae0c85ca996ddb338b4c7a9f516bb79b2deb",
        },
        {
            "path": "benchmarks/benchmark-libs/stencil_3d_7pts/wse3/pe.csl",
            "bytes": 31827,
            "sha256": (
                "70254202cc17742aa1e2a798dc09a5b31022de6367d2e7d880e59da1a5ea0879"
            ),
            "git_blob": "d7e514f5bf1de50873f227eaf4d3a79c62e97e48",
        },
    ]
    assert evidence["upstream_license"] == {
        "path": "LICENSE",
        "bytes": 11558,
        "sha256": ("1eb85fc97224598dad1852b5d6483bbcf0aa8608790dcc657a5a2a761ae9c8c6"),
        "git_blob": "261eeb9e9f8b2b4b0d119366dda99c6fd7d35c64",
        "license_expression": "Apache-2.0",
    }
    assert evidence["upstream_notice_present"] is False
    assert evidence["upstream_fragments"] == [
        {
            "source_path": "benchmarks/benchmark-libs/stencil_3d_7pts/layout.csl",
            "line_range": "53-128",
            "bytes": 2041,
            "sha256": (
                "bcfffffeddf6644d2e4c378eb0c1a9a086207f1953fbe65c01c664466aee9461"
            ),
            "role": "layout-color-and-route-fragment",
        },
        {
            "source_path": ("benchmarks/benchmark-libs/stencil_3d_7pts/wse3/pe.csl"),
            "line_range": "644-776",
            "bytes": 4711,
            "sha256": (
                "136911f1688f195432f666b5e7c3e18e24ce5d7080067d2890b42af0f48a1f2b"
            ),
            "role": "route-and-queue-fragment",
        },
        {
            "source_path": ("benchmarks/benchmark-libs/stencil_3d_7pts/wse3/pe.csl"),
            "line_range": "656-776",
            "bytes": 4385,
            "sha256": (
                "e14123c008c438c097757e80d4d118f61cf4ff73262c5604e5c3dde92adea3de"
            ),
            "role": "first-route-comptime-fragment",
        },
    ]
    assert evidence["local_canonical_fragments"] == [
        {
            "path": "experiments/006_cho105_sparse_wse/pe_m3_allgather.csl",
            "line_range": "445-527",
            "bytes": 2699,
            "sha256": (
                "c9a3e45e168e112e543dbb312b07bc99cf526b00ffe66aae588cce6dd0792f17"
            ),
            "role": "explicit-copy-claim-and-adapted-route-block",
        },
        {
            "path": "experiments/006_cho105_sparse_wse/pe_m3_allgather.csl",
            "line_range": "448-527",
            "bytes": 2481,
            "sha256": (
                "296f4dff7804e6512c4a5cb23d18c9be554bbcdd90276bf3d156b236e3d85b50"
            ),
            "role": "adapted-route-body",
        },
    ]
    assert evidence["comparison_conclusion"] == (
        "Adapted, not verbatim: the canonical Experiment006 route body has "
        "the same ordered 24 route/queue calls after formatting normalization."
    )

    inventoried = {record["path"] for record in review["local_files"]}
    propagated: set[str] = set()
    for group in evidence["propagated_fragments"]:
        assert set(group) == {
            "role",
            "fragment_bytes",
            "fragment_sha256",
            "files",
        }
        assert SHA256_RE.fullmatch(group["fragment_sha256"])
        for fragment in group["files"]:
            assert set(fragment) == {"path", "line_range"}
            assert fragment["path"] not in propagated
            propagated.add(fragment["path"])
            payload = _line_fragment(ROOT / fragment["path"], fragment["line_range"])
            assert len(payload) == group["fragment_bytes"]
            assert hashlib.sha256(payload).hexdigest() == group["fragment_sha256"]
    assert propagated == inventoried
    assert len(propagated) == 17
    assert {
        "experiments/006_cho105_sparse_wse/pe_m3_snake.csl",
        "experiments/006_cho105_sparse_wse/pe_m4_sparse_multicast_v2.csl",
        "experiments/016_generic_csl_backend/layout.csl",
        "experiments/016_generic_csl_backend/pe.csl",
    } <= propagated

    allgather = (
        ROOT / "experiments/006_cho105_sparse_wse/pe_m3_allgather.csl"
    ).read_text(encoding="utf-8")
    multicast = (
        ROOT / "experiments/006_cho105_sparse_wse/pe_m4_sparse_multicast.csl"
    ).read_text(encoding="utf-8")
    assert "copied from the SDK 2.10 four-neighbor" in allgather
    assert "copied from the accepted M3 program" in multicast


def test_lammps_boundaries_remain_explicitly_unresolved() -> None:
    inventory = _strict_load(INVENTORY_PATH)
    reviews = inventory["source_reviews"]
    exporter = _by_id(reviews, "lammps-gpl-separated-exporter-boundary")
    reconstruction = _by_id(reviews, "lammps-reaxff-qeq-reconstruction-authorship")

    assert exporter["review_status"] == "unresolved"
    assert exporter["release_blocking"] is True
    evidence = exporter["evidence"]
    assert evidence["exporter_source_present"] is True
    assert evidence["source_presence_scope"] == "external-sibling-working-tree"
    assert evidence["local_repository_path"] == "../waferqeq-lammps-export"
    assert evidence["repository_state"] == "initialized-no-commits"
    assert evidence["repository_branch"] == "main"
    assert evidence["repository_remote"] is None
    assert evidence["repository_commit"] is None
    assert evidence["external_repository"] is None
    assert evidence["external_commit"] is None
    assert evidence["pinned_lammps_commit"] == (
        "c4fe7a5bcf91f6b1ee634b1f79c55d671fa0badf"
    )
    assert evidence["pinned_lammps_tree"] == (
        "08c4aaeb98d6c8d2f8334d4eaeb5be12a0c14fc5"
    )
    assert evidence["exporter_license_expression"] == "GPL-2.0-only"
    assert evidence["license_text_review_status"] == (
        "unresolved-local-license-bytes-differ-from-pinned-lammps-license"
    )
    prepared = evidence["prepared_source_boundary"]
    assert prepared["status"] == "development-only-uncommitted"
    assert prepared["candidate_count"] == 23
    assert len(prepared["candidate_paths"]) == prepared["candidate_count"]
    assert prepared["candidate_paths"] == sorted(prepared["candidate_paths"])
    assert prepared["candidate_manifest_sha256"] == (
        "3de0e3849f22745000d538a376b2cecee98b81f406c22c9d13dee2f5290b53a7"
    )
    assert prepared["forbidden_candidate_count"] == 0
    assert prepared["fixture"] == {
        "path": "tests/fixtures/two_atom.wqeq",
        "bytes": 820,
        "sha256": "c50aecdd551808f30f2f0e87fc1c5181a23f87e29335d91fe6d5f050cdd14f3f",
    }
    assert prepared["gitignore"]["sha256"] == (
        "66baebc28a297fe02db88c609b1ec352ec15e33ceea76a2032b0bcc9ceb69ce3"
    )
    assert prepared["release_checklist"]["sha256"] == (
        "2da41f5f01aae6d9e33c435be7b9eb0252bcf5c69113aaebef6c0bb3e76962d5"
    )
    expected_external = [
        (
            "src/REAXFF/fix_qeq_reaxff_export.cpp",
            9922,
            "c651e5e6fee3725a83ea79109aa5603f097bfa47beb10c0cb5bd29c33a404568",
        ),
        (
            "src/REAXFF/fix_qeq_reaxff_export.h",
            1058,
            "7a50eaee195f578d83c4bbb0c57b5ade4b7f6c5ef507ca1f2498a82fe73e43a8",
        ),
        (
            "tools/install-overlay.sh",
            998,
            "89355f8b5e26fb1a74b814985886d7d52306900db8ea2763d9753634beb3363b",
        ),
        (
            "LICENSE",
            18093,
            "640d90f6ee401241ff62834d0d1b33f83049e99b8bfdfa04ed1b0a1635dde3e7",
        ),
        (
            "NOTICE",
            709,
            "bdb999abe30b53a291d79841eddfcb17f4e6d6ef6a4b610747d71ba751ee35a8",
        ),
        (
            "FORMAT.md",
            3554,
            "599a99fcb91190515960a51a049e22877ea538b10339b640937792c4a8d74f58",
        ),
        (
            "README.md",
            4265,
            "a4afbba85992009a25bb9041e38f5ca660fa6f35c451e07daa327c4616be5226",
        ),
    ]
    assert [
        (item["path"], item["bytes"], item["sha256"])
        for item in evidence["external_file_inventory"]
    ] == expected_external
    sibling = (ROOT / evidence["local_repository_path"]).resolve()
    if sibling.exists():
        manifest_payload = bytearray()
        for relative in prepared["candidate_paths"]:
            installed = sibling / PurePosixPath(relative)
            assert not installed.is_symlink()
            assert installed.is_file()
            manifest_payload.extend(relative.encode("utf-8"))
            manifest_payload.extend(b"\t")
            manifest_payload.extend(_sha256(installed).encode("ascii"))
            manifest_payload.extend(b"\n")
        assert (
            hashlib.sha256(manifest_payload).hexdigest()
            == (prepared["candidate_manifest_sha256"])
        )
        for path, size, digest in expected_external:
            installed = sibling / PurePosixPath(path)
            assert not installed.is_symlink()
            assert installed.is_file()
            assert installed.stat().st_size == size
            assert _sha256(installed) == digest
        for item in (
            prepared["fixture"],
            prepared["gitignore"],
            prepared["release_checklist"],
        ):
            installed = sibling / PurePosixPath(item["path"])
            assert not installed.is_symlink()
            assert installed.is_file()
            assert installed.stat().st_size == item["bytes"]
            assert _sha256(installed) == item["sha256"]

    exporter_text = (ROOT / "src/waferqeq/lammps_export.py").read_text(encoding="utf-8")
    assert "The source exporter is GPL-separated." in exporter_text
    assert "does not import or embed exporter implementation" in exporter_text

    assert reconstruction["review_status"] == "unresolved"
    assert reconstruction["release_blocking"] is True
    assert reconstruction["evidence"]["authoring_history_present"] is False
    assert reconstruction["evidence"]["exact_lammps_conventions_implemented"] is True
    assert (
        reconstruction["evidence"]["generate_copies_force_field_and_parameter_file"]
        is True
    )
    reconstruction_text = (ROOT / "src/waferqeq/reaxff_qeq.py").read_text(
        encoding="utf-8"
    )
    generator_text = (ROOT / "experiments/005_reaxff_trajectory/generate.py").read_text(
        encoding="utf-8"
    )
    assert "Independent reconstruction" in reconstruction_text
    assert "shutil.copyfile(source_force_field" in generator_text
    assert "shutil.copyfile(source_parameters" in generator_text


def test_cho105_manifest_preserves_restricted_status_when_installed() -> None:
    inventory = _strict_load(INVENTORY_PATH)
    artifact = _by_id(
        inventory["restricted_artifacts"], "lammps-reaxff-cho105-exact-v1"
    )
    assert artifact["review_status"] == "restricted-local-only-pending-review"
    manifest_path = ROOT / artifact["files"][0]["path"]
    if not manifest_path.exists():
        pytest.skip("external CHO105 closure is not installed")

    manifest = _strict_load(manifest_path)
    assert manifest["license"] == {
        "generated_dataset_redistribution_status": "local-only-pending-review",
        "source_exporter_spdx": "GPL-2.0-only",
    }
    assert manifest["source"]["engine"]["commit"] == (
        "c4fe7a5bcf91f6b1ee634b1f79c55d671fa0badf"
    )
    assert manifest["payload_sha256"] == artifact["files"][1]["sha256"]
    assert (
        manifest["source_evidence"]["payload_sha256"]
        == (artifact["files"][2]["sha256"])
    )


def test_gate_e_archive_metadata_matches_restricted_inventory_when_installed() -> None:
    inventory = _strict_load(INVENTORY_PATH)
    artifact = _by_id(inventory["restricted_artifacts"], "gate-e-campaign-v4")
    evidence = artifact["evidence"]
    assert artifact["review_status"] == "restricted-sdk-eula-review-required"
    assert evidence["eula_in_archive"] is False
    assert evidence["eula_sha256"] is None
    assert evidence["license_notice_eula_members"] == 0

    archive_path = ROOT / artifact["files"][0]["path"]
    sidecar_path = ROOT / artifact["files"][1]["path"]
    assert sidecar_path.read_text(encoding="utf-8") == (
        "d0f4f741c5fe6071ff7b55e1bd2544248d423a0fcc95976aa755a9e4839e297f  "
        "m3-geometry-batching-campaign-v4-final-a13b264c1878.tar.gz\n"
    )
    if not archive_path.exists():
        pytest.skip("external Gate E archive is not installed")

    with tarfile.open(archive_path, "r:gz") as archive:
        members = archive.getmembers()
    names = [member.name for member in members]
    assert len(members) == evidence["archive_members"]
    assert sum(name.endswith(".elf") for name in names) == evidence["elf_members"]
    assert sum(name.endswith(".npz") for name in names) == evidence["npz_members"]
    assert (
        sum(name.endswith(".csl") for name in names) == evidence["csl_source_members"]
    )
    assert (
        sum(name.endswith(".py") for name in names) == evidence["python_source_members"]
    )

    license_names = 0
    for name in names:
        leaf = PurePosixPath(name).name.lower()
        if leaf in {"license", "notice", "copying"} or "eula" in leaf:
            license_names += 1
    assert license_names == evidence["license_notice_eula_members"]

    chemistry_tokens = (
        "lammps",
        "reax",
        "ffield",
        "chemistry",
        "cho105",
        "arrays.npz",
        "source-evidence",
    )
    chemistry_names = sum(
        any(token in name.lower() for token in chemistry_tokens) for name in names
    )
    assert chemistry_names == evidence["chemistry_named_members"]


def test_existing_dist_bundle_is_explicitly_excluded_when_installed() -> None:
    inventory = _strict_load(INVENTORY_PATH)
    artifact = _by_id(
        inventory["restricted_artifacts"], "wafer-qeq-m4-v2-local-dist-bundle"
    )
    assert artifact["review_status"] == "excluded-do-not-release"
    archive_path = ROOT / artifact["files"][0]["path"]
    if not archive_path.exists():
        pytest.skip("excluded local dist bundle is not installed")

    with tarfile.open(archive_path, "r:gz") as archive:
        members = archive.getmembers()
        names = {member.name for member in members}
        manifest_member = archive.extractfile(
            "data/generated/lammps-reaxff-cho105-exact-v1/manifest.json"
        )
        assert manifest_member is not None
        embedded_manifest = _strict_loads(manifest_member.read().decode("utf-8"))

    assert len(members) == artifact["evidence"]["archive_members"]
    assert {
        "data/generated/lammps-reaxff-cho105-exact-v1/manifest.json",
        "data/generated/lammps-reaxff-cho105-exact-v1/arrays.npz",
        "data/generated/lammps-reaxff-cho105-exact-v1/source-evidence.npz",
    }.issubset(names)
    assert (
        "experiments/006_cho105_sparse_wse/third_party/cerebras_allreduce/LICENSE"
    ) in names
    assert (
        "experiments/006_cho105_sparse_wse/third_party/cerebras_allreduce/NOTICE"
    ) in names
    assert not any(
        PurePosixPath(name).name.lower()
        in {"license", "license.txt", "license.md", "copying", "notice"}
        and "/" not in name
        for name in names
    )
    assert (
        embedded_manifest["license"]["generated_dataset_redistribution_status"]
        == "local-only-pending-review"
    )


def test_restricted_payload_classes_remain_ignored() -> None:
    ignore = (ROOT / ".gitignore").read_text(encoding="utf-8").splitlines()
    assert "data/raw/" in ignore
    assert "data/generated/" in ignore
    assert "/evidence/gate-e/campaign-v4/*.tar.gz" in ignore
    assert "dist/" in ignore
    assert "*.sif" in ignore
    assert "*.pem" in ignore
    assert "*.key" in ignore
