#!/usr/bin/env python3
"""Independent, read-only, offline validator for M4 Run003 Q v2r2 evidence.

This program never opens a network connection and never writes a file.  It reads
the exact G object through a hardened Git subprocess, loads the sealed gate and
auditor from that object in memory, replays the Gate-E symbol regression, and
cross-binds the v2r2 launch intent and capture, retrieved Q, raw evidence, package,
preserved attempt-v1 failure, and local frozen inputs.
"""

from __future__ import annotations

import argparse
import ast
import base64
import binascii
import builtins
import copy
import dataclasses
import datetime as dt
import gzip
import hashlib
import importlib
import importlib.util
import io
import json
import os
from pathlib import Path, PurePosixPath
import re
import shlex
import socket
import stat
import struct
import subprocess
import sys
import tarfile
import types
from typing import Any
import xml.etree.ElementTree as ET
import zlib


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
GIT_BASH = Path(r"C:\Program Files\Git\usr\bin\bash.exe")
GIT_BASH_IDENTITY = (
    2_553_064,
    "fc362aae1f217d34d02237d99527839dd6cf85b37c7a0277109400bfa0faa594",
)
PINNED_SUBPROCESS_RUN = subprocess.run
# Preload every otherwise-lazy standard-library dependency used by sealed modules
# before the runtime guard forbids file-backed imports.
PRELOADED_STDLIB = (dataclasses, gzip, struct)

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
QUALIFICATION_NAMESPACE = "/home/ubuntu/waferqeq-run003-preactivation-ee74a8e959cc-v3"
CONTROL_PATH = "/home/ubuntu/waferqeq-run003-unbound-control-c0242b3cd40e.txt"
CONTROL_PAYLOAD = b"waferqeq-run003-contained-home-control-c0242b3cd40e-v3\n"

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
    36200,
    "30b7d0d8c1234a4c9007c2d7f59269429b8889126ec4f26adbe67bc9538112cd",
)
DRIVER_IDENTITY = (
    50514630,
    "da9dd05d49a5270ccd490c1f7bac83d7e21a3e0373d61bf27b795b016ed8cb7e",
)
PACKAGE_IDENTITY = (
    37386240,
    "1a067b0a43baf9b0cf77ab3704f387786101fc94632d75d87df91b075329beaf",
)
BUNDLE_IDENTITY = (
    3742652,
    "2cec3644d829b0c56f9b9de621e6ed61babda035651bbc52d017a282d8420bc4",
)
PACKAGE_MANIFEST_IDENTITY = (
    2317,
    "324be2a578b4cd1611eaf036757ab62ab7873bd4fb9b86839943d98eb14d9e98",
)
QUALIFIER_IDENTITY = (
    25753,
    "b9387c0399128eeffeeb384d04a50a93c4a8500bec4194dde1f71cc9c8d5ecdb",
)
FROZEN_V2_QUALIFIER_IDENTITY = (
    25751,
    "1f9cce3f42afe8a91c3f27cde6549f7803fe5370975284fd5d0ba3062e2f8425",
)
FROZEN_V2R1_QUALIFIER_IDENTITY = (
    25739,
    "da1cd1737bc8da192b3780ba7aeb2046944e33dc42d0a44cd9589c68ddd2e475",
)
CORE_AUDIT_IDENTITY = (
    17874,
    "d30c0a72d216f10f4e290ac71ab05f846df719415595219f12d5defed900a501",
)
BINDPATH_REGRESSION_IDENTITY = (
    23382,
    "5c841b8ced82e78d1fba5eb4ac784d2883a5e1ed37ebdac2e58e795eb8e963fb",
)
SHELL_LEDGER_REGRESSION_IDENTITY = (
    23577,
    "99643100daf33ccf0b1b591f588ec912e9651f69a1bd26ad9e99b6347ddc2818",
)
CONTAINER_ENV_REGRESSION_IDENTITY = (
    8101,
    "9e1cfc61ba89ce6a4e6c4c69710cdc6b9bc874419a9e55584261f650f3ce0458",
)
ARTIFACT_TOOLS_IDENTITY = (
    17626,
    "ef31d19c65bf388d79c6d796e3c01e383735b029b9161ef0b37d5311d9975428",
)
CONTAINER_PROBE_IDENTITY = (
    12769,
    "da823b0e4677c395cda89e94fbef4693e733d6bfeef2b513576361b00a28503a",
)
FROZEN_V2R1_CONTAINER_PROBE_IDENTITY = (
    12824,
    "d785eb78721c3c08e9ffcb9cd992bb9d9775c7272dee0d0e507260cd67d8cbf5",
)
FROZEN_V2R1_ARTIFACT_TOOLS_IDENTITY = (
    17626,
    "65762e6da313ce91119e692f6c8feb8a78c63e3097681a2d8a3145646b8ff944",
)
RECORD_BUILDER_IDENTITY = (
    27819,
    "6acb91c213c0f1d2f2ba9aa877da3293cfe7d23c23dab99ae2dbc53132a68db0",
)
EXECUTABLE_LEDGER_IDENTITY = (
    3034,
    "8933a11f349766209247f0abe4651b23403cdabe7c1acb279aed3e35351f4c25",
)
BINDPATH_IDENTITY = (
    1230,
    "bf1f57f483e02ba4f12e945ea27bc2cfc532f5cb1fdfce67ae50a2b5ae253c32",
)
TRANSPORT_DIRECTORY_NAME = "run003-q-ee74a8e9-offline-v2r2"
FROZEN_V2_DIRECTORY_NAME = "run003-q-ee74a8e9-offline-v2"
FROZEN_V2R1_DIRECTORY_NAME = "run003-q-ee74a8e9-offline-v2r1"
EXPECTED_WORKSPACE_ROOT = Path(r"C:\Users\eyupa\Documents\Cerebras 2")
EXPECTED_REPO_ROOT = EXPECTED_WORKSPACE_ROOT / "wafer-qeq-m4"
EXPECTED_TRANSPORT_DIR = EXPECTED_WORKSPACE_ROOT / TRANSPORT_DIRECTORY_NAME
EXPECTED_PRIOR_V1_DIR = EXPECTED_WORKSPACE_ROOT / "run003-q-ee74a8e9-offline-v1"
EXPECTED_PRIOR_V2R1_DIR = EXPECTED_WORKSPACE_ROOT / "run003-q-ee74a8e9-offline-v2r1"
EXPECTED_V2R1_DIAGNOSTIC_PATH = (
    EXPECTED_WORKSPACE_ROOT / "run003_q_v2r1_failure_diagnostic_capture_v1.json"
)
PRESERVED_V1_CAPTURE_IDENTITY = (
    4852,
    "d18db293e1ac11f4eca78a1086950f73fa567665af3e21de0d1e749df18da56f",
)
PRESERVED_V1_CLOSURE_IDENTITY = (
    1747,
    "4c833d20516a5be541df00181bc5f6452f227f060d6aea6b0b790c12950b7a1e",
)
PRESERVED_V2R1_CAPTURE_IDENTITY = (
    3932,
    "26d3fec4dc3ef9a2776de4a1146c8e2c0969bc2d18ff9aae8d24984043c5f0f8",
)
PRESERVED_V2R1_INTENT_IDENTITY = (
    1790,
    "d837cbdc1e2aa64901bcdaee8b06ab533a6263462450c5b277886923372faf56",
)
PRESERVED_V2R1_DIAGNOSTIC_IDENTITY = (
    3072,
    "7b0ee1954537ea6901ba73b51e190e9aea959442336526065c2ceb7288909136",
)
PRIOR_V2R1_FINAL_LAUNCHER_IDENTITY = (
    29670,
    "91ca25bf05637f73cba68197a1f94a144ced3661d41515962a302ee05b959435",
)
PRIOR_V2R1_DRIVER_IDENTITY = (
    50510144,
    "97f28e510282cf20371f7be7f18a4fb771c175fc315e33b8af287ae94bd518cf",
)
PRIOR_V2R1_PACKAGE_IDENTITY = (
    37386240,
    "09da8c05a64d82df0e8b2b1d918254454ad53997f662aa3c46bdede884a6cd50",
)
FROZEN_TRANSPORT_INPUTS = {
    "build_run003_q_package_v2r2.py": (
        19289,
        "5c246e542464621b0836c8b2c96b38d488b089585a2321a53a01eb72d2c780a8",
    ),
    "materialize_run003_q_driver_v2r2.py": (
        5698,
        "13a2523bdc5bcaf0178a5a969dcd094a825e34687b0aa7e65a7681e4a067ab58",
    ),
    "materialize_run003_q_launcher_v2r2.py": (
        4204,
        "4f3df0f60863e6ff8bd12f3fbfdf3cde4902d7ab083c48d65fc77fd8a8839e81",
    ),
    "offline_run003_q_bindpath_regression_v2r2.py": BINDPATH_REGRESSION_IDENTITY,
    "offline_run003_q_container_env_delta_regression_v2r2.py": (
        8101,
        "9e1cfc61ba89ce6a4e6c4c69710cdc6b9bc874419a9e55584261f650f3ce0458",
    ),
    "offline_run003_q_core_audit_v2r2.py": CORE_AUDIT_IDENTITY,
    "offline_run003_q_shell_ledger_regression_v2r2.py": SHELL_LEDGER_REGRESSION_IDENTITY,
    "run003_q_artifact_tools_v2r2.py": ARTIFACT_TOOLS_IDENTITY,
    "run003_q_attempt-v1_failure_closure_v2r2.json": PRESERVED_V1_CLOSURE_IDENTITY,
    "run003_q_container_probe_v2r2.py": CONTAINER_PROBE_IDENTITY,
    "run003_q_known_hosts_v2r2": (94, KNOWN_HOSTS_SHA256),
    "run003_q_launch_capture_attempt-v1.preserved-v2r2.json": PRESERVED_V1_CAPTURE_IDENTITY,
    "run003_q_launch_capture_attempt-v2r1.preserved-v2r2.json": PRESERVED_V2R1_CAPTURE_IDENTITY,
    "run003_q_launch_intent_attempt-v2r1.preserved-v2r2.json": PRESERVED_V2R1_INTENT_IDENTITY,
    "run003_q_launch_once_v2r2.final.py": FINAL_LAUNCHER_IDENTITY,
    "run003_q_launch_once_v2r2.template.py": (
        36124,
        "64608215bfb2ed9f7e2b2bce770572a3a461adb0e6a3e9803fadccb25c537ddf",
    ),
    "run003_q_one_connection_driver_v2r2.materialized.sh": DRIVER_IDENTITY,
    "run003_q_one_connection_driver_v2r2.template.sh": (
        10393,
        "c6819ed7d9e0267df73d25e97bc5dcf08ffba9eab79c3fff6c111c1935b6e16d",
    ),
    "run003_q_qualify_v2r2.sh": QUALIFIER_IDENTITY,
    "run003_q_record_builder_v2r2.py": RECORD_BUILDER_IDENTITY,
    "run003_q_v2r1_failure_diagnostic_capture_v1.preserved-v2r2.json": PRESERVED_V2R1_DIAGNOSTIC_IDENTITY,
    "wafer-qeq-run003-governance-ee74a8e959cc-v2r2.bundle": BUNDLE_IDENTITY,
    "wafer-qeq-run003-q-package-ee74a8e959cc-v2r2.tar": PACKAGE_IDENTITY,
}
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
REQUIRED_RAW_LAUNCH_FILES = {
    "launch/run003_q_artifact_tools_v2r2.py",
    "launch/run003_q_container_probe_v2r2.py",
}
EXPECTED_RAW_RELATIVES = (
    REQUIRED_RAW_RECORDS
    | REQUIRED_RAW_LAUNCH_FILES
    | {
        f"logs/{label}.{suffix}"
        for label in REQUIRED_LOG_LABELS
        for suffix in ("stdout", "stderr", "exit-status")
    }
)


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


def exact_json_equal(observed: object, expected: object) -> bool:
    """Compare JSON values recursively without Python's bool/int aliases."""

    if type(observed) is not type(expected):
        return False
    if type(observed) is dict:
        observed_dict = observed
        expected_dict = expected
        return observed_dict.keys() == expected_dict.keys() and all(
            exact_json_equal(observed_dict[key], expected_dict[key])
            for key in expected_dict
        )
    if type(observed) is list:
        observed_list = observed
        expected_list = expected
        return len(observed_list) == len(expected_list) and all(
            exact_json_equal(left, right)
            for left, right in zip(observed_list, expected_list, strict=True)
        )
    return observed == expected


def stable_file(path: Path, *, label: str, expected_nlink: int = 1) -> bytes:
    """Read a stable regular file without following its final symlink."""

    try:
        before_path = path.lstat()
    except OSError as exc:
        raise ValidationError(f"cannot stat {label}: {path}") from exc
    require(not stat.S_ISLNK(before_path.st_mode), f"{label} is a symlink: {path}")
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
    try:
        after_path = path.lstat()
    except OSError as exc:
        raise ValidationError(f"cannot restat {label}: {path}") from exc
    require(
        stat.S_ISREG(before.st_mode)
        and stat.S_ISREG(after.st_mode)
        and before.st_nlink == expected_nlink
        and after.st_nlink == expected_nlink
        and not stat.S_ISLNK(after_path.st_mode)
        and stat.S_ISREG(after_path.st_mode)
        and after_path.st_nlink == expected_nlink,
        f"{label} pathname identity changed while read: {path}",
    )
    require(
        before_path.st_mode == after_path.st_mode and before.st_mode == after.st_mode,
        f"{label} mode changed while read: {path}",
    )
    fields = ("st_dev", "st_ino", "st_nlink", "st_size", "st_mtime_ns", "st_ctime_ns")
    identities = [
        tuple(getattr(metadata, field) for field in fields)
        for metadata in (before_path, before, after, after_path)
    ]
    require(
        all(identity == identities[0] for identity in identities[1:]),
        f"{label} changed while read: {path}",
    )
    payload = b"".join(chunks)
    require(len(payload) == before.st_size, f"{label} byte count changed while read: {path}")
    return payload


def check_identity(payload: bytes, expected: tuple[int, str], *, label: str) -> None:
    expected_bytes, expected_sha = expected
    require(len(payload) == expected_bytes, f"{label} byte count differs")
    require(sha256(payload) == expected_sha, f"{label} SHA-256 differs")


OUTPUT_QUARTET = {
    "run003_q_launch_intent_v2r2.json",
    "run003_q_launch_capture_v2r2.json",
    "m4_sparse_multicast_run003_preactivation_v1.retrieved-v2r2.json",
    "m4-run003-preactivation-raw-evidence-v1.retrieved-v2r2.tar.gz",
}


def validate_transport_inventory(
    transport_dir: Path,
    *,
    outputs: str,
) -> dict[str, dict[str, object]]:
    """Bind the complete namespace-local inventory without following aliases."""

    require(outputs in {"absent", "present"}, "transport inventory mode differs")
    require(transport_dir == EXPECTED_TRANSPORT_DIR, "transport inventory path differs")
    metadata = transport_dir.lstat()
    require(
        stat.S_ISDIR(metadata.st_mode) and not transport_dir.is_symlink(),
        "transport root is not an exact non-symlink directory",
    )
    expected_names = set(FROZEN_TRANSPORT_INPUTS)
    if outputs == "present":
        expected_names |= OUTPUT_QUARTET
    try:
        children = list(transport_dir.iterdir())
    except OSError as exc:
        raise ValidationError("cannot enumerate frozen transport namespace") from exc
    require(
        {path.name for path in children} == expected_names,
        "transport namespace exact inventory differs",
    )
    observed: dict[str, dict[str, object]] = {}
    for name, identity in sorted(FROZEN_TRANSPORT_INPUTS.items()):
        path = transport_dir / name
        payload = stable_file(path, label=f"frozen transport input {name}")
        check_identity(payload, identity, label=f"frozen transport input {name}")
        require(
            not (path.lstat().st_mode & stat.S_IWUSR),
            f"frozen transport input is not read-only: {name}",
        )
        observed[name] = {"bytes": len(payload), "sha256": sha256(payload)}
    if outputs == "present":
        for name in sorted(OUTPUT_QUARTET):
            stable_file(transport_dir / name, label=f"postflight output {name}")
    return observed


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
            "GIT_NO_LAZY_FETCH": "1",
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
        self._require_read_only_arguments(arguments)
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

    @staticmethod
    def _require_read_only_arguments(arguments: tuple[str, ...]) -> None:
        def object_name(value: str) -> bool:
            return re.fullmatch(r"[0-9a-f]{40}", value) is not None

        def safe_relative(value: str) -> bool:
            path = PurePosixPath(value)
            return (
                bool(value)
                and path.as_posix() == value
                and not path.is_absolute()
                and ".." not in path.parts
                and not value.startswith("-")
            )

        def commit_path(value: str) -> bool:
            commit, separator, relative = value.partition(":")
            return separator == ":" and object_name(commit) and safe_relative(relative)

        verb = arguments[0]
        allowed = False
        if arguments == ("branch", "--show-current"):
            allowed = True
        elif arguments == ("status", "--porcelain=v1", "--untracked-files=all"):
            allowed = True
        elif verb == "cat-file" and len(arguments) == 3:
            allowed = arguments[1] in {"-t", "blob"} and object_name(arguments[2])
        elif verb == "diff-tree" and len(arguments) == 6:
            allowed = arguments[1:5] == (
                "--no-commit-id",
                "--name-only",
                "--no-renames",
                "-r",
            ) and object_name(arguments[5])
        elif verb == "rev-list" and len(arguments) == 5:
            allowed = arguments[1:4] == ("--parents", "-n", "1") and object_name(arguments[4])
        elif verb == "rev-parse":
            if arguments == ("rev-parse", "--show-toplevel"):
                allowed = True
            elif len(arguments) == 2:
                value = arguments[1]
                allowed = bool(
                    value == "HEAD^{commit}"
                    or re.fullmatch(r"[0-9a-f]{40}(?:\^|\^\{tree\})", value)
                    or commit_path(value)
                )
            elif len(arguments) == 3 and arguments[1] == "--verify":
                allowed = commit_path(arguments[2])
        elif verb == "show" and len(arguments) == 2:
            allowed = commit_path(arguments[1])
        elif verb == "bundle" and len(arguments) == 3:
            bundle = Path(arguments[2])
            allowed = (
                arguments[1] in {"list-heads", "verify"}
                and bundle.is_absolute()
                and bundle.suffix == ".bundle"
                and not bundle.is_symlink()
            )
        require(
            allowed,
            f"Git argument shape is not on the exact read-only allowlist: {arguments!r}",
        )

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


class FrozenGitObjectView:
    """In-memory, exact-command Git view for calls into guarded sealed code."""

    def __init__(self, commit: str, payloads: dict[str, bytes]) -> None:
        require(
            re.fullmatch(r"[0-9a-f]{40}", commit) is not None,
            "frozen Git object-view commit differs",
        )
        self._commit = commit
        self._payloads = types.MappingProxyType(dict(payloads))

    def data(self, *arguments: str) -> bytes:
        require(
            len(arguments) == 2 and arguments[0] == "show",
            "sealed code requested a non-allowlisted frozen Git operation",
        )
        prefix = f"{self._commit}:"
        specification = arguments[1]
        require(
            specification.startswith(prefix),
            "sealed code requested a different frozen Git commit",
        )
        relative = specification[len(prefix) :]
        require(
            PurePosixPath(relative).as_posix() == relative
            and not PurePosixPath(relative).is_absolute()
            and ".." not in PurePosixPath(relative).parts,
            "sealed code requested an unsafe frozen Git path",
        )
        require(
            relative in self._payloads,
            f"sealed code requested an unpinned frozen Git path: {relative}",
        )
        return self._payloads[relative]

    def text(self, *arguments: str) -> str:
        try:
            return self.data(*arguments).decode("utf-8", errors="strict").strip()
        except UnicodeDecodeError as exc:
            raise ValidationError("frozen Git object is not UTF-8") from exc


