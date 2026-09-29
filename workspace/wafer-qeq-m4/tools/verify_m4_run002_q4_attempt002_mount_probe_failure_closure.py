#!/usr/bin/env python3
"""Offline verifier for the exact Q4 attempt-002 mount-probe closure."""

from __future__ import annotations

import argparse
import hashlib
import json
import os
from pathlib import Path
import stat
import sys
from typing import Any, NoReturn


ROOT = Path(__file__).resolve().parents[1]
CLOSURE_RELATIVE = Path(
    "provenance/m4/m4_run002_q4_attempt002_mount_probe_failure_closure_v1.json"
)
EXPECTED_NAME = CLOSURE_RELATIVE.name
EXPECTED_BYTES = 26816
EXPECTED_SHA256 = "133b79012db7a67cc9118337514c05444961d5c63a802bc6c1077d0502e7df48"
EXPECTED_SCHEMA = "waferqeq.m4-run002-q4-attempt002-mount-probe-failure-closure-v1"
EXPECTED_STATUS = "consumed-terminal-compiler-free-mount-probe-failure"
EXPECTED_VERSION = 1
EXPECTED_GOVERNANCE_COMMIT = "3d3a78f4c6442e4e9c3479360d0d942b81941041"
EXPECTED_SOURCE_TREE = "f8d8171bd20cd5cce02a3b2f0a5220d91a86a4bf"
EMPTY_SHA256 = "e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855"
ZERO_STATUS_SHA256 = "9a271f2a916b0b6ee6cecb2426f0b3206ef074578be55d9bc94f6f3fe3ab86aa"
ONE_STATUS_SHA256 = "4355a46b19d348dc2f57c046f8ef63d4538ebb936000f3c9ee954a27460dd865"
ATTEMPT_ROOT = "/home/ubuntu/wafer-qeq-m4-g4r-3d3a78f4-q4-attempt-002"
EVIDENCE_ROOT = ATTEMPT_ROOT + "/results/m4-run002-q4-preactivation-3d3a78f4"
SCRATCH_ROOT = ATTEMPT_ROOT + "-scratch"
PACKAGE_ROOT = "/home/ubuntu/wafer-qeq-m4-q4-package-3d3a78f4-attempt-002"

EXPECTED_ATTEMPT = {
    "governance_commit": EXPECTED_GOVERNANCE_COMMIT,
    "identifier": "attempt-002",
    "qualification": "Q4",
    "source_branch": "agent/m4-sparse-multicast-v2",
    "source_tree": EXPECTED_SOURCE_TREE,
}
EXPECTED_AUTHORITY = {
    "compile_authorized": False,
    "fabric_simulator_execution_authorized": False,
    "materialization_authorized": False,
    "outcome_access_authorized": False,
    "physical_wse3_execution_authorized": False,
    "retained_timing_authorized": False,
    "run002_claim_creation_authorized": False,
    "run002_wrapper_execution_authorized": False,
}
EXPECTED_CLAIM_BOUNDARY = (
    "Compiler-free closure of the single consumed Q4 attempt-002 invocation. "
    "It records a controlled mount-probe errno-contract mismatch and retained "
    "filesystem observations. It is not a chemistry result, performance "
    "result, compilation result, simulator or Cerebras runtime result, timing "
    "result, run-002 claim, wrapper result, or physical WSE-3 observation."
)
EXPECTED_ERRNO_CONTRACT = {
    "external_archive_write_open_succeeded": False,
    "external_archive_write_performed": False,
    "frozen_expected_errno_name": "EROFS",
    "frozen_expected_errno_number": 30,
    "observed_errno_name": "EACCES",
    "observed_errno_number": 13,
    "write_rejection_observed": True,
}
EXPECTED_MOUNTINFO_CONTRACT = {
    "assessment": (
        "The frozen probe reaches the external-archive write-open only after "
        "its exact mountinfo checks. Reaching the retained errno diagnostic "
        "therefore establishes by frozen-control-flow inference that the "
        "external archive, run-001 claim, and SDK directory checks accepted ro "
        "and the repository-root check accepted rw."
    ),
    "control_flow_reached_write_open_after_mountinfo_checks": True,
    "external_archive_mount_mode": "ro",
    "raw_mountinfo_record_retained": False,
    "repository_root_mount_mode": "rw",
    "run001_claim_mount_mode": "ro",
    "sdk_directory_mount_mode": "ro",
    "source": (
        "frozen builder control flow plus retained terminal stderr; not a "
        "retained raw mountinfo record"
    ),
}
EXPECTED_ROOT_CAUSE = (
    "The external archive was correctly mounted read-only and was a mode-0400 "
    "file. Linux discretionary-access control rejected O_WRONLY with EACCES "
    "before the filesystem could return EROFS. The frozen probe admitted only "
    "EROFS, so it failed closed even though no write-open or write succeeded. "
    "The defect is the governance errno contract, not the read-only mount."
)
EXPECTED_PROGRAM_STDERR = (
    "ERROR: external archive write-open failed with errno 13, not EROFS\n"
)
EXPECTED_INVOCATION = {
    "argv": [
        "/usr/bin/env",
        "-i",
        "HOME=/home/ubuntu",
        "USER=ubuntu",
        "LOGNAME=ubuntu",
        "PATH=/usr/bin:/bin",
        "/usr/bin/bash",
        "--noprofile",
        "--norc",
        (PACKAGE_ROOT + "/m4-run002-q4-qualify-3d3a78f4-attempt-002-v2.sh"),
        (
            "/home/ubuntu/wafer-qeq-m4-q4-package-3d3a78f4/"
            "m4-run002-q4-build-3d3a78f4-v3.py"
        ),
        "c03096e53b5d5ba47fdde74793b6c98b413dff6829b3508e74c4b982f0b57665",
        "61877",
    ],
    "invocation_count": 1,
    "transport_host": "16.171.34.189",
}
EXPECTED_OBSERVATION = {
    "date_utc": "2026-08-17",
    "post_failure_process_census": {
        "command": "ps -ww -eo pid=,ppid=,args=",
        "observation_scope": (
            "Read-only point-in-time host process observation after the failed "
            "invocation; not a persisted census and not a global, historical, "
            "or future-state proof."
        ),
        "observed_timestamp_utc": "2026-08-17T13:26:02Z",
        "relevant_process_count": 0,
        "relevant_process_scope": (
            "Q4 qualifier, run-002 wrapper, compiler, Cerebras simulator/runtime, "
            "timing, and physical-WSE execution processes"
        ),
        "relevant_processes": [],
        "retained_as_remote_file": False,
    },
    "transport_hostname": "ip-172-31-47-234",
}


