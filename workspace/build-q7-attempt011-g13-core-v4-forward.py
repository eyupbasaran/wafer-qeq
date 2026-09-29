#!/usr/bin/env python3
"""Forward-only repair of attempt-011 for a sole-HEAD G13 bundle."""

from __future__ import annotations

import hashlib
import os
import stat
import subprocess
import sys
import types
from pathlib import Path


ROOT = Path(__file__).resolve().parent
SOURCE_BUILDER = ROOT / "m4-run002-q7-build-63b7b66052e0-v5.py"
SOURCE_QUALIFIER = ROOT / "m4-run002-q7-qualify-63b7b66052e0-attempt-011-v5.sh"
SOURCE_PACKAGE_BUILDER = ROOT / "q7-attempt011-build-package-v2.py"

BUILDER_NAME = "m4-run002-q7-build-63b7b66052e0-v6.py"
QUALIFIER_NAME = "m4-run002-q7-qualify-63b7b66052e0-attempt-011-v6.sh"
PACKAGE_BUILDER_NAME = "q7-attempt011-build-package-v3.py"
PACKAGE_TAR_NAME = "wafer-qeq-m4-q7-package-63b7b66052e0-attempt-011-v3.tar"

BUILDER = ROOT / BUILDER_NAME
QUALIFIER = ROOT / QUALIFIER_NAME
PACKAGE_BUILDER = ROOT / PACKAGE_BUILDER_NAME
PACKAGE_TAR = ROOT / PACKAGE_TAR_NAME
TARGETS = (BUILDER, QUALIFIER, PACKAGE_BUILDER, PACKAGE_TAR)

ABSENCE_SHA256 = "efc0231a7a22558db677da41d72136c6bf46c9859547925ac2e63f92c984d3a4"


def fail(message: str) -> None:
    raise SystemExit(f"ATTEMPT011_SOLE_HEAD_CORE_ERROR: {message}")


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


def read_authenticated(path: Path, size: int, sha256: str) -> str:
    try:
        before = path.lstat()
        payload = path.read_bytes()
        after = path.lstat()
    except OSError as exc:
        fail(f"could not read {path.name}: {exc}")
    before_key = (
        before.st_dev,
        before.st_ino,
        before.st_mode,
        before.st_nlink,
        before.st_size,
        before.st_mtime_ns,
    )
    after_key = (
        after.st_dev,
        after.st_ino,
        after.st_mode,
        after.st_nlink,
        after.st_size,
        after.st_mtime_ns,
    )
    if (
        before_key != after_key
        or stat.S_ISLNK(before.st_mode)
        or not stat.S_ISREG(before.st_mode)
        or before.st_nlink != 1
        or len(payload) != size
        or hashlib.sha256(payload).hexdigest() != sha256
    ):
        fail(f"authenticated source identity differs: {path.name}")
    return payload.decode("utf-8")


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


def transform_builder(source: str) -> str:
    text = replace_exact(
        source,
        'BUILDER_NAME = "m4-run002-q7-build-63b7b66052e0-v5.py"',
        f'BUILDER_NAME = "{BUILDER_NAME}"',
        "builder forward-only name",
    )
    current_g13_labels = (
        ("G12 governance {label} is malformed", "G13 governance {label} is malformed"),
        ("G12 governance lineage is inconsistent", "G13 governance lineage is inconsistent"),
        ("G12 governance bundle name differs", "G13 governance bundle name differs"),
        ("G12 governance bundle identity is malformed", "G13 governance bundle identity is malformed"),
        ("G12 builder name differs", "G13 builder name differs"),
        ("namespace differs from the G12 commit prefix", "namespace differs from the G13 commit prefix"),
        ("G12 activation-gate identity differs", "G13 activation-gate identity differs"),
        ("_waferqeq_frozen_g12_gate", "_waferqeq_frozen_g13_gate"),
        ("cannot load frozen G12 activation gate", "cannot load frozen G13 activation gate"),
        ("G12 focused-test count is not frozen", "G13 focused-test count is not frozen"),
        ("probe governance commit differs from frozen G12", "probe governance commit differs from frozen G13"),
        ("G12 container-bind ledger schema differs", "G13 container-bind ledger schema differs"),
        ("G12 container-bind role is malformed", "G13 container-bind role is malformed"),
        ("packed G12 branch reference differs", "packed G13 branch reference differs"),
        ("repository HEAD is neither detached G12 nor a branch reference", "repository HEAD is neither detached G13 nor a branch reference"),
        ("repository HEAD differs from frozen G12", "repository HEAD differs from frozen G13"),
        ("G12 wrapper identity differs", "G13 wrapper identity differs"),
        ("G12 governance-test identity differs", "G13 governance-test identity differs"),
        ("build governance commit differs from frozen G12", "build governance commit differs from frozen G13"),
    )
    for old, new in current_g13_labels:
        text = replace_exact(text, old, new, f"builder diagnostic: {old}")
    return text


