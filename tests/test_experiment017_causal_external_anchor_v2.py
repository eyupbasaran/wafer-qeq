"""Synthetic tests for the cycle-free Experiment 017 external anchor v2."""

from __future__ import annotations

import ast
from collections.abc import Callable
from dataclasses import dataclass, field, replace
import json
import os
from pathlib import Path
import subprocess
from types import SimpleNamespace

import pytest

from tools import verify_experiment017_causal_external_anchor_v2 as anchor


SYNTHETIC_URL = "file:///synthetic/wafer-qeq.git"
CANONICAL_GITHUB_URL = "https://github.com/example/wafer-qeq.git"
C0 = "a" * 40
C1 = "b" * 40
C0_TREE = "c" * 40
C1_TREE = "d" * 40
PAYLOAD_RELATIVE_PATH = "src/synthetic_causal_source.py"


def _write(root: Path, relative: str, raw: bytes) -> Path:
    path = root.joinpath(*Path(relative).parts)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(raw)
    return path


def _canonical(value: object) -> bytes:
    return anchor.canonical_json_bytes(value) + b"\n"


def _synthetic_url_validator(value: str) -> str:
    if value != SYNTHETIC_URL:
        raise anchor.ExternalAnchorV2Error("unexpected synthetic URL")
    return value


def _tree_output(entries: dict[str, anchor.TreeEntry]) -> bytes:
    return b"".join(
        (f"{entry.mode} {entry.object_type} {entry.oid}\t{path}\0").encode("utf-8")
        for path, entry in sorted(
            entries.items(),
            key=lambda item: item[0].encode("utf-8"),
        )
    )


@dataclass(slots=True)
class SyntheticGit:
    root: Path
    c0_tree: dict[str, anchor.TreeEntry]
    c1_tree: dict[str, anchor.TreeEntry]
    blobs: dict[tuple[str, str], bytes]
    repository_url: str = SYNTHETIC_URL
    object_format: str = "sha1"
    head: str = C1
    parents: dict[str, list[str]] = field(default_factory=lambda: {C0: [], C1: [C0]})
    tree_oids: dict[str, str] = field(
        default_factory=lambda: {C0: C0_TREE, C1: C1_TREE}
    )
    shallow: bool = False
    rewrite_returncode: int = 1
    rewrite_stdout: bytes = b""
    remote_oid: str = C1
    remote_ref_override: str | None = None
    remote_extra_line: bool = False
    mutate_on_second_remote: Callable[[], None] | None = None
    calls: list[tuple[str, ...]] = field(default_factory=list)
    remote_calls: int = 0

    def __call__(
        self,
        arguments: tuple[str, ...],
    ) -> anchor.GitCommandResult:
        self.calls.append(arguments)
        if arguments == ("rev-parse", "--show-toplevel"):
            return anchor.GitCommandResult(
                0,
                f"{self.root.resolve()}\n".encode("ascii"),
                b"",
            )
        if arguments == ("rev-parse", "--show-object-format"):
            return anchor.GitCommandResult(
                0,
                f"{self.object_format}\n".encode("ascii"),
                b"",
            )
        if arguments == ("rev-parse", "--is-shallow-repository"):
            return anchor.GitCommandResult(
                0,
                b"true\n" if self.shallow else b"false\n",
                b"",
            )
        if arguments == ("rev-parse", "--verify", "HEAD^{commit}"):
            return anchor.GitCommandResult(
                0,
                f"{self.head}\n".encode("ascii"),
                b"",
            )
        if arguments[:4] == (
            "ls-tree",
            "-r",
            "-z",
            "--full-tree",
        ):
            commit = arguments[4]
            entries = (
                self.c0_tree if commit == C0 else self.c1_tree if commit == C1 else None
            )
            if entries is None:
                return anchor.GitCommandResult(1, b"", b"unknown commit")
            return anchor.GitCommandResult(0, _tree_output(entries), b"")
        if arguments[:2] == ("cat-file", "commit"):
            commit = arguments[2]
            tree = self.tree_oids.get(commit)
            parents = self.parents.get(commit)
            if tree is None or parents is None:
                return anchor.GitCommandResult(1, b"", b"unknown commit")
            parent_headers = b"".join(
                f"parent {parent}\n".encode("ascii") for parent in parents
            )
            raw = (
                f"tree {tree}\n".encode("ascii")
                + parent_headers
                + b"author Synthetic <synthetic@example.invalid> 0 +0000\n"
                + b"committer Synthetic <synthetic@example.invalid> 0 +0000\n\n"
                + b"synthetic commit\n"
            )
            return anchor.GitCommandResult(0, raw, b"")
        if arguments[:2] == ("cat-file", "blob"):
            requested_oid = arguments[2]
            for raw in self.blobs.values():
                if anchor.git_blob_oid(raw, self.object_format) == requested_oid:
                    return anchor.GitCommandResult(0, raw, b"")
            return anchor.GitCommandResult(1, b"", b"unknown blob")
        if arguments == (
            "config",
            "--local",
            "--name-only",
            "--get-regexp",
            "^url\\.",
        ):
            return anchor.GitCommandResult(
                self.rewrite_returncode,
                self.rewrite_stdout,
                b"",
            )
        if arguments == (
            "config",
            "--local",
            "--get-all",
            "remote.origin.url",
        ):
            return anchor.GitCommandResult(
                0,
                f"{self.repository_url}\n".encode("ascii"),
                b"",
            )
        if arguments[:3] == ("ls-remote", "--refs", "--exit-code"):
            self.remote_calls += 1
            if self.remote_calls % 2 == 0 and self.mutate_on_second_remote is not None:
                self.mutate_on_second_remote()
            requested_ref = arguments[4]
            observed_ref = (
                requested_ref
                if self.remote_ref_override is None
                else self.remote_ref_override
            )
            raw = f"{self.remote_oid}\t{observed_ref}\n".encode("ascii")
            if self.remote_extra_line:
                raw += f"{self.remote_oid}\trefs/tags/extra\n".encode("ascii")
            return anchor.GitCommandResult(0, raw, b"")
        raise AssertionError(f"unexpected Git query: {arguments!r}")