SEALED_IMPORT_ALLOWLIST = {
    "__future__",
    "argparse",
    "copy",
    "dataclasses",
    "gzip",
    "hashlib",
    "importlib.util",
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
    "xml.etree.ElementTree",
}


def audit_sealed_imports(payload: bytes, *, origin: str) -> None:
    try:
        tree = ast.parse(payload.decode("utf-8", errors="strict"), filename=origin)
    except (UnicodeDecodeError, SyntaxError) as exc:
        raise ValidationError(f"sealed module cannot be statically parsed: {origin}") from exc
    imports: set[str] = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            imports.update(alias.name for alias in node.names)
        elif isinstance(node, ast.ImportFrom):
            require(node.level == 0 and node.module is not None, f"relative sealed import: {origin}")
            imports.add(node.module)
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
    original_builtin_open = builtins.open
    original_builtin_import = builtins.__import__
    original_io_open = io.open
    original_import_module = importlib.import_module
    original_spec_from_file = importlib.util.spec_from_file_location
    os_names = (
        "chmod",
        "execl",
        "execle",
        "execlp",
        "execlpe",
        "execv",
        "execve",
        "execvp",
        "execvpe",
        "link",
        "makedirs",
        "mkdir",
        "open",
        "popen",
        "remove",
        "removedirs",
        "rename",
        "renames",
        "replace",
        "rmdir",
        "spawnl",
        "spawnle",
        "spawnlp",
        "spawnlpe",
        "spawnv",
        "spawnve",
        "spawnvp",
        "spawnvpe",
        "startfile",
        "symlink",
        "system",
        "truncate",
        "unlink",
    )
    original_os = {name: getattr(os, name) for name in os_names if hasattr(os, name)}
    path_names = (
        "chmod",
        "hardlink_to",
        "mkdir",
        "open",
        "rename",
        "replace",
        "rmdir",
        "symlink_to",
        "touch",
        "unlink",
        "write_bytes",
        "write_text",
    )
    original_path = {name: getattr(Path, name) for name in path_names if hasattr(Path, name)}
    original_dont_write_bytecode = sys.dont_write_bytecode

    def guarded_import(
        name: str,
        globals_value: dict[str, object] | None = None,
        locals_value: dict[str, object] | None = None,
        fromlist: tuple[str, ...] = (),
        level: int = 0,
    ) -> object:
        require(level == 0 and name in SEALED_IMPORT_ALLOWLIST, f"sealed dynamic import is forbidden: {name}")
        return original_builtin_import(name, globals_value, locals_value, fromlist, level)

    for process_name in process_names:
        setattr(subprocess, process_name, forbidden_side_effect)
    socket.socket = forbidden_side_effect  # type: ignore[assignment]
    socket.create_connection = forbidden_side_effect  # type: ignore[assignment]
    builtins.open = forbidden_side_effect  # type: ignore[assignment]
    builtins.__import__ = guarded_import  # type: ignore[assignment]
    io.open = forbidden_side_effect  # type: ignore[assignment]
    importlib.import_module = forbidden_side_effect  # type: ignore[assignment]
    importlib.util.spec_from_file_location = forbidden_side_effect  # type: ignore[assignment]
    for os_name in original_os:
        setattr(os, os_name, forbidden_side_effect)
    for path_name in original_path:
        setattr(Path, path_name, forbidden_side_effect)
    sys.dont_write_bytecode = True
    try:
        return action()
    finally:
        for process_name, process_function in original_process.items():
            setattr(subprocess, process_name, process_function)
        socket.socket = original_socket
        socket.create_connection = original_connection
        builtins.open = original_builtin_open
        builtins.__import__ = original_builtin_import
        io.open = original_io_open
        importlib.import_module = original_import_module
        importlib.util.spec_from_file_location = original_spec_from_file
        for os_name, os_function in original_os.items():
            setattr(os, os_name, os_function)
        for path_name, path_function in original_path.items():
            setattr(Path, path_name, path_function)
        sys.dont_write_bytecode = original_dont_write_bytecode


class FrozenSourceLoader:
    """Importlib loader that executes one already-authenticated source blob."""

    def __init__(self, payload: bytes, origin: str) -> None:
        self._source = payload.decode("utf-8", errors="strict")
        self._origin = origin

    def create_module(self, _spec: object) -> None:
        return None

    def exec_module(self, module: types.ModuleType) -> None:
        exec(
            compile(self._source, self._origin, "exec", dont_inherit=True),
            module.__dict__,
        )