def transform_qualifier(source: str, builder_size: int, builder_sha256: str) -> str:
    text = replace_count(
        source,
        "m4-run002-q7-qualify-63b7b66052e0-attempt-011-v5.sh",
        QUALIFIER_NAME,
        2,
        "qualifier forward-only name",
    )
    text = replace_count(
        text,
        "m4-run002-q7-build-63b7b66052e0-v5.py",
        BUILDER_NAME,
        2,
        "builder forward-only name in qualifier",
    )
    text = replace_exact(
        text,
        "readonly EXPECTED_BUILDER_SHA256='9063c9b72ce514c48bc4d9a78c727ab1e62a5502b151795a3fd9ca94b83223b7'\n"
        "readonly EXPECTED_BUILDER_BYTES='115215'",
        f"readonly EXPECTED_BUILDER_SHA256='{builder_sha256}'\n"
        f"readonly EXPECTED_BUILDER_BYTES='{builder_size}'",
        "qualifier builder identity",
    )
    text = replace_exact(
        text,
        "readonly EXPECTED_PRIVATE_IPV4='172.31.47.234'",
        "readonly EXPECTED_PRIVATE_IPV4='172.31.47.234'\n"
        f"readonly EXPECTED_UNLAUNCHED_ATTEMPT010_ABSENCE_SHA256='{ABSENCE_SHA256}'",
        "frozen attempt010 absence digest",
    )
    text = replace_exact(
        text,
        "# Compiler-free Q7 attempt-011 qualification for the exact G12 governance commit.",
        "# Compiler-free Q7 attempt-011 qualification for the exact G13 governance commit.",
        "qualifier governance header",
    )
    for old, new in (
        ("G12 worktree has a visible change.", "G13 worktree has a visible change."),
        ("G12 worktree has an unstaged tracked change.", "G13 worktree has an unstaged tracked change."),
        ("G12 worktree has a staged tracked change.", "G13 worktree has a staged tracked change."),
        ("these tracked G12 members above.", "these tracked G13 members above."),
        ("Dataset destination is not ignored by frozen G12.", "Dataset destination is not ignored by frozen G13."),
        ("Gate-E destination is not ignored by frozen G12.", "Gate-E destination is not ignored by frozen G13."),
        ("Attempt-011 Q7 evidence destination is not ignored by frozen G12.", "Attempt-011 Q7 evidence destination is not ignored by frozen G13."),
    ):
        text = replace_exact(text, old, new, f"qualifier diagnostic: {old}")
    old_bundle_heads = '''[[ "$(mode_file "${BUNDLE}")" == '400' ]] || die 'G12 bundle mode differs from 0400.'
[[ "$(/usr/bin/stat -c '%U:%G:%h' -- "${BUNDLE}")" == 'ubuntu:ubuntu:1' ]] \\
  || die 'G12 bundle owner or link count differs.'
BUNDLE_HEADS="$(/usr/bin/git bundle list-heads "${BUNDLE}")" \\
  || die 'Could not enumerate G12 bundle heads.'
readonly BUNDLE_HEADS
[[ "${BUNDLE_HEADS}" == "${G13} refs/heads/${BRANCH}" ]] \\
  || die 'G12 bundle does not contain exactly the sole frozen branch ref.'
'''
    new_bundle_heads = '''[[ "$(mode_file "${BUNDLE}")" == '400' ]] || die 'G13 bundle mode differs from 0400.'
[[ "$(/usr/bin/stat -c '%U:%G:%h' -- "${BUNDLE}")" == 'ubuntu:ubuntu:1' ]] \\
  || die 'G13 bundle owner or link count differs.'
BUNDLE_HEADS="$(/usr/bin/git bundle list-heads "${BUNDLE}")" \\
  || die 'Could not enumerate G13 bundle heads.'
readonly BUNDLE_HEADS
[[ "${BUNDLE_HEADS}" == "${G13} HEAD" ]] \\
  || die 'G13 bundle does not contain exactly the sole frozen HEAD ref.'
'''
    text = replace_exact(
        text, old_bundle_heads, new_bundle_heads, "sole-HEAD bundle contract"
    )
    text = replace_exact(
        text,
        '/usr/bin/git clone --no-checkout --no-local --branch "${BRANCH}" -- "${BUNDLE}" "${ROOT}"',
        '/usr/bin/git clone --no-checkout --no-local -- "${BUNDLE}" "${ROOT}"',
        "sole-HEAD clone",
    )
    text = replace_exact(
        text,
        '/usr/bin/git -C "${ROOT}" checkout "${BRANCH}"',
        '/usr/bin/git -C "${ROOT}" checkout -b "${BRANCH}" "${G13}"',
        "authenticated local branch creation",
    )
    old_remote_ref = '''[[ "$(/usr/bin/git -C "${ROOT}" rev-parse "refs/remotes/origin/${BRANCH}")" == "${G13}" ]] \\
  || die 'Bundle branch ref is not G13.'
'''
    new_remote_ref = '''POST_CLONE_BUNDLE_HEADS="$(/usr/bin/git bundle list-heads "${BUNDLE}")" \\
  || die 'Could not re-enumerate G13 bundle heads after local branch creation.'
readonly POST_CLONE_BUNDLE_HEADS
[[ "${POST_CLONE_BUNDLE_HEADS}" == "${BUNDLE_HEADS}" \\
    && "${POST_CLONE_BUNDLE_HEADS}" == "${G13} HEAD" ]] \\
  || die 'G13 sole-HEAD bundle identity changed during clone.'
SOURCE_REF_INVENTORY="$(/usr/bin/git -C "${ROOT}" show-ref)" \\
  || die 'Could not enumerate source refs after local branch creation.'
readonly SOURCE_REF_INVENTORY
[[ "${SOURCE_REF_INVENTORY}" == "${G13} refs/heads/${BRANCH}" ]] \\
  || die 'Source ref inventory is not exactly the authenticated local G13 branch.'
'''
    text = replace_exact(
        text,
        old_remote_ref,
        new_remote_ref,
        "remove impossible remote branch assertion",
    )
    old_before = '''readonly UNLAUNCHED_ATTEMPT010_ABSENCE_BEFORE
[[ "${UNLAUNCHED_ATTEMPT010_ABSENCE_BEFORE}" =~ ^[0-9a-f]{64}$ ]] || die 'Unlaunched attempt-010 absence digest is malformed.'
'''
    new_before = '''readonly UNLAUNCHED_ATTEMPT010_ABSENCE_BEFORE
[[ "${UNLAUNCHED_ATTEMPT010_ABSENCE_BEFORE}" =~ ^[0-9a-f]{64}$ ]] || die 'Unlaunched attempt-010 absence digest is malformed.'
[[ "${UNLAUNCHED_ATTEMPT010_ABSENCE_BEFORE}" == "${EXPECTED_UNLAUNCHED_ATTEMPT010_ABSENCE_SHA256}" ]] \\
  || die 'Unlaunched attempt-010 seven-path absence digest differs from the frozen contract.'
'''
    text = replace_exact(
        text, old_before, new_before, "prelaunch attempt010 absence binding"
    )
    text = replace_exact(
        text,
        '[[ "${UNLAUNCHED_ATTEMPT010_ABSENCE_AFTER}" == "${UNLAUNCHED_ATTEMPT010_ABSENCE_BEFORE}" ]] || die \'Unlaunched attempt-010 namespace absences changed during attempt-011.\'',
        '[[ "${UNLAUNCHED_ATTEMPT010_ABSENCE_AFTER}" == "${EXPECTED_UNLAUNCHED_ATTEMPT010_ABSENCE_SHA256}" \\\n'
        '    && "${UNLAUNCHED_ATTEMPT010_ABSENCE_AFTER}" == "${UNLAUNCHED_ATTEMPT010_ABSENCE_BEFORE}" ]] \\\n'
        "  || die 'Unlaunched attempt-010 namespace absences changed during attempt-011.'",
        "postlaunch attempt010 absence binding",
    )
    return text