@dataclass(slots=True)
class SyntheticChain:
    root: Path
    layout: anchor.ExternalAnchorV2Layout
    git: SyntheticGit
    package_record: dict[str, object]
    source_bytes: dict[str, bytes]

    def rewrite_package(
        self,
        mutation: Callable[[dict[str, object]], None],
        *,
        canonical: bool = True,
        update_self_hash: bool = True,
    ) -> bytes:
        mutation(self.package_record)
        envelope = {
            "record": self.package_record,
            "record_sha256": (
                anchor.sha256_record(self.package_record)
                if update_self_hash
                else "0" * 64
            ),
            "record_sha256_scope": anchor.RECORD_SHA256_SCOPE,
        }
        raw = (
            _canonical(envelope)
            if canonical
            else json.dumps(envelope, indent=2).encode("ascii") + b"\n"
        )
        _write(
            self.root,
            anchor.PACKAGE_RECEIPT_RELATIVE_PATH,
            raw,
        )
        package_entry = anchor.TreeEntry(
            "100644",
            "blob",
            anchor.git_blob_oid(raw, "sha1"),
        )
        self.git.c1_tree[anchor.PACKAGE_RECEIPT_RELATIVE_PATH] = package_entry
        self.git.blobs[(C1, anchor.PACKAGE_RECEIPT_RELATIVE_PATH)] = raw
        return raw


def _disclosure_bytes() -> bytes:
    record = {
        "administrative_only": True,
        "schema": anchor.DISCLOSURE_SCHEMA,
        "status": anchor.DISCLOSURE_STATUS,
        "version": 1,
    }
    return _canonical(
        {
            "record": record,
            "record_sha256": anchor.sha256_record(record),
            "record_sha256_scope": anchor.RECORD_SHA256_SCOPE,
        }
    )


def _closure_bytes(
    source_bytes: dict[str, bytes],
) -> tuple[bytes, dict[str, object]]:
    members = []
    paths_and_roles = sorted(
        (
            (
                anchor.DISCLOSURE_RELATIVE_PATH,
                "sanitized-administrative-custody-disclosure",
            ),
            (PAYLOAD_RELATIVE_PATH, "synthetic-causal-source"),
        )
    )
    for ordinal, (path, role) in enumerate(paths_and_roles, start=1):
        raw = source_bytes[path]
        members.append(
            {
                "byte_count": len(raw),
                "git_mode": "100644",
                "ordinal": ordinal,
                "path": path,
                "role": role,
                "sha256": anchor.sha256_bytes(raw),
            }
        )
    body = {
        "authority_sha256_scope": (anchor.CLOSURE_AUTHORITY_SHA256_SCOPE),
        "file_count": len(members),
        "id": "synthetic-causal-runtime-v2",
        "member_inventory_sha256": anchor.sha256_bytes(
            anchor.canonical_json_bytes(members)
        ),
        "members": members,
    }
    closure = {
        "authority_sha256": anchor.sha256_record(body),
        **body,
    }
    manifest = {
        "closures": [closure],
        "schema": anchor.CLOSURE_SCHEMA,
        "version": 1,
    }
    return _canonical(manifest), closure


