#!/usr/bin/env python3
"""Build/audit the canonical local closure for the consumed v1 Q transport."""

from __future__ import annotations

import argparse
import base64
import hashlib
import json
import os
from pathlib import Path
import stat
from typing import Any


HERE = Path(__file__).resolve().parent
V1 = HERE.parent / "run003-q-ee74a8e9-offline-v1"
SOURCE_CAPTURE = HERE / "run003_q_launch_capture_attempt-v1.preserved.json"
CLOSURE = HERE / "run003_q_attempt-v1_failure_closure_v2.json"
V1_QUALIFIER = V1 / "run003_q_qualify_v1.sh"
V1_ARTIFACT_TOOLS = V1 / "run003_q_artifact_tools_v1.py"
CAPTURE_BYTES = 4_852
CAPTURE_SHA256 = "d18db293e1ac11f4eca78a1086950f73fa567665af3e21de0d1e749df18da56f"
QUALIFIER_BYTES = 25_751
QUALIFIER_SHA256 = "0fc9fa71bb181ed5a14c676a742ea5ddce6d076197fd13783d6d2f940447d0ab"
ARTIFACT_TOOLS_BYTES = 17_464
ARTIFACT_TOOLS_SHA256 = "103141532173fc8b3711bd975d30c59238f44bae6e16a34cca5671bbb0d59aeb"
EXPECTED_STDERR_BYTES = 961
EXPECTED_STDERR_SHA256 = "1c841e3435500dad783e8686f1cd25d63dde3bfec0875e7f0fb1752c946539e2"


class PreservationError(RuntimeError):
    pass


def fail(message: str) -> None:
    raise PreservationError(message)


def sha256(payload: bytes) -> str:
    return hashlib.sha256(payload).hexdigest()


def canonical(value: object) -> bytes:
    return (
        json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=True)
        + "\n"
    ).encode("ascii")


