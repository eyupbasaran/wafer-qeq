#!/usr/bin/env python3
"""Independent, read-only, offline validator for M4 Run003 Q v2 evidence.

This program never opens a network connection and never writes a file.  It reads
the exact G object through a hardened Git subprocess, loads the sealed gate and
auditor from that object in memory, replays the Gate-E symbol regression, and
cross-binds the v2 launch intent and capture, retrieved Q, raw evidence, package,
preserved attempt-v1 failure, and local frozen inputs.
"""

from __future__ import annotations

import argparse
import ast
import base64
import binascii
import copy
import datetime as dt
import hashlib
import io
import json
import os
from pathlib import Path, PurePosixPath
import re
import socket
import stat
import subprocess
import sys
import tarfile
import types
from typing import Any
import xml.etree.ElementTree as ET


GOVERNANCE_COMMIT = "ee74a8e959ccf388c71ceaf0d1c0242b3cd40ef2"
GOVERNANCE_TREE = "b339b1de081940b7c646d176a1c9c8924c736bec"
SOURCE_COMMIT = "0090e7e9ee160f5043a8736be4e5d71e0b3ed7cc"
SOURCE_TREE = "14effb7865dc80c1912ac680e54fe5f66e9c461b"
SOURCE_PARENT = "0cd4f62da6f207b18277af65913c65fb2d396487"
BRANCH = "agent/m4-sparse-multicast-v2"
ACTIVATION_DATE = "2026-09-03"
GATE_RELATIVE = "experiments/006_cho105_sparse_wse/m4_run003_activation_gate.py"
AUDITOR_RELATIVE = "experiments/006_cho105_sparse_wse/m4_compiled_v2_audit.py"
COMPILER_FACTS_RELATIVE = "experiments/016_generic_csl_backend/compiler_facts_v2.py"
FIXTURE_RELATIVE = "tests/fixtures/m4_sparse_multicast_amendment_4_freeze_inactive_v1.json"
RECEIPT_RELATIVE = "provenance/protocol_freezes/m4_sparse_multicast_amendment_4_freeze_v1.json"
RAW_PREFIX = "run003-q-raw-evidence-v1"
RAW_SCHEMA = "waferqeq.m4-run003-q-raw-evidence-manifest.v1"
PACKAGE_SCHEMA = "waferqeq.m4-run003-q-package-manifest.v1"
CAPTURE_SCHEMA = "waferqeq.m4-run003-q-launch-capture.v1"
INTENT_SCHEMA = "waferqeq.m4-run003-q-launch-intent.v2"
GIT_EXECUTABLE = Path(r"C:\Program Files\Git\mingw64\bin\git.exe")
GIT_EXECUTABLE_IDENTITY = (
    4344208,
    "d09a1324132aa9da4b4c2b14242dcac893539a735fab288136b101156434a55a",
)
PINNED_SUBPROCESS_RUN = subprocess.run

KNOWN_HOSTS_BYTES = (
    b"13.60.31.131 ssh-ed25519 "
    b"AAAAC3NzaC1lZDI1NTE5AAAAIJ5bcSVyYxaHP6WHqCk8mph+QzwZPh+N1j5HBSYHIzk5\n"
)
KNOWN_HOSTS_SHA256 = "1b2480ab098d73b3d8c5729ca57f67d1fdc0c0e91cc16549be97b33661b77df2"
PEM_SHA256 = "721239576fc543a7053ac5e227571a7a428ab59011b7658a4e8cec817456b3c3"
SSH_SHA256 = "6250fd52163fe99a0dc49403ed1b4bbef9b764bdb7bada017a93d057d9376a42"
REMOTE_COMMAND = (
    "/usr/bin/env -i HOME=/home/ubuntu USER=ubuntu LOGNAME=ubuntu "
    "PATH=/usr/bin:/bin /usr/bin/timeout --signal=TERM --kill-after=15s 3600s "
    "/usr/bin/bash --noprofile --norc -s"
)
TERMINAL_MARKER = b"RUN003_Q_QUALIFICATION_COMPLETE\n"
QUALIFICATION_NAMESPACE = "/home/ubuntu/waferqeq-run003-preactivation-ee74a8e959cc-v2"
CONTROL_PATH = "/home/ubuntu/waferqeq-run003-unbound-control-f388c71ceaf0.txt"
CONTROL_PAYLOAD = b"waferqeq-run003-contained-home-control-f388c71ceaf0-v2\n"

DATASET_RELATIVE = "data/generated/lammps-reaxff-cho105-exact-v1"
DATASET_FILES = {
    "manifest.json": (7098, "2e39c85718e8e5ce04aca92c3b80147a6d16f76b3bf7956e844ec5b93605d42b"),
    "arrays.npz": (1485578, "1303dd841cb78e24ce14300e4df5a538e0df7814da482f3f78cc1ebfe507ef83"),
    "source-evidence.npz": (1746382, "9f11bf576310804b3456802f37249a2e504bcb299e47447d96686a48f0d6df74"),
}
EXTERNAL_FILES = {
    "wafer-qeq-m4-run-001-compile-failure-478a8079.tar": (
        133120,
        "e2ca2fe06d25cd78f8f3a507749c82eed14a72b4bdb7b6c34ba478dcbcc813c3",
    ),
    "m4_run002_g16_science_attempt004_compiled_tree_audit_failure_closure_v1.json": (
        8029,
        "1b3db93cce02fc167ee6346a5b14c4d3bbc483320e41971fcc3f52057dc0c281",
    ),
    "verify_m4_run002_g16_science_attempt004_failure_closure_v1.py": (
        16667,
        "8d15ea5476a1dcd1bba8fb807bbc13c30338ce4e8fd17ea8df3840bb8e7e6430",
    ),
    "m4-run002-g16-science-attempt004-evidence-v2.tar.gz": (
        56867,
        "597ef73b2622f21046141893bc6205234373987ced3d8049894a06b37f9b7346",
    ),
}
GATE_E_RELATIVE = (
    "evidence/gate-e/campaign-v4/"
    "m3-geometry-batching-campaign-v4-final-a13b264c1878.tar.gz"
)
GATE_E_IDENTITY = (
    30082067,
    "d0f4f741c5fe6071ff7b55e1bd2544248d423a0fcc95976aa755a9e4839e297f",
)
FINAL_LAUNCHER_IDENTITY = (
    29656,
    "98d25138caca791d89132cb9e24844007df98c1812814df220e26766c41e6ea8",
)
DRIVER_IDENTITY = (
    50510142,
    "f9b6facee4f170ed671e5f0818737d1cd6025f89c576c70f2eef60a7e1346888",
)
PACKAGE_IDENTITY = (
    37386240,
    "41c08e3783fb1211582218cd8b5d69428c694b390f9bb33888532236f6f4501a",
)
BUNDLE_IDENTITY = (
    3742652,
    "2cec3644d829b0c56f9b9de621e6ed61babda035651bbc52d017a282d8420bc4",
)
PRESERVED_V1_CAPTURE_IDENTITY = (
    4852,
    "d18db293e1ac11f4eca78a1086950f73fa567665af3e21de0d1e749df18da56f",
)
PRESERVED_V1_CLOSURE_IDENTITY = (
    1747,
    "4c833d20516a5be541df00181bc5f6452f227f060d6aea6b0b790c12950b7a1e",
)
PRIOR_V1_FINAL_LAUNCHER_IDENTITY = (
    26590,
    "86137eb134a605673205b1e0eb4b4ced95927f4195ccdef3de244fe8cccb4965",
)
PRIOR_V1_DRIVER_IDENTITY = (
    50508474,
    "d517f521cfee1bdba11a412dc98ac9ce45c59e3598e768b404f0237ab6ad4b89",
)
PRIOR_V1_PACKAGE_IDENTITY = (
    37386240,
    "9de47f8c9f1fc189a08e0d5ae7865eb37dafbc3409dedf30ab56aa38ada0c3ab",
)
PRIOR_V1_BUNDLE_IDENTITY = BUNDLE_IDENTITY
GATE_E_INVENTORY_MEMBER = "m3-geometry-batching-campaign-v4/logs/sdk-directory.inventory"

REQUIRED_RAW_RECORDS = {
    "records/absence.json",
    "records/container-mount.json",
    "records/control-after.json",
    "records/control-before.json",
    "records/control-creation.json",
    "records/explicit-apptainer-bindpath.json",
    "records/explicit-apptainer-bindpath.txt",
    "records/focused-tests.junit.xml",
    "records/host-identity.json",
    "records/host-oracle.json",
    "records/package-manifest.json",
    "records/package-validation.json",
    "records/persistence-inside.json",
    "records/process-census-post.json",
    "records/process-census-pre.json",
    "records/qualified-output-probe.json",
    "records/run003-preactivation-q.json",
    "records/sdk-directory.actual.inventory",
    "records/sdk-directory.gate-e.inventory",
    "records/sdk-inventory-comparison.json",
    "records/source-verification.json",
    "records/wrapper-bash-syntax.json",
}
REQUIRED_LOG_LABELS = {
    "bash-syntax",
    "container-probe",
    "focused-tests",
    "host-oracle",
    "junit-verify",
    "persistence-inside",
    "record-builder",
}


class ValidationError(RuntimeError):
    """A fail-closed postflight validation error."""


def fail(message: str) -> None:
    raise ValidationError(message)


def require(condition: bool, message: str) -> None:
    if not condition:
        fail(message)


def sha256(payload: bytes) -> str:
    return hashlib.sha256(payload).hexdigest()


def canonical(value: object) -> bytes:
    try:
        encoded = json.dumps(
            value,
            sort_keys=True,
            separators=(",", ":"),
            ensure_ascii=True,
            allow_nan=False,
        )
    except (TypeError, ValueError) as exc:
        raise ValidationError("value cannot be represented as canonical JSON") from exc
    return (encoded + "\n").encode("ascii")