def _synthetic_chain(
    tmp_path: Path,
    *,
    repository_url: str = SYNTHETIC_URL,
) -> SyntheticChain:
    layout = anchor.ExternalAnchorV2Layout(root=tmp_path)
    source_bytes: dict[str, bytes] = {
        ".gitattributes": b"* -text\n",
        anchor.DISCLOSURE_RELATIVE_PATH: _disclosure_bytes(),
        PAYLOAD_RELATIVE_PATH: b"# synthetic causal source\n",
        anchor.VERIFIER_RELATIVE_PATH: b"# synthetic anchor verifier v2\n",
    }
    manifest_raw, closure = _closure_bytes(source_bytes)
    source_bytes[anchor.CLOSURE_MANIFEST_RELATIVE_PATH] = manifest_raw
    paths = sorted(
        {
            *source_bytes,
            anchor.ALLOWLIST_RELATIVE_PATH,
            anchor.POLICY_RELATIVE_PATH,
        },
        key=lambda item: item.encode("utf-8"),
    )
    allowlist_raw = ("\n".join(paths) + "\n").encode("utf-8")
    source_bytes[anchor.ALLOWLIST_RELATIVE_PATH] = allowlist_raw
    policy = {
        "allowlist": {
            "entry_count": len(paths),
            "path": anchor.ALLOWLIST_RELATIVE_PATH,
            "sha256": anchor.sha256_bytes(allowlist_raw),
        },
        "classifications": [
            {
                "id": "public-source-custody",
                "members": [{"git_mode": "100644", "path": path} for path in paths],
            }
        ],
        "prohibited": {
            "category_ids": ["private"],
            "path_rules": [],
        },
        "required_closure_manifests": [
            {
                "path": anchor.CLOSURE_MANIFEST_RELATIVE_PATH,
                "sha256": anchor.sha256_bytes(manifest_raw),
            }
        ],
        "required_closures": [
            {
                "authority_sha256": closure["authority_sha256"],
                "file_count": closure["file_count"],
                "id": closure["id"],
            }
        ],
        "review": {
            "decision": "approved",
            "reviewed_at_utc": "2026-07-28T00:00:00Z",
            "reviewer_identity": "synthetic-reviewer",
            "target": "synthetic-c0-root-source",
        },
        "schema": anchor.POLICY_SCHEMA,
        "status": "approved",
        "version": 1,
    }
    source_bytes[anchor.POLICY_RELATIVE_PATH] = _canonical(policy)
    for path, raw in source_bytes.items():
        _write(tmp_path, path, raw)

    c0_tree = {
        path: anchor.TreeEntry(
            "100644",
            "blob",
            anchor.git_blob_oid(raw, "sha1"),
        )
        for path, raw in source_bytes.items()
    }
    inventory = [
        {
            "byte_count": len(source_bytes[path]),
            "git_mode": c0_tree[path].mode,
            "git_oid": c0_tree[path].oid,
            "path": path,
            "sha256": anchor.sha256_bytes(source_bytes[path]),
        }
        for path in paths
    ]
    closure_summary = {
        "authority_sha256": closure["authority_sha256"],
        "authority_sha256_scope": closure["authority_sha256_scope"],
        "file_count": closure["file_count"],
        "id": closure["id"],
        "member_inventory_sha256": closure["member_inventory_sha256"],
    }
    disclosure_envelope = json.loads(source_bytes[anchor.DISCLOSURE_RELATIVE_PATH])
    package_record: dict[str, object] = {
        "c0_source_commit": {
            "commit_oid": C0,
            "git_object_format": "sha1",
            "parent_count": 0,
            "root_commit": True,
            "tree_oid": C0_TREE,
        },
        "campaign_a_administrative_custody_disclosure": {
            "byte_count": len(source_bytes[anchor.DISCLOSURE_RELATIVE_PATH]),
            "closure_ids": [closure["id"]],
            "file_sha256": anchor.sha256_bytes(
                source_bytes[anchor.DISCLOSURE_RELATIVE_PATH]
            ),
            "path": anchor.DISCLOSURE_RELATIVE_PATH,
            "record_sha256": disclosure_envelope["record_sha256"],
            "schema": anchor.DISCLOSURE_SCHEMA,
            "status": anchor.DISCLOSURE_STATUS,
            "version": 1,
        },
        "checks": {},
        "claim_boundary": {},
        "designs": [],
        "deterministic_runtime_environment": {},
        "execution_census": {},
        "mint_time_causal_outcome_census": {},
        "package_source_binding": {},
        "protocol": {},
        "protocol_m_preflight_receipt": {},
        "protocol_verification_receipt": {},
        "runner": {},
        "schema": anchor.PACKAGE_SCHEMA,
        "self_hash_security_scope": anchor.SELF_HASH_SCOPE,
        "source_custody": {
            "allowlist": {
                "byte_count": len(allowlist_raw),
                "entry_count": len(paths),
                "inventory_sha256": anchor.sha256_bytes(
                    anchor.canonical_json_bytes(inventory)
                ),
                "path": anchor.ALLOWLIST_RELATIVE_PATH,
                "sha256": anchor.sha256_bytes(allowlist_raw),
            },
            "closures": [closure_summary],
            "policy": {
                "byte_count": len(source_bytes[anchor.POLICY_RELATIVE_PATH]),
                "path": anchor.POLICY_RELATIVE_PATH,
                "schema": anchor.POLICY_SCHEMA,
                "sha256": anchor.sha256_bytes(
                    source_bytes[anchor.POLICY_RELATIVE_PATH]
                ),
                "status": "approved",
                "version": 1,
            },
            "required_closure_manifest": {
                "byte_count": len(manifest_raw),
                "closure_count": 1,
                "path": anchor.CLOSURE_MANIFEST_RELATIVE_PATH,
                "schema": anchor.CLOSURE_SCHEMA,
                "sha256": anchor.sha256_bytes(manifest_raw),
                "version": 1,
            },
            "source_tree_path_count": len(c0_tree),
        },
        "status": anchor.PACKAGE_STATUS,
        "version": 2,
    }
    package_raw = _canonical(
        {
            "record": package_record,
            "record_sha256": anchor.sha256_record(package_record),
            "record_sha256_scope": anchor.RECORD_SHA256_SCOPE,
        }
    )
    _write(
        tmp_path,
        anchor.PACKAGE_RECEIPT_RELATIVE_PATH,
        package_raw,
    )
    package_entry = anchor.TreeEntry(
        "100644",
        "blob",
        anchor.git_blob_oid(package_raw, "sha1"),
    )
    c1_tree = {
        **c0_tree,
        anchor.PACKAGE_RECEIPT_RELATIVE_PATH: package_entry,
    }
    blobs = {(C0, path): raw for path, raw in source_bytes.items()}
    blobs[(C1, anchor.PACKAGE_RECEIPT_RELATIVE_PATH)] = package_raw
    git = SyntheticGit(
        root=tmp_path,
        c0_tree=c0_tree,
        c1_tree=c1_tree,
        blobs=blobs,
        repository_url=repository_url,
    )
    return SyntheticChain(
        root=tmp_path,
        layout=layout,
        git=git,
        package_record=package_record,
        source_bytes=source_bytes,
    )


def _candidate(chain: SyntheticChain) -> bytes:
    return anchor.anchor_candidate_bytes(
        layout=chain.layout,
        git_runner=chain.git,
        repository_url_validator=_synthetic_url_validator,
    )


