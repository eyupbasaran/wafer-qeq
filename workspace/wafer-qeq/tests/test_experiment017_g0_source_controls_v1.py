from __future__ import annotations

import argparse
import copy
from dataclasses import dataclass, replace
import json
from pathlib import Path
import subprocess
from typing import Any

import pytest

from tools import audit_git_staging_allowlist_v1 as auditor
from tools import build_experiment017_g0_source_controls_v1 as builder
from tools import verify_experiment017_source_release_boundary_v1 as boundary
from tools.experiment017_masked_exact_gate_v1 import exact_gate_identity_record


SYNTHETIC_DISCLOSURE_BYTES = b'{"sanitized":true}\n'


def _write(path: Path, raw: bytes) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(raw)


def _git(
    repository: Path,
    *arguments: str,
    check: bool = True,
) -> subprocess.CompletedProcess[bytes]:
    process = subprocess.run(
        (
            "git",
            "-c",
            "core.autocrlf=false",
            "-c",
            "core.safecrlf=true",
            "-C",
            str(repository),
            *arguments,
        ),
        check=False,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        timeout=30,
    )
    if check and process.returncode != 0:
        raise AssertionError(
            f"git {' '.join(arguments)} failed: "
            f"{process.stderr.decode('utf-8', errors='replace')}"
        )
    return process


def _entry(
    repository: Path,
    path: str,
    *,
    classification: str,
    closure: str | None,
    role: str,
) -> dict[str, Any]:
    raw = (repository / Path(path)).read_bytes()
    return {
        "byte_count": len(raw),
        "classification": classification,
        "functional_closure": closure,
        "git_mode": "100644",
        "path": path,
        "role": role,
        "sha256": builder.sha256_bytes(raw),
    }


