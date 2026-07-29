#!/usr/bin/env python3
"""Qualify the frozen Experiment016 D0 source without executing D0.

This collector is intentionally separate from the G1 source gate.  Its only
children are three fixed development-tool commands: two Ruff checks and one
pytest selection.  Git is queried through a fixed read-only command set.
There is no compiler, appliance, simulator, runtime, or network launch path.
"""

from __future__ import annotations

import argparse
from datetime import datetime, timezone
import hashlib
import importlib.util
import json
import os
from pathlib import Path, PurePosixPath
import shutil
import signal
import stat
import subprocess
import sys
import tempfile
from types import ModuleType
from typing import Final
import xml.etree.ElementTree as ElementTree


RECEIPT_SCHEMA: Final = "waferqeq.experiment016.d0-source-gate-receipt.v1"
RECEIPT_VERSION: Final = 1
CONTRACT_SCHEMA: Final = "waferqeq.exp016.d0-compiler-observation-contract.v1"
CONTRACT_VERSION: Final = 1
CONTRACT_PATH: Final = "provenance/d0/exp016-d0-compiler-observation-contract-v2.json"
MANIFEST_PATH: Final = "provenance/d0/exp016-d0-source-manifest-v2.jsonl"
MANIFEST_TOOL_PATH: Final = "tools/build_exp016_g1_source_manifest.py"
RUNNER_PATH: Final = "tools/run_exp016_d0_source_gate.py"

EXPECTED_ORIGIN: Final = "https://github.com/eyupbasaran/wafer-qeq.git"
EXPECTED_SOURCE_TAG: Final = "private-d0-exp016-source-v2"
EXPECTED_QUALIFICATION_TAG: Final = "private-d0-exp016-qualified-v2"
PARENT_G1S_TAG: Final = "private-g1-exp016-source-v4"
PARENT_G1S_TAG_OBJECT: Final = "1954d4da2979b12153c5404548ad7753a5a7e402"
PARENT_G1S_COMMIT: Final = "6690c1571445c067ae705d8c18ea8cb67495e21b"
PARENT_G1S_TREE: Final = "3fabe660644a0c54d6e4ff2752fbf107105d2e6d"

CONTRACT_TOP_LEVEL_KEYS: Final = frozenset(
    {
        "schema",
        "version",
        "state",
        "owner",
        "authority",
        "repository",
        "predecessor_evidence",
        "platform",
        "host_controls",
        "environment_policy",
        "external_tcb",
        "compiler_observation_plan",
        "receipt_policy",
    }
)
REPOSITORY_KEYS: Final = frozenset(
    {
        "visibility",
        "origin",
        "source_tag",
        "qualification_tag",
        "parent_g1s_tag",
        "parent_g1s_tag_object",
        "parent_g1s_commit",
        "parent_g1s_tree",
        "source_manifest_path",
        "source_manifest_sha256",
        "source_manifest_records_sha256",
        "source_manifest_size_bytes",
        "source_manifest_entry_count",
        "parent_v4_diff_allowlist",
        "control_bindings",
    }
)

D0_AUTHORITY: Final = {
    "chemistry_claim": False,
    "compile_promotion": False,
    "compiler_observation": True,
    "cycle_claim": False,
    "execution": False,
    "independent_scientific_result": False,
    "materialization": False,
    "performance_claim": False,
    "production_claim": False,
    "runtime_launch": False,
    "simulator_launch": False,
    "timing_analysis": False,
    "trusted_compile": False,
    "wse_launch": False,
}
SOURCE_ONLY_AUTHORITY: Final = {name: False for name in D0_AUTHORITY}

CONTROL_PATHS: Final = {
    "g1l_collector": "tools/run_exp016_g1l_host_qualification.py",
    "g1l_contract": "experiments/016_generic_csl_backend/g1l_contract.py",
    "g1l_frozen_contract": ("provenance/g1/exp016-g1l-sdk-runtime-contract-v1.json"),
    "g1l_verifier": ("tools/verify_exp016_g1l_host_qualification_receipt.py"),
    "importer": "experiments/016_generic_csl_backend/observe_compile_v2.py",
    "parser": "experiments/016_generic_csl_backend/compiler_facts_v2.py",
    "receipt_contract_module": ("experiments/016_generic_csl_backend/d0_contract.py"),
    "runner": "tools/run_exp016_d0_compiler_observation.py",
    "source_manifest_builder": MANIFEST_TOOL_PATH,
    "verifier": "tools/verify_exp016_d0_compiler_observation_receipt.py",
    "version_probe": "tools/exp016_cslc_version_probe_v1",
    "worker": "experiments/016_generic_csl_backend/compile_development.py",
}

D0_TEST_FILES: Final = (
    "tests/test_experiment016_d0_contract.py",
    "tests/test_experiment016_d0_runner.py",
    "tests/test_experiment016_d0_receipt_verifier.py",
    "tests/test_experiment016_d0_source_receipt_verifier.py",
    "tests/test_experiment016_d0_source_gate.py",
    "tests/test_experiment016_d0_source_controls.py",
)
D0_SOURCE_FILES: Final = (
    "experiments/016_generic_csl_backend/d0_contract.py",
    "tools/run_exp016_d0_compiler_observation.py",
    "tools/verify_exp016_d0_compiler_observation_receipt.py",
    "tools/verify_exp016_d0_source_receipt.py",
    RUNNER_PATH,
)
RUFF_FILES: Final = D0_SOURCE_FILES + D0_TEST_FILES
COMMAND_NAMES: Final = ("ruff-check", "ruff-format-check", "pytest")

