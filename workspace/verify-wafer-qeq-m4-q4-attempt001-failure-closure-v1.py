#!/usr/bin/env python3
"""Offline exact-byte verifier for the external Q4 attempt-001 closure."""

from __future__ import annotations

import argparse
import hashlib
import json
import os
from pathlib import Path
import stat
import sys
from typing import Any, NoReturn


EXPECTED_NAME = "wafer-qeq-m4-q4-attempt001-failure-closure-v1.json"
EXPECTED_BYTES = 10395
EXPECTED_SHA256 = "25c2a08daad3052a1874b8e96ff3b73ff38c825b040c97154894b1a36780671a"
EXPECTED_SCHEMA = "waferqeq.m4-run002-q4-attempt001-failure-closure-v1"
EXPECTED_STATUS = "failed-closed-before-substantive-qualification"
EXPECTED_VERSION = 1


def fail(message: str) -> NoReturn:
    raise ValueError(message)


def unique_object(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
    result: dict[str, Any] = {}
    for key, value in pairs:
        if key in result:
            fail(f"duplicate JSON key: {key}")
        result[key] = value
    return result


def stable_read(path: Path) -> bytes:
    before = path.lstat()
    if stat.S_ISLNK(before.st_mode) or not stat.S_ISREG(before.st_mode):
        fail("closure must be a regular non-symlink file")

    flags = os.O_RDONLY
    flags |= getattr(os, "O_CLOEXEC", 0)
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
        fail("closure identity or size changed during verification")
    if stat.S_ISLNK(after.st_mode) or not stat.S_ISREG(after.st_mode):
        fail("closure type changed during verification")
    return b"".join(chunks)


def verify(path: Path) -> None:
    if path.name != EXPECTED_NAME:
        fail(f"closure basename differs: {path.name}")
    raw = stable_read(path)
    if len(raw) != EXPECTED_BYTES:
        fail(f"closure byte size differs: {len(raw)}")
    observed_sha256 = hashlib.sha256(raw).hexdigest()
    if observed_sha256 != EXPECTED_SHA256:
        fail(f"closure SHA-256 differs: {observed_sha256}")
    if not raw.endswith(b"\n") or raw.endswith(b"\n\n") or b"\r" in raw:
        fail("closure must use LF and have exactly one terminal LF")

    try:
        text = raw.decode("ascii")
        document = json.loads(text, object_pairs_hook=unique_object)
    except (UnicodeDecodeError, json.JSONDecodeError) as error:
        fail(f"closure is not strict ASCII JSON: {error}")
    canonical = (
        json.dumps(document, ensure_ascii=True, indent=2, sort_keys=True) + "\n"
    ).encode("ascii")
    if raw != canonical:
        fail("closure is not canonical sorted two-space JSON")
    if not isinstance(document, dict):
        fail("closure top level is not an object")
    if document.get("schema") != EXPECTED_SCHEMA:
        fail("closure schema differs")
    if document.get("status") != EXPECTED_STATUS:
        fail("closure status differs")
    if document.get("version") != EXPECTED_VERSION:
        fail("closure version differs")


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Verify the exact external Q4 attempt-001 failure closure."
    )
    parser.add_argument("closure", type=Path)
    arguments = parser.parse_args()
    try:
        verify(arguments.closure)
    except (OSError, ValueError) as error:
        print(f"VERIFICATION_ERROR: {error}", file=sys.stderr)
        return 1
    result = {
        "bytes": EXPECTED_BYTES,
        "name": EXPECTED_NAME,
        "sha256": EXPECTED_SHA256,
        "status": "verified",
    }
    print("RESULT_JSON=" + json.dumps(result, separators=(",", ":"), sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
