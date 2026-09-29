#!/usr/bin/env python3
"""Forward-only correction of the deterministic G14 Attempt011 Q7 core.

This local-only generator authenticates the complete v7/v4 core and its frozen
G14 inputs, corrects the sole stale final-tmp-count diagnostic, and publishes a
new no-clobber qualifier v8, package builder v5, and deterministic GNU tar v5.
The byte-identical builder v7 is deliberately reused.  No network, SSH, repo
mutation, compilation, simulator/runtime, timing, or physical WSE execution is
performed or authorized.
"""

from __future__ import annotations

import hashlib
import os
import stat
import subprocess
import sys
import types
from pathlib import Path


ROOT = Path(__file__).resolve().parent

G14 = "dcddfd803a2a4a79b2e5f34eba4057dc243fb36f"
P14 = G14[:12]

V1_GENERATOR_NAME = "build-q7-attempt011-g14-core-v1-forward.py"
BUILDER_NAME = f"m4-run002-q7-build-{P14}-v7.py"
SOURCE_QUALIFIER_NAME = f"m4-run002-q7-qualify-{P14}-attempt-011-v7.sh"
QUALIFIER_NAME = f"m4-run002-q7-qualify-{P14}-attempt-011-v8.sh"
SOURCE_PACKAGE_BUILDER_NAME = "q7-attempt011-build-package-v4.py"
PACKAGE_BUILDER_NAME = "q7-attempt011-build-package-v5.py"
SOURCE_PACKAGE_TAR_NAME = (
    f"wafer-qeq-m4-q7-package-{P14}-attempt-011-v4.tar"
)
PACKAGE_TAR_NAME = f"wafer-qeq-m4-q7-package-{P14}-attempt-011-v5.tar"

V1_GENERATOR = ROOT / V1_GENERATOR_NAME
BUILDER = ROOT / BUILDER_NAME
SOURCE_QUALIFIER = ROOT / SOURCE_QUALIFIER_NAME
QUALIFIER = ROOT / QUALIFIER_NAME
SOURCE_PACKAGE_BUILDER = ROOT / SOURCE_PACKAGE_BUILDER_NAME
PACKAGE_BUILDER = ROOT / PACKAGE_BUILDER_NAME
SOURCE_PACKAGE_TAR = ROOT / SOURCE_PACKAGE_TAR_NAME
PACKAGE_TAR = ROOT / PACKAGE_TAR_NAME
TARGETS = (QUALIFIER, PACKAGE_BUILDER, PACKAGE_TAR)

SOURCE_IDENTITIES = {
    V1_GENERATOR_NAME: (
        46_031,
        "b4a9cb2c019ba8598acba5fe5250f7e9ec82140ac88d7bd482c25359638f0f5a",
    ),
    BUILDER_NAME: (
        117_525,
        "82519565f0c11557bd22d6e6782fc1a1e869bca163d0a04087307068780b5480",
    ),
    SOURCE_QUALIFIER_NAME: (
        205_826,
        "38978a65956507c19673314fe61c57ccb1432ebdd7b002838675ddb343e5a488",
    ),
    SOURCE_PACKAGE_BUILDER_NAME: (
        19_611,
        "39580e063182a0ec1696dc9a4c0261294486e3f83cfadd6afddff279d8b6e6d8",
    ),
    SOURCE_PACKAGE_TAR_NAME: (
        4_331_520,
        "974c92fa18914b0f2fa4b2fdfc26bc3ffd1b3028362b08f184f377fa3f0422c1",
    ),
}


def fail(message: str) -> None:
    raise SystemExit(f"ATTEMPT011_G14_CORE_V2_ERROR: {message}")


def digest(payload: bytes) -> str:
    return hashlib.sha256(payload).hexdigest()


def replace_exact(text: str, old: str, new: str, label: str) -> str:
    count = text.count(old)
    if count != 1:
        fail(f"{label}: expected one match, observed {count}")
    return text.replace(old, new, 1)


def replace_count(
    text: str, old: str, new: str, expected: int, label: str
) -> str:
    count = text.count(old)
    if count != expected:
        fail(f"{label}: expected {expected} matches, observed {count}")
    return text.replace(old, new)