def test_candidate_and_retained_verification_bind_exact_c0_c1_c2(
    tmp_path: Path,
) -> None:
    chain = _synthetic_chain(tmp_path)
    before = {
        path.relative_to(tmp_path).as_posix(): path.read_bytes()
        for path in tmp_path.rglob("*")
        if path.is_file()
    }
    raw = _candidate(chain)
    envelope = json.loads(raw)
    record = envelope["record"]

    assert anchor.canonical_json_bytes(envelope) + b"\n" == raw
    assert record["schema"] == anchor.ANCHOR_SCHEMA
    assert record["source_chain"] == {
        "c0_commit_oid": C0,
        "c0_parent_count": 0,
        "c0_source_path_count": len(chain.git.c0_tree),
        "c0_tree_oid": C0_TREE,
        "c1_commit_oid": C1,
        "c1_parent_count": 1,
        "c1_parent_oid": C0,
        "c1_path_count": len(chain.git.c1_tree),
        "c1_tree_oid": C1_TREE,
        "receipt_only_transition": True,
    }
    expected_tag = anchor.TAG_PREFIX + anchor.sha256_bytes(
        chain.git.blobs[(C1, anchor.PACKAGE_RECEIPT_RELATIVE_PATH)]
    )
    assert record["external_git"]["ref"] == expected_tag
    assert record["external_git"]["c1_commit_oid"] == C1
    after_candidate = {
        path.relative_to(tmp_path).as_posix(): path.read_bytes()
        for path in tmp_path.rglob("*")
        if path.is_file()
    }
    assert after_candidate == before

    _write(tmp_path, anchor.ANCHOR_RELATIVE_PATH, raw)
    summary = anchor.verify_external_anchor(
        chain.layout.anchor_path,
        layout=chain.layout,
        git_runner=chain.git,
        repository_url_validator=_synthetic_url_validator,
    )
    assert summary == {
        "anchor_file_sha256": anchor.sha256_bytes(raw),
        "anchor_record_sha256": envelope["record_sha256"],
        "c0_commit_oid": C0,
        "c1_commit_oid": C1,
        "checks": anchor.VERIFICATION_CHECKS,
        "external_verifier_source_sha256": anchor.sha256_bytes(
            chain.source_bytes[anchor.VERIFIER_RELATIVE_PATH]
        ),
        "github_repository_url": SYNTHETIC_URL,
        "github_tag_ref": expected_tag,
        "package_receipt_file_sha256": record["package_receipt"]["file_sha256"],
        "package_receipt_record_sha256": record["package_receipt"]["record_sha256"],
        "schema": anchor.VERIFICATION_SCHEMA,
        "status": anchor.VERIFICATION_STATUS,
        "version": 2,
    }
    assert chain.git.remote_calls == 4
    assert {
        arguments[0] for arguments in chain.git.calls
    } <= anchor.READ_ONLY_GIT_SUBCOMMANDS


def test_candidate_refuses_existing_anchor_before_any_git_query(
    tmp_path: Path,
) -> None:
    chain = _synthetic_chain(tmp_path)
    _write(tmp_path, anchor.ANCHOR_RELATIVE_PATH, b"occupied\n")
    before_calls = list(chain.git.calls)
    with pytest.raises(anchor.ExternalAnchorV2Error, match="existing"):
        _candidate(chain)
    assert chain.git.calls == before_calls


@pytest.mark.parametrize(
    "path",
    (
        (
            "diagnostics/experiment017-primary-sham-local-windows-"
            "campaign-a-v1/lifecycle/preflight.json"
        ),
        (
            "DIAGNOSTICS/EXPERIMENT017-PRIMARY-SHAM-LOCAL-WINDOWS-"
            "CAMPAIGN-A-V1/SHARDS/0000.JSON"
        ),
        *sorted(anchor.KNOWN_PRIVACY_BEARING_C0_PATHS),
        *(path.upper() for path in sorted(anchor.KNOWN_PRIVACY_BEARING_C0_PATHS)),
    ),
)
def test_allowlist_nonoverridably_rejects_privacy_bearing_paths(
    path: str,
) -> None:
    required = {
        ".gitattributes",
        anchor.ALLOWLIST_RELATIVE_PATH,
        anchor.POLICY_RELATIVE_PATH,
        anchor.CLOSURE_MANIFEST_RELATIVE_PATH,
        anchor.DISCLOSURE_RELATIVE_PATH,
        anchor.VERIFIER_RELATIVE_PATH,
        path,
    }
    raw = (
        "\n".join(sorted(required, key=lambda item: item.encode("utf-8"))) + "\n"
    ).encode("utf-8")
    with pytest.raises(anchor.ExternalAnchorV2Error, match="privacy-bearing"):
        anchor._parse_allowlist(raw)


