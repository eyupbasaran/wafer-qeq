#!/usr/bin/env python3
"""Build the forward-only local G14 Attempt012 core package.

This is an unfrozen fallback.  It preserves the 17-member Attempt011 package
shape, advances only the current attempt namespace/builder identity, and moves
the existing Q4_REL declaration ahead of its first nounset-protected use.
It performs no network or subprocess work.
"""

from __future__ import annotations

import hashlib
import os
import sys
import types
from pathlib import Path


ROOT = Path(__file__).resolve().parent
SOURCE_QUALIFIER = ROOT / "m4-run002-q7-qualify-dcddfd803a2a-attempt-011-v8.sh"
SOURCE_BUILDER = ROOT / "m4-run002-q7-build-dcddfd803a2a-v7.py"
SOURCE_PACKAGE_BUILDER = ROOT / "q7-attempt011-build-package-v5.py"

QUALIFIER = ROOT / "m4-run002-q7-qualify-dcddfd803a2a-attempt-012-v2.sh"
BUILDER = ROOT / "m4-run002-q7-build-dcddfd803a2a-v8.py"
PACKAGE_BUILDER = ROOT / "q7-attempt012-build-package-v2.py"
PACKAGE_TAR = ROOT / "wafer-qeq-m4-q7-package-dcddfd803a2a-attempt-012-v2.tar"

INPUTS = {
    SOURCE_QUALIFIER: (
        205_826,
        "6bec9833bc603c7f7d22a66bb73bd6e9a7ea7c62dadce176ca01edce761b186d",
    ),
    SOURCE_BUILDER: (
        117_525,
        "82519565f0c11557bd22d6e6782fc1a1e869bca163d0a04087307068780b5480",
    ),
    SOURCE_PACKAGE_BUILDER: (
        19_611,
        "dffc62658b992086faa51f8761a8e63eee1c1189744624b1b2fa00aff29a2e67",
    ),
}

Q4_DEFINITION = (
    "readonly Q4_REL='provenance/qualifications/"
    "m4_sparse_multicast_run002_preactivation_v7.json'"
)
Q4_FIRST_USE = (
    'readonly UNLAUNCHED_ATTEMPT010_Q7="${UNLAUNCHED_ATTEMPT010_ROOT}/${Q4_REL}"'
)


def fail(message: str) -> None:
    raise SystemExit(f"ATTEMPT012_MINIMAL_FALLBACK_ERROR: {message}")


def digest(payload: bytes) -> str:
    return hashlib.sha256(payload).hexdigest()


def authenticated(path: Path) -> bytes:
    expected_size, expected_sha = INPUTS[path]
    before = path.lstat()
    if path.is_symlink() or not path.is_file() or before.st_nlink != 1:
        fail(f"input is not a single-link regular non-symlink: {path.name}")
    payload = path.read_bytes()
    after = path.lstat()
    if (
        before.st_dev,
        before.st_ino,
        before.st_size,
        before.st_mtime_ns,
        before.st_ctime_ns,
        before.st_nlink,
    ) != (
        after.st_dev,
        after.st_ino,
        after.st_size,
        after.st_mtime_ns,
        after.st_ctime_ns,
        after.st_nlink,
    ):
        fail(f"input changed while read: {path.name}")
    if len(payload) != expected_size or digest(payload) != expected_sha:
        fail(f"input identity differs: {path.name}")
    return payload


def replace_exact(text: str, old: str, new: str, count: int, label: str) -> str:
    observed = text.count(old)
    if observed != count:
        fail(f"{label} count differs: expected={count} observed={observed}")
    return text.replace(old, new)