def snapshot(metadata: os.stat_result) -> tuple[int, ...]:
    return (
        metadata.st_dev,
        metadata.st_ino,
        metadata.st_mode,
        metadata.st_nlink,
        metadata.st_size,
        metadata.st_mtime_ns,
        metadata.st_ctime_ns,
    )


def authenticated_bytes(
    path: Path,
    expected_size: int,
    expected_sha256: str,
    *,
    require_read_only: bool,
) -> bytes:
    try:
        before_metadata = path.lstat()
        before = snapshot(before_metadata)
        payload = path.read_bytes()
        after_metadata = path.lstat()
        after = snapshot(after_metadata)
    except OSError as exc:
        fail(f"could not authenticate {path.name}: {exc}")
    if (
        before != after
        or stat.S_ISLNK(before_metadata.st_mode)
        or not stat.S_ISREG(before_metadata.st_mode)
        or before_metadata.st_nlink != 1
        or len(payload) != expected_size
        or digest(payload) != expected_sha256
    ):
        fail(f"authenticated identity differs: {path.name}")
    attributes = getattr(before_metadata, "st_file_attributes", 0)
    if (
        require_read_only
        and hasattr(stat, "FILE_ATTRIBUTE_READONLY")
        and not attributes & stat.FILE_ATTRIBUTE_READONLY
    ):
        fail(f"authenticated artifact is not read-only: {path.name}")
    return payload


def strict_ascii_text(payload: bytes, label: str) -> str:
    if b"\0" in payload or b"\r" in payload or not payload.endswith(b"\n"):
        fail(f"{label} is not canonical LF text")
    try:
        return payload.decode("ascii")
    except UnicodeDecodeError as exc:
        fail(f"{label} is not strict ASCII: {exc}")


def load_module(payload: bytes, path: Path, module_name: str) -> types.ModuleType:
    module = types.ModuleType(module_name)
    module.__file__ = os.fspath(path)
    module.__package__ = ""
    sys.modules[module_name] = module
    try:
        exec(compile(payload, os.fspath(path), "exec"), module.__dict__)
    except Exception:
        sys.modules.pop(module_name, None)
        raise
    return module


def unload_module(module_name: str) -> None:
    sys.modules.pop(module_name, None)


def transform_qualifier(source: bytes) -> bytes:
    text = strict_ascii_text(source, SOURCE_QUALIFIER_NAME)
    text = replace_count(
        text,
        SOURCE_QUALIFIER_NAME,
        QUALIFIER_NAME,
        2,
        "qualifier current self-name",
    )
    text = replace_exact(
        text,
        "Final tmp count differs from 25.",
        "Final tmp count differs from 27.",
        "qualifier final tmp-count diagnostic",
    )
    payload = text.encode("ascii")
    required = (
        "readonly EXPECTED_BUILDER_TMP_COUNT='27'",
        "exact twenty-seven-file contract.",
        "Pre-builder tmp count differs from 27.",
        "Final tmp count differs from 27.",
        '"tests":583',
    )
    for token in required:
        if token not in text:
            fail(f"corrected qualifier lost required token: {token}")
    if SOURCE_QUALIFIER_NAME in text or "Final tmp count differs from 25." in text:
        fail("corrected qualifier retains a superseded current-context token")
    if len(payload) != len(source):
        fail("same-width qualifier correction unexpectedly changed byte length")
    return payload


def package_payloads(
    module: types.ModuleType,
    qualifier: bytes,
) -> list[tuple[object, bytes, object]]:
    payloads: list[tuple[object, bytes, object]] = []
    seen_qualifier = 0
    for member in module.MEMBERS:
        if member.archive_name == QUALIFIER_NAME:
            if (
                member.source != Path(QUALIFIER_NAME)
                or member.size != len(qualifier)
                or member.sha256 != digest(qualifier)
            ):
                fail("package qualifier member binding differs")
            payloads.append((member, qualifier, None))
            seen_qualifier += 1
        else:
            payload, source_snapshot = module.authenticate(member)
            payloads.append((member, payload, source_snapshot))
    if seen_qualifier != 1:
        fail(f"package qualifier member count differs: {seen_qualifier}")
    return payloads