FIXED_ENVIRONMENT: Final = {
    "LANG": "C.UTF-8",
    "LC_ALL": "C.UTF-8",
    "PYTHONHASHSEED": "0",
    "PYTHONDONTWRITEBYTECODE": "1",
    "PYTHONIOENCODING": "utf-8",
    "PYTHONNOUSERSITE": "1",
    "PYTHONUTF8": "1",
    "PYTEST_DISABLE_PLUGIN_AUTOLOAD": "1",
    "TZ": "UTC",
}

RUFF_TIMEOUT_SECONDS: Final = 300
PYTEST_TIMEOUT_SECONDS: Final = 900
TERMINATION_GRACE_SECONDS: Final = 10
GIT_TIMEOUT_SECONDS: Final = 30
MAX_CONTRACT_BYTES: Final = 4 * 1024 * 1024
MAX_MANIFEST_BYTES: Final = 4 * 1024 * 1024
MAX_CONTROL_BYTES: Final = 128 * 1024 * 1024
MAX_COMMAND_STREAM_BYTES: Final = 16 * 1024 * 1024
MAX_COMBINED_STREAM_BYTES: Final = 32 * 1024 * 1024
MAX_JUNIT_BYTES: Final = 16 * 1024 * 1024
MAX_GIT_BYTES: Final = 4 * 1024 * 1024
HEX40: Final = __import__("re").compile(r"[0-9a-f]{40}")
HEX64: Final = __import__("re").compile(r"[0-9a-f]{64}")


class SourceGateError(RuntimeError):
    """The source-only boundary could not be established."""


def _utc_now() -> str:
    return (
        datetime.now(timezone.utc)
        .isoformat(timespec="microseconds")
        .replace("+00:00", "Z")
    )


def _canonical_json_bytes(value: object) -> bytes:
    try:
        return json.dumps(
            value,
            allow_nan=False,
            ensure_ascii=True,
            separators=(",", ":"),
            sort_keys=True,
        ).encode("ascii")
    except (TypeError, ValueError) as error:
        raise SourceGateError("value is not canonical-JSON encodable") from error


def _sha256(payload: bytes) -> str:
    return hashlib.sha256(payload).hexdigest()


def _strict_object(pairs: list[tuple[str, object]]) -> dict[str, object]:
    value: dict[str, object] = {}
    for key, item in pairs:
        if key in value:
            raise SourceGateError(f"duplicate JSON field {key!r}")
        value[key] = item
    return value


def _reject_constant(value: str) -> None:
    raise SourceGateError(f"non-finite JSON value {value!r}")


def _safe_relative(value: object, *, context: str) -> str:
    if not isinstance(value, str) or not value or "\\" in value:
        raise SourceGateError(f"{context} is not a safe relative path")
    path = PurePosixPath(value)
    if (
        path.is_absolute()
        or "." in path.parts
        or ".." in path.parts
        or path.as_posix() != value
    ):
        raise SourceGateError(f"{context} is not a safe relative path")
    return value


def _fingerprint(info: os.stat_result) -> tuple[int, ...]:
    return (
        int(info.st_dev),
        int(info.st_ino),
        int(info.st_mode),
        int(info.st_nlink),
        int(info.st_size),
        int(getattr(info, "st_mtime_ns", 0)),
        int(getattr(info, "st_ctime_ns", 0)),
    )


def _read_regular(path: Path, *, maximum: int, context: str) -> bytes:
    try:
        before = path.lstat()
    except OSError as error:
        raise SourceGateError(f"{context} cannot be stated") from error
    if (
        stat.S_ISLNK(before.st_mode)
        or not stat.S_ISREG(before.st_mode)
        or before.st_nlink != 1
        or before.st_size < 0
        or before.st_size > maximum
    ):
        raise SourceGateError(f"{context} is unsafe or outside its byte bound")
    flags = os.O_RDONLY | getattr(os, "O_BINARY", 0)
    flags |= getattr(os, "O_CLOEXEC", 0) | getattr(os, "O_NOFOLLOW", 0)
    descriptor = os.open(path, flags)
    chunks: list[bytes] = []
    total = 0
    try:
        opened = os.fstat(descriptor)
        if _fingerprint(opened) != _fingerprint(before):
            raise SourceGateError(f"{context} changed before opening")
        while True:
            chunk = os.read(descriptor, min(1024 * 1024, maximum + 1 - total))
            if not chunk:
                break
            chunks.append(chunk)
            total += len(chunk)
            if total > maximum:
                raise SourceGateError(f"{context} exceeds its byte bound")
        after = os.fstat(descriptor)
    finally:
        os.close(descriptor)
    try:
        after_path = path.lstat()
    except OSError as error:
        raise SourceGateError(f"{context} disappeared while reading") from error
    if (
        _fingerprint(opened) != _fingerprint(after)
        or _fingerprint(opened) != _fingerprint(after_path)
        or total != opened.st_size
    ):
        raise SourceGateError(f"{context} changed while reading")
    return b"".join(chunks)


def _write_exclusive(path: Path, payload: bytes) -> None:
    path.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
    flags = os.O_WRONLY | os.O_CREAT | os.O_EXCL
    flags |= getattr(os, "O_BINARY", 0) | getattr(os, "O_NOFOLLOW", 0)
    try:
        descriptor = os.open(path, flags, 0o600)
    except FileExistsError as error:
        raise SourceGateError(f"output already exists: {path}") from error
    try:
        if hasattr(os, "fchmod"):
            os.fchmod(descriptor, 0o600)
        view = memoryview(payload)
        while view:
            count = os.write(descriptor, view)
            if count <= 0:
                raise OSError("short exclusive write")
            view = view[count:]
        os.fsync(descriptor)
    finally:
        os.close(descriptor)