class ClosureVerificationError(ValueError):
    """Raised when the closure differs from the frozen contract."""


def _fail(message: str) -> NoReturn:
    raise ClosureVerificationError(message)


def _reject_duplicate_keys(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
    result: dict[str, Any] = {}
    for key, value in pairs:
        if key in result:
            _fail(f"duplicate JSON key: {key}")
        result[key] = value
    return result


def _reject_constant(value: str) -> NoReturn:
    _fail(f"non-finite JSON constant: {value}")


def _reject_float(value: str) -> NoReturn:
    _fail(f"floating-point JSON number is forbidden: {value}")


def _typed_equal(actual: Any, expected: Any) -> bool:
    if type(actual) is not type(expected):
        return False
    if isinstance(expected, dict):
        return set(actual) == set(expected) and all(
            _typed_equal(actual[key], value) for key, value in expected.items()
        )
    if isinstance(expected, list):
        return len(actual) == len(expected) and all(
            _typed_equal(left, right)
            for left, right in zip(actual, expected, strict=True)
        )
    return bool(actual == expected)


def _require_exact(actual: Any, expected: Any, label: str) -> None:
    if not _typed_equal(actual, expected):
        _fail(f"{label} differs")


def _require_keys(value: Any, keys: set[str], label: str) -> dict[str, Any]:
    if type(value) is not dict or set(value) != keys:
        _fail(f"{label} keys differ")
    return value


def strict_json_bytes(raw: bytes, label: str) -> dict[str, Any]:
    try:
        text = raw.decode("ascii")
        value = json.loads(
            text,
            object_pairs_hook=_reject_duplicate_keys,
            parse_constant=_reject_constant,
            parse_float=_reject_float,
        )
    except (UnicodeDecodeError, json.JSONDecodeError) as error:
        raise ClosureVerificationError(f"{label} is not strict ASCII JSON") from error
    if type(value) is not dict:
        _fail(f"{label} top level is not an object")
    canonical = (
        json.dumps(value, ensure_ascii=True, indent=2, sort_keys=True) + "\n"
    ).encode("ascii")
    if raw != canonical:
        _fail(f"{label} is not canonical sorted two-space JSON")
    return value


def _stable_read(path: Path) -> bytes:
    before = path.lstat()
    if stat.S_ISLNK(before.st_mode) or not stat.S_ISREG(before.st_mode):
        _fail("closure must be a regular non-symlink file")
    flags = os.O_RDONLY | getattr(os, "O_CLOEXEC", 0)
    flags |= getattr(os, "O_NOFOLLOW", 0)
    descriptor = os.open(path, flags)
    try:
        opened_before = os.fstat(descriptor)
        chunks: list[bytes] = []
        while True:
            chunk = os.read(descriptor, 1024 * 1024)
            if not chunk:
                break
            chunks.append(chunk)
        opened_after = os.fstat(descriptor)
    finally:
        os.close(descriptor)
    after = path.lstat()
    identities = {
        (before.st_dev, before.st_ino, before.st_size),
        (opened_before.st_dev, opened_before.st_ino, opened_before.st_size),
        (opened_after.st_dev, opened_after.st_ino, opened_after.st_size),
        (after.st_dev, after.st_ino, after.st_size),
    }
    if len(identities) != 1:
        _fail("closure identity or size changed during verification")
    if stat.S_ISLNK(after.st_mode) or not stat.S_ISREG(after.st_mode):
        _fail("closure type changed during verification")
    return b"".join(chunks)


def _directory(name: str) -> dict[str, Any]:
    return {
        "group": "ubuntu",
        "mode": "0700",
        "name": name,
        "owner": "ubuntu",
        "symlink": False,
        "type": "directory",
    }


def _retained_file(
    name: str,
    size: int,
    mode: str,
    digest: str,
    content: str | None = None,
) -> dict[str, Any]:
    result: dict[str, Any] = {
        "bytes": size,
        "group": "ubuntu",
        "mode": mode,
        "name": name,
        "owner": "ubuntu",
        "sha256": digest,
        "symlink": False,
        "type": "regular",
    }
    if content is not None:
        result["content_utf8"] = content
    return result


EXPECTED_PRE_CENSUS_CONTENT = (
    '{"observed_date_utc":"2026-08-17T13:24:06Z",'
    '"observation_scope":"Read-only point-in-time process-list observation '
    'on the authorized host; not a global or future-state proof.",'
    '"command":"ps -ww -eo pid=,ppid=,args=",'
    '"relevant_process_count":0,"relevant_processes":[]}\n'
)
EXPECTED_EVIDENCE_INVENTORY = [
    _directory("launch"),
    _retained_file(
        "launch/m4-run002-q4-build-3d3a78f4-v3.py",
        61877,
        "0400",
        "c03096e53b5d5ba47fdde74793b6c98b413dff6829b3508e74c4b982f0b57665",
    ),
    _directory("logs"),
    _retained_file(
        "logs/bash-syntax.exit-status",
        2,
        "0600",
        ZERO_STATUS_SHA256,
        "0\n",
    ),
    _retained_file("logs/bash-syntax.stderr", 0, "0600", EMPTY_SHA256, ""),
    _retained_file("logs/bash-syntax.stdout", 0, "0600", EMPTY_SHA256, ""),
    _retained_file(
        "logs/mount-probe.exit-status",
        2,
        "0600",
        ONE_STATUS_SHA256,
        "1\n",
    ),
    _retained_file(
        "logs/mount-probe.launcher-stderr",
        242,
        "0600",
        "abb25153dd973ea8e145c7d03f59b8f0a922d9f32d37aa673bca5188b3799cf6",
    ),
    _retained_file(
        "logs/mount-probe.stderr",
        67,
        "0600",
        "a2e9ae268cb9db3eb63088b49def02ae5c10afdaa344b0a74a089155c57468a5",
        EXPECTED_PROGRAM_STDERR,
    ),
    _retained_file("logs/mount-probe.stdout", 0, "0600", EMPTY_SHA256, ""),
    _directory("records"),
    _retained_file(
        "records/process-census-pre.json",
        267,
        "0600",
        "5f23553c97a064e95a53ce816897718d62b533ea16e2f9dea87465f16588108c",
        EXPECTED_PRE_CENSUS_CONTENT,
    ),
    _directory("tmp"),
    _retained_file(
        "tmp/g4-changes.actual",
        470,
        "0600",
        "dbfc5b1e96bb31597380b861208eb613c76c8b2d3bd596e6e7bfcaef27277294",
    ),
    _retained_file(
        "tmp/g4-changes.expected",
        470,
        "0600",
        "dbfc5b1e96bb31597380b861208eb613c76c8b2d3bd596e6e7bfcaef27277294",
    ),
    _retained_file(
        "tmp/g4r-changes.actual",
        244,
        "0600",
        "4e89a27f6b316b1c269b4543ca47c770dc3e2fcccc9e42f825e2e5ec3956c1f1",
    ),
    _retained_file(
        "tmp/g4r-changes.expected",
        244,
        "0600",
        "4e89a27f6b316b1c269b4543ca47c770dc3e2fcccc9e42f825e2e5ec3956c1f1",
    ),
    _retained_file(
        "tmp/pe-before.csl",
        30728,
        "0600",
        "5d862603da42841788520a76c34a5efc0755e6fdbff846ef5acb9c6feb2c2012",
    ),
    _retained_file(
        "tmp/pe-reverse-normalized.csl",
        30728,
        "0600",
        "5d862603da42841788520a76c34a5efc0755e6fdbff846ef5acb9c6feb2c2012",
    ),
]
EXPECTED_SCRATCH_INVENTORY = [
    _directory("logs"),
    _retained_file(
        "logs/bundle-verify.exit-status",
        2,
        "0600",
        ZERO_STATUS_SHA256,
        "0\n",
    ),
    _retained_file(
        "logs/bundle-verify.stderr",
        58,
        "0600",
        "31d2c4d22cee8fd8f42363b3a10d7128779ac846bd7cd9bf6c17af7f316a5de6",
    ),
    _retained_file(
        "logs/bundle-verify.stdout",
        192,
        "0600",
        "16342c34eeae799b786232e2c8ae221db0ce3c6a342fa37a374d84b4c0e8c4d8",
    ),
    _retained_file("logs/clone.exit-status", 2, "0600", ZERO_STATUS_SHA256, "0\n"),
    _retained_file(
        "logs/clone.stderr",
        72,
        "0600",
        "180613dec7a3853e8136311bc8606e3f6c21187672c2c2a651957767faec3adb",
    ),
    _retained_file("logs/clone.stdout", 0, "0600", EMPTY_SHA256, ""),
]
EXPECTED_ABSENT_PATHS = [
    "/home/ubuntu/.waferqeq-m4-v2-run-002.claim",
    ATTEMPT_ROOT + "/provenance/qualifications/"
    "m4_sparse_multicast_run002_preactivation_v2.json",
    EVIDENCE_ROOT + "/logs/failure-replay.exit-status",
    EVIDENCE_ROOT + "/logs/host-only.exit-status",
    EVIDENCE_ROOT + "/logs/inactive-gate.exit-status",
    EVIDENCE_ROOT + "/logs/junit-verify.exit-status",
    EVIDENCE_ROOT + "/logs/pytest.exit-status",
    EVIDENCE_ROOT + "/logs/q4-builder.exit-status",
    EVIDENCE_ROOT + "/records/focused-tests.junit.xml",
    EVIDENCE_ROOT + "/records/host-only.json",
    EVIDENCE_ROOT + "/records/host-parity.json",
    EVIDENCE_ROOT + "/records/mount-probe.json",
    EVIDENCE_ROOT + "/records/one-shot-state-host.json",
    EVIDENCE_ROOT + "/records/process-census-post.json",
    EVIDENCE_ROOT + "/records/qualified-output-probe.json",
    EVIDENCE_ROOT + "/tmp/pre-builder-utc.txt",
    ATTEMPT_ROOT + "/results/m4-v2-run-002",
]


def _verify_package(value: Any) -> None:
    package = _require_keys(
        value,
        {
            "attempt001_failure_closure",
            "attempt001_failure_verifier",
            "attempt002_qualifier",
            "directory",
            "inventory_complete",
        },
        "package",
    )
    expected = {
        "attempt001_failure_closure": {
            "bytes": 10395,
            "group": "ubuntu",
            "mode": "0400",
            "owner": "ubuntu",
            "path": PACKAGE_ROOT
            + "/wafer-qeq-m4-q4-attempt001-failure-closure-v1.json",
            "post_failure_reverified": True,
            "sha256": (
                "25c2a08daad3052a1874b8e96ff3b73ff38c825b040c97154894b1a36780671a"
            ),
            "symlink": False,
            "type": "regular",
        },
        "attempt001_failure_verifier": {
            "bytes": 4208,
            "group": "ubuntu",
            "mode": "0400",
            "owner": "ubuntu",
            "path": PACKAGE_ROOT
            + "/verify-wafer-qeq-m4-q4-attempt001-failure-closure-v1.py",
            "post_failure_reverified": True,
            "sha256": (
                "6baedbaa351a583a2e93b6e4c779a58d262720b0ed0af3a252b1e3a10754bb5e"
            ),
            "symlink": False,
            "type": "regular",
        },
        "attempt002_qualifier": {
            "bytes": 48012,
            "group": "ubuntu",
            "mode": "0400",
            "owner": "ubuntu",
            "path": PACKAGE_ROOT + "/m4-run002-q4-qualify-3d3a78f4-attempt-002-v2.sh",
            "post_failure_reverified": True,
            "sha256": (
                "1eb3666d8d0468901abea9aa0595e3bc7a832665847256b4df92cf08c4c19756"
            ),
            "symlink": False,
            "type": "regular",
        },
        "directory": {
            "group": "ubuntu",
            "mode": "0700",
            "owner": "ubuntu",
            "path": PACKAGE_ROOT,
            "post_failure_reverified": True,
            "symlink": False,
            "type": "directory",
        },
        "inventory_complete": True,
    }
    _require_exact(package, expected, "package")


def _verify_frozen_inputs(value: Any) -> None:
    inputs = _require_keys(
        value,
        {
            "package",
            "post_failure_reverified",
            "prelaunch_authenticated_not_post_failure_reverified",
            "scope_note",
        },
        "frozen inputs",
    )
    _verify_package(inputs["package"])
    post = _require_keys(
        inputs["post_failure_reverified"],
        {"copied_inputs", "staged_builder"},
        "post-failure inputs",
    )
    expected_copied = [
        {
            "bytes": 1485578,
            "mode": "0600",
            "path": ATTEMPT_ROOT
            + "/data/generated/lammps-reaxff-cho105-exact-v1/arrays.npz",
            "sha256": (
                "1303dd841cb78e24ce14300e4df5a538e0df7814da482f3f78cc1ebfe507ef83"
            ),
        },
        {
            "bytes": 30082067,
            "mode": "0600",
            "path": ATTEMPT_ROOT + "/evidence/gate-e/campaign-v4/"
            "m3-geometry-batching-campaign-v4-final-a13b264c1878.tar.gz",
            "sha256": (
                "d0f4f741c5fe6071ff7b55e1bd2544248d423a0fcc95976aa755a9e4839e297f"
            ),
        },
        {
            "bytes": 7098,
            "mode": "0600",
            "path": ATTEMPT_ROOT
            + "/data/generated/lammps-reaxff-cho105-exact-v1/manifest.json",
            "sha256": (
                "2e39c85718e8e5ce04aca92c3b80147a6d16f76b3bf7956e844ec5b93605d42b"
            ),
        },
        {
            "bytes": 1746382,
            "mode": "0600",
            "path": ATTEMPT_ROOT
            + "/data/generated/lammps-reaxff-cho105-exact-v1/source-evidence.npz",
            "sha256": (
                "9f11bf576310804b3456802f37249a2e504bcb299e47447d96686a48f0d6df74"
            ),
        },
    ]
    _require_exact(post["copied_inputs"], expected_copied, "copied inputs")
    _require_exact(
        post["staged_builder"],
        {
            "bytes": 61877,
            "group": "ubuntu",
            "mode": "0400",
            "owner": "ubuntu",
            "path": EVIDENCE_ROOT + "/launch/m4-run002-q4-build-3d3a78f4-v3.py",
            "sha256": (
                "c03096e53b5d5ba47fdde74793b6c98b413dff6829b3508e74c4b982f0b57665"
            ),
            "symlink": False,
            "type": "regular",
        },
        "staged builder",
    )
    prelaunch = _require_keys(
        inputs["prelaunch_authenticated_not_post_failure_reverified"],
        {"builder_source", "bundle", "external_run001_archive", "run001_claim", "sdk"},
        "prelaunch-only inputs",
    )
    _require_exact(
        prelaunch["builder_source"],
        {
            "bytes": 61877,
            "mode": "0400",
            "path": (
                "/home/ubuntu/wafer-qeq-m4-q4-package-3d3a78f4/"
                "m4-run002-q4-build-3d3a78f4-v3.py"
            ),
            "sha256": (
                "c03096e53b5d5ba47fdde74793b6c98b413dff6829b3508e74c4b982f0b57665"
            ),
        },
        "builder source",
    )
    _require_exact(
        prelaunch["bundle"],
        {
            "bytes": 3495520,
            "mode": "0400",
            "path": "/home/ubuntu/wafer-qeq-m4-g4r-3d3a78f4c644.bundle",
            "retained_bundle_verification_logs": True,
            "sha256": (
                "98ae3d3831445264eae038c09e6d8ff5546bdaa0ff1ef6a130f89fe5be85ae19"
            ),
        },
        "bundle",
    )
    _require_exact(
        prelaunch["external_run001_archive"],
        {
            "bytes": 133120,
            "path": "/home/ubuntu/wafer-qeq-m4-run-001-compile-failure-478a8079.tar",
            "sha256": (
                "e2ca2fe06d25cd78f8f3a507749c82eed14a72b4bdb7b6c34ba478dcbcc813c3"
            ),
        },
        "external archive",
    )
    _require_exact(
        prelaunch["run001_claim"],
        {
            "directory_mode": "0500",
            "members": [
                {
                    "bytes": 2653,
                    "mode": "0400",
                    "name": "activation-gate-initial.json",
                    "sha256": (
                        "3e658c34489750a19863b3ab23cb954361eaad04b230f99f24e8e2f20a727992"
                    ),
                },
                {
                    "bytes": 196,
                    "mode": "0400",
                    "name": "claim.txt",
                    "sha256": (
                        "6e05d336f8408dded17182d38b6287953a559347db5893e0accdbc4cd3e45346"
                    ),
                },
            ],
            "path": "/home/ubuntu/.waferqeq-m4-v2-run-001.claim",
        },
        "run-001 claim",
    )
    expected_sdk = {
        "cs_python": {
            "path": "/home/ubuntu/software/cerebras/sdk/cs_sdk/cs_python",
            "sha256": (
                "62ae6c68371b453c45b0913bb68c820f8dd4662255c12d15d6d82237da5551c6"
            ),
        },
        "cslc": {
            "path": "/home/ubuntu/software/cerebras/sdk/cs_sdk/cslc",
            "sha256": (
                "e49dca08a7a77f86269128a44fe7689cae223946c62dbd678e375037517610f3"
            ),
        },
        "sdk_debug_shell": {
            "path": "/home/ubuntu/software/cerebras/sdk/cs_sdk/sdk_debug_shell",
            "sha256": (
                "d6c4cf9ac6932855cd72d7ea22e343bc9e70eeca48646aaa43f5c7559e4ecfb9"
            ),
        },
        "sif": {
            "path": (
                "/home/ubuntu/software/cerebras/sdk/cs_sdk/"
                "sdk-cbcore-2.10.0-sdk-202604101435-4586d3f0d8.sif"
            ),
            "sha256": (
                "4700f1f4544e0e30b7751840394c517b18ceaf6f35847790ac0bf46f0bfa6b6a"
            ),
        },
    }
    _require_exact(prelaunch["sdk"], expected_sdk, "SDK identities")
    _require_exact(
        inputs["scope_note"],
        (
            "The package, copied ROOT inputs, staged builder, Git state, and "
            "complete retained SCRATCH/EVIDENCE inventories were read-only "
            "reverified after failure. The top-level bundle, old-package "
            "builder, external archive, live run-001 claim, and SDK identities "
            "in the separate prelaunch object were authenticated by the frozen "
            "qualifier before the mount probe but were not re-statted by the "
            "post-failure audit."
        ),
        "input scope note",
    )


def _verify_failure(value: Any) -> None:
    failure = _require_keys(
        value,
        {
            "errno_contract",
            "exit_status",
            "failure_class",
            "mountinfo_contract",
            "root_cause",
            "stage",
            "terminal_logs",
            "timestamps",
        },
        "failure",
    )
    _require_exact(failure["errno_contract"], EXPECTED_ERRNO_CONTRACT, "errno contract")
    _require_exact(
        failure["exit_status"],
        {
            "observation": "client-observed SSH command wait status",
            "retained_as_remote_file": False,
            "value": 1,
        },
        "outer exit status",
    )
    _require_exact(
        failure["failure_class"],
        "controlled-errno-contract-mismatch",
        "failure class",
    )
    _require_exact(
        failure["mountinfo_contract"],
        EXPECTED_MOUNTINFO_CONTRACT,
        "mountinfo contract",
    )
    _require_exact(failure["root_cause"], EXPECTED_ROOT_CAUSE, "root cause")
    _require_exact(
        failure["stage"],
        "mount-probe-external-archive-write-open-errno-check",
        "failure stage",
    )
    _require_exact(
        failure["terminal_logs"],
        {
            "launcher_stderr": {
                "bytes": 242,
                "mode": "0600",
                "path": "logs/mount-probe.launcher-stderr",
                "sha256": (
                    "abb25153dd973ea8e145c7d03f59b8f0a922d9f32d37aa673bca5188b3799cf6"
                ),
            },
            "program_stderr": {
                "bytes": 67,
                "content_utf8": EXPECTED_PROGRAM_STDERR,
                "mode": "0600",
                "path": "logs/mount-probe.stderr",
                "sha256": (
                    "a2e9ae268cb9db3eb63088b49def02ae5c10afdaa344b0a74a089155c57468a5"
                ),
            },
            "program_stdout": {
                "bytes": 0,
                "content_utf8": "",
                "mode": "0600",
                "path": "logs/mount-probe.stdout",
                "sha256": EMPTY_SHA256,
            },
            "status": {
                "bytes": 2,
                "content_utf8": "1\n",
                "mode": "0600",
                "path": "logs/mount-probe.exit-status",
                "sha256": ONE_STATUS_SHA256,
                "value": 1,
            },
        },
        "terminal logs",
    )
    _require_exact(
        failure["timestamps"],
        {
            "audit_utc": "2026-08-17T13:26:02Z",
            "invocation_end_utc": None,
            "invocation_start_utc": None,
        },
        "failure timestamps",
    )


def _verify_retained_state(value: Any) -> None:
    retained = _require_keys(
        value,
        {"absence_observations", "evidence", "root", "scratch", "unbound_control"},
        "retained state",
    )
    expected_absences = [
        {"exists": False, "path": path, "symlink": False}
        for path in EXPECTED_ABSENT_PATHS
    ]
    _require_exact(retained["absence_observations"], expected_absences, "absences")
    _require_exact(
        retained["evidence"],
        {
            "group": "ubuntu",
            "inventory": EXPECTED_EVIDENCE_INVENTORY,
            "inventory_complete": True,
            "mode": "0700",
            "owner": "ubuntu",
            "path": EVIDENCE_ROOT,
            "symlink": False,
            "type": "directory",
        },
        "evidence state",
    )
    _require_exact(
        retained["root"],
        {
            "git": {
                "head": EXPECTED_GOVERNANCE_COMMIT,
                "origin": "https://github.com/eyupbasaran/wafer-qeq.git",
                "post_failure_audit_clean_porcelain_v1": True,
                "symbolic_head": "refs/heads/agent/m4-sparse-multicast-v2",
                "tree": EXPECTED_SOURCE_TREE,
            },
            "group": "ubuntu",
            "mode": "0700",
            "owner": "ubuntu",
            "path": ATTEMPT_ROOT,
            "symlink": False,
            "type": "directory",
        },
        "root state",
    )
    _require_exact(
        retained["scratch"],
        {
            "group": "ubuntu",
            "inventory": EXPECTED_SCRATCH_INVENTORY,
            "inventory_complete": True,
            "mode": "0700",
            "owner": "ubuntu",
            "path": SCRATCH_ROOT,
            "symlink": False,
            "type": "directory",
        },
        "scratch state",
    )
    _require_exact(
        retained["unbound_control"],
        {
            "bytes": 37,
            "group": "ubuntu",
            "mode": "0600",
            "owner": "ubuntu",
            "path": "/home/ubuntu/waferqeq-q4-unbound-control-3d3a78f4.txt",
            "sha256": (
                "fc5caf87f2672458ec28f452cee8247ab52abd1235dc365ad22267836ddf646f"
            ),
            "symlink": False,
            "type": "regular",
        },
        "unbound control",
    )


EXPECTED_STAGE_ACCOUNTING = {
    "completed_stages": [
        "exact-package-authentication",
        "attempt001-failure-closure-verification",
        "fresh-attempt002-root-scratch-evidence-creation",
        "G4R-bundle-verification-and-clone",
        "exact-branch-checkout-and-lineage-verification",
        "copied-input-authentication",
        "pre-process-census",
        "run002-wrapper-bash-syntax-check",
        "mount-probe-container-launch",
        "mount-probe-mountinfo-checks-before-write-open",
    ],
    "execution_classes": {
        "apptainer_mount_probe_container": True,
        "cerebras_runtime": False,
        "compiler": False,
        "cs_python_mount_probe_launcher": True,
        "fabric_simulator": False,
        "focused_pytest": False,
        "host_only_oracle": False,
        "inactive_activation_gate": False,
        "junit_verification": False,
        "physical_wse3": False,
        "q4_record_builder": False,
        "retained_timing": False,
        "run001_failure_replay": False,
        "run002_claim_creation": False,
        "run002_wrapper": False,
    },
    "failure_stage": "mount-probe-external-archive-write-open-errno-check",
    "never_reached_callsites": [
        "pytest-277-focused-tests",
        "JUnit-verification",
        "run001-failure-replay",
        "host-only-oracle",
        "inactive-activation-gate-check",
        "host-parity-record",
        "post-process-census",
        "Q4-record-builder",
    ],
    "nonexecution_basis": (
        "The frozen qualifier has set -Eeuo pipefail and requires mount-probe "
        "status 0. Its single mount-probe returned 1, so run_cs_logged caused "
        "the qualifier to stop before every later callsite. The complete "
        "retained evidence inventory and audited Q4, run-002 claim, and run-002 "
        "results absences corroborate that control flow stopped there."
    ),
    "qualification_stages_completed": False,
}


def validate_closure_record(record: dict[str, Any]) -> None:
    _require_keys(
        record,
        {
            "artifact_id",
            "attempt",
            "authority",
            "claim_boundary",
            "failure",
            "frozen_inputs",
            "invocation",
            "observation",
            "retained_state",
            "schema",
            "stage_accounting",
            "status",
            "version",
        },
        "closure top level",
    )
    _require_exact(
        record["artifact_id"],
        "m4-run002-q4-attempt002-mount-probe-failure-closure-v1-3d3a78f4",
        "artifact id",
    )
    _require_exact(record["attempt"], EXPECTED_ATTEMPT, "attempt")
    _require_exact(record["authority"], EXPECTED_AUTHORITY, "authority")
    _require_exact(record["claim_boundary"], EXPECTED_CLAIM_BOUNDARY, "claim boundary")
    _verify_failure(record["failure"])
    _verify_frozen_inputs(record["frozen_inputs"])
    _require_exact(record["invocation"], EXPECTED_INVOCATION, "invocation")
    _require_exact(record["observation"], EXPECTED_OBSERVATION, "observation")
    _verify_retained_state(record["retained_state"])
    _require_exact(record["schema"], EXPECTED_SCHEMA, "schema")
    _require_exact(
        record["stage_accounting"], EXPECTED_STAGE_ACCOUNTING, "stage accounting"
    )
    _require_exact(record["status"], EXPECTED_STATUS, "status")
    _require_exact(record["version"], EXPECTED_VERSION, "version")


def load_closure(path: Path = ROOT / CLOSURE_RELATIVE) -> dict[str, Any]:
    if path.name != EXPECTED_NAME:
        _fail("closure basename differs")
    raw = _stable_read(path)
    if len(raw) != EXPECTED_BYTES:
        _fail("closure byte size differs")
    if hashlib.sha256(raw).hexdigest() != EXPECTED_SHA256:
        _fail("closure SHA-256 differs")
    record = strict_json_bytes(raw, "closure")
    validate_closure_record(record)
    return record


def verify(path: Path = ROOT / CLOSURE_RELATIVE) -> dict[str, Any]:
    record = load_closure(path)
    return {
        "bytes": EXPECTED_BYTES,
        "failure_class": record["failure"]["failure_class"],
        "governance_commit": record["attempt"]["governance_commit"],
        "mount_probe_exit_status": record["failure"]["terminal_logs"]["status"][
            "value"
        ],
        "physical_wse3_executed": False,
        "run002_claim_created": False,
        "schema": ("waferqeq.m4-run002-q4-attempt002-failure-closure-verification-v1"),
        "sha256": EXPECTED_SHA256,
        "simulator_or_runtime_executed": False,
        "status": "verified-consumed-terminal-compiler-free-mount-probe-failure",
        "version": 1,
    }


def _require_isolated_cli() -> None:
    if not sys.flags.isolated or not sys.dont_write_bytecode:
        _fail("CLI requires an isolated no-bytecode interpreter: python -I -B")
    for name in (
        "PYTHONPATH",
        "PYTHONHOME",
        "PYTHONSTARTUP",
        "PYTHONINSPECT",
        "PYTHONUSERBASE",
    ):
        if name in os.environ:
            _fail(f"Python injection environment variable is forbidden: {name}")


def main() -> int:
    _require_isolated_cli()
    parser = argparse.ArgumentParser(
        description="Verify the exact Q4 attempt-002 mount-probe closure."
    )
    parser.add_argument("--closure", type=Path, default=ROOT / CLOSURE_RELATIVE)
    arguments = parser.parse_args()
    try:
        result = verify(arguments.closure)
    except (OSError, ClosureVerificationError) as error:
        print(f"VERIFICATION_ERROR: {error}", file=sys.stderr)
        return 1
    print("RESULT_JSON=" + json.dumps(result, separators=(",", ":"), sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