def audit_source_package(module: types.ModuleType, expected_tar: bytes) -> None:
    payloads = []
    for member in module.MEMBERS:
        payload, source_snapshot = module.authenticate(member)
        payloads.append((member, payload, source_snapshot))
    rendered = module.render_gnu_archive(payloads)
    module.verify_expected_archive_identity(rendered, "v4 rerendered")
    module.audit_raw_gnu_archive(rendered, payloads)
    reopened = module.audit_archive(payloads)
    module.ensure_sources_unchanged(payloads)
    if rendered != expected_tar or reopened != expected_tar:
        fail("authenticated v4 tar differs from deterministic v4 rerender")


def render_archive_identity(package_source: str, qualifier: bytes) -> tuple[int, str]:
    module_name = "_attempt011_g14_package_v5_identity"
    module = load_module(package_source.encode("ascii"), PACKAGE_BUILDER, module_name)
    try:
        payloads = package_payloads(module, qualifier)
        rendered = module.render_gnu_archive(payloads)
        module.audit_raw_gnu_archive(rendered, payloads)
    finally:
        unload_module(module_name)
    return len(rendered), digest(rendered)


def transform_package_builder(source: bytes, qualifier: bytes) -> tuple[bytes, int, str]:
    text = strict_ascii_text(source, SOURCE_PACKAGE_BUILDER_NAME)
    text = replace_exact(
        text,
        f'OUTPUT = Path("{SOURCE_PACKAGE_TAR_NAME}")',
        f'OUTPUT = Path("{PACKAGE_TAR_NAME}")',
        "package output name",
    )
    text = replace_exact(
        text,
        "QUALIFIER_BYTES = 205826",
        f"QUALIFIER_BYTES = {len(qualifier)}",
        "package qualifier size",
    )
    text = replace_exact(
        text,
        'QUALIFIER_SHA256 = "38978a65956507c19673314fe61c57ccb1432ebdd7b002838675ddb343e5a488"',
        f'QUALIFIER_SHA256 = "{digest(qualifier)}"',
        "package qualifier hash",
    )
    text = replace_count(
        text,
        SOURCE_QUALIFIER_NAME,
        QUALIFIER_NAME,
        2,
        "package qualifier name",
    )
    text = replace_exact(
        text,
        "EXPECTED_ARCHIVE_BYTES = 4331520",
        "EXPECTED_ARCHIVE_BYTES = 0",
        "package archive-size placeholder",
    )
    text = replace_exact(
        text,
        '    "974c92fa18914b0f2fa4b2fdfc26bc3ffd1b3028362b08f184f377fa3f0422c1"',
        f'    "{"0" * 64}"',
        "package archive-hash placeholder",
    )
    archive_size, archive_sha256 = render_archive_identity(text, qualifier)
    text = replace_exact(
        text,
        "EXPECTED_ARCHIVE_BYTES = 0",
        f"EXPECTED_ARCHIVE_BYTES = {archive_size}",
        "package archive size",
    )
    text = replace_exact(
        text,
        f'    "{"0" * 64}"',
        f'    "{archive_sha256}"',
        "package archive hash",
    )
    payload = text.encode("ascii")
    try:
        compile(payload, PACKAGE_BUILDER_NAME, "exec")
    except SyntaxError as exc:
        fail(f"corrected package builder syntax error: {exc}")
    final_size, final_sha256 = render_archive_identity(text, qualifier)
    if (final_size, final_sha256) != (archive_size, archive_sha256):
        fail("final package-builder render identity changed")
    if (
        SOURCE_QUALIFIER_NAME in text
        or SOURCE_PACKAGE_TAR_NAME in text
        or SOURCE_IDENTITIES[SOURCE_QUALIFIER_NAME][1] in text
        or SOURCE_IDENTITIES[SOURCE_PACKAGE_TAR_NAME][1] in text
    ):
        fail("corrected package builder retains a superseded current identity")
    return payload, archive_size, archive_sha256


