#!/usr/bin/env python3
"""Materialize the activated Run002 one-connection science driver offline."""

from __future__ import annotations

import base64
import hashlib
import os
import stat
import subprocess
from pathlib import Path


ROOT = Path(__file__).resolve().parent
TEMPLATE = ROOT / "m4-run002-g16-science-driver-v1.template.sh"
BUNDLE = ROOT / "wafer-qeq-m4-run002-active-0cd4f62da6f2.bundle"
MATERIALIZED = ROOT / "m4-run002-g16-science-driver-v2.materialized.sh"
GIT_BASH = Path(r"C:\Program Files\Git\bin\bash.exe")
MARKER = b"__RUN002_A2_BUNDLE_PAYLOAD__"

TEMPLATE_IDENTITY = (
    36_603,
    "d721fa44b45e8182e5b0ce9a5df784115b2c3ce5579cf05f43999fb64cd87c1c",
)
BUNDLE_IDENTITY = (
    3_715_914,
    "4732de605fbab2833b1f503f05803117d472f627b481900d4853106f93ad9c57",
)


def fail(message: str) -> None:
    raise SystemExit(f"RUN002_SCIENCE_MATERIALIZER_ERROR: {message}")


def sha256(payload: bytes) -> str:
    return hashlib.sha256(payload).hexdigest()


def stable_read(path: Path, expected: tuple[int, str]) -> bytes:
    before = path.lstat()
    if stat.S_ISLNK(before.st_mode) or not stat.S_ISREG(before.st_mode):
        fail(f"input is not a regular non-symlink: {path}")
    if before.st_nlink != 1:
        fail(f"input link count differs from one: {path}")
    payload = path.read_bytes()
    after = path.lstat()
    a = (
        before.st_dev,
        before.st_ino,
        before.st_mode,
        before.st_nlink,
        before.st_size,
        before.st_mtime_ns,
        before.st_ctime_ns,
    )
    b = (
        after.st_dev,
        after.st_ino,
        after.st_mode,
        after.st_nlink,
        after.st_size,
        after.st_mtime_ns,
        after.st_ctime_ns,
    )
    if a != b:
        fail(f"input changed while read: {path}")
    if (len(payload), sha256(payload)) != expected:
        fail(f"input identity differs: {path}")
    return payload


def main() -> None:
    template = stable_read(TEMPLATE, TEMPLATE_IDENTITY)
    bundle = stable_read(BUNDLE, BUNDLE_IDENTITY)
    if template.count(MARKER) != 1:
        fail("template payload-marker cardinality differs")
    if b"\r" in template or not template.endswith(b"\n"):
        fail("template newline contract differs")
    encoded = base64.b64encode(bundle)
    wrapped = b"\n".join(encoded[i : i + 76] for i in range(0, len(encoded), 76))
    materialized = template.replace(MARKER, wrapped, 1)
    if materialized.count(MARKER) != 0 or b"\r" in materialized:
        fail("materialized payload contract differs")
    if materialized.replace(wrapped, MARKER, 1) != template:
        fail("reverse materialization does not recover the template")
    if MATERIALIZED.exists() or MATERIALIZED.is_symlink():
        fail(f"output already exists: {MATERIALIZED}")
    with MATERIALIZED.open("xb") as output:
        if output.write(materialized) != len(materialized):
            fail("short materialized-driver write")
        output.flush()
        os.fsync(output.fileno())
    completed = subprocess.run(
        [str(GIT_BASH), "-n", MATERIALIZED.as_posix()],
        stdin=subprocess.DEVNULL,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        check=False,
    )
    if completed.returncode != 0 or completed.stdout or completed.stderr:
        fail("materialized driver failed quiet bash -n")
    print(
        "RUN002_SCIENCE_MATERIALIZATION_PASS "
        f"template={len(template)}:{sha256(template)} "
        f"bundle={len(bundle)}:{sha256(bundle)} "
        f"materialized={len(materialized)}:{sha256(materialized)} "
        "embedded_exact=true reverse_exact=true network_used=false"
    )


if __name__ == "__main__":
    main()
