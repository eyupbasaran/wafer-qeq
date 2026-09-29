#!/usr/bin/env python3
"""Materialize and audit the local-only Attempt012 one-connection driver."""

from __future__ import annotations

import base64
import hashlib
import os
import stat
from pathlib import Path


ROOT = Path(__file__).resolve().parent
TEMPLATE = ROOT / "q7-attempt012-g14-one-connection-driver-v1.template.sh"
TAR = ROOT / "wafer-qeq-m4-q7-package-dcddfd803a2a-attempt-012-v2.tar"
QUALIFIER = ROOT / "m4-run002-q7-qualify-dcddfd803a2a-attempt-012-v2.sh"
BUILDER = ROOT / "m4-run002-q7-build-dcddfd803a2a-v8.py"
PACKAGE_BUILDER = ROOT / "q7-attempt012-build-package-v2.py"
CORE_GENERATOR = ROOT / "build-q7-attempt012-g14-core-local-v1.py"
VALIDATOR = ROOT / "attempt012-independent-package-validator-v1.py"
KNOWN_HOSTS = ROOT / "q7-attempt011-known-hosts-v1"
FAILURE_CAPTURE = ROOT / "q7-attempt011-g14-launch-failure-capture-v1.json"
PEM = Path(r"C:\Users\eyupa\Desktop\crbrs.pem")
MATERIALIZED = ROOT / "q7-attempt012-g14-one-connection-driver-v1.materialized-v2.sh"
MARKER = b"__ATTEMPT012_TAR_BASE64_PAYLOAD__"

INPUTS = {
    TEMPLATE: (18_524, "a3d33b1d2d381c876fae69371748fe1ee16c825ab1671a2c0b60dcdd2bce26e5"),
    TAR: (
        4_331_520,
        "ccbb556eaa9b3ec4ab42057fd76aa4a05356d7285d9638202ac39f9596b0e6ad",
    ),
    QUALIFIER: (
        205_826,
        "9754720086e8ddd0ee203b325d9c5073585a18c94e045ced5c3ff6cc0b980246",
    ),
    BUILDER: (
        117_525,
        "5868c21f3372512cd8704e1df3e6809dc24b18ae5e31ead120b83d7b5f1e6c3d",
    ),
    PACKAGE_BUILDER: (
        19_611,
        "6976f3f5a9f6e9feee11d6bcb0ad126b516862c2b6ef0b68a88cc9994436a2d7",
    ),
    CORE_GENERATOR: (
        10_930,
        "ad07565652b2c9810344edf2f121c1c730f884ac3c65ff304a21a59c918776f8",
    ),
    VALIDATOR: (
        30_010,
        "8af9e7fa788353bddf4abaf9f1c252ec2503a1fc19da2fb8cf2ce146fd8977a1",
    ),
    KNOWN_HOSTS: (
        94,
        "1b2480ab098d73b3d8c5729ca57f67d1fdc0c0e91cc16549be97b33661b77df2",
    ),
    FAILURE_CAPTURE: (
        34_557,
        "a42cea20e4580de17e88528f29ecb7b06c574807e212935a917e34705a8b1a75",
    ),
    PEM: (
        1_674,
        "721239576fc543a7053ac5e227571a7a428ab59011b7658a4e8cec817456b3c3",
    ),
}
EXPECTED_KNOWN_HOSTS = (
    b"13.60.31.131 ssh-ed25519 "
    b"AAAAC3NzaC1lZDI1NTE5AAAAIJ5bcSVyYxaHP6WHqCk8mph+QzwZPh+N1j5HBSYHIzk5\n"
)


def fail(message: str) -> None:
    raise SystemExit(f"ATTEMPT012_TRANSPORT_BUILD_ERROR: {message}")


def sha256(payload: bytes) -> str:
    return hashlib.sha256(payload).hexdigest()