@pytest.mark.parametrize(
    "mutation",
    (
        "c0-not-root",
        "c1-wrong-parent",
        "c1-two-parents",
        "package-in-c0",
        "anchor-in-c0",
        "anchor-in-c1",
        "c0-missing-path",
        "c0-extra-path",
        "c0-nonblob",
        "c1-source-oid-drift",
        "c1-source-mode-drift",
        "c1-extra-path",
        "package-missing-c1",
        "package-wrong-mode",
        "shallow-repository",
    ),
)
def test_candidate_rejects_every_invalid_commit_transition(
    tmp_path: Path,
    mutation: str,
) -> None:
    chain = _synthetic_chain(tmp_path)
    payload_entry = chain.git.c0_tree[PAYLOAD_RELATIVE_PATH]
    extra = "unexpected/private.txt"
    if mutation == "c0-not-root":
        chain.git.parents[C0] = ["e" * 40]
    elif mutation == "c1-wrong-parent":
        chain.git.parents[C1] = ["e" * 40]
    elif mutation == "c1-two-parents":
        chain.git.parents[C1] = [C0, "e" * 40]
    elif mutation == "package-in-c0":
        chain.git.c0_tree[anchor.PACKAGE_RECEIPT_RELATIVE_PATH] = chain.git.c1_tree[
            anchor.PACKAGE_RECEIPT_RELATIVE_PATH
        ]
    elif mutation == "anchor-in-c0":
        chain.git.c0_tree[anchor.ANCHOR_RELATIVE_PATH] = payload_entry
    elif mutation == "anchor-in-c1":
        chain.git.c1_tree[anchor.ANCHOR_RELATIVE_PATH] = payload_entry
    elif mutation == "c0-missing-path":
        chain.git.c0_tree.pop(PAYLOAD_RELATIVE_PATH)
    elif mutation == "c0-extra-path":
        chain.git.c0_tree[extra] = payload_entry
    elif mutation == "c0-nonblob":
        chain.git.c0_tree[PAYLOAD_RELATIVE_PATH] = anchor.TreeEntry(
            "120000",
            "blob",
            payload_entry.oid,
        )
    elif mutation == "c1-source-oid-drift":
        chain.git.c1_tree[PAYLOAD_RELATIVE_PATH] = anchor.TreeEntry(
            "100644",
            "blob",
            "e" * 40,
        )
    elif mutation == "c1-source-mode-drift":
        chain.git.c1_tree[PAYLOAD_RELATIVE_PATH] = anchor.TreeEntry(
            "100755",
            "blob",
            payload_entry.oid,
        )
    elif mutation == "c1-extra-path":
        chain.git.c1_tree[extra] = payload_entry
    elif mutation == "package-missing-c1":
        chain.git.c1_tree.pop(anchor.PACKAGE_RECEIPT_RELATIVE_PATH)
    elif mutation == "package-wrong-mode":
        package = chain.git.c1_tree[anchor.PACKAGE_RECEIPT_RELATIVE_PATH]
        chain.git.c1_tree[anchor.PACKAGE_RECEIPT_RELATIVE_PATH] = anchor.TreeEntry(
            "100755", "blob", package.oid
        )
    else:
        chain.git.shallow = True

    with pytest.raises(anchor.ExternalAnchorV2Error):
        _candidate(chain)


@pytest.mark.parametrize(
    "mutation",
    (
        "wrong-c0-commit",
        "wrong-c0-tree",
        "nonroot-claim",
        "wrong-allowlist-inventory",
        "wrong-policy-hash",
        "wrong-closure-authority",
        "wrong-source-path-count",
        "wrong-disclosure-hash",
        "missing-disclosure-closure",
        "wrong-package-status",
        "wrong-package-version",
        "extra-top-level-key",
        "forbidden-c1-key",
        "wrong-self-hash",
        "noncanonical-package",
    ),
)
def test_candidate_rejects_coherently_rehashed_package_contract_tampering(
    tmp_path: Path,
    mutation: str,
) -> None:
    chain = _synthetic_chain(tmp_path)

    def mutate(record: dict[str, object]) -> None:
        c0 = record["c0_source_commit"]
        custody = record["source_custody"]
        disclosure = record["campaign_a_administrative_custody_disclosure"]
        assert isinstance(c0, dict)
        assert isinstance(custody, dict)
        assert isinstance(disclosure, dict)
        if mutation == "wrong-c0-commit":
            c0["commit_oid"] = "e" * 40
        elif mutation == "wrong-c0-tree":
            c0["tree_oid"] = "e" * 40
        elif mutation == "nonroot-claim":
            c0["root_commit"] = False
        elif mutation == "wrong-allowlist-inventory":
            assert isinstance(custody["allowlist"], dict)
            custody["allowlist"]["inventory_sha256"] = "0" * 64
        elif mutation == "wrong-policy-hash":
            assert isinstance(custody["policy"], dict)
            custody["policy"]["sha256"] = "0" * 64
        elif mutation == "wrong-closure-authority":
            assert isinstance(custody["closures"], list)
            custody["closures"][0]["authority_sha256"] = "0" * 64
        elif mutation == "wrong-source-path-count":
            custody["source_tree_path_count"] += 1
        elif mutation == "wrong-disclosure-hash":
            disclosure["file_sha256"] = "0" * 64
        elif mutation == "missing-disclosure-closure":
            disclosure["closure_ids"] = []
        elif mutation == "wrong-package-status":
            record["status"] = "not-sealed"
        elif mutation == "wrong-package-version":
            record["version"] = 1
        elif mutation == "extra-top-level-key":
            record["unexpected"] = True
        elif mutation == "forbidden-c1-key":
            record["c1_commit_oid"] = C1

    chain.rewrite_package(
        mutate,
        canonical=mutation != "noncanonical-package",
        update_self_hash=mutation != "wrong-self-hash",
    )
    with pytest.raises(anchor.ExternalAnchorV2Error):
        _candidate(chain)


