from __future__ import annotations

import importlib.util
from pathlib import Path
import subprocess
import sys

import pytest


REPO_ROOT = Path(__file__).resolve().parents[1]
TOOL_PATH = REPO_ROOT / "tools/build_git_source_closure.py"
SPEC = importlib.util.spec_from_file_location(
    "waferqeq_build_git_source_closure",
    TOOL_PATH,
)
assert SPEC is not None and SPEC.loader is not None
MODULE = importlib.util.module_from_spec(SPEC)
sys.modules[SPEC.name] = MODULE
SPEC.loader.exec_module(MODULE)


def _tree_record(mode: str, object_id: str, path: str) -> bytes:
    return f"{mode} blob {object_id}\t{path}".encode() + b"\0"


def test_source_entries_are_content_addressed_and_order_independent() -> None:
    object_ids = {
        "bin/run": "1" * 40,
        "latest": "2" * 40,
        "z.txt": "3" * 40,
    }
    first_listing = b"".join(
        (
            _tree_record("100644", object_ids["z.txt"], "z.txt"),
            _tree_record("100755", object_ids["bin/run"], "bin/run"),
            _tree_record("120000", object_ids["latest"], "latest"),
        )
    )
    second_listing = b"".join(
        (
            _tree_record("120000", object_ids["latest"], "latest"),
            _tree_record("100755", object_ids["bin/run"], "bin/run"),
            _tree_record("100644", object_ids["z.txt"], "z.txt"),
        )
    )
    blobs = {
        object_ids["bin/run"]: b"#!/bin/sh\n",
        object_ids["latest"]: b"z.txt",
        object_ids["z.txt"]: b"zeta\n",
    }

    first_members = MODULE.parse_git_tree_listing(first_listing)
    second_members = MODULE.parse_git_tree_listing(second_listing)
    first_entries = MODULE.source_entries_from_objects(first_members, blobs)
    second_entries = MODULE.source_entries_from_objects(second_members, blobs)

    assert first_entries == second_entries
    assert tuple(entry.path for entry in first_entries) == (
        "bin/run",
        "latest",
        "z.txt",
    )
    assert first_entries[0].git_mode == "100755"
    assert first_entries[1].git_mode == "120000"
    assert first_entries[1].link_target == "z.txt"
    assert first_entries[2].git_mode == "100644"
    assert all(len(entry.sha256) == 64 for entry in first_entries)


@pytest.mark.parametrize(
    "name",
    (
        "../escape",
        "/absolute",
        "a/../escape",
        "windows\\path",
    ),
)
def test_source_entries_reject_noncanonical_or_escaping_paths(name: str) -> None:
    payload = _tree_record("100644", "1" * 40, name)
    with pytest.raises(MODULE.SourceClosureError):
        MODULE.parse_git_tree_listing(payload)


def test_source_entries_reject_duplicate_paths_and_special_members() -> None:
    duplicate = b"".join(
        (
            _tree_record("100644", "1" * 40, "same"),
            _tree_record("100644", "2" * 40, "same"),
        )
    )
    with pytest.raises(MODULE.SourceClosureError, match="duplicate"):
        MODULE.parse_git_tree_listing(duplicate)

    special = f"160000 commit {'3' * 40}\tsubmodule".encode() + b"\0"
    with pytest.raises(MODULE.SourceClosureError, match="unsupported"):
        MODULE.parse_git_tree_listing(special)

    member = MODULE.GitTreeMember("missing", "100644", "4" * 40)
    with pytest.raises(MODULE.SourceClosureError, match="absent"):
        MODULE.source_entries_from_objects((member,), {})


def test_canonical_bytes_are_compact_ascii_and_stable() -> None:
    left = MODULE.canonical_bytes({"b": [2, 1], "a": "x"})
    right = MODULE.canonical_bytes({"a": "x", "b": [2, 1]})
    assert left == right == b'{"a":"x","b":[2,1]}'


def _git(repository: Path, *arguments: str) -> bytes:
    return subprocess.run(
        ("git", *arguments),
        cwd=repository,
        check=True,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
    ).stdout


def test_build_source_closure_uses_tagged_commit_not_dirty_worktree(
    tmp_path: Path,
) -> None:
    _git(tmp_path, "init", "-q")
    source = tmp_path / "source.txt"
    source.write_bytes(b"committed\n")
    _git(tmp_path, "add", "source.txt")
    _git(
        tmp_path,
        "-c",
        "user.name=WaferQEq Test",
        "-c",
        "user.email=test@example.invalid",
        "commit",
        "-q",
        "-m",
        "baseline",
    )
    _git(tmp_path, "tag", "sealed-v1")
    committed_payload = _git(tmp_path, "show", "HEAD:source.txt")

    first = MODULE.build_source_closure(
        tmp_path,
        revision="HEAD",
        tag="sealed-v1",
    )
    source.write_bytes(b"dirty working tree\n")
    (tmp_path / "untracked.txt").write_bytes(b"untracked\n")
    second = MODULE.build_source_closure(
        tmp_path,
        revision="HEAD",
        tag="sealed-v1",
    )

    assert first == second
    assert first["schema"] == MODULE.SCHEMA
    assert first["repository_tag"] == "sealed-v1"
    assert first["file_count"] == 1
    assert first["entries"][0]["path"] == "source.txt"
    assert first["entries"][0]["size_bytes"] == len(committed_payload)
    with pytest.raises(MODULE.SourceClosureError, match="git rev-parse"):
        MODULE.build_source_closure(
            tmp_path,
            revision="HEAD",
            tag="missing-tag",
        )