@dataclass
class SyntheticCase:
    entries: list[dict[str, Any]]
    inventory_path: Path
    plan: dict[str, Any]
    plan_path: Path
    repository: Path

    @classmethod
    def create(cls, root: Path) -> SyntheticCase:
        root.mkdir(parents=True, exist_ok=True)
        repository = root / "repository"
        repository.mkdir()
        _git(repository, "init", "--quiet")
        _write(repository / ".gitattributes", b"* -text\n")
        _write(repository / "README.md", b"# Synthetic G0 source tree\n")
        _write(
            repository / Path(boundary.MANDATORY_PROTOCOL_BUILDER_PATH),
            b"# Reviewed transitive protocol builder\n",
        )
        _write(repository / "LICENSE", b"Synthetic reviewed project license\n")
        third_party = {
            "audit_date_utc": "2026-07-28",
            "project_license": {
                "cleared_for_external_distribution": True,
                "path": "LICENSE",
                "status": "selected",
            },
            "release_blockers": [],
            "release_state": "approved",
            "restricted_artifacts": [],
            "schema": "waferqeq.third-party-release-inventory",
            "schema_version": 2,
            "source_reviews": [],
            "third_party_components": [],
        }
        _write(
            repository / boundary.THIRD_PARTY_PATH,
            builder.canonical_json_bytes(third_party, trailing_lf=True),
        )

        entries: list[dict[str, Any]] = [
            _entry(
                repository,
                ".gitattributes",
                classification="source-custody-support",
                closure=None,
                role="git-no-transform-policy",
            ),
            _entry(
                repository,
                "README.md",
                classification="source-custody-support",
                closure=None,
                role="synthetic-source-tree-readme",
            ),
            _entry(
                repository,
                boundary.MANDATORY_PROTOCOL_BUILDER_PATH,
                classification="source-custody-tool",
                closure=None,
                role="reviewed-protocol-builder-support",
            ),
            _entry(
                repository,
                "LICENSE",
                classification="release-metadata",
                closure=None,
                role="root-project-license",
            ),
            _entry(
                repository,
                boundary.THIRD_PARTY_PATH,
                classification="release-metadata",
                closure=None,
                role="third-party-release-inventory",
            ),
        ]

        runner_files: list[dict[str, Any]] = []
        ordinary_runner_count = builder.CLOSURE_COUNTS[builder.RUNNER_CLOSURE_ID] - 2
        correction_paths = sorted(boundary.PREREGISTRATION_CORRECTION_PATHS)
        for ordinal in range(1, ordinary_runner_count + 1):
            if ordinal <= ordinary_runner_count - len(correction_paths):
                path = f"runner/source-{ordinal:03d}.txt"
                raw = f"runner source {ordinal:03d}\n".encode()
            else:
                path = correction_paths[
                    ordinal - (ordinary_runner_count - len(correction_paths)) - 1
                ]
                raw = (
                    b'{"status":"documentation-only-correction"}\n'
                    if path.endswith(".json")
                    else b"# Reviewed preregistration documentation correction\n"
                )
            _write(repository / Path(path), raw)
            item = _entry(
                repository,
                path,
                classification="functional-source",
                closure=builder.RUNNER_CLOSURE_ID,
                role=f"runner-functional-input-{ordinal:03d}",
            )
            entries.append(item)
            runner_files.append(
                {
                    "byte_count": item["byte_count"],
                    "path": path,
                    "sha256": item["sha256"],
                }
            )

        _write(repository / Path(builder.DISCLOSURE_PATH), SYNTHETIC_DISCLOSURE_BYTES)
        disclosure_entry = _entry(
            repository,
            builder.DISCLOSURE_PATH,
            classification="functional-source",
            closure=builder.RUNNER_CLOSURE_ID,
            role="sanitized-campaign-a-custody-disclosure",
        )
        entries.append(disclosure_entry)
        runner_files.append(
            {
                "byte_count": disclosure_entry["byte_count"],
                "path": disclosure_entry["path"],
                "sha256": disclosure_entry["sha256"],
            }
        )

        preflight_source_files = sorted(
            (dict(item) for item in runner_files),
            key=lambda item: item["path"].encode("utf-8"),
        )
        source_binding_body = {
            "files": preflight_source_files,
            "schema": (
                "waferqeq.experiment017-masked-execution-preflight-source-binding"
            ),
            "version": 2,
        }
        source_binding_sha256 = builder.sha256_bytes(
            builder.canonical_json_bytes(source_binding_body)
        )
        gate_record = exact_gate_identity_record()
        preflight_record = {
            "adapter": {"cell_count": 1120},
            "campaign_a_custody": {
                "disclosure_file_sha256": builder.DISCLOSURE_FILE_SHA256,
                "disclosure_record_sha256": builder.DISCLOSURE_RECORD_SHA256,
                "raw_lifecycle_receipt_read_count": 0,
                "raw_outcome_shard_read_count": 0,
                "redaction_pointer_count": 13,
                "sanitized_disclosure_verified": True,
                "scientific_outcome_inspection_declaration_evidence_class": (
                    "inherited-operator-declaration-from-v1-protocol-not-proven-by-"
                    "disclosure-or-lifecycle-receipts"
                ),
            },
            "checks": dict(builder.EXACT_PREFLIGHT_CHECKS),
            "execution_census": dict(builder.ZERO_EXECUTION_CENSUS),
            "gate_identity": {
                "record": gate_record,
                "sha256": builder.MASKED_GATE_IDENTITY_SHA256,
                "sha256_scope": (
                    "sha256-of-canonical-ascii-json-of-gate-identity-record-v1"
                ),
            },
            "masked_plan_sha256": builder.MASKED_PLAN_SHA256,
            "nonclaims": dict(builder.EXACT_PREFLIGHT_NONCLAIMS),
            "protocol": {
                "file_sha256": builder.PROTOCOL_FILE_SHA256,
                "receipt_file_sha256": builder.PROTOCOL_RECEIPT_FILE_SHA256,
                "sha256": builder.PROTOCOL_RECORD_SHA256,
                "verifier_source_sha256": builder.PROTOCOL_VERIFIER_SOURCE_SHA256,
            },
            "schema": builder.PREFLIGHT_SCHEMA,
            "source_binding": {
                "file_count": len(preflight_source_files),
                "files": preflight_source_files,
                "primary_execution_source_file_count": (
                    builder.PREFLIGHT_PRIMARY_EXECUTION_SOURCE_FILE_COUNT
                ),
                "primary_execution_source_path_set_sha256": (
                    builder.PREFLIGHT_PRIMARY_EXECUTION_SOURCE_PATH_SET_SHA256
                ),
                "schema": source_binding_body["schema"],
                "source_binding_sha256": source_binding_sha256,
                "source_binding_sha256_scope": (
                    "sha256-of-canonical-ascii-json-of-files-schema-and-version-v2"
                ),
                "version": 2,
            },
            "status": builder.PREFLIGHT_STATUS,
            "version": 2,
        }
        preflight_record_sha256 = builder.sha256_bytes(
            builder.canonical_json_bytes(preflight_record)
        )
        preflight_raw = builder.canonical_json_bytes(
            {
                "record": preflight_record,
                "record_sha256": preflight_record_sha256,
                "record_sha256_scope": builder.RECORD_SHA256_SCOPE,
            },
            trailing_lf=True,
        )
        _write(repository / Path(builder.PREFLIGHT_RECEIPT_PATH), preflight_raw)
        preflight_entry = _entry(
            repository,
            builder.PREFLIGHT_RECEIPT_PATH,
            classification="functional-source",
            closure=builder.RUNNER_CLOSURE_ID,
            role="masked-execution-outcome-blind-preflight",
        )
        entries.append(preflight_entry)
        runner_files.append(
            {
                "byte_count": preflight_entry["byte_count"],
                "path": preflight_entry["path"],
                "sha256": preflight_entry["sha256"],
            }
        )

        for role, path in builder.PHASE3_ROLE_PATHS.items():
            _write(repository / Path(path), f"{role}\n".encode())
            entries.append(
                _entry(
                    repository,
                    path,
                    classification="functional-source",
                    closure=builder.PHASE3_CLOSURE_ID,
                    role=role,
                )
            )

        for role, path in builder.PORTFOLIO_ROLE_PATHS.items():
            raw = (
                builder.canonical_json_bytes(
                    {"role": role, "status": "outcome-free"},
                    trailing_lf=True,
                )
                if Path(path).suffix == ".json"
                else f"{role}\n".encode()
            )
            _write(repository / Path(path), raw)
            entries.append(
                _entry(
                    repository,
                    path,
                    classification="sealed-portfolio-evidence",
                    closure=builder.PORTFOLIO_CLOSURE_ID,
                    role=role,
                )
            )

        entries.sort(key=lambda item: item["path"].encode("utf-8"))
        inventory_path = root / "source-inventory.json"
        plan_path = root / "runner-plan.json"
        case = cls(
            entries=entries,
            inventory_path=inventory_path,
            plan={},
            plan_path=plan_path,
            repository=repository,
        )
        case.write_inventory()

        runner_files.sort(key=lambda item: item["path"].encode("utf-8"))
        runtime_environment = {
            "deterministic_process_environment": dict(
                builder.REQUIRED_PROCESS_ENVIRONMENT
            ),
            "deterministic_solver_options": dict(builder.DETERMINISTIC_SOLVER_OPTIONS),
            "highs_version": "1.12.0",
            "numpy_version": "2.3.1",
            "platform_architecture": "64bit",
            "platform_machine": "x86_64",
            "platform_release": "synthetic-linux",
            "platform_system": "Linux",
            "python_byteorder": "little",
            "python_cache_tag": "cpython-313",
            "python_compiler": "GCC 14.2.0",
            "python_implementation": "CPython",
            "python_version": "3.13.5",
            "schema": "waferqeq.deterministic-runtime-environment",
            "scipy_solver_api": "scipy.optimize.milp",
            "scipy_version": "1.16.0",
            "version": 2,
        }
        runtime_environment["environment_sha256"] = builder.sha256_bytes(
            builder.canonical_json_bytes(runtime_environment)
        )
        closure_payload = {
            "files": runner_files,
            "runtime_environment": runtime_environment,
        }
        case.plan = {
            "claim_boundary": copy.deepcopy(builder.EXACT_CLAIM_BOUNDARY),
            "execution_modes": [dict(item) for item in builder.EXPECTED_DESIGNS],
            "execution_source_closure": {
                "closure_sha256": builder.sha256_bytes(
                    builder.canonical_json_bytes(closure_payload)
                ),
                "closure_sha256_scope": builder.RUNNER_CLOSURE_SCOPE,
                "file_count": len(runner_files),
                "files": runner_files,
                "runtime_environment": runtime_environment,
            },
            "masked_execution_readiness": {
                "execution_census": dict(builder.ZERO_EXECUTION_CENSUS),
                "gate_identity_sha256": builder.MASKED_GATE_IDENTITY_SHA256,
                "outcomes_observed": False,
                "receipt_file_sha256": builder.sha256_bytes(preflight_raw),
                "record_sha256": preflight_record_sha256,
                "source_binding_sha256": source_binding_sha256,
                "status": builder.MASKED_READINESS_STATUS,
                "validated_spec_template_count": 1120,
            },
            "pair_custody": copy.deepcopy(builder.EXACT_PAIR_CUSTODY),
            "protocol_file_sha256": builder.PROTOCOL_FILE_SHA256,
            "protocol_sha256": builder.PROTOCOL_RECORD_SHA256,
            "status": builder.RUNNER_PLAN_STATUS,
        }
        case.write_plan()
        for support_path in boundary.MANDATORY_SUPPORT_PATHS:
            if any(item["path"] == support_path for item in case.entries):
                continue
            if support_path == auditor.MANDATORY_RUNNER_PLAN_PATH:
                raw = case.plan_path.read_bytes()
            elif support_path in auditor.MANDATORY_PACKAGE_MARKER_PATHS:
                raw = b""
            elif support_path == auditor.MANDATORY_VALIDATION_LOCK_PATH:
                raw = b"pytest==9.1.1\n"
            else:
                raw = b"# Synthetic mandatory self-audit support\n"
            _write(case.repository / Path(support_path), raw)
            classification = sorted(
                auditor.MANDATORY_BOUNDARY_SUPPORT_CLASSIFICATIONS[support_path]
            )[0]
            case.entries.append(
                _entry(
                    case.repository,
                    support_path,
                    classification=classification,
                    closure=None,
                    role=(
                        "mandatory-self-audit-support-"
                        + support_path.replace("/", "-").replace(".", "-")
                    ),
                )
            )
        case.entries.sort(key=lambda item: item["path"].encode("utf-8"))
        case.write_inventory()
        return case

    def write_inventory(self, *, canonical: bool = True) -> None:
        record = {
            "entries": self.entries,
            "schema": builder.INVENTORY_SCHEMA,
            "version": builder.SCHEMA_VERSION,
        }
        raw = (
            builder.canonical_json_bytes(record, trailing_lf=True)
            if canonical
            else json.dumps(record, indent=2).encode("ascii") + b"\n"
        )
        _write(self.inventory_path, raw)

    def write_plan(self, *, canonical: bool = True) -> None:
        raw = (
            builder.canonical_json_bytes(self.plan, trailing_lf=True)
            if canonical
            else json.dumps(self.plan, indent=2).encode("ascii") + b"\n"
        )
        _write(self.plan_path, raw)

    def add_support(
        self,
        path: str,
        raw: bytes,
        *,
        role: str = "additional-reviewed-support",
    ) -> None:
        _write(self.repository / Path(path), raw)
        self.entries.append(
            _entry(
                self.repository,
                path,
                classification="source-custody-support",
                closure=None,
                role=role,
            )
        )
        self.entries.sort(key=lambda item: item["path"].encode("utf-8"))
        self.write_inventory()

    def build(
        self,
        *,
        approval: builder.Approval | None = None,
        authorize_repository_mutation: bool = False,
    ) -> builder.ControlPacket:
        return builder.build_control_packet(
            self.repository,
            self.inventory_path,
            self.plan_path,
            approval=approval,
            authorize_repository_mutation=authorize_repository_mutation,
        )