def reject_duplicates(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
    value: dict[str, Any] = {}
    for key, item in pairs:
        if key in value:
            fail(f"duplicate JSON key: {key}")
        value[key] = item
    return value


def reject_constant(value: str) -> None:
    fail(f"non-finite JSON constant: {value}")


def strict_json(payload: bytes, *, label: str) -> dict[str, Any]:
    try:
        value = json.loads(
            payload.decode("ascii"),
            object_pairs_hook=reject_duplicates,
            parse_constant=reject_constant,
        )
    except (UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise PreservationError(f"{label} is not strict ASCII JSON") from exc
    if type(value) is not dict or canonical(value) != payload:
        fail(f"{label} is not a canonical JSON object")
    return value


def stable(
    path: Path,
    *,
    label: str,
    expected_bytes: int,
    expected_sha256: str,
) -> bytes:
    before = path.lstat()
    if path.is_symlink() or not stat.S_ISREG(before.st_mode) or before.st_nlink != 1:
        fail(f"{label} regular-file/link identity differs: {path}")
    payload = path.read_bytes()
    after = path.lstat()
    fields = (
        "st_dev",
        "st_ino",
        "st_mode",
        "st_nlink",
        "st_size",
        "st_mtime_ns",
        "st_ctime_ns",
    )
    if tuple(getattr(before, field) for field in fields) != tuple(
        getattr(after, field) for field in fields
    ) or len(payload) != before.st_size:
        fail(f"{label} changed while read: {path}")
    if len(payload) != expected_bytes or sha256(payload) != expected_sha256:
        fail(f"{label} frozen identity differs: {path}")
    return payload


def capture_facts(capture: dict[str, Any]) -> tuple[dict[str, object], bytes]:
    stderr_record = capture.get("stderr")
    stdout_record = capture.get("stdout")
    stdin_record = capture.get("stdin")
    terminal = capture.get("terminal_evidence")
    if not all(type(item) is dict for item in (stderr_record, stdout_record, stdin_record, terminal)):
        fail("captured stream/evidence records differ")
    try:
        stderr = base64.b64decode(stderr_record["base64"], validate=True)
        stdout = base64.b64decode(stdout_record["base64"], validate=True)
    except (KeyError, TypeError, ValueError) as exc:
        raise PreservationError("captured stream base64 differs") from exc
    if (
        len(stderr) != EXPECTED_STDERR_BYTES
        or sha256(stderr) != EXPECTED_STDERR_SHA256
        or stderr_record.get("bytes") != len(stderr)
        or stderr_record.get("sha256") != sha256(stderr)
        or stdout != b""
        or stdout_record.get("bytes") != 0
        or stdout_record.get("sha256") != sha256(b"")
    ):
        fail("captured stream identities differ")
    expected_error = (
        b"ArtifactError: explicit APPTAINER_BINDPATH differs from exact seven-entry allowlist\n"
        b"RUN003_Q_QUALIFICATION_ERROR: explicit APPTAINER_BINDPATH ledger validation failed\n"
    )
    if not stderr.endswith(expected_error):
        fail("captured terminal error differs")
    if (
        capture.get("schema") != "waferqeq.m4-run003-q-launch-capture.v1"
        or capture.get("version") != 1
        or capture.get("status") != "ssh-completed-failure"
        or capture.get("connection_processes_started") != 1
        or capture.get("retry_performed") is not False
        or capture.get("exit_code") != 2
        or capture.get("timed_out") is not False
        or stdin_record.get("submitted_via_single_communicate") is not True
        or stdin_record.get("remote_full_consumption_proven") is not False
    ):
        fail("captured transport facts differ")
    return (
        {
            "connection_processes_started": 1,
            "ended_utc": capture.get("ended_utc"),
            "exit_code": 2,
            "retry_performed": False,
            "started_utc": capture.get("started_utc"),
            "status": "ssh-completed-failure",
            "stderr": {
                "bytes": len(stderr),
                "sha256": sha256(stderr),
                "terminal_lines": expected_error.decode("ascii").splitlines(),
            },
            "stdin": {
                "bytes": stdin_record.get("bytes"),
                "sha256": stdin_record.get("sha256"),
                "submitted_via_single_communicate": True,
            },
            "stdout": {"bytes": 0, "sha256": sha256(b"")},
            "timed_out": False,
        },
        stderr,
    )


def render_closure() -> bytes:
    capture_payload = stable(
        SOURCE_CAPTURE,
        label="preserved attempt-v1 capture",
        expected_bytes=CAPTURE_BYTES,
        expected_sha256=CAPTURE_SHA256,
    )
    qualifier = stable(
        V1_QUALIFIER,
        label="frozen attempt-v1 qualifier source",
        expected_bytes=QUALIFIER_BYTES,
        expected_sha256=QUALIFIER_SHA256,
    )
    artifact_tools = stable(
        V1_ARTIFACT_TOOLS,
        label="frozen attempt-v1 artifact-tools source",
        expected_bytes=ARTIFACT_TOOLS_BYTES,
        expected_sha256=ARTIFACT_TOOLS_SHA256,
    )
    capture = strict_json(capture_payload, label="preserved attempt-v1 capture")
    facts, _stderr = capture_facts(capture)
    ledger = b'/usr/bin/python3 -I -B "${PACKAGE_TOOLS}" bind-ledger'
    first_container = b"run_cs_logged container-probe 0"
    ledger_offset = qualifier.find(ledger)
    first_container_offset = qualifier.find(first_container)
    if (
        ledger_offset < 0
        or first_container_offset < 0
        or ledger_offset >= first_container_offset
        or qualifier.count(ledger) != 1
        or qualifier.count(first_container) != 1
    ):
        fail("frozen attempt-v1 qualifier lexical order differs")
    if b"def bindpath_ledger(bindpath: str)" not in artifact_tools:
        fail("frozen attempt-v1 captured function source differs")
    return canonical(
        {
            "capture": {
                "bytes": len(capture_payload),
                "path": SOURCE_CAPTURE.name,
                "sha256": sha256(capture_payload),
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


def write_new(path: Path, payload: bytes) -> None:
    descriptor = os.open(
        path,
        os.O_WRONLY
        | os.O_CREAT
        | os.O_EXCL
        | getattr(os, "O_BINARY", 0)
        | getattr(os, "O_CLOEXEC", 0)
        | getattr(os, "O_NOFOLLOW", 0),
        0o400,
    )
    try:
        view = memoryview(payload)
        while view:
            written = os.write(descriptor, view)
            if written <= 0:
                fail("short failure-closure write")
            view = view[written:]
        os.fsync(descriptor)
    finally:
        os.close(descriptor)


def build() -> dict[str, object]:
    if CLOSURE.exists() or CLOSURE.is_symlink():
        fail("refusing to overwrite failure closure")
    payload = render_closure()
    write_new(CLOSURE, payload)
    os.chmod(SOURCE_CAPTURE, stat.S_IREAD)
    os.chmod(CLOSURE, stat.S_IREAD)
    return descriptor(payload, "attempt-v1-failure-closure-created")


def descriptor(payload: bytes, status: str) -> dict[str, object]:
    return {
        "capture": {"bytes": CAPTURE_BYTES, "sha256": CAPTURE_SHA256},
        "closure": {
            "bytes": len(payload),
            "path": str(CLOSURE),
            "sha256": sha256(payload),
        },
        "status": status,
    }


def audit() -> dict[str, object]:
    expected = render_closure()
    actual = stable(
        CLOSURE,
        label="attempt-v1 failure closure",
        expected_bytes=len(expected),
        expected_sha256=sha256(expected),
    )
    if actual != expected:
        fail("attempt-v1 failure closure differs from deterministic reconstruction")
    return descriptor(actual, "attempt-v1-failure-closure-audit-passed")


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--mode", choices=("Build", "Audit"), default="Audit")
    args = parser.parse_args()
    result = build() if args.mode == "Build" else audit()
    print(canonical(result).decode("ascii"), end="")


if __name__ == "__main__":
    try:
        main()
    except PreservationError as exc:
        raise SystemExit(f"RUN003_Q_ATTEMPT_V1_PRESERVATION_ERROR: {exc}") from exc
