#!/usr/bin/env python3
"""Materialize/audit the sealed one-connection driver without network access."""

from __future__ import annotations

import argparse
import base64
import binascii
import hashlib
import json
import os
from pathlib import Path
import re
import stat


HERE = Path(__file__).resolve().parent
TEMPLATE = HERE / "run003_q_one_connection_driver_v2r1.template.sh"
PACKAGE = HERE / "wafer-qeq-run003-q-package-ee74a8e959cc-v2r1.tar"
DRIVER = HERE / "run003_q_one_connection_driver_v2r1.materialized.sh"
BEGIN = b"base64 -d >\"${PACKAGE}\" <<'RUN003_Q_PACKAGE_BASE64'\n"
END = b"\nRUN003_Q_PACKAGE_BASE64\n"


class MaterializeError(RuntimeError):
    pass


def fail(message: str) -> None:
    raise MaterializeError(message)


def sha256(payload: bytes) -> str:
    return hashlib.sha256(payload).hexdigest()


def stable(path: Path, label: str) -> bytes:
    before = path.lstat()
    if path.is_symlink() or not stat.S_ISREG(before.st_mode) or before.st_nlink != 1:
        fail(f"{label} is not a single-link regular non-symlink")
    payload = path.read_bytes()
    after = path.lstat()
    fields = ("st_dev", "st_ino", "st_mode", "st_nlink", "st_size", "st_mtime_ns", "st_ctime_ns")
    if tuple(getattr(before, field) for field in fields) != tuple(
        getattr(after, field) for field in fields
    ) or len(payload) != before.st_size:
        fail(f"{label} changed while read")
    return payload


def build() -> dict[str, object]:
    if DRIVER.exists() or DRIVER.is_symlink():
        fail("refusing to overwrite materialized driver")
    template = stable(TEMPLATE, "driver template")
    package = stable(PACKAGE, "qualification package")
    if b"\r" in template or not template.endswith(b"\n"):
        fail("driver template newline contract differs")
    for placeholder in (b"@@PACKAGE_BYTES@@", b"@@PACKAGE_SHA256@@", b"@@PACKAGE_BASE64@@"):
        if template.count(placeholder) != 1:
            fail(f"driver placeholder cardinality differs: {placeholder!r}")
    driver = render(template, package)
    with DRIVER.open("xb") as output:
        view = memoryview(driver)
        while view:
            written = output.write(view)
            if written is None or written <= 0:
                fail("short materialized-driver write")
            view = view[written:]
        output.flush()
        os.fsync(output.fileno())
    os.chmod(DRIVER, stat.S_IREAD)
    return descriptor(driver, package, "materialized-driver-created")


def recover(driver: bytes) -> bytes:
    if driver.count(BEGIN) != 1 or driver.count(END) != 1:
        fail("materialized driver package-frame cardinality differs")
    encoded = driver.split(BEGIN, 1)[1].split(END, 1)[0]
    if any(character in encoded for character in (b"\r", b" ", b"\t")):
        fail("materialized package base64 contains forbidden whitespace")
    lines = encoded.split(b"\n")
    if not lines or any(len(line) != 76 for line in lines[:-1]) or not (1 <= len(lines[-1]) <= 76):
        fail("materialized package base64 wrapping differs")
    try:
        package = base64.b64decode(b"".join(lines), validate=True)
    except (ValueError, binascii.Error) as exc:
        raise MaterializeError("materialized package base64 is invalid") from exc
    bytes_match = re.search(rb"^readonly PACKAGE_BYTES='([1-9][0-9]*)'$", driver, re.MULTILINE)
    sha_match = re.search(rb"^readonly PACKAGE_SHA256='([0-9a-f]{64})'$", driver, re.MULTILINE)
    if bytes_match is None or sha_match is None:
        fail("materialized driver package constants are absent")
    if len(package) != int(bytes_match.group(1)) or sha256(package).encode("ascii") != sha_match.group(1):
        fail("materialized driver package constants differ")
    return package


def render(template: bytes, package: bytes) -> bytes:
    for placeholder in (b"@@PACKAGE_BYTES@@", b"@@PACKAGE_SHA256@@", b"@@PACKAGE_BASE64@@"):
        if template.count(placeholder) != 1:
            fail(f"driver placeholder cardinality differs: {placeholder!r}")
    encoded = base64.b64encode(package)
    wrapped = b"\n".join(encoded[index : index + 76] for index in range(0, len(encoded), 76))
    driver = template.replace(b"@@PACKAGE_BYTES@@", str(len(package)).encode("ascii"))
    driver = driver.replace(b"@@PACKAGE_SHA256@@", sha256(package).encode("ascii"))
    return driver.replace(b"@@PACKAGE_BASE64@@", wrapped)


def descriptor(driver: bytes, package: bytes, status: str) -> dict[str, object]:
    return {
        "driver": {"bytes": len(driver), "path": str(DRIVER), "sha256": sha256(driver)},
        "package": {"bytes": len(package), "path": str(PACKAGE), "sha256": sha256(package)},
        "status": status,
    }


def audit() -> dict[str, object]:
    driver = stable(DRIVER, "materialized driver")
    expected = stable(PACKAGE, "qualification package")
    template = stable(TEMPLATE, "driver template")
    recovered = recover(driver)
    if recovered != expected:
        fail("materialized driver does not contain the exact sealed package")
    if driver != render(template, expected):
        fail("materialized driver differs from exact template reconstruction")
    if b"@@PACKAGE_" in driver or b"\r" in driver or not driver.endswith(b"\n"):
        fail("materialized driver lexical contract differs")
    return descriptor(driver, recovered, "materialized-driver-audit-passed")


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--mode", choices=("Build", "Audit"), default="Audit")
    args = parser.parse_args()
    result = build() if args.mode == "Build" else audit()
    print(json.dumps(result, sort_keys=True, separators=(",", ":")))


if __name__ == "__main__":
    main()