def authenticate(path: Path) -> bytes:
    expected_bytes, expected_sha = INPUTS[path]
    before = path.lstat()
    if stat.S_ISLNK(before.st_mode) or not stat.S_ISREG(before.st_mode):
        fail(f"input is not a regular non-symlink: {path}")
    if before.st_nlink != 1:
        fail(f"input link count differs from one: {path}")
    payload = path.read_bytes()
    after = path.lstat()
    snapshot_before = (
        before.st_dev,
        before.st_ino,
        before.st_mode,
        before.st_nlink,
        before.st_size,
        before.st_mtime_ns,
        before.st_ctime_ns,
    )
    snapshot_after = (
        after.st_dev,
        after.st_ino,
        after.st_mode,
        after.st_nlink,
        after.st_size,
        after.st_mtime_ns,
        after.st_ctime_ns,
    )
    if snapshot_before != snapshot_after:
        fail(f"input changed while read: {path}")
    if len(payload) != expected_bytes or sha256(payload) != expected_sha:
        fail(f"input identity differs: {path}")
    return payload


def wrapped_base64(payload: bytes) -> bytes:
    encoded = base64.b64encode(payload)
    return b"\n".join(encoded[i : i + 76] for i in range(0, len(encoded), 76))


def audit(template: bytes, tar: bytes, materialized: bytes) -> None:
    if template.count(MARKER) != 1:
        fail("template payload marker count differs")
    encoded = wrapped_base64(tar)
    if materialized.count(MARKER) != 0:
        fail("materialized driver retains payload marker")
    if materialized.count(encoded) != 1:
        fail("materialized driver does not contain the exact payload once")
    reversed_template = materialized.replace(encoded, MARKER, 1)
    if reversed_template != template:
        fail("reverse materialization does not recover template exactly")
    if base64.b64decode(encoded.replace(b"\n", b""), validate=True) != tar:
        fail("embedded payload does not decode to the exact tar")
    required = (
        b"ATTEMPT012_PREFLIGHT_OK",
        b"ATTEMPT012_PRELAUNCH_OK",
        b"ATTEMPT012_Q7_PAYLOAD_BEGIN",
        b"ATTEMPT012_QUALIFICATION_COMPLETE",
        b"OLD_STATE_BEFORE",
        b"declaration_prefix_smoke",
        b"QUALIFIER_INVOCATIONS='1'",
        b"ConnectionAttempts",
    )
    # ConnectionAttempts belongs in the launcher, never the remote body.
    for token in required[:-1]:
        if materialized.count(token) == 0:
            fail(f"required remote token is absent: {token!r}")
    forbidden = (
        b"ssh ",
        b"scp ",
        b"curl ",
        b"wget ",
        b"nc ",
        b"Invoke-WebRequest",
    )
    for token in forbidden:
        if token in materialized:
            fail(f"remote driver contains a network client token: {token!r}")


def publish(path: Path, payload: bytes) -> None:
    if path.exists() or path.is_symlink():
        fail(f"refusing to overwrite: {path.name}")
    with path.open("xb") as output:
        if output.write(payload) != len(payload):
            fail(f"short write: {path.name}")
        output.flush()
        os.fsync(output.fileno())


def main() -> None:
    payloads = {path: authenticate(path) for path in INPUTS}
    if payloads[KNOWN_HOSTS] != EXPECTED_KNOWN_HOSTS:
        fail("known-hosts line differs")
    template = payloads[TEMPLATE]
    tar = payloads[TAR]
    materialized = template.replace(MARKER, wrapped_base64(tar), 1)
    audit(template, tar, materialized)
    publish(MATERIALIZED, materialized)
    observed = MATERIALIZED.read_bytes()
    if observed != materialized:
        fail("published materialized driver differs")
    print(
        "ATTEMPT012_TRANSPORT_MATERIALIZED "
        f"path={MATERIALIZED.name} bytes={len(materialized)} "
        f"sha256={sha256(materialized)} network_used=false subprocess_used=false"
    )


if __name__ == "__main__":
    main()
