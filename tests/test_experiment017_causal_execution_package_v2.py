from __future__ import annotations

from dataclasses import asdict, dataclass
import hashlib
import json
import os
from pathlib import Path
import subprocess
from typing import Any

import pytest

from tools import verify_experiment017_causal_execution_package_v2 as package


GATE_RECORD = {
    "cache_key": "canonical-masked-gate-request-sha256-v1",
    "candidate_solve_cap": (
        "first-unseen-request-is-bound-and-rejected-at-exact-cap-v1"
    ),
    "event_policy": "one-contiguous-event-per-admitted-call-v1",
    "fixed_tree_solver": (
        "waferqeq_compiler.lexicographic_fixed_tree."
        "solve_fixed_tree_lexicographic_exhaustive"
    ),
    "objective_replay": ("waferqeq_compiler.a2_objective.evaluate_a2_objective"),
    "schema": "waferqeq.experiment017-exact-masked-independent-gate-identity",
    "version": 1,
}


def _write(root: Path, relative: str, raw: bytes) -> None:
    path = root / Path(relative)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(raw)


def _canonical(value: object, *, trailing_lf: bool = True) -> bytes:
    raw = package.canonical_json_bytes(value)
    return raw + b"\n" if trailing_lf else raw


def _envelope(record: dict[str, Any]) -> bytes:
    return _canonical(
        {
            "record": record,
            "record_sha256": package.sha256_record(record),
            "record_sha256_scope": package.RECORD_SHA256_SCOPE,
        }
    )


def _git(
    root: Path, *arguments: str, check: bool = True
) -> subprocess.CompletedProcess:
    environment = os.environ.copy()
    environment.update(
        {
            "GIT_AUTHOR_DATE": "2026-07-28T00:00:00Z",
            "GIT_COMMITTER_DATE": "2026-07-28T00:00:00Z",
        }
    )
    return subprocess.run(
        ("git", "-C", str(root), *arguments),
        check=check,
        capture_output=True,
        env=environment,
        text=True,
    )


def _git_stdout(root: Path, *arguments: str) -> str:
    return _git(root, *arguments).stdout.strip()


def _sha256_git_supported(tmp_path: Path) -> bool:
    probe = tmp_path / "sha256-probe"
    completed = subprocess.run(
        ("git", "init", "--object-format=sha256", str(probe)),
        check=False,
        capture_output=True,
        text=True,
    )
    return completed.returncode == 0


def _runtime_environment() -> dict[str, Any]:
    body = {
        "deterministic_process_environment": dict(package.REQUIRED_PROCESS_ENVIRONMENT),
        "deterministic_solver_options": dict(package.DETERMINISTIC_SOLVER_OPTIONS),
        **package._current_runtime_scalar_identity(),
        "version": 2,
    }
    return {**body, "environment_sha256": package.sha256_record(body)}


def _closure(
    root: Path,
    identifier: str,
    paths: set[str],
) -> dict[str, Any]:
    role_by_path: dict[str, str] = {}
    if identifier == package.PHASE3_CLOSURE_ID:
        role_by_path = {path: role for role, path in package.PHASE3_COMPONENTS}
    elif identifier == package.PORTFOLIO_CLOSURE_ID:
        role_by_path = {path: role for role, path in package.PORTFOLIO_COMPONENTS}
    members = [
        {
            "byte_count": len((root / Path(path)).read_bytes()),
            "git_mode": "100644",
            "ordinal": index,
            "path": path,
            "role": role_by_path.get(path, f"{identifier}-member-{index:03d}"),
            "sha256": package.sha256_bytes((root / Path(path)).read_bytes()),
        }
        for index, path in enumerate(sorted(paths), start=1)
    ]
    inventory = package.sha256_bytes(package.canonical_json_bytes(members))
    body = {
        "authority_sha256_scope": package.CLOSURE_AUTHORITY_SHA256_SCOPE,
        "file_count": len(members),
        "id": identifier,
        "member_inventory_sha256": inventory,
        "members": members,
    }
    return {**body, "authority_sha256": package.sha256_record(body)}


def _source_inventory_bytes(
    closures: list[dict[str, Any]],
    classifications: list[dict[str, Any]],
) -> bytes:
    classification_by_path = {
        member["path"]: classification["id"]
        for classification in classifications
        for member in classification["members"]
    }
    entries = [
        {
            "byte_count": member["byte_count"],
            "classification": classification_by_path[member["path"]],
            "functional_closure": (
                None if closure["id"] == package.SUPPORT_CLOSURE_ID else closure["id"]
            ),
            "git_mode": member["git_mode"],
            "path": member["path"],
            "role": member["role"],
            "sha256": member["sha256"],
        }
        for closure in closures
        for member in closure["members"]
    ]
    entries.sort(key=lambda item: item["path"].encode("utf-8"))
    return _canonical(
        {
            "entries": entries,
            "schema": package.SOURCE_INVENTORY_SCHEMA,
            "version": 1,
        }
    )


def _refresh_source_boundary(
    policy: dict[str, Any],
    manifest: dict[str, Any],
    plan_bytes: bytes,
) -> None:
    source_counts = {
        classification["id"]: len(classification["members"])
        for classification in policy["classifications"]
        if classification["id"] != "source-custody-controls"
    }
    source_file_count = sum(source_counts.values())
    inventory_raw = _source_inventory_bytes(
        manifest["closures"],
        policy["classifications"],
    )
    policy["source_release_boundary"] = {
        "claim_boundary": package.SOURCE_BOUNDARY_CLAIM,
        "classification_counts": source_counts,
        "file_count": source_file_count,
        "functional_file_count": 85,
        "inventory_sha256": package.sha256_bytes(inventory_raw),
        "inventory_sha256_scope": package.SOURCE_INVENTORY_SHA256_SCOPE,
        "legal_clearance_claimed": False,
        "mandatory_support_paths": list(package.MANDATORY_BOUNDARY_SUPPORT_PATHS),
        "minimum_boundary_file_count": package.MINIMUM_BOUNDARY_FILE_COUNT,
        "minimum_scientific_dependency_file_count": (
            package.MINIMUM_SCIENTIFIC_DEPENDENCY_FILE_COUNT
        ),
        "protocol_builder_is_nonfunctional_support": True,
        "public_release_policy_satisfied": True,
        "release_scope": package.SOURCE_BOUNDARY_RELEASE_SCOPE,
        "runner_plan_sha256": package.sha256_bytes(plan_bytes),
        "runner_plan_sha256_scope": package.RUNNER_PLAN_SHA256_SCOPE,
        "schema": package.SOURCE_BOUNDARY_SCHEMA,
        "status": "verified-public-policy-source-candidate",
        "support_file_count": source_file_count - 85,
        "version": 1,
        "visibility": "public",
    }


@dataclass
class SyntheticRepository:
    root: Path
    layout: package.ExecutionPackageLayout
    plan_bytes: bytes
    c0_oid: str
    object_format: str

    def candidate(self) -> bytes:
        return package.candidate_receipt_bytes(
            layout=self.layout,
            plan_provider=lambda: self.plan_bytes,
        )

    def commit_c1(
        self,
        receipt_raw: bytes,
        *,
        extra_path: str | None = None,
    ) -> str:
        _write(self.root, self.layout.receipt_relative_path, receipt_raw)
        paths = [self.layout.receipt_relative_path]
        if extra_path is not None:
            _write(self.root, extra_path, b"unexpected C1 content\n")
            paths.append(extra_path)
        _git(self.root, "add", "--", *paths)
        _git(
            self.root,
            "-c",
            "user.name=WaferQEq Fixture",
            "-c",
            "user.email=fixture@example.invalid",
            "commit",
            "-m",
            "C1 package receipt",
        )
        return _git_stdout(self.root, "rev-parse", "HEAD")

    def anchor_summary(
        self,
        receipt_raw: bytes,
        c1_oid: str,
        **changes: object,
    ) -> dict[str, Any]:
        receipt = json.loads(receipt_raw)
        external_verifier = dict(self.layout.phase3_components)[
            "external-anchor-verifier"
        ]
        summary: dict[str, Any] = {
            "anchor_file_sha256": "a" * 64,
            "anchor_record_sha256": "b" * 64,
            "c0_commit_oid": self.c0_oid,
            "c1_commit_oid": c1_oid,
            "checks": dict(package.EXTERNAL_ANCHOR_CHECKS),
            "external_verifier_source_sha256": package.sha256_bytes(
                (self.root / Path(external_verifier)).read_bytes()
            ),
            "github_repository_url": "https://github.com/example/wafer-qeq.git",
            "github_tag_ref": package.TAG_PREFIX + package.sha256_bytes(receipt_raw),
            "package_receipt_file_sha256": package.sha256_bytes(receipt_raw),
            "package_receipt_record_sha256": receipt["record_sha256"],
            "schema": package.EXTERNAL_ANCHOR_VERIFICATION_SCHEMA,
            "status": package.EXTERNAL_ANCHOR_VERIFICATION_STATUS,
            "version": package.VERSION,
        }
        summary.update(changes)
        return summary