@pytest.mark.parametrize(
    "mutation",
    (
        "closure-live-drift",
        "closure-committed-drift",
        "disclosure-live-drift",
        "policy-live-drift",
        "manifest-live-drift",
        "verifier-live-drift",
    ),
)
def test_candidate_rejects_committed_or_live_source_drift(
    tmp_path: Path,
    mutation: str,
) -> None:
    chain = _synthetic_chain(tmp_path)
    if mutation == "closure-live-drift":
        _write(tmp_path, PAYLOAD_RELATIVE_PATH, b"# live drift\n")
    elif mutation == "closure-committed-drift":
        drift = b"# committed drift\n"
        chain.git.blobs[(C0, PAYLOAD_RELATIVE_PATH)] = drift
        chain.git.c0_tree[PAYLOAD_RELATIVE_PATH] = anchor.TreeEntry(
            "100644",
            "blob",
            anchor.git_blob_oid(drift, "sha1"),
        )
    elif mutation == "disclosure-live-drift":
        _write(
            tmp_path,
            anchor.DISCLOSURE_RELATIVE_PATH,
            _disclosure_bytes() + b"x",
        )
    elif mutation == "policy-live-drift":
        _write(
            tmp_path,
            anchor.POLICY_RELATIVE_PATH,
            chain.source_bytes[anchor.POLICY_RELATIVE_PATH] + b"x",
        )
    elif mutation == "manifest-live-drift":
        _write(
            tmp_path,
            anchor.CLOSURE_MANIFEST_RELATIVE_PATH,
            chain.source_bytes[anchor.CLOSURE_MANIFEST_RELATIVE_PATH] + b"x",
        )
    else:
        _write(
            tmp_path,
            anchor.VERIFIER_RELATIVE_PATH,
            b"# verifier drift\n",
        )
    with pytest.raises(anchor.ExternalAnchorV2Error):
        _candidate(chain)


@pytest.mark.parametrize(
    "mutation",
    (
        "wrong-remote-oid",
        "wrong-remote-ref",
        "multiple-remote-lines",
        "local-url-rewrite",
        "multiple-origin-urls",
        "unsupported-object-format",
    ),
)
def test_candidate_rejects_remote_and_repository_identity_drift(
    tmp_path: Path,
    mutation: str,
) -> None:
    chain = _synthetic_chain(tmp_path)
    if mutation == "wrong-remote-oid":
        chain.git.remote_oid = "e" * 40
    elif mutation == "wrong-remote-ref":
        chain.git.remote_ref_override = "refs/tags/not-purpose-bound"
    elif mutation == "multiple-remote-lines":
        chain.git.remote_extra_line = True
    elif mutation == "local-url-rewrite":
        chain.git.rewrite_returncode = 0
        chain.git.rewrite_stdout = b"url.file:///attacker.git.insteadof\n"
    elif mutation == "multiple-origin-urls":
        chain.git.repository_url = f"{SYNTHETIC_URL}\nfile:///second.git"
    else:
        chain.git.object_format = "md5"
    with pytest.raises(anchor.ExternalAnchorV2Error):
        _candidate(chain)


@pytest.mark.parametrize(
    "repository_url",
    (
        "https://user@github.com/example/wafer-qeq.git",
        "https://github.com:443/example/wafer-qeq.git",
        "https://GITHUB.com/example/wafer-qeq.git",
        "https://github.com/example/wafer-qeq",
        "https://github.com/example/wafer-qeq.git?x=1",
        "https://github.com:invalid/example/wafer-qeq.git",
    ),
)
def test_default_policy_rejects_noncanonical_github_urls(
    tmp_path: Path,
    repository_url: str,
) -> None:
    chain = _synthetic_chain(
        tmp_path,
        repository_url=repository_url,
    )
    with pytest.raises(anchor.ExternalAnchorV2Error):
        anchor.anchor_candidate_bytes(
            layout=chain.layout,
            git_runner=chain.git,
        )


@pytest.mark.parametrize("target", ("package", "closure", "remote"))
def test_second_resolution_and_end_rereads_reject_races(
    tmp_path: Path,
    target: str,
) -> None:
    chain = _synthetic_chain(tmp_path)

    def mutate() -> None:
        if target == "package":
            _write(
                tmp_path,
                anchor.PACKAGE_RECEIPT_RELATIVE_PATH,
                chain.git.blobs[(C1, anchor.PACKAGE_RECEIPT_RELATIVE_PATH)] + b"x",
            )
        elif target == "closure":
            _write(tmp_path, PAYLOAD_RELATIVE_PATH, b"# raced\n")
        else:
            chain.git.remote_oid = "e" * 40

    chain.git.mutate_on_second_remote = mutate
    with pytest.raises(anchor.ExternalAnchorV2Error):
        _candidate(chain)


def test_retained_anchor_mutation_and_anchor_end_reread_fail_closed(
    tmp_path: Path,
) -> None:
    chain = _synthetic_chain(tmp_path)
    raw = _candidate(chain)
    anchor_path = _write(tmp_path, anchor.ANCHOR_RELATIVE_PATH, raw)
    mutated = json.loads(raw)
    mutated["record"]["source_chain"]["c0_commit_oid"] = "e" * 40
    mutated["record_sha256"] = anchor.sha256_record(mutated["record"])
    anchor_path.write_bytes(_canonical(mutated))
    with pytest.raises(anchor.ExternalAnchorV2Error):
        anchor.verify_external_anchor(
            anchor_path,
            layout=chain.layout,
            git_runner=chain.git,
            repository_url_validator=_synthetic_url_validator,
        )

    anchor_path.write_bytes(raw)
    chain.git.remote_calls = 0

    def race_anchor() -> None:
        anchor_path.write_bytes(raw + b"x")

    chain.git.mutate_on_second_remote = race_anchor
    with pytest.raises(anchor.ExternalAnchorV2Error):
        anchor.verify_external_anchor(
            anchor_path,
            layout=chain.layout,
            git_runner=chain.git,
            repository_url_validator=_synthetic_url_validator,
        )