def publish(path: Path, payload: bytes) -> None:
    flags = os.O_WRONLY | os.O_CREAT | os.O_EXCL
    if hasattr(os, "O_BINARY"):
        flags |= os.O_BINARY
    try:
        descriptor = os.open(path, flags, 0o400)
    except OSError as exc:
        fail(f"could not exclusively create {path.name}: {exc}")
    try:
        with os.fdopen(descriptor, "wb", closefd=True) as output:
            if output.write(payload) != len(payload):
                fail(f"short write: {path.name}")
            output.flush()
            os.fsync(output.fileno())
    except Exception:
        try:
            path.unlink()
        except OSError:
            pass
        raise
    path.chmod(stat.S_IREAD)
    if path.read_bytes() != payload:
        fail(f"published payload differs: {path.name}")


def run(argv: list[str]) -> subprocess.CompletedProcess[bytes]:
    return subprocess.run(
        argv,
        cwd=ROOT,
        check=False,
        stdin=subprocess.DEVNULL,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
    )


def main() -> None:
    os.chdir(ROOT)
    collisions = [path.name for path in TARGETS if path.exists() or path.is_symlink()]
    if collisions:
        fail(f"forward-only target collision: {', '.join(collisions)}")

    v1_payload = authenticated_bytes(
        V1_GENERATOR,
        *SOURCE_IDENTITIES[V1_GENERATOR_NAME],
        require_read_only=False,
    )
    builder = authenticated_bytes(
        BUILDER,
        *SOURCE_IDENTITIES[BUILDER_NAME],
        require_read_only=True,
    )
    source_qualifier = authenticated_bytes(
        SOURCE_QUALIFIER,
        *SOURCE_IDENTITIES[SOURCE_QUALIFIER_NAME],
        require_read_only=True,
    )
    source_package = authenticated_bytes(
        SOURCE_PACKAGE_BUILDER,
        *SOURCE_IDENTITIES[SOURCE_PACKAGE_BUILDER_NAME],
        require_read_only=True,
    )
    source_tar = authenticated_bytes(
        SOURCE_PACKAGE_TAR,
        *SOURCE_IDENTITIES[SOURCE_PACKAGE_TAR_NAME],
        require_read_only=True,
    )

    v1_name = "_attempt011_g14_core_v1_authenticated"
    v1 = load_module(v1_payload, V1_GENERATOR, v1_name)
    try:
        v1.validate_frozen_inputs()
    finally:
        unload_module(v1_name)

    source_package_name = "_attempt011_g14_package_v4_authenticated"
    source_package_module = load_module(
        source_package, SOURCE_PACKAGE_BUILDER, source_package_name
    )
    try:
        audit_source_package(source_package_module, source_tar)
    finally:
        unload_module(source_package_name)

    qualifier = transform_qualifier(source_qualifier)
    package_builder, archive_size, archive_sha256 = transform_package_builder(
        source_package, qualifier
    )

    publish(QUALIFIER, qualifier)
    publish(PACKAGE_BUILDER, package_builder)
    completed = run([sys.executable, "-B", os.fspath(PACKAGE_BUILDER)])
    if completed.returncode != 0:
        fail(
            f"package builder failed status={completed.returncode} "
            f"stdout={completed.stdout!r} stderr={completed.stderr!r}"
        )
    archive = PACKAGE_TAR.read_bytes()
    if len(archive) != archive_size or digest(archive) != archive_sha256:
        fail("published corrected archive identity differs")
    PACKAGE_TAR.chmod(stat.S_IREAD)

    final_builder = authenticated_bytes(
        BUILDER,
        *SOURCE_IDENTITIES[BUILDER_NAME],
        require_read_only=True,
    )
    if final_builder != builder:
        fail("reused builder changed during corrected generation")

    print(
        "ATTEMPT011_G14_CORE_CORRECTED "
        f"builder_reused={BUILDER_NAME}:{len(builder)}:{digest(builder)} "
        f"qualifier={QUALIFIER_NAME}:{len(qualifier)}:{digest(qualifier)} "
        f"package_builder={PACKAGE_BUILDER_NAME}:{len(package_builder)}:"
        f"{digest(package_builder)} "
        f"tar={PACKAGE_TAR_NAME}:{archive_size}:{archive_sha256} "
        f"supersedes={SOURCE_QUALIFIER_NAME},{SOURCE_PACKAGE_BUILDER_NAME},"
        f"{SOURCE_PACKAGE_TAR_NAME}"
    )
    print("NETWORK_EXECUTED=false SSH_EXECUTED=false")


if __name__ == "__main__":
    main()