def _output_sibling(receipt: Path, role: str) -> Path:
    names = {
        "junit": ".junit.xml",
        "stdout": ".stdout.txt",
        "stderr": ".stderr.txt",
    }
    if role not in names:
        raise SourceGateError("unknown evidence-output role")
    suffix = ".receipt.json"
    stem = (
        receipt.name[: -len(suffix)] if receipt.name.endswith(suffix) else receipt.stem
    )
    return receipt.with_name(stem + names[role])


def _file_record(path: Path, payload: bytes) -> dict[str, object]:
    return {
        "path": str(path),
        "sha256": _sha256(payload),
        "size_bytes": len(payload),
    }


def _load_canonical_contract(
    workspace: Path,
    contract_path: Path,
) -> tuple[dict[str, object], bytes, dict[str, object]]:
    expected = workspace / Path(*PurePosixPath(CONTRACT_PATH).parts)
    if contract_path != expected:
        raise SourceGateError("contract is not the exact workspace-resident source")
    payload = _read_regular(
        contract_path,
        maximum=MAX_CONTRACT_BYTES,
        context="D0 contract",
    )
    try:
        value = json.loads(
            payload.decode("ascii"),
            object_pairs_hook=_strict_object,
            parse_constant=_reject_constant,
        )
    except (UnicodeDecodeError, json.JSONDecodeError, RecursionError) as error:
        raise SourceGateError("D0 contract is not strict ASCII JSON") from error
    if not isinstance(value, dict):
        raise SourceGateError("D0 contract root is not an object")
    if payload != _canonical_json_bytes(value) + b"\n":
        raise SourceGateError("D0 contract is not canonical ASCII JSON plus LF")
    if set(value) != CONTRACT_TOP_LEVEL_KEYS:
        raise SourceGateError("D0 contract top-level fields differ")
    if (
        value["schema"] != CONTRACT_SCHEMA
        or value["version"] != CONTRACT_VERSION
        or value["authority"] != D0_AUTHORITY
    ):
        raise SourceGateError("D0 contract schema/version/authority differs")
    if not isinstance(value["state"], str) or not value["state"]:
        raise SourceGateError("D0 contract state is absent")
    repository = value["repository"]
    if not isinstance(repository, dict) or set(repository) != REPOSITORY_KEYS:
        raise SourceGateError("D0 contract repository fields differ")
    fixed = {
        "origin": EXPECTED_ORIGIN,
        "source_tag": EXPECTED_SOURCE_TAG,
        "qualification_tag": EXPECTED_QUALIFICATION_TAG,
        "parent_g1s_tag": PARENT_G1S_TAG,
        "parent_g1s_tag_object": PARENT_G1S_TAG_OBJECT,
        "parent_g1s_commit": PARENT_G1S_COMMIT,
        "parent_g1s_tree": PARENT_G1S_TREE,
        "source_manifest_path": MANIFEST_PATH,
    }
    if any(repository.get(name) != item for name, item in fixed.items()):
        raise SourceGateError("D0 contract repository identity differs")
    if repository["visibility"] != "private":
        raise SourceGateError("D0 repository visibility differs")
    allowlist = repository["parent_v4_diff_allowlist"]
    if (
        not isinstance(allowlist, list)
        or not allowlist
        or any(not isinstance(item, str) for item in allowlist)
    ):
        raise SourceGateError("D0 add-only diff allowlist is absent")
    normalized = [
        _safe_relative(item, context="D0 diff allowlist path") for item in allowlist
    ]
    if normalized != sorted(set(normalized)):
        raise SourceGateError("D0 diff allowlist is not sorted and unique")
    for name in (
        "source_manifest_sha256",
        "source_manifest_records_sha256",
    ):
        if (
            not isinstance(repository[name], str)
            or HEX64.fullmatch(repository[name]) is None
        ):
            raise SourceGateError(f"D0 repository {name} differs")
    for name in ("source_manifest_size_bytes", "source_manifest_entry_count"):
        if type(repository[name]) is not int or repository[name] <= 0:
            raise SourceGateError(f"D0 repository {name} differs")
    controls = repository["control_bindings"]
    if not isinstance(controls, dict) or set(controls) != set(CONTROL_PATHS):
        raise SourceGateError("D0 control-binding roles differ")
    if "contract" in controls:
        raise SourceGateError("D0 contract contains a self-hash binding")
    identity = _file_record(contract_path, payload)
    identity["mode_octal"] = f"{stat.S_IMODE(contract_path.stat().st_mode):04o}"
    return value, payload, identity