def _build_repository(
    tmp_path: Path,
    *,
    object_format: str = "sha1",
    add_private_path: bool = False,
    add_credential_path: bool = False,
    nonroot_c0: bool = False,
    wrong_runner_closure: bool = False,
    overlapping_support_closure: bool = False,
    include_public_release_metadata: bool = True,
    public_release_state: str = "approved",
) -> SyntheticRepository:
    root = tmp_path / f"repository-{object_format}"
    init = ["init"]
    if object_format == "sha256":
        init.append("--object-format=sha256")
    init.append(str(root))
    subprocess.run(("git", *init), check=True, capture_output=True)

    layout = package.ExecutionPackageLayout(
        root=root,
        receipt_relative_path=package.PACKAGE_RECEIPT_RELATIVE_PATH,
        external_anchor_relative_path=package.EXTERNAL_ANCHOR_RELATIVE_PATH,
        protocol_relative_path=package.PROTOCOL_RELATIVE_PATH,
        protocol_file_sha256="0" * 64,
        protocol_sha256="0" * 64,
        protocol_receipt_relative_path=package.PROTOCOL_RECEIPT_RELATIVE_PATH,
        protocol_receipt_file_sha256="0" * 64,
        protocol_receipt_record_sha256="0" * 64,
        preflight_relative_path=package.PREFLIGHT_RELATIVE_PATH,
        disclosure_relative_path=package.DISCLOSURE_RELATIVE_PATH,
        disclosure_file_sha256="0" * 64,
        disclosure_record_sha256="0" * 64,
        runner_relative_path=package.RUNNER_RELATIVE_PATH,
        allowlist_relative_path=package.ALLOWLIST_RELATIVE_PATH,
        policy_relative_path=package.POLICY_RELATIVE_PATH,
        closure_manifest_relative_path=package.CLOSURE_MANIFEST_RELATIVE_PATH,
        expected_runner_source_file_count=66,
        expected_preflight_source_file_count=65,
        phase3_components=package.PHASE3_COMPONENTS,
        portfolio_components=package.PORTFOLIO_COMPONENTS,
        outcome_scan_roots=package.OUTCOME_SCAN_ROOTS,
        outcome_schema_scan_roots=package.OUTCOME_SCHEMA_SCAN_ROOTS,
    )

    _write(root, ".gitattributes", b"* -text\n")
    for role, path in layout.phase3_components:
        _write(root, path, f"# synthetic Phase-3 role: {role}\n".encode())
    for role, path in layout.portfolio_components:
        _write(root, path, f"synthetic sealed portfolio role: {role}\n".encode())
    _write(root, layout.runner_relative_path, b"# synthetic outcome-free runner\n")
    synthetic_runner_paths = {
        f"synthetic/runner-source-{ordinal:03d}.py" for ordinal in range(1, 60)
    } | set(package.PREREGISTRATION_CORRECTION_PATHS)
    for path in synthetic_runner_paths:
        if path.endswith("/correction.json"):
            raw = _canonical({"schema": "synthetic-correction", "version": 1})
        elif path.endswith("/README.md"):
            raw = b"# Synthetic preregistration correction\n"
        else:
            raw = f"# synthetic runner dependency: {path}\n".encode()
        _write(root, path, raw)
    _write(
        root,
        package.MANDATORY_PROTOCOL_BUILDER_PATH,
        b"# synthetic nonfunctional protocol builder\n",
    )
    for path in package.MANDATORY_BOUNDARY_SUPPORT_PATHS:
        if path in {
            ".gitattributes",
            package.MANDATORY_PROTOCOL_BUILDER_PATH,
            package.MANDATORY_RUNNER_PLAN_PATH,
        }:
            continue
        if path in package.MANDATORY_PACKAGE_MARKER_PATHS:
            raw = b""
        elif path == package.MANDATORY_VALIDATION_LOCK_PATH:
            raw = b"pytest==9.1.1\n"
        else:
            raw = b"# Synthetic mandatory self-audit support\n"
        _write(root, path, raw)
    if include_public_release_metadata:
        _write(root, "LICENSE", b"Synthetic project license for fixture use.\n")
        blockers = (
            []
            if public_release_state in package.PUBLIC_RELEASE_STATES
            else [
                {
                    "id": "synthetic-open-release-blocker",
                    "status": "open",
                    "summary": "synthetic unresolved fixture blocker",
                }
            ]
        )
        _write(
            root,
            package.THIRD_PARTY_PATH,
            _canonical(
                {
                    "audit_date_utc": "2026-07-28",
                    "project_license": {
                        "cleared_for_external_distribution": True,
                        "path": "LICENSE",
                        "status": "selected",
                    },
                    "release_blockers": blockers,
                    "release_state": public_release_state,
                    "restricted_artifacts": [],
                    "schema": "waferqeq.third-party-release-inventory",
                    "schema_version": 2,
                    "source_reviews": [],
                    "third_party_components": [],
                }
            ),
        )

    disclosure_record = {
        "claim_boundary": {"raw_receipts_private": True},
        "schema": package.DISCLOSURE_SCHEMA,
        "status": package.DISCLOSURE_STATUS,
        "version": 1,
    }
    disclosure_raw = _envelope(disclosure_record)
    _write(root, layout.disclosure_relative_path, disclosure_raw)

    protocol_record = {
        "designs": {"fixture": "outcome-free"},
        "schema": package.PROTOCOL_SCHEMA,
        "status": package.PROTOCOL_STATUS,
        "version": 2,
    }
    protocol_raw = _canonical(
        {
            "protocol": protocol_record,
            "protocol_sha256": package.sha256_record(protocol_record),
            "protocol_sha256_scope": package.PROTOCOL_SHA256_SCOPE,
        }
    )
    _write(root, layout.protocol_relative_path, protocol_raw)

    protocol_receipt_record = {
        "protocol_file_sha256": package.sha256_bytes(protocol_raw),
        "protocol_sha256": package.sha256_record(protocol_record),
        "schema": package.PROTOCOL_RECEIPT_SCHEMA,
        "status": package.PROTOCOL_RECEIPT_STATUS,
        "version": 2,
    }
    protocol_receipt_raw = _envelope(protocol_receipt_record)
    _write(root, layout.protocol_receipt_relative_path, protocol_receipt_raw)

    layout = package.ExecutionPackageLayout(
        **{
            **asdict(layout),
            "protocol_file_sha256": package.sha256_bytes(protocol_raw),
            "protocol_sha256": package.sha256_record(protocol_record),
            "protocol_receipt_file_sha256": package.sha256_bytes(protocol_receipt_raw),
            "protocol_receipt_record_sha256": package.sha256_record(
                protocol_receipt_record
            ),
            "disclosure_file_sha256": package.sha256_bytes(disclosure_raw),
            "disclosure_record_sha256": package.sha256_record(disclosure_record),
        }
    )

    preflight_source_paths = {
        layout.disclosure_relative_path,
        layout.protocol_receipt_relative_path,
        layout.protocol_relative_path,
        layout.runner_relative_path,
        *synthetic_runner_paths,
    }
    preflight_files = [
        {
            "byte_count": len((root / Path(path)).read_bytes()),
            "path": path,
            "sha256": package.sha256_bytes((root / Path(path)).read_bytes()),
        }
        for path in sorted(preflight_source_paths)
    ]
    source_body = {
        "files": preflight_files,
        "schema": ("waferqeq.experiment017-masked-execution-preflight-source-binding"),
        "version": 2,
    }
    preflight_source = {
        "file_count": len(preflight_files),
        "files": preflight_files,
        "primary_execution_source_file_count": len(preflight_files),
        "primary_execution_source_path_set_sha256": package.sha256_record(
            sorted(preflight_source_paths)
        ),
        "schema": source_body["schema"],
        "source_binding_sha256": package.sha256_record(source_body),
        "source_binding_sha256_scope": (
            "sha256-of-canonical-ascii-json-of-files-schema-and-version-v2"
        ),
        "version": 2,
    }
    preflight_census = {
        "certifier_invocation_count": 0,
        "frozen_masked_outcome_count": 0,
        "gate_evaluation_count": 0,
        "gate_instantiation_count": 0,
        "masked_producer_invocation_count": 0,
        "solver_invocation_count": 0,
    }
    preflight_record = {
        "adapter": {"cell_count": 1120},
        "campaign_a_custody": {"synthetic": True},
        "checks": {"outcome_free": True},
        "execution_census": preflight_census,
        "gate_identity": {
            "record": GATE_RECORD,
            "sha256": package.sha256_record(GATE_RECORD),
            "sha256_scope": (
                "sha256-of-canonical-ascii-json-of-gate-identity-record-v1"
            ),
        },
        "masked_plan_sha256": package.MASKED_PLAN_SHA256,
        "nonclaims": {"scientific_result_established": False},
        "protocol": {"sha256": layout.protocol_sha256},
        "schema": package.PREFLIGHT_SCHEMA,
        "source_binding": preflight_source,
        "status": package.PREFLIGHT_STATUS,
        "version": 2,
    }
    preflight_raw = _envelope(preflight_record)
    _write(root, layout.preflight_relative_path, preflight_raw)

    runner_paths = preflight_source_paths | {layout.preflight_relative_path}
    runner_files = [
        {
            "byte_count": len((root / Path(path)).read_bytes()),
            "path": path,
            "sha256": package.sha256_bytes((root / Path(path)).read_bytes()),
        }
        for path in sorted(runner_paths)
    ]
    environment = _runtime_environment()
    closure_payload = {
        "files": runner_files,
        "runtime_environment": environment,
    }
    runner_closure = {
        "closure_sha256": package.sha256_record(closure_payload),
        "closure_sha256_scope": package.RUNNER_CLOSURE_SHA256_SCOPE,
        "file_count": len(runner_files),
        "files": runner_files,
        "runtime_environment": environment,
    }
    readiness = {
        "execution_census": preflight_census,
        "gate_identity_sha256": package.MASKED_GATE_IDENTITY_SHA256,
        "outcomes_observed": False,
        "receipt_file_sha256": package.sha256_bytes(preflight_raw),
        "record_sha256": package.sha256_record(preflight_record),
        "source_binding_sha256": preflight_source["source_binding_sha256"],
        "status": package.MASKED_READINESS_STATUS,
        "validated_spec_template_count": 1120,
    }
    plan = {
        "claim_boundary": dict(package.RUNNER_CLAIM_BOUNDARY),
        "execution_modes": list(package.EXPECTED_DESIGNS),
        "execution_source_closure": runner_closure,
        "masked_execution_readiness": readiness,
        "pair_custody": dict(package.RUNNER_PAIR_CUSTODY),
        "protocol_file_sha256": layout.protocol_file_sha256,
        "protocol_sha256": layout.protocol_sha256,
        "status": "causal-followup-dry-plan-verified",
    }
    plan_bytes = _canonical(plan)
    _write(root, package.MANDATORY_RUNNER_PLAN_PATH, plan_bytes)

    phase3_paths = {path for _role, path in layout.phase3_components}
    portfolio_paths = {path for _role, path in layout.portfolio_components}
    closure_runner_paths = set(runner_paths)
    if wrong_runner_closure:
        closure_runner_paths.remove(layout.preflight_relative_path)
    support_paths = set(package.MANDATORY_BOUNDARY_SUPPORT_PATHS)
    if include_public_release_metadata:
        support_paths.update({"LICENSE", package.THIRD_PARTY_PATH})
    if overlapping_support_closure:
        support_paths.add(layout.runner_relative_path)
    closures = [
        _closure(root, package.RUNNER_CLOSURE_ID, closure_runner_paths),
        _closure(root, package.SUPPORT_CLOSURE_ID, support_paths),
        _closure(root, package.PHASE3_CLOSURE_ID, phase3_paths),
        _closure(root, package.PORTFOLIO_CLOSURE_ID, portfolio_paths),
    ]
    closures.sort(key=lambda item: item["id"])
    manifest = {
        "closures": closures,
        "schema": package.CLOSURE_SCHEMA,
        "version": 1,
    }
    manifest_raw = _canonical(manifest)
    _write(root, layout.closure_manifest_relative_path, manifest_raw)

    paths = {
        *support_paths,
        layout.allowlist_relative_path,
        layout.policy_relative_path,
        layout.closure_manifest_relative_path,
        *runner_paths,
        *phase3_paths,
        *portfolio_paths,
    }
    if add_private_path:
        private = next(iter(package.KNOWN_PRIVACY_BEARING_C0_PATHS))
        _write(root, private, b"private historical fixture\n")
        paths.add(private)
    if add_credential_path:
        credential = "release-secret.pem"
        _write(root, credential, b"synthetic credential fixture\n")
        paths.add(credential)
    allowlist_raw = ("\n".join(sorted(paths)) + "\n").encode()
    _write(root, layout.allowlist_relative_path, allowlist_raw)

    headers = [
        {
            "authority_sha256": item["authority_sha256"],
            "file_count": item["file_count"],
            "id": item["id"],
        }
        for item in closures
    ]
    control_paths = {
        layout.allowlist_relative_path,
        layout.policy_relative_path,
        layout.closure_manifest_relative_path,
    }
    classification_groups = {
        "functional-source": set(runner_paths) | phase3_paths,
        "sealed-portfolio-evidence": portfolio_paths,
        "source-custody-controls": control_paths,
    }
    for path, allowed in package.MANDATORY_BOUNDARY_SUPPORT_CLASSIFICATIONS.items():
        identifier = (
            "source-custody-tool"
            if path == package.MANDATORY_PROTOCOL_BUILDER_PATH
            else sorted(allowed)[0]
        )
        classification_groups.setdefault(identifier, set()).add(path)
    extra_paths = set(paths) - set().union(*classification_groups.values())
    if extra_paths:
        classification_groups["release-metadata"] = extra_paths
    classifications = [
        {
            "id": identifier,
            "members": [
                {"git_mode": "100644", "path": path}
                for path in sorted(members, key=lambda item: item.encode("utf-8"))
            ],
        }
        for identifier, members in sorted(classification_groups.items())
    ]
    policy = {
        "allowlist": {
            "entry_count": len(paths),
            "path": layout.allowlist_relative_path,
            "sha256": package.sha256_bytes(allowlist_raw),
        },
        "classifications": classifications,
        "prohibited": {"category_ids": [], "path_rules": []},
        "required_closure_manifests": [
            {
                "path": layout.closure_manifest_relative_path,
                "sha256": package.sha256_bytes(manifest_raw),
            }
        ],
        "required_closures": headers,
        "review": {
            "decision": "approved",
            "reviewed_at_utc": "2026-07-28T00:00:00Z",
            "reviewer_identity": "synthetic-test-owner",
            "target": _canonical(
                {
                    "release_scope": package.SOURCE_BOUNDARY_RELEASE_SCOPE,
                    "repository": "synthetic-owner/wafer-qeq",
                    "visibility": "public",
                },
                trailing_lf=False,
            ).decode("ascii"),
        },
        "schema": package.POLICY_SCHEMA,
        "status": "approved",
        "version": 1,
    }
    _refresh_source_boundary(policy, manifest, plan_bytes)
    _write(root, layout.policy_relative_path, _canonical(policy))

    if nonroot_c0:
        _write(root, "parent.txt", b"synthetic parent\n")
        _git(root, "add", "--", "parent.txt")
        _git(
            root,
            "-c",
            "user.name=WaferQEq Fixture",
            "-c",
            "user.email=fixture@example.invalid",
            "commit",
            "-m",
            "synthetic parent",
        )
        (root / "parent.txt").unlink()
        _git(root, "add", "--all")
    else:
        _git(root, "add", "--all")
    _git(
        root,
        "-c",
        "user.name=WaferQEq Fixture",
        "-c",
        "user.email=fixture@example.invalid",
        "commit",
        "-m",
        "C0 source",
    )
    c0_oid = _git_stdout(root, "rev-parse", "HEAD")
    return SyntheticRepository(root, layout, plan_bytes, c0_oid, object_format)