def render_archive_for_identity(package_source: str) -> tuple[int, str]:
    module_name = "_attempt011_package_v3_identity"
    module = types.ModuleType(module_name)
    module.__file__ = str(PACKAGE_BUILDER)
    sys.modules[module_name] = module
    try:
        exec(compile(package_source, str(PACKAGE_BUILDER), "exec"), module.__dict__)
        payloads = []
        for member in module.MEMBERS:
            payload, snapshot = module.authenticate(member)
            payloads.append((member, payload, snapshot))
        rendered = module.render_gnu_archive(payloads)
        module.audit_raw_gnu_archive(rendered, payloads)
    finally:
        sys.modules.pop(module_name, None)
    return len(rendered), hashlib.sha256(rendered).hexdigest()


def transform_package_builder(
    source: str,
    qualifier_size: int,
    qualifier_sha256: str,
    builder_size: int,
    builder_sha256: str,
) -> tuple[str, int, str]:
    text = replace_exact(
        source,
        'OUTPUT = Path("wafer-qeq-m4-q7-package-63b7b66052e0-attempt-011-v2.tar")',
        f'OUTPUT = Path("{PACKAGE_TAR_NAME}")',
        "package tar forward-only name",
    )
    text = replace_exact(
        text,
        "QUALIFIER_BYTES = 202758",
        f"QUALIFIER_BYTES = {qualifier_size}",
        "qualifier size in package builder",
    )
    text = replace_exact(
        text,
        'QUALIFIER_SHA256 = "7be486074fa619b6302dca9eb34da1d5408907434f1aaee2eccd999a3666c962"',
        f'QUALIFIER_SHA256 = "{qualifier_sha256}"',
        "qualifier hash in package builder",
    )
    text = replace_count(
        text,
        "m4-run002-q7-qualify-63b7b66052e0-attempt-011-v5.sh",
        QUALIFIER_NAME,
        2,
        "qualifier name in package builder",
    )
    text = replace_count(
        text,
        "m4-run002-q7-build-63b7b66052e0-v5.py",
        BUILDER_NAME,
        2,
        "builder name in package builder",
    )
    text = replace_exact(
        text,
        "        115215,\n"
        '        "9063c9b72ce514c48bc4d9a78c727ab1e62a5502b151795a3fd9ca94b83223b7",',
        f"        {builder_size},\n        \"{builder_sha256}\",",
        "builder identity in package builder",
    )
    text = replace_exact(
        text,
        "EXPECTED_ARCHIVE_BYTES = 4321280",
        "EXPECTED_ARCHIVE_BYTES = 0",
        "archive size placeholder",
    )
    text = replace_exact(
        text,
        '    "0ccdd830907c28631041c34377e2a53aa248f676848f2bbfaac711c08ca533ff"',
        f'    "{"0" * 64}"',
        "archive hash placeholder",
    )
    archive_size, archive_sha256 = render_archive_for_identity(text)
    text = replace_exact(
        text,
        "EXPECTED_ARCHIVE_BYTES = 0",
        f"EXPECTED_ARCHIVE_BYTES = {archive_size}",
        "archive size",
    )
    text = replace_exact(
        text,
        f'    "{"0" * 64}"',
        f'    "{archive_sha256}"',
        "archive hash",
    )
    return text, archive_size, archive_sha256


