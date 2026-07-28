from __future__ import annotations

import ast
import copy
from dataclasses import dataclass
import hashlib
import json
from pathlib import Path
import subprocess
from typing import Any, Callable

import pytest

from tools import audit_git_staging_allowlist_v1 as auditor
from tools import build_experiment017_g0_source_controls_v1 as g0

ALLOWLIST_REL = "provenance/g0/experiment017-source-staging-allowlist-v1.txt"
POLICY_REL = "provenance/g0/experiment017-source-staging-policy-v1.json"
CLOSURES_REL = "provenance/g0/experiment017-required-closures-v1.json"
RECEIPT_REL = (
    "experiments/017_a2_critical_pair_development/"
    "primary_sham_causal_execution_package_v2.json"
)
CONTROL_PATHS = (ALLOWLIST_REL, CLOSURES_REL, POLICY_REL)
PROHIBITED_CATEGORY = "private"
CONTROL_CATEGORY = "source-custody-controls"
SUPPORT_CLOSURE_ID = "complete-c0-nonfunctional-support-v1"
LICENSE_PATH = "LICENSE"
THIRD_PARTY_PATH = "THIRD_PARTY.json"
PREREGISTRATION_CORRECTION_PATHS = (
    (
        "post_run_corrections/"
        "experiment017_primary_sham_preregistration_readme_v1/README.md"
    ),
    (
        "post_run_corrections/"
        "experiment017_primary_sham_preregistration_readme_v1/correction.json"
    ),
)
SUPPORT_PATHS = tuple(
    sorted(
        {
            *auditor.MANDATORY_BOUNDARY_SUPPORT_PATHS,
            LICENSE_PATH,
            THIRD_PARTY_PATH,
        },
        key=lambda item: item.encode("utf-8"),
    )
)
FUNCTIONAL_CLOSURE_COUNTS = {
    "causal-runner-v2": 66,
    "phase3-v2": 14,
    "sealed-portfolio-v1": 5,
}
HISTORICAL_PRIVACY_PATHS = (
    (
        "experiments/017_a2_critical_pair_development/"
        "primary_sham_causal_followup_protocol_v1.json"
    ),
    "tools/build_experiment017_primary_sham_causal_followup_protocol_v1.py",
    "tools/verify_experiment017_primary_sham_causal_followup_protocol_v1.py",
    (
        "experiments/017_a2_critical_pair_development/"
        "hardware_contract_closure_plan_v1.json"
    ),
    ("docs/hardware/EXPERIMENT017_SIMULATOR_TO_WSE3_LADDER_2026-07-27.md"),
    ("docs/paper/EXPERIMENT017_PRIMARY_SHAM_CAUSAL_FOLLOWUP_ROADMAP_V1_2026-07-27.md"),
    ("experiments/009_exact_schedule_oracle/evidence/m4-fixed-tree-19/controller.json"),
)


def _sha256(payload: bytes) -> str:
    return hashlib.sha256(payload).hexdigest()


def _canonical_json(value: object, *, trailing_lf: bool = True) -> bytes:
    payload = json.dumps(
        value,
        sort_keys=True,
        separators=(",", ":"),
        ensure_ascii=True,
        allow_nan=False,
    ).encode("ascii")
    return payload + (b"\n" if trailing_lf else b"")


def _receipt_envelope(**record_updates: object) -> dict[str, Any]:
    record: dict[str, Any] = {
        "schema": auditor.CUSTODY_V2_RECEIPT_SCHEMA,
        "status": auditor.CUSTODY_V2_RECEIPT_STATUS,
        "version": 2,
    }
    record.update(record_updates)
    return {
        "record": record,
        "record_sha256": _sha256(_canonical_json(record, trailing_lf=False)),
        "record_sha256_scope": (auditor.CUSTODY_V2_RECEIPT_RECORD_SHA256_SCOPE),
    }


def _receipt_bytes(**record_updates: object) -> bytes:
    return _canonical_json(_receipt_envelope(**record_updates))


def _write(path: Path, payload: bytes) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(payload)


def _member_record(repository: Path, path: str, role: str) -> dict[str, Any]:
    payload = (repository / path).read_bytes()
    return {
        "byte_count": len(payload),
        "git_mode": "100644",
        "ordinal": 0,
        "path": path,
        "role": role,
        "sha256": _sha256(payload),
    }


def _reseal_closure(record: dict[str, Any]) -> dict[str, Any]:
    members = sorted(record["members"], key=lambda item: item["path"].encode("utf-8"))
    for ordinal, member in enumerate(members, start=1):
        member["ordinal"] = ordinal
    closure_body = {
        "authority_sha256_scope": auditor.CLOSURE_AUTHORITY_SHA256_SCOPE,
        "file_count": len(members),
        "id": record["id"],
        "member_inventory_sha256": _sha256(_canonical_json(members, trailing_lf=False)),
        "members": members,
    }
    return {
        "authority_sha256": _sha256(_canonical_json(closure_body, trailing_lf=False)),
        **closure_body,
    }


def _closure_record(
    repository: Path,
    identifier: str,
    path_roles: list[tuple[str, str]],
) -> dict[str, Any]:
    return _reseal_closure(
        {
            "id": identifier,
            "members": [
                _member_record(repository, path, role) for path, role in path_roles
            ],
        }
    )


def _classification_records(
    entries: list[str],
    closure_manifest: dict[str, Any],
) -> list[dict[str, Any]]:
    closure_by_path = {
        member["path"]: closure["id"]
        for closure in closure_manifest["closures"]
        for member in closure["members"]
    }
    grouped: dict[str, list[str]] = {}
    for path in entries:
        closure_id = closure_by_path.get(path)
        if path in CONTROL_PATHS:
            identifier = CONTROL_CATEGORY
        elif closure_id in {"causal-runner-v2", "phase3-v2"}:
            identifier = "functional-source"
        elif closure_id == "sealed-portfolio-v1":
            identifier = "sealed-portfolio-evidence"
        elif path in auditor.MANDATORY_BOUNDARY_SUPPORT_CLASSIFICATIONS:
            identifier = (
                "source-custody-tool"
                if path == auditor.MANDATORY_PROTOCOL_BUILDER_PATH
                else sorted(auditor.MANDATORY_BOUNDARY_SUPPORT_CLASSIFICATIONS[path])[0]
            )
        elif path in {LICENSE_PATH, THIRD_PARTY_PATH}:
            identifier = "release-metadata"
        else:
            identifier = "project-source"
        grouped.setdefault(identifier, []).append(path)
    return [
        {
            "id": identifier,
            "members": [
                {"git_mode": "100644", "path": path}
                for path in sorted(paths, key=lambda item: item.encode("utf-8"))
            ],
        }
        for identifier, paths in sorted(grouped.items())
    ]


def _reconstructed_inventory_bytes(
    classifications: list[dict[str, Any]],
    closure_manifest: dict[str, Any],
) -> bytes:
    classification_by_path = {
        member["path"]: classification["id"]
        for classification in classifications
        for member in classification["members"]
    }
    entries = []
    for closure in closure_manifest["closures"]:
        functional_closure = (
            None if closure["id"] == SUPPORT_CLOSURE_ID else closure["id"]
        )
        for member in closure["members"]:
            entries.append(
                {
                    "byte_count": member["byte_count"],
                    "classification": classification_by_path[member["path"]],
                    "functional_closure": functional_closure,
                    "git_mode": member["git_mode"],
                    "path": member["path"],
                    "role": member["role"],
                    "sha256": member["sha256"],
                }
            )
    entries.sort(key=lambda item: item["path"].encode("utf-8"))
    return _canonical_json(
        {
            "entries": entries,
            "schema": auditor.SOURCE_INVENTORY_SCHEMA,
            "version": auditor.SCHEMA_VERSION,
        }
    )


