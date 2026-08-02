from __future__ import annotations

from dataclasses import replace
import hashlib
import json
import os
from pathlib import Path
from typing import Any

import pytest

from tools import build_experiment017_g0_source_controls_v1 as g0
from tools import verify_experiment017_source_release_boundary_v1 as verifier
from tests import test_experiment017_g0_source_controls_v1 as g0_test_support


def _entry(
    path: str,
    *,
    classification: str = "source-custody-support",
    closure: str | None = None,
    role: str = "reviewed-source",
    raw: bytes = b"x\n",
) -> g0.InventoryEntry:
    return g0.InventoryEntry(
        byte_count=len(raw),
        classification=classification,
        functional_closure=closure,
        git_mode="100644",
        path=path,
        role=role,
        sha256=hashlib.sha256(raw).hexdigest(),
    )


def _snapshot(path: str, raw: bytes) -> g0.FileSnapshot:
    return g0.FileSnapshot(
        absolute_path=Path(path),
        byte_count=len(raw),
        git_mode="100644",
        path=path,
        raw=raw,
        sha256=hashlib.sha256(raw).hexdigest(),
        stat_signature=(0, 0, 0, 0, 0, 0),
    )


def _canonical_inventory(entries: list[dict[str, Any]]) -> bytes:
    entries.sort(key=lambda item: item["path"].encode("utf-8"))
    return g0.canonical_json_bytes(
        {
            "entries": entries,
            "schema": g0.INVENTORY_SCHEMA,
            "version": g0.SCHEMA_VERSION,
        },
        trailing_lf=True,
    )


def _inventory_item(path: str, raw: bytes = b"x\n") -> dict[str, Any]:
    return {
        "byte_count": len(raw),
        "classification": "source-custody-support",
        "functional_closure": None,
        "git_mode": "100644",
        "path": path,
        "role": "reviewed-source",
        "sha256": hashlib.sha256(raw).hexdigest(),
    }


def _functional_entries() -> tuple[list[g0.InventoryEntry], list[dict[str, Any]]]:
    entries: list[g0.InventoryEntry] = []
    runner_files: list[dict[str, Any]] = []
    runner_paths = [
        *sorted(verifier.PREREGISTRATION_CORRECTION_PATHS),
        *[
            f"runner/source-{ordinal:03d}.py"
            for ordinal in range(
                g0.CLOSURE_COUNTS[g0.RUNNER_CLOSURE_ID]
                - len(verifier.PREREGISTRATION_CORRECTION_PATHS)
            )
        ],
    ]
    for ordinal, path in enumerate(runner_paths):
        item = _entry(
            path,
            classification="functional-source",
            closure=g0.RUNNER_CLOSURE_ID,
            role=f"runner-source-{ordinal:03d}",
        )
        entries.append(item)
        runner_files.append(
            {
                "byte_count": item.byte_count,
                "path": item.path,
                "sha256": item.sha256,
            }
        )
    for role, path in g0.PHASE3_ROLE_PATHS.items():
        entries.append(
            _entry(
                path,
                classification="functional-source",
                closure=g0.PHASE3_CLOSURE_ID,
                role=role,
            )
        )
    for role, path in g0.PORTFOLIO_ROLE_PATHS.items():
        entries.append(
            _entry(
                path,
                classification="sealed-portfolio-evidence",
                closure=g0.PORTFOLIO_CLOSURE_ID,
                role=role,
            )
        )
    for path in verifier.MANDATORY_SUPPORT_PATHS:
        classification = sorted(verifier.MANDATORY_SUPPORT_CLASSIFICATIONS[path])[0]
        raw = (
            b""
            if path in verifier.staging_auditor.MANDATORY_PACKAGE_MARKER_PATHS
            else b"x\n"
        )
        if path == ".gitattributes":
            raw = b"* -text\n"
        entries.append(
            _entry(
                path,
                classification=classification,
                role="mandatory-nonfunctional-support",
                raw=raw,
            )
        )
    return entries, runner_files