def transform_qualifier(source: bytes, builder: bytes) -> bytes:
    text = source.decode("ascii")
    if text.count(Q4_DEFINITION) != 1 or text.count(Q4_FIRST_USE) != 1:
        fail("Q4 relocation anchors differ")
    text = text.replace(Q4_DEFINITION + "\n", "", 1)
    text = text.replace(Q4_FIRST_USE, Q4_DEFINITION + "\n" + Q4_FIRST_USE, 1)
    text = replace_exact(text, "attempt-011", "attempt-012", 42, "qualifier lower namespace")
    text = replace_exact(text, "Attempt-011", "Attempt-012", 10, "qualifier title namespace")
    text = replace_exact(
        text,
        "m4-run002-q7-build-dcddfd803a2a-v7.py",
        "m4-run002-q7-build-dcddfd803a2a-v8.py",
        2,
        "qualifier builder basename",
    )
    text = replace_exact(
        text,
        "m4-run002-q7-qualify-dcddfd803a2a-attempt-012-v8.sh",
        QUALIFIER.name,
        2,
        "qualifier self basename",
    )
    text = replace_exact(
        text,
        "82519565f0c11557bd22d6e6782fc1a1e869bca163d0a04087307068780b5480",
        digest(builder),
        1,
        "qualifier expected builder hash",
    )
    if text.count(Q4_DEFINITION) != 1 or text.index(Q4_DEFINITION) > text.index(Q4_FIRST_USE):
        fail("Q4 declaration is not unique and before first use")
    payload = text.encode("ascii")
    if len(payload) != len(source):
        fail("qualifier byte length changed")
    return payload


def transform_builder(source: bytes) -> bytes:
    text = source.decode("ascii")
    text = replace_exact(text, "attempt-011", "attempt-012", 5, "builder namespace")
    text = replace_exact(text, '"attempt": 11', '"attempt": 12', 2, "builder attempt scalar")
    text = replace_exact(
        text,
        "m4-run002-q7-build-dcddfd803a2a-v7.py",
        "m4-run002-q7-build-dcddfd803a2a-v8.py",
        1,
        "builder self basename",
    )
    payload = text.encode("ascii")
    if len(payload) != len(source):
        fail("builder byte length changed")
    compile(payload, BUILDER.name, "exec")
    return payload


def load_module(source: bytes, name: str) -> types.ModuleType:
    module = types.ModuleType(name)
    module.__file__ = str(PACKAGE_BUILDER)
    module.__package__ = ""
    sys.modules[name] = module
    try:
        exec(compile(source, str(PACKAGE_BUILDER), "exec"), module.__dict__)
    except BaseException:
        sys.modules.pop(name, None)
        raise
    return module


def package_template(source: bytes, qualifier: bytes, builder: bytes) -> bytes:
    text = source.decode("ascii")
    text = replace_exact(text, "attempt-011", "attempt-012", 4, "package namespace")
    text = replace_exact(text, "ATTEMPT011", "ATTEMPT012", 2, "package status namespace")
    text = replace_exact(
        text,
        "wafer-qeq-m4-q7-package-dcddfd803a2a-attempt-012-v5.tar",
        PACKAGE_TAR.name,
        1,
        "package output basename",
    )
    text = replace_exact(
        text,
        "m4-run002-q7-qualify-dcddfd803a2a-attempt-012-v8.sh",
        QUALIFIER.name,
        2,
        "package qualifier basename",
    )
    text = replace_exact(
        text,
        "m4-run002-q7-build-dcddfd803a2a-v7.py",
        BUILDER.name,
        2,
        "package builder-member basename",
    )
    text = replace_exact(
        text,
        'QUALIFIER_SHA256 = "6bec9833bc603c7f7d22a66bb73bd6e9a7ea7c62dadce176ca01edce761b186d"',
        f'QUALIFIER_SHA256 = "{digest(qualifier)}"',
        1,
        "package qualifier hash",
    )
    text = replace_exact(
        text,
        '        "82519565f0c11557bd22d6e6782fc1a1e869bca163d0a04087307068780b5480",',
        f'        "{digest(builder)}",',
        1,
        "package builder-member hash",
    )
    text = replace_exact(
        text,
        "EXPECTED_ARCHIVE_BYTES = 4331520",
        "EXPECTED_ARCHIVE_BYTES = 0",
        1,
        "archive byte placeholder",
    )
    text = replace_exact(
        text,
        '    "0ded8bd71a9ed93e6b404c7c347556fe2bcc7e651a5465baacbe9d19bde19a14"',
        '    "' + ("0" * 64) + '"',
        1,
        "archive hash placeholder",
    )
    payload = text.encode("ascii")
    compile(payload, PACKAGE_BUILDER.name, "exec")
    return payload