def _verify_controls(
    workspace: Path,
    contract: dict[str, object],
) -> dict[str, dict[str, object]]:
    repository = contract["repository"]
    assert isinstance(repository, dict)
    controls = repository["control_bindings"]
    assert isinstance(controls, dict)
    result: dict[str, dict[str, object]] = {}
    for role, expected_path in sorted(CONTROL_PATHS.items()):
        binding = controls[role]
        if not isinstance(binding, dict) or set(binding) != {
            "mode_octal",
            "path",
            "sha256",
            "size_bytes",
        }:
            raise SourceGateError(f"D0 control binding differs: {role}")
        relative = _safe_relative(
            binding["path"],
            context=f"D0 control path {role}",
        )
        if relative != expected_path:
            raise SourceGateError(f"D0 control path differs: {role}")
        digest = binding["sha256"]
        size = binding["size_bytes"]
        mode = binding["mode_octal"]
        if (
            not isinstance(digest, str)
            or HEX64.fullmatch(digest) is None
            or type(size) is not int
            or size < 0
            or mode not in {"0644", "0755"}
        ):
            raise SourceGateError(f"D0 control identity differs: {role}")
        path = workspace / Path(*PurePosixPath(relative).parts)
        try:
            resolved = path.resolve(strict=True)
            resolved.relative_to(workspace)
        except (OSError, ValueError) as error:
            raise SourceGateError(f"D0 control escapes workspace: {role}") from error
        if resolved != path:
            raise SourceGateError(f"D0 control traverses a link: {role}")
        payload = _read_regular(
            path,
            maximum=MAX_CONTROL_BYTES,
            context=f"D0 control {role}",
        )
        live_mode = f"{stat.S_IMODE(path.stat().st_mode):04o}"
        if (
            len(payload) != size
            or _sha256(payload) != digest
            or (os.name == "posix" and live_mode != mode)
        ):
            raise SourceGateError(f"D0 control bytes or mode differ: {role}")
        result[role] = {
            "mode_octal": live_mode,
            "path": relative,
            "sha256": digest,
            "size_bytes": size,
        }
    return result


def _load_manifest_module(workspace: Path) -> ModuleType:
    path = workspace / Path(*PurePosixPath(MANIFEST_TOOL_PATH).parts)
    try:
        resolved = path.resolve(strict=True)
        resolved.relative_to(workspace)
    except (OSError, ValueError) as error:
        raise SourceGateError("source-manifest tool is unavailable") from error
    if resolved != path:
        raise SourceGateError("source-manifest tool traverses a link")
    spec = importlib.util.spec_from_file_location(
        "_waferqeq_exp016_d0_source_manifest",
        path,
    )
    if spec is None or spec.loader is None:
        raise SourceGateError("source-manifest tool cannot be path-loaded")
    module = importlib.util.module_from_spec(spec)
    previous = sys.dont_write_bytecode
    sys.dont_write_bytecode = True
    try:
        spec.loader.exec_module(module)
    finally:
        sys.dont_write_bytecode = previous
    return module


def _verify_manifest(
    workspace: Path,
    contract: dict[str, object],
) -> dict[str, object]:
    repository = contract["repository"]
    assert isinstance(repository, dict)
    relative = _safe_relative(
        repository["source_manifest_path"],
        context="D0 source-manifest path",
    )
    path = workspace / Path(*PurePosixPath(relative).parts)
    payload = _read_regular(
        path,
        maximum=MAX_MANIFEST_BYTES,
        context="D0 source manifest",
    )
    module = _load_manifest_module(workspace)
    try:
        header, _records = module.parse_manifest_bytes(payload)
        verification = module.verify_workspace(workspace, payload)
    except Exception as error:
        raise SourceGateError(
            "D0 source manifest does not byte-equal the workspace inventory"
        ) from error
    expected_exclusions = [CONTRACT_PATH, MANIFEST_PATH]
    if header.get("control_paths_excluded_from_records") != expected_exclusions:
        raise SourceGateError("D0 source-manifest exclusions differ")
    expected = {
        "entry_count": repository["source_manifest_entry_count"],
        "raw_sha256": repository["source_manifest_sha256"],
        "records_sha256": repository["source_manifest_records_sha256"],
        "size_bytes": repository["source_manifest_size_bytes"],
    }
    if dict(verification) != expected:
        raise SourceGateError("D0 source-manifest contract binding differs")
    return {
        "entry_count": verification["entry_count"],
        "path": relative,
        "records_sha256": verification["records_sha256"],
        "sha256": verification["raw_sha256"],
        "size_bytes": verification["size_bytes"],
        "workspace_inventory_equal": True,
    }


def _git_call(
    workspace: Path,
    arguments: tuple[str, ...],
    *,
    accepted_returncodes: frozenset[int] = frozenset({0}),
) -> tuple[int, str]:
    try:
        completed = subprocess.run(
            ("git", *arguments),
            cwd=workspace,
            env={
                "LANG": "C",
                "LC_ALL": "C",
                "PATH": "/usr/bin:/bin",
                "TZ": "UTC",
            },
            stdin=subprocess.DEVNULL,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            shell=False,
            check=False,
            timeout=GIT_TIMEOUT_SECONDS,
        )
    except (OSError, subprocess.TimeoutExpired) as error:
        raise SourceGateError("bounded read-only Git query failed") from error
    if (
        completed.returncode not in accepted_returncodes
        or completed.stderr
        or len(completed.stdout) > MAX_GIT_BYTES
    ):
        raise SourceGateError(f"read-only Git query rejected: {' '.join(arguments)}")
    try:
        output = completed.stdout.decode("utf-8", errors="strict")
    except UnicodeDecodeError as error:
        raise SourceGateError("Git output is not UTF-8") from error
    return completed.returncode, output


def _git_text(workspace: Path, *arguments: str) -> str:
    return _git_call(workspace, tuple(arguments))[1]