def _amend_c0(fixture: SyntheticRepository) -> None:
    _git(fixture.root, "add", "--all")
    _git(
        fixture.root,
        "-c",
        "user.name=WaferQEq Fixture",
        "-c",
        "user.email=fixture@example.invalid",
        "commit",
        "--amend",
        "--no-edit",
    )
    fixture.c0_oid = _git_stdout(fixture.root, "rev-parse", "HEAD")


def _replace_plan(fixture: SyntheticRepository, plan: dict[str, Any]) -> None:
    fixture.plan_bytes = _canonical(plan)
    _write(fixture.root, package.MANDATORY_RUNNER_PLAN_PATH, fixture.plan_bytes)

    manifest_path = fixture.root / Path(fixture.layout.closure_manifest_relative_path)
    manifest = json.loads(manifest_path.read_bytes())
    support = next(
        closure
        for closure in manifest["closures"]
        if closure["id"] == package.SUPPORT_CLOSURE_ID
    )
    support_paths = {member["path"] for member in support["members"]}
    replacement = _closure(fixture.root, package.SUPPORT_CLOSURE_ID, support_paths)
    manifest["closures"] = sorted(
        (
            replacement if closure["id"] == package.SUPPORT_CLOSURE_ID else closure
            for closure in manifest["closures"]
        ),
        key=lambda closure: closure["id"],
    )
    manifest_raw = _canonical(manifest)
    manifest_path.write_bytes(manifest_raw)

    policy_path = fixture.root / Path(fixture.layout.policy_relative_path)
    policy = json.loads(policy_path.read_bytes())
    policy["required_closure_manifests"] = [
        {
            "path": fixture.layout.closure_manifest_relative_path,
            "sha256": package.sha256_bytes(manifest_raw),
        }
    ]
    policy["required_closures"] = [
        {
            "authority_sha256": closure["authority_sha256"],
            "file_count": closure["file_count"],
            "id": closure["id"],
        }
        for closure in manifest["closures"]
    ]
    _refresh_source_boundary(policy, manifest, fixture.plan_bytes)
    policy_path.write_bytes(_canonical(policy))
    _amend_c0(fixture)


