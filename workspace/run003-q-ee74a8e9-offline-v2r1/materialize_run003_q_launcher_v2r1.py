#!/usr/bin/env python3
"""Materialize the one-shot launcher with exact sealed transport identities."""

from __future__ import annotations

import argparse
import hashlib
import json
import os
from pathlib import Path
import stat


HERE = Path(__file__).resolve().parent
TEMPLATE = HERE / "run003_q_launch_once_v2r1.template.py"
DRIVER = HERE / "run003_q_one_connection_driver_v2r1.materialized.sh"
PACKAGE = HERE / "wafer-qeq-run003-q-package-ee74a8e959cc-v2r1.tar"
LAUNCHER = HERE / "run003_q_launch_once_v2r1.final.py"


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


def expected_replacements(driver: bytes, package: bytes) -> dict[bytes, bytes]:
    return {
        b"@@DRIVER_BYTES@@": str(len(driver)).encode("ascii"),
        b"@@DRIVER_SHA256@@": sha256(driver).encode("ascii"),
        b"@@PACKAGE_BYTES@@": str(len(package)).encode("ascii"),
        b"@@PACKAGE_SHA256@@": sha256(package).encode("ascii"),
    }


def render(template: bytes, driver: bytes, package: bytes) -> bytes:
    launcher = template
    for placeholder, replacement in expected_replacements(driver, package).items():
        if launcher.count(placeholder) != 1:
            fail(f"launcher placeholder cardinality differs: {placeholder!r}")
        launcher = launcher.replace(placeholder, replacement)
    return launcher


def build() -> dict[str, object]:
    if LAUNCHER.exists() or LAUNCHER.is_symlink():
        fail("refusing to overwrite launcher")
    template = stable(TEMPLATE, "launcher template")
    driver = stable(DRIVER, "materialized driver")
    package = stable(PACKAGE, "qualification package")
    launcher = render(template, driver, package)
    if b"@@" in launcher or b"\r" in launcher or not launcher.endswith(b"\n"):
        fail("materialized launcher lexical contract differs")
    with LAUNCHER.open("xb") as output:
        view = memoryview(launcher)
        while view:
            written = output.write(view)
            if written is None or written <= 0:
                fail("short launcher write")
            view = view[written:]
        output.flush()
        os.fsync(output.fileno())
    os.chmod(LAUNCHER, stat.S_IREAD)
    return descriptor(launcher, driver, package, "launcher-created")


def descriptor(launcher: bytes, driver: bytes, package: bytes, status: str) -> dict[str, object]:
    return {
        "driver": {"bytes": len(driver), "sha256": sha256(driver)},
        "launcher": {"bytes": len(launcher), "path": str(LAUNCHER), "sha256": sha256(launcher)},
        "package": {"bytes": len(package), "sha256": sha256(package)},
        "status": status,
    }


def audit() -> dict[str, object]:
    launcher = stable(LAUNCHER, "launcher")
    driver = stable(DRIVER, "materialized driver")
    package = stable(PACKAGE, "qualification package")
    template = stable(TEMPLATE, "launcher template")
    if launcher != render(template, driver, package):
        fail("launcher differs from exact template reconstruction")
    if b"@@" in launcher:
        fail("launcher retains a placeholder")
    return descriptor(launcher, driver, package, "launcher-audit-passed")


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--mode", choices=("Build", "Audit"), default="Audit")
    args = parser.parse_args()
    result = build() if args.mode == "Build" else audit()
    print(json.dumps(result, sort_keys=True, separators=(",", ":")))


if __name__ == "__main__":
    main()