def _verify_git(
    workspace: Path,
    contract: dict[str, object],
    mode: str,
) -> dict[str, object]:
    repository = contract["repository"]
    assert isinstance(repository, dict)
    head = _git_text(workspace, "rev-parse", "--verify", "HEAD").strip()
    tree = _git_text(workspace, "rev-parse", "HEAD^{tree}").strip()
    if HEX40.fullmatch(head) is None or HEX40.fullmatch(tree) is None:
        raise SourceGateError("Git HEAD or tree identity is malformed")
    if _git_text(
        workspace,
        "status",
        "--porcelain=v1",
        "--untracked-files=all",
    ):
        raise SourceGateError("D0 source checkout is not clean")
    if _git_text(workspace, "remote", "get-url", "origin").strip() != EXPECTED_ORIGIN:
        raise SourceGateError("Git origin differs")
    if (
        _git_text(
            workspace,
            "cat-file",
            "-t",
            f"refs/tags/{PARENT_G1S_TAG}",
        ).strip()
        != "tag"
        or _git_text(
            workspace,
            "rev-parse",
            f"refs/tags/{PARENT_G1S_TAG}",
        ).strip()
        != PARENT_G1S_TAG_OBJECT
        or _git_text(
            workspace,
            "rev-parse",
            f"{PARENT_G1S_TAG}^{{commit}}",
        ).strip()
        != PARENT_G1S_COMMIT
        or _git_text(
            workspace,
            "rev-parse",
            f"{PARENT_G1S_COMMIT}^{{tree}}",
        ).strip()
        != PARENT_G1S_TREE
    ):
        raise SourceGateError("qualified G1 parent custody differs")
    ancestor_code, _ = _git_call(
        workspace,
        ("merge-base", "--is-ancestor", PARENT_G1S_COMMIT, head),
        accepted_returncodes=frozenset({0, 1}),
    )
    if ancestor_code != 0:
        raise SourceGateError("qualified G1 parent is not an ancestor")
    diff_rows: list[tuple[str, str]] = []
    for line in _git_text(
        workspace,
        "diff",
        "--name-status",
        "--no-renames",
        PARENT_G1S_COMMIT,
        "HEAD",
    ).splitlines():
        parts = line.split("\t")
        if len(parts) != 2:
            raise SourceGateError("Git diff row is malformed")
        diff_rows.append((parts[0], parts[1]))
    allowlist = repository["parent_v4_diff_allowlist"]
    assert isinstance(allowlist, list)
    if (
        any(status_code != "A" for status_code, _path in diff_rows)
        or sorted(path for _status, path in diff_rows) != allowlist
    ):
        raise SourceGateError("parent-to-D0 diff is not the exact add-only allowlist")
    tags = sorted(
        item
        for item in _git_text(workspace, "tag", "--points-at", "HEAD").splitlines()
        if item
    )
    source_tag_object: str | None = None
    if mode == "pretag":
        if tags:
            raise SourceGateError("pretag HEAD unexpectedly has an exact tag")
    elif mode == "tag":
        if tags != [EXPECTED_SOURCE_TAG]:
            raise SourceGateError("tag-mode exact HEAD tag set differs")
        if (
            _git_text(
                workspace,
                "cat-file",
                "-t",
                f"refs/tags/{EXPECTED_SOURCE_TAG}",
            ).strip()
            != "tag"
        ):
            raise SourceGateError("D0 source tag is not annotated")
        source_tag_object = _git_text(
            workspace,
            "rev-parse",
            f"refs/tags/{EXPECTED_SOURCE_TAG}",
        ).strip()
        if (
            HEX40.fullmatch(source_tag_object) is None
            or _git_text(
                workspace,
                "rev-parse",
                f"{EXPECTED_SOURCE_TAG}^{{commit}}",
            ).strip()
            != head
        ):
            raise SourceGateError("D0 source tag identity or target differs")
    else:
        raise SourceGateError("unknown source-gate mode")
    return {
        "clean": True,
        "diff_allowlist": list(allowlist),
        "diff_matches": True,
        "exact_tags": tags,
        "head": head,
        "mode": mode,
        "origin": EXPECTED_ORIGIN,
        "parent_g1s_commit": PARENT_G1S_COMMIT,
        "parent_g1s_is_ancestor": True,
        "parent_g1s_tag": PARENT_G1S_TAG,
        "parent_g1s_tag_object": PARENT_G1S_TAG_OBJECT,
        "parent_g1s_tree": PARENT_G1S_TREE,
        "source_tag": EXPECTED_SOURCE_TAG,
        "source_tag_object": source_tag_object,
        "tree": tree,
    }


def _validate_workspace(workspace: Path) -> Path:
    try:
        root = workspace.resolve(strict=True)
    except OSError as error:
        raise SourceGateError("workspace cannot be resolved") from error
    if root != workspace or not root.is_dir():
        raise SourceGateError("workspace is not a canonical directory")
    required = set(RUFF_FILES) | {
        CONTRACT_PATH,
        MANIFEST_PATH,
        MANIFEST_TOOL_PATH,
    }
    for relative in sorted(required):
        path = root / Path(*PurePosixPath(relative).parts)
        try:
            resolved = path.resolve(strict=True)
            resolved.relative_to(root)
            info = path.lstat()
        except (OSError, ValueError) as error:
            raise SourceGateError(
                f"required source path is absent: {relative}"
            ) from error
        if (
            resolved != path
            or stat.S_ISLNK(info.st_mode)
            or not stat.S_ISREG(info.st_mode)
        ):
            raise SourceGateError(f"required source path is unsafe: {relative}")
    return root


def _validate_residency(workspace: Path, contract_path: Path) -> None:
    expected_runner = workspace / Path(*PurePosixPath(RUNNER_PATH).parts)
    expected_contract = workspace / Path(*PurePosixPath(CONTRACT_PATH).parts)
    try:
        executing_runner = Path(__file__).resolve(strict=True)
    except OSError as error:
        raise SourceGateError("executing D0 source gate cannot be resolved") from error
    if executing_runner != expected_runner:
        raise SourceGateError("executing D0 source gate is not workspace-resident")
    if contract_path != expected_contract:
        raise SourceGateError("D0 contract is not workspace-resident")