def _rehash_runtime_closure(plan: dict[str, Any]) -> None:
    closure = plan["execution_source_closure"]
    environment = closure["runtime_environment"]
    environment_body = dict(environment)
    environment_body.pop("environment_sha256")
    environment["environment_sha256"] = package.sha256_record(environment_body)
    closure["closure_sha256"] = package.sha256_record(
        {
            "files": closure["files"],
            "runtime_environment": environment,
        }
    )


@pytest.mark.parametrize("object_format", ["sha1", "sha256"])
def test_candidate_is_deterministic_and_binds_exact_c0_contract(
    tmp_path: Path,
    object_format: str,
) -> None:
    if object_format == "sha256" and not _sha256_git_supported(tmp_path):
        pytest.skip("Git SHA-256 repositories are unsupported")
    fixture = _build_repository(tmp_path, object_format=object_format)
    first = fixture.candidate()
    second = fixture.candidate()
    assert first == second
    assert first.endswith(b"\n") and not first.endswith(b"\n\n")
    envelope = json.loads(first)
    assert set(envelope) == {
        "record",
        "record_sha256",
        "record_sha256_scope",
    }
    record = envelope["record"]
    assert set(record) == set(package.PACKAGE_RECORD_KEYS)
    assert set(record["c0_source_commit"]) == set(package.C0_BINDING_KEYS)
    assert set(record["source_custody"]) == set(package.SOURCE_CUSTODY_KEYS)
    assert set(record["campaign_a_administrative_custody_disclosure"]) == set(
        package.DISCLOSURE_BINDING_KEYS
    )
    assert set(record["protocol_m_preflight_receipt"]) == set(
        package.PREFLIGHT_PROJECTION_KEYS
    )
    assert record["c0_source_commit"] == {
        "commit_oid": fixture.c0_oid,
        "git_object_format": object_format,
        "parent_count": 0,
        "root_commit": True,
        "tree_oid": _git_stdout(fixture.root, "rev-parse", "HEAD^{tree}"),
    }
    binding = record["package_source_binding"]
    assert binding["phase3_file_count"] == 14
    assert binding["portfolio_file_count"] == 5
    assert binding["runner_execution_source_closure_file_count"] == 66
    assert binding["functional_union_file_count"] == 85
    assert fixture.layout.receipt_relative_path not in {
        item["path"] for item in binding["phase3_files"]
    }


def test_candidate_derives_plan_and_preflight_hashes_without_pins(
    tmp_path: Path,
) -> None:
    fixture = _build_repository(tmp_path)
    record = json.loads(fixture.candidate())["record"]
    assert record["runner"]["dry_plan_sha256"] == package.sha256_bytes(
        fixture.plan_bytes
    )
    preflight_raw = (
        fixture.root / Path(fixture.layout.preflight_relative_path)
    ).read_bytes()
    assert record["protocol_m_preflight_receipt"]["file_sha256"] == (
        package.sha256_bytes(preflight_raw)
    )
    source = Path(package.__file__).read_text(encoding="utf-8")
    assert package.sha256_bytes(fixture.plan_bytes) not in source
    assert package.sha256_bytes(preflight_raw) not in source


@pytest.mark.parametrize("object_format", ["sha1", "sha256"])
def test_retained_c1_receipt_and_external_anchor_emit_exact_campaign_contract(
    tmp_path: Path,
    object_format: str,
) -> None:
    if object_format == "sha256" and not _sha256_git_supported(tmp_path):
        pytest.skip("Git SHA-256 repositories are unsupported")
    fixture = _build_repository(tmp_path, object_format=object_format)
    receipt = fixture.candidate()
    c1_oid = fixture.commit_c1(receipt)
    summary = fixture.anchor_summary(receipt, c1_oid)
    result = package.verify_receipt(
        fixture.layout.receipt_path,
        layout=fixture.layout,
        plan_provider=lambda: fixture.plan_bytes,
        anchor_provider=lambda: summary,
    )
    assert set(result) == {
        "checks",
        "environment_sha256",
        "external_anchor_file_sha256",
        "external_anchor_record_sha256",
        "external_anchor_verifier_source_sha256",
        "external_github_repository_url",
        "external_github_tag_ref",
        "c0_source_commit_oid",
        "c1_receipt_commit_oid",
        "git_object_format",
        "mint_census_sha256",
        "phase3_source_binding_sha256",
        "receipt_file_sha256",
        "record_sha256",
        "runner_dry_plan_sha256",
        "runner_execution_source_closure_file_count",
        "runner_execution_source_closure_sha256",
        "schema",
        "status",
        "verifier_source_sha256",
        "version",
    }
    assert result["checks"] == package.VERIFICATION_CHECKS
    assert result["c0_source_commit_oid"] == fixture.c0_oid
    assert result["c1_receipt_commit_oid"] == c1_oid
    assert result["git_object_format"] == object_format
    assert (
        len(result["c0_source_commit_oid"])
        == package.OBJECT_FORMAT_LENGTHS[object_format]
    )
    assert (
        len(result["c1_receipt_commit_oid"])
        == package.OBJECT_FORMAT_LENGTHS[object_format]
    )
    assert result["external_github_tag_ref"] == (
        package.TAG_PREFIX + package.sha256_bytes(receipt)
    )
    assert result["version"] == 2


@pytest.mark.parametrize(
    ("field", "replacement"),
    [
        ("c0_commit_oid", "c" * 40),
        ("c1_commit_oid", "d" * 40),
        ("github_tag_ref", "refs/tags/unbound"),
        ("package_receipt_file_sha256", "e" * 64),
        ("package_receipt_record_sha256", "f" * 64),
        ("external_verifier_source_sha256", "0" * 64),
        ("github_repository_url", "https://example.com/not-github.git"),
    ],
)
def test_external_anchor_cross_binding_mutations_fail_closed(
    tmp_path: Path,
    field: str,
    replacement: str,
) -> None:
    fixture = _build_repository(tmp_path)
    receipt = fixture.candidate()
    c1_oid = fixture.commit_c1(receipt)
    summary = fixture.anchor_summary(receipt, c1_oid, **{field: replacement})
    with pytest.raises(package.CausalExecutionPackageV2Error):
        package.verify_receipt(
            fixture.layout.receipt_path,
            layout=fixture.layout,
            plan_provider=lambda: fixture.plan_bytes,
            anchor_provider=lambda: summary,
        )