def test_production_root_forbids_layout_or_dependency_injection() -> None:
    layout = anchor.production_layout()

    def runner(
        _arguments: tuple[str, ...],
    ) -> anchor.GitCommandResult:
        return anchor.GitCommandResult(0, b"", b"")

    redirected = replace(
        layout,
        anchor_relative_path="elsewhere/anchor-v2.json",
    )
    with pytest.raises(anchor.ExternalAnchorV2Error, match="canonical"):
        anchor.anchor_candidate_bytes(layout=redirected)
    with pytest.raises(anchor.ExternalAnchorV2Error, match="injection"):
        anchor.anchor_candidate_bytes(layout=layout, git_runner=runner)
    with pytest.raises(anchor.ExternalAnchorV2Error, match="injection"):
        anchor.verify_external_anchor(
            layout.anchor_path,
            layout=layout,
            git_runner=runner,
        )


def test_injected_git_output_caps_fail_closed(tmp_path: Path) -> None:
    chain = _synthetic_chain(tmp_path)

    def oversized(
        _arguments: tuple[str, ...],
    ) -> anchor.GitCommandResult:
        return anchor.GitCommandResult(
            0,
            b"x" * (anchor.MAX_GIT_STDOUT_BYTES + 1),
            b"",
        )

    with pytest.raises(anchor.ExternalAnchorV2Error):
        anchor.anchor_candidate_bytes(
            layout=chain.layout,
            git_runner=oversized,
            repository_url_validator=_synthetic_url_validator,
        )