def load_module_from_blob(
    name: str,
    payload: bytes,
    origin: str,
    *,
    frozen_file_modules: dict[str, tuple[Path, bytes, str]] | None = None,
) -> types.ModuleType:
    try:
        source = payload.decode("utf-8", errors="strict")
    except UnicodeDecodeError as exc:
        raise ValidationError(f"sealed module is not UTF-8: {origin}") from exc
    audit_sealed_imports(payload, origin=origin)
    module = types.ModuleType(name)
    module.__file__ = origin
    module.__package__ = ""
    sys.modules[name] = module

    dependencies = frozen_file_modules or {}
    for dependency_name, (_path, dependency_payload, dependency_origin) in dependencies.items():
        require(
            re.fullmatch(r"_[A-Za-z0-9_]+", dependency_name) is not None,
            "frozen dependency module name differs",
        )
        audit_sealed_imports(dependency_payload, origin=dependency_origin)
    original_spec_from_file = importlib.util.spec_from_file_location
    observed_dependencies: list[str] = []

    def frozen_spec_from_file_location(
        dependency_name: str,
        location: object,
        *_args: object,
        **_kwargs: object,
    ) -> object:
        require(
            dependency_name in dependencies,
            f"sealed module requested an unpinned file-backed module: {dependency_name}",
        )
        expected_path, dependency_payload, dependency_origin = dependencies[dependency_name]
        require(
            Path(os.fspath(location)).resolve(strict=False) == expected_path.resolve(strict=True),
            f"sealed module requested a different dependency path: {dependency_name}",
        )
        require(
            not _args and not _kwargs,
            f"sealed module widened frozen dependency loader options: {dependency_name}",
        )
        observed_dependencies.append(dependency_name)
        return importlib.util.spec_from_loader(
            dependency_name,
            FrozenSourceLoader(dependency_payload, dependency_origin),
            origin=dependency_origin,
        )

    def execute_module() -> None:
        importlib.util.spec_from_file_location = frozen_spec_from_file_location
        try:
            exec(compile(source, origin, "exec", dont_inherit=True), module.__dict__)
        finally:
            importlib.util.spec_from_file_location = original_spec_from_file

    try:
        guarded_offline_call(execute_module, label=f"sealed import {origin}")
    except Exception as exc:
        sys.modules.pop(name, None)
        raise ValidationError(f"cannot load sealed module: {origin}") from exc
    require(
        observed_dependencies == list(dependencies),
        f"sealed module did not consume the exact frozen dependency set: {origin}",
    )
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
    repo = repo.resolve(strict=True)
    require(repo == EXPECTED_REPO_ROOT, "repository root is not the exact frozen workspace path")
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
        frozen_file_modules={
            "_waferqeq_m4_compiler_facts_v2": (
                local_compiler_facts_path,
                compiler_facts_payload,
                f"{GOVERNANCE_COMMIT}:{COMPILER_FACTS_RELATIVE}",
            )
        },
    )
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
    g_stage_payloads = {
        relative: git.data("show", f"{GOVERNANCE_COMMIT}:{relative}")
        for relative in sorted(gate.G_STAGE_PATHS)
    }
    frozen_git = FrozenGitObjectView(GOVERNANCE_COMMIT, g_stage_payloads)
    expected_inputs = guarded_offline_call(
        lambda: gate._expected_q_inputs(
            inactive=inactive,
            snapshots=snapshots,
            git=frozen_git,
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


def strict_single_gzip(payload: bytes, *, label: str) -> bytes:
    require(
        len(payload) >= 18
        and payload[:10] == b"\x1f\x8b\x08\x00\x00\x00\x00\x00\x02\xff",
        f"{label} gzip header differs from the sealed producer",
    )
    decompressor = zlib.decompressobj(wbits=16 + zlib.MAX_WBITS)
    try:
        result = decompressor.decompress(payload) + decompressor.flush()
    except zlib.error as exc:
        raise ValidationError(f"{label} gzip stream is invalid") from exc
    require(decompressor.eof, f"{label} gzip stream is truncated")
    require(
        decompressor.unused_data == b"" and decompressor.unconsumed_tail == b"",
        f"{label} contains a concatenated gzip member or trailing bytes",
    )
    return result


def validate_exact_ustar_layout(payload: bytes, members: list[tarfile.TarInfo]) -> None:
    expected_offset = 0
    for member in members:
        require(
            member.offset == expected_offset
            and member.offset_data == expected_offset + tarfile.BLOCKSIZE,
            f"raw evidence has a hidden header or noncontiguous member: {member.name}",
        )
        header = payload[member.offset : member.offset_data]
        try:
            expected_header = member.tobuf(
                format=tarfile.USTAR_FORMAT,
                encoding="utf-8",
                errors="strict",
            )
        except (UnicodeError, ValueError) as exc:
            raise ValidationError(
                f"raw evidence member is not canonical USTAR: {member.name}"
            ) from exc
        require(
            len(expected_header) == tarfile.BLOCKSIZE and header == expected_header,
            f"raw evidence USTAR header differs: {member.name}",
        )
        data_end = member.offset_data + member.size
        padded_end = (
            (data_end + tarfile.BLOCKSIZE - 1) // tarfile.BLOCKSIZE
        ) * tarfile.BLOCKSIZE
        require(
            payload[data_end:padded_end] == b"\x00" * (padded_end - data_end),
            f"raw evidence member padding is nonzero: {member.name}",
        )
        expected_offset = padded_end
    logical_end = expected_offset + (2 * tarfile.BLOCKSIZE)
    expected_total = (
        (logical_end + tarfile.RECORDSIZE - 1) // tarfile.RECORDSIZE
    ) * tarfile.RECORDSIZE
    require(
        len(payload) == expected_total
        and payload[expected_offset:] == b"\x00" * (expected_total - expected_offset),
        "raw evidence end markers or USTAR record padding differ",
    )


def read_raw_archive(payload: bytes) -> tuple[dict[str, bytes], dict[str, int], dict[str, Any], dict[str, object]]:
    tar_payload = strict_single_gzip(payload, label="raw evidence")
    try:
        archive = tarfile.open(fileobj=io.BytesIO(tar_payload), mode="r:")
    except (tarfile.TarError, OSError) as exc:
        raise ValidationError("raw evidence is not a readable USTAR archive") from exc
    data: dict[str, bytes] = {}
    modes: dict[str, int] = {}
    ordered_names: list[str] = []
    with archive:
        members_in_archive = archive.getmembers()
        validate_exact_ustar_layout(tar_payload, members_in_archive)
        for member in members_in_archive:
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
    require(
        manifest.get("schema") == RAW_SCHEMA
        and type(manifest.get("version")) is int
        and manifest["version"] == 1,
        "raw manifest schema differs",
    )
    require(manifest.get("status") == "complete-compiler-free-qualification-evidence", "raw status differs")
    require(manifest.get("governance_commit") == GOVERNANCE_COMMIT, "raw governance binding differs")
    members = manifest.get("members")
    require(type(members) is list and members, "raw member ledger is absent")
    ledger_paths: list[str] = []
    for item in members:
        require(type(item) is dict and set(item) == {"bytes", "mode", "path", "sha256"}, "raw ledger row differs")
        require(
            type(item["bytes"]) is int
            and type(item["mode"]) is str
            and type(item["path"]) is str
            and type(item["sha256"]) is str
            and re.fullmatch(r"[0-9a-f]{64}", item["sha256"]) is not None,
            "raw ledger field types differ",
        )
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
    require(relatives == EXPECTED_RAW_RELATIVES, "raw relative inventory differs")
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


def validate_raw_launch_bindings(
    data: dict[str, bytes],
    *,
    package_files: dict[str, bytes],
) -> dict[str, dict[str, object]]:
    expected = {
        "launch/run003_q_artifact_tools_v2r2.py": (
            "payload/scripts/run003_q_artifact_tools_v2r2.py",
            ARTIFACT_TOOLS_IDENTITY,
        ),
        "launch/run003_q_container_probe_v2r2.py": (
            "payload/scripts/run003_q_container_probe_v2r2.py",
            CONTAINER_PROBE_IDENTITY,
        ),
    }
    observed_launch = {
        name.removeprefix(f"{RAW_PREFIX}/")
        for name in data
        if name.startswith(f"{RAW_PREFIX}/launch/")
    }
    require(observed_launch == set(expected), "raw launch-script exact inventory differs")
    result: dict[str, dict[str, object]] = {}
    for raw_relative, (package_name, identity) in expected.items():
        raw_payload = raw_member(data, raw_relative)
        require(package_name in package_files, f"package launch source absent: {package_name}")
        package_payload = package_files[package_name]
        check_identity(raw_payload, identity, label=f"raw launch source {raw_relative}")
        check_identity(package_payload, identity, label=f"package launch source {package_name}")
        require(
            raw_payload == package_payload,
            f"raw/package launch source differs: {raw_relative}",
        )
        result[raw_relative] = {"bytes": len(raw_payload), "sha256": sha256(raw_payload)}
    return result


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
    check_identity(
        files[manifest_name],
        PACKAGE_MANIFEST_IDENTITY,
        label="qualification package manifest",
    )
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
        "scripts/run003_q_qualify_v2r2.sh",
        "scripts/run003_q_container_probe_v2r2.py",
        "scripts/run003_q_record_builder_v2r2.py",
        "scripts/run003_q_artifact_tools_v2r2.py",
        "overlay/data/manifest.json",
        "overlay/data/arrays.npz",
        "overlay/data/source-evidence.npz",
        "overlay/gate-e/m3-geometry-batching-campaign-v4-final-a13b264c1878.tar.gz",
        *{f"overlay/external/{name}" for name in EXTERNAL_FILES},
    }
    require(set(paths) == expected_paths, "package exact member allowlist differs")
    for member, identity in (
        ("payload/scripts/run003_q_qualify_v2r2.sh", QUALIFIER_IDENTITY),
        ("payload/scripts/run003_q_artifact_tools_v2r2.py", ARTIFACT_TOOLS_IDENTITY),
        ("payload/scripts/run003_q_container_probe_v2r2.py", CONTAINER_PROBE_IDENTITY),
        ("payload/scripts/run003_q_record_builder_v2r2.py", RECORD_BUILDER_IDENTITY),
        ("payload/governance.bundle", BUNDLE_IDENTITY),
    ):
        check_identity(files[member], identity, label=f"package member {member}")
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


def expected_ssh_argv(capture_dir: Path, *, known_hosts_name: str = "run003_q_known_hosts_v2r2") -> list[str]:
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
    require(
        type(record["path"]) is str
        and type(record["bytes"]) is int
        and type(record["nlink"]) is int
        and type(record["sha256"]) is str
        and re.fullmatch(r"[0-9a-f]{64}", record["sha256"]) is not None,
        f"{label} identity field types differ",
    )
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
        b"readonly NAMESPACE='/home/ubuntu/waferqeq-run003-preactivation-ee74a8e959cc-v3'": 1,
        b"readonly CONTROL='/home/ubuntu/waferqeq-run003-unbound-control-c0242b3cd40e.txt'": 1,
        b"readonly PRIOR_NAMESPACE='/home/ubuntu/waferqeq-run003-preactivation-ee74a8e959cc-v1'": 1,
        b"readonly PRIOR_PACKAGE_BYTES='37386240'": 1,
        b"readonly PRIOR_PACKAGE_SHA256='9de47f8c9f1fc189a08e0d5ae7865eb37dafbc3409dedf30ab56aa38ada0c3ab'": 1,
        b'for prior_absent in "${PRIOR_Q}" "${PRIOR_RAW}" "${PRIOR_CONTROL}" "${PRIOR_RESULTS}"; do': 1,
        b"readonly PRIOR_V2_NAMESPACE='/home/ubuntu/waferqeq-run003-preactivation-ee74a8e959cc-v2'": 1,
        b"readonly PRIOR_V2_PACKAGE_BYTES='37386240'": 1,
        b"readonly PRIOR_V2_PACKAGE_SHA256='09da8c05a64d82df0e8b2b1d918254454ad53997f662aa3c46bdede884a6cd50'": 1,
        b"readonly PRIOR_V2_CONTROL_BYTES='55'": 1,
        b"readonly PRIOR_V2_CONTROL_SHA256='f1a968834b2a11bc5e90d17a4b38f0f083ed25b98aa5a4996f8bcb91caee22a5'": 1,
        b'for prior_v2_absent in "${PRIOR_V2_Q}" "${PRIOR_V2_RAW}" "${PRIOR_V2_RESULTS}"; do': 1,
        b'readonly PRIOR_V2_PROBE_STDOUT="${PRIOR_V2_LOGS}/container-probe.stdout"': 1,
        b'readonly PRIOR_V2_PROBE_STDERR="${PRIOR_V2_LOGS}/container-probe.stderr"': 1,
        b'readonly PRIOR_V2_PROBE_EXIT="${PRIOR_V2_LOGS}/container-probe.exit-status"': 1,
        b'readonly PRIOR_V2_MOUNT_RECORD="${PRIOR_V2_RECORDS}/container-mount.json"': 1,
        b'readonly PRIOR_V2_QUALIFIED_OUTPUT="${PRIOR_V2_RECORDS}/qualified-output-probe.json"': 1,
        b"verify_prior_v2_probe_file() {": 1,
        b'verify_prior_v2_probe_file "${PRIOR_V2_PROBE_STDOUT}" \'0\'': 1,
        b'verify_prior_v2_probe_file "${PRIOR_V2_PROBE_STDERR}" \'830\'': 1,
        b'verify_prior_v2_probe_file "${PRIOR_V2_PROBE_EXIT}" \'2\'': 1,
        b"a6207b866a60ad6e9c47291f4adacb03848af365be4127a4dc90bcb33e218f3b": 1,
        b"4355a46b19d348dc2f57c046f8ef63d4538ebb936000f3c9ee954a27460dd865": 1,
        b'[[ "$(<"${PRIOR_V2_PROBE_EXIT}")" == \'1\' ]]': 1,
        b'for prior_v2_probe_absent in "${PRIOR_V2_MOUNT_RECORD}" "${PRIOR_V2_QUALIFIED_OUTPUT}"; do': 1,
        b'readonly PACKAGE="${NAMESPACE}/wafer-qeq-run003-q-package-ee74a8e959cc-v2r2.tar"': 1,
        b'readonly QUALIFIER="${NAMESPACE}/payload/scripts/run003_q_qualify_v2r2.sh"': 1,
    }
    require(
        all(driver.count(fragment) == count for fragment, count in required_counts.items()),
        "driver prewrite/terminal contract differs",
    )
    exact_prior_v2_probe_verifier = b"""verify_prior_v2_probe_file() {
  local path="$1" bytes="$2" expected_sha256="$3" observed
  [[ -f "${path}" && ! -L "${path}" \\
    && "$(stat -c '%h' -- "${path}")" == '1' \\
    && "$(stat -c '%a' -- "${path}")" == '600' \\
    && "$(stat -c '%U' -- "${path}")" == 'ubuntu' \\
    && "$(stat -c '%s' -- "${path}")" == "${bytes}" ]] \\
    || die "preserved attempt-v2r1 probe artifact filesystem identity differs: ${path}"
  observed="$(sha256sum -- "${path}")" \\
    || die "cannot hash preserved attempt-v2r1 probe artifact: ${path}"
  [[ "${observed%% *}" == "${expected_sha256}" ]] \\
    || die "preserved attempt-v2r1 probe artifact SHA-256 differs: ${path}"
}
"""
    exact_prior_v2_probe_calls = b"""verify_prior_v2_probe_file "${PRIOR_V2_PROBE_STDOUT}" '0' \\
  'e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855'
verify_prior_v2_probe_file "${PRIOR_V2_PROBE_STDERR}" '830' \\
  'a6207b866a60ad6e9c47291f4adacb03848af365be4127a4dc90bcb33e218f3b'
verify_prior_v2_probe_file "${PRIOR_V2_PROBE_EXIT}" '2' \\
  '4355a46b19d348dc2f57c046f8ef63d4538ebb936000f3c9ee954a27460dd865'
[[ "$(<"${PRIOR_V2_PROBE_EXIT}")" == '1' ]] \\
  || die 'preserved attempt-v2r1 probe exit-status content differs'
for prior_v2_probe_absent in "${PRIOR_V2_MOUNT_RECORD}" "${PRIOR_V2_QUALIFIED_OUTPUT}"; do
  [[ ! -e "${prior_v2_probe_absent}" && ! -L "${prior_v2_probe_absent}" ]] \\
    || die "preserved attempt-v2r1 probe output must be absent: ${prior_v2_probe_absent}"
done
"""
    require(
        driver.count(exact_prior_v2_probe_verifier) == 1
        and driver.count(exact_prior_v2_probe_calls) == 1,
        "driver exact v2r1 probe preservation block differs",
    )
    marker = driver.index(b"# This mkdir is deliberately the first remote filesystem write.")
    require(
        driver.index(exact_prior_v2_probe_verifier) < marker
        and driver.index(exact_prior_v2_probe_calls) < marker,
        "driver exact v2r1 probe preservation block moved after first write",
    )
    for fragment in (
        b'[[ -d "${PRIOR_NAMESPACE}" && ! -L "${PRIOR_NAMESPACE}"',
        b'[[ -f "${PRIOR_PACKAGE}" && ! -L "${PRIOR_PACKAGE}"',
        b'PRIOR_PACKAGE_OBSERVED="$(sha256sum -- "${PRIOR_PACKAGE}")"',
        b'for prior_absent in "${PRIOR_Q}" "${PRIOR_RAW}" "${PRIOR_CONTROL}" "${PRIOR_RESULTS}"; do',
        b'[[ -d "${PRIOR_V2_NAMESPACE}" && ! -L "${PRIOR_V2_NAMESPACE}"',
        b'[[ -f "${PRIOR_V2_PACKAGE}" && ! -L "${PRIOR_V2_PACKAGE}"',
        b'PRIOR_V2_PACKAGE_OBSERVED="$(sha256sum -- "${PRIOR_V2_PACKAGE}")"',
        b'[[ -f "${PRIOR_V2_CONTROL}" && ! -L "${PRIOR_V2_CONTROL}"',
        b'PRIOR_V2_CONTROL_OBSERVED="$(sha256sum -- "${PRIOR_V2_CONTROL}")"',
        b'for prior_v2_absent in "${PRIOR_V2_Q}" "${PRIOR_V2_RAW}" "${PRIOR_V2_RESULTS}"; do',
        b"verify_prior_v2_probe_file() {",
        b'verify_prior_v2_probe_file "${PRIOR_V2_PROBE_STDOUT}" \'0\'',
        b'verify_prior_v2_probe_file "${PRIOR_V2_PROBE_STDERR}" \'830\'',
        b'verify_prior_v2_probe_file "${PRIOR_V2_PROBE_EXIT}" \'2\'',
        b'[[ "$(<"${PRIOR_V2_PROBE_EXIT}")" == \'1\' ]]',
        b'for prior_v2_probe_absent in "${PRIOR_V2_MOUNT_RECORD}" "${PRIOR_V2_QUALIFIED_OUTPUT}"; do',
    ):
        require(driver.find(fragment, 0, marker) >= 0, "predecessor preservation check moved after first write")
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
    require(
        type(encoded) is str
        and encoded.isascii()
        and type(value["bytes"]) is int
        and type(value["sha256"]) is str
        and re.fullmatch(r"[0-9a-f]{64}", value["sha256"]) is not None,
        f"capture {label} identity field types differ",
    )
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
    require(
        capture.get("schema") == CAPTURE_SCHEMA
        and type(capture.get("version")) is int
        and capture["version"] == 1,
        "capture schema differs",
    )
    require(capture.get("status") == "ssh-completed-success", "capture does not report SSH success")
    require(
        type(capture.get("connection_processes_started")) is int
        and capture["connection_processes_started"] == 1,
        "capture connection-process count differs",
    )
    require(capture.get("retry_performed") is False, "capture reports a retry")
    require(
        capture.get("timed_out") is False
        and type(capture.get("exit_code")) is int
        and capture["exit_code"] == 0,
        "capture timeout/exit differs",
    )
    require(
        type(capture.get("local_timeout_seconds")) is int
        and capture["local_timeout_seconds"] == 3660
        and type(capture.get("remote_timeout_seconds")) is int
        and capture["remote_timeout_seconds"] == 3600,
        "capture timeout contract differs",
    )
    require(
        exact_json_equal(capture.get("argv"), expected_ssh_argv(capture_path.parent)),
        "capture SSH argv differs",
    )
    require(
        exact_json_equal(
            capture.get("transport_scope"),
            {
            "compiler_authorized": False,
            "physical_wse3_authorized": False,
            "run003_claim_authorized": False,
            "run003_results_root_authorized": False,
            },
        ),
        "capture transport scope differs",
    )
    started = parse_z(capture.get("started_utc"), label="capture start")
    ended = parse_z(capture.get("ended_utc"), label="capture end")
    require(
        started <= ended
        and 0 <= (ended - started).total_seconds() <= 3660
        and started.date().isoformat() == ACTIVATION_DATE
        and ended.date().isoformat() == ACTIVATION_DATE,
        "capture time ordering/elapsed/start/end UTC date differs",
    )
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
            "prior_attempt_v2r1_capture",
            "prior_attempt_v2r1_diagnostic",
            "prior_attempt_v2r1_intent",
            "ssh_executable",
        },
        "capture input identities differ",
    )
    directory = capture_path.parent
    driver_path = directory / "run003_q_one_connection_driver_v2r2.materialized.sh"
    package_path = directory / "wafer-qeq-run003-q-package-ee74a8e959cc-v2r2.tar"
    known_hosts_path = directory / "run003_q_known_hosts_v2r2"
    prior_capture_path = directory / "run003_q_launch_capture_attempt-v1.preserved-v2r2.json"
    prior_v2r1_capture_path = (
        directory / "run003_q_launch_capture_attempt-v2r1.preserved-v2r2.json"
    )
    prior_v2r1_intent_path = (
        directory / "run003_q_launch_intent_attempt-v2r1.preserved-v2r2.json"
    )
    prior_v2r1_diagnostic_path = (
        directory / "run003_q_v2r1_failure_diagnostic_capture_v1.preserved-v2r2.json"
    )
    pem_path = Path(r"C:\Users\eyupa\Desktop\crbrs.pem")
    ssh_path = Path(r"C:\Windows\System32\OpenSSH\ssh.exe")
    driver = stable_file(driver_path, label="materialized one-connection driver")
    package = stable_file(package_path, label="sealed qualification package")
    known_hosts = stable_file(known_hosts_path, label="pinned known-hosts")
    prior_capture = stable_file(prior_capture_path, label="preserved attempt-v1 launch capture")
    prior_v2r1_capture = stable_file(
        prior_v2r1_capture_path,
        label="preserved attempt-v2r1 launch capture",
    )
    prior_v2r1_intent = stable_file(
        prior_v2r1_intent_path,
        label="preserved attempt-v2r1 launch intent",
    )
    prior_v2r1_diagnostic = stable_file(
        prior_v2r1_diagnostic_path,
        label="preserved attempt-v2r1 diagnostic capture",
    )
    pem = stable_file(pem_path, label="SSH private key")
    ssh_executable = stable_file(ssh_path, label="OpenSSH executable", expected_nlink=2)
    check_identity(driver, DRIVER_IDENTITY, label="materialized v2 driver")
    check_identity(package, PACKAGE_IDENTITY, label="sealed v2 qualification package")
    require(known_hosts == KNOWN_HOSTS_BYTES and sha256(known_hosts) == KNOWN_HOSTS_SHA256, "known-hosts payload differs")
    require(len(pem) == 1674 and sha256(pem) == PEM_SHA256, "local PEM identity differs")
    require(len(ssh_executable) == 1255424 and sha256(ssh_executable) == SSH_SHA256, "local OpenSSH identity differs")
    check_identity(prior_capture, PRESERVED_V1_CAPTURE_IDENTITY, label="preserved attempt-v1 launch capture")
    check_identity(
        prior_v2r1_capture,
        PRESERVED_V2R1_CAPTURE_IDENTITY,
        label="preserved attempt-v2r1 launch capture",
    )
    check_identity(
        prior_v2r1_intent,
        PRESERVED_V2R1_INTENT_IDENTITY,
        label="preserved attempt-v2r1 launch intent",
    )
    check_identity(
        prior_v2r1_diagnostic,
        PRESERVED_V2R1_DIAGNOSTIC_IDENTITY,
        label="preserved attempt-v2r1 diagnostic capture",
    )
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
        identities["prior_attempt_v2r1_capture"],
        label="preserved attempt-v2r1 launch capture",
        expected_path=prior_v2r1_capture_path,
        payload=prior_v2r1_capture,
        expected_bytes=PRESERVED_V2R1_CAPTURE_IDENTITY[0],
        expected_sha=PRESERVED_V2R1_CAPTURE_IDENTITY[1],
        expected_nlink=1,
    )
    validate_identity_record(
        identities["prior_attempt_v2r1_intent"],
        label="preserved attempt-v2r1 launch intent",
        expected_path=prior_v2r1_intent_path,
        payload=prior_v2r1_intent,
        expected_bytes=PRESERVED_V2R1_INTENT_IDENTITY[0],
        expected_sha=PRESERVED_V2R1_INTENT_IDENTITY[1],
        expected_nlink=1,
    )
    validate_identity_record(
        identities["prior_attempt_v2r1_diagnostic"],
        label="preserved attempt-v2r1 diagnostic capture",
        expected_path=prior_v2r1_diagnostic_path,
        payload=prior_v2r1_diagnostic,
        expected_bytes=PRESERVED_V2R1_DIAGNOSTIC_IDENTITY[0],
        expected_sha=PRESERVED_V2R1_DIAGNOSTIC_IDENTITY[1],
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
        and type(stdin.get("bytes")) is int
        and stdin["bytes"] == len(driver)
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
    require(
        exact_json_equal(capture.get("terminal_evidence"), expected_terminal),
        "capture terminal-evidence summary differs",
    )
    return capture, {
        "driver": driver,
        "identities": identities,
        "known_hosts": known_hosts,
        "package": package,
        "prior_attempt_capture": prior_capture,
        "prior_attempt_v2r1_capture": prior_v2r1_capture,
        "prior_attempt_v2r1_diagnostic": prior_v2r1_diagnostic,
        "prior_attempt_v2r1_intent": prior_v2r1_intent,
    }


def validate_launch_intent(
    intent_path: Path,
    *,
    capture: dict[str, Any],
    identities: dict[str, Any],
) -> tuple[dict[str, Any], bytes]:
    expected_path = intent_path.parent / "run003_q_launch_intent_v2r2.json"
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
        exact_json_equal(intent.get("frozen_input_identities"), identities),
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


MOUNTINFO_RECORD_KEYS = {
    "filesystem_type",
    "major_minor",
    "mount_id",
    "mount_options",
    "mount_point",
    "mount_source",
    "optional_fields",
    "parent_id",
    "raw_line",
    "raw_line_sha256",
    "root",
    "super_options",
}


def decode_mountinfo_component(value: str, *, label: str) -> str:
    replacements = ((r"\040", " "), (r"\011", "\t"), (r"\012", "\n"), (r"\134", "\\"))
    decoded = value
    for encoded, replacement in replacements:
        decoded = decoded.replace(encoded, replacement)
    require("\\" not in decoded, f"{label} contains an unsupported mountinfo escape")
    return decoded


def validate_mountinfo_record(
    value: object,
    *,
    label: str,
    expected_mount_point: str,
) -> dict[str, Any]:
    require(
        type(value) is dict and set(value) == MOUNTINFO_RECORD_KEYS,
        f"{label} mountinfo topology differs",
    )
    raw_line = value.get("raw_line")
    require(
        type(raw_line) is str
        and bool(raw_line)
        and raw_line.isascii()
        and not any(character in raw_line for character in "\r\n\x00"),
        f"{label} raw mountinfo framing differs",
    )
    fields = raw_line.split(" ")
    require("-" in fields, f"{label} mountinfo separator is absent")
    separator = fields.index("-")
    require(
        separator >= 6 and len(fields) == separator + 4,
        f"{label} mountinfo field count differs",
    )
    require(
        fields[0].isdigit()
        and fields[1].isdigit()
        and re.fullmatch(r"[0-9]+:[0-9]+", fields[2]) is not None,
        f"{label} mountinfo identifiers differ",
    )
    parsed = {
        "raw_line": raw_line,
        "raw_line_sha256": sha256(raw_line.encode("utf-8")),
        "mount_id": int(fields[0]),
        "parent_id": int(fields[1]),
        "major_minor": fields[2],
        "root": decode_mountinfo_component(fields[3], label=f"{label} root"),
        "mount_point": decode_mountinfo_component(
            fields[4], label=f"{label} mount point"
        ),
        "mount_options": fields[5].split(","),
        "optional_fields": fields[6:separator],
        "filesystem_type": fields[separator + 1],
        "mount_source": decode_mountinfo_component(
            fields[separator + 2], label=f"{label} mount source"
        ),
        "super_options": fields[separator + 3].split(","),
    }
    require(
        exact_json_equal(value, parsed),
        f"{label} decoded mountinfo fields differ from raw line",
    )
    require(
        parsed["mount_id"] > 0
        and parsed["parent_id"] > 0
        and parsed["mount_point"] == expected_mount_point,
        f"{label} exact mount target differs",
    )
    return parsed


def validate_wrapper_syntax_record(
    wrapper: object,
    *,
    wrapper_binding: object,
    wrapper_relative: str,
) -> None:
    require(
        type(wrapper) is dict
        and set(wrapper) == {"argv", "exit_status", "status", "wrapper"},
        "wrapper syntax record topology differs",
    )
    require(
        wrapper.get("status") == "exact-run003-wrapper-bash-syntax-passed"
        and type(wrapper.get("exit_status")) is int
        and wrapper["exit_status"] == 0,
        "wrapper syntax status differs",
    )
    require(
        exact_json_equal(wrapper.get("wrapper"), wrapper_binding),
        "wrapper syntax/Q binding differs",
    )
    expected_target = f"{QUALIFICATION_NAMESPACE}/repo/{wrapper_relative}"
    require(
        exact_json_equal(
            wrapper.get("argv"),
            ["/usr/bin/bash", "-n", expected_target],
        ),
        "wrapper syntax argv exact target differs",
    )


def validate_raw_cross_bindings(
    data: dict[str, bytes],
    *,
    raw_manifest: dict[str, Any],
    q_payload: bytes,
    q: dict[str, Any],
    source: dict[str, Any],
    package_manifest: dict[str, Any],
    package_files: dict[str, bytes],
) -> dict[str, object]:
    gate = source["gate"]
    launch_bindings = validate_raw_launch_bindings(data, package_files=package_files)
    require(
        exact_json_equal(raw_manifest.get("observations"), q["observations"])
        and exact_json_equal(q["observations"], gate.Q_OBSERVATIONS),
        "raw/Q observations differ",
    )
    require(raw_member(data, "records/run003-preactivation-q.json") == q_payload, "raw does not contain exact retrieved Q")

    absence = raw_json(data, "records/absence.json")
    pre = raw_json(data, "records/process-census-pre.json")
    post = raw_json(data, "records/process-census-post.json")
    require(exact_json_equal(absence, q["qualification"]["run003_absence"]), "raw/Q Run003 absence differs")
    require(exact_json_equal(pre, q["qualification"]["live_process_census"]["pre"]), "raw/Q pre-census differs")
    require(exact_json_equal(post, q["qualification"]["live_process_census"]["post"]), "raw/Q post-census differs")

    control_before = raw_json(data, "records/control-before.json")
    control_after = raw_json(data, "records/control-after.json")
    control_creation = raw_json(data, "records/control-creation.json")
    require(
        set(control_before) == {"snapshot"}
        and exact_json_equal(control_before, control_after),
        "control snapshots differ",
    )
    snapshot = control_before["snapshot"]
    require(
        exact_json_equal(
            control_creation,
            {
                "bytes": len(CONTROL_PAYLOAD),
                "mode": "0400",
                "path": CONTROL_PATH,
                "sha256": sha256(CONTROL_PAYLOAD),
                "status": "exclusive-control-created",
            },
        ),
        "control creation record differs",
    )
    require(
        type(snapshot.get("bytes")) is int
        and snapshot["bytes"] == len(CONTROL_PAYLOAD)
        and snapshot.get("sha256") == sha256(CONTROL_PAYLOAD)
        and snapshot.get("mode") == "0400"
        and snapshot.get("present") is True
        and snapshot.get("symlink") is False
        and snapshot.get("type") == "regular",
        "control snapshot identity differs",
    )

    mount = raw_json(data, "records/container-mount.json")
    require(
        set(mount)
        == {
            "bind_mounts",
            "contained_home_mount",
            "container_home_isolated",
            "governance_commit",
            "host_home_exposed",
            "observations",
            "qualified_output",
            "readonly_bind_write_denials",
            "repository_root_pwd_bind",
            "schema",
            "status",
            "unbound_control_inside_visible",
            "version",
        },
        "container probe topology differs",
    )
    require(
        mount.get("schema") == "waferqeq.m4-run003-container-probe.v1"
        and type(mount.get("version")) is int
        and mount["version"] == 1,
        "container probe schema differs",
    )
    require(mount.get("status") == "container-isolation-and-readonly-binds-passed", "container probe status differs")
    require(mount.get("governance_commit") == GOVERNANCE_COMMIT, "container probe G differs")
    require(exact_json_equal(mount.get("observations"), q["observations"]), "container/Q observations differ")
    require(
        exact_json_equal(
            mount.get("readonly_bind_write_denials"),
            q["qualification"]["readonly_bind_write_denials"],
        ),
        "container/Q denials differ",
    )
    home_q = q["qualification"]["contained_home_mount_evidence"]
    require(
        exact_json_equal(
            home_q.get("host_home_control"),
            {
                "path": CONTROL_PATH,
                "inside_visible": False,
                "host_unchanged_after_probe": True,
                "before": snapshot,
                "after": snapshot,
            },
        ),
        "Q host-home control binding differs",
    )
    home_without_control = dict(home_q)
    home_without_control.pop("host_home_control", None)
    contained_home = validate_mountinfo_record(
        mount.get("contained_home_mount"),
        label="contained home",
        expected_mount_point="/home/ubuntu",
    )
    require(
        exact_json_equal(home_without_control, contained_home),
        "container/Q contained-home mount differs",
    )
    require(
        mount.get("container_home_isolated") is True
        and mount.get("host_home_exposed") is False
        and mount.get("unbound_control_inside_visible") is False,
        "container isolation flags differ",
    )
    expected_roles = set(gate.EXPECTED_CONTAINER_ISOLATION["readonly_binds"])
    bind_mounts = mount.get("bind_mounts")
    require(
        type(bind_mounts) is dict and set(bind_mounts) == expected_roles,
        "container exact bind roles differ",
    )
    expected_mount_points = {
        "external-run001-archive": f"{QUALIFICATION_NAMESPACE}/wafer-qeq-m4-run-001-compile-failure-478a8079.tar",
        "run001-claim": "/home/ubuntu/.waferqeq-m4-v2-run-001.claim",
        "run002-claim": "/home/ubuntu/.waferqeq-m4-v2-run-002.claim",
        "attempt004-failure-closure": f"{QUALIFICATION_NAMESPACE}/m4_run002_g16_science_attempt004_compiled_tree_audit_failure_closure_v1.json",
        "attempt004-failure-verifier": f"{QUALIFICATION_NAMESPACE}/verify_m4_run002_g16_science_attempt004_failure_closure_v1.py",
        "attempt004-terminal-archive": f"{QUALIFICATION_NAMESPACE}/m4-run002-g16-science-attempt004-evidence-v2.tar.gz",
        "frozen-sdk-directory": "/home/ubuntu/software/cerebras/sdk/cs_sdk",
    }
    require(set(expected_mount_points) == expected_roles, "internal exact bind-role map differs")
    for role, expected_mount_point in expected_mount_points.items():
        entry = validate_mountinfo_record(
            bind_mounts[role],
            label=f"container bind {role}",
            expected_mount_point=expected_mount_point,
        )
        require("ro" in entry.get("mount_options", []) and "rw" not in entry.get("mount_options", []), f"container bind is not read-only: {role}")
    repo_bind = mount.get("repository_root_pwd_bind")
    require(
        type(repo_bind) is dict
        and set(repo_bind) == {"mode", "mountinfo", "mountinfo_exact_target"}
        and repo_bind.get("mode") == "rw"
        and repo_bind.get("mountinfo_exact_target") is True,
        "repository bind differs",
    )
    repo_mount = validate_mountinfo_record(
        repo_bind.get("mountinfo"),
        label="repository bind",
        expected_mount_point=f"{QUALIFICATION_NAMESPACE}/repo",
    )
    require(
        "rw" in repo_mount["mount_options"] and "ro" not in repo_mount["mount_options"],
        "repository bind is not read-write",
    )

    qualified_payload = raw_member(data, "records/qualified-output-probe.json")
    qualified = parse_json(qualified_payload, label="qualified-output probe")
    require(
        exact_json_equal(
            qualified,
            {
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
        ),
        "qualified-output probe differs",
    )
    qualified_id = {"bytes": len(qualified_payload), "sha256": sha256(qualified_payload)}
    require(
        exact_json_equal(mount.get("qualified_output"), qualified_id),
        "container/qualified-output identity differs",
    )

    junit_payload = raw_member(data, "records/focused-tests.junit.xml")
    junit_result = validate_junit(junit_payload)
    junit_id = {"bytes": len(junit_payload), "sha256": sha256(junit_payload)}
    require(
        exact_json_equal(q["qualification"]["focused_tests"]["junit"], junit_id),
        "Q/JUnit identity differs",
    )
    require(
        exact_json_equal(
            q["qualification"]["focused_tests"]["tests"],
            {"count": 667, "failures": 0, "errors": 0, "skipped": 0},
        ),
        "Q focused-test counts differ",
    )
    persistence_inside = raw_json(data, "records/persistence-inside.json")
    require(
        exact_json_equal(
            persistence_inside,
            {"focused_tests_junit": junit_id, "qualified_output_probe": qualified_id},
        ),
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
        require(
            exact_json_equal(q["qualification"]["persistence"][role], expected),
            f"Q persistence differs: {role}",
        )

    oracle_raw = raw_json(data, "records/host-oracle.json", canonical_required=False)
    oracle = normalize_oracle(oracle_raw)
    require(
        exact_json_equal(oracle, gate.EXPECTED_HOST_ORACLE)
        and exact_json_equal(oracle, q["qualification"]["host_oracle"]),
        "raw/Q host oracle differs",
    )

    actual_inventory = raw_member(data, "records/sdk-directory.actual.inventory")
    gate_inventory = raw_member(data, "records/sdk-directory.gate-e.inventory")
    require(actual_inventory == gate_inventory == source["gate_e_inventory"], "SDK inventory three-way binding differs")
    lines = actual_inventory.decode("utf-8", errors="strict").splitlines()
    require(len(lines) == 11 and lines == sorted(lines) and len(lines) == len(set(lines)), "SDK inventory is not exact sorted 11 entries")
    comparison = raw_json(data, "records/sdk-inventory-comparison.json")
    inventory_id = {"bytes": len(actual_inventory), "sha256": sha256(actual_inventory)}
    require(
        exact_json_equal(
            comparison,
            {
                "actual_bytes": inventory_id["bytes"],
                "actual_sha256": inventory_id["sha256"],
                "expected_bytes": inventory_id["bytes"],
                "expected_sha256": inventory_id["sha256"],
                "identical": True,
                "inventory_entries": 11,
                "status": "installed-sdk-inventory-matches-authenticated-gate-e",
            },
        ),
        "SDK inventory comparison differs",
    )
    host_identity = raw_json(data, "records/host-identity.json")
    sdk_directory = PurePosixPath(gate.SDK_ARTIFACT_PATH).parent.as_posix()
    expected_host_identity = {
        "hostname": q["host"]["hostname"],
        "machine_id": {
            "bytes": 33,
            "path": "/etc/machine-id",
            "sha256": q["host"]["machine_id_sha256"],
        },
        "sdk": {
            "artifact": {
                "bytes": 3456897024,
                "path": gate.SDK_ARTIFACT_PATH,
                "sha256": q["host"]["sdk_artifact_sha256"],
            },
            "cs_python": {
                "bytes": 881,
                "path": f"{sdk_directory}/cs_python",
                "sha256": q["host"]["cs_python_sha256"],
            },
            "cslc": {
                "bytes": 413,
                "path": f"{sdk_directory}/cslc",
                "sha256": q["host"]["cslc_sha256"],
            },
            "directory_inventory": {
                "bytes": inventory_id["bytes"],
                "entries": 11,
                "gate_e_identical": True,
                "sha256": inventory_id["sha256"],
            },
            "sdk_debug_shell": {
                "bytes": 2054,
                "path": f"{sdk_directory}/sdk_debug_shell",
                "sha256": q["host"]["sdk_debug_shell_sha256"],
            },
        },
        "status": "host-identity-and-launchers-passed",
    }
    require(
        exact_json_equal(host_identity, expected_host_identity),
        "host identity and launcher record differs",
    )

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
    require(
        exact_json_equal(
            bind_ledger,
            {
                "entries": [
                    {"destination": path, "mode": "ro", "role": role, "source": path}
                    for role, path in bind_sources
                ],
                "entry_count": 7,
                "host_home_root_bind_present": False,
                "status": "explicit-apptainer-bindpath-verified",
            },
        ),
        "explicit bind ledger differs",
    )

    wrapper = raw_json(data, "records/wrapper-bash-syntax.json")
    wrapper_binding = q["inputs"]["wrapper"]
    validate_wrapper_syntax_record(
        wrapper,
        wrapper_binding=wrapper_binding,
        wrapper_relative=gate.WRAPPER_RELATIVE,
    )
    require(raw_member(data, "logs/bash-syntax.stdout") == b"" and raw_member(data, "logs/bash-syntax.stderr") == b"", "wrapper syntax logs are noisy")

    package_validation = raw_json(data, "records/package-validation.json")
    raw_package_payload = raw_member(data, "records/package-manifest.json")
    require(
        exact_json_equal(
            parse_json(raw_package_payload, label="raw package manifest"),
            package_manifest,
        ),
        "raw/parsed package manifest differs",
    )
    require(
        set(package_validation)
        == {"governance_commit", "manifest_bytes", "manifest_sha256", "members", "status"},
        "remote package-validation topology differs",
    )
    require(package_validation.get("status") == "package-validation-passed", "remote package validation did not pass")
    require(package_validation.get("governance_commit") == GOVERNANCE_COMMIT, "remote package validation G differs")
    require(
        type(package_validation.get("members")) is int
        and package_validation["members"] == len(package_manifest["members"]),
        "remote package member count differs",
    )
    require(
        type(package_validation.get("manifest_bytes")) is int
        and package_validation["manifest_bytes"] == len(raw_package_payload)
        and package_validation.get("manifest_sha256") == sha256(raw_package_payload),
        "remote package manifest identity differs",
    )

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
        and type(source_verification.get("version")) is int
        and source_verification["version"] == 1
        and source_verification.get("status") == "all-source-bindings-and-offline-regressions-passed"
        and source_verification.get("governance_commit") == GOVERNANCE_COMMIT,
        "source-verification header differs",
    )
    require(source_verification.get("recorded_utc") == q["recorded_utc"], "source-verification/Q time differs")
    require(exact_json_equal(source_verification.get("dataset_members"), source["dataset_observed"]), "source-verification/local dataset differs")
    require(exact_json_equal(source_verification.get("gate_e_offline_regression"), source["gate_e_regression"]), "source-verification/local Gate-E differs")
    require(exact_json_equal(source_verification.get("gate_e_offline_regression"), q["qualification"]["gate_e_offline_regression"]), "source-verification/Q Gate-E differs")
    require(exact_json_equal(source_verification.get("attempt004_terminal"), q["qualification"]["attempt004_terminal"]), "source-verification/Q Attempt004 differs")
    require(source_verification.get("attempt004_verifier_executed") is False, "source verification claims historical verifier execution")
    require(exact_json_equal(source_verification.get("observations"), q["observations"]), "source-verification/Q observations differ")
    require(exact_json_equal(source_verification.get("focused_junit"), junit_id), "source-verification/JUnit differs")
    require(exact_json_equal(source_verification.get("host_oracle"), oracle), "source-verification/oracle differs")
    require(
        exact_json_equal(
            source_verification.get("sdk_inventory"),
            {
                "actual_bytes": inventory_id["bytes"],
                "actual_sha256": inventory_id["sha256"],
                "authenticated_gate_e_bytes": inventory_id["bytes"],
                "authenticated_gate_e_sha256": inventory_id["sha256"],
                "byte_equal": True,
                "entry_count": 11,
            },
        ),
        "source-verification SDK inventory differs",
    )

    junit_log = raw_member(data, "logs/junit-verify.stdout").decode("utf-8", errors="strict").splitlines()
    require(junit_log and junit_log[-1] == 'RESULT_JSON={"errors":0,"failures":0,"skipped":0,"tests":667}', "JUnit verifier log differs")
    record_log = raw_member(data, "logs/record-builder.stdout").decode("utf-8", errors="strict").splitlines()
    require(len(record_log) == 1 and record_log[0].startswith("RESULT_JSON="), "record-builder stdout differs")
    record_result = parse_json((record_log[0][len("RESULT_JSON="):] + "\n").encode("ascii"), label="record-builder result")
    require(
        set(record_result)
        == {
            "q_bytes",
            "q_sha256",
            "source_verification_bytes",
            "source_verification_sha256",
            "status",
        },
        "record-builder result topology differs",
    )
    require(record_result.get("status") == "run003-preactivation-q-built-and-self-validated", "record-builder result status differs")
    require(
        type(record_result.get("q_bytes")) is int
        and record_result["q_bytes"] == len(q_payload)
        and record_result.get("q_sha256") == sha256(q_payload),
        "record-builder Q identity differs",
    )
    source_payload = raw_member(data, "records/source-verification.json")
    require(
        type(record_result.get("source_verification_bytes")) is int
        and record_result["source_verification_bytes"] == len(source_payload)
        and record_result.get("source_verification_sha256") == sha256(source_payload),
        "record-builder source-verification identity differs",
    )
    return {
        "focused_tests": junit_result["tests"],
        "launch_scripts": launch_bindings,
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


def run_pinned_bash(script: str, *, label: str, cwd: Path) -> bytes:
    """Run one generated, builtin-only regression script under pinned Git Bash."""

    bash = stable_file(GIT_BASH, label="pinned direct Git Bash")
    check_identity(bash, GIT_BASH_IDENTITY, label="pinned direct Git Bash")
    require(
        script.isascii()
        and "\x00" not in script
        and "\r" not in script
        and script.endswith("\n"),
        f"offline Bash {label} script lexical contract differs",
    )
    environment = {
        "HOME": str(cwd / "__run003_q_nonexistent_bash_home__"),
        "PATH": (
            r"C:\Windows\System32;C:\Program Files\Git\bin;"
            r"C:\Program Files\Git\usr\bin"
        ),
        "LC_ALL": "C",
        "LANG": "C",
        "TZ": "UTC",
    }
    try:
        result = PINNED_SUBPROCESS_RUN(
            [str(GIT_BASH.resolve(strict=True)), "--noprofile", "--norc", "-c", script],
            cwd=cwd,
            env=environment,
            stdin=subprocess.DEVNULL,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            check=False,
            shell=False,
            timeout=30,
        )
    except (OSError, subprocess.SubprocessError) as exc:
        raise ValidationError(f"offline pinned Git Bash {label} could not run") from exc
    require(
        result.returncode == 0 and result.stderr == b"",
        f"offline pinned Git Bash {label} failed ({result.returncode}): "
        + result.stderr.decode("utf-8", errors="replace")[:500],
    )
    return result.stdout


def extract_shell_array_block(text: str, name: str) -> str:
    header = f"readonly -a {name}=("
    lines = text.splitlines()
    starts = [index for index, line in enumerate(lines) if line == header]
    require(len(starts) == 1, f"qualifier {name} declaration cardinality differs")
    start = starts[0]
    ends = [index for index in range(start + 1, len(lines)) if lines[index] == ")"]
    require(ends, f"qualifier {name} declaration is unterminated")
    end = ends[0]
    interior = lines[start + 1 : end]
    require(interior, f"qualifier {name} declaration is empty")
    if name == "PROCESS_PATTERNS":
        allowed = re.compile(r"  '[^'\r\n]+'").fullmatch
    else:
        allowed = re.compile(r"  [A-Za-z0-9_./-]+(?: [A-Za-z0-9_./-]+)*").fullmatch
    require(
        all(allowed(line) is not None for line in interior),
        f"qualifier {name} declaration escaped the inert extraction grammar",
    )
    return "\n".join(lines[start : end + 1])


def expected_executable_ledger(gate: Any) -> dict[str, object]:
    classes = gate.EXPECTED_PROCESS_PATTERN_CLASSES
    pattern_entries = gate.EXPECTED_PROCESS_PATTERNS
    focused = gate.EXPECTED_FOCUSED_MODULES
    focused_count = gate.EXPECTED_FOCUSED_TEST_COUNT
    require(
        type(classes) is tuple
        and len(classes) == 12
        and all(type(value) is str for value in classes),
        "sealed G process-class ledger differs",
    )
    require(
        type(pattern_entries) is tuple
        and len(pattern_entries) == 12
        and all(
            type(entry) is dict
            and set(entry) == {"class", "pattern"}
            and type(entry["class"]) is str
            and type(entry["pattern"]) is str
            for entry in pattern_entries
        )
        and tuple(entry["class"] for entry in pattern_entries) == classes,
        "sealed G process-pattern ledger differs",
    )
    require(
        type(focused) is tuple
        and len(focused) == 30
        and all(type(value) is str for value in focused)
        and type(focused_count) is int
        and focused_count == 667,
        "sealed G focused-test ledger differs",
    )
    result: dict[str, object] = {
        "focused_test_count": focused_count,
        "focused_tests": list(focused),
        "process_classes": list(classes),
        "process_patterns": copy.deepcopy(list(pattern_entries)),
    }
    serialized = canonical(result)
    check_identity(serialized, EXECUTABLE_LEDGER_IDENTITY, label="sealed G executable ledger")
    return result


def bash_expanded_executable_arrays(
    qualifier: bytes,
    *,
    cwd: Path,
) -> dict[str, list[str]]:
    require(b"\r" not in qualifier and qualifier.endswith(b"\n"), "qualifier newline contract differs")
    try:
        text = qualifier.decode("ascii", errors="strict")
    except UnicodeDecodeError as exc:
        raise ValidationError("qualifier is not ASCII") from exc
    blocks = [
        extract_shell_array_block(text, "PROCESS_CLASSES"),
        extract_shell_array_block(text, "PROCESS_PATTERNS"),
        extract_shell_array_block(text, "FOCUSED_TESTS"),
    ]
    script = "\n".join(
        [
            "set -euo pipefail",
            *blocks,
            "emit_array() {",
            '  local label="$1"; shift',
            '  printf \'%s\\0%s\\0\' "${label}" "$#"',
            '  (( $# == 0 )) || printf \'%s\\0\' "$@"',
            "}",
            'emit_array PROCESS_CLASSES "${PROCESS_CLASSES[@]}"',
            'emit_array PROCESS_PATTERNS "${PROCESS_PATTERNS[@]}"',
            'emit_array FOCUSED_TESTS "${FOCUSED_TESTS[@]}"',
            "",
        ]
    )
    fields = run_pinned_bash(script, label="executable-array expansion", cwd=cwd).split(b"\0")
    require(fields and fields[-1] == b"", "Git Bash array expansion framing differs")
    fields.pop()
    result: dict[str, list[str]] = {}
    cursor = 0
    for expected_label in ("PROCESS_CLASSES", "PROCESS_PATTERNS", "FOCUSED_TESTS"):
        require(cursor + 2 <= len(fields), "Git Bash array expansion is truncated")
        try:
            label = fields[cursor].decode("ascii", errors="strict")
            count_text = fields[cursor + 1].decode("ascii", errors="strict")
        except UnicodeDecodeError as exc:
            raise ValidationError("Git Bash array expansion is not ASCII") from exc
        cursor += 2
        require(
            label == expected_label and re.fullmatch(r"[1-9][0-9]*", count_text) is not None,
            "Git Bash array expansion label/count differs",
        )
        count = int(count_text)
        require(cursor + count <= len(fields), "Git Bash array expansion member framing differs")
        try:
            values = [field.decode("ascii", errors="strict") for field in fields[cursor : cursor + count]]
        except UnicodeDecodeError as exc:
            raise ValidationError("Git Bash array member is not ASCII") from exc
        cursor += count
        result[expected_label] = values
    require(cursor == len(fields), "Git Bash array expansion has trailing fields")
    return result


def focused_result_consumer(qualifier: bytes) -> tuple[int, bytes]:
    marker = b'RESULT_JSON={"errors":0,"failures":0,"skipped":0,"tests":'
    matches = re.findall(re.escape(marker) + rb"([1-9][0-9]*)}", qualifier)
    require(len(matches) == 1, "qualifier focused-result count cardinality differs")
    count = int(matches[0])
    fragment = (
        b'[[ "$(tail -n 1 -- "${LOGS}/junit-verify.stdout")" == \\\n'
        + b"  'RESULT_JSON={\"errors\":0,\"failures\":0,\"skipped\":0,\"tests\":"
        + str(count).encode("ascii")
        + b"}' ]] \\\n  || die 'focused JUnit is not exactly "
        + str(count).encode("ascii")
        + b"/"
        + str(count).encode("ascii")
        + b" all-pass'"
    )
    require(qualifier.count(fragment) == 1, "qualifier focused-result consumer differs")
    return count, fragment


def compare_executable_ledger(
    observed: dict[str, list[str]],
    expected: dict[str, object],
    focused_count: int,
) -> None:
    entries = expected["process_patterns"]
    require(isinstance(entries, list), "internal sealed process-pattern ledger differs")
    require(observed.get("PROCESS_CLASSES") == expected["process_classes"], "Bash-expanded process classes differ")
    require(
        observed.get("PROCESS_PATTERNS") == [entry["pattern"] for entry in entries],
        "Bash-expanded process patterns differ",
    )
    require(observed.get("FOCUSED_TESTS") == expected["focused_tests"], "Bash-expanded focused tests differ")
    require(focused_count == expected["focused_test_count"], "focused-result consumer count differs")


def validate_executable_ledger(
    qualifier: bytes,
    *,
    gate: Any,
    cwd: Path,
) -> dict[str, object]:
    expected = expected_executable_ledger(gate)
    observed = bash_expanded_executable_arrays(qualifier, cwd=cwd)
    focused_count, focused_fragment = focused_result_consumer(qualifier)
    text = qualifier.decode("ascii", errors="strict")
    consumers = (
        'for index in "${!PROCESS_PATTERNS[@]}"; do',
        'if [[ "${args}" =~ ${PROCESS_PATTERNS[index]} ]]; then',
        'relevant+=("${PROCESS_CLASSES[index]}|${line}")',
        'for relative in "${FOCUSED_TESTS[@]}"; do pytest_argv+=("${REPO}/${relative}"); done',
    )
    positions: list[int] = []
    for fragment in consumers:
        require(text.count(fragment) == 1, f"qualifier executable-ledger consumer differs: {fragment}")
        positions.append(text.index(fragment))
    require(positions == sorted(positions) and len(set(positions)) == 4, "executable-ledger consumer order differs")
    compare_executable_ledger(observed, expected, focused_count)

    classes = list(observed["PROCESS_CLASSES"])
    patterns = list(observed["PROCESS_PATTERNS"])
    focused = list(observed["FOCUSED_TESTS"])
    rejected: list[str] = []

    def reject_candidate(
        label: str,
        candidate_classes: list[str],
        candidate_patterns: list[str],
        candidate_focused: list[str],
        candidate_count: int = focused_count,
    ) -> None:
        candidate = {
            "PROCESS_CLASSES": candidate_classes,
            "PROCESS_PATTERNS": candidate_patterns,
            "FOCUSED_TESTS": candidate_focused,
        }
        try:
            compare_executable_ledger(candidate, expected, candidate_count)
        except ValidationError:
            rejected.append(label)
        else:
            fail(f"executable-ledger mutation was accepted: {label}")

    old_patterns = list(patterns)
    for index in range(6):
        separator = old_patterns[index].rfind(".")
        require(separator >= 0, f"sealed filename pattern lacks separator: {index}")
        mutated = list(patterns)
        mutated[index] = mutated[index][:separator] + "[.]" + mutated[index][separator + 1 :]
        reject_candidate(f"old-escaped-pattern-{index}", classes, mutated, focused)
        old_patterns[index] = mutated[index]
    reject_candidate("aggregate-frozen-v2-patterns", classes, old_patterns, focused)
    reordered_classes, reordered_patterns = list(classes), list(patterns)
    reordered_classes[0], reordered_classes[1] = reordered_classes[1], reordered_classes[0]
    reordered_patterns[0], reordered_patterns[1] = reordered_patterns[1], reordered_patterns[0]
    reject_candidate("process-reordered", reordered_classes, reordered_patterns, focused)
    reject_candidate("process-missing", classes[:-1], patterns[:-1], focused)
    reject_candidate("process-extra", [*classes, "extra"], [*patterns, "extra"], focused)
    duplicate_classes, duplicate_patterns = list(classes), list(patterns)
    duplicate_classes[-1], duplicate_patterns[-1] = classes[0], patterns[0]
    reject_candidate("process-duplicate", duplicate_classes, duplicate_patterns, focused)
    misaligned = list(patterns)
    misaligned[0], misaligned[1] = misaligned[1], misaligned[0]
    reject_candidate("class-pattern-misaligned", classes, misaligned, focused)
    mutated_classes = list(classes)
    mutated_classes[0] += "-mutated"
    reject_candidate("process-class-mutated", mutated_classes, patterns, focused)
    reordered_focused = list(focused)
    reordered_focused[0], reordered_focused[1] = reordered_focused[1], reordered_focused[0]
    reject_candidate("focused-reordered", classes, patterns, reordered_focused)
    reject_candidate("focused-missing", classes, patterns, focused[:-1])
    reject_candidate("focused-extra", classes, patterns, [*focused, "tests/extra.py"])
    duplicate_focused = list(focused)
    duplicate_focused[-1] = focused[0]
    reject_candidate("focused-duplicate", classes, patterns, duplicate_focused)
    mutated_fragment = focused_fragment.replace(b"667", b"666")
    require(mutated_fragment != focused_fragment, "focused-result mutation was ineffective")
    mutated_count, _ = focused_result_consumer(qualifier.replace(focused_fragment, mutated_fragment, 1))
    reject_candidate("focused-result-count-mutated", classes, patterns, focused, mutated_count)
    require(len(rejected) == 18 and len(set(rejected)) == 18, "executable-ledger negative count differs")

    pattern_entries = expected["process_patterns"]
    require(isinstance(pattern_entries, list), "internal pattern entries differ")
    new_patterns = [entry["pattern"] for entry in pattern_entries[:6]]
    old_witnesses: list[str] = []
    canonical_names: list[str] = []
    widened_names: list[str] = []
    for pattern in new_patterns:
        separator = pattern.rfind(".")
        require(separator >= 0, "widening witness pattern lacks separator")
        old = pattern[:separator] + "[.]" + pattern[separator + 1 :]
        require(old.replace("[.]", ".", 1) == pattern, "widening witness relation differs")
        old_witnesses.append(old)
        canonical_names.append(pattern)
        widened_names.append(pattern[:separator] + "X" + pattern[separator + 1 :])

    def shell_array(name: str, values: list[str]) -> str:
        return f"{name}=(" + " ".join(shlex.quote(value) for value in values) + ")"

    witness_script = "\n".join(
        [
            "set -euo pipefail",
            shell_array("new_patterns", new_patterns),
            shell_array("old_patterns", old_witnesses),
            shell_array("canonical_names", canonical_names),
            shell_array("widened_names", widened_names),
            'for index in "${!new_patterns[@]}"; do',
            '  [[ "${canonical_names[index]}" =~ ${new_patterns[index]} ]] || exit 51',
            '  [[ "${canonical_names[index]}" =~ ${old_patterns[index]} ]] || exit 52',
            '  [[ "${widened_names[index]}" =~ ${new_patterns[index]} ]] || exit 53',
            '  [[ ! "${widened_names[index]}" =~ ${old_patterns[index]} ]] || exit 54',
            "done",
            "printf '%s\\n' conservative-widening-witness-pass",
            "",
        ]
    )
    require(
        run_pinned_bash(witness_script, label="conservative-widening witnesses", cwd=cwd)
        == b"conservative-widening-witness-pass\n",
        "Git Bash conservative-widening witness output differs",
    )
    actual = {
        "focused_test_count": focused_count,
        "focused_tests": focused,
        "process_classes": classes,
        "process_patterns": [
            {"class": class_name, "pattern": pattern}
            for class_name, pattern in zip(classes, patterns, strict=True)
        ],
    }
    serialized = canonical(actual)
    check_identity(serialized, EXECUTABLE_LEDGER_IDENTITY, label="Bash-expanded executable ledger")
    return {
        "actual_bash_expansion": "exact-three-declaration-blocks-expanded-by-pinned-git-bash",
        "combined_ledger": {"bytes": len(serialized), "sha256": sha256(serialized)},
        "focused_module_count": len(focused),
        "focused_test_result_count": focused_count,
        "negative_classes_rejected": sorted(rejected),
        "negative_count": len(rejected),
        "process_pattern_count": len(patterns),
        "status": "exact-ordered-executable-ledger-parity-passed",
    }


def qualifier_assignment(text: str, prefix: str) -> str:
    matches = [line for line in text.splitlines() if line.startswith(prefix)]
    require(len(matches) == 1, f"qualifier assignment cardinality differs: {prefix}")
    return matches[0]


def expected_bindpath() -> tuple[str, list[tuple[str, str]]]:
    sources = [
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
    value = ",".join(f"{path}:{path}:ro" for _role, path in sources)
    check_identity(value.encode("ascii"), BINDPATH_IDENTITY, label="expected bindpath")
    return value, sources


def bash_expanded_bindpath(qualifier: bytes, *, cwd: Path) -> str:
    require(b"\r" not in qualifier and qualifier.endswith(b"\n"), "qualifier newline contract differs")
    try:
        text = qualifier.decode("ascii", errors="strict")
    except UnicodeDecodeError as exc:
        raise ValidationError("qualifier is not ASCII") from exc
    literal_prefixes = (
        "readonly SDK_DIRECTORY=",
        "readonly RUN001_CLAIM=",
        "readonly RUN002_CLAIM=",
        "readonly QUALIFICATION_NAMESPACE=",
        "readonly RUN001_ARCHIVE_NAME=",
        "readonly ATTEMPT004_CLOSURE_NAME=",
        "readonly ATTEMPT004_VERIFIER_NAME=",
        "readonly ATTEMPT004_ARCHIVE_NAME=",
    )
    derived_prefixes = (
        "readonly RUN001_ARCHIVE=",
        "readonly ATTEMPT004_CLOSURE=",
        "readonly ATTEMPT004_VERIFIER=",
        "readonly ATTEMPT004_ARCHIVE=",
        "readonly CS_PYTHON_BINDPATH=",
    )
    lines = [qualifier_assignment(text, prefix) for prefix in (*literal_prefixes, *derived_prefixes)]
    require(
        all(re.fullmatch(r"readonly [A-Z0-9_]+=(?:'[^']*'|\"[^\"]*\")", line) for line in lines),
        "selected qualifier assignment escaped the inert shell grammar",
    )
    script = "\n".join(
        [
            "set -euo pipefail",
            *lines[: len(literal_prefixes)],
            'NAMESPACE="${QUALIFICATION_NAMESPACE}"',
            "readonly NAMESPACE",
            *lines[len(literal_prefixes) :],
            "printf '%s\\n' \"${CS_PYTHON_BINDPATH}\"",
            "",
        ]
    )
    output = run_pinned_bash(script, label="bindpath expansion", cwd=cwd)
    expected, _sources = expected_bindpath()
    require(output == expected.encode("ascii") + b"\n", "actual Bash-expanded bindpath differs")
    actual = output[:-1].decode("ascii", errors="strict")
    require("\\" not in actual, "actual Bash-expanded bindpath contains a platform separator")
    return actual


def validate_bindpath_regression(
    qualifier: bytes,
    artifact_tools_payload: bytes,
    *,
    cwd: Path,
) -> dict[str, object]:
    check_identity(artifact_tools_payload, ARTIFACT_TOOLS_IDENTITY, label="packaged artifact tools")
    tools = load_module_from_blob(
        "_run003_postflight_artifact_tools_v2",
        artifact_tools_payload,
        "package:payload/scripts/run003_q_artifact_tools_v2r2.py",
    )
    require(
        tools.QUALIFICATION_NAMESPACE == QUALIFICATION_NAMESPACE
        and tools.CONTROL_PATH.as_posix() == CONTROL_PATH
        and tools.CONTROL_PAYLOAD == CONTROL_PAYLOAD,
        "packaged artifact-tools v2 protocol constants differ",
    )
    actual = bash_expanded_bindpath(qualifier, cwd=cwd)
    ledger = guarded_offline_call(
        lambda: tools.bindpath_ledger(actual),
        label="artifact_tools.bindpath_ledger positive",
    )
    expected, sources = expected_bindpath()
    require(actual == expected, "bindpath independent construction differs")
    require(
        ledger
        == {
            "entries": [
                {"destination": path, "mode": "ro", "role": role, "source": path}
                for role, path in sources
            ],
            "entry_count": 7,
            "host_home_root_bind_present": False,
            "status": "explicit-apptainer-bindpath-verified",
        },
        "positive bindpath ledger differs",
    )
    entries = actual.split(",")
    require(len(entries) == 7, "bindpath entry count differs")
    rejected_modes: list[int] = []
    for index in range(7):
        mutated = list(entries)
        require(mutated[index].endswith(":ro"), f"bindpath entry lacks ro mode: {index}")
        mutated[index] = mutated[index][:-3] + ":rw"
        try:
            guarded_offline_call(
                lambda value=",".join(mutated): tools.bindpath_ledger(value),
                label=f"artifact_tools.bindpath_ledger mode mutation {index}",
            )
        except tools.ArtifactError:
            rejected_modes.append(index)
        else:
            fail(f"bindpath mode mutation was accepted: {index}")
    old_buggy = list(entries)
    for index in (0, 3, 4, 5):
        basename = old_buggy[index].split(":", 1)[0].rsplit("/", 1)[1]
        old_path = f"/home/ubuntu/{basename}"
        old_buggy[index] = f"{old_path}:{old_path}:ro"
    reordered = list(entries)
    reordered[0], reordered[1] = reordered[1], reordered[0]
    source_path, _destination, mode = entries[0].split(":")
    negatives = {
        "duplicate": ",".join([*entries[:-1], entries[0]]),
        "extra-host-home-root": actual + ",/home/ubuntu:/home/ubuntu:ro",
        "missing": ",".join(entries[:-1]),
        "namespace-v1": actual.replace("ee74a8e959cc-v3", "ee74a8e959cc-v1"),
        "non-ro": actual.replace(":ro", ":rw", 1),
        "old-buggy-host-evidence-paths": ",".join(old_buggy),
        "reordered": ",".join(reordered),
        "source-destination-mismatch": ",".join(
            [f"{source_path}:/home/ubuntu/mismatched-destination:{mode}", *entries[1:]]
        ),
    }
    rejected_classes: list[str] = []
    for label, value in negatives.items():
        require(value != actual, f"bindpath negative mutation was ineffective: {label}")
        try:
            guarded_offline_call(
                lambda candidate=value: tools.bindpath_ledger(candidate),
                label=f"artifact_tools.bindpath_ledger {label}",
            )
        except tools.ArtifactError:
            rejected_classes.append(label)
        else:
            fail(f"bindpath negative mutation was accepted: {label}")
    require(rejected_modes == list(range(7)), "bindpath per-entry mutation rejection differs")
    require(len(rejected_classes) == 8, "bindpath negative-class rejection count differs")
    return {
        "bindpath_bytes": len(actual.encode("ascii")),
        "bindpath_sha256": sha256(actual.encode("ascii")),
        "entry_count": len(entries),
        "ledger": ledger,
        "negative_classes_rejected": sorted(rejected_classes),
        "per_entry_mode_mutations_rejected": rejected_modes,
        "shell_expansion": "exact-qualifier-assignment-evaluated-by-pinned-git-bash",
        "status": "exact-positive-parity-and-seven-independent-mutations-passed",
    }


def validate_exact_qualifier_delta(
    transport_dir: Path,
    candidate: bytes,
) -> dict[str, object]:
    frozen_v2_dir = (transport_dir.parent / FROZEN_V2_DIRECTORY_NAME).resolve(strict=True)
    require(
        frozen_v2_dir == EXPECTED_WORKSPACE_ROOT / FROZEN_V2_DIRECTORY_NAME
        and not frozen_v2_dir.is_symlink()
        and stat.S_ISDIR(frozen_v2_dir.lstat().st_mode),
        "frozen v2 transport directory identity differs",
    )
    frozen_v2r1_dir = (transport_dir.parent / FROZEN_V2R1_DIRECTORY_NAME).resolve(
        strict=True
    )
    require(
        frozen_v2r1_dir == EXPECTED_PRIOR_V2R1_DIR
        and not frozen_v2r1_dir.is_symlink()
        and stat.S_ISDIR(frozen_v2r1_dir.lstat().st_mode),
        "frozen v2r1 transport directory identity differs",
    )
    frozen_v2 = stable_file(
        frozen_v2_dir / "run003_q_qualify_v2.sh",
        label="frozen v2 qualifier",
    )
    frozen_v2r1 = stable_file(
        frozen_v2r1_dir / "run003_q_qualify_v2.sh",
        label="frozen v2r1 qualifier",
    )
    check_identity(frozen_v2, FROZEN_V2_QUALIFIER_IDENTITY, label="frozen v2 qualifier")
    check_identity(
        frozen_v2r1,
        FROZEN_V2R1_QUALIFIER_IDENTITY,
        label="frozen v2r1 qualifier",
    )
    process_pattern_replacements = (
        (b"  'commands_m4_sparse_multicast_run003[.]sh'\n", b"  'commands_m4_sparse_multicast_run003.sh'\n", 1),
        (b"  'commands_m4_sparse_multicast_run002[.]sh'\n", b"  'commands_m4_sparse_multicast_run002.sh'\n", 1),
        (b"  'commands_m4_sparse_multicast[.]sh'\n", b"  'commands_m4_sparse_multicast.sh'\n", 1),
        (b"  'm4_run003_activation_gate[.]py'\n", b"  'm4_run003_activation_gate.py'\n", 1),
        (b"  'm4_run002_activation_gate[.]py'\n", b"  'm4_run002_activation_gate.py'\n", 1),
        (b"  'run_m4_sparse_multicast[.]py'\n", b"  'run_m4_sparse_multicast.py'\n", 1),
    )
    expected_v2r1 = frozen_v2
    for old, new, count in process_pattern_replacements:
        require(
            expected_v2r1.count(old) == count,
            "historical qualifier six-line replacement cardinality differs",
        )
        expected_v2r1 = expected_v2r1.replace(old, new)
    require(
        frozen_v2r1 == expected_v2r1,
        "frozen v2r1 qualifier exceeds its exact six-line correction",
    )
    v2r2_replacements = (
        (
            b"/home/ubuntu/waferqeq-run003-preactivation-ee74a8e959cc-v2",
            b"/home/ubuntu/waferqeq-run003-preactivation-ee74a8e959cc-v3",
            2,
        ),
        (
            b"/home/ubuntu/waferqeq-run003-unbound-control-f388c71ceaf0.txt",
            b"/home/ubuntu/waferqeq-run003-unbound-control-c0242b3cd40e.txt",
            1,
        ),
        (b"run003_q_artifact_tools_v2.py", b"run003_q_artifact_tools_v2r2.py", 3),
        (b"run003_q_record_builder_v2.py", b"run003_q_record_builder_v2r2.py", 1),
        (b"run003_q_container_probe_v2.py", b"run003_q_container_probe_v2r2.py", 3),
        (b"run003-q-ee74a8e959cc-v2", b"run003-q-ee74a8e959cc-v3", 1),
    )
    expected_candidate = frozen_v2r1
    for old, new, count in v2r2_replacements:
        require(
            expected_candidate.count(old) == count,
            "v2r2 qualifier namespace/name replacement cardinality differs",
        )
        expected_candidate = expected_candidate.replace(old, new)
    require(
        candidate == expected_candidate,
        "v2r2 qualifier exceeds exact namespace/control/name substitutions",
    )
    check_identity(candidate, QUALIFIER_IDENTITY, label="v2r2 qualifier")
    return {
        "candidate": {"bytes": len(candidate), "sha256": sha256(candidate)},
        "frozen_v2": {"bytes": len(frozen_v2), "sha256": sha256(frozen_v2)},
        "frozen_v2r1": {"bytes": len(frozen_v2r1), "sha256": sha256(frozen_v2r1)},
        "historical_process_pattern_replacement_count": len(process_pattern_replacements),
        "v2r2_namespace_name_replacement_classes": len(v2r2_replacements),
        "status": "historical-six-line-and-exact-v2r2-mechanical-deltas-passed",
    }


def validate_probe_delta_payloads(frozen: bytes, candidate: bytes) -> dict[str, str]:
    removals = (
        b'        "USER": "ubuntu",\n',
        b'        "LOGNAME": "ubuntu",\n',
    )
    expected = frozen
    for removal in removals:
        require(frozen.count(removal) == 1, "frozen probe environment-line cardinality differs")
        expected = expected.replace(removal, b"", 1)
    require(candidate == expected, "v2r2 probe differs beyond exact USER/LOGNAME line deletion")
    try:
        tree = ast.parse(candidate, filename="run003_q_container_probe_v2r2.py")
    except SyntaxError as exc:
        raise ValidationError("v2r2 container probe does not parse") from exc
    assignments = [
        node
        for node in ast.walk(tree)
        if isinstance(node, ast.Assign)
        and any(
            isinstance(target, ast.Name) and target.id == "expected_environment"
            for target in node.targets
        )
    ]
    require(
        len(assignments) == 1 and isinstance(assignments[0].value, ast.Dict),
        "v2r2 expected_environment assignment topology differs",
    )
    observed: dict[str, str] = {}
    for key, value in zip(
        assignments[0].value.keys,
        assignments[0].value.values,
        strict=True,
    ):
        require(
            isinstance(key, ast.Constant)
            and type(key.value) is str
            and isinstance(value, ast.Constant)
            and type(value.value) is str
            and key.value not in observed,
            "v2r2 expected_environment is not an exact string dictionary",
        )
        observed[key.value] = value.value
    expected_environment = {
        "HOME": "/home/ubuntu",
        "PYTHONDONTWRITEBYTECODE": "1",
        "PYTHONNOUSERSITE": "1",
        "PYTEST_DISABLE_PLUGIN_AUTOLOAD": "1",
    }
    require(observed == expected_environment, "v2r2 retained environment checks differ")
    return observed


def validate_exact_probe_delta(
    transport_dir: Path,
    candidate: bytes,
) -> dict[str, object]:
    frozen_path = EXPECTED_PRIOR_V2R1_DIR / "run003_q_container_probe_v2.py"
    frozen = stable_file(frozen_path, label="frozen v2r1 container probe")
    check_identity(
        frozen,
        FROZEN_V2R1_CONTAINER_PROBE_IDENTITY,
        label="frozen v2r1 container probe",
    )
    check_identity(candidate, CONTAINER_PROBE_IDENTITY, label="v2r2 container probe")
    retained = validate_probe_delta_payloads(frozen, candidate)
    require(
        transport_dir == EXPECTED_TRANSPORT_DIR,
        "probe-delta transport directory differs",
    )
    return {
        "candidate": {"bytes": len(candidate), "sha256": sha256(candidate)},
        "frozen_v2r1": {"bytes": len(frozen), "sha256": sha256(frozen)},
        "removed_environment_requirements": ["USER", "LOGNAME"],
        "retained_environment": retained,
        "status": "exact-two-line-probe-only-semantic-correction-passed",
    }


def validate_exact_support_deltas(
    transport_dir: Path,
    *,
    artifact_tools: bytes,
    record_builder: bytes,
) -> dict[str, object]:
    frozen_tools = stable_file(
        EXPECTED_PRIOR_V2R1_DIR / "run003_q_artifact_tools_v2.py",
        label="frozen v2r1 artifact tools",
    )
    check_identity(
        frozen_tools,
        FROZEN_V2R1_ARTIFACT_TOOLS_IDENTITY,
        label="frozen v2r1 artifact tools",
    )
    replacements = (
        (
            b'QUALIFICATION_NAMESPACE = "/home/ubuntu/waferqeq-run003-preactivation-ee74a8e959cc-v2"',
            b'QUALIFICATION_NAMESPACE = "/home/ubuntu/waferqeq-run003-preactivation-ee74a8e959cc-v3"',
        ),
        (
            b'CONTROL_PATH = Path("/home/ubuntu/waferqeq-run003-unbound-control-f388c71ceaf0.txt")',
            b'CONTROL_PATH = Path("/home/ubuntu/waferqeq-run003-unbound-control-c0242b3cd40e.txt")',
        ),
        (
            b'CONTROL_PAYLOAD = b"waferqeq-run003-contained-home-control-f388c71ceaf0-v2\\n"',
            b'CONTROL_PAYLOAD = b"waferqeq-run003-contained-home-control-c0242b3cd40e-v3\\n"',
        ),
    )
    expected_tools = frozen_tools
    for old, new in replacements:
        require(expected_tools.count(old) == 1, "artifact-tools delta cardinality differs")
        expected_tools = expected_tools.replace(old, new, 1)
    require(artifact_tools == expected_tools, "artifact tools exceed exact v3 path substitutions")
    frozen_builder = stable_file(
        EXPECTED_PRIOR_V2R1_DIR / "run003_q_record_builder_v2.py",
        label="frozen v2r1 record builder",
    )
    require(record_builder == frozen_builder, "v2r2 record builder differs from frozen v2r1")
    require(transport_dir == EXPECTED_TRANSPORT_DIR, "support-delta transport directory differs")
    return {
        "artifact_tools_replacement_count": len(replacements),
        "record_builder_byte_identical": True,
        "status": "exact-support-mechanical-deltas-passed",
    }


def validate_transport_regressions(
    transport_dir: Path,
    package_files: dict[str, bytes],
    *,
    gate: Any,
) -> dict[str, object]:
    qualifier = package_files["payload/scripts/run003_q_qualify_v2r2.sh"]
    artifact_tools = package_files["payload/scripts/run003_q_artifact_tools_v2r2.py"]
    container_probe = package_files["payload/scripts/run003_q_container_probe_v2r2.py"]
    record_builder = package_files["payload/scripts/run003_q_record_builder_v2r2.py"]
    local_qualifier = stable_file(transport_dir / "run003_q_qualify_v2r2.sh", label="local v2r2 qualifier")
    local_tools = stable_file(transport_dir / "run003_q_artifact_tools_v2r2.py", label="local v2r2 artifact tools")
    local_probe = stable_file(transport_dir / "run003_q_container_probe_v2r2.py", label="local v2r2 container probe")
    local_builder = stable_file(transport_dir / "run003_q_record_builder_v2r2.py", label="local v2r2 record builder")
    require(qualifier == local_qualifier, "package/local v2r2 qualifier differs")
    require(artifact_tools == local_tools, "package/local v2r2 artifact tools differs")
    require(container_probe == local_probe, "package/local v2r2 container probe differs")
    require(record_builder == local_builder, "package/local v2r2 record builder differs")
    support: dict[str, dict[str, object]] = {}
    for name, identity in (
        ("offline_run003_q_core_audit_v2r2.py", CORE_AUDIT_IDENTITY),
        ("offline_run003_q_bindpath_regression_v2r2.py", BINDPATH_REGRESSION_IDENTITY),
        ("offline_run003_q_container_env_delta_regression_v2r2.py", CONTAINER_ENV_REGRESSION_IDENTITY),
        ("offline_run003_q_shell_ledger_regression_v2r2.py", SHELL_LEDGER_REGRESSION_IDENTITY),
    ):
        payload = stable_file(transport_dir / name, label=f"frozen transport support {name}")
        check_identity(payload, identity, label=f"frozen transport support {name}")
        support[name] = {"bytes": len(payload), "sha256": sha256(payload)}
    delta = validate_exact_qualifier_delta(transport_dir, qualifier)
    probe_delta = validate_exact_probe_delta(transport_dir, container_probe)
    support_delta = validate_exact_support_deltas(
        transport_dir,
        artifact_tools=artifact_tools,
        record_builder=record_builder,
    )
    executable = validate_executable_ledger(qualifier, gate=gate, cwd=transport_dir)
    bindpath = validate_bindpath_regression(qualifier, artifact_tools, cwd=transport_dir)
    return {
        "bindpath": bindpath,
        "exact_qualifier_delta": delta,
        "exact_probe_delta": probe_delta,
        "exact_support_deltas": support_delta,
        "executable_ledger": executable,
        "frozen_support": support,
        "network_used": False,
        "status": "v2r2-real-bash-regressions-and-exact-delta-passed",
    }


def validate_prelaunch(
    repo: Path,
    transport_dir: Path,
    *,
    require_outputs_absent: bool = True,
) -> dict[str, object]:
    repo = repo.resolve(strict=True)
    transport_dir = transport_dir.resolve(strict=True)
    require(
        transport_dir == EXPECTED_TRANSPORT_DIR,
        "prelaunch transport is not the exact frozen v2r2 directory",
    )
    frozen_inventory = validate_transport_inventory(
        transport_dir,
        outputs="absent" if require_outputs_absent else "present",
    )
    source = prepare_source(repo)
    git = source["git"]
    require(git.text("rev-parse", "HEAD^{commit}") == GOVERNANCE_COMMIT, "prelaunch HEAD is not G")
    require(git.text("branch", "--show-current") == BRANCH, "prelaunch branch differs")
    require(
        git.text("status", "--porcelain=v1", "--untracked-files=all") == "",
        "prelaunch tracked repository is not clean",
    )
    require(dt.datetime.now(dt.timezone.utc).date().isoformat() == ACTIVATION_DATE, "prelaunch UTC date differs")

    launcher_path = transport_dir / "run003_q_launch_once_v2r2.final.py"
    driver_path = transport_dir / "run003_q_one_connection_driver_v2r2.materialized.sh"
    package_path = transport_dir / "wafer-qeq-run003-q-package-ee74a8e959cc-v2r2.tar"
    bundle_path = transport_dir / "wafer-qeq-run003-governance-ee74a8e959cc-v2r2.bundle"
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
        ('DRIVER = HERE / "run003_q_one_connection_driver_v2r2.materialized.sh"', 1),
        ('PACKAGE = HERE / "wafer-qeq-run003-q-package-ee74a8e959cc-v2r2.tar"', 1),
        ('KNOWN_HOSTS = HERE / "run003_q_known_hosts_v2r2"', 1),
        ('PRIOR_CAPTURE = HERE / "run003_q_launch_capture_attempt-v1.preserved-v2r2.json"', 1),
        ('PRIOR_V2_CAPTURE = HERE / "run003_q_launch_capture_attempt-v2r1.preserved-v2r2.json"', 1),
        ('PRIOR_V2_INTENT = HERE / "run003_q_launch_intent_attempt-v2r1.preserved-v2r2.json"', 1),
        ('PRIOR_V2_DIAGNOSTIC = HERE / "run003_q_v2r1_failure_diagnostic_capture_v1.preserved-v2r2.json"', 1),
        ('INTENT = HERE / "run003_q_launch_intent_v2r2.json"', 1),
        ('CAPTURE = HERE / "run003_q_launch_capture_v2r2.json"', 1),
        ('RETRIEVED_Q = HERE / "m4_sparse_multicast_run003_preactivation_v1.retrieved-v2r2.json"', 1),
        ('RETRIEVED_RAW = HERE / "m4-run003-preactivation-raw-evidence-v1.retrieved-v2r2.tar.gz"', 1),
        ('"prior_attempt_capture": prior_capture_identity', 1),
        ('"prior_attempt_v2r1_capture": prior_v2_capture_identity', 1),
        ('"prior_attempt_v2r1_diagnostic": prior_v2_diagnostic_identity', 1),
        ('"prior_attempt_v2r1_intent": prior_v2_intent_identity', 1),
        ('"driver": driver_identity', 1),
        ('"known_hosts": known_hosts_identity', 1),
        ('"package": package_identity', 1),
        ('"pem": pem_identity', 1),
        ('"ssh_executable": ssh_identity', 1),
        ('with path.open("xb") as output:', 1),
        ('if path.exists() or path.is_symlink():', 1),
        ('os.fsync(output.fileno())', 1),
        ('publish(INTENT, intent)', 1),
        ('for output in (INTENT, CAPTURE, RETRIEVED_Q, RETRIEVED_RAW):', 1),
    ):
        require(launcher_text.count(required) == count, f"launcher v2 invariant differs: {required}")
    audit_branch = launcher_text.index('if args.mode == "Audit":')
    intent_build = launcher_text.index("intent = canonical(", audit_branch)
    intent_validate = launcher_text.index(
        "validate_launch_intent(intent, identities=identities, created_utc=started_utc)",
        intent_build,
    )
    intent_publish = launcher_text.index("publish(INTENT, intent)", intent_validate)
    intent_readonly = launcher_text.index("os.chmod(INTENT, stat.S_IREAD)", intent_publish)
    popen = launcher_text.index("process = subprocess.Popen(", intent_readonly)
    require(
        audit_branch
        < intent_build
        < intent_validate
        < intent_publish
        < intent_readonly
        < popen,
        "launcher Audit/intent-validation/intent-claim/Popen order differs",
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
        package_files["payload/scripts/run003_q_qualify_v2r2.sh"],
        gate=source["gate"],
    )
    transport_regressions = validate_transport_regressions(
        transport_dir,
        package_files,
        gate=source["gate"],
    )
    require(package_files["payload/governance.bundle"] == bundle, "package/standalone bundle differs")
    bundle_summary = validate_bundle(bundle_path, package_files["payload/governance.bundle"], git)

    known_hosts = stable_file(transport_dir / "run003_q_known_hosts_v2r2", label="pinned known-hosts")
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
    prior_v2r1_failure = validate_preserved_attempt_v2r1(transport_dir)
    if require_outputs_absent:
        for name in (
            "run003_q_launch_intent_v2r2.json",
            "run003_q_launch_capture_v2r2.json",
            "m4_sparse_multicast_run003_preactivation_v1.retrieved-v2r2.json",
            "m4-run003-preactivation-raw-evidence-v1.retrieved-v2r2.tar.gz",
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
        "preserved_attempt_v2r1_failure": prior_v2r1_failure,
        "frozen_transport_inputs": frozen_inventory,
        "transport_regressions": transport_regressions,
        "status": "run003-q-independent-prelaunch-go",
    }


def validate_all(repo: Path, capture_path: Path, q_path: Path, raw_path: Path) -> dict[str, object]:
    repo = repo.resolve(strict=True)
    capture_path = capture_path.resolve(strict=True)
    q_path = q_path.resolve(strict=True)
    raw_path = raw_path.resolve(strict=True)
    transport_dir = capture_path.parent
    require(
        transport_dir == EXPECTED_TRANSPORT_DIR,
        "postflight transport is not the exact frozen v2r2 directory",
    )
    frozen_inventory = validate_transport_inventory(transport_dir, outputs="present")
    require(
        capture_path == transport_dir / "run003_q_launch_capture_v2r2.json",
        "v2r2 capture filename differs",
    )
    require(
        q_path == transport_dir / "m4_sparse_multicast_run003_preactivation_v1.retrieved-v2r2.json",
        "retrieved Q filename differs",
    )
    require(
        raw_path == transport_dir / "m4-run003-preactivation-raw-evidence-v1.retrieved-v2r2.tar.gz",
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
    intent_path = transport_dir / "run003_q_launch_intent_v2r2.json"
    intent, intent_payload = validate_launch_intent(
        intent_path,
        capture=capture,
        identities=launch_inputs["identities"],
    )
    launcher_payload = stable_file(
        transport_dir / "run003_q_launch_once_v2r2.final.py",
        label="final immutable v2r2 launcher",
    )
    check_identity(launcher_payload, FINAL_LAUNCHER_IDENTITY, label="final immutable v2r2 launcher")
    require(
        not ((transport_dir / "run003_q_launch_once_v2r2.final.py").lstat().st_mode & stat.S_IWUSR),
        "final v2r2 launcher is not read-only",
    )
    prior_failure = validate_preserved_attempt_v1(transport_dir)
    prior_v2r1_failure = validate_preserved_attempt_v2r1(transport_dir)
    package_files, package_manifest = inspect_package(
        launch_inputs["package"],
        raw_package_manifest=raw_member(data, "records/package-manifest.json"),
        source=source,
    )
    process_patterns = validate_process_pattern_binding(
        package_files["payload/scripts/run003_q_qualify_v2r2.sh"],
        gate=source["gate"],
    )
    transport_regressions = validate_transport_regressions(
        transport_dir,
        package_files,
        gate=source["gate"],
    )
    bundle_path = transport_dir / "wafer-qeq-run003-governance-ee74a8e959cc-v2r2.bundle"
    bundle_summary = validate_bundle(
        bundle_path,
        package_files["payload/governance.bundle"],
        source["git"],
    )

    gate = source["gate"]
    receipt = build_synthetic_receipt(gate, source["inactive"])
    guarded_offline_call(
        lambda: gate._validate_qualification(
            q,
            receipt=receipt,
            inactive=source["inactive"],
            expected_inputs=source["expected_inputs"],
        ),
        label="gate._validate_qualification",
    )
    cross = validate_raw_cross_bindings(
        data,
        raw_manifest=raw_manifest,
        q_payload=q_payload,
        q=q,
        source=source,
        package_manifest=package_manifest,
        package_files=package_files,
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
        "frozen_transport_inputs": frozen_inventory,
        "preserved_attempt_v1_failure": prior_failure,
        "preserved_attempt_v2r1_failure": prior_v2r1_failure,
        "process_patterns": process_patterns,
        "transport_regressions": transport_regressions,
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
        prior_transport_dir == EXPECTED_PRIOR_V1_DIR,
        "prior attempt-v1 transport directory path differs",
    )
    require(
        capture_path
        in {
            prior_transport_dir / "run003_q_launch_capture_v1.json",
            EXPECTED_TRANSPORT_DIR
            / "run003_q_launch_capture_attempt-v1.preserved-v2r2.json",
        },
        "prior attempt-v1 capture path differs",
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
        transport_dir == EXPECTED_TRANSPORT_DIR,
        "v2r2 transport directory path differs",
    )
    prior_transport_dir = (transport_dir.parent / "run003-q-ee74a8e9-offline-v1").resolve(
        strict=True
    )
    require(
        prior_transport_dir == EXPECTED_PRIOR_V1_DIR,
        "preserved attempt-v1 source directory path differs",
    )
    preserved_capture_path = transport_dir / "run003_q_launch_capture_attempt-v1.preserved-v2r2.json"
    closure_path = transport_dir / "run003_q_attempt-v1_failure_closure_v2r2.json"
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
                "path": "run003_q_launch_capture_attempt-v1.preserved.json",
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


def validate_v2r1_diagnostic_payload(payload: bytes) -> dict[str, object]:
    """Re-derive the mislabeled diagnostic's actual LF framing and USER failure."""

    try:
        payload.decode("ascii", errors="strict")
    except UnicodeDecodeError as exc:
        raise ValidationError("v2r1 diagnostic outer document is not ASCII") from exc
    value = parse_json(
        payload,
        label="preserved v2r1 diagnostic capture",
        canonical_required=False,
    )
    require(
        set(value)
        == {
            "connection_attempts",
            "connection_processes_started",
            "ended_utc",
            "endpoint",
            "exit_code",
            "remote_scope",
            "retry_performed",
            "schema",
            "started_utc",
            "status",
            "stderr",
            "stdout",
            "timed_out",
            "version",
        },
        "v2r1 diagnostic topology differs",
    )
    require(
        value.get("schema")
        == "waferqeq.m4-run003-q-v2r1-failure-diagnostic-capture.v1"
        and type(value.get("version")) is int
        and value["version"] == 1
        and value.get("status") == "read-only-diagnostic-retrieval-failed"
        and value.get("endpoint") == "ubuntu@13.60.31.131",
        "v2r1 diagnostic schema/status/endpoint differs",
    )
    require(
        type(value.get("connection_processes_started")) is int
        and value["connection_processes_started"] == 1
        and type(value.get("connection_attempts")) is int
        and value["connection_attempts"] == 1
        and value.get("retry_performed") is False
        and value.get("timed_out") is False
        and type(value.get("exit_code")) is int
        and value["exit_code"] == 0,
        "v2r1 diagnostic connection/exit facts differ",
    )
    require(
        value.get("started_utc") == "2026-09-03T20:01:16Z"
        and value.get("ended_utc") == "2026-09-03T20:01:18Z"
        and (
            parse_z(value["ended_utc"], label="v2r1 diagnostic end")
            - parse_z(value["started_utc"], label="v2r1 diagnostic start")
        ).total_seconds()
        == 2,
        "v2r1 diagnostic exact time window differs",
    )
    require(
        exact_json_equal(
            value.get("remote_scope"),
            {
                "namespace": "/home/ubuntu/waferqeq-run003-preactivation-ee74a8e959cc-v2",
                "wrapper_compiler_tests_simulator_runtime_science_authorized": False,
                "writes_authorized": False,
            },
        ),
        "v2r1 diagnostic read-only remote scope differs",
    )
    stdout_record = value.get("stdout")
    stderr_record = value.get("stderr")
    require(
        type(stdout_record) is dict
        and set(stdout_record) == {"base64", "bytes", "framing_valid", "sha256"}
        and stdout_record.get("framing_valid") is False,
        "v2r1 diagnostic raw framing-label defect differs",
    )
    require(
        type(stderr_record) is dict
        and set(stderr_record) == {"base64", "bytes", "sha256"},
        "v2r1 diagnostic stderr record topology differs",
    )
    stdout_identity = {
        "base64": stdout_record.get("base64"),
        "bytes": stdout_record.get("bytes"),
        "sha256": stdout_record.get("sha256"),
    }
    stdout = decode_capture_stream(stdout_identity, label="v2r1 diagnostic stdout")
    stderr = decode_capture_stream(stderr_record, label="v2r1 diagnostic stderr")
    require(
        len(stdout) == 1722
        and sha256(stdout)
        == "00672e4554db2e302e1bb43e78f38f887f625714c5230fac020239c437d67d2e"
        and stderr == b"",
        "v2r1 diagnostic outer streams differ",
    )
    require(b"\r" not in stdout and stdout.endswith(b"\n"), "v2r1 diagnostic stdout is not LF-only")
    framed = stdout.splitlines(keepends=True)
    require(
        len(framed) == 9 and all(line.endswith(b"\n") for line in framed),
        "v2r1 diagnostic LF line framing differs",
    )
    lines = [line[:-1] for line in framed]
    require(
        lines[0] == b"RUN003_V2R1_DIAG_BEGIN"
        and lines[1] == b"NAMESPACE|4096,700,ubuntu,ubuntu,4"
        and lines[2]
        == (
            b"PACKAGE|37386240,400,ubuntu,ubuntu,1|"
            b"09da8c05a64d82df0e8b2b1d918254454ad53997f662aa3c46bdede884a6cd50"
        )
        and lines[6] == b"RECORD|container-mount.json|ABSENT"
        and lines[7] == b"RECORD|qualified-output-probe.json|ABSENT"
        and lines[8] == b"RUN003_V2R1_DIAG_END",
        "v2r1 diagnostic fixed frame lines differ",
    )

    def diagnostic_log(
        line: bytes,
        *,
        name: bytes,
        metadata: bytes,
        expected_sha: bytes,
    ) -> bytes:
        parts = line.split(b"|")
        require(
            len(parts) == 5
            and parts[0] == b"LOG"
            and parts[1] == name
            and parts[2] == metadata
            and parts[3] == expected_sha,
            f"v2r1 diagnostic nested log framing differs: {name!r}",
        )
        try:
            nested = base64.b64decode(parts[4], validate=True)
        except (ValueError, binascii.Error) as exc:
            raise ValidationError("v2r1 diagnostic nested base64 is invalid") from exc
        expected_bytes = int(metadata.split(b",", 1)[0])
        require(
            len(nested) == expected_bytes and sha256(nested).encode("ascii") == expected_sha,
            f"v2r1 diagnostic nested log identity differs: {name!r}",
        )
        return nested

    nested_stdout = diagnostic_log(
        lines[3],
        name=b"container-probe.stdout",
        metadata=b"0,600,ubuntu,ubuntu,1",
        expected_sha=sha256(b"").encode("ascii"),
    )
    nested_stderr = diagnostic_log(
        lines[4],
        name=b"container-probe.stderr",
        metadata=b"830,600,ubuntu,ubuntu,1",
        expected_sha=b"a6207b866a60ad6e9c47291f4adacb03848af365be4127a4dc90bcb33e218f3b",
    )
    nested_exit = diagnostic_log(
        lines[5],
        name=b"container-probe.exit-status",
        metadata=b"2,600,ubuntu,ubuntu,1",
        expected_sha=b"4355a46b19d348dc2f57c046f8ef63d4538ebb936000f3c9ee954a27460dd865",
    )
    expected_traceback = (
        b"\x1b[34m[INFO]\x1b[0m === Calling container-hosted python ===\n"
        b"\x1b[34m[INFO]\x1b[0m Using SIF: /home/ubuntu/software/cerebras/sdk/cs_sdk/"
        b"sdk-cbcore-2.10.0-sdk-202604101435-4586d3f0d8.sif\n"
        b"Traceback (most recent call last):\n"
        b'  File "/home/ubuntu/waferqeq-run003-preactivation-ee74a8e959cc-v2/repo/'
        b'tmp/run003-q-ee74a8e959cc-v2/launch/run003_q_container_probe_v2.py", '
        b"line 344, in <module>\n"
        b"    main()\n"
        b'  File "/home/ubuntu/waferqeq-run003-preactivation-ee74a8e959cc-v2/repo/'
        b'tmp/run003-q-ee74a8e959cc-v2/launch/run003_q_container_probe_v2.py", '
        b"line 198, in main\n"
        b'    fail(f"container environment differs: {name}")\n'
        b'  File "/home/ubuntu/waferqeq-run003-preactivation-ee74a8e959cc-v2/repo/'
        b'tmp/run003-q-ee74a8e959cc-v2/launch/run003_q_container_probe_v2.py", '
        b"line 31, in fail\n"
        b"    raise ProbeError(message)\n"
        b"ProbeError: container environment differs: USER\n"
    )
    require(nested_stdout == b"", "v2r1 diagnostic nested stdout is not empty")
    require(nested_stderr == expected_traceback, "v2r1 diagnostic exact USER traceback differs")
    require(nested_exit == b"1\n", "v2r1 diagnostic nested exit status differs")
    return {
        "actual_framing": "exact-nine-line-LF-frame",
        "nested_exit_status": 1,
        "nested_stderr": {"bytes": len(nested_stderr), "sha256": sha256(nested_stderr)},
        "raw_framing_valid_label": False,
        "raw_status": value["status"],
        "terminal_exception": "ProbeError: container environment differs: USER",
    }


def validate_v2r1_failure_capture_payload(
    payload: bytes,
    *,
    prior_dir: Path,
) -> tuple[dict[str, Any], dict[str, Any]]:
    capture = parse_json(payload, label="preserved v2r1 launch capture")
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
    require(set(capture) == expected_keys, "preserved v2r1 capture topology differs")
    require(
        capture.get("schema") == CAPTURE_SCHEMA
        and type(capture.get("version")) is int
        and capture["version"] == 1
        and capture.get("status") == "ssh-completed-failure",
        "preserved v2r1 capture schema/status differs",
    )
    require(
        type(capture.get("connection_processes_started")) is int
        and capture["connection_processes_started"] == 1
        and capture.get("retry_performed") is False
        and capture.get("timed_out") is False
        and type(capture.get("exit_code")) is int
        and capture["exit_code"] == 2
        and type(capture.get("local_timeout_seconds")) is int
        and capture["local_timeout_seconds"] == 3660
        and type(capture.get("remote_timeout_seconds")) is int
        and capture["remote_timeout_seconds"] == 3600,
        "preserved v2r1 capture transport facts differ",
    )
    require(
        capture.get("started_utc") == "2026-09-03T19:44:13Z"
        and capture.get("ended_utc") == "2026-09-03T19:44:36Z"
        and (
            parse_z(capture["ended_utc"], label="v2r1 capture end")
            - parse_z(capture["started_utc"], label="v2r1 capture start")
        ).total_seconds()
        == 23,
        "preserved v2r1 capture exact time window differs",
    )
    require(
        exact_json_equal(
            capture.get("argv"),
            expected_ssh_argv(prior_dir, known_hosts_name="run003_q_known_hosts_v2r1"),
        ),
        "preserved v2r1 capture SSH argv differs",
    )
    require(
        exact_json_equal(
            capture.get("transport_scope"),
            {
                "compiler_authorized": False,
                "physical_wse3_authorized": False,
                "run003_claim_authorized": False,
                "run003_results_root_authorized": False,
            },
        ),
        "preserved v2r1 capture scope differs",
    )
    stdout = decode_capture_stream(capture.get("stdout"), label="preserved v2r1 stdout")
    stderr = decode_capture_stream(capture.get("stderr"), label="preserved v2r1 stderr")
    expected_error = b"RUN003_Q_QUALIFICATION_ERROR: container-probe exited 1; expected 0\n"
    require(stdout == b"" and stderr == expected_error, "preserved v2r1 exact failure streams differ")
    require(
        exact_json_equal(
            capture.get("terminal_evidence"),
            {
                "errors": [
                    "q frame count differs: 0",
                    "raw frame count differs: 0",
                    "remote stderr is nonempty",
                ],
                "q": None,
                "raw": None,
                "raw_manifest": None,
            },
        ),
        "preserved v2r1 terminal evidence differs",
    )
    identities = capture.get("input_identities")
    require(
        type(identities) is dict
        and set(identities)
        == {"driver", "known_hosts", "package", "pem", "prior_attempt_capture", "ssh_executable"},
        "preserved v2r1 input identity roles differ",
    )
    driver_path = prior_dir / "run003_q_one_connection_driver_v2r1.materialized.sh"
    package_path = prior_dir / "wafer-qeq-run003-q-package-ee74a8e959cc-v2r1.tar"
    known_hosts_path = prior_dir / "run003_q_known_hosts_v2r1"
    prior_capture_path = prior_dir / "run003_q_launch_capture_attempt-v1.preserved.json"
    pem_path = Path(r"C:\Users\eyupa\Desktop\crbrs.pem")
    ssh_path = Path(r"C:\Windows\System32\OpenSSH\ssh.exe")
    local = {
        "driver": stable_file(driver_path, label="frozen v2r1 driver"),
        "package": stable_file(package_path, label="frozen v2r1 package"),
        "known_hosts": stable_file(known_hosts_path, label="frozen v2r1 known-hosts"),
        "prior_attempt_capture": stable_file(
            prior_capture_path,
            label="frozen v2r1 preserved-v1 capture",
        ),
        "pem": stable_file(pem_path, label="v2r1-bound PEM"),
        "ssh_executable": stable_file(
            ssh_path,
            label="v2r1-bound OpenSSH",
            expected_nlink=2,
        ),
    }
    expected_records = {
        "driver": (driver_path, PRIOR_V2R1_DRIVER_IDENTITY, 1),
        "package": (package_path, PRIOR_V2R1_PACKAGE_IDENTITY, 1),
        "known_hosts": (known_hosts_path, (94, KNOWN_HOSTS_SHA256), 1),
        "prior_attempt_capture": (prior_capture_path, PRESERVED_V1_CAPTURE_IDENTITY, 1),
        "pem": (pem_path, (1674, PEM_SHA256), 1),
        "ssh_executable": (ssh_path, (1255424, SSH_SHA256), 2),
    }
    for role, (path, identity, nlink) in expected_records.items():
        check_identity(local[role], identity, label=f"v2r1-bound {role}")
        validate_identity_record(
            identities[role],
            label=f"preserved v2r1 {role}",
            expected_path=path,
            payload=local[role],
            expected_bytes=identity[0],
            expected_sha=identity[1],
            expected_nlink=nlink,
        )
    stdin = capture.get("stdin")
    require(
        exact_json_equal(
            stdin,
            {
                "bytes": PRIOR_V2R1_DRIVER_IDENTITY[0],
                "remote_full_consumption_proven": False,
                "sha256": PRIOR_V2R1_DRIVER_IDENTITY[1],
                "submitted_via_single_communicate": True,
            },
        ),
        "preserved v2r1 stdin/driver binding differs",
    )
    return capture, identities


def validate_preserved_attempt_v2r1(transport_dir: Path) -> dict[str, object]:
    transport_dir = transport_dir.resolve(strict=True)
    require(transport_dir == EXPECTED_TRANSPORT_DIR, "v2r2 transport directory path differs")
    prior_dir = EXPECTED_PRIOR_V2R1_DIR.resolve(strict=True)
    require(prior_dir == EXPECTED_PRIOR_V2R1_DIR, "v2r1 predecessor path differs")
    paths = {
        "capture": transport_dir / "run003_q_launch_capture_attempt-v2r1.preserved-v2r2.json",
        "intent": transport_dir / "run003_q_launch_intent_attempt-v2r1.preserved-v2r2.json",
        "diagnostic": transport_dir
        / "run003_q_v2r1_failure_diagnostic_capture_v1.preserved-v2r2.json",
    }
    originals = {
        "capture": prior_dir / "run003_q_launch_capture_v2r1.json",
        "intent": prior_dir / "run003_q_launch_intent_v2r1.json",
        "diagnostic": EXPECTED_V2R1_DIAGNOSTIC_PATH,
    }
    identities_expected = {
        "capture": PRESERVED_V2R1_CAPTURE_IDENTITY,
        "intent": PRESERVED_V2R1_INTENT_IDENTITY,
        "diagnostic": PRESERVED_V2R1_DIAGNOSTIC_IDENTITY,
    }
    payloads: dict[str, bytes] = {}
    for role in ("capture", "intent", "diagnostic"):
        preserved = stable_file(paths[role], label=f"preserved v2r1 {role}")
        original = stable_file(originals[role], label=f"original v2r1 {role}")
        check_identity(preserved, identities_expected[role], label=f"preserved v2r1 {role}")
        check_identity(original, identities_expected[role], label=f"original v2r1 {role}")
        require(preserved == original, f"preserved/original v2r1 {role} differs")
        require(
            not (paths[role].lstat().st_mode & stat.S_IWUSR),
            f"preserved v2r1 artifact is not read-only: {paths[role].name}",
        )
        payloads[role] = preserved
    capture, identities = validate_v2r1_failure_capture_payload(
        payloads["capture"],
        prior_dir=prior_dir,
    )
    intent = validate_launch_intent_payload(
        payloads["intent"],
        capture=capture,
        identities=identities,
    )
    diagnostic = validate_v2r1_diagnostic_payload(payloads["diagnostic"])
    launcher = stable_file(
        prior_dir / "run003_q_launch_once_v2r1.final.py",
        label="frozen v2r1 final launcher",
    )
    check_identity(
        launcher,
        PRIOR_V2R1_FINAL_LAUNCHER_IDENTITY,
        label="frozen v2r1 final launcher",
    )
    for name in (
        "m4_sparse_multicast_run003_preactivation_v1.retrieved-v2r1.json",
        "m4-run003-preactivation-raw-evidence-v1.retrieved-v2r1.tar.gz",
    ):
        path = prior_dir / name
        require(not path.exists() and not path.is_symlink(), f"unexpected v2r1 output exists: {name}")
    return {
        "capture": {"bytes": len(payloads["capture"]), "sha256": sha256(payloads["capture"])},
        "diagnostic": diagnostic,
        "intent": {
            "bytes": len(payloads["intent"]),
            "created_utc": intent["created_utc"],
            "sha256": sha256(payloads["intent"]),
        },
        "network_connection_processes_consumed": 1,
        "q_retrieved": False,
        "raw_evidence_retrieved": False,
        "retry_performed": False,
        "status": "attempt-v2r1-failure-intent-capture-diagnostic-preserved",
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

    rejected(
        lambda: validate_identity_record(
            {
                "bytes": 1,
                "nlink": True,
                "path": "C:\\frozen\\identity",
                "sha256": sha256(b"x"),
            },
            label="boolean-nlink self-test",
            expected_path=Path("C:\\frozen\\identity"),
            payload=b"x",
            expected_bytes=1,
            expected_sha=sha256(b"x"),
            expected_nlink=1,
        ),
        "boolean identity link count",
    )

    def synthetic_raw_archive(
        *,
        extra_member: bool = False,
        failure_only_census_log: bool = False,
        boolean_manifest_version: bool = False,
        boolean_ledger_bytes: bool = False,
        tar_format: int = tarfile.USTAR_FORMAT,
        hidden_pax_header: bool = False,
    ) -> bytes:
        relatives = set(EXPECTED_RAW_RELATIVES)
        if extra_member:
            relatives.add("logs/unexpected.stdout")
        if failure_only_census_log:
            relatives.add("logs/pre-census.relevant")
        payloads = {
            relative: b"0\n" if relative.endswith(".exit-status") else b""
            for relative in relatives
        }
        ledger = [
            {
                "bytes": len(payloads[relative]),
                "mode": "0400",
                "path": f"{RAW_PREFIX}/{relative}",
                "sha256": sha256(payloads[relative]),
            }
            for relative in sorted(relatives)
        ]
        if boolean_ledger_bytes:
            target = next(
                row
                for row in ledger
                if row["path"] == f"{RAW_PREFIX}/logs/bash-syntax.stderr"
            )
            target["bytes"] = False
        manifest_payload = canonical(
            {
                "governance_commit": GOVERNANCE_COMMIT,
                "members": ledger,
                "observations": {},
                "schema": RAW_SCHEMA,
                "status": "complete-compiler-free-qualification-evidence",
                "version": True if boolean_manifest_version else 1,
            }
        )
        buffer = io.BytesIO()
        with gzip.GzipFile(
            fileobj=buffer,
            mode="wb",
            filename="",
            mtime=0,
        ) as compressed:
            with tarfile.open(fileobj=compressed, mode="w", format=tar_format) as archive:
                for index, (name, payload) in enumerate(
                    [
                        (f"{RAW_PREFIX}/evidence-manifest.json", manifest_payload),
                        *[
                            (f"{RAW_PREFIX}/{relative}", payloads[relative])
                            for relative in sorted(relatives)
                        ],
                    ]
                ):
                    member = tarfile.TarInfo(name)
                    member.size = len(payload)
                    member.mode = 0o400
                    member.uid = 0
                    member.gid = 0
                    member.mtime = 0
                    member.uname = ""
                    member.gname = ""
                    if hidden_pax_header and index == 1:
                        member.pax_headers = {"comment": "undeclared-hidden-header"}
                    archive.addfile(member, io.BytesIO(payload))
        return buffer.getvalue()

    def synthetic_gzip(payload: bytes) -> bytes:
        buffer = io.BytesIO()
        with gzip.GzipFile(
            fileobj=buffer,
            mode="wb",
            filename="",
            mtime=0,
        ) as compressed:
            compressed.write(payload)
        return buffer.getvalue()

    synthetic_raw = synthetic_raw_archive()
    _, _, _, synthetic_summary = read_raw_archive(synthetic_raw)
    require(
        synthetic_summary["members"] == len(EXPECTED_RAW_RELATIVES) + 1,
        "exact raw inventory positive self-test failed",
    )
    rejected(
        lambda: read_raw_archive(synthetic_raw_archive(extra_member=True)),
        "raw extra member",
    )
    rejected(
        lambda: read_raw_archive(
            synthetic_raw_archive(failure_only_census_log=True)
        ),
        "raw failure-only census log on success path",
    )
    rejected(
        lambda: read_raw_archive(synthetic_raw + b"UNDECLARED-BYTES"),
        "raw trailing bytes after gzip member",
    )
    rejected(
        lambda: read_raw_archive(synthetic_raw + synthetic_raw),
        "raw concatenated gzip member",
    )
    synthetic_tar = strict_single_gzip(
        synthetic_raw,
        label="synthetic raw positive self-test",
    )
    rejected(
        lambda: read_raw_archive(synthetic_gzip(synthetic_tar + (b"X" * 512))),
        "raw hidden bytes after USTAR end",
    )
    rejected(
        lambda: read_raw_archive(
            synthetic_raw_archive(tar_format=tarfile.GNU_FORMAT)
        ),
        "raw GNU-format archive",
    )
    rejected(
        lambda: read_raw_archive(
            synthetic_raw_archive(
                tar_format=tarfile.PAX_FORMAT,
                hidden_pax_header=True,
            )
        ),
        "raw hidden PAX header",
    )
    rejected(
        lambda: read_raw_archive(
            synthetic_raw_archive(boolean_manifest_version=True)
        ),
        "raw boolean manifest version",
    )
    rejected(
        lambda: read_raw_archive(
            synthetic_raw_archive(boolean_ledger_bytes=True)
        ),
        "raw boolean ledger byte count",
    )
    rejected(
        lambda: decode_capture_stream(
            {
                "base64": "",
                "bytes": False,
                "sha256": sha256(b""),
            },
            label="boolean-byte-count self-test",
        ),
        "capture-stream boolean byte count",
    )
    rejected(
        lambda: require(
            exact_json_equal(
                {"flag": 0, "version": True},
                {"flag": False, "version": 1},
            ),
            "recursive exact-JSON comparison accepted bool/int aliases",
        ),
        "recursive bool/int aliases",
    )

    def synthetic_mount_record(
        mount_point: str,
        *,
        mount_options: str = "ro,relatime",
    ) -> dict[str, Any]:
        raw_line = (
            f"1 2 0:1 / {mount_point} {mount_options} - bind /source {mount_options}"
        )
        return {
            "filesystem_type": "bind",
            "major_minor": "0:1",
            "mount_id": 1,
            "mount_options": mount_options.split(","),
            "mount_point": mount_point,
            "mount_source": "/source",
            "optional_fields": [],
            "parent_id": 2,
            "raw_line": raw_line,
            "raw_line_sha256": sha256(raw_line.encode("utf-8")),
            "root": "/",
            "super_options": mount_options.split(","),
        }

    exact_mount_point = f"{QUALIFICATION_NAMESPACE}/exact-mount"
    validate_mountinfo_record(
        synthetic_mount_record(exact_mount_point),
        label="exact mount positive self-test",
        expected_mount_point=exact_mount_point,
    )
    rejected(
        lambda: validate_mountinfo_record(
            synthetic_mount_record(f"/wrong-prefix{exact_mount_point}"),
            label="wrong-prefix mount self-test",
            expected_mount_point=exact_mount_point,
        ),
        "raw-line-consistent wrong-prefix mount target",
    )
    mismatched_mount_field = synthetic_mount_record(exact_mount_point)
    mismatched_mount_field["mount_point"] = f"{QUALIFICATION_NAMESPACE}/other"
    rejected(
        lambda: validate_mountinfo_record(
            mismatched_mount_field,
            label="decoded-field mismatch self-test",
            expected_mount_point=exact_mount_point,
        ),
        "mount decoded field/raw-line mismatch",
    )
    mismatched_mount_hash = synthetic_mount_record(exact_mount_point)
    mismatched_mount_hash["raw_line_sha256"] = "0" * 64
    rejected(
        lambda: validate_mountinfo_record(
            mismatched_mount_hash,
            label="raw-line hash mismatch self-test",
            expected_mount_point=exact_mount_point,
        ),
        "mount raw-line hash mismatch",
    )
    rejected(
        lambda: validate_mountinfo_record(
            synthetic_mount_record(
                f"/wrong-prefix{QUALIFICATION_NAMESPACE}/repo",
                mount_options="rw,relatime",
            ),
            label="repository wrong-prefix self-test",
            expected_mount_point=f"{QUALIFICATION_NAMESPACE}/repo",
        ),
        "repository wrong-prefix mount target",
    )
    boolean_mount_id = synthetic_mount_record(exact_mount_point)
    boolean_mount_id["mount_id"] = True
    rejected(
        lambda: validate_mountinfo_record(
            boolean_mount_id,
            label="boolean mount ID self-test",
            expected_mount_point=exact_mount_point,
        ),
        "boolean mount ID",
    )

    wrapper_relative = "experiments/example-wrapper.sh"
    wrapper_binding = {
        "bytes": 1,
        "path": wrapper_relative,
        "sha256": "0" * 64,
    }
    wrapper_record = {
        "argv": [
            "/usr/bin/bash",
            "-n",
            f"{QUALIFICATION_NAMESPACE}/repo/{wrapper_relative}",
        ],
        "exit_status": 0,
        "status": "exact-run003-wrapper-bash-syntax-passed",
        "wrapper": wrapper_binding,
    }
    validate_wrapper_syntax_record(
        wrapper_record,
        wrapper_binding=wrapper_binding,
        wrapper_relative=wrapper_relative,
    )
    wrong_wrapper = copy.deepcopy(wrapper_record)
    wrong_wrapper["argv"][2] = f"/wrong-prefix/repo/{wrapper_relative}"
    rejected(
        lambda: validate_wrapper_syntax_record(
            wrong_wrapper,
            wrapper_binding=wrapper_binding,
            wrapper_relative=wrapper_relative,
        ),
        "wrapper wrong-prefix target",
    )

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

    v2r2_negative_labels: list[str] = []
    frozen_probe = stable_file(
        EXPECTED_PRIOR_V2R1_DIR / "run003_q_container_probe_v2.py",
        label="self-test frozen v2r1 probe",
    )
    candidate_probe = stable_file(
        EXPECTED_TRANSPORT_DIR / "run003_q_container_probe_v2r2.py",
        label="self-test v2r2 probe",
    )
    validate_probe_delta_payloads(frozen_probe, candidate_probe)
    insertion = b'        "HOME": "/home/ubuntu",\n'
    for environment_name in (b"USER", b"LOGNAME"):
        mutated_probe = candidate_probe.replace(
            insertion,
            insertion + b'        "' + environment_name + b'": "ubuntu",\n',
            1,
        )
        label = f"restore-{environment_name.decode('ascii').lower()}"
        rejected(
            lambda value=mutated_probe: validate_probe_delta_payloads(
                frozen_probe,
                value,
            ),
            label,
        )
        v2r2_negative_labels.append(label)
    for environment_name in (
        b"HOME",
        b"PYTHONDONTWRITEBYTECODE",
        b"PYTHONNOUSERSITE",
        b"PYTEST_DISABLE_PLUGIN_AUTOLOAD",
    ):
        line = next(
            candidate_line
            for candidate_line in candidate_probe.splitlines(keepends=True)
            if b'"' + environment_name + b'":' in candidate_line
        )
        mutated_probe = candidate_probe.replace(line, b"", 1)
        label = f"delete-retained-{environment_name.decode('ascii').lower()}"
        rejected(
            lambda value=mutated_probe: validate_probe_delta_payloads(
                frozen_probe,
                value,
            ),
            label,
        )
        v2r2_negative_labels.append(label)

    candidate_tools = stable_file(
        EXPECTED_TRANSPORT_DIR / "run003_q_artifact_tools_v2r2.py",
        label="self-test v2r2 artifact tools",
    )
    synthetic_package_files = {
        "payload/scripts/run003_q_artifact_tools_v2r2.py": candidate_tools,
        "payload/scripts/run003_q_container_probe_v2r2.py": candidate_probe,
    }
    synthetic_raw_launch = {
        f"{RAW_PREFIX}/launch/run003_q_artifact_tools_v2r2.py": candidate_tools,
        f"{RAW_PREFIX}/launch/run003_q_container_probe_v2r2.py": candidate_probe,
    }
    validate_raw_launch_bindings(
        synthetic_raw_launch,
        package_files=synthetic_package_files,
    )
    missing_launch = dict(synthetic_raw_launch)
    missing_launch.pop(f"{RAW_PREFIX}/launch/run003_q_artifact_tools_v2r2.py")
    rejected(
        lambda: validate_raw_launch_bindings(
            missing_launch,
            package_files=synthetic_package_files,
        ),
        "raw-launch-missing",
    )
    v2r2_negative_labels.append("raw-launch-missing")
    extra_launch = dict(synthetic_raw_launch)
    extra_launch[f"{RAW_PREFIX}/launch/unexpected.py"] = b""
    rejected(
        lambda: validate_raw_launch_bindings(
            extra_launch,
            package_files=synthetic_package_files,
        ),
        "raw-launch-extra",
    )
    v2r2_negative_labels.append("raw-launch-extra")
    substituted_launch = dict(synthetic_raw_launch)
    substituted_launch[
        f"{RAW_PREFIX}/launch/run003_q_container_probe_v2r2.py"
    ] = frozen_probe
    rejected(
        lambda: validate_raw_launch_bindings(
            substituted_launch,
            package_files=synthetic_package_files,
        ),
        "raw-launch-v2r1-substitution",
    )
    v2r2_negative_labels.append("raw-launch-v2r1-substitution")

    for label, prior_path, current_identity in (
        (
            "substitute-v2r1-package",
            EXPECTED_PRIOR_V2R1_DIR / "wafer-qeq-run003-q-package-ee74a8e959cc-v2r1.tar",
            PACKAGE_IDENTITY,
        ),
        (
            "substitute-v2r1-driver",
            EXPECTED_PRIOR_V2R1_DIR / "run003_q_one_connection_driver_v2r1.materialized.sh",
            DRIVER_IDENTITY,
        ),
        (
            "substitute-v2r1-launcher",
            EXPECTED_PRIOR_V2R1_DIR / "run003_q_launch_once_v2r1.final.py",
            FINAL_LAUNCHER_IDENTITY,
        ),
        (
            "substitute-v2r1-probe",
            EXPECTED_PRIOR_V2R1_DIR / "run003_q_container_probe_v2.py",
            CONTAINER_PROBE_IDENTITY,
        ),
    ):
        prior_payload = stable_file(prior_path, label=f"self-test {label}")
        rejected(
            lambda value=prior_payload, identity=current_identity, case=label: check_identity(
                value,
                identity,
                label=case,
            ),
            label,
        )
        v2r2_negative_labels.append(label)

    preserved_v2r1_capture = stable_file(
        EXPECTED_TRANSPORT_DIR
        / "run003_q_launch_capture_attempt-v2r1.preserved-v2r2.json",
        label="self-test preserved v2r1 capture",
    )
    actual_v2r1_capture, actual_v2r1_identities = validate_v2r1_failure_capture_payload(
        preserved_v2r1_capture,
        prior_dir=EXPECTED_PRIOR_V2R1_DIR,
    )
    corrupted_capture = bytearray(preserved_v2r1_capture)
    capture_offset = preserved_v2r1_capture.index(b"ssh-completed-failure")
    corrupted_capture[capture_offset] = ord("S")
    rejected(
        lambda: validate_v2r1_failure_capture_payload(
            bytes(corrupted_capture),
            prior_dir=EXPECTED_PRIOR_V2R1_DIR,
        ),
        "corrupt-v2r1-capture",
    )
    v2r2_negative_labels.append("corrupt-v2r1-capture")
    preserved_v2r1_intent = stable_file(
        EXPECTED_TRANSPORT_DIR
        / "run003_q_launch_intent_attempt-v2r1.preserved-v2r2.json",
        label="self-test preserved v2r1 intent",
    )
    corrupted_intent_value = parse_json(
        preserved_v2r1_intent,
        label="self-test preserved v2r1 intent",
    )
    corrupted_intent_value["retry_authorized"] = True
    rejected(
        lambda: validate_launch_intent_payload(
            canonical(corrupted_intent_value),
            capture=actual_v2r1_capture,
            identities=actual_v2r1_identities,
        ),
        "corrupt-v2r1-intent",
    )
    v2r2_negative_labels.append("corrupt-v2r1-intent")
    preserved_v2r1_diagnostic = stable_file(
        EXPECTED_TRANSPORT_DIR
        / "run003_q_v2r1_failure_diagnostic_capture_v1.preserved-v2r2.json",
        label="self-test preserved v2r1 diagnostic",
    )
    validate_v2r1_diagnostic_payload(preserved_v2r1_diagnostic)
    corrupted_diagnostic_value = parse_json(
        preserved_v2r1_diagnostic,
        label="self-test preserved v2r1 diagnostic",
        canonical_required=False,
    )
    corrupted_diagnostic_value["stdout"]["framing_valid"] = True
    rejected(
        lambda: validate_v2r1_diagnostic_payload(
            json.dumps(
                corrupted_diagnostic_value,
                sort_keys=True,
                separators=(",", ":"),
            ).encode("ascii")
            + b"\r\n"
        ),
        "corrupt-v2r1-diagnostic",
    )
    v2r2_negative_labels.append("corrupt-v2r1-diagnostic")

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
    rejected(
        lambda: load_module_from_blob(
            "_run003_postflight_file_write_self_test",
            b"open('forbidden-self-test-output', 'wb')\n",
            "file-write-self-test",
        ),
        "sealed import builtins file write",
    )
    rejected(
        lambda: load_module_from_blob(
            "_run003_postflight_path_write_self_test",
            b"from pathlib import Path\nPath('forbidden-self-test-output').write_text('x')\n",
            "path-write-self-test",
        ),
        "sealed import pathlib file write",
    )
    rejected(
        lambda: load_module_from_blob(
            "_run003_postflight_os_process_self_test",
            b"import os\nos.system('forbidden')\n",
            "os-process-self-test",
        ),
        "sealed import os process side effect",
    )
    rejected(
        lambda: load_module_from_blob(
            "_run003_postflight_file_import_self_test",
            (
                b"import importlib.util\n"
                b"importlib.util.spec_from_file_location('_unfrozen', 'forbidden.py')\n"
            ),
            "file-import-self-test",
        ),
        "sealed import unpinned file-backed dependency",
    )
    rejected(
        lambda: HardenedGit._require_read_only_arguments(("branch", "new-branch")),
        "Git branch mutation shape",
    )
    rejected(
        lambda: HardenedGit._require_read_only_arguments(
            ("show", "--output=forbidden", GOVERNANCE_COMMIT)
        ),
        "Git show output shape",
    )
    rejected(
        lambda: HardenedGit._require_read_only_arguments(
            ("bundle", "create", "C:\\forbidden.bundle")
        ),
        "Git bundle create shape",
    )
    memory_git = FrozenGitObjectView("0" * 40, {"safe/path": b"payload"})
    require(
        memory_git.data("show", f"{'0' * 40}:safe/path") == b"payload",
        "frozen Git object-view positive self-test failed",
    )
    rejected(
        lambda: memory_git.data("show", f"{'1' * 40}:safe/path"),
        "frozen Git object-view commit mutation",
    )
    return {
        "negative_cases": len(intent_mutations) + 31 + len(v2r2_negative_labels),
        "network_used": False,
        "status": "self-test-passed",
        "tests": len(intent_mutations) + 37 + len(v2r2_negative_labels),
        "v2r2_negative_cases": v2r2_negative_labels,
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
    parser.add_argument("--v2r1-failure", action="store_true")
    parser.add_argument("--transport-dir", type=Path)
    parser.add_argument("--self-test", action="store_true")
    args = parser.parse_args()
    if args.self_test:
        require(
            not any((args.repo_root, args.capture, args.q, args.raw, args.source_only, args.prelaunch, args.failure_capture, args.v2r1_failure, args.transport_dir)),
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
            and not args.failure_capture
            and not args.v2r1_failure,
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
            and not args.prelaunch
            and not args.v2r1_failure,
            "--failure-capture needs only --transport-dir and --capture",
        )
        result = validate_prior_v1_failure(args.transport_dir, args.capture)
    elif args.v2r1_failure:
        require(
            args.repo_root is None
            and args.transport_dir is not None
            and args.capture is None
            and args.q is None
            and args.raw is None
            and not args.source_only
            and not args.prelaunch
            and not args.failure_capture,
            "--v2r1-failure needs only --transport-dir",
        )
        result = validate_preserved_attempt_v2r1(args.transport_dir)
    elif args.source_only:
        require(
            args.repo_root is not None
            and args.capture is None
            and args.q is None
            and args.raw is None
            and args.transport_dir is None
            and not args.prelaunch
            and not args.failure_capture
            and not args.v2r1_failure,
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
            and not args.v2r1_failure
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