def test_external_anchor_check_denominator_is_exact(tmp_path: Path) -> None:
    fixture = _build_repository(tmp_path)
    receipt = fixture.candidate()
    c1_oid = fixture.commit_c1(receipt)
    checks = dict(package.EXTERNAL_ANCHOR_CHECKS)
    checks["unknown"] = True
    summary = fixture.anchor_summary(receipt, c1_oid, checks=checks)
    with pytest.raises(
        package.CausalExecutionPackageV2Error,
        match="exact key set",
    ):
        package.verify_receipt(
            fixture.layout.receipt_path,
            layout=fixture.layout,
            plan_provider=lambda: fixture.plan_bytes,
            anchor_provider=lambda: summary,
        )


def test_self_hash_mutation_fails_before_anchor_provider(tmp_path: Path) -> None:
    fixture = _build_repository(tmp_path)
    receipt = json.loads(fixture.candidate())
    receipt["record"]["status"] = "mutated"
    raw = _canonical(receipt)
    _write(fixture.root, fixture.layout.receipt_relative_path, raw)
    calls = 0

    def anchor() -> dict[str, Any]:
        nonlocal calls
        calls += 1
        return {}

    with pytest.raises(package.CausalExecutionPackageV2Error, match="identity"):
        package.verify_receipt(
            fixture.layout.receipt_path,
            layout=fixture.layout,
            plan_provider=lambda: fixture.plan_bytes,
            anchor_provider=anchor,
        )
    assert calls == 0


def test_extra_top_level_record_key_is_rejected(tmp_path: Path) -> None:
    fixture = _build_repository(tmp_path)
    receipt = json.loads(fixture.candidate())
    receipt["record"]["unknown"] = True
    receipt["record_sha256"] = package.sha256_record(receipt["record"])
    _write(
        fixture.root,
        fixture.layout.receipt_relative_path,
        _canonical(receipt),
    )
    with pytest.raises(package.CausalExecutionPackageV2Error, match="exact key set"):
        package.verify_receipt(
            fixture.layout.receipt_path,
            layout=fixture.layout,
            plan_provider=lambda: fixture.plan_bytes,
            anchor_provider=lambda: {},
        )


def test_duplicate_json_key_is_rejected() -> None:
    raw = (
        b'{"record":{},"record":{},"record_sha256":"'
        + b"0" * 64
        + b'","record_sha256_scope":"'
        + package.RECORD_SHA256_SCOPE.encode()
        + b'"}\n'
    )
    with pytest.raises(package.CausalExecutionPackageV2Error, match="duplicate"):
        package._parse_package_receipt(raw)


def test_candidate_refuses_private_c0_path(tmp_path: Path) -> None:
    fixture = _build_repository(tmp_path, add_private_path=True)
    with pytest.raises(
        package.CausalExecutionPackageV2Error,
        match="privacy-bearing path",
    ):
        fixture.candidate()


def test_candidate_refuses_credential_bearing_c0_path(tmp_path: Path) -> None:
    fixture = _build_repository(tmp_path, add_credential_path=True)
    with pytest.raises(
        package.CausalExecutionPackageV2Error,
        match="credential-bearing path",
    ):
        fixture.candidate()


def test_candidate_refuses_nonroot_c0(tmp_path: Path) -> None:
    fixture = _build_repository(tmp_path, nonroot_c0=True)
    with pytest.raises(package.CausalExecutionPackageV2Error, match="root commit"):
        fixture.candidate()


def test_candidate_refuses_missing_exact_runner_closure(tmp_path: Path) -> None:
    fixture = _build_repository(tmp_path, wrong_runner_closure=True)
    with pytest.raises(
        package.CausalExecutionPackageV2Error,
        match="source closures|authoritative closure",
    ):
        fixture.candidate()


def test_candidate_refuses_overlapping_support_closure(tmp_path: Path) -> None:
    fixture = _build_repository(tmp_path, overlapping_support_closure=True)
    with pytest.raises(
        package.CausalExecutionPackageV2Error,
        match="closure partition|closure/classification partition|authoritative closure|pairwise",
    ):
        fixture.candidate()


def test_candidate_refuses_nonstable_plan_provider(tmp_path: Path) -> None:
    fixture = _build_repository(tmp_path)
    values = iter((fixture.plan_bytes, fixture.plan_bytes + b" "))
    with pytest.raises(package.CausalExecutionPackageV2Error, match="byte-stable"):
        package.candidate_receipt_bytes(
            layout=fixture.layout,
            plan_provider=lambda: next(values),
        )


def test_public_boundary_is_bound_with_exact_85_86_99_counts(
    tmp_path: Path,
) -> None:
    fixture = _build_repository(tmp_path)
    custody = json.loads(fixture.candidate())["record"]["source_custody"]
    boundary = custody["source_release_boundary"]
    assert boundary["functional_file_count"] == 85
    assert boundary["minimum_scientific_dependency_file_count"] == 86
    assert boundary["minimum_boundary_file_count"] == 99
    assert boundary["file_count"] == 101
    assert boundary["support_file_count"] == 16
    assert boundary["visibility"] == "public"
    assert boundary["public_release_policy_satisfied"] is True
    assert boundary["legal_clearance_claimed"] is False


@pytest.mark.parametrize(
    "fixture_options",
    [
        {"include_public_release_metadata": False},
        {"public_release_state": "blocked"},
    ],
)
def test_public_metadata_absence_or_blocked_state_fails_before_mint(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    fixture_options: dict[str, Any],
) -> None:
    fixture = _build_repository(tmp_path, **fixture_options)
    mint_calls = 0

    def mint(_layout: package.ExecutionPackageLayout) -> dict[str, Any]:
        nonlocal mint_calls
        mint_calls += 1
        return {}

    monkeypatch.setattr(package, "_mint_time_census", mint)
    with pytest.raises(
        package.CausalExecutionPackageV2Error,
        match="public C0|THIRD_PARTY",
    ):
        fixture.candidate()
    assert mint_calls == 0


@pytest.mark.parametrize("visibility", ["internal", "private"])
def test_candidate_requires_public_boundary_before_mint(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    visibility: str,
) -> None:
    fixture = _build_repository(tmp_path)
    policy_path = fixture.root / Path(fixture.layout.policy_relative_path)
    policy = json.loads(policy_path.read_bytes())
    target = json.loads(policy["review"]["target"])
    target["visibility"] = visibility
    policy["review"]["target"] = _canonical(
        target,
        trailing_lf=False,
    ).decode("ascii")
    boundary = policy["source_release_boundary"]
    boundary["visibility"] = visibility
    boundary["public_release_policy_satisfied"] = False
    boundary["status"] = "verified-internal-source-candidate-not-public-clearance"
    policy_path.write_bytes(_canonical(policy))
    _amend_c0(fixture)
    mint_calls = 0

    def mint(_layout: package.ExecutionPackageLayout) -> dict[str, Any]:
        nonlocal mint_calls
        mint_calls += 1
        return {}

    monkeypatch.setattr(package, "_mint_time_census", mint)
    with pytest.raises(
        package.CausalExecutionPackageV2Error,
        match="public source approval",
    ):
        fixture.candidate()
    assert mint_calls == 0