def test_production_runner_scrubs_git_credentials_and_uses_no_shell(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    chain = _synthetic_chain(tmp_path)
    observed: dict[str, object] = {}
    monkeypatch.setenv("GIT_DIR", str(tmp_path / "attacker.git"))
    monkeypatch.setenv("GIT_ASKPASS", str(tmp_path / "steal.exe"))
    monkeypatch.setenv("SSH_ASKPASS", str(tmp_path / "steal-ssh.exe"))
    monkeypatch.setenv("SSH_ASKPASS_REQUIRE", "force")
    monkeypatch.setattr(anchor, "MAX_GIT_STDOUT_BYTES", 4)

    def fake_run(
        command: tuple[str, ...],
        **kwargs: object,
    ) -> SimpleNamespace:
        observed["command"] = command
        observed.update(kwargs)
        stdout = kwargs["stdout"]
        assert hasattr(stdout, "write")
        stdout.write(b"12345")
        stdout.flush()
        return SimpleNamespace(returncode=0)

    monkeypatch.setattr(anchor.subprocess, "run", fake_run)
    runner = anchor._subprocess_git_runner(chain.layout)
    with pytest.raises(anchor.ExternalAnchorV2Error, match="output"):
        anchor._run_git(
            runner,
            ("rev-parse", "--show-object-format"),
            context="synthetic cap",
        )
    environment = observed["env"]
    assert isinstance(environment, dict)
    assert "GIT_DIR" not in environment
    assert "GIT_ASKPASS" not in environment
    assert "SSH_ASKPASS" not in environment
    assert "SSH_ASKPASS_REQUIRE" not in environment
    assert environment["GIT_TERMINAL_PROMPT"] == "0"
    assert environment["GCM_INTERACTIVE"] == "Never"
    assert environment["GIT_CONFIG_GLOBAL"] == os.devnull
    assert environment["GIT_CONFIG_NOSYSTEM"] == "1"
    assert environment["GIT_NO_REPLACE_OBJECTS"] == "1"
    assert environment["GIT_OPTIONAL_LOCKS"] == "0"
    assert environment["HOME"] == environment["GIT_CEILING_DIRECTORIES"]
    assert environment["USERPROFILE"] == environment["HOME"]
    assert environment["XDG_CONFIG_HOME"] == environment["HOME"]
    assert observed["shell"] is False


def _real_git(repository: Path, *arguments: str) -> bytes:
    return subprocess.run(
        ("git", "-C", str(repository), *arguments),
        check=True,
        capture_output=True,
        timeout=10,
    ).stdout


def _real_commit(repository: Path, message: str) -> str:
    _real_git(repository, "add", "payload.txt")
    _real_git(
        repository,
        "-c",
        "user.name=Synthetic Test",
        "-c",
        "user.email=synthetic@example.invalid",
        "commit",
        "--quiet",
        "-m",
        message,
    )
    return _real_git(repository, "rev-parse", "HEAD").decode("ascii").strip()


def test_production_git_runner_ignores_replace_object_virtualization(
    tmp_path: Path,
) -> None:
    repository = tmp_path / "replace-repository"
    repository.mkdir()
    _real_git(repository, "init", "--quiet")
    payload = _write(repository, "payload.txt", b"original\n")
    original_commit = _real_commit(repository, "original")
    original_tree = (
        _real_git(
            repository,
            "--no-replace-objects",
            "rev-parse",
            f"{original_commit}^{{tree}}",
        )
        .decode("ascii")
        .strip()
    )

    payload.write_bytes(b"replacement\n")
    replacement_commit = _real_commit(repository, "replacement")
    replacement_tree = (
        _real_git(
            repository,
            "--no-replace-objects",
            "rev-parse",
            f"{replacement_commit}^{{tree}}",
        )
        .decode("ascii")
        .strip()
    )
    assert replacement_tree != original_tree
    _real_git(repository, "replace", original_commit, replacement_commit)
    assert (
        _real_git(repository, "rev-parse", f"{original_commit}^{{tree}}")
        .decode("ascii")
        .strip()
        == replacement_tree
    )

    layout = replace(anchor.production_layout(), root=repository)
    runner = anchor._subprocess_git_runner(layout)
    tree_oid, parents = anchor._commit_metadata(
        runner,
        original_commit,
        object_format="sha1",
        context="replacement-disabled raw commit",
    )
    assert tree_oid == original_tree
    assert parents == []
    tree = anchor._tree_map(
        runner,
        original_commit,
        object_format="sha1",
        context="replacement-disabled tree",
    )
    assert tree["payload.txt"].oid == anchor.git_blob_oid(b"original\n", "sha1")


def test_raw_commit_headers_defeat_shallow_parent_suppression(
    tmp_path: Path,
) -> None:
    repository = tmp_path / "shallow-repository"
    repository.mkdir()
    _real_git(repository, "init", "--quiet")
    payload = _write(repository, "payload.txt", b"parent\n")
    parent = _real_commit(repository, "parent")
    payload.write_bytes(b"child\n")
    child = _real_commit(repository, "child")
    git_directory = (
        _real_git(
            repository,
            "rev-parse",
            "--absolute-git-dir",
        )
        .decode("utf-8")
        .strip()
    )
    Path(git_directory, "shallow").write_text(f"{child}\n", encoding="ascii")
    assert (
        _real_git(repository, "rev-list", "--parents", "-n", "1", child)
        .decode("ascii")
        .strip()
        == child
    )

    layout = replace(anchor.production_layout(), root=repository)
    runner = anchor._subprocess_git_runner(layout)
    shallow = anchor._single_line(
        anchor._run_git(
            runner,
            ("rev-parse", "--is-shallow-repository"),
            context="real shallow query",
        ).stdout,
        context="real shallow query",
    )
    _tree, parents = anchor._commit_metadata(
        runner,
        child,
        object_format="sha1",
        context="raw shallow child commit",
    )
    assert shallow == "true"
    assert parents == [parent]


def test_handle_bound_read_rejects_path_descriptor_identity_mismatch(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    target = _write(tmp_path, "target.txt", b"target-bytes\n")
    redirected = _write(tmp_path, "redirected.txt", b"outside-data\n")
    real_open = anchor.os.open

    def swapped_open(_path: object, flags: int) -> int:
        return real_open(redirected, flags)

    monkeypatch.setattr(anchor.os, "open", swapped_open)
    with pytest.raises(anchor.ExternalAnchorV2Error, match="redirected"):
        anchor._read_regular_bounded(
            target,
            byte_limit=1024,
            context="swapped path read",
        )


def test_git_gateway_rejects_mutating_or_arbitrary_queries() -> None:
    calls: list[tuple[str, ...]] = []

    def runner(
        arguments: tuple[str, ...],
    ) -> anchor.GitCommandResult:
        calls.append(arguments)
        return anchor.GitCommandResult(0, b"", b"")

    for arguments in (
        ("commit", "-m", "forbidden"),
        ("tag", "forbidden"),
        ("fetch", "origin"),
        ("rev-parse", "--verify", "refs/tags/arbitrary"),
        ("rev-parse", "--verify", "--end-of-options", f"{C0}^{{tree}}"),
        ("ls-tree", "-r", "-z", "--full-tree", "HEAD"),
        ("cat-file", "commit", "HEAD"),
        ("cat-file", "blob", f"{C0}:{PAYLOAD_RELATIVE_PATH}"),
        (
            "ls-remote",
            "--refs",
            "--exit-code",
            SYNTHETIC_URL,
            "refs/heads/main",
        ),
    ):
        with pytest.raises(anchor.ExternalAnchorV2Error):
            anchor._run_git(
                runner,
                arguments,
                context="forbidden query",
            )
    assert calls == []


def test_source_has_one_guarded_read_only_gateway_and_safe_ast() -> None:
    source_path = Path(anchor.__file__).resolve()
    source = source_path.read_text(encoding="utf-8")
    tree = ast.parse(source, filename=str(source_path))
    imports: set[str] = set()
    direct_runner_calls = []
    subprocess_calls = []
    file_write_calls = []
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            imports.update(alias.name for alias in node.names)
        elif isinstance(node, ast.ImportFrom) and node.module is not None:
            imports.add(node.module)
        if isinstance(node, ast.Call):
            if isinstance(node.func, ast.Name) and node.func.id == "runner":
                direct_runner_calls.append(node)
            if (
                isinstance(node.func, ast.Attribute)
                and isinstance(node.func.value, ast.Name)
                and node.func.value.id == "subprocess"
                and node.func.attr == "run"
            ):
                subprocess_calls.append(node)
            if isinstance(node.func, ast.Attribute) and node.func.attr in {
                "mkdir",
                "rename",
                "replace",
                "symlink_to",
                "touch",
                "unlink",
                "write_bytes",
                "write_text",
            }:
                file_write_calls.append(node)
    assert not imports & {
        "ftplib",
        "paramiko",
        "requests",
        "shutil",
        "socket",
    }
    assert len(direct_runner_calls) == 1
    gateway = next(
        node
        for node in tree.body
        if isinstance(node, ast.FunctionDef) and node.name == "_run_git"
    )
    assert direct_runner_calls[0] in set(ast.walk(gateway))
    assert len(subprocess_calls) == 1
    assert file_write_calls == []
    assert anchor.READ_ONLY_GIT_SUBCOMMANDS == {
        "cat-file",
        "config",
        "ls-remote",
        "ls-tree",
        "rev-parse",
    }
    assert "--git-runner" not in source
    assert "--repository-url-validator" not in source
    assert "shell=True" not in source


def test_production_receipts_remain_absent() -> None:
    assert not (anchor.ROOT / anchor.PACKAGE_RECEIPT_RELATIVE_PATH).exists()
    assert not (anchor.ROOT / anchor.ANCHOR_RELATIVE_PATH).exists()