def _replace_case_entry(
    case: g0_test_support.SyntheticCase,
    path: str,
    *,
    classification: str,
    closure: str | None,
    role: str,
) -> dict[str, Any]:
    case.entries = [item for item in case.entries if item["path"] != path]
    item = g0_test_support._entry(
        case.repository,
        path,
        classification=classification,
        closure=closure,
        role=role,
    )
    case.entries.append(item)
    return item


def _install_exact_corrections(
    case: g0_test_support.SyntheticCase,
) -> None:
    old_paths = ("runner/source-001.txt", "runner/source-002.txt")
    correction_raw = {
        sorted(verifier.PREREGISTRATION_CORRECTION_PATHS)[0]: (
            b"# Reviewed preregistration documentation correction\n"
        ),
        sorted(verifier.PREREGISTRATION_CORRECTION_PATHS)[1]: (
            b'{"status":"documentation-only-correction"}\n'
        ),
    }
    replacements: dict[str, dict[str, Any]] = {}
    for old_path, (new_path, raw) in zip(
        old_paths,
        sorted(correction_raw.items()),
        strict=True,
    ):
        g0_test_support._write(case.repository / Path(new_path), raw)
        item = _replace_case_entry(
            case,
            new_path,
            classification="functional-source",
            closure=g0.RUNNER_CLOSURE_ID,
            role=f"reviewed-correction-{Path(new_path).stem}",
        )
        case.entries = [entry for entry in case.entries if entry["path"] != old_path]
        replacements[old_path] = {
            "byte_count": item["byte_count"],
            "path": item["path"],
            "sha256": item["sha256"],
        }

    def replace_records(records: list[dict[str, Any]]) -> None:
        for index, record in enumerate(records):
            if record["path"] in replacements:
                records[index] = dict(replacements[record["path"]])
        records.sort(key=lambda item: item["path"].encode("utf-8"))

    closure = case.plan["execution_source_closure"]
    replace_records(closure["files"])
    preflight_path = case.repository / Path(g0.PREFLIGHT_RECEIPT_PATH)
    envelope = json.loads(preflight_path.read_bytes())
    record = envelope["record"]
    source_binding = record["source_binding"]
    replace_records(source_binding["files"])
    source_binding_body = {
        "files": source_binding["files"],
        "schema": source_binding["schema"],
        "version": source_binding["version"],
    }
    source_binding_sha256 = g0.sha256_bytes(
        g0.canonical_json_bytes(source_binding_body)
    )
    source_binding["source_binding_sha256"] = source_binding_sha256
    record_sha256 = g0.sha256_bytes(g0.canonical_json_bytes(record))
    preflight_raw = g0.canonical_json_bytes(
        {
            "record": record,
            "record_sha256": record_sha256,
            "record_sha256_scope": envelope["record_sha256_scope"],
        },
        trailing_lf=True,
    )
    g0_test_support._write(preflight_path, preflight_raw)
    preflight_entry = _replace_case_entry(
        case,
        g0.PREFLIGHT_RECEIPT_PATH,
        classification="functional-source",
        closure=g0.RUNNER_CLOSURE_ID,
        role="masked-execution-outcome-blind-preflight",
    )
    for index, item in enumerate(closure["files"]):
        if item["path"] == g0.PREFLIGHT_RECEIPT_PATH:
            closure["files"][index] = {
                "byte_count": preflight_entry["byte_count"],
                "path": preflight_entry["path"],
                "sha256": preflight_entry["sha256"],
            }
    closure["files"].sort(key=lambda item: item["path"].encode("utf-8"))
    readiness = case.plan["masked_execution_readiness"]
    readiness["receipt_file_sha256"] = g0.sha256_bytes(preflight_raw)
    readiness["record_sha256"] = record_sha256
    readiness["source_binding_sha256"] = source_binding_sha256
    closure["closure_sha256"] = g0.sha256_bytes(
        g0.canonical_json_bytes(
            {
                "files": closure["files"],
                "runtime_environment": closure["runtime_environment"],
            }
        )
    )
    case.entries.sort(key=lambda item: item["path"].encode("utf-8"))
    case.write_inventory()
    case.write_plan()