def _child_environment(temporary_root: Path) -> dict[str, str]:
    home = temporary_root / "home"
    tmpdir = temporary_root / "tmp"
    cache = temporary_root / "cache"
    for directory in (home, tmpdir, cache):
        directory.mkdir(mode=0o700)
    python_directory = str(Path(sys.executable).resolve(strict=False).parent)
    environment = dict(FIXED_ENVIRONMENT)
    environment.update(
        {
            "HOME": str(home),
            "PATH": f"{python_directory}:/usr/bin:/bin",
            "TMPDIR": str(tmpdir),
            "XDG_CACHE_HOME": str(cache),
        }
    )
    return environment


def _ruff_argv(action: str) -> tuple[str, ...]:
    prefix = (sys.executable, "-B", "-m", "ruff")
    if action == "check":
        return (*prefix, "check", "--no-cache", *RUFF_FILES)
    if action == "format":
        return (*prefix, "format", "--check", "--no-cache", *RUFF_FILES)
    raise SourceGateError("unknown fixed Ruff action")


def _pytest_argv(
    workspace: Path,
    junit: Path,
    basetemp: Path,
) -> tuple[str, ...]:
    return (
        sys.executable,
        "-B",
        "-m",
        "pytest",
        "-c",
        "/dev/null",
        f"--rootdir={workspace}",
        f"--confcutdir={workspace}",
        "-q",
        "--noconftest",
        "--strict-config",
        "--strict-markers",
        "-p",
        "no:cacheprovider",
        "-W",
        "error",
        "--color=no",
        "-o",
        "junit_family=xunit2",
        "-o",
        "junit_suite_name=exp016-d0-source-v2",
        "-o",
        "junit_logging=no",
        f"--basetemp={basetemp}",
        f"--junitxml={junit}",
        *D0_TEST_FILES,
    )


def _fixed_commands(
    workspace: Path,
    temporary_root: Path,
) -> tuple[tuple[str, tuple[str, ...], int], ...]:
    return (
        ("ruff-check", _ruff_argv("check"), RUFF_TIMEOUT_SECONDS),
        ("ruff-format-check", _ruff_argv("format"), RUFF_TIMEOUT_SECONDS),
        (
            "pytest",
            _pytest_argv(
                workspace,
                temporary_root / "pytest.junit.xml",
                temporary_root / "pytest-basetemp",
            ),
            PYTEST_TIMEOUT_SECONDS,
        ),
    )


def _terminate(process: subprocess.Popen[bytes]) -> str | None:
    try:
        if os.name == "posix":
            os.killpg(process.pid, signal.SIGKILL)
        else:
            process.kill()
    except (OSError, ProcessLookupError) as error:
        return f"{type(error).__name__}: {error}"
    return None


def _run_one_command(
    *,
    name: str,
    argv: tuple[str, ...],
    timeout_seconds: int,
    workspace: Path,
    environment: dict[str, str],
    temporary_root: Path,
) -> tuple[dict[str, object], bytes, bytes]:
    if name not in COMMAND_NAMES:
        raise SourceGateError("command name is outside the fixed set")
    stdout_path = temporary_root / f"{name}.stdout"
    stderr_path = temporary_root / f"{name}.stderr"
    started = _utc_now()
    process: subprocess.Popen[bytes] | None = None
    timed_out = False
    execution_error: str | None = None
    cleanup_error: str | None = None
    with stdout_path.open("xb") as stdout, stderr_path.open("xb") as stderr:
        try:
            process = subprocess.Popen(
                argv,
                cwd=workspace,
                env=environment,
                stdin=subprocess.DEVNULL,
                stdout=stdout,
                stderr=stderr,
                shell=False,
                close_fds=True,
                start_new_session=True,
            )
            try:
                process.communicate(timeout=timeout_seconds)
            except subprocess.TimeoutExpired:
                timed_out = True
                cleanup_error = _terminate(process)
                try:
                    process.communicate(timeout=TERMINATION_GRACE_SECONDS)
                except (OSError, subprocess.SubprocessError) as error:
                    execution_error = f"{type(error).__name__}: {error}"
        except OSError as error:
            execution_error = f"{type(error).__name__}: {error}"
    stdout_payload = _read_regular(
        stdout_path,
        maximum=MAX_COMMAND_STREAM_BYTES,
        context=f"{name} stdout",
    )
    stderr_payload = _read_regular(
        stderr_path,
        maximum=MAX_COMMAND_STREAM_BYTES,
        context=f"{name} stderr",
    )
    returncode = None if process is None else process.returncode
    return (
        {
            "argv": list(argv),
            "cleanup_error": cleanup_error,
            "cwd": str(workspace),
            "ended_utc": _utc_now(),
            "environment_sha256": _sha256(_canonical_json_bytes(environment)),
            "execution_error": execution_error,
            "launched": process is not None,
            "name": name,
            "returncode": returncode,
            "shell": False,
            "signal": (
                -returncode if type(returncode) is int and returncode < 0 else None
            ),
            "started_utc": started,
            "stderr": {
                "sha256": _sha256(stderr_payload),
                "size_bytes": len(stderr_payload),
            },
            "stdout": {
                "sha256": _sha256(stdout_payload),
                "size_bytes": len(stdout_payload),
            },
            "timed_out": timed_out,
            "timeout_seconds": timeout_seconds,
        },
        stdout_payload,
        stderr_payload,
    )


