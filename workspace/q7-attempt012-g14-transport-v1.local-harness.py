#!/usr/bin/env python3
"""Offline adversarial audit for the concise Attempt012 transport."""

from __future__ import annotations

import base64
import hashlib
import json
import re
import stat
import subprocess
from pathlib import Path


ROOT = Path(__file__).resolve().parent
TEMPLATE = ROOT / "q7-attempt012-g14-one-connection-driver-v1.template.sh"
MATERIALIZED = ROOT / "q7-attempt012-g14-one-connection-driver-v1.materialized-v2.sh"
GENERATOR = ROOT / "build-q7-attempt012-g14-concise-transport-local-v1.py"
TAR = ROOT / "wafer-qeq-m4-q7-package-dcddfd803a2a-attempt-012-v2.tar"
QUALIFIER = ROOT / "m4-run002-q7-qualify-dcddfd803a2a-attempt-012-v2.sh"
BUILDER = ROOT / "m4-run002-q7-build-dcddfd803a2a-v8.py"
PACKAGE_BUILDER = ROOT / "q7-attempt012-build-package-v2.py"
CORE_GENERATOR = ROOT / "build-q7-attempt012-g14-core-local-v1.py"
VALIDATOR = ROOT / "attempt012-independent-package-validator-v1.py"
KNOWN_HOSTS = ROOT / "q7-attempt011-known-hosts-v1"
FAILURE_CAPTURE = ROOT / "q7-attempt011-g14-launch-failure-capture-v1.json"
PEM = Path(r"C:\Users\eyupa\Desktop\crbrs.pem")
GIT_BASH = Path(r"C:\Program Files\Git\bin\bash.exe")
MARKER = b"__ATTEMPT012_TAR_BASE64_PAYLOAD__"