def _rewrite_portfolio_json(case: g0_test_support.SyntheticCase) -> None:
    for role, path in g0.PORTFOLIO_ROLE_PATHS.items():
        if Path(path).suffix != ".json":
            continue
        raw = g0.canonical_json_bytes(
            {"role": role, "status": "outcome-free"},
            trailing_lf=True,
        )
        g0_test_support._write(case.repository / Path(path), raw)
        _replace_case_entry(
            case,
            path,
            classification="sealed-portfolio-evidence",
            closure=g0.PORTFOLIO_CLOSURE_ID,
            role=role,
        )
    case.entries.sort(key=lambda item: item["path"].encode("utf-8"))
    case.write_inventory()


def _add_release_metadata(
    case: g0_test_support.SyntheticCase,
    *,
    public_ready: bool,
) -> None:
    license_path: str | None = None
    if public_ready:
        license_path = "LICENSE"
        g0_test_support._write(
            case.repository / license_path,
            b"Synthetic reviewed project license\n",
        )
        _replace_case_entry(
            case,
            license_path,
            classification="release-metadata",
            closure=None,
            role="root-project-license",
        )
    record = {
        "audit_date_utc": "2026-07-28",
        "project_license": {
            "cleared_for_external_distribution": public_ready,
            "path": license_path,
            "status": "selected" if public_ready else "unselected",
        },
        "release_blockers": (
            []
            if public_ready
            else [
                {
                    "id": "project-license-unselected",
                    "status": "open",
                    "summary": "Synthetic open blocker.",
                }
            ]
        ),
        "release_state": "approved" if public_ready else "blocked",
        "restricted_artifacts": [],
        "schema": "waferqeq.third-party-release-inventory",
        "schema_version": 2,
        "source_reviews": [],
        "third_party_components": [],
    }
    raw = g0.canonical_json_bytes(record, trailing_lf=True)
    g0_test_support._write(case.repository / verifier.THIRD_PARTY_PATH, raw)
    _replace_case_entry(
        case,
        verifier.THIRD_PARTY_PATH,
        classification="release-metadata",
        closure=None,
        role="third-party-release-inventory",
    )
    case.entries.sort(key=lambda item: item["path"].encode("utf-8"))
    case.write_inventory()


def _tree_bytes(root: Path) -> dict[str, bytes]:
    return {
        path.relative_to(root).as_posix(): path.read_bytes()
        for path in root.rglob("*")
        if path.is_file()
    }