def _verify_junit(payload: bytes) -> dict[str, object]:
    if not payload or len(payload) > MAX_JUNIT_BYTES:
        raise SourceGateError("pytest JUnit is empty or exceeds its byte bound")
    try:
        root = ElementTree.fromstring(payload)
    except ElementTree.ParseError as error:
        raise SourceGateError("pytest JUnit is not well-formed XML") from error
    suites = [root] if root.tag == "testsuite" else list(root.findall("testsuite"))
    if not suites:
        raise SourceGateError("pytest JUnit contains no test suite")
    totals = {"tests": 0, "failures": 0, "errors": 0, "skipped": 0}
    try:
        for suite in suites:
            for name in totals:
                totals[name] += int(suite.attrib.get(name, "0"))
    except (TypeError, ValueError) as error:
        raise SourceGateError("pytest JUnit counters are malformed") from error
    if totals["tests"] <= 0 or totals["failures"] != 0 or totals["errors"] != 0:
        raise SourceGateError("pytest JUnit does not prove a passing selection")
    return {
        **totals,
        "sha256": _sha256(payload),
        "size_bytes": len(payload),
    }


def _base_receipt(
    *,
    workspace: Path,
    contract_path: Path,
    receipt_path: Path,
    mode: str,
) -> dict[str, object]:
    return {
        "authority": dict(SOURCE_ONLY_AUTHORITY),
        "commands": [],
        "contract": {
            "identity": None,
            "path": str(contract_path),
            "schema": None,
            "version": None,
        },
        "errors": [],
        "finished_utc": None,
        "junit": {
            "exists": False,
            "path": str(_output_sibling(receipt_path, "junit")),
        },
        "mode": mode,
        "outcome": "source-gate-preflight-failed",
        "receipt_path": str(receipt_path),
        "repository": None,
        "schema": RECEIPT_SCHEMA,
        "source_inventory": None,
        "source_only": True,
        "started_utc": _utc_now(),
        "status": "fail",
        "stderr": {
            "exists": False,
            "path": str(_output_sibling(receipt_path, "stderr")),
        },
        "stdout": {
            "exists": False,
            "path": str(_output_sibling(receipt_path, "stdout")),
        },
        "version": RECEIPT_VERSION,
        "workspace": str(workspace),
    }


def _error(stage: str, error: BaseException) -> dict[str, str]:
    return {
        "message": " ".join(str(error).split())[:1024],
        "stage": stage,
        "type": type(error).__name__,
    }