def reject_duplicates(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
    result: dict[str, Any] = {}
    for key, value in pairs:
        if key in result:
            fail(f"duplicate JSON key: {key}")
        result[key] = value
    return result


def reject_constant(value: str) -> None:
    fail(f"non-finite JSON constant: {value}")


def parse_json(payload: bytes, *, label: str, canonical_required: bool = True) -> dict[str, Any]:
    try:
        value = json.loads(
            payload.decode("ascii" if canonical_required else "utf-8", errors="strict"),
            object_pairs_hook=reject_duplicates,
            parse_constant=reject_constant,
        )
    except (UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise ValidationError(f"{label} is not strict JSON") from exc
    require(type(value) is dict, f"{label} root is not an object")
    if canonical_required:
        require(canonical(value) == payload, f"{label} is not canonical compact ASCII JSON")
    return value


def stable_file(path: Path, *, label: str, expected_nlink: int = 1) -> bytes:
    """Read a stable regular file without following its final symlink."""

    try:
        before_path = path.lstat()
    except OSError as exc:
        raise ValidationError(f"cannot stat {label}: {path}") from exc
    require(not path.is_symlink(), f"{label} is a symlink: {path}")
    require(stat.S_ISREG(before_path.st_mode), f"{label} is not regular: {path}")
    require(before_path.st_nlink == expected_nlink, f"{label} link count differs: {path}")
    flags = os.O_RDONLY | getattr(os, "O_BINARY", 0) | getattr(os, "O_CLOEXEC", 0)
    flags |= getattr(os, "O_NOFOLLOW", 0)
    try:
        descriptor = os.open(path, flags)
    except OSError as exc:
        raise ValidationError(f"cannot open {label}: {path}") from exc
    try:
        before = os.fstat(descriptor)
        chunks: list[bytes] = []
        while True:
            block = os.read(descriptor, 1024 * 1024)
            if not block:
                break
            chunks.append(block)
        after = os.fstat(descriptor)
    finally:
        os.close(descriptor)
    fields = ("st_dev", "st_ino", "st_mode", "st_nlink", "st_size", "st_mtime_ns", "st_ctime_ns")
    require(
        tuple(getattr(before, field) for field in fields)
        == tuple(getattr(after, field) for field in fields),
        f"{label} changed while read: {path}",
    )
    payload = b"".join(chunks)
    require(len(payload) == before.st_size, f"{label} byte count changed while read: {path}")
    return payload


def check_identity(payload: bytes, expected: tuple[int, str], *, label: str) -> None:
    expected_bytes, expected_sha = expected
    require(len(payload) == expected_bytes, f"{label} byte count differs")
    require(sha256(payload) == expected_sha, f"{label} SHA-256 differs")


def parse_z(value: object, *, label: str) -> dt.datetime:
    require(type(value) is str, f"{label} is not a string")
    require(
        re.fullmatch(r"[0-9]{4}-[0-9]{2}-[0-9]{2}T[0-9]{2}:[0-9]{2}:[0-9]{2}Z", value)
        is not None,
        f"{label} format differs",
    )
    try:
        return dt.datetime.strptime(value, "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=dt.timezone.utc)
    except ValueError as exc:
        raise ValidationError(f"{label} is not a valid UTC timestamp") from exc


class HardenedGit:
    """Read-only Git object access with external configuration and replacements closed."""

    def __init__(self, root: Path) -> None:
        self.root = root.resolve(strict=True)
        executable = stable_file(
            GIT_EXECUTABLE,
            label="pinned Git executable",
            expected_nlink=4,
        )
        check_identity(executable, GIT_EXECUTABLE_IDENTITY, label="pinned Git executable")
        self.executable = str(GIT_EXECUTABLE.resolve(strict=True))
        environment = {
            "HOME": str(root.parent / "__run003_q_nonexistent_home__"),
            "LC_ALL": "C",
            "LANG": "C",
            "GIT_CONFIG_GLOBAL": os.devnull,
            "GIT_CONFIG_NOSYSTEM": "1",
            "GIT_NO_REPLACE_OBJECTS": "1",
            "GIT_OPTIONAL_LOCKS": "0",
            "GIT_TERMINAL_PROMPT": "0",
            "GIT_PAGER": "cat",
        }
        for name in ("SystemRoot", "WINDIR", "COMSPEC", "PATHEXT", "TEMP", "TMP"):
            if name in os.environ:
                environment[name] = os.environ[name]
        self.environment = environment

    def data(self, *arguments: str) -> bytes:
        require(arguments, "empty Git command is forbidden")
        allowed_verbs = {
            "branch",
            "bundle",
            "cat-file",
            "diff-tree",
            "rev-list",
            "rev-parse",
            "show",
            "status",
        }
        require(arguments[0] in allowed_verbs, f"Git verb is not read-only allowlisted: {arguments[0]}")
        if arguments[0] == "bundle":
            require(
                len(arguments) >= 2 and arguments[1] in {"list-heads", "verify"},
                "Git bundle subcommand is not read-only allowlisted",
            )
        require(
            not any("://" in argument or argument.startswith("git@") for argument in arguments),
            "network-shaped Git argument is forbidden",
        )
        command = [
            self.executable,
            "--no-optional-locks",
            "-c",
            "core.hooksPath=/dev/null",
            "-c",
            "core.fsmonitor=false",
            "-c",
            "core.untrackedCache=false",
            "-c",
            "protocol.file.allow=never",
            *arguments,
        ]
        try:
            result = PINNED_SUBPROCESS_RUN(
                command,
                cwd=self.root,
                env=self.environment,
                stdin=subprocess.DEVNULL,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                check=False,
                shell=False,
            )
        except OSError as exc:
            raise ValidationError(f"Git command could not start: {' '.join(arguments)}") from exc
        if result.returncode != 0:
            detail = result.stderr.decode("utf-8", errors="replace").strip()
            raise ValidationError(f"Git command failed: {' '.join(arguments)}: {detail}")
        return result.stdout

    def text(self, *arguments: str) -> str:
        try:
            return self.data(*arguments).decode("utf-8", errors="strict").strip()
        except UnicodeDecodeError as exc:
            raise ValidationError(f"Git output is not UTF-8: {' '.join(arguments)}") from exc

    def blob(self, commit: str, relative: str) -> tuple[str, bytes]:
        require(
            PurePosixPath(relative).as_posix() == relative
            and not PurePosixPath(relative).is_absolute()
            and ".." not in PurePosixPath(relative).parts,
            f"unsafe Git path: {relative}",
        )
        oid = self.text("rev-parse", "--verify", f"{commit}:{relative}")
        require(re.fullmatch(r"[0-9a-f]{40}", oid) is not None, f"Git blob OID differs: {relative}")
        require(self.text("cat-file", "-t", oid) == "blob", f"Git object is not a blob: {relative}")
        return oid, self.data("cat-file", "blob", oid)


SEALED_IMPORT_ALLOWLIST = {
    "__future__",
    "argparse",
    "copy",
    "dataclasses",
    "hashlib",
    "importlib",
    "io",
    "json",
    "os",
    "pathlib",
    "re",
    "stat",
    "struct",
    "subprocess",
    "sys",
    "tarfile",
    "typing",
    "xml",
}


def audit_sealed_imports(payload: bytes, *, origin: str) -> None:
    try:
        tree = ast.parse(payload.decode("utf-8", errors="strict"), filename=origin)
    except (UnicodeDecodeError, SyntaxError) as exc:
        raise ValidationError(f"sealed module cannot be statically parsed: {origin}") from exc
    imports: set[str] = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            imports.update(alias.name.split(".", 1)[0] for alias in node.names)
        elif isinstance(node, ast.ImportFrom):
            require(node.level == 0 and node.module is not None, f"relative sealed import: {origin}")
            imports.add(node.module.split(".", 1)[0])
    require(
        imports <= SEALED_IMPORT_ALLOWLIST,
        f"sealed module import exceeds offline allowlist: {origin}: {sorted(imports - SEALED_IMPORT_ALLOWLIST)}",
    )


def guarded_offline_call(action: Any, *, label: str) -> Any:
    def forbidden_side_effect(*_args: object, **_kwargs: object) -> None:
        fail(f"sealed code attempted a process or network side effect: {label}")

    process_names = ("Popen", "run", "call", "check_call", "check_output")
    original_process = {name: getattr(subprocess, name) for name in process_names}
    original_socket = socket.socket
    original_connection = socket.create_connection
    original_system = os.system
    original_popen = os.popen
    original_dont_write_bytecode = sys.dont_write_bytecode
    for process_name in process_names:
        setattr(subprocess, process_name, forbidden_side_effect)
    socket.socket = forbidden_side_effect  # type: ignore[assignment]
    socket.create_connection = forbidden_side_effect  # type: ignore[assignment]
    os.system = forbidden_side_effect  # type: ignore[assignment]
    os.popen = forbidden_side_effect  # type: ignore[assignment]
    sys.dont_write_bytecode = True
    try:
        return action()
    finally:
        for process_name, process_function in original_process.items():
            setattr(subprocess, process_name, process_function)
        socket.socket = original_socket
        socket.create_connection = original_connection
        os.system = original_system
        os.popen = original_popen
        sys.dont_write_bytecode = original_dont_write_bytecode


def load_module_from_blob(name: str, payload: bytes, origin: str) -> types.ModuleType:
    try:
        source = payload.decode("utf-8", errors="strict")
    except UnicodeDecodeError as exc:
        raise ValidationError(f"sealed module is not UTF-8: {origin}") from exc
    audit_sealed_imports(payload, origin=origin)
    module = types.ModuleType(name)
    module.__file__ = origin
    module.__package__ = ""
    sys.modules[name] = module

    def execute_module() -> None:
        exec(compile(source, origin, "exec", dont_inherit=True), module.__dict__)

    try:
        guarded_offline_call(execute_module, label=f"sealed import {origin}")
    except Exception as exc:
        sys.modules.pop(name, None)
        raise ValidationError(f"cannot load sealed module: {origin}") from exc
    return module


def git_changed_paths(git: HardenedGit, commit: str) -> set[str]:
    text = git.text(
        "diff-tree",
        "--no-commit-id",
        "--name-only",
        "--no-renames",
        "-r",
        commit,
    )
    return {line for line in text.splitlines() if line}


def gate_snapshot(gate: Any, payload: bytes, label: str) -> Any:
    return guarded_offline_call(
        lambda: gate.Snapshot(
            path=Path(f"/__sealed_git_object__/{label}"),
            data=payload,
            sha256=sha256(payload),
            size=len(payload),
            mode=stat.S_IFREG | 0o444,
            nlink=1,
        ),
        label=f"gate Snapshot constructor ({label})",
    )


def verify_gate_e(
    payload: bytes, *, audit: Any, gate: Any
) -> tuple[dict[str, object], bytes]:
    pattern = re.compile(
        r"m3-geometry-batching-campaign-v4/compiled/(r[1-6])/bin/out_([0-9]+)_0[.]elf"
    )
    expected_paths = {(f"r{geometry}", rank) for geometry in range(1, 7) for rank in range(105)}
    observed: set[tuple[str, int]] = set()
    checked = 0
    assertions = 0
    old_r2_failures = 0
    inventory_payload: bytes | None = None
    inventory_count = 0
    try:
        archive = tarfile.open(fileobj=io.BytesIO(payload), mode="r:gz")
    except (tarfile.TarError, OSError) as exc:
        raise ValidationError("Gate-E archive is unreadable") from exc
    with archive:
        seen_names: set[str] = set()
        for member in archive.getmembers():
            require(member.name not in seen_names, f"duplicate Gate-E member: {member.name}")
            seen_names.add(member.name)
            if member.name == GATE_E_INVENTORY_MEMBER:
                require(member.isreg(), "Gate-E SDK inventory is not regular")
                stream = archive.extractfile(member)
                require(stream is not None, "Gate-E SDK inventory cannot be read")
                inventory_payload = stream.read()
                inventory_count += 1
            match = pattern.fullmatch(member.name)
            if match is None:
                continue
            require(member.isreg(), f"Gate-E ELF is not regular: {member.name}")
            geometry, rank_text = match.groups()
            rank = int(rank_text)
            key = (geometry, rank)
            require(key not in observed, f"duplicate Gate-E ELF identity: {key}")
            observed.add(key)
            stream = archive.extractfile(member)
            require(stream is not None, f"Gate-E ELF cannot be read: {member.name}")
            elf_payload = stream.read()
            require(len(elf_payload) == member.size, f"Gate-E ELF size differs: {member.name}")
            try:
                parsed = audit.ELF._parse_elf(
                    elf_payload,
                    label=f"postflight-{geometry}-rank{rank}",
                    expected_fabric_dimensions=None,
                )
                symbols = audit.ELF._parse_symbols(parsed)
            except Exception as exc:
                raise ValidationError(f"Gate-E ELF parse failed: {member.name}") from exc
            table = parsed.sections_by_name.get(".task_table")
            require(table is not None, f"Gate-E task table is absent: {member.name}")
            for symbol_name, task_id in audit.EXPECTED_TASKS:
                matches = [symbol for symbol in symbols if symbol.name == symbol_name]
                require(len(matches) == 1, f"Gate-E task symbol is not unique: {member.name}:{symbol_name}")
                symbol = matches[0]
                require(
                    symbol.binding == 0
                    and symbol.symbol_type == 2
                    and symbol.section_index == table.index
                    and symbol.value == table.address + task_id * 16
                    and symbol.size_bytes == 16,
                    f"Gate-E corrected task assertion failed: {member.name}:{symbol_name}",
                )
                assertions += 1
            if geometry == "r2":
                implementation = [symbol for symbol in symbols if symbol.name == "reduce_mod.f_send_ctrl"]
                require(len(implementation) == 1, f"Gate-E historical r2 symbol not unique: {member.name}")
                symbol = implementation[0]
                historical_predicate = (
                    symbol.binding == 0
                    and symbol.symbol_type == 2
                    and symbol.section_index == table.index
                    and symbol.value == table.address + 17 * 16
                    and symbol.size_bytes == 16
                )
                if not historical_predicate:
                    old_r2_failures += 1
            checked += 1
    require(observed == expected_paths, "Gate-E exact r1-r6/rank0-104 ELF inventory differs")
    require(inventory_count == 1 and inventory_payload is not None, "Gate-E SDK inventory cardinality differs")
    result = {
        "authenticated_program_elfs_checked": checked,
        "corrected_seven_task_assertions_checked": assertions,
        "corrected_assertions_failed": 0,
        "historical_r2_selector_failures": f"{old_r2_failures}/105",
        "attempt004_exact_elf_directly_rechecked": False,
    }
    require(result == gate.EXPECTED_GATE_E_REGRESSION, "independent Gate-E regression differs")
    return result, inventory_payload


def prepare_source(repo: Path) -> dict[str, Any]:
    git = HardenedGit(repo)
    require(git.text("cat-file", "-t", GOVERNANCE_COMMIT) == "commit", "G object is not a commit")
    require(git.text("rev-parse", f"{GOVERNANCE_COMMIT}^{{tree}}") == GOVERNANCE_TREE, "G tree differs")
    require(
        git.text("rev-list", "--parents", "-n", "1", GOVERNANCE_COMMIT).split()
        == [GOVERNANCE_COMMIT, SOURCE_COMMIT],
        "G is not an exact single-parent child of S",
    )
    require(git.text("rev-parse", f"{SOURCE_COMMIT}^{{tree}}") == SOURCE_TREE, "S tree differs")
    require(git.text("rev-parse", f"{SOURCE_COMMIT}^") == SOURCE_PARENT, "S parent differs")

    gate_oid, gate_payload = git.blob(GOVERNANCE_COMMIT, GATE_RELATIVE)
    _audit_oid, audit_payload = git.blob(GOVERNANCE_COMMIT, AUDITOR_RELATIVE)
    _compiler_facts_oid, compiler_facts_payload = git.blob(
        GOVERNANCE_COMMIT,
        COMPILER_FACTS_RELATIVE,
    )
    fixture_oid, fixture_payload = git.blob(GOVERNANCE_COMMIT, FIXTURE_RELATIVE)
    receipt_oid, receipt_payload = git.blob(GOVERNANCE_COMMIT, RECEIPT_RELATIVE)
    local_audit_path = repo / AUDITOR_RELATIVE
    local_compiler_facts_path = repo / COMPILER_FACTS_RELATIVE
    require(
        stable_file(local_audit_path, label="local authenticated audit module") == audit_payload,
        "local/G audit module differs",
    )
    require(
        stable_file(
            local_compiler_facts_path,
            label="local authenticated compiler-facts dependency",
        )
        == compiler_facts_payload,
        "local/G compiler-facts dependency differs",
    )
    audit_sealed_imports(compiler_facts_payload, origin=f"{GOVERNANCE_COMMIT}:{COMPILER_FACTS_RELATIVE}")
    gate = load_module_from_blob(
        "_run003_postflight_gate_ee74a8e9",
        gate_payload,
        f"{GOVERNANCE_COMMIT}:{GATE_RELATIVE}",
    )
    audit = load_module_from_blob(
        "_run003_postflight_audit_ee74a8e9",
        audit_payload,
        str(local_audit_path),
    )
    require(gate.GOVERNANCE_COMMIT if hasattr(gate, "GOVERNANCE_COMMIT") else GOVERNANCE_COMMIT, "sealed gate did not load")
    require(gate.SOURCE_COMMIT == SOURCE_COMMIT and gate.SOURCE_TREE == SOURCE_TREE, "sealed gate source constants differ")
    require(gate.BRANCH == BRANCH and gate.ACTIVATION_DATE_UTC == ACTIVATION_DATE, "sealed gate branch/date differs")
    require(git_changed_paths(git, GOVERNANCE_COMMIT) == set(gate.G_STAGE_PATHS), "G changed-path allowlist differs")
    require(git_changed_paths(git, SOURCE_COMMIT) == set(gate.SOURCE_CHANGED_PATHS), "S changed-path allowlist differs")
    require(fixture_oid == gate.INACTIVE_RECEIPT_GIT_BLOB, "G fixture blob OID differs")
    require(receipt_oid == gate.INACTIVE_RECEIPT_GIT_BLOB, "G live inactive receipt blob OID differs")
    require(fixture_payload == receipt_payload, "G inactive receipt and fixture payloads differ")
    inactive_snapshot = gate_snapshot(gate, fixture_payload, "inactive-fixture.json")
    inactive = guarded_offline_call(
        lambda: gate._load_inactive_fixture(inactive_snapshot),
        label="gate._load_inactive_fixture",
    )

    workspace = repo.parent
    external_payloads: dict[str, bytes] = {}
    for name, identity in EXTERNAL_FILES.items():
        payload = stable_file(workspace / name, label=f"frozen external {name}")
        check_identity(payload, identity, label=f"frozen external {name}")
        external_payloads[name] = payload

    gate_e_payload = stable_file(repo / GATE_E_RELATIVE, label="frozen Gate-E archive")
    check_identity(gate_e_payload, GATE_E_IDENTITY, label="frozen Gate-E archive")

    bindings = inactive["bindings"]
    closure_payload = external_payloads[gate.ATTEMPT004_CLOSURE_NAME]
    closure = parse_json(closure_payload, label="Attempt004 closure", canonical_required=False)
    guarded_offline_call(
        lambda: gate._validate_attempt004_closure(closure),
        label="gate._validate_attempt004_closure",
    )
    archive_payload = external_payloads[gate.ATTEMPT004_ARCHIVE_NAME]
    archive_contents = guarded_offline_call(
        lambda: gate._validate_attempt004_archive_bytes(archive_payload),
        label="gate._validate_attempt004_archive_bytes",
    )
    guarded_offline_call(
        lambda: gate._validate_attempt004_archive_semantics(archive_contents),
        label="gate._validate_attempt004_archive_semantics",
    )

    symbol_payload = git.blob(GOVERNANCE_COMMIT, gate.SYMBOL_FIXTURE_RELATIVE)[1]
    symbol = parse_json(symbol_payload, label="literal symbol fixture", canonical_required=False)
    guarded_offline_call(
        lambda: gate._validate_symbol_fixture(symbol, bindings["gate_e_archive"]),
        label="gate._validate_symbol_fixture",
    )

    prior_payload = git.blob(GOVERNANCE_COMMIT, gate.PRIOR_RECEIPT_RELATIVE)[1]
    prior = parse_json(prior_payload, label="prior Run002 receipt")
    require(prior.get("status") == gate.ACTIVE_STATUS, "prior Run002 receipt is not active")
    require(prior.get("execution_scope", {}).get("campaign_id") == "m4-v2-run-002", "prior campaign differs")
    require(
        prior.get("authority", {}).get("physical_wse3_execution_authorized") is False,
        "prior receipt claims physical WSE-3 authority",
    )

    dataset_payloads: dict[str, bytes] = {}
    dataset_observed: dict[str, dict[str, object]] = {}
    for name, identity in DATASET_FILES.items():
        payload = stable_file(repo / DATASET_RELATIVE / name, label=f"frozen dataset {name}")
        check_identity(payload, identity, label=f"frozen dataset {name}")
        dataset_payloads[name] = payload
        dataset_observed[name] = {"bytes": len(payload), "sha256": sha256(payload)}
    manifest = parse_json(dataset_payloads["manifest.json"], label="dataset manifest", canonical_required=False)
    require(manifest.get("payload_sha256") == DATASET_FILES["arrays.npz"][1], "dataset manifest arrays binding differs")
    require(
        manifest.get("source_evidence", {}).get("payload_sha256") == DATASET_FILES["source-evidence.npz"][1],
        "dataset manifest source-evidence binding differs",
    )

    snapshots = {
        "gate": gate_snapshot(gate, gate_payload, "gate.py"),
        "wrapper": gate_snapshot(
            gate,
            git.blob(GOVERNANCE_COMMIT, gate.WRAPPER_RELATIVE)[1],
            "wrapper.sh",
        ),
        "inactive_fixture": inactive_snapshot,
    }
    expected_inputs = guarded_offline_call(
        lambda: gate._expected_q_inputs(
            inactive=inactive,
            snapshots=snapshots,
            git=git,
            governance_commit=GOVERNANCE_COMMIT,
        ),
        label="gate._expected_q_inputs",
    )
    regression, gate_e_inventory = guarded_offline_call(
        lambda: verify_gate_e(gate_e_payload, audit=audit, gate=gate),
        label="authenticated Gate-E ELF regression",
    )
    return {
        "git": git,
        "gate": gate,
        "audit": audit,
        "inactive": inactive,
        "expected_inputs": expected_inputs,
        "dataset_payloads": dataset_payloads,
        "dataset_observed": dataset_observed,
        "external_payloads": external_payloads,
        "gate_e_payload": gate_e_payload,
        "gate_e_inventory": gate_e_inventory,
        "gate_e_regression": regression,
        "gate_oid": gate_oid,
    }


def safe_tar_name(name: str) -> bool:
    path = PurePosixPath(name)
    return bool(name) and path.as_posix() == name and not path.is_absolute() and ".." not in path.parts


def read_raw_archive(payload: bytes) -> tuple[dict[str, bytes], dict[str, int], dict[str, Any], dict[str, object]]:
    try:
        archive = tarfile.open(fileobj=io.BytesIO(payload), mode="r:gz")
    except (tarfile.TarError, OSError) as exc:
        raise ValidationError("raw evidence is not a readable gzip tar") from exc
    data: dict[str, bytes] = {}
    modes: dict[str, int] = {}
    ordered_names: list[str] = []
    with archive:
        for member in archive.getmembers():
            require(member.isreg(), f"raw evidence member is not regular: {member.name}")
            require(safe_tar_name(member.name), f"unsafe raw evidence member: {member.name}")
            require(member.name not in data, f"duplicate raw evidence member: {member.name}")
            require(
                member.uid == 0
                and member.gid == 0
                and member.mtime == 0
                and member.uname in ("", None)
                and member.gname in ("", None)
                and member.linkname == ""
                and not member.pax_headers
                and member.devmajor == 0
                and member.devminor == 0,
                f"raw evidence metadata differs: {member.name}",
            )
            stream = archive.extractfile(member)
            require(stream is not None, f"raw evidence member cannot be read: {member.name}")
            content = stream.read()
            require(len(content) == member.size, f"raw evidence member size differs: {member.name}")
            data[member.name] = content
            modes[member.name] = member.mode
            ordered_names.append(member.name)
    manifest_name = f"{RAW_PREFIX}/evidence-manifest.json"
    require(ordered_names and ordered_names[0] == manifest_name, "raw manifest is not the first member")
    require(modes.get(manifest_name) == 0o400, "raw manifest mode differs")
    manifest_payload = data[manifest_name]
    manifest = parse_json(manifest_payload, label="raw evidence manifest")
    require(
        set(manifest) == {"governance_commit", "members", "observations", "schema", "status", "version"},
        "raw manifest topology differs",
    )
    require(manifest.get("schema") == RAW_SCHEMA and manifest.get("version") == 1, "raw manifest schema differs")
    require(manifest.get("status") == "complete-compiler-free-qualification-evidence", "raw status differs")
    require(manifest.get("governance_commit") == GOVERNANCE_COMMIT, "raw governance binding differs")
    members = manifest.get("members")
    require(type(members) is list and members, "raw member ledger is absent")
    ledger_paths: list[str] = []
    for item in members:
        require(type(item) is dict and set(item) == {"bytes", "mode", "path", "sha256"}, "raw ledger row differs")
        name = item["path"]
        require(type(name) is str and name.startswith(f"{RAW_PREFIX}/") and safe_tar_name(name), "raw ledger path differs")
        require(name in data and name != manifest_name, f"raw ledger target differs: {name}")
        require(
            item["bytes"] == len(data[name])
            and item["sha256"] == sha256(data[name])
            and item["mode"] == f"{modes[name]:04o}",
            f"raw ledger identity differs: {name}",
        )
        require(modes[name] in {0o400, 0o500, 0o600}, f"raw member mode is outside allowlist: {name}")
        ledger_paths.append(name)
    require(ledger_paths == sorted(ledger_paths), "raw ledger is not sorted")
    require(len(ledger_paths) == len(set(ledger_paths)), "raw ledger has duplicate paths")
    require(set(ledger_paths) == set(data) - {manifest_name}, "raw archive/ledger inventory differs")
    require(ordered_names[1:] == ledger_paths, "raw archive physical order differs from ledger")
    relatives = {name.removeprefix(f"{RAW_PREFIX}/") for name in ledger_paths}
    missing = REQUIRED_RAW_RECORDS - relatives
    require(not missing, f"raw required records are absent: {sorted(missing)}")
    for label in REQUIRED_LOG_LABELS:
        for suffix in ("stdout", "stderr", "exit-status"):
            required = f"logs/{label}.{suffix}"
            require(required in relatives, f"raw command log is absent: {required}")
        require(
            data[f"{RAW_PREFIX}/logs/{label}.exit-status"] == b"0\n",
            f"raw command exit status is nonzero: {label}",
        )
        require(
            data[f"{RAW_PREFIX}/logs/{label}.stderr"] == b"",
            f"raw command stderr is nonempty: {label}",
        )
    summary = {
        "manifest_bytes": len(manifest_payload),
        "manifest_sha256": sha256(manifest_payload),
        "members": len(members) + 1,
    }
    return data, modes, manifest, summary


def raw_member(data: dict[str, bytes], relative: str) -> bytes:
    name = f"{RAW_PREFIX}/{relative}"
    require(name in data, f"raw member is absent: {relative}")
    return data[name]


def raw_json(
    data: dict[str, bytes], relative: str, *, canonical_required: bool = True
) -> dict[str, Any]:
    return parse_json(
        raw_member(data, relative),
        label=f"raw {relative}",
        canonical_required=canonical_required,
    )


def inspect_package(
    package_payload: bytes,
    *,
    raw_package_manifest: bytes,
    source: dict[str, Any],
) -> tuple[dict[str, bytes], dict[str, Any]]:
    try:
        archive = tarfile.open(fileobj=io.BytesIO(package_payload), mode="r:")
    except (tarfile.TarError, OSError) as exc:
        raise ValidationError("qualification package is not a readable tar") from exc
    files: dict[str, bytes] = {}
    directories: set[str] = set()
    physical_names: list[str] = []
    with archive:
        for member in archive.getmembers():
            physical_names.append(member.name)
            require(safe_tar_name(member.name.rstrip("/")), f"unsafe package member: {member.name}")
            require(
                member.uid == 0
                and member.gid == 0
                and member.mtime == 0
                and member.uname in ("", None)
                and member.gname in ("", None)
                and member.linkname == ""
                and not member.pax_headers
                and member.devmajor == 0
                and member.devminor == 0,
                f"package metadata differs: {member.name}",
            )
            if member.isdir():
                require(member.mode == 0o700 and member.size == 0, f"package directory differs: {member.name}")
                normalized = member.name.rstrip("/")
                require(normalized not in directories, f"duplicate package directory: {member.name}")
                directories.add(normalized)
                continue
            require(member.isreg(), f"package member is not a regular file: {member.name}")
            require(member.name not in files, f"duplicate package file: {member.name}")
            require(member.mode == 0o400, f"package file mode differs: {member.name}")
            stream = archive.extractfile(member)
            require(stream is not None, f"package member cannot be read: {member.name}")
            payload = stream.read()
            require(len(payload) == member.size, f"package file size differs: {member.name}")
            files[member.name] = payload
    manifest_name = "payload/package-manifest.json"
    require(manifest_name in files, "package manifest is absent")
    require(files[manifest_name] == raw_package_manifest, "raw/package manifest payload differs")
    manifest = parse_json(files[manifest_name], label="qualification package manifest")
    require(
        set(manifest) == {"governance_commit", "members", "schema", "status", "version"},
        "package manifest topology differs",
    )
    require(manifest.get("schema") == PACKAGE_SCHEMA and manifest.get("version") == 1, "package schema differs")
    require(manifest.get("governance_commit") == GOVERNANCE_COMMIT, "package G binding differs")
    require(manifest.get("status") == "sealed-offline-package", "package status differs")
    members = manifest.get("members")
    require(type(members) is list and members, "package member ledger is absent")
    paths: list[str] = []
    for item in members:
        require(type(item) is dict and set(item) == {"bytes", "mode", "path", "sha256"}, "package ledger row differs")
        relative = item["path"]
        require(type(relative) is str and safe_tar_name(relative), "package ledger path differs")
        name = f"payload/{relative}"
        require(name in files, f"package ledger target is absent: {relative}")
        payload = files[name]
        require(
            item["bytes"] == len(payload)
            and item["sha256"] == sha256(payload)
            and item["mode"] == "0400",
            f"package ledger identity differs: {relative}",
        )
        paths.append(relative)
    require(paths == sorted(paths) and len(paths) == len(set(paths)), "package ledger ordering differs")
    require({f"payload/{path}" for path in paths} == set(files) - {manifest_name}, "package file inventory differs")
    expected_directories = {
        "payload",
        *{
            parent.as_posix()
            for name in files
            for parent in PurePosixPath(name).parents
            if parent.as_posix() != "."
        },
    }
    require(directories == expected_directories, "package directory topology differs")

    expected_paths = {
        "governance.bundle",
        "scripts/run003_q_qualify_v2.sh",
        "scripts/run003_q_container_probe_v2.py",
        "scripts/run003_q_record_builder_v2.py",
        "scripts/run003_q_artifact_tools_v2.py",
        "overlay/data/manifest.json",
        "overlay/data/arrays.npz",
        "overlay/data/source-evidence.npz",
        "overlay/gate-e/m3-geometry-batching-campaign-v4-final-a13b264c1878.tar.gz",
        *{f"overlay/external/{name}" for name in EXTERNAL_FILES},
    }
    require(set(paths) == expected_paths, "package exact member allowlist differs")
    for name, payload in source["dataset_payloads"].items():
        require(files[f"payload/overlay/data/{name}"] == payload, f"package/local dataset differs: {name}")
    require(
        files["payload/overlay/gate-e/m3-geometry-batching-campaign-v4-final-a13b264c1878.tar.gz"]
        == source["gate_e_payload"],
        "package/local Gate-E archive differs",
    )
    for name, payload in source["external_payloads"].items():
        require(files[f"payload/overlay/external/{name}"] == payload, f"package/local external differs: {name}")
    return files, manifest


def validate_bundle(bundle_path: Path, package_bundle: bytes, git: HardenedGit) -> dict[str, object]:
    bundle_payload = stable_file(bundle_path, label="standalone sealed governance bundle")
    require(bundle_payload == package_bundle, "standalone/package governance bundle differs")
    heads = git.text("bundle", "list-heads", str(bundle_path)).splitlines()
    require(heads == [f"{GOVERNANCE_COMMIT} refs/heads/{BRANCH}"], "governance bundle head differs")
    git.data("bundle", "verify", str(bundle_path))
    return {"bytes": len(bundle_payload), "sha256": sha256(bundle_payload), "heads": heads}


def expected_ssh_argv(capture_dir: Path, *, known_hosts_name: str = "run003_q_known_hosts_v2") -> list[str]:
    known_hosts = str(capture_dir / known_hosts_name).replace("\\", "/")
    return [
        r"C:\Windows\System32\OpenSSH\ssh.exe",
        "-F", "NUL", "-4", "-T", "-i", r"C:\Users\eyupa\Desktop\crbrs.pem",
        "-o", "IdentitiesOnly=yes",
        "-o", "IdentityAgent=none",
        "-o", "BatchMode=yes",
        "-o", "PasswordAuthentication=no",
        "-o", "KbdInteractiveAuthentication=no",
        "-o", "PreferredAuthentications=publickey",
        "-o", "NumberOfPasswordPrompts=0",
        "-o", "ConnectionAttempts=1",
        "-o", "ConnectTimeout=15",
        "-o", "ServerAliveInterval=30",
        "-o", "ServerAliveCountMax=6",
        "-o", "TCPKeepAlive=yes",
        "-o", f'UserKnownHostsFile="{known_hosts}"',
        "-o", "GlobalKnownHostsFile=NUL",
        "-o", "StrictHostKeyChecking=yes",
        "-o", "HostKeyAlgorithms=ssh-ed25519",
        "-o", "HostKeyAlias=13.60.31.131",
        "-o", "CheckHostIP=yes",
        "-o", "CanonicalizeHostname=no",
        "-o", "UpdateHostKeys=no",
        "-o", "VerifyHostKeyDNS=no",
        "-o", "ProxyCommand=none",
        "-o", "ProxyJump=none",
        "-o", "ProxyUseFdpass=no",
        "-o", "ControlMaster=no",
        "-o", "ControlPath=none",
        "-o", "ControlPersist=no",
        "-o", "Compression=no",
        "-o", "ClearAllForwardings=yes",
        "-o", "ExitOnForwardFailure=yes",
        "-o", "GatewayPorts=no",
        "-o", "ForwardAgent=no",
        "-o", "ForwardX11=no",
        "-o", "ForwardX11Trusted=no",
        "-o", "Tunnel=no",
        "-o", "PermitLocalCommand=no",
        "-o", "KnownHostsCommand=none",
        "-o", "EscapeChar=none",
        "-o", "RequestTTY=no",
        "-o", "LogLevel=ERROR",
        "ubuntu@13.60.31.131",
        REMOTE_COMMAND,
    ]


def validate_identity_record(
    record: object,
    *,
    label: str,
    expected_path: Path,
    payload: bytes | None,
    expected_bytes: int,
    expected_sha: str,
    expected_nlink: int,
) -> None:
    require(type(record) is dict and set(record) == {"bytes", "nlink", "path", "sha256"}, f"{label} identity topology differs")
    require(Path(record["path"]) == expected_path, f"{label} captured path differs")
    require(
        record["bytes"] == expected_bytes
        and record["sha256"] == expected_sha
        and record["nlink"] == expected_nlink,
        f"{label} captured identity differs",
    )
    if payload is not None:
        require(len(payload) == expected_bytes and sha256(payload) == expected_sha, f"{label} local identity differs")


def validate_driver_embedding(driver: bytes, package: bytes) -> None:
    begin = b"base64 -d >\"${PACKAGE}\" <<'RUN003_Q_PACKAGE_BASE64'\n"
    end = b"\nRUN003_Q_PACKAGE_BASE64\n"
    require(driver.count(begin) == 1 and driver.count(end) == 1, "driver package frame cardinality differs")
    encoded = driver.split(begin, 1)[1].split(end, 1)[0]
    require(not any(ch in encoded for ch in (b"\r", b" ", b"\t")), "driver package base64 whitespace differs")
    lines = encoded.split(b"\n")
    require(lines and all(len(line) == 76 for line in lines[:-1]), "driver package base64 wrapping differs")
    require(1 <= len(lines[-1]) <= 76, "driver final package base64 line differs")
    try:
        recovered = base64.b64decode(b"".join(lines), validate=True)
    except (ValueError, binascii.Error) as exc:
        raise ValidationError("driver package base64 is invalid") from exc
    require(recovered == package, "driver does not embed the exact captured package")
    required_counts = {
        b"[[ ! -e \"${RUN003_CLAIM}\" && ! -L \"${RUN003_CLAIM}\" ]]": 2,
        b"[[ ! -e \"${CONTROL}\" && ! -L \"${CONTROL}\" ]]": 1,
        b"[[ ! -e \"${NAMESPACE}\" && ! -L \"${NAMESPACE}\" ]]": 1,
        b"# This mkdir is deliberately the first remote filesystem write.": 1,
        b"export TMPDIR=\"${NAMESPACE}\"": 1,
        b"PATH=/usr/bin:/bin TMPDIR=\"${NAMESPACE}\"": 1,
        b"exec /usr/bin/env -i HOME=/home/ubuntu": 1,
        b"readonly NAMESPACE='/home/ubuntu/waferqeq-run003-preactivation-ee74a8e959cc-v2'": 1,
        b"readonly CONTROL='/home/ubuntu/waferqeq-run003-unbound-control-f388c71ceaf0.txt'": 1,
        b"readonly PRIOR_NAMESPACE='/home/ubuntu/waferqeq-run003-preactivation-ee74a8e959cc-v1'": 1,
        b"readonly PRIOR_PACKAGE_BYTES='37386240'": 1,
        b"readonly PRIOR_PACKAGE_SHA256='9de47f8c9f1fc189a08e0d5ae7865eb37dafbc3409dedf30ab56aa38ada0c3ab'": 1,
        b'for prior_absent in "${PRIOR_Q}" "${PRIOR_RAW}" "${PRIOR_CONTROL}" "${PRIOR_RESULTS}"; do': 1,
        b'readonly PACKAGE="${NAMESPACE}/wafer-qeq-run003-q-package-ee74a8e959cc-v2.tar"': 1,
        b'readonly QUALIFIER="${NAMESPACE}/payload/scripts/run003_q_qualify_v2.sh"': 1,
    }
    require(
        all(driver.count(fragment) == count for fragment, count in required_counts.items()),
        "driver prewrite/terminal contract differs",
    )
    marker = driver.index(b"# This mkdir is deliberately the first remote filesystem write.")
    for fragment in (
        b'[[ -d "${PRIOR_NAMESPACE}" && ! -L "${PRIOR_NAMESPACE}"',
        b'[[ -f "${PRIOR_PACKAGE}" && ! -L "${PRIOR_PACKAGE}"',
        b'PRIOR_PACKAGE_OBSERVED="$(sha256sum -- "${PRIOR_PACKAGE}")"',
        b'for prior_absent in "${PRIOR_Q}" "${PRIOR_RAW}" "${PRIOR_CONTROL}" "${PRIOR_RESULTS}"; do',
    ):
        require(driver.find(fragment, 0, marker) >= 0, "attempt-v1 preservation check moved after first write")
    for forbidden in (
        b'>"${PRIOR',
        b'>>"${PRIOR',
        b'chmod 0400 -- "${PRIOR',
        b'mkdir -m 0700 -- "${PRIOR',
        b'tar --extract --file "${PRIOR',
        b'cp -- "${PRIOR',
        b'mv -- "${PRIOR',
        b'rm -- "${PRIOR',
        b'touch -- "${PRIOR',
        b'truncate -- "${PRIOR',
        b'tee "${PRIOR',
    ):
        require(forbidden not in driver, f"driver can write below attempt-v1 paths: {forbidden!r}")


def exact_stdout(q_payload: bytes, raw_payload: bytes) -> bytes:
    q_sha = sha256(q_payload)
    raw_sha = sha256(raw_payload)
    return (
        b"RUN003_Q_PAYLOAD_BEGIN\n"
        + f"Q_BYTES={len(q_payload)}\nQ_SHA256={q_sha}\nQ_BASE64=".encode("ascii")
        + base64.b64encode(q_payload)
        + b"\nRUN003_Q_PAYLOAD_END\n"
        + b"RUN003_Q_RAW_EVIDENCE_BEGIN\n"
        + f"RAW_BYTES={len(raw_payload)}\nRAW_SHA256={raw_sha}\nRAW_BASE64=".encode("ascii")
        + base64.b64encode(raw_payload)
        + b"\nRUN003_Q_RAW_EVIDENCE_END\n"
        + (
            "RUN003_Q_QUALIFICATION_PASS "
            f"governance={GOVERNANCE_COMMIT} q={len(q_payload)}:{q_sha} "
            f"raw={len(raw_payload)}:{raw_sha} retry=false compiler=false simulator=false\n"
        ).encode("ascii")
        + TERMINAL_MARKER
    )


def decode_capture_stream(value: object, *, label: str) -> bytes:
    require(type(value) is dict and set(value) == {"base64", "bytes", "sha256"}, f"capture {label} topology differs")
    encoded = value["base64"]
    require(type(encoded) is str and encoded.isascii(), f"capture {label} base64 differs")
    try:
        payload = base64.b64decode(encoded.encode("ascii"), validate=True)
    except (ValueError, binascii.Error) as exc:
        raise ValidationError(f"capture {label} base64 is invalid") from exc
    require(value["bytes"] == len(payload) and value["sha256"] == sha256(payload), f"capture {label} identity differs")
    return payload


def validate_capture(
    capture_payload: bytes,
    *,
    capture_path: Path,
    q_payload: bytes,
    raw_payload: bytes,
    raw_summary: dict[str, object],
) -> tuple[dict[str, Any], dict[str, Any]]:
    capture = parse_json(capture_payload, label="launch capture")
    expected_keys = {
        "argv", "connection_processes_started", "ended_utc", "exit_code", "input_identities",
        "local_timeout_seconds", "remote_timeout_seconds", "retry_performed", "schema", "started_utc",
        "status", "stderr", "stdin", "stdout", "terminal_evidence", "timed_out", "transport_scope",
        "version",
    }
    require(set(capture) == expected_keys, "launch capture topology differs")
    require(capture.get("schema") == CAPTURE_SCHEMA and capture.get("version") == 1, "capture schema differs")
    require(capture.get("status") == "ssh-completed-success", "capture does not report SSH success")
    require(capture.get("connection_processes_started") == 1, "capture connection-process count differs")
    require(capture.get("retry_performed") is False, "capture reports a retry")
    require(capture.get("timed_out") is False and capture.get("exit_code") == 0, "capture timeout/exit differs")
    require(capture.get("local_timeout_seconds") == 3660 and capture.get("remote_timeout_seconds") == 3600, "capture timeout contract differs")
    require(capture.get("argv") == expected_ssh_argv(capture_path.parent), "capture SSH argv differs")
    require(
        capture.get("transport_scope")
        == {
            "compiler_authorized": False,
            "physical_wse3_authorized": False,
            "run003_claim_authorized": False,
            "run003_results_root_authorized": False,
        },
        "capture transport scope differs",
    )
    started = parse_z(capture.get("started_utc"), label="capture start")
    ended = parse_z(capture.get("ended_utc"), label="capture end")
    require(started <= ended and started.date().isoformat() == ACTIVATION_DATE, "capture time ordering/date differs")
    stdout = decode_capture_stream(capture.get("stdout"), label="stdout")
    stderr = decode_capture_stream(capture.get("stderr"), label="stderr")
    require(stderr == b"", "capture remote stderr is nonempty")
    require(stdout == exact_stdout(q_payload, raw_payload), "capture stdout exact terminal grammar differs")
    require(stdout.count(TERMINAL_MARKER) == 1 and stdout.endswith(TERMINAL_MARKER), "capture terminal marker differs")

    identities = capture.get("input_identities")
    require(
        type(identities) is dict
        and set(identities)
        == {
            "driver",
            "known_hosts",
            "package",
            "pem",
            "prior_attempt_capture",
            "ssh_executable",
        },
        "capture input identities differ",
    )
    directory = capture_path.parent
    driver_path = directory / "run003_q_one_connection_driver_v2.materialized.sh"
    package_path = directory / "wafer-qeq-run003-q-package-ee74a8e959cc-v2.tar"
    known_hosts_path = directory / "run003_q_known_hosts_v2"
    prior_capture_path = directory / "run003_q_launch_capture_attempt-v1.preserved.json"
    pem_path = Path(r"C:\Users\eyupa\Desktop\crbrs.pem")
    ssh_path = Path(r"C:\Windows\System32\OpenSSH\ssh.exe")
    driver = stable_file(driver_path, label="materialized one-connection driver")
    package = stable_file(package_path, label="sealed qualification package")
    known_hosts = stable_file(known_hosts_path, label="pinned known-hosts")
    prior_capture = stable_file(prior_capture_path, label="preserved attempt-v1 launch capture")
    pem = stable_file(pem_path, label="SSH private key")
    ssh_executable = stable_file(ssh_path, label="OpenSSH executable", expected_nlink=2)
    check_identity(driver, DRIVER_IDENTITY, label="materialized v2 driver")
    check_identity(package, PACKAGE_IDENTITY, label="sealed v2 qualification package")
    require(known_hosts == KNOWN_HOSTS_BYTES and sha256(known_hosts) == KNOWN_HOSTS_SHA256, "known-hosts payload differs")
    require(len(pem) == 1674 and sha256(pem) == PEM_SHA256, "local PEM identity differs")
    require(len(ssh_executable) == 1255424 and sha256(ssh_executable) == SSH_SHA256, "local OpenSSH identity differs")
    check_identity(prior_capture, PRESERVED_V1_CAPTURE_IDENTITY, label="preserved attempt-v1 launch capture")
    validate_identity_record(
        identities["driver"], label="driver", expected_path=driver_path, payload=driver,
        expected_bytes=len(driver), expected_sha=sha256(driver), expected_nlink=1,
    )
    validate_identity_record(
        identities["package"], label="package", expected_path=package_path, payload=package,
        expected_bytes=len(package), expected_sha=sha256(package), expected_nlink=1,
    )
    validate_identity_record(
        identities["known_hosts"], label="known_hosts", expected_path=known_hosts_path, payload=known_hosts,
        expected_bytes=94, expected_sha=KNOWN_HOSTS_SHA256, expected_nlink=1,
    )
    validate_identity_record(
        identities["prior_attempt_capture"],
        label="preserved attempt-v1 launch capture",
        expected_path=prior_capture_path,
        payload=prior_capture,
        expected_bytes=PRESERVED_V1_CAPTURE_IDENTITY[0],
        expected_sha=PRESERVED_V1_CAPTURE_IDENTITY[1],
        expected_nlink=1,
    )
    validate_identity_record(
        identities["pem"], label="PEM", expected_path=pem_path, payload=pem,
        expected_bytes=1674, expected_sha=PEM_SHA256, expected_nlink=1,
    )
    validate_identity_record(
        identities["ssh_executable"], label="OpenSSH", expected_path=ssh_path, payload=ssh_executable,
        expected_bytes=1255424, expected_sha=SSH_SHA256, expected_nlink=2,
    )
    stdin = capture.get("stdin")
    require(
        type(stdin) is dict
        and set(stdin) == {"bytes", "remote_full_consumption_proven", "sha256", "submitted_via_single_communicate"}
        and stdin.get("bytes") == len(driver)
        and stdin.get("sha256") == sha256(driver)
        and stdin.get("remote_full_consumption_proven") is True
        and stdin.get("submitted_via_single_communicate") is True,
        "capture stdin/driver binding differs",
    )
    validate_driver_embedding(driver, package)
    expected_terminal = {
        "errors": [],
        "q": {"bytes": len(q_payload), "sha256": sha256(q_payload)},
        "raw": {"bytes": len(raw_payload), "sha256": sha256(raw_payload)},
        "raw_manifest": raw_summary,
    }
    require(capture.get("terminal_evidence") == expected_terminal, "capture terminal-evidence summary differs")
    return capture, {
        "driver": driver,
        "identities": identities,
        "known_hosts": known_hosts,
        "package": package,
        "prior_attempt_capture": prior_capture,
    }


def validate_launch_intent(
    intent_path: Path,
    *,
    capture: dict[str, Any],
    identities: dict[str, Any],
) -> tuple[dict[str, Any], bytes]:
    expected_path = intent_path.parent / "run003_q_launch_intent_v2.json"
    require(intent_path == expected_path, "launch-intent filename differs")
    intent_payload = stable_file(intent_path, label="Run003 Q v2 launch intent")
    require(
        not (intent_path.lstat().st_mode & stat.S_IWUSR),
        "launch intent is not immutable/read-only",
    )
    intent = validate_launch_intent_payload(
        intent_payload,
        capture=capture,
        identities=identities,
    )
    return intent, intent_payload


def validate_launch_intent_payload(
    intent_payload: bytes,
    *,
    capture: dict[str, Any],
    identities: dict[str, Any],
) -> dict[str, Any]:
    intent = parse_json(intent_payload, label="Run003 Q v2 launch intent")
    require(
        set(intent)
        == {
            "connection_process_budget",
            "connection_processes_started_at_claim",
            "created_utc",
            "endpoint",
            "frozen_input_identities",
            "remote_command",
            "retry_authorized",
            "schema",
            "status",
            "version",
        },
        "launch-intent topology differs",
    )
    require(intent.get("schema") == INTENT_SCHEMA, "launch-intent schema differs")
    require(type(intent.get("version")) is int and intent.get("version") == 2, "launch-intent version differs")
    require(
        intent.get("status") == "one-connection-launch-intent-claimed",
        "launch-intent status differs",
    )
    require(
        type(intent.get("connection_process_budget")) is int
        and intent.get("connection_process_budget") == 1
        and type(intent.get("connection_processes_started_at_claim")) is int
        and intent.get("connection_processes_started_at_claim") == 0,
        "launch-intent connection budget differs",
    )
    require(intent.get("retry_authorized") is False, "launch intent authorizes retry")
    require(intent.get("endpoint") == "ubuntu@13.60.31.131", "launch-intent endpoint differs")
    require(intent.get("remote_command") == REMOTE_COMMAND, "launch-intent remote command differs")
    require(
        intent.get("created_utc") == capture.get("started_utc"),
        "launch-intent/capture start time differs",
    )
    parse_z(intent.get("created_utc"), label="launch-intent creation time")
    require(
        intent.get("frozen_input_identities") == identities,
        "launch-intent/capture frozen identities differ",
    )
    return intent


def validate_junit(payload: bytes) -> dict[str, int]:
    try:
        root = ET.fromstring(payload)
    except ET.ParseError as exc:
        raise ValidationError("raw focused JUnit is invalid XML") from exc
    cases = list(root.iter("testcase"))
    result = {
        "tests": len(cases),
        "failures": sum(case.find("failure") is not None for case in cases),
        "errors": sum(case.find("error") is not None for case in cases),
        "skipped": sum(case.find("skipped") is not None for case in cases),
    }
    require(result == {"tests": 667, "failures": 0, "errors": 0, "skipped": 0}, "focused JUnit is not exactly 667/667 all-pass")
    return result


def normalize_oracle(oracle: dict[str, Any]) -> dict[str, object]:
    return {
        "status": oracle.get("status"),
        "schedule_fingerprint_sha256": oracle.get("schedule_fingerprint_sha256"),
        "expected_ap_sha256": oracle.get("expected_ap_sha256"),
        "payload_word_hops": {
            "P": oracle.get("arms", {}).get("packed_exact", {}).get("global_audit_sums", {}).get("payload_words"),
            "S": oracle.get("arms", {}).get("packed_sparse", {}).get("global_audit_sums", {}).get("payload_words"),
        },
        "physical_send_operations": {
            "P": oracle.get("arms", {}).get("packed_exact", {}).get("global_audit_sums", {}).get("physical_send_operations"),
            "S": oracle.get("arms", {}).get("packed_sparse", {}).get("global_audit_sums", {}).get("physical_send_operations"),
        },
    }


def validate_raw_cross_bindings(
    data: dict[str, bytes],
    *,
    raw_manifest: dict[str, Any],
    q_payload: bytes,
    q: dict[str, Any],
    source: dict[str, Any],
    package_manifest: dict[str, Any],
) -> dict[str, object]:
    gate = source["gate"]
    require(raw_manifest.get("observations") == q["observations"] == gate.Q_OBSERVATIONS, "raw/Q observations differ")
    require(raw_member(data, "records/run003-preactivation-q.json") == q_payload, "raw does not contain exact retrieved Q")

    absence = raw_json(data, "records/absence.json")
    pre = raw_json(data, "records/process-census-pre.json")
    post = raw_json(data, "records/process-census-post.json")
    require(absence == q["qualification"]["run003_absence"], "raw/Q Run003 absence differs")
    require(pre == q["qualification"]["live_process_census"]["pre"], "raw/Q pre-census differs")
    require(post == q["qualification"]["live_process_census"]["post"], "raw/Q post-census differs")

    control_before = raw_json(data, "records/control-before.json")
    control_after = raw_json(data, "records/control-after.json")
    control_creation = raw_json(data, "records/control-creation.json")
    require(set(control_before) == {"snapshot"} and control_before == control_after, "control snapshots differ")
    snapshot = control_before["snapshot"]
    require(
        control_creation
        == {
            "bytes": len(CONTROL_PAYLOAD),
            "mode": "0400",
            "path": CONTROL_PATH,
            "sha256": sha256(CONTROL_PAYLOAD),
            "status": "exclusive-control-created",
        },
        "control creation record differs",
    )
    require(
        snapshot.get("bytes") == len(CONTROL_PAYLOAD)
        and snapshot.get("sha256") == sha256(CONTROL_PAYLOAD)
        and snapshot.get("mode") == "0400"
        and snapshot.get("present") is True
        and snapshot.get("symlink") is False
        and snapshot.get("type") == "regular",
        "control snapshot identity differs",
    )

    mount = raw_json(data, "records/container-mount.json")
    require(mount.get("schema") == "waferqeq.m4-run003-container-probe.v1" and mount.get("version") == 1, "container probe schema differs")
    require(mount.get("status") == "container-isolation-and-readonly-binds-passed", "container probe status differs")
    require(mount.get("governance_commit") == GOVERNANCE_COMMIT, "container probe G differs")
    require(mount.get("observations") == q["observations"], "container/Q observations differ")
    require(mount.get("readonly_bind_write_denials") == q["qualification"]["readonly_bind_write_denials"], "container/Q denials differ")
    home_q = q["qualification"]["contained_home_mount_evidence"]
    require(home_q.get("host_home_control") == {
        "path": CONTROL_PATH,
        "inside_visible": False,
        "host_unchanged_after_probe": True,
        "before": snapshot,
        "after": snapshot,
    }, "Q host-home control binding differs")
    home_without_control = dict(home_q)
    home_without_control.pop("host_home_control", None)
    require(home_without_control == mount.get("contained_home_mount"), "container/Q contained-home mount differs")
    require(
        mount.get("container_home_isolated") is True
        and mount.get("host_home_exposed") is False
        and mount.get("unbound_control_inside_visible") is False,
        "container isolation flags differ",
    )
    expected_roles = set(gate.EXPECTED_CONTAINER_ISOLATION["readonly_binds"])
    require(set(mount.get("bind_mounts", {})) == expected_roles, "container exact bind roles differ")
    for role, entry in mount["bind_mounts"].items():
        require("ro" in entry.get("mount_options", []) and "rw" not in entry.get("mount_options", []), f"container bind is not read-only: {role}")
    repo_bind = mount.get("repository_root_pwd_bind", {})
    require(repo_bind.get("mode") == "rw" and repo_bind.get("mountinfo_exact_target") is True, "repository bind differs")
    require("rw" in repo_bind.get("mountinfo", {}).get("mount_options", []), "repository bind is not read-write")

    qualified_payload = raw_member(data, "records/qualified-output-probe.json")
    qualified = parse_json(qualified_payload, label="qualified-output probe")
    require(
        qualified
        == {
            "compiler_executed": False,
            "governance_commit": GOVERNANCE_COMMIT,
            "materialization_executed": False,
            "physical_wse3_executed": False,
            "schema": "waferqeq.m4-run003-qualified-output-probe.v1",
            "simulator_or_runtime_executed": False,
            "status": "container-probe-passed-awaiting-host-rehash",
            "timing_or_outcome_accessed": False,
            "version": 1,
        },
        "qualified-output probe differs",
    )
    qualified_id = {"bytes": len(qualified_payload), "sha256": sha256(qualified_payload)}
    require(mount.get("qualified_output") == qualified_id, "container/qualified-output identity differs")

    junit_payload = raw_member(data, "records/focused-tests.junit.xml")
    junit_result = validate_junit(junit_payload)
    junit_id = {"bytes": len(junit_payload), "sha256": sha256(junit_payload)}
    require(q["qualification"]["focused_tests"]["junit"] == junit_id, "Q/JUnit identity differs")
    require(
        q["qualification"]["focused_tests"]["tests"]
        == {"count": 667, "failures": 0, "errors": 0, "skipped": 0},
        "Q focused-test counts differ",
    )
    persistence_inside = raw_json(data, "records/persistence-inside.json")
    require(
        persistence_inside == {"focused_tests_junit": junit_id, "qualified_output_probe": qualified_id},
        "inside persistence identity differs",
    )
    for role, identity in (("focused_tests_junit", junit_id), ("qualified_output_probe", qualified_id)):
        expected = {
            "inside_bytes": identity["bytes"],
            "inside_sha256": identity["sha256"],
            "host_bytes": identity["bytes"],
            "host_sha256": identity["sha256"],
            "persisted": True,
            "host_rehashed": True,
        }
        require(q["qualification"]["persistence"][role] == expected, f"Q persistence differs: {role}")

    oracle_raw = raw_json(data, "records/host-oracle.json", canonical_required=False)
    oracle = normalize_oracle(oracle_raw)
    require(oracle == gate.EXPECTED_HOST_ORACLE == q["qualification"]["host_oracle"], "raw/Q host oracle differs")

    actual_inventory = raw_member(data, "records/sdk-directory.actual.inventory")
    gate_inventory = raw_member(data, "records/sdk-directory.gate-e.inventory")
    require(actual_inventory == gate_inventory == source["gate_e_inventory"], "SDK inventory three-way binding differs")
    lines = actual_inventory.decode("utf-8", errors="strict").splitlines()
    require(len(lines) == 11 and lines == sorted(lines) and len(lines) == len(set(lines)), "SDK inventory is not exact sorted 11 entries")
    comparison = raw_json(data, "records/sdk-inventory-comparison.json")
    inventory_id = {"bytes": len(actual_inventory), "sha256": sha256(actual_inventory)}
    require(
        comparison
        == {
            "actual_bytes": inventory_id["bytes"],
            "actual_sha256": inventory_id["sha256"],
            "expected_bytes": inventory_id["bytes"],
            "expected_sha256": inventory_id["sha256"],
            "identical": True,
            "inventory_entries": 11,
            "status": "installed-sdk-inventory-matches-authenticated-gate-e",
        },
        "SDK inventory comparison differs",
    )
    host_identity = raw_json(data, "records/host-identity.json")
    require(host_identity.get("status") == "host-identity-and-launchers-passed", "host identity status differs")
    require(host_identity.get("hostname") == q["host"]["hostname"], "host identity hostname differs")
    require(host_identity.get("machine_id", {}).get("sha256") == q["host"]["machine_id_sha256"], "host identity machine ID differs")
    require(host_identity.get("sdk", {}).get("directory_inventory") == {
        "bytes": inventory_id["bytes"], "entries": 11, "gate_e_identical": True, "sha256": inventory_id["sha256"]
    }, "host identity SDK inventory differs")
    for key, q_key in (("cs_python", "cs_python_sha256"), ("cslc", "cslc_sha256"), ("sdk_debug_shell", "sdk_debug_shell_sha256")):
        require(host_identity.get("sdk", {}).get(key, {}).get("sha256") == q["host"][q_key], f"host launcher differs: {key}")
    require(host_identity.get("sdk", {}).get("artifact", {}).get("sha256") == q["host"]["sdk_artifact_sha256"], "host SDK artifact differs")

    bind_text = raw_member(data, "records/explicit-apptainer-bindpath.txt")
    bind_ledger = raw_json(data, "records/explicit-apptainer-bindpath.json")
    bind_sources = [
        (
            "external-run001-archive",
            f"{QUALIFICATION_NAMESPACE}/wafer-qeq-m4-run-001-compile-failure-478a8079.tar",
        ),
        ("run001-claim", "/home/ubuntu/.waferqeq-m4-v2-run-001.claim"),
        ("run002-claim", "/home/ubuntu/.waferqeq-m4-v2-run-002.claim"),
        (
            "attempt004-closure",
            f"{QUALIFICATION_NAMESPACE}/m4_run002_g16_science_attempt004_compiled_tree_audit_failure_closure_v1.json",
        ),
        (
            "attempt004-verifier",
            f"{QUALIFICATION_NAMESPACE}/verify_m4_run002_g16_science_attempt004_failure_closure_v1.py",
        ),
        (
            "attempt004-archive",
            f"{QUALIFICATION_NAMESPACE}/m4-run002-g16-science-attempt004-evidence-v2.tar.gz",
        ),
        ("frozen-sdk-directory", "/home/ubuntu/software/cerebras/sdk/cs_sdk"),
    ]
    expected_bind_text = (",".join(f"{path}:{path}:ro" for _role, path in bind_sources) + "\n").encode("ascii")
    require(bind_text == expected_bind_text, "explicit APPTAINER_BINDPATH text differs")
    require(bind_ledger == {
        "entries": [{"destination": path, "mode": "ro", "role": role, "source": path} for role, path in bind_sources],
        "entry_count": 7,
        "host_home_root_bind_present": False,
        "status": "explicit-apptainer-bindpath-verified",
    }, "explicit bind ledger differs")

    wrapper = raw_json(data, "records/wrapper-bash-syntax.json")
    wrapper_binding = q["inputs"]["wrapper"]
    require(wrapper.get("status") == "exact-run003-wrapper-bash-syntax-passed" and wrapper.get("exit_status") == 0, "wrapper syntax status differs")
    require(wrapper.get("wrapper") == wrapper_binding, "wrapper syntax/Q binding differs")
    argv = wrapper.get("argv")
    require(type(argv) is list and len(argv) == 3 and argv[:2] == ["/usr/bin/bash", "-n"], "wrapper syntax argv differs")
    require(type(argv[2]) is str and argv[2].endswith("/repo/" + gate.WRAPPER_RELATIVE), "wrapper syntax target differs")
    require(raw_member(data, "logs/bash-syntax.stdout") == b"" and raw_member(data, "logs/bash-syntax.stderr") == b"", "wrapper syntax logs are noisy")

    package_validation = raw_json(data, "records/package-validation.json")
    raw_package_payload = raw_member(data, "records/package-manifest.json")
    require(parse_json(raw_package_payload, label="raw package manifest") == package_manifest, "raw/parsed package manifest differs")
    require(
        set(package_validation)
        == {"governance_commit", "manifest_bytes", "manifest_sha256", "members", "status"},
        "remote package-validation topology differs",
    )
    require(package_validation.get("status") == "package-validation-passed", "remote package validation did not pass")
    require(package_validation.get("governance_commit") == GOVERNANCE_COMMIT, "remote package validation G differs")
    require(package_validation.get("members") == len(package_manifest["members"]), "remote package member count differs")
    require(package_validation.get("manifest_bytes") == len(raw_package_payload) and package_validation.get("manifest_sha256") == sha256(raw_package_payload), "remote package manifest identity differs")

    source_verification = raw_json(data, "records/source-verification.json")
    require(
        set(source_verification)
        == {
            "attempt004_terminal",
            "attempt004_verifier_executed",
            "dataset_members",
            "focused_junit",
            "gate_e_offline_regression",
            "governance_commit",
            "host_oracle",
            "observations",
            "recorded_utc",
            "schema",
            "sdk_inventory",
            "status",
            "version",
        },
        "source-verification topology differs",
    )
    require(
        source_verification.get("schema") == "waferqeq.m4-run003-q-source-verification.v1"
        and source_verification.get("version") == 1
        and source_verification.get("status") == "all-source-bindings-and-offline-regressions-passed"
        and source_verification.get("governance_commit") == GOVERNANCE_COMMIT,
        "source-verification header differs",
    )
    require(source_verification.get("recorded_utc") == q["recorded_utc"], "source-verification/Q time differs")
    require(source_verification.get("dataset_members") == source["dataset_observed"], "source-verification/local dataset differs")
    require(source_verification.get("gate_e_offline_regression") == source["gate_e_regression"], "source-verification/local Gate-E differs")
    require(source_verification.get("gate_e_offline_regression") == q["qualification"]["gate_e_offline_regression"], "source-verification/Q Gate-E differs")
    require(source_verification.get("attempt004_terminal") == q["qualification"]["attempt004_terminal"], "source-verification/Q Attempt004 differs")
    require(source_verification.get("attempt004_verifier_executed") is False, "source verification claims historical verifier execution")
    require(source_verification.get("observations") == q["observations"], "source-verification/Q observations differ")
    require(source_verification.get("focused_junit") == junit_id, "source-verification/JUnit differs")
    require(source_verification.get("host_oracle") == oracle, "source-verification/oracle differs")
    require(source_verification.get("sdk_inventory") == {
        "actual_bytes": inventory_id["bytes"],
        "actual_sha256": inventory_id["sha256"],
        "authenticated_gate_e_bytes": inventory_id["bytes"],
        "authenticated_gate_e_sha256": inventory_id["sha256"],
        "byte_equal": True,
        "entry_count": 11,
    }, "source-verification SDK inventory differs")

    junit_log = raw_member(data, "logs/junit-verify.stdout").decode("utf-8", errors="strict").splitlines()
    require(junit_log and junit_log[-1] == 'RESULT_JSON={"errors":0,"failures":0,"skipped":0,"tests":667}', "JUnit verifier log differs")
    record_log = raw_member(data, "logs/record-builder.stdout").decode("utf-8", errors="strict").splitlines()
    require(len(record_log) == 1 and record_log[0].startswith("RESULT_JSON="), "record-builder stdout differs")
    record_result = parse_json((record_log[0][len("RESULT_JSON="):] + "\n").encode("ascii"), label="record-builder result")
    require(record_result.get("status") == "run003-preactivation-q-built-and-self-validated", "record-builder result status differs")
    require(record_result.get("q_bytes") == len(q_payload) and record_result.get("q_sha256") == sha256(q_payload), "record-builder Q identity differs")
    source_payload = raw_member(data, "records/source-verification.json")
    require(record_result.get("source_verification_bytes") == len(source_payload) and record_result.get("source_verification_sha256") == sha256(source_payload), "record-builder source-verification identity differs")
    return {
        "focused_tests": junit_result["tests"],
        "raw_records": len(data),
        "sdk_inventory_entries": len(lines),
    }


def build_synthetic_receipt(gate: Any, inactive: dict[str, Any]) -> dict[str, Any]:
    receipt = copy.deepcopy(inactive)
    receipt["freeze_date_utc"] = ACTIVATION_DATE
    receipt["execution_scope"]["authorized_host"] = copy.deepcopy(gate.EXPECTED_AUTHORIZED_HOST)
    receipt["bindings"]["run003_governance_commit"] = GOVERNANCE_COMMIT
    return receipt


def qualifier_process_patterns(qualifier: bytes) -> list[dict[str, str]]:
    def body(name: bytes) -> bytes:
        pattern = re.compile(
            rb"(?ms)^readonly -a " + re.escape(name) + rb"=\(\n(?P<body>.*?)^\)\n"
        )
        matches = pattern.findall(qualifier)
        require(len(matches) == 1, f"qualifier {name.decode('ascii')} array cardinality differs")
        return matches[0]

    class_text = body(b"PROCESS_CLASSES").decode("ascii", errors="strict")
    classes = class_text.split()
    require(
        len(classes) == 12
        and all(re.fullmatch(r"[a-z0-9-]+", value) is not None for value in classes),
        "qualifier process-class array differs",
    )
    patterns: list[str] = []
    for line in body(b"PROCESS_PATTERNS").decode("ascii", errors="strict").splitlines():
        match = re.fullmatch(r"\s*'([^']+)'\s*", line)
        require(match is not None, "qualifier process-pattern literal differs")
        patterns.append(match.group(1))
    require(len(patterns) == 12, "qualifier process-pattern array length differs")
    return [
        {"class": class_name, "pattern": pattern}
        for class_name, pattern in zip(classes, patterns, strict=True)
    ]


def validate_process_pattern_binding(
    qualifier: bytes,
    *,
    gate: Any,
) -> dict[str, object]:
    executed = qualifier_process_patterns(qualifier)
    governed = copy.deepcopy(list(gate.EXPECTED_PROCESS_PATTERNS))
    require(
        executed == governed,
        "sealed qualifier/gate process-pattern ledger differs",
    )
    return {
        "entries": len(executed),
        "sha256": sha256(canonical(executed)),
        "status": "executed-qualifier-patterns-exactly-match-sealed-gate",
    }


def validate_prelaunch(
    repo: Path,
    transport_dir: Path,
    *,
    require_outputs_absent: bool = True,
) -> dict[str, object]:
    repo = repo.resolve(strict=True)
    transport_dir = transport_dir.resolve(strict=True)
    source = prepare_source(repo)
    git = source["git"]
    require(git.text("rev-parse", "HEAD^{commit}") == GOVERNANCE_COMMIT, "prelaunch HEAD is not G")
    require(git.text("branch", "--show-current") == BRANCH, "prelaunch branch differs")
    require(
        git.text("status", "--porcelain=v1", "--untracked-files=all") == "",
        "prelaunch tracked repository is not clean",
    )
    require(dt.datetime.now(dt.timezone.utc).date().isoformat() == ACTIVATION_DATE, "prelaunch UTC date differs")

    launcher_path = transport_dir / "run003_q_launch_once_v2.final.py"
    driver_path = transport_dir / "run003_q_one_connection_driver_v2.materialized.sh"
    package_path = transport_dir / "wafer-qeq-run003-q-package-ee74a8e959cc-v2.tar"
    bundle_path = transport_dir / "wafer-qeq-run003-governance-ee74a8e959cc-v2.bundle"
    launcher = stable_file(launcher_path, label="final immutable launcher")
    driver = stable_file(driver_path, label="materialized driver")
    package = stable_file(package_path, label="sealed qualification package")
    bundle = stable_file(bundle_path, label="sealed governance bundle")
    check_identity(launcher, FINAL_LAUNCHER_IDENTITY, label="final immutable launcher")
    check_identity(driver, DRIVER_IDENTITY, label="materialized driver")
    check_identity(package, PACKAGE_IDENTITY, label="sealed qualification package")
    check_identity(bundle, BUNDLE_IDENTITY, label="sealed governance bundle")
    for path in (launcher_path, driver_path, package_path, bundle_path):
        require(not (path.lstat().st_mode & stat.S_IWUSR), f"sealed input is not read-only: {path.name}")
    require(b"@@" not in launcher and b"\r" not in launcher and launcher.endswith(b"\n"), "final launcher lexical contract differs")
    try:
        launcher_text = launcher.decode("utf-8", errors="strict")
        launcher_tree = ast.parse(launcher_text, filename=str(launcher_path))
        compile(launcher_text, str(launcher_path), "exec", dont_inherit=True)
    except (UnicodeDecodeError, SyntaxError) as exc:
        raise ValidationError("final launcher cannot be parsed/compiled") from exc
    popen_calls = [
        node
        for node in ast.walk(launcher_tree)
        if isinstance(node, ast.Call)
        and isinstance(node.func, ast.Attribute)
        and isinstance(node.func.value, ast.Name)
        and node.func.value.id == "subprocess"
        and node.func.attr == "Popen"
    ]
    require(len(popen_calls) == 1, "final launcher does not contain exactly one Popen")
    for forbidden in ("subprocess.run", "subprocess.call", "subprocess.check_call", "subprocess.check_output"):
        require(forbidden not in launcher_text, f"final launcher contains extra process API: {forbidden}")
    require("run003_q_launch_once_v1" not in launcher_text, "final launcher refers to consumed v1 launcher")
    require(
        f'DRIVER_SHA256 = "{DRIVER_IDENTITY[1]}"' in launcher_text
        and f'PACKAGE_SHA256 = "{PACKAGE_IDENTITY[1]}"' in launcher_text,
        "final launcher frozen input bindings differ",
    )
    for required, count in (
        ('DRIVER = HERE / "run003_q_one_connection_driver_v2.materialized.sh"', 1),
        ('PACKAGE = HERE / "wafer-qeq-run003-q-package-ee74a8e959cc-v2.tar"', 1),
        ('KNOWN_HOSTS = HERE / "run003_q_known_hosts_v2"', 1),
        ('PRIOR_CAPTURE = HERE / "run003_q_launch_capture_attempt-v1.preserved.json"', 1),
        ('INTENT = HERE / "run003_q_launch_intent_v2.json"', 1),
        ('CAPTURE = HERE / "run003_q_launch_capture_v2.json"', 1),
        ('RETRIEVED_Q = HERE / "m4_sparse_multicast_run003_preactivation_v1.retrieved-v2.json"', 1),
        ('RETRIEVED_RAW = HERE / "m4-run003-preactivation-raw-evidence-v1.retrieved-v2.tar.gz"', 1),
        ('"prior_attempt_capture": prior_capture_identity', 1),
        ('publish(INTENT, intent)', 1),
        ('for output in (INTENT, CAPTURE, RETRIEVED_Q, RETRIEVED_RAW):', 1),
    ):
        require(launcher_text.count(required) == count, f"launcher v2 invariant differs: {required}")
    audit_branch = launcher_text.index('if args.mode == "Audit":')
    intent_build = launcher_text.index("intent = canonical(", audit_branch)
    intent_publish = launcher_text.index("publish(INTENT, intent)", intent_build)
    intent_readonly = launcher_text.index("os.chmod(INTENT, stat.S_IREAD)", intent_publish)
    popen = launcher_text.index("process = subprocess.Popen(", intent_readonly)
    require(
        audit_branch < intent_build < intent_publish < intent_readonly < popen,
        "launcher Audit/intent/Popen order differs",
    )
    for forbidden in (
        "INTENT.unlink",
        "os.unlink(INTENT",
        "os.remove(INTENT",
        "os.replace(INTENT",
        "os.rename(INTENT",
    ):
        require(forbidden not in launcher_text, f"launcher can remove/replace launch intent: {forbidden}")

    validate_driver_embedding(driver, package)
    try:
        with tarfile.open(fileobj=io.BytesIO(package), mode="r:") as archive:
            manifest_stream = archive.extractfile("payload/package-manifest.json")
            require(manifest_stream is not None, "package manifest cannot be read for prelaunch")
            package_manifest_payload = manifest_stream.read()
    except (tarfile.TarError, KeyError, OSError) as exc:
        raise ValidationError("package manifest cannot be recovered for prelaunch") from exc
    package_files, package_manifest = inspect_package(
        package,
        raw_package_manifest=package_manifest_payload,
        source=source,
    )
    process_patterns = validate_process_pattern_binding(
        package_files["payload/scripts/run003_q_qualify_v2.sh"],
        gate=source["gate"],
    )
    require(package_files["payload/governance.bundle"] == bundle, "package/standalone bundle differs")
    bundle_summary = validate_bundle(bundle_path, package_files["payload/governance.bundle"], git)

    known_hosts = stable_file(transport_dir / "run003_q_known_hosts_v2", label="pinned known-hosts")
    pem = stable_file(Path(r"C:\Users\eyupa\Desktop\crbrs.pem"), label="SSH private key")
    ssh_executable = stable_file(
        Path(r"C:\Windows\System32\OpenSSH\ssh.exe"),
        label="OpenSSH executable",
        expected_nlink=2,
    )
    require(known_hosts == KNOWN_HOSTS_BYTES and sha256(known_hosts) == KNOWN_HOSTS_SHA256, "prelaunch known-hosts differs")
    require(len(pem) == 1674 and sha256(pem) == PEM_SHA256, "prelaunch PEM identity differs")
    require(len(ssh_executable) == 1255424 and sha256(ssh_executable) == SSH_SHA256, "prelaunch OpenSSH identity differs")
    prior_failure = validate_preserved_attempt_v1(transport_dir)
    if require_outputs_absent:
        for name in (
            "run003_q_launch_intent_v2.json",
            "run003_q_launch_capture_v2.json",
            "m4_sparse_multicast_run003_preactivation_v1.retrieved-v2.json",
            "m4-run003-preactivation-raw-evidence-v1.retrieved-v2.tar.gz",
        ):
            path = transport_dir / name
            require(not path.exists() and not path.is_symlink(), f"prelaunch output already exists: {name}")
    return {
        "bundle": bundle_summary,
        "driver": {"bytes": len(driver), "sha256": sha256(driver)},
        "gate_e": source["gate_e_regression"],
        "governance_commit": GOVERNANCE_COMMIT,
        "launcher": {"bytes": len(launcher), "sha256": sha256(launcher)},
        "network_used": False,
        "package": {
            "bytes": len(package),
            "manifest_bytes": len(package_manifest_payload),
            "manifest_sha256": sha256(package_manifest_payload),
            "members": len(package_manifest["members"]),
            "sha256": sha256(package),
        },
        "postflight_validator_ready": True,
        "process_patterns": process_patterns,
        "preserved_attempt_v1_failure": prior_failure,
        "status": "run003-q-independent-prelaunch-go",
    }


def validate_all(repo: Path, capture_path: Path, q_path: Path, raw_path: Path) -> dict[str, object]:
    repo = repo.resolve(strict=True)
    capture_path = capture_path.resolve(strict=True)
    q_path = q_path.resolve(strict=True)
    raw_path = raw_path.resolve(strict=True)
    transport_dir = capture_path.parent
    require(
        capture_path == transport_dir / "run003_q_launch_capture_v2.json",
        "v2 capture filename differs",
    )
    require(
        q_path == transport_dir / "m4_sparse_multicast_run003_preactivation_v1.retrieved-v2.json",
        "retrieved Q filename differs",
    )
    require(
        raw_path == transport_dir / "m4-run003-preactivation-raw-evidence-v1.retrieved-v2.tar.gz",
        "retrieved raw-evidence filename differs",
    )
    source = prepare_source(repo)
    q_payload = stable_file(q_path, label="retrieved Run003 Q")
    raw_payload = stable_file(raw_path, label="retrieved Run003 raw evidence")
    capture_payload = stable_file(capture_path, label="Run003 launch capture")
    q = parse_json(q_payload, label="retrieved Run003 Q")
    data, _modes, raw_manifest, raw_summary = read_raw_archive(raw_payload)
    capture, launch_inputs = validate_capture(
        capture_payload,
        capture_path=capture_path,
        q_payload=q_payload,
        raw_payload=raw_payload,
        raw_summary=raw_summary,
    )
    intent_path = transport_dir / "run003_q_launch_intent_v2.json"
    intent, intent_payload = validate_launch_intent(
        intent_path,
        capture=capture,
        identities=launch_inputs["identities"],
    )
    launcher_payload = stable_file(
        transport_dir / "run003_q_launch_once_v2.final.py",
        label="final immutable v2 launcher",
    )
    check_identity(launcher_payload, FINAL_LAUNCHER_IDENTITY, label="final immutable v2 launcher")
    require(
        not ((transport_dir / "run003_q_launch_once_v2.final.py").lstat().st_mode & stat.S_IWUSR),
        "final v2 launcher is not read-only",
    )
    prior_failure = validate_preserved_attempt_v1(transport_dir)
    package_files, package_manifest = inspect_package(
        launch_inputs["package"],
        raw_package_manifest=raw_member(data, "records/package-manifest.json"),
        source=source,
    )
    process_patterns = validate_process_pattern_binding(
        package_files["payload/scripts/run003_q_qualify_v2.sh"],
        gate=source["gate"],
    )
    bundle_path = transport_dir / "wafer-qeq-run003-governance-ee74a8e959cc-v2.bundle"
    bundle_summary = validate_bundle(
        bundle_path,
        package_files["payload/governance.bundle"],
        source["git"],
    )

    gate = source["gate"]
    receipt = build_synthetic_receipt(gate, source["inactive"])
    gate._validate_qualification(
        q,
        receipt=receipt,
        inactive=source["inactive"],
        expected_inputs=source["expected_inputs"],
    )
    cross = validate_raw_cross_bindings(
        data,
        raw_manifest=raw_manifest,
        q_payload=q_payload,
        q=q,
        source=source,
        package_manifest=package_manifest,
    )

    started = parse_z(capture["started_utc"], label="capture start")
    ended = parse_z(capture["ended_utc"], label="capture end")
    q_time = parse_z(q["recorded_utc"], label="Q recorded time")
    skew = dt.timedelta(minutes=5)
    require(started - skew <= q_time <= ended + skew, "Q time is outside capture window plus 5-minute skew")
    return {
        "capture": {"bytes": len(capture_payload), "sha256": sha256(capture_payload)},
        "gate_e": source["gate_e_regression"],
        "governance_commit": GOVERNANCE_COMMIT,
        "governance_tree": GOVERNANCE_TREE,
        "intent": {
            "bytes": len(intent_payload),
            "created_utc": intent["created_utc"],
            "sha256": sha256(intent_payload),
        },
        "package": {"bytes": len(launch_inputs["package"]), "sha256": sha256(launch_inputs["package"])},
        "q": {"bytes": len(q_payload), "sha256": sha256(q_payload), "recorded_utc": q["recorded_utc"]},
        "raw": {"bytes": len(raw_payload), "sha256": sha256(raw_payload), "members": raw_summary["members"]},
        "bundle": bundle_summary,
        "cross_bindings": cross,
        "preserved_attempt_v1_failure": prior_failure,
        "process_patterns": process_patterns,
        "status": "run003-q-independent-postflight-passed",
        "transport": {"connection_processes": 1, "retry_performed": False},
    }


def validate_prior_v1_failure(
    prior_transport_dir: Path,
    capture_path: Path,
) -> dict[str, object]:
    prior_transport_dir = prior_transport_dir.resolve(strict=True)
    capture_path = capture_path.resolve(strict=True)
    require(
        prior_transport_dir.name == "run003-q-ee74a8e9-offline-v1",
        "prior attempt-v1 transport directory name differs",
    )
    capture_payload = stable_file(capture_path, label="failed Run003 Q launch capture")
    require(
        (len(capture_payload), sha256(capture_payload))
        == (4852, "d18db293e1ac11f4eca78a1086950f73fa567665af3e21de0d1e749df18da56f"),
        "failed capture frozen identity differs",
    )
    capture = parse_json(capture_payload, label="failed Run003 Q launch capture")
    expected_keys = {
        "argv",
        "connection_processes_started",
        "ended_utc",
        "exit_code",
        "input_identities",
        "local_timeout_seconds",
        "remote_timeout_seconds",
        "retry_performed",
        "schema",
        "started_utc",
        "status",
        "stderr",
        "stdin",
        "stdout",
        "terminal_evidence",
        "timed_out",
        "transport_scope",
        "version",
    }
    require(set(capture) == expected_keys, "failed capture topology differs")
    require(capture.get("schema") == CAPTURE_SCHEMA and capture.get("version") == 1, "failed capture schema differs")
    require(capture.get("status") == "ssh-completed-failure", "capture failure status differs")
    require(capture.get("connection_processes_started") == 1, "failed capture connection count differs")
    require(capture.get("retry_performed") is False, "failed capture reports a retry")
    require(capture.get("timed_out") is False and capture.get("exit_code") == 2, "failed capture timeout/exit differs")
    require(capture.get("local_timeout_seconds") == 3660 and capture.get("remote_timeout_seconds") == 3600, "failed capture timeout contract differs")
    require(
        capture.get("argv")
        == expected_ssh_argv(
            prior_transport_dir,
            known_hosts_name="run003_q_known_hosts_v1",
        ),
        "failed capture SSH argv differs",
    )
    require(
        capture.get("transport_scope")
        == {
            "compiler_authorized": False,
            "physical_wse3_authorized": False,
            "run003_claim_authorized": False,
            "run003_results_root_authorized": False,
        },
        "failed capture transport scope differs",
    )
    started = parse_z(capture.get("started_utc"), label="failed capture start")
    ended = parse_z(capture.get("ended_utc"), label="failed capture end")
    require(
        started.isoformat() == "2026-09-03T16:38:26+00:00"
        and ended.isoformat() == "2026-09-03T16:38:41+00:00"
        and (ended - started).total_seconds() == 15,
        "failed capture time window differs",
    )
    stdout = decode_capture_stream(capture.get("stdout"), label="failure stdout")
    stderr = decode_capture_stream(capture.get("stderr"), label="failure stderr")
    require(stdout == b"" and sha256(stdout) == hashlib.sha256(b"").hexdigest(), "failure stdout is not empty")
    require(
        len(stderr) == 961
        and sha256(stderr) == "1c841e3435500dad783e8686f1cd25d63dde3bfec0875e7f0fb1752c946539e2",
        "failure stderr frozen identity differs",
    )
    try:
        stderr_text = stderr.decode("utf-8", errors="strict")
    except UnicodeDecodeError as exc:
        raise ValidationError("failure stderr is not UTF-8") from exc
    namespace = "/home/ubuntu/waferqeq-run003-preactivation-ee74a8e959cc-v1"
    require(stderr_text.startswith("Traceback (most recent call last):\n"), "failure traceback header differs")
    require(stderr_text.count(f'{namespace}/payload/scripts/run003_q_artifact_tools_v1.py') == 4, "failure traceback source path differs")
    for line_number in (462, 443, 149, 55):
        require(f"line {line_number}" in stderr_text, f"failure traceback lacks line {line_number}")
    require(
        stderr_text.endswith(
            "ArtifactError: explicit APPTAINER_BINDPATH differs from exact seven-entry allowlist\n"
            "RUN003_Q_QUALIFICATION_ERROR: explicit APPTAINER_BINDPATH ledger validation failed\n"
        ),
        "failure terminal diagnostic differs",
    )
    require(
        capture.get("terminal_evidence")
        == {
            "errors": [
                "q frame count differs: 0",
                "raw frame count differs: 0",
                "remote stderr is nonempty",
            ],
            "q": None,
            "raw": None,
            "raw_manifest": None,
        },
        "failure terminal evidence differs",
    )

    driver = stable_file(
        prior_transport_dir / "run003_q_one_connection_driver_v1.materialized.sh",
        label="failure-bound driver",
    )
    package = stable_file(
        prior_transport_dir / "wafer-qeq-run003-q-package-ee74a8e959cc-v1.tar",
        label="failure-bound package",
    )
    launcher = stable_file(
        prior_transport_dir / "run003_q_launch_once_v1.final.py",
        label="failure-bound final launcher",
    )
    bundle = stable_file(
        prior_transport_dir / "wafer-qeq-run003-governance-ee74a8e959cc-v1.bundle",
        label="failure-bound governance bundle",
    )
    known_hosts = stable_file(
        prior_transport_dir / "run003_q_known_hosts_v1",
        label="failure-bound known-hosts",
    )
    pem_path = Path(r"C:\Users\eyupa\Desktop\crbrs.pem")
    ssh_path = Path(r"C:\Windows\System32\OpenSSH\ssh.exe")
    pem = stable_file(pem_path, label="failure-bound SSH private key")
    ssh_executable = stable_file(
        ssh_path,
        label="failure-bound OpenSSH executable",
        expected_nlink=2,
    )
    check_identity(driver, PRIOR_V1_DRIVER_IDENTITY, label="failure-bound driver")
    check_identity(package, PRIOR_V1_PACKAGE_IDENTITY, label="failure-bound package")
    check_identity(launcher, PRIOR_V1_FINAL_LAUNCHER_IDENTITY, label="failure-bound final launcher")
    check_identity(bundle, PRIOR_V1_BUNDLE_IDENTITY, label="failure-bound governance bundle")
    require(
        known_hosts == KNOWN_HOSTS_BYTES and sha256(known_hosts) == KNOWN_HOSTS_SHA256,
        "failure-bound known-hosts differs",
    )
    require(len(pem) == 1674 and sha256(pem) == PEM_SHA256, "failure-bound PEM differs")
    require(
        len(ssh_executable) == 1255424 and sha256(ssh_executable) == SSH_SHA256,
        "failure-bound OpenSSH differs",
    )
    identities = capture.get("input_identities")
    require(type(identities) is dict and set(identities) == {"driver", "known_hosts", "package", "pem", "ssh_executable"}, "failure input identities differ")
    validate_identity_record(
        identities["driver"],
        label="failure driver",
        expected_path=prior_transport_dir / "run003_q_one_connection_driver_v1.materialized.sh",
        payload=driver,
        expected_bytes=PRIOR_V1_DRIVER_IDENTITY[0],
        expected_sha=PRIOR_V1_DRIVER_IDENTITY[1],
        expected_nlink=1,
    )
    validate_identity_record(
        identities["package"],
        label="failure package",
        expected_path=prior_transport_dir / "wafer-qeq-run003-q-package-ee74a8e959cc-v1.tar",
        payload=package,
        expected_bytes=PRIOR_V1_PACKAGE_IDENTITY[0],
        expected_sha=PRIOR_V1_PACKAGE_IDENTITY[1],
        expected_nlink=1,
    )
    validate_identity_record(
        identities["known_hosts"],
        label="failure known-hosts",
        expected_path=prior_transport_dir / "run003_q_known_hosts_v1",
        payload=known_hosts,
        expected_bytes=94,
        expected_sha=KNOWN_HOSTS_SHA256,
        expected_nlink=1,
    )
    validate_identity_record(
        identities["pem"],
        label="failure PEM",
        expected_path=pem_path,
        payload=pem,
        expected_bytes=1674,
        expected_sha=PEM_SHA256,
        expected_nlink=1,
    )
    validate_identity_record(
        identities["ssh_executable"],
        label="failure OpenSSH",
        expected_path=ssh_path,
        payload=ssh_executable,
        expected_bytes=1255424,
        expected_sha=SSH_SHA256,
        expected_nlink=2,
    )
    stdin = capture.get("stdin")
    require(
        stdin
        == {
            "bytes": PRIOR_V1_DRIVER_IDENTITY[0],
            "remote_full_consumption_proven": False,
            "sha256": PRIOR_V1_DRIVER_IDENTITY[1],
            "submitted_via_single_communicate": True,
        },
        "failure stdin/driver binding differs",
    )

    q_path = prior_transport_dir / "m4_sparse_multicast_run003_preactivation_v1.retrieved.json"
    raw_path = prior_transport_dir / "m4-run003-preactivation-raw-evidence-v1.retrieved.tar.gz"
    require(not q_path.exists() and not q_path.is_symlink(), "unexpected retrieved Q exists after failure")
    require(not raw_path.exists() and not raw_path.is_symlink(), "unexpected retrieved raw evidence exists after failure")

    try:
        with tarfile.open(fileobj=io.BytesIO(package), mode="r:") as archive:
            qualifier_stream = archive.extractfile("payload/scripts/run003_q_qualify_v1.sh")
            helper_stream = archive.extractfile("payload/scripts/run003_q_artifact_tools_v1.py")
            require(qualifier_stream is not None and helper_stream is not None, "failure scripts are absent from package")
            qualifier = qualifier_stream.read().decode("utf-8", errors="strict")
            helper = helper_stream.read().decode("utf-8", errors="strict")
    except (tarfile.TarError, KeyError, OSError, UnicodeDecodeError) as exc:
        raise ValidationError("failure scripts cannot be inspected") from exc
    require(
        qualifier.index("bind-ledger") < qualifier.index("run_cs_python()") < qualifier.index("absence_record\n")
        < qualifier.index("run_logged bash-syntax") < qualifier.index("run_cs_logged container-probe")
        < qualifier.index("run_cs_logged focused-tests") < qualifier.index("run_cs_logged host-oracle")
        < qualifier.index("run_logged record-builder"),
        "qualification failure boundary ordering differs",
    )
    require(
        'readonly RUN001_ARCHIVE="${NAMESPACE}/${RUN001_ARCHIVE_NAME}"' in qualifier
        and 'readonly ATTEMPT004_CLOSURE="${NAMESPACE}/${ATTEMPT004_CLOSURE_NAME}"' in qualifier
        and '("external-run001-archive", "/home/ubuntu/wafer-qeq-m4-run-001-compile-failure-478a8079.tar")' in helper,
        "bindpath mismatch source predicates differ",
    )
    namespace_roles = [
        "external-run001-archive",
        "attempt004-closure",
        "attempt004-verifier",
        "attempt004-archive",
    ]
    return {
        "capture": {"bytes": len(capture_payload), "sha256": sha256(capture_payload)},
        "exit_code": 2,
        "failure_boundary": "host-python-bindpath-ledger-before-wrapper-container-or-science",
        "mismatched_bind_entries": namespace_roles,
        "network_connection_processes_consumed": 1,
        "q_retrieved": False,
        "raw_evidence_retrieved": False,
        "remote_full_driver_consumption_proven": False,
        "remote_partial_namespace": namespace,
        "retry_performed": False,
        "sealed_inputs": {
            "bundle": {"bytes": len(bundle), "sha256": sha256(bundle)},
            "driver": {"bytes": len(driver), "sha256": sha256(driver)},
            "launcher": {"bytes": len(launcher), "sha256": sha256(launcher)},
            "package": {"bytes": len(package), "sha256": sha256(package)},
        },
        "stderr": {"bytes": len(stderr), "sha256": sha256(stderr)},
        "status": "run003-q-transport-consumed-pre-wrapper-qualification-failure-preserved",
        "stdout": {"bytes": 0, "sha256": sha256(stdout)},
    }


def validate_preserved_attempt_v1(transport_dir: Path) -> dict[str, object]:
    transport_dir = transport_dir.resolve(strict=True)
    require(
        transport_dir.name == "run003-q-ee74a8e9-offline-v2",
        "v2 transport directory name differs",
    )
    prior_transport_dir = (transport_dir.parent / "run003-q-ee74a8e9-offline-v1").resolve(
        strict=True
    )
    preserved_capture_path = transport_dir / "run003_q_launch_capture_attempt-v1.preserved.json"
    closure_path = transport_dir / "run003_q_attempt-v1_failure_closure_v2.json"
    original_capture_path = prior_transport_dir / "run003_q_launch_capture_v1.json"
    preserved_capture = stable_file(
        preserved_capture_path,
        label="preserved attempt-v1 capture",
    )
    original_capture = stable_file(
        original_capture_path,
        label="original attempt-v1 capture",
    )
    closure_payload = stable_file(closure_path, label="attempt-v1 failure closure")
    check_identity(
        preserved_capture,
        PRESERVED_V1_CAPTURE_IDENTITY,
        label="preserved attempt-v1 capture",
    )
    check_identity(
        original_capture,
        PRESERVED_V1_CAPTURE_IDENTITY,
        label="original attempt-v1 capture",
    )
    check_identity(
        closure_payload,
        PRESERVED_V1_CLOSURE_IDENTITY,
        label="attempt-v1 failure closure",
    )
    require(preserved_capture == original_capture, "preserved/original attempt-v1 capture differs")
    for path in (preserved_capture_path, closure_path):
        require(
            not (path.lstat().st_mode & stat.S_IWUSR),
            f"attempt-v1 preservation artifact is not read-only: {path.name}",
        )

    capture = parse_json(preserved_capture, label="preserved attempt-v1 capture")
    stderr = decode_capture_stream(capture.get("stderr"), label="preserved failure stderr")
    stdout = decode_capture_stream(capture.get("stdout"), label="preserved failure stdout")
    stdin = capture.get("stdin")
    require(type(stdin) is dict, "preserved failure stdin topology differs")
    terminal_error = (
        b"ArtifactError: explicit APPTAINER_BINDPATH differs from exact seven-entry allowlist\n"
        b"RUN003_Q_QUALIFICATION_ERROR: explicit APPTAINER_BINDPATH ledger validation failed\n"
    )
    require(
        len(stderr) == 961
        and sha256(stderr)
        == "1c841e3435500dad783e8686f1cd25d63dde3bfec0875e7f0fb1752c946539e2"
        and stderr.endswith(terminal_error)
        and stdout == b"",
        "preserved failure stream evidence differs",
    )
    facts = {
        "connection_processes_started": 1,
        "ended_utc": capture.get("ended_utc"),
        "exit_code": 2,
        "retry_performed": False,
        "started_utc": capture.get("started_utc"),
        "status": "ssh-completed-failure",
        "stderr": {
            "bytes": len(stderr),
            "sha256": sha256(stderr),
            "terminal_lines": terminal_error.decode("ascii").splitlines(),
        },
        "stdin": {
            "bytes": stdin.get("bytes"),
            "sha256": stdin.get("sha256"),
            "submitted_via_single_communicate": True,
        },
        "stdout": {"bytes": 0, "sha256": sha256(b"")},
        "timed_out": False,
    }

    qualifier = stable_file(
        prior_transport_dir / "run003_q_qualify_v1.sh",
        label="frozen attempt-v1 qualifier source",
    )
    artifact_tools = stable_file(
        prior_transport_dir / "run003_q_artifact_tools_v1.py",
        label="frozen attempt-v1 artifact-tools source",
    )
    require(
        (len(qualifier), sha256(qualifier))
        == (
            25751,
            "0fc9fa71bb181ed5a14c676a742ea5ddce6d076197fd13783d6d2f940447d0ab",
        ),
        "frozen attempt-v1 qualifier identity differs",
    )
    require(
        (len(artifact_tools), sha256(artifact_tools))
        == (
            17464,
            "103141532173fc8b3711bd975d30c59238f44bae6e16a34cca5671bbb0d59aeb",
        ),
        "frozen attempt-v1 artifact-tools identity differs",
    )
    ledger = b'/usr/bin/python3 -I -B "${PACKAGE_TOOLS}" bind-ledger'
    first_container = b"run_cs_logged container-probe 0"
    ledger_offset = qualifier.find(ledger)
    first_container_offset = qualifier.find(first_container)
    require(
        ledger_offset == 13938
        and first_container_offset == 19100
        and qualifier.count(ledger) == 1
        and qualifier.count(first_container) == 1
        and ledger_offset < first_container_offset
        and b"def bindpath_ledger(bindpath: str)" in artifact_tools,
        "attempt-v1 frozen source-order evidence differs",
    )
    expected_closure = canonical(
        {
            "capture": {
                "bytes": len(preserved_capture),
                "path": preserved_capture_path.name,
                "sha256": sha256(preserved_capture),
            },
            "captured_facts": facts,
            "frozen_source_order": {
                "artifact_tools": {
                    "bytes": len(artifact_tools),
                    "sha256": sha256(artifact_tools),
                },
                "bind_ledger_invocation_byte_offset": ledger_offset,
                "bind_ledger_precedes_first_container_invocation": True,
                "first_container_invocation_byte_offset": first_container_offset,
                "interpretation": (
                    "Lexical order in the frozen source only; it does not assert "
                    "unobserved host execution or any scientific outcome."
                ),
                "qualifier": {
                    "bytes": len(qualifier),
                    "sha256": sha256(qualifier),
                },
            },
            "schema": "waferqeq.m4-run003-q-attempt-v1-failure-closure.v2",
            "scope": (
                "Preserves exact captured transport fields and frozen-source lexical order only; "
                "makes no claim about unobserved host state, compiler/simulator execution, timing, "
                "or scientific outcomes."
            ),
            "status": "attempt-v1-capture-and-order-evidence-preserved",
            "version": 2,
        }
    )
    require(closure_payload == expected_closure, "attempt-v1 failure closure content differs")
    failure = validate_prior_v1_failure(prior_transport_dir, preserved_capture_path)
    return {
        "capture": {
            "bytes": len(preserved_capture),
            "sha256": sha256(preserved_capture),
        },
        "closure": {
            "bytes": len(closure_payload),
            "sha256": sha256(closure_payload),
        },
        "failure": failure,
        "status": "attempt-v1-failure-and-closure-preserved",
    }


def self_test() -> dict[str, object]:
    nested = b'{"left":{"same":1},"right":{"same":2}}\n'
    require(parse_json(nested, label="nested-key self-test") == {"left": {"same": 1}, "right": {"same": 2}}, "nested key self-test failed")
    duplicate_failed = False
    try:
        parse_json(b'{"same":1,"same":2}\n', label="duplicate-key self-test")
    except ValidationError:
        duplicate_failed = True
    require(duplicate_failed, "duplicate key self-test failed open")
    nonfinite_failed = False
    try:
        parse_json(b'{"x":NaN}\n', label="nonfinite self-test")
    except ValidationError:
        nonfinite_failed = True
    require(nonfinite_failed, "non-finite JSON self-test failed open")

    identities = {
        name: {
            "bytes": index + 1,
            "nlink": 1,
            "path": f"C:\\frozen\\{name}",
            "sha256": f"{index + 1:064x}",
        }
        for index, name in enumerate(
            (
                "driver",
                "known_hosts",
                "package",
                "pem",
                "prior_attempt_capture",
                "ssh_executable",
            )
        )
    }
    capture = {"started_utc": "2026-09-03T12:00:00Z"}
    intent: dict[str, Any] = {
        "connection_process_budget": 1,
        "connection_processes_started_at_claim": 0,
        "created_utc": capture["started_utc"],
        "endpoint": "ubuntu@13.60.31.131",
        "frozen_input_identities": identities,
        "remote_command": REMOTE_COMMAND,
        "retry_authorized": False,
        "schema": INTENT_SCHEMA,
        "status": "one-connection-launch-intent-claimed",
        "version": 2,
    }
    validate_launch_intent_payload(canonical(intent), capture=capture, identities=identities)

    def rejected(action: Any, label: str) -> None:
        try:
            action()
        except ValidationError:
            return
        fail(f"negative self-test failed open: {label}")

    intent_mutations = (
        ("retry", lambda value: value.__setitem__("retry_authorized", True)),
        ("budget", lambda value: value.__setitem__("connection_process_budget", 2)),
        (
            "started-at-claim",
            lambda value: value.__setitem__("connection_processes_started_at_claim", 1),
        ),
        ("time", lambda value: value.__setitem__("created_utc", "2026-09-03T12:00:01Z")),
        ("endpoint", lambda value: value.__setitem__("endpoint", "ubuntu@127.0.0.1")),
        ("command", lambda value: value.__setitem__("remote_command", "ssh")),
        ("schema", lambda value: value.__setitem__("schema", CAPTURE_SCHEMA)),
        ("version-bool", lambda value: value.__setitem__("version", True)),
        ("status", lambda value: value.__setitem__("status", "already-started")),
        (
            "identity",
            lambda value: value["frozen_input_identities"].pop("prior_attempt_capture"),
        ),
        ("extra", lambda value: value.__setitem__("unexpected", False)),
    )
    for label, mutate in intent_mutations:
        mutated = copy.deepcopy(intent)
        mutate(mutated)
        rejected(
            lambda value=mutated: validate_launch_intent_payload(
                canonical(value),
                capture=capture,
                identities=identities,
            ),
            f"intent-{label}",
        )

    rejected(
        lambda: audit_sealed_imports(b"import socket\n", origin="network-import-self-test"),
        "network-shaped sealed import",
    )
    rejected(
        lambda: load_module_from_blob(
            "_run003_postflight_process_side_effect_self_test",
            b"import subprocess\nsubprocess.run(['forbidden'])\n",
            "process-side-effect-self-test",
        ),
        "sealed import process side effect",
    )
    rejected(
        lambda: load_module_from_blob(
            "_run003_postflight_network_side_effect_self_test",
            b"__import__('socket').socket()\n",
            "network-side-effect-self-test",
        ),
        "sealed import network side effect",
    )
    return {
        "negative_cases": len(intent_mutations) + 5,
        "network_used": False,
        "status": "self-test-passed",
        "tests": len(intent_mutations) + 7,
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--repo-root", type=Path)
    parser.add_argument("--capture", type=Path)
    parser.add_argument("--q", type=Path)
    parser.add_argument("--raw", type=Path)
    parser.add_argument("--source-only", action="store_true")
    parser.add_argument("--prelaunch", action="store_true")
    parser.add_argument("--failure-capture", action="store_true")
    parser.add_argument("--transport-dir", type=Path)
    parser.add_argument("--self-test", action="store_true")
    args = parser.parse_args()
    if args.self_test:
        require(
            not any((args.repo_root, args.capture, args.q, args.raw, args.source_only, args.prelaunch, args.failure_capture, args.transport_dir)),
            "--self-test is exclusive",
        )
        result = self_test()
    elif args.prelaunch:
        require(
            args.repo_root is not None
            and args.transport_dir is not None
            and args.capture is None
            and args.q is None
            and args.raw is None
            and not args.source_only
            and not args.failure_capture,
            "--prelaunch needs only --repo-root and --transport-dir",
        )
        result = validate_prelaunch(args.repo_root, args.transport_dir)
    elif args.failure_capture:
        require(
            args.repo_root is None
            and args.transport_dir is not None
            and args.capture is not None
            and args.q is None
            and args.raw is None
            and not args.source_only
            and not args.prelaunch,
            "--failure-capture needs only --transport-dir and --capture",
        )
        result = validate_prior_v1_failure(args.transport_dir, args.capture)
    elif args.source_only:
        require(
            args.repo_root is not None
            and args.capture is None
            and args.q is None
            and args.raw is None
            and args.transport_dir is None
            and not args.prelaunch
            and not args.failure_capture,
            "--source-only needs only --repo-root",
        )
        source = prepare_source(args.repo_root)
        result = {
            "dataset_members": source["dataset_observed"],
            "gate_e": source["gate_e_regression"],
            "governance_commit": GOVERNANCE_COMMIT,
            "governance_tree": GOVERNANCE_TREE,
            "status": "run003-q-source-only-postflight-prerequisites-passed",
        }
    else:
        require(
            all((args.repo_root, args.capture, args.q, args.raw))
            and args.transport_dir is None
            and not args.prelaunch
            and not args.failure_capture
            and not args.source_only,
            "full validation requires only --repo-root, --capture, --q, and --raw",
        )
        result = validate_all(args.repo_root, args.capture, args.q, args.raw)
    sys.stdout.buffer.write(canonical(result))


if __name__ == "__main__":
    try:
        main()
    except ValidationError as exc:
        raise SystemExit(f"RUN003_Q_POSTFLIGHT_ERROR: {exc}") from exc