def render_tar(template: bytes, qualifier: bytes, builder: bytes) -> bytes:
    name = "_attempt012_minimal_package_template"
    module = load_module(template, name)
    try:
        payloads = []
        inherited = []
        for member in module.MEMBERS:
            if member.archive_name == QUALIFIER.name:
                item = (member, qualifier, None)
            elif member.archive_name == BUILDER.name:
                item = (member, builder, None)
            else:
                payload, snapshot = module.authenticate(member)
                item = (member, payload, snapshot)
                inherited.append(item)
            payloads.append(item)
        output = module.render_gnu_archive(payloads)
        module.audit_raw_gnu_archive(output, payloads)
        module.ensure_sources_unchanged(inherited)
        return output
    finally:
        sys.modules.pop(name, None)


def finalize_package_builder(template: bytes, archive: bytes) -> bytes:
    text = template.decode("ascii")
    text = replace_exact(
        text,
        "EXPECTED_ARCHIVE_BYTES = 0",
        f"EXPECTED_ARCHIVE_BYTES = {len(archive)}",
        1,
        "archive bytes",
    )
    text = replace_exact(
        text,
        '    "' + ("0" * 64) + '"',
        f'    "{digest(archive)}"',
        1,
        "archive hash",
    )
    payload = text.encode("ascii")
    compile(payload, PACKAGE_BUILDER.name, "exec")
    return payload


def publish(path: Path, payload: bytes) -> None:
    try:
        with path.open("xb") as stream:
            if stream.write(payload) != len(payload):
                fail(f"short write: {path.name}")
            stream.flush()
            os.fsync(stream.fileno())
    except FileExistsError:
        fail(f"refusing to overwrite: {path.name}")


def main() -> None:
    for output in (QUALIFIER, PACKAGE_BUILDER, PACKAGE_TAR):
        if output.exists() or output.is_symlink():
            fail(f"output already exists: {output.name}")
    qualifier_source = authenticated(SOURCE_QUALIFIER)
    builder_source = authenticated(SOURCE_BUILDER)
    package_source = authenticated(SOURCE_PACKAGE_BUILDER)
    builder = transform_builder(builder_source)
    qualifier = transform_qualifier(qualifier_source, builder)
    builder_already_present = BUILDER.exists() or BUILDER.is_symlink()
    if builder_already_present:
        if BUILDER.is_symlink() or not BUILDER.is_file() or BUILDER.read_bytes() != builder:
            fail(f"existing builder differs: {BUILDER.name}")
    template = package_template(package_source, qualifier, builder)
    archive = render_tar(template, qualifier, builder)
    package_builder = finalize_package_builder(template, archive)
    final_module_name = "_attempt012_minimal_package_final"
    final_module = load_module(package_builder, final_module_name)
    try:
        if (
            final_module.EXPECTED_ARCHIVE_BYTES != len(archive)
            or final_module.EXPECTED_ARCHIVE_SHA256 != digest(archive)
            or len(final_module.MEMBERS) != 17
        ):
            fail("final package-builder bindings differ")
    finally:
        sys.modules.pop(final_module_name, None)
    publish(QUALIFIER, qualifier)
    if not builder_already_present:
        publish(BUILDER, builder)
    publish(PACKAGE_BUILDER, package_builder)
    publish(PACKAGE_TAR, archive)
    print(
        "ATTEMPT012_MINIMAL_FALLBACK_CREATED "
        f"qualifier={QUALIFIER.name}:{len(qualifier)}:{digest(qualifier)} "
        f"builder={BUILDER.name}:{len(builder)}:{digest(builder)} "
        f"package_builder={PACKAGE_BUILDER.name}:{len(package_builder)}:{digest(package_builder)} "
        f"tar={PACKAGE_TAR.name}:{len(archive)}:{digest(archive)} "
        "network_used=false subprocess_used=false frozen=false"
    )


if __name__ == "__main__":
    main()