INPUTS = {
    TEMPLATE: (18_524, "a3d33b1d2d381c876fae69371748fe1ee16c825ab1671a2c0b60dcdd2bce26e5"),
    MATERIALIZED: (
        5_869_842,
        "9e9762be76e6db6b27faed272f930e279ae3967665454d197c4c7975d0df0f98",
    ),
    GENERATOR: (
        6_339,
        "537c7446eceaf7b45afb57d93b2bbf41733587dbc396924481b6df094ee73e8d",
    ),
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


def fail(message: str) -> None:
    raise SystemExit(f"ATTEMPT012_TRANSPORT_HARNESS_ERROR: {message}")


def digest(payload: bytes) -> str:
    return hashlib.sha256(payload).hexdigest()


def read_exact(path: Path) -> bytes:
    expected_bytes, expected_sha = INPUTS[path]
    before = path.lstat()
    if stat.S_ISLNK(before.st_mode) or not stat.S_ISREG(before.st_mode):
        fail(f"not a regular non-symlink: {path}")
    if before.st_nlink != 1:
        fail(f"link count differs from one: {path}")
    payload = path.read_bytes()
    after = path.lstat()
    if (
        before.st_dev,
        before.st_ino,
        before.st_mode,
        before.st_nlink,
        before.st_size,
        before.st_mtime_ns,
        before.st_ctime_ns,
    ) != (
        after.st_dev,
        after.st_ino,
        after.st_mode,
        after.st_nlink,
        after.st_size,
        after.st_mtime_ns,
        after.st_ctime_ns,
    ):
        fail(f"file changed while read: {path}")
    if len(payload) != expected_bytes or digest(payload) != expected_sha:
        fail(f"identity differs: {path}")
    return payload


def require_count(payload: bytes, token: bytes, count: int) -> None:
    observed = payload.count(token)
    if observed != count:
        fail(f"token count differs for {token!r}: expected={count} observed={observed}")


def main() -> None:
    payloads = {path: read_exact(path) for path in INPUTS}
    template = payloads[TEMPLATE]
    materialized = payloads[MATERIALIZED]
    tar = payloads[TAR]

    require_count(template, MARKER, 1)
    require_count(materialized, MARKER, 0)
    match = re.search(
        rb"<<'__Q7_G14_ATTEMPT012_PACKAGE_TAR_BASE64__'.*?\n"
        rb"([A-Za-z0-9+/=\n]+)\n__Q7_G14_ATTEMPT012_PACKAGE_TAR_BASE64__\n",
        materialized,
        re.DOTALL,
    )
    if match is None:
        fail("could not locate the sole embedded tar frame")
    encoded = match.group(1)
    compact = encoded.replace(b"\n", b"")
    try:
        decoded = base64.b64decode(compact, validate=True)
    except ValueError as exc:
        fail(f"embedded base64 is invalid: {exc}")
    if decoded != tar:
        fail("embedded tar differs from the sealed tar")
    if materialized.replace(encoded, MARKER, 1) != template:
        fail("reverse materialization does not recover the exact template")

    for script in (TEMPLATE, MATERIALIZED):
        completed = subprocess.run(
            [str(GIT_BASH), "-n", script.as_posix()],
            stdin=subprocess.DEVNULL,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            check=False,
        )
        if completed.returncode != 0 or completed.stdout or completed.stderr:
            fail(f"bash -n failed or was noisy: {script.name}")

    validation = subprocess.run(
        [
            "python",
            str(VALIDATOR),
            "--qualifier",
            str(QUALIFIER),
            "--tar",
            str(TAR),
            "--tar-qualifier-name",
            QUALIFIER.name,
            "--expected-tar-bytes",
            "4331520",
            "--expected-tar-sha256",
            INPUTS[TAR][1],
            "--expected-member-count",
            "17",
            "--mutation-self-test",
        ],
        stdin=subprocess.DEVNULL,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        check=False,
    )
    if validation.returncode != 0 or validation.stderr:
        fail("independent core validator failed or wrote stderr")
    try:
        report = json.loads(validation.stdout)
    except (UnicodeDecodeError, json.JSONDecodeError) as exc:
        fail(f"independent validator output is invalid: {exc}")
    if report.get("status") != "PASS":
        fail("independent validator did not report PASS")
    if report.get("mutation", {}).get("status") != "REJECTED_AS_REQUIRED":
        fail("independent mutation control was not rejected")

    required_counts = {
        b"/usr/bin/mkdir -m 700 -- \"${PACKAGE}\"": 1,
        b"/usr/bin/base64 --decode": 1,
        b"/usr/bin/tar --extract": 1,
        b"data=sys.stdin.buffer.read()": 1,
        b"hashlib.sha256(data).hexdigest()!=expected_sha": 1,
        b"declaration_prefix_smoke": 2,
        b"QUALIFIER_INVOCATIONS='1'": 1,
        b"/usr/bin/bash --noprofile --norc \"${QUALIFIER}\"": 1,
        b"ATTEMPT012_Q7_PAYLOAD_BEGIN": 1,
        b"ATTEMPT012_Q7_PAYLOAD_END": 1,
        b"ATTEMPT012_QUALIFICATION_COMPLETE": 1,
        b"600:ubuntu:ubuntu:1": 1,
        b"f498fb5f02844210d23a34e0743ff4e2f52823951247152ee681564f82fc1b54": 1,
        b"6bec9833bc603c7f7d22a66bb73bd6e9a7ea7c62dadce176ca01edce761b186d": 1,
        b"9754720086e8ddd0ee203b325d9c5073585a18c94e045ced5c3ff6cc0b980246": 1,
        b"5868c21f3372512cd8704e1df3e6809dc24b18ae5e31ead120b83d7b5f1e6c3d": 1,
        b"ccbb556eaa9b3ec4ab42057fd76aa4a05356d7285d9638202ac39f9596b0e6ad": 1,
    }
    for token, count in required_counts.items():
        require_count(template, token, count)

    first_mkdir = template.index(b'/usr/bin/mkdir -m 700 -- "${PACKAGE}"')
    first_old_verify = template.index(b'verify_package "${OLD_PACKAGE}"')
    current_absence = template.index(b"assert_current_absent\n")
    state_before = template.index(b'OLD_STATE_BEFORE="$(old_state_digest)"')
    prelaunch = template.index(b"ATTEMPT012_PRELAUNCH_OK")
    qualifier_call = template.index(b'/usr/bin/bash --noprofile --norc "${QUALIFIER}"')
    q7_frame = template.index(b"ATTEMPT012_Q7_PAYLOAD_BEGIN")
    if not (
        first_old_verify < state_before < current_absence < first_mkdir
        < prelaunch < qualifier_call < q7_frame
    ):
        fail("remote state-transition chronology differs")
    if template.count(b'verify_package "${OLD_PACKAGE}"') != 4:
        fail("Attempt011 package bracket count differs")
    if template.count(b'old_state_digest)" == "${OLD_STATE_BEFORE}"') != 3:
        fail("Attempt011 state bracket comparison count differs")

    text = template.decode("ascii")
    for command in ("rm", "mv", "ssh", "scp", "curl", "wget"):
        if re.search(rf"(?m)^[ \t]*(?:/usr/bin/)?{command}(?:[ \t]|$)", text):
            fail(f"forbidden transport/cleanup command present: {command!r}")
    if "for attempt in" in text.lower() or "while true" in text.lower():
        fail("retry-loop token is present")

    print(
        "ATTEMPT012_TRANSPORT_HARNESS_PASS "
        f"template={len(template)}:{digest(template)} "
        f"materialized={len(materialized)}:{digest(materialized)} "
        f"tar={len(tar)}:{digest(tar)} embedded_exact=true reverse_exact=true "
        "bash_n=true core_validator=true mutation_rejected=true network_used=false"
    )


if __name__ == "__main__":
    main()
