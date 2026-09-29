#!/usr/bin/env python3
"""Emit the forward-only corrected G13 Q7 attempt-011 core package.

This generator deliberately reads the sealed v4/v1 draft artifacts and emits
new v5/v2 names.  It never edits repository source and never performs network
I/O.  All publications are no-clobber and become read-only.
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
SOURCE_BUILDER = ROOT / "m4-run002-q7-build-63b7b66052e0-v4.py"
SOURCE_QUALIFIER = ROOT / "m4-run002-q7-qualify-63b7b66052e0-attempt-011-v4.sh"
SOURCE_PACKAGE_BUILDER = ROOT / "q7-attempt011-build-package-v1.py"

BUILDER_NAME = "m4-run002-q7-build-63b7b66052e0-v5.py"
QUALIFIER_NAME = "m4-run002-q7-qualify-63b7b66052e0-attempt-011-v5.sh"
PACKAGE_BUILDER_NAME = "q7-attempt011-build-package-v2.py"
PACKAGE_TAR_NAME = "wafer-qeq-m4-q7-package-63b7b66052e0-attempt-011-v2.tar"

BUILDER = ROOT / BUILDER_NAME
QUALIFIER = ROOT / QUALIFIER_NAME
PACKAGE_BUILDER = ROOT / PACKAGE_BUILDER_NAME
PACKAGE_TAR = ROOT / PACKAGE_TAR_NAME
TARGETS = (BUILDER, QUALIFIER, PACKAGE_BUILDER, PACKAGE_TAR)

G13_CONTROL_SHA256 = (
    "9809f31e6e32c4874f6e7f9166c39a09ed62d4293c7452b52ab9c1adcba9d1b0"
)


def fail(message: str) -> None:
    raise SystemExit(f"ATTEMPT011_FORWARD_CORE_ERROR: {message}")


def identity(path: Path) -> tuple[int, str]:
    payload = path.read_bytes()
    return len(payload), hashlib.sha256(payload).hexdigest()


def authenticate_source(path: Path, size: int, sha256: str) -> str:
    try:
        metadata = path.lstat()
        payload = path.read_bytes()
        after = path.lstat()
    except OSError as exc:
        fail(f"could not read sealed source {path.name}: {exc}")
    if (
        stat.S_ISLNK(metadata.st_mode)
        or not stat.S_ISREG(metadata.st_mode)
        or metadata.st_nlink != 1
        or (metadata.st_dev, metadata.st_ino, metadata.st_size, metadata.st_mtime_ns)
        != (after.st_dev, after.st_ino, after.st_size, after.st_mtime_ns)
        or len(payload) != size
        or hashlib.sha256(payload).hexdigest() != sha256
    ):
        fail(f"sealed source identity differs: {path.name}")
    try:
        return payload.decode("utf-8")
    except UnicodeDecodeError as exc:
        fail(f"sealed source is not UTF-8: {path.name}: {exc}")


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
                fail(f"short write while publishing {path.name}")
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
        fail(f"published bytes differ: {path.name}")


def transform_builder(source: str) -> str:
    text = replace_exact(
        source,
        'BUILDER_NAME = "m4-run002-q7-build-63b7b66052e0-v4.py"',
        f'BUILDER_NAME = "{BUILDER_NAME}"',
        "builder forward-only name",
    )
    text = replace_exact(
        text,
        'control_payload != b"waferqeq-q7-unbound-control-4082134d8c6b\\n"',
        'control_payload != b"waferqeq-q7-unbound-control-63b7b66052e0\\n"',
        "builder G13 unbound-control payload",
    )
    return text


def transform_active_host_window(text: str) -> str:
    start = text.index("host_machine_identity_evidence() {")
    end = text.index("\nattempt001_to003_state_digest() {", start)
    section = text[start:end]
    old = (
        'r"2026-08-(?:1[7-9]|2[0-9]|3[01])T'
        '(?:[01][0-9]|2[0-3]):[0-5][0-9]:[0-5][0-9]Z"'
    )
    new = (
        'r"2026-09-(?:0[2-4])T'
        '(?:[01][0-9]|2[0-3]):[0-5][0-9]:[0-5][0-9]Z"'
    )
    section = replace_exact(section, old, new, "active host-evidence UTC window")
    return text[:start] + section + text[end:]


def transform_qualifier(source: str, builder_size: int, builder_sha256: str) -> str:
    text = replace_count(
        source,
        "m4-run002-q7-qualify-63b7b66052e0-attempt-011-v4.sh",
        QUALIFIER_NAME,
        2,
        "qualifier forward-only name",
    )
    text = replace_count(
        text,
        "m4-run002-q7-build-63b7b66052e0-v4.py",
        BUILDER_NAME,
        2,
        "builder forward-only name in qualifier",
    )
    text = replace_exact(
        text,
        "readonly EXPECTED_BUILDER_SHA256='9e729faad056d32d4a70a6eb83c1a842ce7a93f0e15af43e7ede44adf482c082'\n"
        "readonly EXPECTED_BUILDER_BYTES='115215'",
        f"readonly EXPECTED_BUILDER_SHA256='{builder_sha256}'\n"
        f"readonly EXPECTED_BUILDER_BYTES='{builder_size}'",
        "qualifier builder identity",
    )
    text = replace_exact(
        text,
        "readonly REMOTE='https://github.com/eyupbasaran/wafer-qeq.git'",
        "readonly REMOTE='https://github.com/eyupbasaran/wafer-qeq.git'\n"
        "readonly EXPECTED_PRIVATE_IPV4='172.31.47.234'",
        "private IPv4 constant",
    )
    text = transform_active_host_window(text)
    text = replace_exact(
        text,
        "[[ \"$(/usr/bin/hostname)\" == 'ip-172-31-47-234' ]] || die 'Authorized hostname differs.'\n"
        "verify_file '/etc/machine-id' 33 \\\n",
        "[[ \"$(/usr/bin/hostname)\" == 'ip-172-31-47-234' ]] || die 'Authorized hostname differs.'\n"
        "HOST_PRIVATE_IPV4S=\"$(/usr/bin/hostname -I)\" \\\n"
        "  || die 'Could not inspect host interface IPv4 identities.'\n"
        "readonly HOST_PRIVATE_IPV4S\n"
        "PRIVATE_IPV4_MATCHES=\"$(/usr/bin/printf '%s\\n' \"${HOST_PRIVATE_IPV4S}\" | \\\n"
        "  /usr/bin/awk -v expected=\"${EXPECTED_PRIVATE_IPV4}\" \\\n"
        "    '{ for (i = 1; i <= NF; i++) if ($i == expected) matches++ } END { print matches + 0 }')\" \\\n"
        "  || die 'Could not count the authorized private IPv4 identity.'\n"
        "readonly PRIVATE_IPV4_MATCHES\n"
        "[[ \"${PRIVATE_IPV4_MATCHES}\" == '1' ]] \\\n"
        "  || die \"Authorized private IPv4 is not present exactly once: ${HOST_PRIVATE_IPV4S}\"\n"
        "verify_file '/etc/machine-id' 33 \\\n",
        "private IPv4 pre-write proof",
    )

    ugly_absence_start = text.index("unlaunched_attempt010_absence_digest() {")
    ugly_absence_end = text.index("\n\nutc_now() {", ugly_absence_start)
    clean_absence = '''unlaunched_attempt010_absence_digest() {
  local path
  {
    for path in \\
      "${UNLAUNCHED_ATTEMPT010_PACKAGE}" "${UNLAUNCHED_ATTEMPT010_ROOT}" \\
      "${UNLAUNCHED_ATTEMPT010_EVIDENCE}" "${UNLAUNCHED_ATTEMPT010_SCRATCH}" \\
      "${UNLAUNCHED_ATTEMPT010_UNBOUND_CONTROL}" "${UNLAUNCHED_ATTEMPT010_Q7}" \\
      "${UNLAUNCHED_ATTEMPT010_RUN002_RESULTS}"; do
      printf 'absent|%s|%s\\n' \\
        "$([[ ! -e "${path}" && ! -L "${path}" ]] && printf true || printf false)" \\
        "${path}"
    done
  } | /usr/bin/sha256sum | /usr/bin/awk '{print $1}'
}

assert_unlaunched_attempt010_absent() {
  local path
  for path in \\
    "${UNLAUNCHED_ATTEMPT010_PACKAGE}" "${UNLAUNCHED_ATTEMPT010_ROOT}" \\
    "${UNLAUNCHED_ATTEMPT010_EVIDENCE}" "${UNLAUNCHED_ATTEMPT010_SCRATCH}" \\
    "${UNLAUNCHED_ATTEMPT010_UNBOUND_CONTROL}" "${UNLAUNCHED_ATTEMPT010_Q7}" \\
    "${UNLAUNCHED_ATTEMPT010_RUN002_RESULTS}"; do
    assert_absent "${path}"
  done
}'''
    text = text[:ugly_absence_start] + clean_absence + text[ugly_absence_end:]

    lineage_start = text.index(
        '[[ "$(/usr/bin/git -C "${ROOT}" rev-parse HEAD)" == "${G13}" ]]'
    )
    lineage_end = text.index(
        '[[ "$(/usr/bin/git -C "${ROOT}" rev-parse "${G11}^{tree}")"',
        lineage_start,
    )
    lineage = '''[[ "$(/usr/bin/git -C "${ROOT}" rev-parse HEAD)" == "${G13}" ]] || die 'Local branch HEAD is not G13.'
[[ "$(/usr/bin/git -C "${ROOT}" rev-parse 'HEAD^{tree}')" == "${G13_TREE}" ]] || die 'G13 source tree differs.'
[[ "$(/usr/bin/git -C "${ROOT}" rev-parse HEAD^)" == "${G12}" ]] || die 'G13 parent is not G12.'
[[ "$(/usr/bin/git -C "${ROOT}" rev-parse "${G12}^{tree}")" == "${G12_TREE}" ]] || die 'G12 tree differs.'
[[ "$(/usr/bin/git -C "${ROOT}" rev-parse 'HEAD^^')" == "${G11}" ]] || die 'G13 lineage does not contain G11 at depth two.'
[[ "$(/usr/bin/git -C "${ROOT}" rev-parse 'HEAD^^^')" == "${A}" ]] || die 'G13 lineage does not contain A at depth three.'
[[ "$(/usr/bin/git -C "${ROOT}" rev-parse 'HEAD^^^^')" == "${Q6}" ]] || die 'G13 lineage does not contain Q6 at depth four.'
[[ "$(/usr/bin/git -C "${ROOT}" rev-parse 'HEAD^^^^^')" == "${G10}" ]] || die 'G13 lineage does not contain G10 at depth five.'
[[ "$(/usr/bin/git -C "${ROOT}" rev-parse 'HEAD^^^^^^')" == "${G9}" ]] || die 'G13 lineage does not contain G9 at depth six.'
[[ "$(/usr/bin/git -C "${ROOT}" rev-parse 'HEAD^^^^^^^')" == "${G8}" ]] || die 'G13 lineage does not contain G8 at depth seven.'
[[ "$(/usr/bin/git -C "${ROOT}" rev-parse 'HEAD^^^^^^^^')" == "${G7}" ]] || die 'G13 lineage does not contain G7 at depth eight.'
[[ "$(/usr/bin/git -C "${ROOT}" rev-parse 'HEAD^^^^^^^^^')" == "${G6}" ]] || die 'G13 lineage does not contain G6 at depth nine.'
[[ "$(/usr/bin/git -C "${ROOT}" rev-parse 'HEAD^^^^^^^^^^')" == "${G5}" ]] || die 'G13 lineage does not contain G5 at depth ten.'
[[ "$(/usr/bin/git -C "${ROOT}" rev-parse 'HEAD^^^^^^^^^^^')" == "${G4R}" ]] || die 'G13 lineage does not contain G4R at depth eleven.'
[[ "$(/usr/bin/git -C "${ROOT}" rev-parse 'HEAD^^^^^^^^^^^^')" == "${G4}" ]] || die 'G13 lineage does not contain G4 at depth twelve.'
[[ "$(/usr/bin/git -C "${ROOT}" rev-parse 'HEAD^^^^^^^^^^^^^')" == "${G3}" ]] || die 'G13 lineage does not contain G3 at depth thirteen.'
[[ "$(/usr/bin/git -C "${ROOT}" rev-parse 'HEAD^^^^^^^^^^^^^^')" == "${R}" ]] || die 'G13 lineage does not contain R at depth fourteen.'
[[ "$(/usr/bin/git -C "${ROOT}" rev-parse 'HEAD^^^^^^^^^^^^^^^')" == "${F}" ]] || die 'G13 lineage does not contain F at depth fifteen.'
'''
    text = text[:lineage_start] + lineage + text[lineage_end:]
    text = replace_exact(
        text,
        '|| die \'Bundle branch ref is not G12.\'',
        '|| die \'Bundle branch ref is not G13.\'',
        "bundle branch diagnostic",
    )
    text = replace_exact(
        text,
        '-r "${G13}" "${G13}" >"${EVIDENCE}/tmp/g13-changes.actual"',
        '-r "${G12}" "${G13}" >"${EVIDENCE}/tmp/g13-changes.actual"',
        "G12-to-G13 diff ledger",
    )
    text = replace_exact(
        text,
        "verify_file \"${ROOT}/${Q7_QUALIFICATION_NAMESPACE_ERRATUM_REL}\" 3121 \\\n"
        "  '216acf3aaead3c99449568d254628d13d58ffb49ec49b7390ad914f46d6a1a37'\n",
        "verify_file \"${ROOT}/${Q7_QUALIFICATION_NAMESPACE_ERRATUM_REL}\" 3121 \\\n"
        "  '216acf3aaead3c99449568d254628d13d58ffb49ec49b7390ad914f46d6a1a37'\n"
        "verify_file \"${ROOT}/${ENDPOINT_AND_Q7_WINDOW_ERRATUM_REL}\" 2256 \\\n"
        "  '4bacbb1585064d4a59d57b0d83cad26e7554ab855f0bb5a69fd633bfab1c3b33'\n",
        "endpoint/window erratum authentication",
    )
    for old, new, label in (
        (
            "verify_file \"${ROOT}/${WRAPPER_REL}\" 114319 \\\n"
            "  '8c17777cddd5594f380ca8d879833c9064c64e2a2627f0b66cf6c43a696938dd'",
            "verify_file \"${ROOT}/${WRAPPER_REL}\" 115985 \\\n"
            "  '94d49244383bd337a0b5eb3dc8f1b261691049fe6433e54e93118aa596ca7a03'",
            "G13 wrapper identity",
        ),
        (
            "verify_file \"${ROOT}/${GATE_REL}\" 123462 \\\n"
            "  '5fbf48166809c92eccc8692771c178fc3b710734b6b494d50aa207cf28bf73e5'",
            "verify_file \"${ROOT}/${GATE_REL}\" 125151 \\\n"
            "  '52cfa3bdbbb515beb72b1da036b13a5d79dc15087e1215de89a983531d3398a3'",
            "G13 activation-gate identity",
        ),
        (
            "verify_file \"${ROOT}/tests/test_experiment006_m4_run002_activation_gate.py\" 67735 \\\n"
            "  '3a69702f54978cb3ffea08d7f6f93ac347c149ec6ead3c53cdc948360205e77e'",
            "verify_file \"${ROOT}/tests/test_experiment006_m4_run002_activation_gate.py\" 69553 \\\n"
            "  '0c293f48a9e25ecf1dd6aaad43bb848991f7e7a7ba8feb299f2e8b8134b066d4'",
            "G13 activation-gate test identity",
        ),
        (
            "verify_file \"${ROOT}/tests/test_experiment006_m4_run002_wrapper.py\" 44112 \\\n"
            "  '8f44793d9d7a77f65dbd92e2390c6e180e4d0ffeebb6f9a51ae3af0099f8f930'",
            "verify_file \"${ROOT}/tests/test_experiment006_m4_run002_wrapper.py\" 45640 \\\n"
            "  '27857004d4ab5f3d02f3261af9efb2fb690e252ff7f96ffebd28e8e8d3020a6b'",
            "G13 wrapper test identity",
        ),
    ):
        text = replace_exact(text, old, new, label)
    text = replace_exact(
        text,
        '  --q7-qualification-namespace-erratum "${ROOT}/${Q7_QUALIFICATION_NAMESPACE_ERRATUM_REL}"\n'
        '  --endpoint-and-q7-window-erratum "${ROOT}/${ENDPOINT_AND_Q7_WINDOW_ERRATUM_REL}"',
        '  --q7-qualification-namespace-erratum "${ROOT}/${Q7_QUALIFICATION_NAMESPACE_ERRATUM_REL}" \\\n'
        '  --endpoint-and-q7-window-erratum "${ROOT}/${ENDPOINT_AND_Q7_WINDOW_ERRATUM_REL}"',
        "inactive-gate endpoint argument continuation",
    )
    old_inventory = (
        "$'g10-changes.actual\\ng10-changes.expected\\ng11-changes.actual\\n"
        "g11-changes.expected\\ng12-changes.actual\\ng12-changes.expected\\n"
        "g4-changes.actual\\ng4-changes.expected\\ng4r-changes.actual\\n"
        "g4r-changes.expected\\ng5-changes.actual\\ng5-changes.expected\\n"
        "g6-changes.actual\\ng6-changes.expected\\ng7-changes.actual\\n"
        "g7-changes.expected\\ng8-changes.actual\\ng8-changes.expected\\n"
        "g9-changes.actual\\ng9-changes.expected\\npe-before.csl\\n"
        "pe-reverse-normalized.csl\\npre-builder-utc.txt'"
    )
    new_inventory = old_inventory.replace(
        "g12-changes.expected\\n",
        "g12-changes.expected\\ng13-changes.actual\\ng13-changes.expected\\n",
    )
    text = replace_exact(text, old_inventory, new_inventory, "25-file tmp inventory")
    text = replace_exact(
        text,
        "exact twenty-three-file contract.",
        "exact twenty-five-file contract.",
        "tmp inventory diagnostic",
    )
    text = replace_count(
        text,
        "tmp count differs from 23.",
        "tmp count differs from 25.",
        2,
        "tmp count diagnostics",
    )
    text = replace_exact(
        text,
        "printf '%s\\n' 'waferqeq-q7-unbound-control-4082134d8c6b' >\"${UNBOUND_CONTROL}\"",
        "printf '%s\\n' 'waferqeq-q7-unbound-control-63b7b66052e0' >\"${UNBOUND_CONTROL}\"",
        "G13 unbound-control publication",
    )
    text = replace_count(
        text,
        "64abe59c8a5b1b19373adc0f754352706573405ec9e828417e61a30eae9875dc",
        G13_CONTROL_SHA256,
        3,
        "G13 unbound-control hashes",
    )
    return text


def render_archive_for_identity(package_source: str) -> tuple[int, str]:
    module_name = "_attempt011_package_identity"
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
    text = source
    text = replace_exact(
        text,
        'OUTPUT = Path("wafer-qeq-m4-q7-package-63b7b66052e0-attempt-011.tar")',
        f'OUTPUT = Path("{PACKAGE_TAR_NAME}")',
        "forward-only package tar name",
    )
    text = replace_exact(
        text,
        "QUALIFIER_BYTES = 201_692",
        f"QUALIFIER_BYTES = {qualifier_size}",
        "qualifier size in package builder",
    )
    text = replace_exact(
        text,
        'QUALIFIER_SHA256 = "0551274290598d3e3a72427007b78447805475abd1e62765ae6db73129296d04"',
        f'QUALIFIER_SHA256 = "{qualifier_sha256}"',
        "qualifier hash in package builder",
    )
    text = replace_count(
        text,
        "m4-run002-q7-qualify-63b7b66052e0-attempt-011-v4.sh",
        QUALIFIER_NAME,
        2,
        "qualifier name in package builder",
    )
    text = replace_count(
        text,
        "m4-run002-q7-build-63b7b66052e0-v4.py",
        BUILDER_NAME,
        2,
        "builder name in package builder",
    )
    text = replace_exact(
        text,
        "        115_215,\n"
        '        "9e729faad056d32d4a70a6eb83c1a842ce7a93f0e15af43e7ede44adf482c082",',
        f"        {builder_size},\n        \"{builder_sha256}\",",
        "builder identity in package builder",
    )
    text = replace_exact(
        text,
        "if len(archive_names) != 17 or len(set(archive_names)) != 16:",
        "if len(archive_names) != 17 or len(set(archive_names)) != 17:",
        "seventeen unique package members",
    )
    text = replace_exact(
        text,
        "EXPECTED_ARCHIVE_BYTES = 4_321_280",
        "EXPECTED_ARCHIVE_BYTES = 0",
        "archive-size staging placeholder",
    )
    text = replace_exact(
        text,
        '    "435e71b406c13284a8dbc436b1fb3aba52edb41c99f28da07c2e4d01e88847d7"',
        f'    "{"0" * 64}"',
        "archive-hash staging placeholder",
    )
    archive_size, archive_sha256 = render_archive_for_identity(text)
    text = replace_exact(
        text,
        "EXPECTED_ARCHIVE_BYTES = 0",
        f"EXPECTED_ARCHIVE_BYTES = {archive_size}",
        "final archive size",
    )
    text = replace_exact(
        text,
        f'    "{"0" * 64}"',
        f'    "{archive_sha256}"',
        "final archive hash",
    )
    return text, archive_size, archive_sha256


def main() -> None:
    os.chdir(ROOT)
    collisions = [path.name for path in TARGETS if path.exists() or path.is_symlink()]
    if collisions:
        fail(f"forward-only target collision: {', '.join(collisions)}")

    source_builder = authenticate_source(
        SOURCE_BUILDER,
        115_215,
        "9e729faad056d32d4a70a6eb83c1a842ce7a93f0e15af43e7ede44adf482c082",
    )
    source_qualifier = authenticate_source(
        SOURCE_QUALIFIER,
        201_692,
        "0551274290598d3e3a72427007b78447805475abd1e62765ae6db73129296d04",
    )
    source_package_builder = authenticate_source(
        SOURCE_PACKAGE_BUILDER,
        19_612,
        "e9bb016d3c1c93dcf8f08b9c02d592018a84be0679d9b399a02d5937e0d49166",
    )

    builder_text = transform_builder(source_builder)
    builder_payload = builder_text.encode("utf-8")
    builder_size = len(builder_payload)
    builder_sha256 = hashlib.sha256(builder_payload).hexdigest()

    qualifier_text = transform_qualifier(
        source_qualifier, builder_size, builder_sha256
    )
    qualifier_payload = qualifier_text.encode("utf-8")
    qualifier_size = len(qualifier_payload)
    qualifier_sha256 = hashlib.sha256(qualifier_payload).hexdigest()

    publish(BUILDER, builder_payload)
    publish(QUALIFIER, qualifier_payload)

    package_text, expected_archive_size, expected_archive_sha256 = (
        transform_package_builder(
            source_package_builder,
            qualifier_size,
            qualifier_sha256,
            builder_size,
            builder_sha256,
        )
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
            "package builder failed: "
            f"status={completed.returncode} stdout={completed.stdout!r} "
            f"stderr={completed.stderr!r}"
        )
    observed_archive_size, observed_archive_sha256 = identity(PACKAGE_TAR)
    if (
        observed_archive_size != expected_archive_size
        or observed_archive_sha256 != expected_archive_sha256
    ):
        fail("published archive identity differs from precomputed identity")
    PACKAGE_TAR.chmod(stat.S_IREAD)

    print(
        "ATTEMPT011_FORWARD_CORE_CREATED "
        f"builder={BUILDER_NAME}:{builder_size}:{builder_sha256} "
        f"qualifier={QUALIFIER_NAME}:{qualifier_size}:{qualifier_sha256} "
        f"package_builder={PACKAGE_BUILDER_NAME}:{len(package_payload)}:"
        f"{hashlib.sha256(package_payload).hexdigest()} "
        f"tar={PACKAGE_TAR_NAME}:{observed_archive_size}:{observed_archive_sha256}"
    )


if __name__ == "__main__":
    main()