@pytest.fixture
def synthetic_case(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> SyntheticCase:
    monkeypatch.setattr(
        builder,
        "DISCLOSURE_BYTE_COUNT",
        len(SYNTHETIC_DISCLOSURE_BYTES),
    )
    monkeypatch.setattr(
        builder,
        "DISCLOSURE_FILE_SHA256",
        builder.sha256_bytes(SYNTHETIC_DISCLOSURE_BYTES),
    )
    return SyntheticCase.create(tmp_path)


def _refresh_plan_closure(case: SyntheticCase) -> None:
    closure = case.plan["execution_source_closure"]
    closure["closure_sha256"] = builder.sha256_bytes(
        builder.canonical_json_bytes(
            {
                "files": closure["files"],
                "runtime_environment": closure["runtime_environment"],
            }
        )
    )
    case.write_plan()


def _refresh_runtime_and_plan_closure(case: SyntheticCase) -> None:
    environment = case.plan["execution_source_closure"]["runtime_environment"]
    body = dict(environment)
    body.pop("environment_sha256")
    environment["environment_sha256"] = builder.sha256_bytes(
        builder.canonical_json_bytes(body)
    )
    _refresh_plan_closure(case)


def _preflight_envelope(case: SyntheticCase) -> dict[str, Any]:
    return json.loads(
        (case.repository / Path(builder.PREFLIGHT_RECEIPT_PATH)).read_bytes()
    )


def _rewrite_preflight(
    case: SyntheticCase,
    envelope: dict[str, Any],
) -> None:
    record = envelope["record"]
    source = record["source_binding"]
    source["source_binding_sha256"] = builder.sha256_bytes(
        builder.canonical_json_bytes(
            {
                "files": source["files"],
                "schema": source["schema"],
                "version": source["version"],
            }
        )
    )
    envelope["record_sha256"] = builder.sha256_bytes(
        builder.canonical_json_bytes(record)
    )
    raw = builder.canonical_json_bytes(envelope, trailing_lf=True)
    retained_path = case.repository / Path(builder.PREFLIGHT_RECEIPT_PATH)
    _write(retained_path, raw)
    retained_sha256 = builder.sha256_bytes(raw)

    inventory_entry = next(
        item for item in case.entries if item["path"] == builder.PREFLIGHT_RECEIPT_PATH
    )
    inventory_entry["byte_count"] = len(raw)
    inventory_entry["sha256"] = retained_sha256
    plan_entry = next(
        item
        for item in case.plan["execution_source_closure"]["files"]
        if item["path"] == builder.PREFLIGHT_RECEIPT_PATH
    )
    plan_entry["byte_count"] = len(raw)
    plan_entry["sha256"] = retained_sha256
    readiness = case.plan["masked_execution_readiness"]
    readiness["receipt_file_sha256"] = retained_sha256
    readiness["record_sha256"] = envelope["record_sha256"]
    readiness["source_binding_sha256"] = source["source_binding_sha256"]
    case.write_inventory()
    _refresh_plan_closure(case)


def _approved() -> builder.Approval:
    return builder.Approval(
        release_scope=boundary.RELEASE_SCOPE,
        repository="example-org/wafer-qeq",
        reviewed_at_utc="2026-07-28T12:34:56Z",
        reviewer_identity="Experiment 017 owner reviewer",
        visibility="public",
    )


def _control_snapshot(root: Path) -> dict[str, bytes]:
    return {
        path: (root / Path(path)).read_bytes()
        for path in builder.CONTROL_PATHS
        if (root / Path(path)).is_file()
    }


def _assert_no_controls(root: Path) -> None:
    assert _control_snapshot(root) == {}


def test_production_plan_authority_pins_are_exact() -> None:
    assert builder.EXACT_PREFLIGHT_CHECKS == {
        "all_1120_frozen_cells_adapted": True,
        "campaign_a_sanitized_disclosure_pinned": True,
        "causal_protocol_and_receipt_pinned": True,
        "exact_gate_identity_bound_without_gate_execution": True,
        "no_causal_runner_or_protocol_builder_imported": True,
        "no_gate_instantiated_or_evaluated": True,
        "no_masked_producer_or_certifier_imported_or_called": True,
        "no_raw_campaign_a_receipt_or_shard_read": True,
        "no_solver_directly_imported_or_called": True,
        "only_runtime_execution_source_closure_field_removed": True,
        "ordered_normalized_spec_templates_hashed": True,
        "source_membership_and_bytes_bound": True,
    }
    assert builder.EXACT_PREFLIGHT_NONCLAIMS == {
        "authenticity_established_by_self_hash": False,
        "fabric_or_wse3_execution_verified": False,
        "frozen_masked_outcomes_observed": False,
        "runtime_execution_source_closure_frozen": False,
        "scientific_result_established": False,
    }
    assert builder.DISCLOSURE_PATH.endswith(
        "campaign_a_administrative_custody_disclosure_v1.json"
    )
    assert builder.DISCLOSURE_BYTE_COUNT == 6_012
    assert (
        builder.DISCLOSURE_FILE_SHA256
        == "a41c6cfb4e022e40fccc6e5882078e5578d308b81f8cba44b21d2761b4fada6e"
    )
    assert builder.PREFLIGHT_PRIMARY_EXECUTION_SOURCE_FILE_COUNT == 50
    assert (
        builder.PREFLIGHT_PRIMARY_EXECUTION_SOURCE_PATH_SET_SHA256
        == "4f1e3b42617f5d8f70f74fca47973366ba694b73e83c2c8a6c92cece34e7dbda"
    )
    assert builder.MASKED_GATE_IDENTITY_SHA256 == builder.sha256_bytes(
        builder.canonical_json_bytes(exact_gate_identity_record())
    )


def test_packet_is_byte_deterministic_and_exact_66_14_5_union(
    synthetic_case: SyntheticCase,
) -> None:
    first = synthetic_case.build()
    second = synthetic_case.build()

    assert dict(first.files) == dict(second.files)
    assert first.policy_status == "owner-review-pending"
    assert first.functional_union_count == 85
    assert first.support_source_count == len(synthetic_case.entries) - 85 == 17
    manifest = json.loads(first.files[builder.CLOSURE_MANIFEST_PATH])
    assert [
        (closure["id"], closure["file_count"]) for closure in manifest["closures"]
    ] == [
        ("causal-runner-v2", 66),
        ("complete-c0-nonfunctional-support-v1", 17),
        ("phase3-v2", 14),
        ("sealed-portfolio-v1", 5),
    ]
    functional_union = {
        member["path"]
        for closure in manifest["closures"]
        if closure["id"] in builder.CLOSURE_IDS
        for member in closure["members"]
    }
    support_union = {
        member["path"]
        for closure in manifest["closures"]
        if closure["id"] == builder.SUPPORT_CLOSURE_ID
        for member in closure["members"]
    }
    assert len(functional_union) == 85
    assert support_union == {
        *boundary.MANDATORY_SUPPORT_PATHS,
        "LICENSE",
        "README.md",
        boundary.THIRD_PARTY_PATH,
    }
    assert functional_union.isdisjoint(support_union)
    assert support_union.isdisjoint(builder.CONTROL_PATHS)
    for closure in manifest["closures"]:
        body = dict(closure)
        retained = body.pop("authority_sha256")
        assert retained == builder.sha256_bytes(builder.canonical_json_bytes(body))
        assert closure["member_inventory_sha256"] == builder.sha256_bytes(
            builder.canonical_json_bytes(closure["members"])
        )


def test_embedded_boundary_records_exact_85_86_99_minima(
    synthetic_case: SyntheticCase,
) -> None:
    packet = synthetic_case.build()
    policy = json.loads(packet.files[builder.POLICY_PATH])
    record = policy["source_release_boundary"]
    assert record["functional_file_count"] == 85
    assert record["minimum_scientific_dependency_file_count"] == 86
    assert record["minimum_boundary_file_count"] == 99
    assert record["file_count"] == len(synthetic_case.entries) == 102
    assert record["support_file_count"] == 17
    assert record["mandatory_support_paths"] == list(boundary.MANDATORY_SUPPORT_PATHS)
    assert record["visibility"] == "internal"
    assert record["public_release_policy_satisfied"] is False
    assert record["legal_clearance_claimed"] is False


def test_private_approval_is_verified_but_never_public_clearance(
    synthetic_case: SyntheticCase,
) -> None:
    approval = replace(_approved(), visibility="private")
    packet = synthetic_case.build(
        approval=approval,
        authorize_repository_mutation=True,
    )
    record = json.loads(packet.files[builder.POLICY_PATH])["source_release_boundary"]
    assert record["visibility"] == "private"
    assert record["status"] == (
        "verified-internal-source-candidate-not-public-clearance"
    )
    assert record["public_release_policy_satisfied"] is False
    assert record["legal_clearance_claimed"] is False


def test_blocked_public_release_metadata_fails_before_packet(
    synthetic_case: SyntheticCase,
) -> None:
    third_party_path = synthetic_case.repository / boundary.THIRD_PARTY_PATH
    record = json.loads(third_party_path.read_bytes())
    record["release_state"] = "blocked"
    record["release_blockers"] = [
        {
            "id": "license-review-open",
            "status": "open",
            "summary": "Synthetic release blocker.",
        }
    ]
    raw = builder.canonical_json_bytes(record, trailing_lf=True)
    _write(third_party_path, raw)
    entry = next(
        item
        for item in synthetic_case.entries
        if item["path"] == boundary.THIRD_PARTY_PATH
    )
    entry["byte_count"] = len(raw)
    entry["sha256"] = builder.sha256_bytes(raw)
    synthetic_case.write_inventory()
    with pytest.raises(builder.G0BuildError, match="public|release"):
        synthetic_case.build(
            approval=_approved(),
            authorize_repository_mutation=True,
        )
    _assert_no_controls(synthetic_case.repository)


def test_direct_control_packet_truthy_integer_authorization_fails_before_write(
    synthetic_case: SyntheticCase,
) -> None:
    packet = synthetic_case.build(
        approval=_approved(),
        authorize_repository_mutation=True,
    )
    forged = replace(packet, repository_mutation_authorized=1)
    with pytest.raises(builder.G0BuildError, match="exactly bool"):
        builder.write_control_packet(
            forged,
            synthetic_case.repository,
            repository_audit=True,
        )
    _assert_no_controls(synthetic_case.repository)


def test_direct_control_packet_policy_forgery_fails_before_write(
    synthetic_case: SyntheticCase,
    tmp_path: Path,
) -> None:
    packet = synthetic_case.build()
    policy = json.loads(packet.files[builder.POLICY_PATH])
    policy["source_release_boundary"]["file_count"] += 1
    forged_files = dict(packet.files)
    forged_files[builder.POLICY_PATH] = builder.canonical_json_bytes(
        policy,
        trailing_lf=True,
    )
    forged = replace(packet, files=forged_files)
    output = tmp_path / "forged-output"
    output.mkdir()
    with pytest.raises(builder.G0BuildError, match="source_release_boundary"):
        builder.write_control_packet(forged, output)
    assert list(output.iterdir()) == []
    _assert_no_controls(synthetic_case.repository)


def test_direct_control_packet_allowlist_forgery_fails_before_write(
    synthetic_case: SyntheticCase,
    tmp_path: Path,
) -> None:
    packet = synthetic_case.build()
    paths = packet.files[builder.ALLOWLIST_PATH].decode("utf-8").splitlines()
    paths.append("unreviewed-source.txt")
    forged_files = dict(packet.files)
    forged_files[builder.ALLOWLIST_PATH] = (
        "\n".join(sorted(paths, key=lambda item: item.encode("utf-8"))) + "\n"
    ).encode("utf-8")
    forged = replace(packet, files=forged_files)
    output = tmp_path / "forged-allowlist-output"
    output.mkdir()
    with pytest.raises(builder.G0BuildError, match="allowlist"):
        builder.write_control_packet(forged, output)
    assert list(output.iterdir()) == []
    _assert_no_controls(synthetic_case.repository)


@pytest.mark.parametrize(
    "path",
    ["LICENSE", boundary.THIRD_PARTY_PATH],
)
def test_release_metadata_postbuild_mutation_fails_before_write(
    synthetic_case: SyntheticCase,
    tmp_path: Path,
    path: str,
) -> None:
    packet = synthetic_case.build()
    _write(synthetic_case.repository / Path(path), b"post-build mutation\n")
    output = tmp_path / f"mutated-{Path(path).name}"
    output.mkdir()
    with pytest.raises(builder.G0BuildError, match="inventory|bytes"):
        builder.write_control_packet(packet, output)
    assert list(output.iterdir()) == []
    _assert_no_controls(synthetic_case.repository)


def test_pending_packet_writes_atomically_and_passes_real_prestage_without_staging(
    synthetic_case: SyntheticCase,
) -> None:
    packet = synthetic_case.build(authorize_repository_mutation=True)
    result = builder.write_control_packet(
        packet,
        synthetic_case.repository,
        repository_audit=True,
    )

    assert result is not None
    assert result["status"] == "pass"
    assert result["policy"]["status"] == "owner-review-pending"
    assert result["required_closure_manifest"]["closure_count"] == 4
    assert (
        _git(
            synthetic_case.repository,
            "ls-files",
            "--stage",
            "-z",
        ).stdout
        == b""
    )


def test_approved_packet_requires_real_fields_and_passes_prestage_and_index(
    synthetic_case: SyntheticCase,
) -> None:
    packet = synthetic_case.build(
        approval=_approved(),
        authorize_repository_mutation=True,
    )
    result = builder.write_control_packet(
        packet,
        synthetic_case.repository,
        repository_audit=True,
    )
    assert result is not None
    assert result["policy"]["status"] == "approved"
    policy = json.loads(packet.files[builder.POLICY_PATH])
    assert policy["review"]["reviewer_identity"] == "Experiment 017 owner reviewer"
    assert policy["source_release_boundary"]["visibility"] == "public"
    assert policy["source_release_boundary"]["public_release_policy_satisfied"] is True
    assert policy["source_release_boundary"]["legal_clearance_claimed"] is False
    assert json.loads(policy["review"]["target"]) == {
        "release_scope": boundary.RELEASE_SCOPE,
        "repository": "example-org/wafer-qeq",
        "visibility": "public",
    }

    _git(
        synthetic_case.repository,
        "add",
        f"--pathspec-from-file={builder.ALLOWLIST_PATH}",
    )
    index_result = auditor.audit(
        synthetic_case.repository,
        mode="index",
        require_approved=True,
    )
    assert index_result["status"] == "pass"
    assert index_result["git"]["index_verified"] is True
    assert index_result["git"]["index_entry_count"] == len(
        packet.files[builder.ALLOWLIST_PATH].decode().splitlines()
    )


def test_detached_output_is_pending_and_does_not_touch_repository(
    synthetic_case: SyntheticCase,
    tmp_path: Path,
) -> None:
    output = tmp_path / "detached"
    output.mkdir()
    packet = synthetic_case.build()
    result = builder.write_control_packet(packet, output)

    assert result is None
    assert len(_control_snapshot(output)) == 3
    _assert_no_controls(synthetic_case.repository)


def test_approved_direct_api_requires_explicit_repository_authority(
    synthetic_case: SyntheticCase,
) -> None:
    with pytest.raises(
        builder.G0BuildError,
        match="explicit repository-mutation authorization",
    ):
        synthetic_case.build(approval=_approved())
    _assert_no_controls(synthetic_case.repository)


def test_approved_packet_cannot_be_published_detached(
    synthetic_case: SyntheticCase,
    tmp_path: Path,
) -> None:
    packet = synthetic_case.build(
        approval=_approved(),
        authorize_repository_mutation=True,
    )
    detached = tmp_path / "approved-detached"
    detached.mkdir()
    with pytest.raises(builder.G0BuildError, match="approved packets cannot"):
        builder.write_control_packet(packet, detached)
    _assert_no_controls(detached)
    _assert_no_controls(synthetic_case.repository)


def test_repository_write_requires_packet_authority_and_audit(
    synthetic_case: SyntheticCase,
) -> None:
    packet = synthetic_case.build()
    with pytest.raises(builder.G0BuildError, match="explicit mutation authorization"):
        builder.write_control_packet(
            packet,
            synthetic_case.repository,
            repository_audit=True,
        )
    _assert_no_controls(synthetic_case.repository)


@pytest.mark.parametrize("relationship", ["equal", "child", "ancestor"])
def test_cli_detached_output_rejects_every_repository_overlap(
    synthetic_case: SyntheticCase,
    relationship: str,
    capfd: pytest.CaptureFixture[str],
) -> None:
    if relationship == "equal":
        output = synthetic_case.repository
    elif relationship == "child":
        output = synthetic_case.repository / "detached-child"
        output.mkdir()
    else:
        output = synthetic_case.repository.parent

    assert (
        builder.main(
            [
                "--repository",
                str(synthetic_case.repository),
                "--source-inventory",
                str(synthetic_case.inventory_path),
                "--runner-plan",
                str(synthetic_case.plan_path),
                "--output-root",
                str(output),
            ]
        )
        == 1
    )
    failure = json.loads(capfd.readouterr().out)
    assert failure["status"] == "failed"
    assert "repository" in failure["error"]
    _assert_no_controls(synthetic_case.repository)
    _assert_no_controls(output)


@pytest.mark.parametrize(
    ("field", "value", "pattern"),
    [
        ("reviewer_identity", "TBD", "placeholder"),
        ("reviewer_identity", "TBD reviewer", "placeholder"),
        ("reviewer_identity", "approved replace me owner", "placeholder"),
        ("reviewer_identity", "unknown-owner", "placeholder"),
        ("repository", "replace-me", "placeholder"),
        ("repository", "example.invalid/REPLACE_ME", "placeholder"),
        ("repository", "example.invalid/real-repo", "nonreserved"),
        ("release_scope", "pending", "placeholder"),
        ("release_scope", "TODO choose license later", "placeholder"),
        ("release_scope", "owner_review_pending_release", "placeholder"),
        ("visibility", "worldwide", "visibility"),
        ("reviewed_at_utc", "2026-07-28 12:34:56", "RFC3339"),
    ],
)
def test_approval_rejects_placeholder_or_noncanonical_owner_values(
    synthetic_case: SyntheticCase,
    field: str,
    value: str,
    pattern: str,
) -> None:
    values = {
        "release_scope": _approved().release_scope,
        "repository": _approved().repository,
        "reviewed_at_utc": _approved().reviewed_at_utc,
        "reviewer_identity": _approved().reviewer_identity,
        "visibility": _approved().visibility,
    }
    values[field] = value
    with pytest.raises(builder.G0BuildError, match=pattern):
        synthetic_case.build(
            approval=builder.Approval(**values),
            authorize_repository_mutation=True,
        )
    _assert_no_controls(synthetic_case.repository)


def test_cli_approval_fields_require_deliberate_approve_and_repository_write() -> None:
    base = argparse.Namespace(
        approve=False,
        release_scope="source-release",
        reviewed_at_utc=None,
        reviewer_identity=None,
        target_repository=None,
        target_visibility=None,
        write_repository_controls=False,
    )
    with pytest.raises(builder.G0BuildError, match="deliberate --approve"):
        builder._approval_from_arguments(base)

    base.approve = True
    with pytest.raises(builder.G0BuildError, match="write-repository-controls"):
        builder._approval_from_arguments(base)


def test_existing_control_target_is_never_clobbered(
    synthetic_case: SyntheticCase,
) -> None:
    packet = synthetic_case.build(authorize_repository_mutation=True)
    target = synthetic_case.repository / Path(builder.ALLOWLIST_PATH)
    _write(target, b"sentinel\n")

    with pytest.raises(builder.G0BuildError, match="existing target"):
        builder.write_control_packet(
            packet,
            synthetic_case.repository,
            repository_audit=True,
        )
    assert target.read_bytes() == b"sentinel\n"
    assert not (synthetic_case.repository / Path(builder.POLICY_PATH)).exists()


def test_atomic_link_race_preserves_injected_sentinel(
    synthetic_case: SyntheticCase,
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    packet = synthetic_case.build()
    output = tmp_path / "link-race"
    output.mkdir()
    original_link = builder.os.link
    sentinel = b"adversarial sentinel\n"
    raced_target: Path | None = None

    def racing_link(source: Path, target: Path) -> None:
        nonlocal raced_target
        if raced_target is None:
            raced_target = Path(target)
            _write(raced_target, sentinel)
        original_link(source, target)

    monkeypatch.setattr(builder.os, "link", racing_link)
    with pytest.raises(builder.G0BuildError, match="existing target"):
        builder.write_control_packet(packet, output)

    assert raced_target is not None
    assert raced_target.read_bytes() == sentinel
    assert _control_snapshot(output) == {
        raced_target.relative_to(output).as_posix(): sentinel
    }


@pytest.mark.parametrize("failure_ordinal", [1, 2, 3])
def test_failure_after_each_atomic_install_rolls_back_builder_identities(
    synthetic_case: SyntheticCase,
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    failure_ordinal: int,
) -> None:
    packet = synthetic_case.build()
    output = tmp_path / f"post-install-{failure_ordinal}"
    output.mkdir()

    def fail_after_install(
        _identity: builder.InstalledIdentity,
        ordinal: int,
    ) -> None:
        if ordinal == failure_ordinal:
            raise RuntimeError(f"failure after install {ordinal}")

    monkeypatch.setattr(builder, "_after_atomic_install", fail_after_install)
    with pytest.raises(RuntimeError, match=f"failure after install {failure_ordinal}"):
        builder.write_control_packet(packet, output)
    _assert_no_controls(output)


def test_rollback_preserves_adversarial_replacement_identity(
    synthetic_case: SyntheticCase,
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    packet = synthetic_case.build()
    output = tmp_path / "replacement-before-failure"
    output.mkdir()
    sentinel = b"replacement identity\n"
    replaced_target: Path | None = None

    def replace_then_fail(
        identity: builder.InstalledIdentity,
        ordinal: int,
    ) -> None:
        nonlocal replaced_target
        if ordinal == 1:
            replaced_target = identity.target
            identity.target.unlink()
            _write(identity.target, sentinel)
        elif ordinal == 2:
            raise RuntimeError("later publication failure")

    monkeypatch.setattr(builder, "_after_atomic_install", replace_then_fail)
    with pytest.raises(RuntimeError, match="later publication failure"):
        builder.write_control_packet(packet, output)

    assert replaced_target is not None
    assert replaced_target.read_bytes() == sentinel
    assert _control_snapshot(output) == {
        replaced_target.relative_to(output).as_posix(): sentinel
    }


def test_auditor_failure_rolls_back_all_three_controls(
    synthetic_case: SyntheticCase,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    packet = synthetic_case.build(authorize_repository_mutation=True)

    def fail_audit(*_args: object, **_kwargs: object) -> dict[str, Any]:
        raise auditor.AuditError("synthetic auditor failure")

    monkeypatch.setattr(auditor, "audit", fail_audit)
    with pytest.raises(builder.G0BuildError, match="synthetic auditor failure"):
        builder.write_control_packet(
            packet,
            synthetic_case.repository,
            repository_audit=True,
        )
    _assert_no_controls(synthetic_case.repository)


def test_source_tamper_fails_before_any_control_write(
    synthetic_case: SyntheticCase,
) -> None:
    _write(
        synthetic_case.repository / "runner/source-001.txt",
        b"tampered source\n",
    )
    with pytest.raises(builder.G0BuildError, match="explicit inventory"):
        synthetic_case.build()
    _assert_no_controls(synthetic_case.repository)


def test_retained_controls_detect_postbuild_source_tamper(
    synthetic_case: SyntheticCase,
) -> None:
    packet = synthetic_case.build(authorize_repository_mutation=True)
    builder.write_control_packet(
        packet,
        synthetic_case.repository,
        repository_audit=True,
    )
    _write(
        synthetic_case.repository / "runner/source-001.txt",
        b"post-build tamper\n",
    )
    with pytest.raises(auditor.AuditError, match="bytes changed|differs"):
        auditor.audit(
            synthetic_case.repository,
            mode="prestage",
            require_approved=False,
        )


def test_retained_support_closure_detects_postbuild_readme_tamper(
    synthetic_case: SyntheticCase,
) -> None:
    synthetic_case.add_support(
        "docs/reviewed-support.txt",
        b"reviewed support\n",
    )
    packet = synthetic_case.build(authorize_repository_mutation=True)
    manifest = json.loads(packet.files[builder.CLOSURE_MANIFEST_PATH])
    support = next(
        closure
        for closure in manifest["closures"]
        if closure["id"] == builder.SUPPORT_CLOSURE_ID
    )
    actual_support_paths = {member["path"] for member in support["members"]}
    expected_support_paths = {
        entry["path"]
        for entry in synthetic_case.entries
        if entry["functional_closure"] is None
    }
    assert actual_support_paths == expected_support_paths
    assert set(boundary.MANDATORY_SUPPORT_PATHS) <= actual_support_paths
    assert all(
        member["path"] not in builder.CONTROL_PATHS for member in support["members"]
    )
    builder.write_control_packet(
        packet,
        synthetic_case.repository,
        repository_audit=True,
    )
    _write(synthetic_case.repository / "README.md", b"post-build support tamper\n")
    with pytest.raises(auditor.AuditError, match="bytes changed|differs|authority"):
        auditor.audit(
            synthetic_case.repository,
            mode="prestage",
            require_approved=False,
        )


def test_plan_authority_and_inventory_binding_tamper_are_rejected(
    synthetic_case: SyntheticCase,
) -> None:
    synthetic_case.plan["execution_modes"][0]["plan_sha256"] = "f" * 64
    synthetic_case.write_plan()
    with pytest.raises(builder.G0BuildError, match="ordered design"):
        synthetic_case.build()

    synthetic_case = SyntheticCase.create(
        synthetic_case.repository.parent / "second-case"
    )
    files = synthetic_case.plan["execution_source_closure"]["files"]
    source = next(item for item in files if item["path"] == "runner/source-001.txt")
    source["sha256"] = "f" * 64
    payload = {
        "files": files,
        "runtime_environment": synthetic_case.plan["execution_source_closure"][
            "runtime_environment"
        ],
    }
    synthetic_case.plan["execution_source_closure"]["closure_sha256"] = (
        builder.sha256_bytes(builder.canonical_json_bytes(payload))
    )
    synthetic_case.write_plan()
    with pytest.raises(builder.G0BuildError, match="differs from the supplied"):
        synthetic_case.build()


@pytest.mark.parametrize(
    "mutation",
    [
        "claim-evidence",
        "claim-outcomes",
        "pair-prior-reuse",
        "nonzero-census",
        "mode-order",
        "mode-status",
        "mode-key",
        "runtime-platform",
        "runtime-solver",
        "disclosure-substitute",
        "disclosure-hash",
        "disclosure-duplicate",
    ],
)
def test_exact_runner_plan_rejects_rehashed_forgery(
    synthetic_case: SyntheticCase,
    mutation: str,
) -> None:
    if mutation == "claim-evidence":
        synthetic_case.plan["claim_boundary"]["evidence_eligible"] = True
        synthetic_case.write_plan()
    elif mutation == "claim-outcomes":
        synthetic_case.plan["claim_boundary"]["runtime_execution_verified"] = True
        synthetic_case.write_plan()
    elif mutation == "pair-prior-reuse":
        synthetic_case.plan["pair_custody"][
            "prior_campaign_a_shards_read_or_reused_by_this_runner"
        ] = True
        synthetic_case.write_plan()
    elif mutation == "nonzero-census":
        synthetic_case.plan["masked_execution_readiness"]["execution_census"][
            "solver_invocation_count"
        ] = 1
        synthetic_case.write_plan()
    elif mutation == "mode-order":
        modes = synthetic_case.plan["execution_modes"]
        modes[0], modes[1] = modes[1], modes[0]
        synthetic_case.write_plan()
    elif mutation == "mode-status":
        synthetic_case.plan["execution_modes"][1]["execution_status"] = "implemented"
        synthetic_case.write_plan()
    elif mutation == "mode-key":
        synthetic_case.plan["execution_modes"][3]["protocol_design_key"] = "forged-key"
        synthetic_case.write_plan()
    elif mutation == "runtime-platform":
        environment = synthetic_case.plan["execution_source_closure"][
            "runtime_environment"
        ]
        environment["platform_system"] = "Windows"
        _refresh_runtime_and_plan_closure(synthetic_case)
    elif mutation == "runtime-solver":
        environment = synthetic_case.plan["execution_source_closure"][
            "runtime_environment"
        ]
        environment["deterministic_solver_options"]["threads"] = 2
        _refresh_runtime_and_plan_closure(synthetic_case)
    else:
        files = synthetic_case.plan["execution_source_closure"]["files"]
        disclosure = next(
            item for item in files if item["path"] == builder.DISCLOSURE_PATH
        )
        if mutation == "disclosure-substitute":
            disclosure["path"] = "runner/substituted-disclosure.json"
        elif mutation == "disclosure-hash":
            disclosure["sha256"] = "f" * 64
        else:
            another = next(
                item for item in files if item["path"] == "runner/source-001.txt"
            )
            another["path"] = builder.DISCLOSURE_PATH
        files.sort(key=lambda item: item["path"].encode("utf-8"))
        _refresh_plan_closure(synthetic_case)

    with pytest.raises(builder.G0BuildError):
        synthetic_case.build()
    _assert_no_controls(synthetic_case.repository)


def test_runner_readiness_must_cross_bind_retained_preflight(
    synthetic_case: SyntheticCase,
) -> None:
    synthetic_case.plan["masked_execution_readiness"]["receipt_file_sha256"] = "f" * 64
    synthetic_case.write_plan()
    with pytest.raises(builder.G0BuildError, match="differs from the retained"):
        synthetic_case.build()


def test_rehashed_preflight_source_forgery_is_rejected(
    synthetic_case: SyntheticCase,
) -> None:
    envelope = _preflight_envelope(synthetic_case)
    source_files = envelope["record"]["source_binding"]["files"]
    source = next(
        item for item in source_files if item["path"] == "runner/source-001.txt"
    )
    source["sha256"] = "f" * 64
    _rewrite_preflight(synthetic_case, envelope)

    with pytest.raises(
        builder.G0BuildError,
        match="preflight or zero-outcome source binding changed",
    ):
        synthetic_case.build()


@pytest.mark.parametrize(
    ("field", "value"),
    [
        ("primary_execution_source_file_count", 51),
        ("primary_execution_source_path_set_sha256", "f" * 64),
    ],
)
def test_rehashed_preflight_primary_source_authority_is_exact(
    synthetic_case: SyntheticCase,
    field: str,
    value: object,
) -> None:
    envelope = _preflight_envelope(synthetic_case)
    envelope["record"]["source_binding"][field] = value
    _rewrite_preflight(synthetic_case, envelope)
    with pytest.raises(
        builder.G0BuildError,
        match="preflight or zero-outcome source binding changed",
    ):
        synthetic_case.build()


@pytest.mark.parametrize("field", ["checks", "nonclaims"])
@pytest.mark.parametrize(
    "mutation",
    ["remove", "add", "wrong-key", "wrong-value", "wrong-type"],
)
def test_rehashed_preflight_semantic_maps_are_exact(
    synthetic_case: SyntheticCase,
    field: str,
    mutation: str,
) -> None:
    envelope = _preflight_envelope(synthetic_case)
    semantic_map = envelope["record"][field]
    key = sorted(semantic_map)[0]
    expected = semantic_map[key]
    if mutation == "remove":
        semantic_map.pop(key)
    elif mutation == "add":
        semantic_map["forged_additional_semantic"] = expected
    elif mutation == "wrong-key":
        semantic_map["forged_replacement_semantic"] = semantic_map.pop(key)
    elif mutation == "wrong-value":
        semantic_map[key] = not expected
    else:
        semantic_map[key] = int(expected)
    _rewrite_preflight(synthetic_case, envelope)

    with pytest.raises(
        builder.G0BuildError,
        match="preflight or zero-outcome source binding changed",
    ):
        synthetic_case.build()
    _assert_no_controls(synthetic_case.repository)


@pytest.mark.parametrize(
    ("closure", "pattern"),
    [
        (builder.PHASE3_CLOSURE_ID, "Phase-3"),
        (builder.PORTFOLIO_CLOSURE_ID, "portfolio"),
        (builder.RUNNER_CLOSURE_ID, "denominators|supplied final plan"),
    ],
)
def test_exact_role_paths_and_denominators_fail_closed(
    synthetic_case: SyntheticCase,
    closure: str,
    pattern: str,
) -> None:
    selected = next(
        entry
        for entry in synthetic_case.entries
        if entry["functional_closure"] == closure
    )
    if closure == builder.RUNNER_CLOSURE_ID:
        selected["functional_closure"] = None
    else:
        selected["role"] = f"{selected['role']}-substituted"
    synthetic_case.write_inventory()

    with pytest.raises(builder.G0BuildError, match=pattern):
        synthetic_case.build()
    _assert_no_controls(synthetic_case.repository)


def test_duplicate_intersection_and_noncanonical_inventory_are_rejected(
    synthetic_case: SyntheticCase,
) -> None:
    duplicate = copy.deepcopy(synthetic_case.entries[0])
    duplicate["functional_closure"] = builder.RUNNER_CLOSURE_ID
    synthetic_case.entries.append(duplicate)
    synthetic_case.entries.sort(key=lambda item: item["path"].encode("utf-8"))
    synthetic_case.write_inventory()
    with pytest.raises(builder.G0BuildError, match="duplicate path"):
        synthetic_case.build()

    synthetic_case.entries.pop(0)
    synthetic_case.write_inventory(canonical=False)
    with pytest.raises(builder.G0BuildError, match="not exact canonical"):
        synthetic_case.build()


def test_prohibited_classification_id_is_rejected_before_emission(
    synthetic_case: SyntheticCase,
) -> None:
    synthetic_case.entries[0]["classification"] = "credential-material"
    synthetic_case.write_inventory()
    with pytest.raises(builder.G0BuildError, match="collide with prohibited"):
        synthetic_case.build()
    _assert_no_controls(synthetic_case.repository)


def test_every_outcome_classification_id_is_nonoverridable(
    synthetic_case: SyntheticCase,
) -> None:
    selected = next(
        item for item in synthetic_case.entries if item["path"] == "README.md"
    )
    original = selected["classification"]
    for classification in sorted(builder.FORBIDDEN_ARTIFACT_CLASSIFICATIONS):
        selected["classification"] = classification
        synthetic_case.write_inventory()
        with pytest.raises(builder.G0BuildError, match="collide with prohibited"):
            synthetic_case.build()
        _assert_no_controls(synthetic_case.repository)
    selected["classification"] = original
    synthetic_case.write_inventory()


def test_private_prefix_and_exact_historical_paths_are_nonoverridable(
    synthetic_case: SyntheticCase,
) -> None:
    private_path = (
        "diagnostics/experiment017-primary-sham-local-windows-campaign-a-v1/"
        "private-receipt.json"
    )
    synthetic_case.add_support(private_path, b"{}\n")
    with pytest.raises(builder.G0BuildError, match="private or production"):
        synthetic_case.build()

    second = SyntheticCase.create(synthetic_case.repository.parent / "second")
    historical = (
        "experiments/017_a2_critical_pair_development/"
        "primary_sham_causal_followup_protocol_v1.json"
    )
    second.add_support(historical, b"{}\n")
    with pytest.raises(builder.G0BuildError, match="private or production"):
        second.build()


@pytest.mark.parametrize(
    ("path", "raw"),
    [
        (
            builder.PACKAGE_RECEIPT_PATH,
            b'{"schema":"waferqeq.experiment017-primary-sham-causal-'
            b'execution-package-seal"}\n',
        ),
        (
            "results/s-restricted-fixed-state-outcome-0001.json",
            b"{}\n",
        ),
        (
            "results/aggregate.json",
            b'{"record":{"schema":"waferqeq.experiment017-primary-sham-'
            b'causal-followup-aggregate"}}\n',
        ),
    ],
)
def test_production_package_anchor_outcome_artifacts_are_rejected(
    synthetic_case: SyntheticCase,
    path: str,
    raw: bytes,
) -> None:
    synthetic_case.add_support(path, raw)
    with pytest.raises(
        builder.G0BuildError,
        match="private or production|production outcome/custody",
    ):
        synthetic_case.build()
    _assert_no_controls(synthetic_case.repository)


def test_all_expanded_outcome_and_custody_schemas_are_nonoverridable(
    synthetic_case: SyntheticCase,
) -> None:
    required = {
        "waferqeq.experiment017-exact-masked-result",
        "waferqeq.experiment017-exact-masked-gate-receipt",
        "waferqeq.experiment017-exact-masked-gate-audit",
        "waferqeq.experiment017-exact-masked-independent-certificate",
        "waferqeq.experiment017-exact-masked-certified-sequence",
        "waferqeq.experiment017-primary-sham-causal-replay-selection",
        "waferqeq.experiment017-primary-sham-outcome-aggregate",
        "waferqeq.experiment017-primary-sham-outcome-shard",
        "waferqeq.experiment017-primary-sham-replay-comparison",
    }
    assert required <= builder.FORBIDDEN_ARTIFACT_SCHEMAS
    raw = builder.canonical_json_bytes(
        {"nested_artifacts": [{"schema": schema} for schema in sorted(required)]},
        trailing_lf=True,
    )
    synthetic_case.add_support("reviewed/forbidden-artifacts.json", raw)
    with pytest.raises(builder.G0BuildError, match="production outcome/custody"):
        synthetic_case.build()
    _assert_no_controls(synthetic_case.repository)


def test_ignored_and_transforming_sources_are_rejected(
    synthetic_case: SyntheticCase,
) -> None:
    _write(synthetic_case.repository / ".gitignore", b"runner/source-001.txt\n")
    with pytest.raises(builder.G0BuildError, match="ignored"):
        synthetic_case.build()

    second = SyntheticCase.create(synthetic_case.repository.parent / "second")
    _write(second.repository / ".gitattributes", b"* text\n")
    entry = next(item for item in second.entries if item["path"] == ".gitattributes")
    raw = (second.repository / ".gitattributes").read_bytes()
    entry["byte_count"] = len(raw)
    entry["sha256"] = builder.sha256_bytes(raw)
    second.write_inventory()
    with pytest.raises(builder.G0BuildError, match=r"\* -text|attributes"):
        second.build()


def test_outside_root_and_symlink_sources_are_rejected(
    synthetic_case: SyntheticCase,
    tmp_path: Path,
) -> None:
    synthetic_case.entries[0]["path"] = "../escape.txt"
    synthetic_case.write_inventory()
    with pytest.raises(builder.G0BuildError, match="canonical|repository-relative"):
        synthetic_case.build()

    second = SyntheticCase.create(tmp_path / "symlink")
    target = second.repository / "runner/source-001.txt"
    link = second.repository / "runner/source-link.txt"
    try:
        link.symlink_to(target)
    except OSError:
        pytest.skip("symlink creation is unavailable on this host")
    second.entries.append(
        {
            **next(item for item in second.entries if item["path"] == "README.md"),
            "path": "runner/source-link.txt",
            "role": "symlink-support",
        }
    )
    second.entries.sort(key=lambda item: item["path"].encode("utf-8"))
    second.write_inventory()
    with pytest.raises(builder.G0BuildError, match="symlink|reparse"):
        second.build()


def test_source_read_race_fails_without_writing_controls(
    synthetic_case: SyntheticCase,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    original = builder._read_regular_bytes
    mutated = False

    def racing_read(path: Path) -> bytes:
        nonlocal mutated
        raw = original(path)
        if path.name == "source-001.txt" and not mutated:
            mutated = True
            path.write_bytes(raw + b"raced\n")
        return raw

    monkeypatch.setattr(builder, "_read_regular_bytes", racing_read)
    with pytest.raises(builder.G0BuildError, match="changed while being read"):
        synthetic_case.build()
    _assert_no_controls(synthetic_case.repository)


def test_allowlist_is_exact_explicit_inventory_plus_three_controls(
    synthetic_case: SyntheticCase,
) -> None:
    packet = synthetic_case.build()
    observed = packet.files[builder.ALLOWLIST_PATH].decode("utf-8").splitlines()
    expected = sorted(
        {
            *(entry["path"] for entry in synthetic_case.entries),
            *builder.CONTROL_PATHS,
        },
        key=lambda item: item.encode("utf-8"),
    )
    assert observed == expected
    assert all(path not in observed for path in builder.ANCHOR_PATHS)
    assert builder.PACKAGE_RECEIPT_PATH not in observed


def test_inventory_source_bytes_and_roles_flow_exactly_into_manifest(
    synthetic_case: SyntheticCase,
) -> None:
    packet = synthetic_case.build()
    manifest = json.loads(packet.files[builder.CLOSURE_MANIFEST_PATH])
    inventory_by_path = {entry["path"]: entry for entry in synthetic_case.entries}
    for closure in manifest["closures"]:
        assert [member["ordinal"] for member in closure["members"]] == list(
            range(1, closure["file_count"] + 1)
        )
        assert [member["path"] for member in closure["members"]] == sorted(
            member["path"] for member in closure["members"]
        )
        for member in closure["members"]:
            source = inventory_by_path[member["path"]]
            assert member["role"] == source["role"]
            assert member["git_mode"] == source["git_mode"]
            assert member["byte_count"] == source["byte_count"]
            assert member["sha256"] == source["sha256"]


def test_pending_packet_fails_production_audit_until_owner_approval(
    synthetic_case: SyntheticCase,
) -> None:
    packet = synthetic_case.build(authorize_repository_mutation=True)
    builder.write_control_packet(
        packet,
        synthetic_case.repository,
        repository_audit=True,
    )
    with pytest.raises(auditor.AuditError, match="owner-approved"):
        auditor.audit(
            synthetic_case.repository,
            mode="prestage",
            require_approved=True,
        )
    assert (
        auditor.audit(
            synthetic_case.repository,
            mode="prestage",
            require_approved=False,
        )["status"]
        == "pass"
    )