def _source_boundary_record(
    classifications: list[dict[str, Any]],
    closure_manifest: dict[str, Any],
    *,
    visibility: str,
) -> dict[str, Any]:
    source_counts = {
        classification["id"]: len(classification["members"])
        for classification in classifications
        if classification["id"] != CONTROL_CATEGORY
    }
    source_count = sum(source_counts.values())
    public = visibility == "public"
    plan_member = next(
        member
        for closure in closure_manifest["closures"]
        for member in closure["members"]
        if member["path"] == auditor.MANDATORY_RUNNER_PLAN_PATH
    )
    return {
        "claim_boundary": auditor.SOURCE_BOUNDARY_CLAIM,
        "classification_counts": source_counts,
        "file_count": source_count,
        "functional_file_count": 85,
        "inventory_sha256": _sha256(
            _reconstructed_inventory_bytes(classifications, closure_manifest)
        ),
        "inventory_sha256_scope": auditor.SOURCE_INVENTORY_SHA256_SCOPE,
        "legal_clearance_claimed": False,
        "mandatory_support_paths": list(auditor.MANDATORY_BOUNDARY_SUPPORT_PATHS),
        "minimum_boundary_file_count": auditor.MINIMUM_BOUNDARY_FILE_COUNT,
        "minimum_scientific_dependency_file_count": (
            auditor.MINIMUM_SCIENTIFIC_DEPENDENCY_FILE_COUNT
        ),
        "protocol_builder_is_nonfunctional_support": True,
        "public_release_policy_satisfied": public,
        "release_scope": auditor.SOURCE_BOUNDARY_RELEASE_SCOPE,
        "runner_plan_sha256": plan_member["sha256"],
        "runner_plan_sha256_scope": auditor.RUNNER_PLAN_SHA256_SCOPE,
        "schema": auditor.SOURCE_BOUNDARY_SCHEMA,
        "status": (
            "verified-public-policy-source-candidate"
            if public
            else "verified-internal-source-candidate-not-public-clearance"
        ),
        "support_file_count": source_count - 85,
        "version": auditor.SCHEMA_VERSION,
        "visibility": visibility,
    }


def _approved_target(*, visibility: str = "public") -> str:
    return _canonical_json(
        {
            "release_scope": auditor.SOURCE_BOUNDARY_RELEASE_SCOPE,
            "repository": "waferqeq/synthetic-source-boundary",
            "visibility": visibility,
        },
        trailing_lf=False,
    ).decode("ascii")


def _set_pending_policy(policy: dict[str, Any]) -> None:
    policy["status"] = "owner-review-pending"
    policy["review"]["decision"] = "pending"
    boundary = policy["source_release_boundary"]
    boundary["visibility"] = "internal"
    boundary["status"] = "verified-internal-source-candidate-not-public-clearance"
    boundary["public_release_policy_satisfied"] = False


def _git(
    repository: Path,
    *arguments: str,
    stdin: bytes | None = None,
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
        input=stdin,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        check=False,
        timeout=20,
    )
    if check and process.returncode != 0:
        raise AssertionError(
            f"git {' '.join(arguments)} failed with {process.returncode}: "
            f"{process.stderr.decode('utf-8', errors='replace')}"
        )
    return process


def _tree_snapshot(repository: Path) -> dict[str, bytes]:
    return {
        path.relative_to(repository).as_posix(): path.read_bytes()
        for path in repository.rglob("*")
        if path.is_file()
    }