def test_boundary_policy_tamper_fails_before_mint(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    fixture = _build_repository(tmp_path)
    policy_path = fixture.root / Path(fixture.layout.policy_relative_path)
    policy = json.loads(policy_path.read_bytes())
    policy["source_release_boundary"]["legal_clearance_claimed"] = True
    policy_path.write_bytes(_canonical(policy))
    _amend_c0(fixture)
    mint_calls = 0

    def mint(_layout: package.ExecutionPackageLayout) -> dict[str, Any]:
        nonlocal mint_calls
        mint_calls += 1
        return {}

    monkeypatch.setattr(package, "_mint_time_census", mint)
    with pytest.raises(
        package.CausalExecutionPackageV2Error,
        match="public source_release_boundary",
    ):
        fixture.candidate()
    assert mint_calls == 0


def test_boundary_inventory_mismatch_fails_before_mint(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    fixture = _build_repository(tmp_path)
    policy_path = fixture.root / Path(fixture.layout.policy_relative_path)
    policy = json.loads(policy_path.read_bytes())
    policy["source_release_boundary"]["inventory_sha256"] = "f" * 64
    policy_path.write_bytes(_canonical(policy))
    _amend_c0(fixture)
    mint_calls = 0

    def mint(_layout: package.ExecutionPackageLayout) -> dict[str, Any]:
        nonlocal mint_calls
        mint_calls += 1
        return {}

    monkeypatch.setattr(package, "_mint_time_census", mint)
    with pytest.raises(
        package.CausalExecutionPackageV2Error,
        match="exact C0 evidence",
    ):
        fixture.candidate()
    assert mint_calls == 0


def test_c0_closure_role_mismatch_fails_before_mint(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    fixture = _build_repository(tmp_path)
    manifest_path = fixture.root / Path(fixture.layout.closure_manifest_relative_path)
    manifest = json.loads(manifest_path.read_bytes())
    phase3 = next(
        item for item in manifest["closures"] if item["id"] == package.PHASE3_CLOSURE_ID
    )
    phase3["members"][0]["role"] = "fully-rehashed-forged-phase3-role"
    phase3["member_inventory_sha256"] = package.sha256_bytes(
        package.canonical_json_bytes(phase3["members"])
    )
    authority_body = {
        "authority_sha256_scope": phase3["authority_sha256_scope"],
        "file_count": phase3["file_count"],
        "id": phase3["id"],
        "member_inventory_sha256": phase3["member_inventory_sha256"],
        "members": phase3["members"],
    }
    phase3["authority_sha256"] = package.sha256_record(authority_body)
    manifest_raw = _canonical(manifest)
    manifest_path.write_bytes(manifest_raw)

    policy_path = fixture.root / Path(fixture.layout.policy_relative_path)
    policy = json.loads(policy_path.read_bytes())
    policy["required_closure_manifests"][0]["sha256"] = package.sha256_bytes(
        manifest_raw
    )
    header = next(
        item
        for item in policy["required_closures"]
        if item["id"] == package.PHASE3_CLOSURE_ID
    )
    header["authority_sha256"] = phase3["authority_sha256"]
    _refresh_source_boundary(policy, manifest, fixture.plan_bytes)
    policy_path.write_bytes(_canonical(policy))
    _amend_c0(fixture)
    mint_calls = 0

    def mint(_layout: package.ExecutionPackageLayout) -> dict[str, Any]:
        nonlocal mint_calls
        mint_calls += 1
        return {}

    monkeypatch.setattr(package, "_mint_time_census", mint)
    with pytest.raises(
        package.CausalExecutionPackageV2Error,
        match="reviewed role-to-path mapping",
    ):
        fixture.candidate()
    assert mint_calls == 0


def test_fully_rehashed_functional_classification_forgery_fails_before_mint(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    fixture = _build_repository(tmp_path)
    manifest_path = fixture.root / Path(fixture.layout.closure_manifest_relative_path)
    manifest = json.loads(manifest_path.read_bytes())
    phase3_path = dict(package.PHASE3_COMPONENTS)["campaign-driver"]
    policy_path = fixture.root / Path(fixture.layout.policy_relative_path)
    policy = json.loads(policy_path.read_bytes())
    functional = next(
        item for item in policy["classifications"] if item["id"] == "functional-source"
    )
    moved = next(
        member for member in functional["members"] if member["path"] == phase3_path
    )
    functional["members"].remove(moved)
    policy["classifications"].append({"id": "project-source", "members": [moved]})
    policy["classifications"].sort(key=lambda item: item["id"])
    _refresh_source_boundary(policy, manifest, fixture.plan_bytes)
    policy_path.write_bytes(_canonical(policy))
    _amend_c0(fixture)
    mint_calls = 0

    def mint(_layout: package.ExecutionPackageLayout) -> dict[str, Any]:
        nonlocal mint_calls
        mint_calls += 1
        return {}

    monkeypatch.setattr(package, "_mint_time_census", mint)
    with pytest.raises(
        package.CausalExecutionPackageV2Error,
        match="closure/classification partition",
    ):
        fixture.candidate()
    assert mint_calls == 0


def test_runner_plan_digest_mismatch_fails_before_mint(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    fixture = _build_repository(tmp_path)
    fixture.plan_bytes += b" "
    mint_calls = 0

    def mint(_layout: package.ExecutionPackageLayout) -> dict[str, Any]:
        nonlocal mint_calls
        mint_calls += 1
        return {}

    monkeypatch.setattr(package, "_mint_time_census", mint)
    with pytest.raises(
        package.CausalExecutionPackageV2Error,
        match="plan digest differs",
    ):
        fixture.candidate()
    assert mint_calls == 0


def test_candidate_refuses_causal_outcome_in_explicit_scan_scope(
    tmp_path: Path,
) -> None:
    fixture = _build_repository(tmp_path)
    outcome = (
        "experiments/017_a2_critical_pair_development/"
        "m-masked-main-vs-sham-outcome-9.json"
    )
    _write(fixture.root, outcome, b'{"outcome":true}\n')
    with pytest.raises(
        package.CausalExecutionPackageV2Error,
        match="causal outcome material",
    ):
        fixture.candidate()


def test_mint_census_is_bounded_and_makes_no_outside_scope_claim(
    tmp_path: Path,
) -> None:
    fixture = _build_repository(tmp_path)
    _write(
        fixture.root,
        "unrelated-history/outcome.json",
        (b'{"schema":"' + package.CAUSAL_SHARD_SCHEMA.encode() + b'"}\n'),
    )
    census = json.loads(fixture.candidate())["record"][
        "mint_time_causal_outcome_census"
    ]
    assert census["scan_roots"] == list(fixture.layout.outcome_scan_roots)
    assert census["filename_scan_roots"] == list(fixture.layout.outcome_scan_roots)
    assert census["schema_scan_roots"] == list(fixture.layout.outcome_schema_scan_roots)
    assert census["outside_scan_roots_zero_outcomes_claimed"] is False
    assert census["json_file_count_scanned"] < 20
    assert census["matching_schema_count"] == 0


def test_filename_only_experiment_scope_does_not_read_unrelated_history(
    tmp_path: Path,
) -> None:
    fixture = _build_repository(tmp_path)
    private_history = (
        "experiments/017_a2_critical_pair_development/ignored-private-v1-history.json"
    )
    _write(
        fixture.root,
        private_history,
        b"private historical bytes are intentionally not parsed\n",
    )
    census = json.loads(fixture.candidate())["record"][
        "mint_time_causal_outcome_census"
    ]
    assert census["json_file_count_scanned"] == 0
    assert census["matching_filename_count"] == 0
    assert census["matching_schema_count"] == 0


def test_c1_extra_path_is_rejected_before_external_anchor(tmp_path: Path) -> None:
    fixture = _build_repository(tmp_path)
    receipt = fixture.candidate()
    fixture.commit_c1(receipt, extra_path="unexpected.txt")
    calls = 0

    def anchor() -> dict[str, Any]:
        nonlocal calls
        calls += 1
        return {}

    with pytest.raises(package.CausalExecutionPackageV2Error, match="exactly C0"):
        package.verify_receipt(
            fixture.layout.receipt_path,
            layout=fixture.layout,
            plan_provider=lambda: fixture.plan_bytes,
            anchor_provider=anchor,
        )
    assert calls == 0


def test_c1_with_intervening_parent_is_rejected_before_anchor(tmp_path: Path) -> None:
    fixture = _build_repository(tmp_path)
    receipt = fixture.candidate()
    _write(fixture.root, "intervening.txt", b"intervening commit\n")
    _git(fixture.root, "add", "--", "intervening.txt")
    _git(
        fixture.root,
        "-c",
        "user.name=WaferQEq Fixture",
        "-c",
        "user.email=fixture@example.invalid",
        "commit",
        "-m",
        "intervening commit",
    )
    fixture.commit_c1(receipt)
    with pytest.raises(
        package.CausalExecutionPackageV2Error,
        match="single-parent child of C0",
    ):
        package.verify_receipt(
            fixture.layout.receipt_path,
            layout=fixture.layout,
            plan_provider=lambda: fixture.plan_bytes,
            anchor_provider=lambda: {},
        )


def test_phase3_source_drift_is_rejected_by_c0_custody(tmp_path: Path) -> None:
    fixture = _build_repository(tmp_path)
    phase_path = fixture.layout.phase3_components[0][1]
    (fixture.root / Path(phase_path)).write_bytes(b"drift\n")
    with pytest.raises(
        package.CausalExecutionPackageV2Error,
        match="differs from C0",
    ):
        fixture.candidate()


def test_preflight_projection_has_exact_thirteen_keys(tmp_path: Path) -> None:
    fixture = _build_repository(tmp_path)
    projection = json.loads(fixture.candidate())["record"][
        "protocol_m_preflight_receipt"
    ]
    assert len(projection) == 13
    assert set(projection) == set(package.PREFLIGHT_PROJECTION_KEYS)
    assert projection["source_binding_file_count"] == 65
    assert projection["validated_spec_template_count"] == 1120
    assert projection["masked_plan_sha256"] == package.MASKED_PLAN_SHA256


def test_phase3_denominator_uses_singular_replay_test_path() -> None:
    paths = [path for _role, path in package.PHASE3_COMPONENTS]
    assert len(paths) == len(set(paths)) == 14
    assert "tests/test_experiment017_primary_sham_causal_replay_v2.py" in paths
    assert "tests/test_experiment017_primary_sham_causal_replays_v2.py" not in paths


def test_portfolio_denominator_is_exact_five_file_sealed_bundle() -> None:
    paths = [path for _role, path in package.PORTFOLIO_COMPONENTS]
    assert len(paths) == len(set(paths)) == 5
    assert {Path(path).name for path in paths} == {
        "ARTIFACTS.sha256",
        "COMMIT.json",
        "README.md",
        "independent-verification.json",
        "primary-sham-portfolio-manifest.json",
    }


def test_source_has_no_v1_package_import_or_outcome_execution_import() -> None:
    source = Path(package.__file__).read_text(encoding="utf-8")
    assert "import verify_experiment017_causal_execution_package_v1" not in source
    assert "from tools.verify_experiment017_causal_execution_package_v1" not in source
    assert "run_ordinals" not in source
    assert "optimize_experiment017_masked" not in source
    assert "import scipy" not in source
    assert "from scipy" not in source


def test_independent_runner_and_runtime_literals_match_authorities() -> None:
    from tools import run_experiment017_primary_sham_causal_followups_v2 as runner
    from tools import run_experiment017_primary_sham_outcomes as primary

    assert package.RUNNER_CLAIM_BOUNDARY == runner.CLAIM_BOUNDARY
    assert package.RUNNER_PAIR_CUSTODY == runner.PAIR_CUSTODY
    assert package.EXPECTED_HIGHS_VERSION == primary.EXPECTED_HIGHS_VERSION
    observed = primary.runtime_environment_record()
    expected = package._current_runtime_scalar_identity()
    assert {key: observed[key] for key in expected} == expected


def test_git_gateway_allows_only_read_only_builtins() -> None:
    assert package.READ_ONLY_GIT_SUBCOMMANDS == {
        "cat-file",
        "ls-tree",
        "rev-parse",
    }
    source = Path(package.__file__).read_text(encoding="utf-8")
    for mutating_subcommand in ('("add",', '("commit",', '("tag",', '("push",'):
        assert mutating_subcommand not in source


def test_no_production_package_or_anchor_is_retained() -> None:
    assert not package.production_layout().receipt_path.exists()
    assert not package.production_layout().anchor_path.exists()


@pytest.mark.skipif(not hasattr(os, "symlink"), reason="symlinks unsupported")
def test_bounded_census_rejects_nested_symlink_when_host_permits_symlinks(
    tmp_path: Path,
) -> None:
    fixture = _build_repository(tmp_path)
    target = tmp_path / "outside-outcome.json"
    target.write_bytes(b'{"outcome":true}\n')
    link = (
        fixture.root
        / "experiments"
        / "017_a2_critical_pair_development"
        / "linked.json"
    )
    try:
        link.symlink_to(target)
    except OSError:
        pytest.skip("host does not permit an unprivileged symlink")
    with pytest.raises(
        package.CausalExecutionPackageV2Error,
        match="link or reparse point",
    ):
        fixture.candidate()


@pytest.mark.skipif(not hasattr(os, "symlink"), reason="symlinks unsupported")
def test_receipt_symlink_is_rejected_when_host_permits_symlinks(
    tmp_path: Path,
) -> None:
    fixture = _build_repository(tmp_path)
    target = tmp_path / "receipt-target.json"
    target.write_bytes(fixture.candidate())
    link = fixture.layout.receipt_path
    link.parent.mkdir(parents=True, exist_ok=True)
    try:
        link.symlink_to(target)
    except OSError:
        pytest.skip("host does not permit an unprivileged symlink")
    with pytest.raises(package.CausalExecutionPackageV2Error, match="symlink"):
        package.verify_receipt(
            link,
            layout=fixture.layout,
            plan_provider=lambda: fixture.plan_bytes,
            anchor_provider=lambda: {},
        )


def test_v1_package_and_anchor_sources_are_byte_preserved() -> None:
    root = Path(__file__).resolve().parents[1]
    expected = {
        "tools/verify_experiment017_causal_execution_package_v1.py": (
            "26bd8760c2247118bf46fc4adb9c73433afdf1eb3a43804bd3528a1425126dcd"
        ),
        "tests/test_experiment017_causal_execution_package_v1.py": (
            "10918026788e10809f7471df805beb5d86ba448ed544f470a3c9dd05b8610b25"
        ),
        "tools/verify_experiment017_causal_external_anchor_v2.py": (
            "e75d73d4107aad41e59ac35114f2a848ffde52dfb7495e9229b3db9ea342fe98"
        ),
        "tests/test_experiment017_causal_external_anchor_v2.py": (
            "6de69c48ab413f776ce6fef2becc57d11789f6e2763e95d680d970efc88b3070"
        ),
    }
    observed = {
        path: hashlib.sha256((root / Path(path)).read_bytes()).hexdigest()
        for path in expected
    }
    assert observed == expected


def test_production_layout_uses_no_provisional_windows_hashes() -> None:
    layout = package.production_layout()
    fields = set(layout.__dataclass_fields__)
    assert "runner_dry_plan_sha256" not in fields
    assert "runner_execution_source_closure_sha256" not in fields
    assert "preflight_file_sha256" not in fields
    assert "preflight_record_sha256" not in fields


@pytest.mark.parametrize("field", sorted(package.RUNNER_CLAIM_BOUNDARY))
def test_candidate_rejects_every_runner_claim_boundary_mutation(
    tmp_path: Path,
    field: str,
) -> None:
    fixture = _build_repository(tmp_path)
    plan = json.loads(fixture.plan_bytes)
    plan["claim_boundary"][field] = not plan["claim_boundary"][field]
    _replace_plan(fixture, plan)
    with pytest.raises(
        package.CausalExecutionPackageV2Error,
        match="claim boundary",
    ):
        fixture.candidate()


@pytest.mark.parametrize("field", sorted(package.RUNNER_PAIR_CUSTODY))
def test_candidate_rejects_every_runner_pair_custody_mutation(
    tmp_path: Path,
    field: str,
) -> None:
    fixture = _build_repository(tmp_path)
    plan = json.loads(fixture.plan_bytes)
    current = plan["pair_custody"][field]
    plan["pair_custody"][field] = (
        current + [999] if type(current) is list else not current
    )
    _replace_plan(fixture, plan)
    with pytest.raises(
        package.CausalExecutionPackageV2Error,
        match="claim boundary",
    ):
        fixture.candidate()


@pytest.mark.parametrize(
    "field",
    sorted(package._current_runtime_scalar_identity()),
)
def test_candidate_rejects_rehashed_runtime_identity_mutation(
    tmp_path: Path,
    field: str,
) -> None:
    fixture = _build_repository(tmp_path)
    plan = json.loads(fixture.plan_bytes)
    environment = plan["execution_source_closure"]["runtime_environment"]
    environment[field] = environment[field] + "-mutated"
    _rehash_runtime_closure(plan)
    _replace_plan(fixture, plan)
    with pytest.raises(
        package.CausalExecutionPackageV2Error,
        match="runtime environment identity",
    ):
        fixture.candidate()


def test_candidate_rejects_typed_solver_option_substitution(tmp_path: Path) -> None:
    fixture = _build_repository(tmp_path)
    plan = json.loads(fixture.plan_bytes)
    environment = plan["execution_source_closure"]["runtime_environment"]
    environment["deterministic_solver_options"]["threads"] = True
    _rehash_runtime_closure(plan)
    _replace_plan(fixture, plan)
    with pytest.raises(
        package.CausalExecutionPackageV2Error,
        match="runtime environment identity",
    ):
        fixture.candidate()


def test_census_rejects_renamed_pretty_nested_causal_schema(
    tmp_path: Path,
) -> None:
    fixture = _build_repository(tmp_path)
    relative = (
        fixture.layout.outcome_schema_scan_roots[0] + "/renamed-causal-material.json"
    )
    raw = (
        json.dumps(
            {"record": {"schema": package.CAUSAL_SHARD_SCHEMA}},
            indent=2,
        ).encode("ascii")
        + b"\n"
    )
    _write(fixture.root, relative, raw)
    with pytest.raises(
        package.CausalExecutionPackageV2Error,
        match="causal outcome material",
    ):
        fixture.candidate()


@pytest.mark.parametrize(
    ("kind", "value"),
    [
        ("basename", Path(package.RUNNER_RELATIVE_PATH).name),
        ("component", "tools"),
        ("exact", package.RUNNER_RELATIVE_PATH),
        ("prefix", "tools/"),
        ("suffix", "_v2.py"),
    ],
)
def test_candidate_enforces_every_g0_prohibited_path_rule_kind(
    tmp_path: Path,
    kind: str,
    value: str,
) -> None:
    fixture = _build_repository(tmp_path)
    policy_path = fixture.root / Path(fixture.layout.policy_relative_path)
    policy = json.loads(policy_path.read_bytes())
    policy["prohibited"] = {
        "category_ids": ["private-input"],
        "path_rules": [
            {"id": "private-input", "kind": kind, "value": value},
        ],
    }
    policy_path.write_bytes(_canonical(policy))
    _amend_c0(fixture)
    with pytest.raises(
        package.CausalExecutionPackageV2Error,
        match="violates prohibited category",
    ):
        fixture.candidate()


def test_candidate_rejects_prohibited_classification_id(tmp_path: Path) -> None:
    fixture = _build_repository(tmp_path)
    policy_path = fixture.root / Path(fixture.layout.policy_relative_path)
    policy = json.loads(policy_path.read_bytes())
    policy["prohibited"] = {
        "category_ids": ["functional-source"],
        "path_rules": [],
    }
    policy_path.write_bytes(_canonical(policy))
    _amend_c0(fixture)
    with pytest.raises(
        package.CausalExecutionPackageV2Error,
        match="classifications use prohibited",
    ):
        fixture.candidate()


@pytest.mark.parametrize(
    ("field", "replacement"),
    [
        ("reviewer_identity", "TBD"),
        ("target", "[replace-me]"),
        ("reviewed_at_utc", "2026-7-28T00:00:00Z"),
    ],
)
def test_candidate_rejects_nonconcrete_g0_review_authority(
    tmp_path: Path,
    field: str,
    replacement: str,
) -> None:
    fixture = _build_repository(tmp_path)
    policy_path = fixture.root / Path(fixture.layout.policy_relative_path)
    policy = json.loads(policy_path.read_bytes())
    policy["review"][field] = replacement
    policy_path.write_bytes(_canonical(policy))
    _amend_c0(fixture)
    with pytest.raises(
        package.CausalExecutionPackageV2Error,
        match="review",
    ):
        fixture.candidate()


@pytest.mark.parametrize(
    "prohibited",
    [
        {
            "category_ids": ["z-private", "a-private"],
            "path_rules": [],
        },
        {
            "category_ids": ["private-input"],
            "path_rules": [
                {
                    "id": "undeclared-input",
                    "kind": "exact",
                    "value": package.RUNNER_RELATIVE_PATH,
                }
            ],
        },
        {
            "category_ids": ["private-input"],
            "path_rules": [
                {"id": "private-input", "kind": "component", "value": "a/b"}
            ],
        },
    ],
)
def test_candidate_rejects_malformed_g0_prohibited_authority(
    tmp_path: Path,
    prohibited: dict[str, Any],
) -> None:
    fixture = _build_repository(tmp_path)
    policy_path = fixture.root / Path(fixture.layout.policy_relative_path)
    policy = json.loads(policy_path.read_bytes())
    policy["prohibited"] = prohibited
    policy_path.write_bytes(_canonical(policy))
    _amend_c0(fixture)
    with pytest.raises(package.CausalExecutionPackageV2Error, match="prohibit"):
        fixture.candidate()


def test_fourth_nonfunctional_support_closure_is_accepted_and_disjoint(
    tmp_path: Path,
) -> None:
    fixture = _build_repository(tmp_path)
    support_path = "docs/reproducibility/synthetic-nonfunctional-support.md"
    _write(fixture.root, support_path, b"synthetic nonfunctional support\n")

    manifest_path = fixture.root / Path(fixture.layout.closure_manifest_relative_path)
    manifest = json.loads(manifest_path.read_bytes())
    existing_support = next(
        item
        for item in manifest["closures"]
        if item["id"] == package.SUPPORT_CLOSURE_ID
    )
    support_paths = {member["path"] for member in existing_support["members"]}
    support_paths.add(support_path)
    support = _closure(
        fixture.root,
        package.SUPPORT_CLOSURE_ID,
        support_paths,
    )
    manifest["closures"] = [
        support if item["id"] == package.SUPPORT_CLOSURE_ID else item
        for item in manifest["closures"]
    ]
    manifest["closures"].sort(key=lambda item: item["id"])
    manifest_raw = _canonical(manifest)
    manifest_path.write_bytes(manifest_raw)

    allowlist_path = fixture.root / Path(fixture.layout.allowlist_relative_path)
    allowlisted = allowlist_path.read_text(encoding="utf-8").splitlines()
    allowlisted.append(support_path)
    allowlisted.sort()
    allowlist_raw = ("\n".join(allowlisted) + "\n").encode("utf-8")
    allowlist_path.write_bytes(allowlist_raw)

    policy_path = fixture.root / Path(fixture.layout.policy_relative_path)
    policy = json.loads(policy_path.read_bytes())
    policy["allowlist"]["entry_count"] = len(allowlisted)
    policy["allowlist"]["sha256"] = package.sha256_bytes(allowlist_raw)
    support_classification = next(
        item
        for item in policy["classifications"]
        if item["id"] == "source-custody-support"
    )
    support_classification["members"].append(
        {"git_mode": "100644", "path": support_path}
    )
    support_classification["members"].sort(key=lambda item: item["path"])
    policy["required_closure_manifests"][0]["sha256"] = package.sha256_bytes(
        manifest_raw
    )
    policy["required_closures"] = [
        (
            {
                "authority_sha256": support["authority_sha256"],
                "file_count": support["file_count"],
                "id": support["id"],
            }
            if item["id"] == package.SUPPORT_CLOSURE_ID
            else item
        )
        for item in policy["required_closures"]
    ]
    policy["required_closures"].sort(key=lambda item: item["id"])
    _refresh_source_boundary(policy, manifest, fixture.plan_bytes)
    policy_path.write_bytes(_canonical(policy))
    _amend_c0(fixture)

    record = json.loads(fixture.candidate())["record"]
    assert record["source_custody"]["required_closure_manifest"]["closure_count"] == 4
    assert [item["id"] for item in record["source_custody"]["closures"]] == [
        package.RUNNER_CLOSURE_ID,
        package.SUPPORT_CLOSURE_ID,
        package.PHASE3_CLOSURE_ID,
        package.PORTFOLIO_CLOSURE_ID,
    ]
    binding = record["package_source_binding"]
    assert binding["functional_union_file_count"] == 85
    assert binding["closure_ids"] == {
        "nonfunctional_support": package.SUPPORT_CLOSURE_ID,
        "phase3": package.PHASE3_CLOSURE_ID,
        "runner_execution": package.RUNNER_CLOSURE_ID,
        "sealed_portfolio": package.PORTFOLIO_CLOSURE_ID,
    }
    assert support_path not in {item["path"] for item in binding["phase3_files"]}
    control_paths = {
        fixture.layout.allowlist_relative_path,
        fixture.layout.policy_relative_path,
        fixture.layout.closure_manifest_relative_path,
    }
    closure_paths = {
        member["path"]
        for closure in manifest["closures"]
        for member in closure["members"]
    }
    assert control_paths.isdisjoint(closure_paths)
    assert fixture.layout.receipt_relative_path not in closure_paths
    assert fixture.layout.external_anchor_relative_path not in closure_paths