@pytest.fixture
def boundary_case(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> g0_test_support.SyntheticCase:
    disclosure = b'{"sanitized":true}\n'
    monkeypatch.setattr(
        g0_test_support,
        "SYNTHETIC_DISCLOSURE_BYTES",
        disclosure,
    )
    monkeypatch.setattr(g0, "DISCLOSURE_BYTE_COUNT", len(disclosure))
    monkeypatch.setattr(
        g0,
        "DISCLOSURE_FILE_SHA256",
        g0.sha256_bytes(disclosure),
    )
    case = g0_test_support.SyntheticCase.create(tmp_path)
    _rewrite_portfolio_json(case)
    return case


def test_exact_85_functional_86_scientific_and_99_boundary_files() -> None:
    entries, runner_files = _functional_entries()
    verifier._validate_classifications(entries)
    verifier._validate_functional_closure(entries, runner_files)

    functional = [entry for entry in entries if entry.functional_closure is not None]
    scientific = [
        entry
        for entry in entries
        if entry.functional_closure is not None
        or entry.path == verifier.MANDATORY_PROTOCOL_BUILDER_PATH
    ]
    assert len(functional) == g0.FUNCTIONAL_UNION_COUNT == 85
    assert len(scientific) == verifier.MINIMUM_SCIENTIFIC_DEPENDENCY_FILE_COUNT == 86
    assert len(entries) == verifier.MINIMUM_BOUNDARY_FILE_COUNT == 99
    runner_paths = {
        entry.path
        for entry in functional
        if entry.functional_closure == g0.RUNNER_CLOSURE_ID
    }
    assert verifier.PREREGISTRATION_CORRECTION_PATHS <= runner_paths


@pytest.mark.parametrize("path", verifier.MANDATORY_SUPPORT_PATHS)
def test_every_mandatory_support_is_required_outside_functional_union(
    path: str,
) -> None:
    entries, _runner_files = _functional_entries()
    missing = [entry for entry in entries if entry.path != path]
    with pytest.raises(verifier.BoundaryError, match="mandatory nonfunctional support"):
        verifier._validate_classifications(missing)

    index = next(index for index, entry in enumerate(entries) if entry.path == path)
    original = entries[index]
    entries[index] = replace(original, classification="documentation")
    with pytest.raises(verifier.BoundaryError, match="classification is unsupported"):
        verifier._validate_classifications(entries)

    entries[index] = replace(
        original,
        classification="functional-source",
        functional_closure=g0.RUNNER_CLOSURE_ID,
    )
    with pytest.raises(verifier.BoundaryError, match="entered.*functional union"):
        verifier._validate_classifications(entries)


def test_both_corrections_are_mandatory_runner_members() -> None:
    entries, _runner_files = _functional_entries()
    for path in sorted(verifier.PREREGISTRATION_CORRECTION_PATHS):
        missing = [entry for entry in entries if entry.path != path]
        with pytest.raises(verifier.BoundaryError, match="correction companions"):
            verifier._validate_classifications(missing)


def test_correction_classification_cannot_forge_support_or_functional_role() -> None:
    entries, _runner_files = _functional_entries()
    path = sorted(verifier.PREREGISTRATION_CORRECTION_PATHS)[0]
    index = next(i for i, entry in enumerate(entries) if entry.path == path)

    entries[index] = replace(
        entries[index],
        classification="source-custody-support",
        functional_closure=None,
    )
    with pytest.raises(verifier.BoundaryError, match="correction companions"):
        verifier._validate_classifications(entries)


def test_inventory_schema_duplicate_and_normalization_rejection() -> None:
    valid = [
        _inventory_item(".gitattributes", b"* -text\n"),
        _inventory_item(verifier.MANDATORY_PROTOCOL_BUILDER_PATH),
    ]
    parsed = verifier._parse_inventory(_canonical_inventory(valid))
    assert len(parsed) == 2

    unexpected = json.loads(_canonical_inventory(valid))
    unexpected["unexpected"] = True
    with pytest.raises(verifier.BoundaryError, match="key set changed"):
        verifier._parse_inventory(g0.canonical_json_bytes(unexpected, trailing_lf=True))

    duplicate_key = b'{"entries":[],"schema":"x","schema":"y","version":1}\n'
    with pytest.raises(verifier.BoundaryError, match="duplicate JSON key"):
        verifier._parse_inventory(duplicate_key)

    aliased = [
        _inventory_item(".gitattributes", b"* -text\n"),
        _inventory_item("source/../escape.py"),
    ]
    with pytest.raises(verifier.BoundaryError, match="canonical"):
        verifier._parse_inventory(_canonical_inventory(aliased))


def test_case_aliases_are_rejected_even_when_host_allows_them() -> None:
    entries = [
        _inventory_item(".gitattributes", b"* -text\n"),
        _inventory_item("docs/A.md"),
        _inventory_item("docs/a.md"),
    ]
    with pytest.raises(verifier.BoundaryError, match="path alias"):
        verifier._parse_inventory(_canonical_inventory(entries))


@pytest.mark.parametrize(
    ("raw", "identifier"),
    [
        (b"\x7fELFrenamed", "ELF"),
        (b"\x1f\x8brenamed", "gzip"),
        (b"PK\x03\x04renamed", "ZIP"),
    ],
)
def test_renamed_binary_and_archive_magic_is_rejected(
    raw: bytes,
    identifier: str,
) -> None:
    with pytest.raises(verifier.BoundaryError, match=identifier):
        verifier._scan_content("reviewed/renamed-source.dat", raw)


def test_recursive_json_privacy_and_outcome_schema_are_rejected() -> None:
    risky = json.dumps({"outer": [{"inner": {"username": "ubuntu"}}]}).encode()
    with pytest.raises(verifier.BoundaryError, match="privacy-risk JSON field"):
        verifier._scan_content("record.json", risky)

    local_path = json.dumps(
        {"outer": {"note": "/home/ubuntu/private/result.json"}}
    ).encode()
    with pytest.raises(verifier.BoundaryError, match="local user"):
        verifier._scan_content("record.json", local_path)

    schema = next(iter(g0.FORBIDDEN_ARTIFACT_SCHEMAS))
    outcome = json.dumps({"outer": [{"schema": schema}]}).encode()
    with pytest.raises(verifier.BoundaryError, match="outcome/custody schema"):
        verifier._scan_content("record.json", outcome)


def test_global_ipv4_literals_are_rejected_but_nonglobal_ranges_are_allowed() -> None:
    global_address = ".".join(("13", "60", "1", "2"))
    with pytest.raises(verifier.BoundaryError, match="globally routable IPv4"):
        verifier._scan_content(
            "notes.md",
            f"host={global_address}\n".encode(),
        )
    for allowed in ("127.0.0.1", "10.1.2.3", "169.254.1.2", "192.0.2.4"):
        verifier._scan_content("notes.md", f"example={allowed}\n".encode())


def test_duplicate_keys_in_candidate_json_are_rejected() -> None:
    with pytest.raises(verifier.BoundaryError, match="duplicate JSON key"):
        verifier._scan_content(
            "record.json",
            b'{"nested":{"value":1,"value":2}}',
        )


def test_json_integer_float_and_depth_budgets_are_bounded() -> None:
    with pytest.raises(verifier.BoundaryError, match="integer exceeds"):
        verifier._scan_content("record.json", b'{"value":123456789012345678901}')
    with pytest.raises(verifier.BoundaryError, match="floating-point token"):
        verifier._scan_content(
            "record.json",
            b'{"value":1.00000000000000000000000000000000000000000}',
        )
    too_deep = ("[" * (verifier.MAX_JSON_DEPTH + 1)) + "0" + ("]" * 65)
    with pytest.raises(verifier.BoundaryError, match="depth limit"):
        verifier._scan_content("record.json", too_deep.encode())


def test_bounded_float_parses_without_native_float() -> None:
    parsed = verifier._parse_json(b'{"value":1.25}', context="record")
    assert str(parsed["value"]) == "1.25"
    assert type(parsed["value"]).__name__ == "Decimal"


def test_classification_cannot_override_exact_prefix_or_suffix_policy() -> None:
    denied = _entry(
        "data/generated/reviewed.py",
        classification="project-source",
    )
    with pytest.raises(verifier.BoundaryError, match="prefix denial"):
        verifier._enforce_path_policy(denied.path, visibility="internal")

    unresolved = _entry(
        "src/waferqeq/reaxff_qeq.py",
        classification="release-metadata",
    )
    with pytest.raises(verifier.BoundaryError, match="unresolved public"):
        verifier._enforce_path_policy(unresolved.path, visibility="public")

    with pytest.raises(verifier.BoundaryError, match="suffix"):
        verifier._enforce_path_policy(
            "reviewed/compiler-output.elf",
            visibility="internal",
        )


def test_unknown_and_forged_functional_classifications_are_rejected() -> None:
    unknown = _entry("README.md", classification="safe-because-reviewed")
    with pytest.raises(verifier.BoundaryError, match="fixed allowlist"):
        verifier._parse_inventory(
            _canonical_inventory(
                [
                    _inventory_item(".gitattributes", b"* -text\n"),
                    {
                        **_inventory_item("README.md"),
                        "classification": unknown.classification,
                    },
                ]
            )
        )

    entries, _runner_files = _functional_entries()
    entries[0] = replace(entries[0], classification="release-metadata")
    with pytest.raises(verifier.BoundaryError, match="classification mismatch"):
        verifier._validate_classifications(entries)


def test_exact_portfolio_and_preregistration_correction_exceptions() -> None:
    for path in sorted(verifier.PUBLIC_PREFIX_EXCEPTIONS):
        verifier._enforce_path_policy(path, visibility="public")

    with pytest.raises(verifier.BoundaryError, match="prefix is not reviewed"):
        verifier._enforce_path_policy(
            "evidence/experiment017-primary-sham-portfolio-20260727/extra.json",
            visibility="public",
        )
    with pytest.raises(verifier.BoundaryError, match="prefix is not reviewed"):
        verifier._enforce_path_policy(
            "post_run_corrections/unreviewed/correction.json",
            visibility="public",
        )


def test_blocked_third_party_and_unselected_license_fail_public_policy() -> None:
    raw = json.dumps(
        {
            "audit_date_utc": "2026-07-26",
            "project_license": {
                "cleared_for_external_distribution": False,
                "path": None,
                "status": "unselected",
            },
            "release_blockers": [],
            "release_state": "blocked",
            "restricted_artifacts": [],
            "schema": "waferqeq.third-party-release-inventory",
            "schema_version": 2,
            "source_reviews": [],
            "third_party_components": [],
        }
    ).encode()
    entry = _entry(
        verifier.THIRD_PARTY_PATH,
        classification="release-metadata",
        raw=raw,
    )
    snapshot = g0.FileSnapshot(
        absolute_path=Path(verifier.THIRD_PARTY_PATH),
        byte_count=len(raw),
        git_mode="100644",
        path=verifier.THIRD_PARTY_PATH,
        raw=raw,
        sha256=hashlib.sha256(raw).hexdigest(),
        stat_signature=(0, 0, 0, 0, 0, 0),
    )
    with pytest.raises(verifier.BoundaryError, match="not public-ready"):
        verifier._validate_public_policy([entry], {entry.path: snapshot})


def _third_party_source_record(
    path: str,
    raw: bytes,
) -> tuple[dict[str, Any], dict[str, g0.InventoryEntry], dict[str, g0.FileSnapshot]]:
    file_record = {
        "bytes": len(raw),
        "path": path,
        "presence_policy": "required-source",
        "role": "vendored-source",
        "sha256": hashlib.sha256(raw).hexdigest(),
    }
    record = {
        "source_reviews": [],
        "third_party_components": [
            {
                "files": [file_record],
                "id": "synthetic-reviewed-source",
                "kind": "vendored-source",
                "release_blocking": False,
                "repository_policy": {},
                "review_status": "provenance-documented",
                "upstream": {},
            }
        ],
    }
    entry = _entry(path, classification="third-party-source", raw=raw)
    return record, {path: entry}, {path: _snapshot(path, raw)}


def test_third_party_required_sources_are_bidirectionally_bound() -> None:
    path = "third_party/reviewed.csl"
    raw = b"// reviewed source\n"
    record, entries, snapshots = _third_party_source_record(path, raw)
    verifier._validate_reviewed_third_party_sources(
        record,
        entries,
        snapshots,
    )

    extra_path = "third_party/undeclared.csl"
    forged = dict(entries)
    forged[extra_path] = _entry(
        extra_path,
        classification="third-party-source",
    )
    with pytest.raises(verifier.BoundaryError, match="inverse binding"):
        verifier._validate_reviewed_third_party_sources(
            record,
            forged,
            snapshots,
        )


def test_third_party_duplicate_and_nonfalse_release_blocking_fail_closed() -> None:
    path = "third_party/reviewed.csl"
    raw = b"// reviewed source\n"
    record, entries, snapshots = _third_party_source_record(path, raw)
    component = record["third_party_components"][0]
    component["files"].append(dict(component["files"][0]))
    with pytest.raises(verifier.BoundaryError, match="duplicate THIRD_PARTY"):
        verifier._validate_reviewed_third_party_sources(
            record,
            entries,
            snapshots,
        )

    record, entries, snapshots = _third_party_source_record(path, raw)
    record["third_party_components"][0]["release_blocking"] = None
    with pytest.raises(verifier.BoundaryError, match="exactly false"):
        verifier._validate_reviewed_third_party_sources(
            record,
            entries,
            snapshots,
        )

    record, entries, snapshots = _third_party_source_record(path, raw)
    del record["third_party_components"][0]["release_blocking"]
    with pytest.raises(verifier.BoundaryError, match="key set changed"):
        verifier._validate_reviewed_third_party_sources(
            record,
            entries,
            snapshots,
        )


def test_restricted_artifact_records_are_exact_and_absent() -> None:
    path = "restricted/archive.dat"
    raw = b"restricted\n"
    file_record = {
        "bytes": len(raw),
        "path": path,
        "presence_policy": "optional-external",
        "role": "restricted-archive",
        "sha256": hashlib.sha256(raw).hexdigest(),
    }
    artifact = {
        "availability": {},
        "evidence": {},
        "files": [file_record],
        "id": "restricted-synthetic",
        "kind": "opaque-archive",
        "release_blocking": True,
        "required_resolution": [],
        "review_status": "restricted",
    }
    verifier._validate_restricted_artifacts_absent([artifact], {})
    with pytest.raises(verifier.BoundaryError, match="public inventory"):
        verifier._validate_restricted_artifacts_absent(
            [artifact],
            {path: _entry(path, classification="release-metadata", raw=raw)},
        )


def test_private_result_is_explicitly_not_public_clearance() -> None:
    result = verifier.BoundaryResult(
        classification_counts={"functional-source": 85},
        file_count=verifier.MINIMUM_BOUNDARY_FILE_COUNT,
        functional_file_count=85,
        inventory_sha256="0" * 64,
        public_release_policy_satisfied=False,
        runner_plan_sha256="1" * 64,
        support_file_count=len(verifier.MANDATORY_SUPPORT_PATHS),
        visibility="private",
    ).record()
    assert result["status"].endswith("not-public-clearance")
    assert result["public_release_policy_satisfied"] is False
    assert result["legal_clearance_claimed"] is False


@pytest.mark.parametrize("visibility", ["private", "internal"])
def test_end_to_end_api_is_read_only_and_not_public_clearance(
    boundary_case: g0_test_support.SyntheticCase,
    visibility: str,
) -> None:
    before = _tree_bytes(boundary_case.repository)
    result = verifier.verify_boundary(
        boundary_case.repository,
        boundary_case.inventory_path,
        boundary_case.plan_path,
        visibility=visibility,
    )
    after = _tree_bytes(boundary_case.repository)

    assert before == after
    record = result.record()
    assert record["status"].endswith("not-public-clearance")
    assert record["public_release_policy_satisfied"] is False
    assert record["legal_clearance_claimed"] is False
    assert record["functional_file_count"] == 85
    assert record["minimum_scientific_dependency_file_count"] == 86
    assert record["minimum_boundary_file_count"] == 99


def test_end_to_end_cli_stdout_is_deterministic_and_tree_is_unchanged(
    boundary_case: g0_test_support.SyntheticCase,
    capsys: pytest.CaptureFixture[str],
) -> None:
    arguments = [
        "--repository",
        str(boundary_case.repository),
        "--source-inventory",
        str(boundary_case.inventory_path),
        "--runner-plan",
        str(boundary_case.plan_path),
        "--visibility",
        "private",
    ]
    before = _tree_bytes(boundary_case.repository)
    assert verifier.main(arguments) == 0
    first = capsys.readouterr()
    assert verifier.main(arguments) == 0
    second = capsys.readouterr()
    after = _tree_bytes(boundary_case.repository)

    assert first.err == second.err == ""
    assert first.out == second.out
    assert first.out.endswith("\n") and first.out.count("\n") == 1
    assert json.loads(first.out)["status"].endswith("not-public-clearance")
    assert before == after


def test_end_to_end_current_style_blocked_public_fails_stdout_only(
    boundary_case: g0_test_support.SyntheticCase,
    capsys: pytest.CaptureFixture[str],
) -> None:
    _add_release_metadata(boundary_case, public_ready=False)
    arguments = [
        "--repository",
        str(boundary_case.repository),
        "--source-inventory",
        str(boundary_case.inventory_path),
        "--runner-plan",
        str(boundary_case.plan_path),
        "--visibility",
        "public",
    ]
    before = _tree_bytes(boundary_case.repository)
    assert verifier.main(arguments) == 1
    captured = capsys.readouterr()
    after = _tree_bytes(boundary_case.repository)

    record = json.loads(captured.out)
    assert captured.err == ""
    assert record["status"] == "rejected"
    assert "not public-ready" in record["reason"]
    assert record["legal_clearance_claimed"] is False
    assert before == after


def test_end_to_end_synthetic_public_policy_success(
    boundary_case: g0_test_support.SyntheticCase,
) -> None:
    _add_release_metadata(boundary_case, public_ready=True)
    before = _tree_bytes(boundary_case.repository)
    result = verifier.verify_boundary(
        boundary_case.repository,
        boundary_case.inventory_path,
        boundary_case.plan_path,
        visibility="public",
    )
    after = _tree_bytes(boundary_case.repository)

    record = result.record()
    assert before == after
    assert record["status"] == "verified-public-policy-source-candidate"
    assert record["public_release_policy_satisfied"] is True
    assert record["legal_clearance_claimed"] is False


def test_end_to_end_ignored_inventory_path_is_rejected(
    boundary_case: g0_test_support.SyntheticCase,
) -> None:
    (boundary_case.repository / ".gitignore").write_text(
        f"/{verifier.MANDATORY_PROTOCOL_BUILDER_PATH}\n",
        encoding="utf-8",
    )
    with pytest.raises(verifier.BoundaryError, match="ignored"):
        verifier.verify_boundary(
            boundary_case.repository,
            boundary_case.inventory_path,
            boundary_case.plan_path,
            visibility="private",
        )


def test_end_to_end_transforming_attributes_are_rejected(
    boundary_case: g0_test_support.SyntheticCase,
) -> None:
    g0_test_support._write(
        boundary_case.repository / ".gitattributes",
        b"* text\n",
    )
    _replace_case_entry(
        boundary_case,
        ".gitattributes",
        classification="source-custody-support",
        closure=None,
        role="git-no-transform-policy",
    )
    boundary_case.entries.sort(key=lambda item: item["path"].encode("utf-8"))
    boundary_case.write_inventory()
    with pytest.raises(verifier.BoundaryError, match="no-transform attributes"):
        verifier.verify_boundary(
            boundary_case.repository,
            boundary_case.inventory_path,
            boundary_case.plan_path,
            visibility="private",
        )


def test_symlink_or_reparse_source_is_rejected(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    repository = tmp_path / "repository"
    repository.mkdir()
    target = repository / "target.py"
    target.write_text("print('safe')\n", encoding="utf-8")
    link = repository / "alias.py"
    try:
        os.symlink(target, link)
    except OSError:
        link.write_text("print('safe')\n", encoding="utf-8")
        monkeypatch.setattr(g0, "_is_reparse_point", lambda _metadata: True)
    raw = target.read_bytes()
    entry = _entry("alias.py", raw=raw)
    with pytest.raises(verifier.BoundaryError, match="symlink|reparse"):
        verifier._snapshot_source(repository.resolve(), entry)