def run_gate(
    *,
    workspace: str | Path,
    contract: str | Path,
    receipt: str | Path,
    mode: str,
    _skip_platform_check: bool = False,
    _skip_residency_check: bool = False,
) -> dict[str, object]:
    workspace_path = Path(workspace).resolve(strict=False)
    contract_path = Path(contract).resolve(strict=False)
    receipt_path = Path(receipt).resolve(strict=False)
    if receipt_path.exists() or receipt_path.is_symlink():
        raise SourceGateError(f"output already exists: {receipt_path}")
    receipt_record = _base_receipt(
        workspace=workspace_path,
        contract_path=contract_path,
        receipt_path=receipt_path,
        mode=mode,
    )
    errors = receipt_record["errors"]
    assert isinstance(errors, list)
    temporary_root: Path | None = None
    stage = "preflight"
    try:
        if mode not in {"pretag", "tag"}:
            raise SourceGateError("mode must be pretag or tag")
        if not _skip_platform_check and (
            not sys.platform.startswith("linux") or os.name != "posix"
        ):
            raise SourceGateError("the D0 source gate requires Linux/POSIX")
        workspace_path = _validate_workspace(workspace_path)
        try:
            receipt_path.relative_to(workspace_path)
        except ValueError:
            pass
        else:
            raise SourceGateError("evidence outputs must be outside the workspace")
        receipt_path.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
        contract_path = contract_path.resolve(strict=True)
        receipt_record["workspace"] = str(workspace_path)
        if not _skip_residency_check:
            _validate_residency(workspace_path, contract_path)
        frozen, contract_raw, contract_identity = _load_canonical_contract(
            workspace_path,
            contract_path,
        )
        contract_record = receipt_record["contract"]
        assert isinstance(contract_record, dict)
        contract_record.update(
            {
                "identity": contract_identity,
                "schema": frozen["schema"],
                "version": frozen["version"],
            }
        )
        stage = "controls"
        controls = _verify_controls(workspace_path, frozen)
        stage = "manifest"
        inventory_pre = _verify_manifest(workspace_path, frozen)
        stage = "git"
        git_pre = _verify_git(workspace_path, frozen, mode)
        receipt_record["repository"] = {
            "control_bindings": controls,
            "git_pre": git_pre,
            "git_post": None,
        }
        receipt_record["source_inventory"] = {
            "post": None,
            "pre": inventory_pre,
            "pre_post_equal": False,
        }

        for output_role in ("junit", "stdout", "stderr"):
            output = _output_sibling(receipt_path, output_role)
            if output.exists() or output.is_symlink():
                raise SourceGateError(f"pre-existing {output_role} output is forbidden")

        stage = "commands"
        temporary_root = Path(
            tempfile.mkdtemp(
                prefix="exp016-d0-source-gate-",
                dir=receipt_path.parent,
            )
        )
        environment = _child_environment(temporary_root)
        all_stdout = bytearray()
        all_stderr = bytearray()
        command_records = receipt_record["commands"]
        assert isinstance(command_records, list)
        for name, argv, timeout_seconds in _fixed_commands(
            workspace_path,
            temporary_root,
        ):
            command_record, stdout_payload, stderr_payload = _run_one_command(
                name=name,
                argv=argv,
                timeout_seconds=timeout_seconds,
                workspace=workspace_path,
                environment=environment,
                temporary_root=temporary_root,
            )
            stdout_offset = len(all_stdout)
            stderr_offset = len(all_stderr)
            all_stdout.extend(stdout_payload)
            all_stderr.extend(stderr_payload)
            if (
                len(all_stdout) > MAX_COMBINED_STREAM_BYTES
                or len(all_stderr) > MAX_COMBINED_STREAM_BYTES
            ):
                raise SourceGateError("combined command stream exceeds its byte bound")
            command_record["stdout"]["offset_bytes"] = stdout_offset
            command_record["stderr"]["offset_bytes"] = stderr_offset
            command_records.append(command_record)
            if (
                command_record["returncode"] != 0
                or command_record["timed_out"] is not False
                or command_record["execution_error"] is not None
                or command_record["cleanup_error"] is not None
            ):
                break

        stdout_path = _output_sibling(receipt_path, "stdout")
        stderr_path = _output_sibling(receipt_path, "stderr")
        _write_exclusive(stdout_path, bytes(all_stdout))
        _write_exclusive(stderr_path, bytes(all_stderr))
        receipt_record["stdout"] = {
            "exists": True,
            **_file_record(stdout_path, bytes(all_stdout)),
        }
        receipt_record["stderr"] = {
            "exists": True,
            **_file_record(stderr_path, bytes(all_stderr)),
        }
        if (
            len(command_records) != len(COMMAND_NAMES)
            or [item["name"] for item in command_records] != list(COMMAND_NAMES)
            or any(item["returncode"] != 0 for item in command_records)
        ):
            raise SourceGateError("one or more fixed source checks failed")

        stage = "junit"
        junit_private = temporary_root / "pytest.junit.xml"
        junit_payload = _read_regular(
            junit_private,
            maximum=MAX_JUNIT_BYTES,
            context="pytest JUnit",
        )
        junit_verification = _verify_junit(junit_payload)
        junit_path = _output_sibling(receipt_path, "junit")
        _write_exclusive(junit_path, junit_payload)
        receipt_record["junit"] = {
            "exists": True,
            "path": str(junit_path),
            **junit_verification,
        }

        stage = "postflight"
        frozen_post, contract_raw_post, contract_identity_post = (
            _load_canonical_contract(workspace_path, contract_path)
        )
        controls_post = _verify_controls(workspace_path, frozen_post)
        if (
            frozen_post != frozen
            or contract_raw_post != contract_raw
            or contract_identity_post != contract_identity
            or controls_post != controls
        ):
            raise SourceGateError(
                "D0 contract or controls changed across qualification"
            )
        inventory_post = _verify_manifest(workspace_path, frozen)
        git_post = _verify_git(workspace_path, frozen, mode)
        source_inventory = receipt_record["source_inventory"]
        assert isinstance(source_inventory, dict)
        source_inventory["post"] = inventory_post
        source_inventory["pre_post_equal"] = inventory_pre == inventory_post
        repository_record = receipt_record["repository"]
        assert isinstance(repository_record, dict)
        repository_record["git_post"] = git_post
        if inventory_pre != inventory_post or git_pre != git_post:
            raise SourceGateError("D0 source identity changed across qualification")

        receipt_record["status"] = "pass"
        receipt_record["outcome"] = "source-qualified"
    except BaseException as error:
        if isinstance(error, (KeyboardInterrupt, SystemExit)):
            wrapped = SourceGateError(type(error).__name__)
            errors.append(_error(stage, wrapped))
        else:
            errors.append(_error(stage, error))
        receipt_record["status"] = "fail"
        if stage == "commands":
            receipt_record["outcome"] = "source-check-failed"
        elif stage == "postflight":
            receipt_record["outcome"] = "source-postflight-failed"
        else:
            receipt_record["outcome"] = "source-gate-preflight-failed"
    finally:
        if temporary_root is not None:
            try:
                shutil.rmtree(temporary_root)
            except OSError as error:
                errors.append(_error("cleanup", error))
                receipt_record["status"] = "fail"
                receipt_record["outcome"] = "source-gate-cleanup-failed"
        receipt_record["finished_utc"] = _utc_now()
        _write_exclusive(
            receipt_path,
            _canonical_json_bytes(receipt_record) + b"\n",
        )
    return receipt_record


def _parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Run the fixed Experiment016 D0 source-only gate."
    )
    parser.add_argument("--workspace", required=True, type=Path)
    parser.add_argument("--contract", required=True, type=Path)
    parser.add_argument("--receipt", required=True, type=Path)
    parser.add_argument("--mode", required=True, choices=("pretag", "tag"))
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    arguments = _parse_args(argv)
    try:
        result = run_gate(
            workspace=arguments.workspace,
            contract=arguments.contract,
            receipt=arguments.receipt,
            mode=arguments.mode,
        )
    except (OSError, SourceGateError, ValueError) as error:
        message = " ".join(str(error).split())[:512]
        print(f"D0 source gate rejected: {message}", file=sys.stderr)
        return 2
    print(
        json.dumps(
            {
                "outcome": result["outcome"],
                "receipt": str(arguments.receipt.resolve(strict=False)),
                "status": result["status"],
            },
            allow_nan=False,
            separators=(",", ":"),
            sort_keys=True,
        )
    )
    return 0 if result["status"] == "pass" else 1


if __name__ == "__main__":
    raise SystemExit(main())