@dataclass
class SyntheticRepository:
    repository: Path
    entries: list[str]
    closure: dict[str, Any]
    policy: dict[str, Any]

    @classmethod
    def create(cls, repository: Path) -> SyntheticRepository:
        repository.mkdir()
        _git(repository, "init", "--quiet")
        _write(repository / ".gitattributes", b"* -text\n")
        _write(repository / "payload/a.txt", b"alpha\n")
        _write(
            repository / LICENSE_PATH, b"Synthetic project license for fixture use.\n"
        )
        _write(
            repository / THIRD_PARTY_PATH,
            _canonical_json(
                {
                    "audit_date_utc": "2026-07-28",
                    "project_license": {
                        "cleared_for_external_distribution": True,
                        "path": LICENSE_PATH,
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
            ),
        )
        _write(
            repository / auditor.MANDATORY_PROTOCOL_BUILDER_PATH,
            b'"""Synthetic nonfunctional protocol-v2 builder fixture."""\n',
        )
        for path in auditor.MANDATORY_BOUNDARY_SUPPORT_PATHS:
            target = repository / path
            if target.exists():
                continue
            if path in auditor.MANDATORY_PACKAGE_MARKER_PATHS:
                payload = b""
            elif path == auditor.MANDATORY_RUNNER_PLAN_PATH:
                payload = _canonical_json({"schema": "synthetic-runner-plan"})
            elif path == auditor.MANDATORY_VALIDATION_LOCK_PATH:
                payload = b"pytest==9.1.1\n"
            else:
                payload = b"# Synthetic mandatory self-audit support\n"
            _write(target, payload)

        causal_path_roles = [("payload/a.txt", "synthetic-runner-source")]
        for index in range(1, 64):
            relative = f"synthetic/causal-runner/member-{index:03d}.py"
            _write(
                repository / relative, f"# causal runner member {index:03d}\n".encode()
            )
            causal_path_roles.append((relative, "synthetic-causal-runner-source"))
        for relative in PREREGISTRATION_CORRECTION_PATHS:
            payload = (
                _canonical_json({"schema": "synthetic-correction", "version": 1})
                if relative.endswith("correction.json")
                else b"# Synthetic preregistration correction\n"
            )
            _write(repository / relative, payload)
            causal_path_roles.append((relative, "reviewed-preregistration-correction"))

        phase3_path_roles = [
            (path, role) for role, path in g0.PHASE3_ROLE_PATHS.items()
        ]
        for relative, role in phase3_path_roles:
            payload = (
                _canonical_json({"fixture": role})
                if relative.endswith(".json")
                else f"# synthetic Phase-3 role: {role}\n".encode()
            )
            _write(repository / relative, payload)

        sealed_path_roles = [
            (path, role) for role, path in g0.PORTFOLIO_ROLE_PATHS.items()
        ]
        for relative, role in sealed_path_roles:
            payload = (
                _canonical_json({"fixture": role})
                if relative.endswith(".json")
                else f"synthetic sealed portfolio role: {role}\n".encode()
            )
            _write(repository / relative, payload)
        support_path_roles = [
            (path, f"nonfunctional-support-{index:02d}")
            for index, path in enumerate(SUPPORT_PATHS, start=1)
        ]
        closures = [
            _closure_record(repository, "causal-runner-v2", causal_path_roles),
            _closure_record(repository, SUPPORT_CLOSURE_ID, support_path_roles),
            _closure_record(repository, "phase3-v2", phase3_path_roles),
            _closure_record(repository, "sealed-portfolio-v1", sealed_path_roles),
        ]
        closure = {
            "closures": closures,
            "schema": auditor.CLOSURE_SCHEMA,
            "version": auditor.SCHEMA_VERSION,
        }
        closure_bytes = _canonical_json(closure)
        _write(repository / CLOSURES_REL, closure_bytes)

        entries = sorted(
            {
                *(
                    member["path"]
                    for record in closures
                    for member in record["members"]
                ),
                *CONTROL_PATHS,
            }
        )
        allowlist_bytes = cls._allowlist_bytes(entries)
        _write(repository / ALLOWLIST_REL, allowlist_bytes)

        classifications = _classification_records(entries, closure)
        policy = {
            "allowlist": {
                "entry_count": len(entries),
                "path": ALLOWLIST_REL,
                "sha256": _sha256(allowlist_bytes),
            },
            "classifications": classifications,
            "prohibited": {
                "category_ids": [PROHIBITED_CATEGORY],
                "path_rules": [],
            },
            "required_closure_manifests": [
                {"path": CLOSURES_REL, "sha256": _sha256(closure_bytes)}
            ],
            "required_closures": [
                {
                    "authority_sha256": record["authority_sha256"],
                    "file_count": record["file_count"],
                    "id": record["id"],
                }
                for record in closures
            ],
            "review": {
                "decision": "approved",
                "reviewed_at_utc": "2026-07-28T00:00:00Z",
                "reviewer_identity": "waferqeq-test-reviewer",
                "target": _approved_target(),
            },
            "schema": auditor.POLICY_SCHEMA,
            "status": "approved",
            "version": auditor.SCHEMA_VERSION,
        }
        policy["source_release_boundary"] = _source_boundary_record(
            classifications,
            closure,
            visibility="public",
        )
        _write(repository / POLICY_REL, _canonical_json(policy))
        return cls(
            repository=repository,
            entries=entries,
            closure=closure,
            policy=policy,
        )

    @staticmethod
    def _allowlist_bytes(entries: list[str]) -> bytes:
        return ("\n".join(entries) + "\n").encode("utf-8")

    def write_policy(self, *, canonical: bool = True) -> None:
        payload = (
            _canonical_json(self.policy)
            if canonical
            else json.dumps(self.policy, indent=2).encode("ascii") + b"\n"
        )
        _write(self.repository / POLICY_REL, payload)

    def rewrite_policy(
        self,
        mutation: Callable[[dict[str, Any]], None],
        *,
        canonical: bool = True,
    ) -> None:
        mutation(self.policy)
        self.write_policy(canonical=canonical)

    def rewrite_allowlist(
        self,
        raw: bytes,
        *,
        policy_entries: list[str] | None = None,
        entry_count: int | None = None,
    ) -> None:
        entries = self.entries if policy_entries is None else policy_entries
        _write(self.repository / ALLOWLIST_REL, raw)
        self.policy["allowlist"] = {
            "entry_count": len(entries) if entry_count is None else entry_count,
            "path": ALLOWLIST_REL,
            "sha256": _sha256(raw),
        }
        self.policy["classifications"] = _classification_records(entries, self.closure)
        self.write_policy()

    def set_entries(self, entries: list[str]) -> None:
        self.entries = list(entries)
        self.rewrite_allowlist(
            self._allowlist_bytes(self.entries),
            policy_entries=self.entries,
        )

    def add_regular_file(
        self,
        relative_path: str,
        payload: bytes,
        *,
        allowlisted: bool = True,
    ) -> None:
        _write(self.repository / relative_path, payload)
        if allowlisted:
            support = next(
                closure
                for closure in self.closure["closures"]
                if closure["id"] == SUPPORT_CLOSURE_ID
            )
            support["members"].append(
                _member_record(
                    self.repository,
                    relative_path,
                    "synthetic-added-nonfunctional-support",
                )
            )
            self.closure["closures"] = [
                _reseal_closure(record)
                if record["id"] == SUPPORT_CLOSURE_ID
                else record
                for record in self.closure["closures"]
            ]
            self.entries = sorted({*self.entries, relative_path})
            self.refresh_all_bindings()

    def refresh_all_bindings(self) -> None:
        closure_raw = _canonical_json(self.closure)
        _write(self.repository / CLOSURES_REL, closure_raw)
        allowlist_raw = self._allowlist_bytes(self.entries)
        _write(self.repository / ALLOWLIST_REL, allowlist_raw)
        classifications = _classification_records(self.entries, self.closure)
        self.policy["allowlist"] = {
            "entry_count": len(self.entries),
            "path": ALLOWLIST_REL,
            "sha256": _sha256(allowlist_raw),
        }
        self.policy["classifications"] = classifications
        self.policy["required_closure_manifests"] = [
            {"path": CLOSURES_REL, "sha256": _sha256(closure_raw)}
        ]
        self.policy["required_closures"] = [
            {
                "authority_sha256": record["authority_sha256"],
                "file_count": record["file_count"],
                "id": record["id"],
            }
            for record in self.closure["closures"]
        ]
        visibility = self.policy["source_release_boundary"]["visibility"]
        self.policy["source_release_boundary"] = _source_boundary_record(
            classifications,
            self.closure,
            visibility=visibility,
        )
        self.write_policy()

    def reseal_closures_and_refresh(self) -> None:
        self.closure["closures"] = sorted(
            (_reseal_closure(record) for record in self.closure["closures"]),
            key=lambda record: record["id"],
        )
        self.refresh_all_bindings()

    def rewrite_closure(
        self,
        mutation: Callable[[dict[str, Any]], None],
        *,
        update_policy_digest: bool = True,
        canonical: bool = True,
    ) -> None:
        mutation(self.closure)
        raw = (
            _canonical_json(self.closure)
            if canonical
            else json.dumps(self.closure, indent=2).encode("ascii") + b"\n"
        )
        _write(self.repository / CLOSURES_REL, raw)
        if update_policy_digest:
            self.policy["required_closure_manifests"] = [
                {"path": CLOSURES_REL, "sha256": _sha256(raw)}
            ]
            self.write_policy()

    def stage_allowlist(self) -> None:
        _git(
            self.repository,
            "add",
            f"--pathspec-from-file={ALLOWLIST_REL}",
        )

    def commit_allowlist(self) -> None:
        self.stage_allowlist()
        _git(
            self.repository,
            "-c",
            "user.name=WaferQEq Test",
            "-c",
            "user.email=waferqeq-test@example.invalid",
            "commit",
            "--quiet",
            "-m",
            "synthetic reviewed source",
        )

    def write_receipt(
        self,
        payload: bytes | None = None,
        *,
        stage: bool = True,
    ) -> None:
        raw = _receipt_bytes() if payload is None else payload
        _write(self.repository / RECEIPT_REL, raw)
        if stage:
            _git(self.repository, "add", RECEIPT_REL)

    def prepare_receipt_index(self) -> None:
        self.commit_allowlist()
        self.write_receipt()


@pytest.fixture
def synthetic_repository(tmp_path: Path) -> SyntheticRepository:
    return SyntheticRepository.create(tmp_path / "unborn-repository")


def _assert_rejected(
    synthetic: SyntheticRepository,
    pattern: str,
    *,
    mode: str = "prestage",
) -> None:
    with pytest.raises(auditor.AuditError, match=pattern):
        auditor.audit(synthetic.repository, mode=mode)


def test_prestage_success_is_deterministic_and_strictly_read_only(
    synthetic_repository: SyntheticRepository,
) -> None:
    before_tree = _tree_snapshot(synthetic_repository.repository)
    before_status = _git(
        synthetic_repository.repository,
        "status",
        "--porcelain=v1",
        "-z",
        "--untracked-files=all",
    ).stdout
    before_index = _git(
        synthetic_repository.repository,
        "ls-files",
        "--stage",
        "-z",
    ).stdout

    first = auditor.audit(synthetic_repository.repository, mode="prestage")
    second = auditor.audit(synthetic_repository.repository, mode="prestage")

    assert first == second
    assert first["status"] == "pass"
    assert first["mode"] == "prestage"
    assert first["allowlist"]["entry_count"] == len(synthetic_repository.entries)
    assert len(synthetic_repository.entries) == 104
    assert {
        closure["id"]: closure["file_count"] for closure in first["required_closures"]
    } == {
        **FUNCTIONAL_CLOSURE_COUNTS,
        SUPPORT_CLOSURE_ID: 16,
    }
    boundary = first["policy"]["source_release_boundary"]
    assert boundary["visibility"] == "public"
    assert boundary["file_count"] == 101
    assert boundary["functional_file_count"] == 85
    assert boundary["support_file_count"] == 16
    assert boundary["classification_counts"] == {
        "build-metadata": 1,
        "functional-source": 80,
        "release-metadata": 2,
        "sealed-portfolio-evidence": 5,
        "source-custody-evidence": 1,
        "source-custody-support": 3,
        "source-custody-test": 4,
        "source-custody-tool": 5,
    }
    assert boundary["mandatory_support_paths"] == list(
        auditor.MANDATORY_BOUNDARY_SUPPORT_PATHS
    )
    assert boundary["inventory_sha256"] == _sha256(
        _reconstructed_inventory_bytes(
            synthetic_repository.policy["classifications"],
            synthetic_repository.closure,
        )
    )
    assert synthetic_repository.policy["review"]["target"] == _approved_target()
    assert _tree_snapshot(synthetic_repository.repository) == before_tree
    assert (
        _git(
            synthetic_repository.repository,
            "status",
            "--porcelain=v1",
            "-z",
            "--untracked-files=all",
        ).stdout
        == before_status
    )
    assert (
        _git(
            synthetic_repository.repository,
            "ls-files",
            "--stage",
            "-z",
        ).stdout
        == before_index
        == b""
    )


@pytest.mark.parametrize(
    "mutation",
    ["missing-third-party", "blocked-release", "empty-license"],
)
def test_public_release_metadata_is_canonical_after_full_reseal(
    synthetic_repository: SyntheticRepository,
    mutation: str,
) -> None:
    support = next(
        closure
        for closure in synthetic_repository.closure["closures"]
        if closure["id"] == SUPPORT_CLOSURE_ID
    )
    if mutation == "missing-third-party":
        (synthetic_repository.repository / THIRD_PARTY_PATH).unlink()
        support["members"] = [
            member
            for member in support["members"]
            if member["path"] != THIRD_PARTY_PATH
        ]
        synthetic_repository.entries.remove(THIRD_PARTY_PATH)
    else:
        path = THIRD_PARTY_PATH if mutation == "blocked-release" else LICENSE_PATH
        if mutation == "blocked-release":
            record = json.loads(
                (synthetic_repository.repository / THIRD_PARTY_PATH).read_bytes()
            )
            record["release_state"] = "blocked"
            record["release_blockers"] = [
                {
                    "id": "synthetic-open-release-blocker",
                    "status": "open",
                    "summary": "synthetic unresolved fixture blocker",
                }
            ]
            _write(
                synthetic_repository.repository / THIRD_PARTY_PATH,
                _canonical_json(record),
            )
        else:
            _write(synthetic_repository.repository / LICENSE_PATH, b"")
        original = next(
            member for member in support["members"] if member["path"] == path
        )
        support["members"] = [
            (
                _member_record(
                    synthetic_repository.repository,
                    path,
                    original["role"],
                )
                if member["path"] == path
                else member
            )
            for member in support["members"]
        ]
    synthetic_repository.reseal_closures_and_refresh()
    _assert_rejected(
        synthetic_repository,
        "canonical source-release policy|THIRD_PARTY|license",
    )


def test_fully_rehashed_phase3_role_forgery_is_rejected_semantically(
    synthetic_repository: SyntheticRepository,
) -> None:
    phase3 = next(
        closure
        for closure in synthetic_repository.closure["closures"]
        if closure["id"] == "phase3-v2"
    )
    phase3["members"][0]["role"] = "fully-rehashed-forged-phase3-role"
    synthetic_repository.reseal_closures_and_refresh()
    _assert_rejected(
        synthetic_repository,
        "canonical source-release policy|Phase-3|role",
    )


def test_fully_rehashed_functional_classification_forgery_is_rejected(
    synthetic_repository: SyntheticRepository,
) -> None:
    functional = next(
        classification
        for classification in synthetic_repository.policy["classifications"]
        if classification["id"] == "functional-source"
    )
    phase3_path = next(iter(g0.PHASE3_ROLE_PATHS.values()))
    moved = next(
        member for member in functional["members"] if member["path"] == phase3_path
    )
    functional["members"].remove(moved)
    synthetic_repository.policy["classifications"].append(
        {"id": "project-source", "members": [moved]}
    )
    synthetic_repository.policy["classifications"].sort(key=lambda item: item["id"])
    synthetic_repository.policy["source_release_boundary"] = _source_boundary_record(
        synthetic_repository.policy["classifications"],
        synthetic_repository.closure,
        visibility="public",
    )
    synthetic_repository.write_policy()
    _assert_rejected(
        synthetic_repository,
        "canonical source-release policy|functional classification",
    )


@pytest.mark.parametrize(
    ("field", "value"),
    (
        ("functional_file_count", 84),
        ("legal_clearance_claimed", True),
        ("mandatory_support_paths", [auditor.MANDATORY_PROTOCOL_BUILDER_PATH]),
        (
            "classification_counts",
            {
                "functional-source": 79,
                "release-metadata": 2,
                "sealed-portfolio-evidence": 5,
                "source-custody-support": 1,
                "source-custody-tool": 1,
            },
        ),
    ),
)
def test_source_release_boundary_policy_tamper_is_rejected(
    synthetic_repository: SyntheticRepository,
    field: str,
    value: object,
) -> None:
    synthetic_repository.rewrite_policy(
        lambda policy: policy["source_release_boundary"].update({field: value})
    )
    _assert_rejected(synthetic_repository, "source_release_boundary|source-boundary")


def test_source_release_boundary_inventory_digest_is_reconstructed(
    synthetic_repository: SyntheticRepository,
) -> None:
    synthetic_repository.rewrite_policy(
        lambda policy: policy["source_release_boundary"].update(
            {"inventory_sha256": "0" * 64}
        )
    )
    _assert_rejected(
        synthetic_repository,
        "source_release_boundary inventory digest|exact policy/closure reconstruction",
    )


def test_source_release_boundary_approved_target_controls_visibility(
    synthetic_repository: SyntheticRepository,
) -> None:
    synthetic_repository.rewrite_policy(
        lambda policy: policy["review"].update(
            {"target": _approved_target(visibility="private")}
        )
    )
    _assert_rejected(synthetic_repository, "source_release_boundary|inconsistent")


def test_source_inventory_requires_exact_cross_closure_partition(
    synthetic_repository: SyntheticRepository,
) -> None:
    causal = next(
        record
        for record in synthetic_repository.closure["closures"]
        if record["id"] == "causal-runner-v2"
    )
    phase3 = next(
        record
        for record in synthetic_repository.closure["closures"]
        if record["id"] == "phase3-v2"
    )
    phase3["members"][0] = copy.deepcopy(causal["members"][0])
    synthetic_repository.reseal_closures_and_refresh()
    _assert_rejected(
        synthetic_repository, "exact non-control source partition|partition"
    )


def test_mandatory_boundary_paths_must_remain_nonfunctional_support(
    synthetic_repository: SyntheticRepository,
) -> None:
    causal = next(
        record
        for record in synthetic_repository.closure["closures"]
        if record["id"] == "causal-runner-v2"
    )
    support = next(
        record
        for record in synthetic_repository.closure["closures"]
        if record["id"] == SUPPORT_CLOSURE_ID
    )
    causal_index = next(
        index
        for index, member in enumerate(causal["members"])
        if member["path"] == "payload/a.txt"
    )
    support_index = next(
        index
        for index, member in enumerate(support["members"])
        if member["path"] == auditor.MANDATORY_PROTOCOL_BUILDER_PATH
    )
    causal["members"][causal_index], support["members"][support_index] = (
        support["members"][support_index],
        causal["members"][causal_index],
    )
    synthetic_repository.reseal_closures_and_refresh()
    _assert_rejected(
        synthetic_repository,
        "mandatory boundary support paths|nonfunctional support",
    )


@pytest.mark.parametrize(
    ("raw", "entries", "pattern"),
    (
        (b"\xff\n", ["invalid-utf8"], "UTF-8|allowlist"),
        (b"\xef\xbb\xbf.gitattributes\n", [".gitattributes"], "BOM|allowlist"),
        (b".gitattributes", [".gitattributes"], "final LF|newline|allowlist"),
        (b".gitattributes\r\n", [".gitattributes"], "CR|LF|allowlist"),
        (
            b".gitattributes\n\n",
            [".gitattributes"],
            "empty|blank|allowlist",
        ),
        (
            b"payload/b.bin\npayload/a.txt\n",
            ["payload/b.bin", "payload/a.txt"],
            "sorted|order|allowlist",
        ),
        (
            b"payload/a.txt\npayload/a.txt\n",
            ["payload/a.txt", "payload/a.txt"],
            "duplicate|unique|allowlist",
        ),
    ),
)
def test_allowlist_encoding_newline_and_order_are_strict(
    synthetic_repository: SyntheticRepository,
    raw: bytes,
    entries: list[str],
    pattern: str,
) -> None:
    synthetic_repository.rewrite_allowlist(raw, policy_entries=entries)
    _assert_rejected(synthetic_repository, pattern)


@pytest.mark.parametrize(
    ("invalid_path", "pattern"),
    (
        ("/absolute.txt", "absolute|canonical|path"),
        ("C:/absolute.txt", "absolute|drive|canonical|path"),
        ("../escape.txt", "parent|canonical|path|relative"),
        ("./payload/a.txt", "canonical|path|relative"),
        ("payload\\a.txt", "backslash|canonical|path"),
        ("payload/", "directory|canonical|path"),
        ("payload/*.txt", "glob|magic|canonical|path"),
        (".git/config", r"\.git|reserved|path"),
        ("bad\x00path", "NUL|canonical|path"),
    ),
)
def test_allowlist_rejects_noncanonical_or_magic_paths(
    synthetic_repository: SyntheticRepository,
    invalid_path: str,
    pattern: str,
) -> None:
    raw = (invalid_path + "\n").encode("utf-8")
    synthetic_repository.rewrite_allowlist(
        raw,
        policy_entries=[invalid_path],
    )
    _assert_rejected(synthetic_repository, pattern)


@pytest.mark.parametrize(
    "sensitive_path",
    (
        ".aws/credentials",
        ".env.production",
        ".ssh/config",
        "private/client_secret.json",
        "private/client_secret_team.json",
        "private/id_rsa",
        "private/research-service-account.json",
        "private/operator.pem",
        (
            "experiments/017_a2_critical_pair_development/"
            "primary_sham_causal_execution_package_external_anchor_v1.json"
        ),
        (
            "experiments/017_a2_critical_pair_development/"
            "primary_sham_causal_execution_package_external_anchor_v2.json"
        ),
        (
            "diagnostics/experiment017-primary-sham-local-windows-campaign-a-v1/"
            "lifecycle/preflight.json"
        ),
    ),
)
def test_nonoverridable_sensitive_and_hash_cycle_paths_are_rejected(
    synthetic_repository: SyntheticRepository,
    sensitive_path: str,
) -> None:
    synthetic_repository.add_regular_file(sensitive_path, b"not-a-real-secret\n")
    _assert_rejected(
        synthetic_repository,
        "non-overridable|sensitive|hash-cycle",
    )


@pytest.mark.parametrize("mode", ("prestage", "index", "receipt-index"))
@pytest.mark.parametrize("historical_path", HISTORICAL_PRIVACY_PATHS)
def test_historical_privacy_paths_are_nonoverridable_in_every_mode(
    synthetic_repository: SyntheticRepository,
    historical_path: str,
    mode: str,
) -> None:
    assert historical_path.casefold() in (auditor.BUILT_IN_PROHIBITED_EXACT_PATHS)
    assert all(
        value == value.casefold() for value in auditor.BUILT_IN_PROHIBITED_EXACT_PATHS
    )
    synthetic_repository.add_regular_file(
        historical_path,
        b"historical-privacy-bearing-fixture\n",
    )
    _assert_rejected(
        synthetic_repository,
        "non-overridable|sensitive|hash-cycle",
        mode=mode,
    )


def test_ignored_allowlisted_path_is_rejected(
    synthetic_repository: SyntheticRepository,
) -> None:
    synthetic_repository.add_regular_file(".gitignore", b"ignored/\n")
    synthetic_repository.add_regular_file("ignored/secret.txt", b"secret\n")
    _assert_rejected(synthetic_repository, "ignored|check-ignore")


@pytest.mark.parametrize(
    ("attributes", "pattern"),
    (
        (b"payload/a.txt -text\n", r"\.gitattributes|\* -text|root"),
        (
            b"* -text\npayload/a.txt text\n",
            "attribute|text|payload/a.txt",
        ),
        (
            b"* -text\npayload/a.txt filter=synthetic\n",
            "attribute|filter|payload/a.txt",
        ),
        (
            b"* -text\npayload/a.txt working-tree-encoding=UTF-16\n",
            "attribute|working-tree-encoding|payload/a.txt",
        ),
        (
            b"* -text\npayload/a.txt eol=crlf\n",
            "attribute|eol|payload/a.txt",
        ),
    ),
)
def test_attributes_that_can_transform_blobs_are_rejected(
    synthetic_repository: SyntheticRepository,
    attributes: bytes,
    pattern: str,
) -> None:
    _write(synthetic_repository.repository / ".gitattributes", attributes)
    _assert_rejected(synthetic_repository, pattern)


def test_missing_root_gitattributes_is_rejected(
    synthetic_repository: SyntheticRepository,
) -> None:
    (synthetic_repository.repository / ".gitattributes").unlink()
    _assert_rejected(
        synthetic_repository,
        r"\.gitattributes|missing|regular",
    )


@pytest.mark.parametrize(
    ("mutate", "pattern"),
    (
        (
            lambda policy: policy["classifications"].append(
                {
                    "id": "second-public-category",
                    "members": copy.deepcopy(policy["classifications"][0]["members"]),
                }
            ),
            "classification|duplicate|disjoint",
        ),
        (
            lambda policy: policy["classifications"][0]["members"].pop(),
            "classification|union|allowlist",
        ),
        (
            lambda policy: policy["classifications"][0]["members"].append(
                {"git_mode": "100644", "path": "not-allowlisted.txt"}
            ),
            "classification|union|allowlist",
        ),
        (
            lambda policy: policy["classifications"][0]["members"][0].update(
                {"git_mode": "120000"}
            ),
            "mode|regular|classification",
        ),
    ),
)
def test_classifications_are_an_exact_disjoint_typed_allowlist_partition(
    synthetic_repository: SyntheticRepository,
    mutate: Callable[[dict[str, Any]], None],
    pattern: str,
) -> None:
    synthetic_repository.rewrite_policy(mutate)
    _assert_rejected(synthetic_repository, pattern)


def test_prohibited_classification_is_rejected(
    synthetic_repository: SyntheticRepository,
) -> None:
    def mutate(policy: dict[str, Any]) -> None:
        original = policy["classifications"][0]["id"]
        policy["classifications"][0]["id"] = PROHIBITED_CATEGORY
        counts = policy["source_release_boundary"]["classification_counts"]
        counts[PROHIBITED_CATEGORY] = counts.pop(original)

    synthetic_repository.rewrite_policy(mutate)
    _assert_rejected(
        synthetic_repository,
        "prohibited|private|classification",
    )


@pytest.mark.parametrize(
    ("kind", "value"),
    (
        ("exact", "payload/a.txt"),
        ("prefix", "payload/"),
        ("suffix", ".txt"),
        ("basename", "a.txt"),
        ("component", "payload"),
    ),
)
def test_every_prohibited_path_rule_kind_is_enforced(
    synthetic_repository: SyntheticRepository,
    kind: str,
    value: str,
) -> None:
    def mutate(policy: dict[str, Any]) -> None:
        policy["prohibited"] = {
            "category_ids": [PROHIBITED_CATEGORY],
            "path_rules": [
                {
                    "id": PROHIBITED_CATEGORY,
                    "kind": kind,
                    "value": value,
                }
            ],
        }

    synthetic_repository.rewrite_policy(mutate)
    _assert_rejected(synthetic_repository, "prohibited|private|payload/a.txt")


def test_required_closure_member_cannot_be_omitted_from_denominator(
    synthetic_repository: SyntheticRepository,
) -> None:
    omitted = next(iter(g0.PHASE3_ROLE_PATHS.values()))
    synthetic_repository.set_entries(
        [path for path in synthetic_repository.entries if path != omitted]
    )
    _assert_rejected(
        synthetic_repository,
        "source_release_boundary|required closure|allowlist",
    )


def test_required_closure_member_content_drift_is_rejected(
    synthetic_repository: SyntheticRepository,
) -> None:
    _write(
        synthetic_repository.repository / "payload/a.txt",
        b"alpha-drift\n",
    )
    _assert_rejected(
        synthetic_repository,
        "payload/a.txt|byte|SHA-256|digest|drift",
    )


def test_required_closure_member_git_mode_must_match_classification(
    synthetic_repository: SyntheticRepository,
) -> None:
    def mutate(closure: dict[str, Any]) -> None:
        closure["closures"][0]["members"][0]["git_mode"] = "100755"

    synthetic_repository.rewrite_closure(mutate)
    _assert_rejected(
        synthetic_repository,
        "Git mode|classified regular-file mode|payload/a.txt",
    )


def test_working_file_race_is_detected_by_the_final_snapshot_check(
    synthetic_repository: SyntheticRepository,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    original = auditor._assert_snapshots_unchanged
    invoked = False

    def mutate_before_final_check(
        snapshots: dict[str, Any],
    ) -> None:
        nonlocal invoked
        invoked = True
        _write(
            synthetic_repository.repository / "payload/a.txt",
            b"raced-after-git-probes\n",
        )
        original(snapshots)

    monkeypatch.setattr(
        auditor,
        "_assert_snapshots_unchanged",
        mutate_before_final_check,
    )
    _assert_rejected(
        synthetic_repository,
        "payload/a.txt|changed during audit",
    )
    assert invoked


def test_required_closure_manifest_binding_drift_is_rejected(
    synthetic_repository: SyntheticRepository,
) -> None:
    raw = (synthetic_repository.repository / CLOSURES_REL).read_bytes()
    _write(synthetic_repository.repository / CLOSURES_REL, raw + b" ")
    _assert_rejected(
        synthetic_repository,
        "closure manifest|SHA-256|canonical|digest",
    )


def test_required_closure_member_inventory_digest_is_recomputed(
    synthetic_repository: SyntheticRepository,
) -> None:
    def mutate(closure: dict[str, Any]) -> None:
        closure["closures"][0]["member_inventory_sha256"] = "0" * 64

    synthetic_repository.rewrite_closure(mutate)
    _assert_rejected(
        synthetic_repository,
        "member inventory|member_inventory_sha256|digest",
    )


def test_required_closure_authority_is_recomputed_from_body(
    synthetic_repository: SyntheticRepository,
) -> None:
    def mutate(closure: dict[str, Any]) -> None:
        record = closure["closures"][0]
        record["members"][0]["role"] = "tampered-role"
        record["member_inventory_sha256"] = _sha256(
            _canonical_json(record["members"], trailing_lf=False)
        )

    synthetic_repository.rewrite_closure(mutate)
    _assert_rejected(
        synthetic_repository,
        "recomputable authority|authority changed",
    )


@pytest.mark.parametrize("field", ("authority_sha256", "file_count"))
def test_policy_cross_binding_to_required_closure_is_exact(
    synthetic_repository: SyntheticRepository,
    field: str,
) -> None:
    def mutate(policy: dict[str, Any]) -> None:
        if field == "authority_sha256":
            policy["required_closures"][0][field] = "f" * 64
        else:
            policy["required_closures"][0][field] += 1

    synthetic_repository.rewrite_policy(mutate)
    _assert_rejected(
        synthetic_repository,
        (
            "source_release_boundary|required closure|required_closures|"
            "authority|file_count|cross"
        ),
    )


def test_policy_and_closure_json_must_be_canonical_and_exact(
    synthetic_repository: SyntheticRepository,
) -> None:
    synthetic_repository.write_policy(canonical=False)
    _assert_rejected(synthetic_repository, "canonical|policy")

    synthetic_repository = SyntheticRepository.create(
        synthetic_repository.repository.parent / "second-unborn-repository"
    )
    synthetic_repository.rewrite_closure(
        lambda _closure: None,
        canonical=False,
    )
    _assert_rejected(synthetic_repository, "canonical|closure")


def test_index_mode_accepts_only_the_exact_byte_preserving_staged_set(
    synthetic_repository: SyntheticRepository,
) -> None:
    synthetic_repository.stage_allowlist()

    first = auditor.audit(synthetic_repository.repository, mode="index")
    second = auditor.audit(synthetic_repository.repository, mode="index")

    assert first == second
    assert first["status"] == "pass"
    assert first["mode"] == "index"
    assert first["git"]["index_entry_count"] == len(synthetic_repository.entries)


def test_index_mode_rejects_missing_and_extra_staged_paths(
    tmp_path: Path,
) -> None:
    missing = SyntheticRepository.create(tmp_path / "missing-index-entry")
    _git(missing.repository, "add", ".gitattributes")
    _assert_rejected(missing, "index|missing|allowlist", mode="index")

    extra = SyntheticRepository.create(tmp_path / "extra-index-entry")
    extra.stage_allowlist()
    extra.add_regular_file("not-allowlisted.txt", b"extra\n", allowlisted=False)
    _git(extra.repository, "add", "not-allowlisted.txt")
    _assert_rejected(extra, "index|extra|allowlist", mode="index")


def test_index_mode_rejects_staged_blob_or_mode_that_differs_from_policy(
    tmp_path: Path,
) -> None:
    blob_drift = SyntheticRepository.create(tmp_path / "blob-drift")
    blob_drift.add_regular_file("README.md", b"staged\n")
    blob_drift.stage_allowlist()
    _write(blob_drift.repository / "README.md", b"working-tree-drift\n")
    _assert_rejected(
        blob_drift,
        "README.md|index|blob|OID|working",
        mode="index",
    )

    mode_drift = SyntheticRepository.create(tmp_path / "mode-drift")
    mode_drift.stage_allowlist()
    _git(
        mode_drift.repository,
        "update-index",
        "--chmod=+x",
        "payload/a.txt",
    )
    _assert_rejected(
        mode_drift,
        "payload/a.txt|index|mode|100755",
        mode="index",
    )


def test_receipt_index_accepts_exact_source_head_plus_only_receipt_read_only(
    synthetic_repository: SyntheticRepository,
) -> None:
    synthetic_repository.prepare_receipt_index()
    before_tree = _tree_snapshot(synthetic_repository.repository)
    before_status = _git(
        synthetic_repository.repository,
        "status",
        "--porcelain=v1",
        "-z",
        "--untracked-files=all",
    ).stdout
    before_index = _git(
        synthetic_repository.repository, "ls-files", "--stage", "-z"
    ).stdout
    before_head = _git(synthetic_repository.repository, "rev-parse", "HEAD").stdout

    first = auditor.audit(synthetic_repository.repository, mode="receipt-index")
    second = auditor.audit(synthetic_repository.repository, mode="receipt-index")

    assert first == second
    assert first["status"] == "pass"
    assert first["mode"] == "receipt-index"
    assert first["git"]["head_verified"] is True
    assert first["git"]["head_entry_count"] == len(synthetic_repository.entries)
    assert first["git"]["index_entry_count"] == (len(synthetic_repository.entries) + 1)
    assert first["receipt"]["path"] == RECEIPT_REL
    assert first["receipt"]["git_mode"] == "100644"
    assert first["receipt"]["record_sha256"] == (_receipt_envelope()["record_sha256"])
    assert _tree_snapshot(synthetic_repository.repository) == before_tree
    assert (
        _git(
            synthetic_repository.repository,
            "status",
            "--porcelain=v1",
            "-z",
            "--untracked-files=all",
        ).stdout
        == before_status
    )
    assert (
        _git(synthetic_repository.repository, "ls-files", "--stage", "-z").stdout
        == before_index
    )
    assert (
        _git(synthetic_repository.repository, "rev-parse", "HEAD").stdout == before_head
    )


def test_receipt_index_requires_an_existing_head(
    synthetic_repository: SyntheticRepository,
) -> None:
    synthetic_repository.write_receipt()
    _assert_rejected(
        synthetic_repository,
        "existing|HEAD|unborn",
        mode="receipt-index",
    )


def test_receipt_index_requires_head_to_be_the_root_exact_tree(
    synthetic_repository: SyntheticRepository,
) -> None:
    synthetic_repository.commit_allowlist()
    _git(
        synthetic_repository.repository,
        "-c",
        "user.name=WaferQEq Test",
        "-c",
        "user.email=waferqeq-test@example.invalid",
        "commit",
        "--allow-empty",
        "--quiet",
        "-m",
        "same tree second commit",
    )
    synthetic_repository.write_receipt()
    _assert_rejected(
        synthetic_repository,
        "root commit|parents|HEAD",
        mode="receipt-index",
    )


def test_receipt_index_rechecks_root_parent_line_for_races(
    synthetic_repository: SyntheticRepository,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    synthetic_repository.prepare_receipt_index()
    original = auditor._run_git
    rev_list_calls = 0

    def raced(
        repository: Path,
        subcommand: str,
        arguments: tuple[str, ...] | list[str] = (),
        **kwargs: Any,
    ) -> subprocess.CompletedProcess[bytes]:
        nonlocal rev_list_calls
        result = original(
            repository,
            subcommand,
            arguments,
            **kwargs,
        )
        if subcommand == "rev-list":
            rev_list_calls += 1
            if rev_list_calls == 2:
                return subprocess.CompletedProcess(
                    args=result.args,
                    returncode=0,
                    stdout=b"f" * 40 + b"\n",
                    stderr=b"",
                )
        return result

    monkeypatch.setattr(auditor, "_run_git", raced)
    _assert_rejected(
        synthetic_repository,
        "HEAD changed during receipt-index audit",
        mode="receipt-index",
    )
    assert rev_list_calls == 2


def test_receipt_index_rejects_missing_receipt(
    synthetic_repository: SyntheticRepository,
) -> None:
    synthetic_repository.commit_allowlist()
    _assert_rejected(
        synthetic_repository,
        "receipt|absent|inaccessible|missing",
        mode="receipt-index",
    )


def test_receipt_index_rejects_missing_or_extra_head_source(
    tmp_path: Path,
) -> None:
    missing = SyntheticRepository.create(tmp_path / "missing-head-source")
    _git(
        missing.repository,
        "add",
        ".gitattributes",
        ALLOWLIST_REL,
        CLOSURES_REL,
        POLICY_REL,
        "payload/a.txt",
    )
    _git(
        missing.repository,
        "-c",
        "user.name=WaferQEq Test",
        "-c",
        "user.email=waferqeq-test@example.invalid",
        "commit",
        "--quiet",
        "-m",
        "incomplete source",
    )
    missing.write_receipt()
    _assert_rejected(
        missing,
        "HEAD tree|missing|payload/b.bin",
        mode="receipt-index",
    )

    extra = SyntheticRepository.create(tmp_path / "extra-head-source")
    extra.add_regular_file("not-allowlisted.txt", b"extra\n", allowlisted=False)
    extra.stage_allowlist()
    _git(extra.repository, "add", "not-allowlisted.txt")
    _git(
        extra.repository,
        "-c",
        "user.name=WaferQEq Test",
        "-c",
        "user.email=waferqeq-test@example.invalid",
        "commit",
        "--quiet",
        "-m",
        "source plus extra",
    )
    extra.write_receipt()
    _assert_rejected(
        extra,
        "HEAD tree|unexpected|not-allowlisted.txt",
        mode="receipt-index",
    )


def test_receipt_index_rejects_live_source_drift_from_head(
    synthetic_repository: SyntheticRepository,
) -> None:
    synthetic_repository.add_regular_file("README.md", b"committed\n")
    synthetic_repository.commit_allowlist()
    _write(synthetic_repository.repository / "README.md", b"live-drift\n")
    _git(synthetic_repository.repository, "add", "README.md")
    synthetic_repository.write_receipt()
    _assert_rejected(
        synthetic_repository,
        "HEAD tree blob|live reviewed source|README.md",
        mode="receipt-index",
    )


def test_receipt_index_rejects_receipt_already_in_head(
    synthetic_repository: SyntheticRepository,
) -> None:
    synthetic_repository.write_receipt(stage=False)
    synthetic_repository.stage_allowlist()
    _git(synthetic_repository.repository, "add", RECEIPT_REL)
    _git(
        synthetic_repository.repository,
        "-c",
        "user.name=WaferQEq Test",
        "-c",
        "user.email=waferqeq-test@example.invalid",
        "commit",
        "--quiet",
        "-m",
        "invalid source and receipt commit",
    )
    _assert_rejected(
        synthetic_repository,
        "receipt must be absent from HEAD",
        mode="receipt-index",
    )


def test_receipt_index_rejects_wrong_receipt_mode_or_blob(
    tmp_path: Path,
) -> None:
    wrong_mode = SyntheticRepository.create(tmp_path / "wrong-receipt-mode")
    wrong_mode.prepare_receipt_index()
    _git(
        wrong_mode.repository,
        "update-index",
        "--chmod=+x",
        RECEIPT_REL,
    )
    _assert_rejected(
        wrong_mode,
        "receipt|index mode|100755|policy",
        mode="receipt-index",
    )

    wrong_blob = SyntheticRepository.create(tmp_path / "wrong-receipt-blob")
    wrong_blob.prepare_receipt_index()
    wrong_blob.write_receipt(
        _receipt_bytes(live_blob_variant="different-valid-envelope"),
        stage=False,
    )
    _assert_rejected(
        wrong_blob,
        "receipt|index blob|working bytes",
        mode="receipt-index",
    )


@pytest.mark.parametrize(
    ("payload", "pattern"),
    [
        (_canonical_json({"arbitrary": True}), "envelope keys"),
        (_receipt_bytes(schema="wrong-schema"), "schema"),
        (_receipt_bytes(status="wrong-status"), "status"),
        (_receipt_bytes(version=1), "version|exact int 2"),
        (_receipt_bytes(version=True), "version|exact int 2"),
    ],
)
def test_receipt_index_rejects_wrong_package_v2_identity(
    tmp_path: Path,
    payload: bytes,
    pattern: str,
) -> None:
    synthetic = SyntheticRepository.create(
        tmp_path / f"wrong-package-{_sha256(payload)[:12]}"
    )
    synthetic.commit_allowlist()
    synthetic.write_receipt(payload)
    _assert_rejected(synthetic, pattern, mode="receipt-index")


def test_receipt_index_rejects_wrong_package_v2_hash_or_envelope(
    tmp_path: Path,
) -> None:
    wrong_hash = SyntheticRepository.create(tmp_path / "wrong-package-hash")
    wrong_hash.commit_allowlist()
    hash_envelope = _receipt_envelope()
    hash_envelope["record_sha256"] = "0" * 64
    wrong_hash.write_receipt(_canonical_json(hash_envelope))
    _assert_rejected(
        wrong_hash,
        "self-hash|record_sha256",
        mode="receipt-index",
    )

    wrong_envelope = SyntheticRepository.create(tmp_path / "wrong-package-envelope")
    wrong_envelope.commit_allowlist()
    envelope = _receipt_envelope()
    envelope["unexpected"] = True
    wrong_envelope.write_receipt(_canonical_json(envelope))
    _assert_rejected(
        wrong_envelope,
        "envelope keys",
        mode="receipt-index",
    )


def test_receipt_index_rejects_missing_or_extra_index_path(
    tmp_path: Path,
) -> None:
    missing_receipt = SyntheticRepository.create(tmp_path / "missing-index-receipt")
    missing_receipt.commit_allowlist()
    missing_receipt.write_receipt(stage=False)
    _assert_rejected(
        missing_receipt,
        "index|missing|package_v2",
        mode="receipt-index",
    )

    missing_source = SyntheticRepository.create(tmp_path / "missing-index-source")
    missing_source.prepare_receipt_index()
    _git(
        missing_source.repository,
        "rm",
        "--cached",
        "--quiet",
        "payload/a.txt",
    )
    _assert_rejected(
        missing_source,
        "index|missing|payload/a.txt",
        mode="receipt-index",
    )

    extra = SyntheticRepository.create(tmp_path / "extra-index-path")
    extra.prepare_receipt_index()
    extra.add_regular_file("not-allowlisted.txt", b"extra\n", allowlisted=False)
    _git(extra.repository, "add", "not-allowlisted.txt")
    _assert_rejected(
        extra,
        "index|unexpected|not-allowlisted.txt",
        mode="receipt-index",
    )


def test_receipt_index_rejects_noncanonical_or_symlink_receipt(
    tmp_path: Path,
) -> None:
    noncanonical = SyntheticRepository.create(tmp_path / "noncanonical-receipt")
    noncanonical.commit_allowlist()
    noncanonical.write_receipt(b'{ "record": true }\n')
    _assert_rejected(
        noncanonical,
        "receipt|canonical",
        mode="receipt-index",
    )

    symlink = SyntheticRepository.create(tmp_path / "symlink-receipt")
    symlink.commit_allowlist()
    target = symlink.repository / "receipt-target.json"
    _write(target, _canonical_json({"record": True}))
    receipt = symlink.repository / RECEIPT_REL
    receipt.parent.mkdir(parents=True, exist_ok=True)
    try:
        receipt.symlink_to(target)
    except OSError as error:
        pytest.skip(f"symlink creation unavailable: {error}")
    _git(symlink.repository, "add", RECEIPT_REL)
    _assert_rejected(
        symlink,
        "receipt|symlink|reparse",
        mode="receipt-index",
    )


def test_receipt_index_rejects_receipt_byte_transform_policy(
    synthetic_repository: SyntheticRepository,
) -> None:
    _write(
        synthetic_repository.repository / ".gitattributes",
        f"* -text\n{RECEIPT_REL} text\n".encode("ascii"),
    )
    support = next(
        record
        for record in synthetic_repository.closure["closures"]
        if record["id"] == SUPPORT_CLOSURE_ID
    )
    member_index = next(
        index
        for index, member in enumerate(support["members"])
        if member["path"] == ".gitattributes"
    )
    support["members"][member_index] = _member_record(
        synthetic_repository.repository,
        ".gitattributes",
        "root-no-transform-policy",
    )
    synthetic_repository.reseal_closures_and_refresh()
    synthetic_repository.commit_allowlist()
    synthetic_repository.write_receipt(stage=False)
    _assert_rejected(
        synthetic_repository,
        "receipt|attribute|text|transform",
        mode="receipt-index",
    )


def test_receipt_index_always_requires_approved_controls(
    synthetic_repository: SyntheticRepository,
) -> None:
    synthetic_repository.rewrite_policy(_set_pending_policy)
    with pytest.raises(auditor.AuditError, match="approved|review|pending"):
        auditor.audit(
            synthetic_repository.repository,
            mode="receipt-index",
            require_approved=False,
        )


def test_unapproved_policy_requires_explicit_library_opt_in(
    synthetic_repository: SyntheticRepository,
) -> None:
    synthetic_repository.rewrite_policy(_set_pending_policy)
    with pytest.raises(auditor.AuditError, match="approved|review|pending"):
        auditor.audit(synthetic_repository.repository, mode="prestage")
    result = auditor.audit(
        synthetic_repository.repository,
        mode="prestage",
        require_approved=False,
    )
    assert result["status"] == "pass"
    assert result["policy"]["status"] == "owner-review-pending"
    boundary = result["policy"]["source_release_boundary"]
    assert boundary["visibility"] == "internal"
    assert boundary["status"] == (
        "verified-internal-source-candidate-not-public-clearance"
    )
    assert boundary["public_release_policy_satisfied"] is False


def test_source_has_one_guarded_git_gateway_and_no_write_or_network_surface() -> None:
    source_path = Path(auditor.__file__).resolve()
    source = source_path.read_text(encoding="utf-8")
    tree = ast.parse(source, filename=str(source_path))

    expected_git_subcommands = frozenset(
        {
            "check-attr",
            "check-ignore",
            "hash-object",
            "ls-files",
            "ls-tree",
            "rev-list",
            "rev-parse",
        }
    )
    assert auditor.READ_ONLY_GIT_SUBCOMMANDS == expected_git_subcommands

    forbidden_import_roots = {
        "ftplib",
        "http",
        "paramiko",
        "requests",
        "socket",
        "urllib",
    }
    imported_roots: set[str] = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            imported_roots.update(alias.name.split(".", 1)[0] for alias in node.names)
        elif isinstance(node, ast.ImportFrom) and node.module is not None:
            imported_roots.add(node.module.split(".", 1)[0])
    assert imported_roots.isdisjoint(forbidden_import_roots)

    parent: dict[ast.AST, ast.AST] = {}
    for node in ast.walk(tree):
        for child in ast.iter_child_nodes(node):
            parent[child] = node

    subprocess_calls: list[ast.Call] = []
    forbidden_methods = {
        "chmod",
        "link_to",
        "mkdir",
        "rename",
        "replace",
        "rmdir",
        "symlink_to",
        "touch",
        "unlink",
        "write_bytes",
        "write_text",
    }
    forbidden_qualified_calls = {
        ("os", "makedirs"),
        ("os", "mkdir"),
        ("os", "popen"),
        ("os", "remove"),
        ("os", "removedirs"),
        ("os", "rename"),
        ("os", "replace"),
        ("os", "rmdir"),
        ("os", "system"),
        ("shutil", "copy"),
        ("shutil", "copy2"),
        ("shutil", "copyfile"),
        ("shutil", "copytree"),
        ("shutil", "move"),
        ("shutil", "rmtree"),
    }
    for node in ast.walk(tree):
        if not isinstance(node, ast.Call):
            continue
        function = node.func
        if (
            isinstance(function, ast.Attribute)
            and isinstance(function.value, ast.Name)
            and function.value.id == "subprocess"
            and function.attr == "run"
        ):
            subprocess_calls.append(node)
        if isinstance(function, ast.Attribute):
            assert function.attr not in forbidden_methods
            if isinstance(function.value, ast.Name):
                assert (
                    function.value.id,
                    function.attr,
                ) not in forbidden_qualified_calls
        if isinstance(function, ast.Name) and function.id == "open":
            mode_node: ast.AST | None = None
            if len(node.args) >= 2:
                mode_node = node.args[1]
            for keyword in node.keywords:
                if keyword.arg == "mode":
                    mode_node = keyword.value
            if isinstance(mode_node, ast.Constant) and isinstance(mode_node.value, str):
                assert not set(mode_node.value) & set("wax+")

    assert subprocess_calls
    for call in subprocess_calls:
        enclosing: ast.AST | None = call
        while enclosing is not None and not isinstance(
            enclosing,
            (ast.FunctionDef, ast.AsyncFunctionDef),
        ):
            enclosing = parent.get(enclosing)
        assert isinstance(enclosing, ast.FunctionDef)
        assert enclosing.name == "_run_git"
        shell_keywords = [
            keyword for keyword in call.keywords if keyword.arg == "shell"
        ]
        assert all(
            isinstance(keyword.value, ast.Constant) and keyword.value.value is False
            for keyword in shell_keywords
        )

    run_git = next(
        node
        for node in tree.body
        if isinstance(node, ast.FunctionDef) and node.name == "_run_git"
    )
    names_used = {node.id for node in ast.walk(run_git) if isinstance(node, ast.Name)}
    assert "READ_ONLY_GIT_SUBCOMMANDS" in names_used