def main() -> None:
    os.chdir(ROOT)
    collisions = [path.name for path in TARGETS if path.exists() or path.is_symlink()]
    if collisions:
        fail(f"forward-only target collision: {', '.join(collisions)}")

    source_builder = read_authenticated(
        SOURCE_BUILDER,
        115_215,
        "9063c9b72ce514c48bc4d9a78c727ab1e62a5502b151795a3fd9ca94b83223b7",
    )
    source_qualifier = read_authenticated(
        SOURCE_QUALIFIER,
        202_758,
        "7be486074fa619b6302dca9eb34da1d5408907434f1aaee2eccd999a3666c962",
    )
    source_package_builder = read_authenticated(
        SOURCE_PACKAGE_BUILDER,
        19_611,
        "0d303160bea8c02e0403c0d368b2511acf3fcac3e3188ce98ddbf4fa9a5d99a3",
    )

    builder_payload = transform_builder(source_builder).encode("utf-8")
    builder_size = len(builder_payload)
    builder_sha256 = hashlib.sha256(builder_payload).hexdigest()
    qualifier_payload = transform_qualifier(
        source_qualifier, builder_size, builder_sha256
    ).encode("utf-8")
    qualifier_size = len(qualifier_payload)
    qualifier_sha256 = hashlib.sha256(qualifier_payload).hexdigest()

    publish(BUILDER, builder_payload)
    publish(QUALIFIER, qualifier_payload)
    package_text, archive_size, archive_sha256 = transform_package_builder(
        source_package_builder,
        qualifier_size,
        qualifier_sha256,
        builder_size,
        builder_sha256,
    )
    package_payload = package_text.encode("utf-8")
    publish(PACKAGE_BUILDER, package_payload)

    completed = subprocess.run(
        [sys.executable, str(PACKAGE_BUILDER)],
        cwd=ROOT,
        check=False,
        text=True,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
    )
    if completed.returncode != 0:
        fail(
            f"package builder failed status={completed.returncode} "
            f"stdout={completed.stdout!r} stderr={completed.stderr!r}"
        )
    archive_payload = PACKAGE_TAR.read_bytes()
    if (
        len(archive_payload) != archive_size
        or hashlib.sha256(archive_payload).hexdigest() != archive_sha256
    ):
        fail("published archive identity differs")
    PACKAGE_TAR.chmod(stat.S_IREAD)
    print(
        "ATTEMPT011_SOLE_HEAD_CORE_CREATED "
        f"builder={BUILDER_NAME}:{builder_size}:{builder_sha256} "
        f"qualifier={QUALIFIER_NAME}:{qualifier_size}:{qualifier_sha256} "
        f"package_builder={PACKAGE_BUILDER_NAME}:{len(package_payload)}:"
        f"{hashlib.sha256(package_payload).hexdigest()} "
        f"tar={PACKAGE_TAR_NAME}:{archive_size}:{archive_sha256}"
    )


if __name__ == "__main__":
    main()
