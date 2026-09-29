#!/usr/bin/env python3
"""Forward-only G14 Attempt 011 one-connection transport generator.

No network API is imported or used.  Publication is fail-closed on the frozen,
independently audited qualifier-v8/builder-v7/package-v5 identities and uses
exclusive-create output publication.  The v5 generator emits a transport-only
v4 successor whose byte equality uses the cross-runtime .NET SequenceEqual
primitive after an exact length check.  Materialize/Audit/Harness never select
Launch.
"""

from __future__ import annotations

import argparse
import ast
import base64
import hashlib
import io
import os
import re
import stat
import tarfile
from pathlib import Path


ROOT = Path(__file__).resolve().parent

SOURCE_TEMPLATE = ROOT / "q7-attempt010-one-connection-driver-v1.template.sh"
SOURCE_CONTROLLER = ROOT / "q7-attempt010-materialize-launch-v1.ps1"
# Authenticated as provenance for the Attempt010 transport closure.  The G14
# harness is intentionally rendered anew because it performs only static/AST
# checks and starts no child process.
SOURCE_HARNESS = ROOT / "q7-attempt010-one-connection-transport-v1.local-harness.ps1"

FROZEN_SLOW_TEMPLATE = ROOT / "q7-attempt011-g14-one-connection-driver-v3.template.sh"
FROZEN_SLOW_CONTROLLER = ROOT / "q7-attempt011-g14-materialize-launch-v3.ps1"
FROZEN_SLOW_HARNESS = ROOT / "q7-attempt011-g14-one-connection-transport-v3.local-harness.ps1"

TEMPLATE = ROOT / "q7-attempt011-g14-one-connection-driver-v4.template.sh"
CONTROLLER = ROOT / "q7-attempt011-g14-materialize-launch-v4.ps1"
MATERIALIZED = ROOT / "q7-attempt011-g14-one-connection-driver-v4.materialized-v4.sh"
HARNESS = ROOT / "q7-attempt011-g14-one-connection-transport-v4.local-harness.ps1"
OUTPUTS = (TEMPLATE, CONTROLLER, MATERIALIZED, HARNESS)

KNOWN_HOSTS = ROOT / "q7-attempt011-known-hosts-v1"
G14_BUNDLE = ROOT / "wafer-qeq-m4-g14-dcddfd803a2a.bundle"

G14 = "dcddfd803a2a4a79b2e5f34eba4057dc243fb36f"
G14_TREE = "3880bea4697b3eee88aec33a632a01f5bc4544aa"
G13 = "63b7b66052e047fbe867e852560dc030b9d99f19"
G13_TREE = "8812358521583a564222f47cc2614fce0b659ae8"
G12 = "4082134d8c6b6a0137ae0dfb898d2bf026eb7d5e"
G12_TREE = "b5205b43444c042836e550c5dd0378aaaa954ea5"

G14_BUNDLE_BYTES = 3_698_059
G14_BUNDLE_SHA256 = "8fdda32a892dfd06c0f888cc1b852b6cd8506949d509f073d31c2623c21aabf3"
KNOWN_HOSTS_BYTES = 94
KNOWN_HOSTS_SHA256 = "1b2480ab098d73b3d8c5729ca57f67d1fdc0c0e91cc16549be97b33661b77df2"
KNOWN_HOSTS_LINE = (
    "13.60.31.131 ssh-ed25519 "
    "AAAAC3NzaC1lZDI1NTE5AAAAIJ5bcSVyYxaHP6WHqCk8mph+QzwZPh+N1j5HBSYHIzk5\n"
)
PEM_BYTES = 1_674
PEM_SHA256 = "721239576fc543a7053ac5e227571a7a428ab59011b7658a4e8cec817456b3c3"
ATTEMPT010_ABSENCE_SHA256 = "efc0231a7a22558db677da41d72136c6bf46c9859547925ac2e63f92c984d3a4"
SUPERSEDED_G13_ATTEMPT011_ABSENCE_SHA256 = (
    "47398bfa9bc8bb86499afc78a199a99f9ff385575d81f82bf68986283db9a5c5"
)
ATTEMPT010_ABSENCE_SHELL_ORDER = (
    (
        "attempt010_package",
        "/home/ubuntu/wafer-qeq-m4-q7-package-4082134d8c6b-attempt-010",
    ),
    (
        "attempt010_root",
        "/home/ubuntu/wafer-qeq-m4-g12-4082134d8c6b-q7-attempt-010",
    ),
    (
        "attempt010_evidence",
        "/home/ubuntu/wafer-qeq-m4-g12-4082134d8c6b-q7-attempt-010/results/"
        "m4-run002-q7-preactivation-4082134d8c6b-attempt-010",
    ),
    (
        "attempt010_scratch",
        "/home/ubuntu/wafer-qeq-m4-g12-4082134d8c6b-q7-attempt-010-scratch",
    ),
    (
        "attempt010_control",
        "/home/ubuntu/waferqeq-q7-unbound-control-4082134d8c6b-attempt-010.txt",
    ),
    (
        "attempt010_q7",
        "/home/ubuntu/wafer-qeq-m4-g12-4082134d8c6b-q7-attempt-010/"
        "provenance/qualifications/m4_sparse_multicast_run002_preactivation_v7.json",
    ),
    (
        "attempt010_run002_results",
        "/home/ubuntu/wafer-qeq-m4-g12-4082134d8c6b-q7-attempt-010/"
        "results/m4-v2-run-002",
    ),
)
SUPERSEDED_G13_ATTEMPT011_ABSENCE_SHELL_ORDER = (
    (
        "superseded_g13_attempt011_package",
        "/home/ubuntu/wafer-qeq-m4-q7-package-63b7b66052e0-attempt-011",
    ),
    (
        "superseded_g13_attempt011_root",
        "/home/ubuntu/wafer-qeq-m4-g13-63b7b66052e0-q7-attempt-011",
    ),
    (
        "superseded_g13_attempt011_evidence",
        "/home/ubuntu/wafer-qeq-m4-g13-63b7b66052e0-q7-attempt-011/results/"
        "m4-run002-q7-preactivation-63b7b66052e0-attempt-011",
    ),
    (
        "superseded_g13_attempt011_scratch",
        "/home/ubuntu/wafer-qeq-m4-g13-63b7b66052e0-q7-attempt-011-scratch",
    ),
    (
        "superseded_g13_attempt011_control",
        "/home/ubuntu/waferqeq-q7-unbound-control-63b7b66052e0-attempt-011.txt",
    ),
    (
        "superseded_g13_attempt011_q7",
        "/home/ubuntu/wafer-qeq-m4-g13-63b7b66052e0-q7-attempt-011/"
        "provenance/qualifications/m4_sparse_multicast_run002_preactivation_v7.json",
    ),
    (
        "superseded_g13_attempt011_run002_results",
        "/home/ubuntu/wafer-qeq-m4-g13-63b7b66052e0-q7-attempt-011/"
        "results/m4-v2-run-002",
    ),
)

# Corrected forward v8/v5 core identities supplied after the first-render
# stale-diagnostic rejection.  Publication stays fail-closed until the
# independent final core audit explicitly passes.
CORE_QUALIFIER_NAME: str | None = "m4-run002-q7-qualify-dcddfd803a2a-attempt-011-v8.sh"
CORE_QUALIFIER_BYTES: int | None = 205_826
CORE_QUALIFIER_SHA256: str | None = (
    "6bec9833bc603c7f7d22a66bb73bd6e9a7ea7c62dadce176ca01edce761b186d"
)
CORE_BUILDER_NAME: str | None = "m4-run002-q7-build-dcddfd803a2a-v7.py"
CORE_BUILDER_BYTES: int | None = 117_525
CORE_BUILDER_SHA256: str | None = (
    "82519565f0c11557bd22d6e6782fc1a1e869bca163d0a04087307068780b5480"
)
CORE_PACKAGE_TAR_NAME: str | None = (
    "wafer-qeq-m4-q7-package-dcddfd803a2a-attempt-011-v5.tar"
)
CORE_PACKAGE_TAR_BYTES: int | None = 4_331_520
CORE_PACKAGE_TAR_SHA256: str | None = (
    "0ded8bd71a9ed93e6b404c7c347556fe2bcc7e651a5465baacbe9d19bde19a14"
)
CORE_Q7_TEST_COUNT: int | None = 583
CORE_FINAL_AUDIT_APPROVED = True

SOURCE_IDENTITIES = {
    SOURCE_TEMPLATE: (
        150_826,
        "9b088df714d34c4bf9ab6814921af4ad3680514b757c6d162c5324ea0dd6a460",
    ),
    SOURCE_CONTROLLER: (
        82_093,
        "07306b8949b7da376a04c2ef2de00973b29949a4c85c310975c7888896d28242",
    ),
    SOURCE_HARNESS: (
        72_910,
        "952f19e503e022d50678a76e49934492601d9a75dd667fb0d4a991de726f43db",
    ),
    FROZEN_SLOW_TEMPLATE: (
        165_917,
        "5b37278a986b312124be0f9f78839c26604ec9142d3cf2316aa990baf0969044",
    ),
    FROZEN_SLOW_CONTROLLER: (
        98_997,
        "a41c9a164e265a119bfb32cc1663880733b903b8ace532b8dad6e85991241069",
    ),
    FROZEN_SLOW_HARNESS: (
        26_903,
        "f2846a7147e5a1c8fa74b66e9893788d2e79c5918a0e02fab18b4c0989b2cd23",
    ),
    KNOWN_HOSTS: (KNOWN_HOSTS_BYTES, KNOWN_HOSTS_SHA256),
    G14_BUNDLE: (G14_BUNDLE_BYTES, G14_BUNDLE_SHA256),
}


def fail(message: str) -> None:
    raise SystemExit(f"ATTEMPT011_G14_TRANSPORT_BUILD_ERROR: {message}")


def sha256(payload: bytes) -> str:
    return hashlib.sha256(payload).hexdigest()


def audit_absence_digest_contracts() -> None:
    """Recompute frozen digests from sorted ledgers in exact shell path order."""

    for label, shell_order, expected_digest in (
        (
            "Attempt010",
            ATTEMPT010_ABSENCE_SHELL_ORDER,
            ATTEMPT010_ABSENCE_SHA256,
        ),
        (
            "superseded G13 Attempt011",
            SUPERSEDED_G13_ATTEMPT011_ABSENCE_SHELL_ORDER,
            SUPERSEDED_G13_ATTEMPT011_ABSENCE_SHA256,
        ),
    ):
        absence_map = {
            role: {
                "exists": False,
                "path": path,
                "role": role,
                "symlink": False,
            }
            for role, path in shell_order
        }
        if len(absence_map) != 7:
            fail(f"{label} exact absence map cardinality differs")
        sorted_ledger = [absence_map[role] for role in sorted(absence_map)]
        if [item["role"] for item in sorted_ledger] != sorted(absence_map):
            fail(f"{label} absence ledger is not role-sorted")
        payload = "".join(
            f"absent|true|{absence_map[role]['path']}\n" for role, _ in shell_order
        ).encode("ascii")
        if sha256(payload) != expected_digest:
            fail(f"{label} exact shell-order absence digest differs")


def require_core() -> tuple[Path, Path, Path]:
    if CORE_FINAL_AUDIT_APPROVED is not True:
        fail("final G14 core audit is not approved")
    values = {
        "qualifier name": CORE_QUALIFIER_NAME,
        "qualifier bytes": CORE_QUALIFIER_BYTES,
        "qualifier sha256": CORE_QUALIFIER_SHA256,
        "builder name": CORE_BUILDER_NAME,
        "builder bytes": CORE_BUILDER_BYTES,
        "builder sha256": CORE_BUILDER_SHA256,
        "package tar name": CORE_PACKAGE_TAR_NAME,
        "package tar bytes": CORE_PACKAGE_TAR_BYTES,
        "package tar sha256": CORE_PACKAGE_TAR_SHA256,
        "Q7 test count": CORE_Q7_TEST_COUNT,
    }
    missing = [name for name, value in values.items() if value is None]
    if missing:
        fail("final G14 core identities are not frozen: " + ", ".join(missing))
    assert CORE_QUALIFIER_NAME is not None
    assert CORE_BUILDER_NAME is not None
    assert CORE_PACKAGE_TAR_NAME is not None
    if not isinstance(CORE_Q7_TEST_COUNT, int) or CORE_Q7_TEST_COUNT <= 0:
        fail("Q7 test count is not a positive frozen integer")
    for label, digest in (
        ("qualifier", CORE_QUALIFIER_SHA256),
        ("builder", CORE_BUILDER_SHA256),
        ("package tar", CORE_PACKAGE_TAR_SHA256),
    ):
        if not isinstance(digest, str) or len(digest) != 64 or any(
            value not in "0123456789abcdef" for value in digest
        ):
            fail(f"{label} SHA-256 is malformed")
    return (
        ROOT / CORE_QUALIFIER_NAME,
        ROOT / CORE_BUILDER_NAME,
        ROOT / CORE_PACKAGE_TAR_NAME,
    )


def read_authenticated(path: Path, size: int, digest: str) -> bytes:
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
        or sha256(payload) != digest
    ):
        fail(f"authenticated identity differs: {path.name}")
    return payload


def strict_text(payload: bytes, label: str) -> str:
    try:
        value = payload.decode("utf-8")
    except UnicodeDecodeError as exc:
        fail(f"{label} is not UTF-8: {exc}")
    if "\x00" in value or "\r" in value or not value.endswith("\n"):
        fail(f"{label} is not NUL-free LF-only text with final LF")
    return value


def replace_exact(value: str, old: str, new: str, label: str) -> str:
    count = value.count(old)
    if count != 1:
        fail(f"{label}: expected one match, observed {count}")
    return value.replace(old, new, 1)


def replace_count(
    value: str, old: str, new: str, expected: int, label: str
) -> str:
    count = value.count(old)
    if count != expected:
        fail(f"{label}: expected {expected} matches, observed {count}")
    return value.replace(old, new)


def replace_section(
    value: str, start: str, end: str, replacement: str, label: str
) -> str:
    if value.count(start) != 1 or value.count(end) != 1:
        fail(f"{label}: section anchors are not unique")
    begin = value.index(start)
    finish = value.index(end, begin)
    return value[:begin] + replacement + value[finish:]


def gnu_base64(payload: bytes) -> str:
    flat = base64.b64encode(payload).decode("ascii")
    return "\n".join(flat[index : index + 76] for index in range(0, len(flat), 76))


COMMON_PACKAGE_MEMBERS = (
    (
        "m4_run002_q4_attempt002_mount_probe_failure_closure_v1.json",
        26_816,
        "133b79012db7a67cc9118337514c05444961d5c63a802bc6c1077d0502e7df48",
        "${ATTEMPT002_CLOSURE}",
    ),
    (
        "verify_m4_run002_q4_attempt002_mount_probe_failure_closure_v2.py",
        6_400,
        "086d88fb328075555ad6a1d5d74eae32b52eac00ab41838e6ec574e4c172862e",
        "${ATTEMPT002_VERIFIER_V2}",
    ),
    (
        "m4_run002_q4_attempt003_attempt002_replay_failure_closure_v1.json",
        17_802,
        "68a662e76457df255cc0ebf2f5f761c27dbf304711c2cb37f62a0f09b97384c1",
        "${ATTEMPT003_CLOSURE}",
    ),
    (
        "verify_m4_run002_q4_attempt003_attempt002_replay_failure_closure.py",
        16_408,
        "095b3accb0349af21a92e7c1886809eee9ce433cf777656499727e37246c0cc0",
        "${ATTEMPT003_VERIFIER}",
    ),
    (
        "m4_run002_q4_attempt004_contained_home_mount_failure_closure_v1.json",
        18_933,
        "53f01c0565a31714b21fa8fae3fd415a4940901dd62b46fe85f0e5d7e1e00e6b",
        "${ATTEMPT004_CLOSURE}",
    ),
    (
        "verify_m4_run002_q4_attempt004_contained_home_mount_failure_closure.py",
        21_189,
        "8ebd64521cf12f3a93af8d06e1a691b1ad81453013109d17d83ab01bab0f92c9",
        "${ATTEMPT004_VERIFIER}",
    ),
    (
        "m4_run002_q4_attempt005_run001_replay_failure_closure_v1.json",
        29_339,
        "e3e0e1c3fb46c293423f1dac8377cefa0958c5b1adf49b2e403c69f42126c46a",
        "${ATTEMPT005_CLOSURE}",
    ),
    (
        "verify_m4_run002_q4_attempt005_run001_replay_failure_closure.py",
        32_906,
        "04fab6f5cc03d04d902def995adaa6d5341b8f3b38e4b6ad049cd9f2f13539b3",
        "${ATTEMPT005_VERIFIER}",
    ),
    (
        "m4_run002_q4_attempt006_container_machine_id_failure_closure_v1.json",
        14_582,
        "38c94bed7c5fe08464426f890221ba4a1192f060e5d7e4bc0de64a2515148ea8",
        "${ATTEMPT006_CLOSURE}",
    ),
    (
        "verify_m4_run002_q4_attempt006_container_machine_id_failure_closure.py",
        26_620,
        "416cda26dd181ce772a11269ea6d8a5fee0e083766e6f25875acf9b8bbd9bd10",
        "${ATTEMPT006_VERIFIER}",
    ),
    (
        "m4_run002_q7_attempt008_prior_attempt007_scratch_inventory_failure_closure_v1.json",
        14_847,
        "0db64175b108c8c59929c58ed08a59424ca5d2e1c97e46ade000d62fc0a578ee",
        "${ATTEMPT008_CLOSURE}",
    ),
    (
        "verify_m4_run002_q7_attempt008_prior_attempt007_scratch_inventory_failure_closure.py",
        22_464,
        "ffe75fb48237c87a429863a10462dd836c8cf7ae77913401c8134ea1c865ac06",
        "${ATTEMPT008_VERIFIER}",
    ),
    (
        "m4_run002_q7_attempt009_prior_attempt007_post_builder_record_canonicalization_failure_closure_v1.json",
        14_874,
        "2724b03783661267ccf90df556cc88a2457c8fa3cc44df8db968f80996f04975",
        "${ATTEMPT009_CLOSURE}",
    ),
    (
        "verify_m4_run002_q7_attempt009_prior_attempt007_post_builder_record_canonicalization_failure_closure.py",
        29_497,
        "6b3e8568bf16e8515248d6dd1e393a8bfe5b440db58bc7e4d4ce334c1272db87",
        "${ATTEMPT009_VERIFIER}",
    ),
)


def package_members() -> tuple[tuple[str, int, str, str], ...]:
    if (
        CORE_BUILDER_NAME is None
        or CORE_BUILDER_BYTES is None
        or CORE_BUILDER_SHA256 is None
        or CORE_QUALIFIER_NAME is None
        or CORE_QUALIFIER_BYTES is None
        or CORE_QUALIFIER_SHA256 is None
    ):
        fail("package membership requested before final core freeze")
    return (
        (
            CORE_BUILDER_NAME,
            CORE_BUILDER_BYTES,
            CORE_BUILDER_SHA256,
            "${BUILDER}",
        ),
        (
            CORE_QUALIFIER_NAME,
            CORE_QUALIFIER_BYTES,
            CORE_QUALIFIER_SHA256,
            "${QUALIFIER}",
        ),
        *COMMON_PACKAGE_MEMBERS,
        (
            "wafer-qeq-m4-g14-dcddfd803a2a.bundle",
            G14_BUNDLE_BYTES,
            G14_BUNDLE_SHA256,
            "${BUNDLE}",
        ),
    )


def package_verifier_section() -> str:
    members = package_members()
    inventory = "\\n".join(sorted(member[0] for member in members))
    checks = "\n".join(
        f'  assert_file "{variable}" 400 {size} \\\n    {digest}'
        for _, size, digest, variable in members
    )
    return f'''verify_package() {{
  local inventory
  assert_real_dir "${{PACKAGE}}" 700
  inventory="$(/usr/bin/find "${{PACKAGE}}" -mindepth 1 -maxdepth 1 -printf '%f\\n' | /usr/bin/sort)" \\
    || die 'could not enumerate attempt-011 package'
  [[ "${{inventory}}" == $'{inventory}' ]] \\
    || die 'attempt-011 package inventory differs'
  [[ "$(/usr/bin/find "${{PACKAGE}}" -mindepth 1 -maxdepth 1 -type f -printf . | /usr/bin/wc -c)" == '17' ]] \\
    || die 'attempt-011 package does not contain exactly seventeen regular files'
  [[ "$(/usr/bin/find "${{PACKAGE}}" -mindepth 1 -maxdepth 1 -type l -printf . | /usr/bin/wc -c)" == '0' ]] \\
    || die 'attempt-011 package contains a symlink'
  [[ "$(/usr/bin/find "${{PACKAGE}}" -mindepth 1 -maxdepth 1 -type f ! -links 1 -printf . | /usr/bin/wc -c)" == '0' ]] \\
    || die 'attempt-011 package contains a multiply-linked file'
{checks}
}}

'''


def bundle_verifier_section() -> str:
    return '''verify_prior_g12_bundle() {
  local heads verify_output
  assert_file "${PRIOR_G12_BUNDLE}" 400 "${PRIOR_G12_BUNDLE_BYTES}" "${PRIOR_G12_BUNDLE_SHA256}"
  [[ "$(/usr/bin/stat -c '%h' -- "${PRIOR_G12_BUNDLE}")" == '1' ]] \
    || die 'preserved G12 bundle link count differs from one'
  heads="$(git_ro bundle list-heads "${PRIOR_G12_BUNDLE}")" \
    || die 'could not list preserved G12 bundle heads'
  [[ "${heads}" == "${G12} ${BRANCH_REF}" ]] \
    || die 'preserved G12 bundle does not contain its sole branch ref'
  verify_output="$(git_ro -C "${CANONICAL_ROOT}" bundle verify "${PRIOR_G12_BUNDLE}" 2>&1)" \
    || die 'preserved G12 bundle verification failed'
  [[ "${verify_output}" == *$'The bundle records a complete history.'* \
      && "${verify_output}" == *"${G12} ${BRANCH_REF}"* \
      && "${verify_output}" != *'prerequisite commit'* ]] \
    || die 'preserved G12 bundle is not complete and prerequisite-free'
}

verify_g14_bundle() {
  local heads verify_output
  assert_file "${BUNDLE}" 400 "${BUNDLE_BYTES}" "${BUNDLE_SHA256}"
  heads="$(git_ro bundle list-heads "${BUNDLE}")" \
    || die 'could not list G14 bundle heads'
  [[ "${heads}" == "${G14} HEAD" ]] \
    || die 'G14 bundle does not contain exactly the sole frozen HEAD ref'
  verify_output="$(git_ro -C "${CANONICAL_ROOT}" bundle verify "${BUNDLE}" 2>&1)" \
    || die 'G14 bundle verification failed'
  [[ "${verify_output}" == *$'The bundle records a complete history.'* \
      && "${verify_output}" == *"${G14} HEAD"* \
      && "${verify_output}" != *'prerequisite commit'* ]] \
    || die 'G14 bundle is not complete and prerequisite-free'
}

'''


def transform_template(source: str) -> str:
    if CORE_PACKAGE_TAR_NAME is None or CORE_PACKAGE_TAR_BYTES is None or CORE_PACKAGE_TAR_SHA256 is None:
        fail("G14 template transform requested before final package freeze")
    assert CORE_BUILDER_NAME is not None and CORE_QUALIFIER_NAME is not None
    assert CORE_BUILDER_BYTES is not None and CORE_BUILDER_SHA256 is not None
    assert CORE_Q7_TEST_COUNT is not None
    value = replace_count(source, "ATTEMPT010", "ATTEMPT011", 22, "active marker rename")
    value = replace_count(value, "attempt-010", "attempt-011", 49, "active label rename")
    value = replace_count(value, "Q7_G12_ATTEMPT011", "Q7_G14_ATTEMPT011", 3, "G14 payload marker")

    replacements = (
        ("ubuntu@16.171.34.189", "ubuntu@13.60.31.131", 1, "public endpoint"),
        (
            "wafer-qeq-m4-q7-package-4082134d8c6b-attempt-011.tar",
            CORE_PACKAGE_TAR_NAME,
            1,
            "package tar name",
        ),
        (
            "wafer-qeq-m4-q7-package-4082134d8c6b-attempt-011",
            "wafer-qeq-m4-q7-package-dcddfd803a2a-attempt-011",
            1,
            "active package path",
        ),
        (
            "m4-run002-q7-qualify-4082134d8c6b-attempt-011-v3.sh",
            CORE_QUALIFIER_NAME,
            2,
            "active qualifier",
        ),
        (
            "m4-run002-q7-build-4082134d8c6b-v3.py",
            CORE_BUILDER_NAME,
            5,
            "active builder",
        ),
        (
            "/home/ubuntu/wafer-qeq-m4-g12-4082134d8c6b-q7-attempt-011",
            "/home/ubuntu/wafer-qeq-m4-g14-dcddfd803a2a-q7-attempt-011",
            3,
            "active root",
        ),
        (
            "m4-run002-q7-preactivation-4082134d8c6b-attempt-011",
            "m4-run002-q7-preactivation-dcddfd803a2a-attempt-011",
            5,
            "active evidence",
        ),
        (
            "/home/ubuntu/waferqeq-q7-unbound-control-4082134d8c6b-attempt-011.txt",
            "/home/ubuntu/waferqeq-q7-unbound-control-dcddfd803a2a-attempt-011.txt",
            2,
            "active control",
        ),
    )
    for old, new, count, label in replacements:
        value = replace_count(value, old, new, count, label)

    value = replace_count(
        value,
        "4444380431860378554146b0875a1cef161edc7a17e7a3c16fa354f88a2bfdee",
        CORE_BUILDER_SHA256,
        3,
        "active builder SHA-256",
    )
    value = replace_count(
        value,
        "113871",
        str(CORE_BUILDER_BYTES),
        3,
        "active builder byte length",
    )
    value = replace_count(
        value,
        "583",
        str(CORE_Q7_TEST_COUNT),
        5,
        "active focused-test count",
    )

    old_identity = '''readonly EXPECTED_HOST='ip-172-31-47-234'
readonly EXPECTED_MACHINE_ID_BYTES='33'
readonly EXPECTED_MACHINE_ID_SHA256='b6d0813151d41a470e041e230e23b116bed3b452b88798b0fe7774c8b9acb968'
readonly HOST_PYTHON_LINK='/usr/bin/python3'
'''
    new_identity = f'''readonly EXPECTED_PUBLIC_IPV4='13.60.31.131'
readonly EXPECTED_PRIVATE_IPV4='172.31.47.234'
readonly EXPECTED_HOST='ip-172-31-47-234'
readonly EXPECTED_MACHINE_ID_BYTES='33'
readonly EXPECTED_MACHINE_ID_SHA256='b6d0813151d41a470e041e230e23b116bed3b452b88798b0fe7774c8b9acb968'
readonly EXPECTED_ATTEMPT010_ABSENCE_SHA256='{ATTEMPT010_ABSENCE_SHA256}'
readonly EXPECTED_SUPERSEDED_G13_ATTEMPT011_ABSENCE_SHA256='{SUPERSEDED_G13_ATTEMPT011_ABSENCE_SHA256}'
readonly HOST_PYTHON_LINK='/usr/bin/python3'
'''
    value = replace_exact(value, old_identity, new_identity, "remote identity constants")

    old_artifacts = '''readonly PACKAGE_TAR_BYTES='624640'
readonly PACKAGE_TAR_SHA256='45fcf9611c40269837746d582a25dca54e73c434167599054520e68217a164ff'

readonly BUNDLE='/home/ubuntu/wafer-qeq-m4-g12-4082134d8c6b.bundle'
readonly BUNDLE_BYTES='3704752'
readonly BUNDLE_SHA256='535b9e56d33893730e11bbb86d7fe7ccda7172fe3946fa3ced6350147bbf4c90'

readonly G12='4082134d8c6b6a0137ae0dfb898d2bf026eb7d5e'
readonly G12_TREE='b5205b43444c042836e550c5dd0378aaaa954ea5'
'''
    new_artifacts = f'''readonly PACKAGE_TAR_BYTES='{CORE_PACKAGE_TAR_BYTES}'
readonly PACKAGE_TAR_SHA256='{CORE_PACKAGE_TAR_SHA256}'

readonly BUNDLE="${{PACKAGE}}/wafer-qeq-m4-g14-dcddfd803a2a.bundle"
readonly BUNDLE_BYTES='{G14_BUNDLE_BYTES}'
readonly BUNDLE_SHA256='{G14_BUNDLE_SHA256}'
readonly PRIOR_G12_BUNDLE='/home/ubuntu/wafer-qeq-m4-g12-4082134d8c6b.bundle'
readonly PRIOR_G12_BUNDLE_BYTES='3704752'
readonly PRIOR_G12_BUNDLE_SHA256='535b9e56d33893730e11bbb86d7fe7ccda7172fe3946fa3ced6350147bbf4c90'

readonly G14='{G14}'
readonly G14_TREE='{G14_TREE}'
readonly G13='{G13}'
readonly G13_TREE='{G13_TREE}'
readonly G12='{G12}'
readonly G12_TREE='{G12_TREE}'
'''
    value = replace_exact(value, old_artifacts, new_artifacts, "G14 package and lineage")

    constants_anchor = '''readonly FAILED_ATTEMPT009_Q7="${FAILED_ATTEMPT009_ROOT}/${Q4_REL}"
readonly FAILED_ATTEMPT009_RUN002_RESULTS="${FAILED_ATTEMPT009_ROOT}/results/m4-v2-run-002"
'''
    absence_constants = constants_anchor + '''readonly UNLAUNCHED_ATTEMPT010_PACKAGE='/home/ubuntu/wafer-qeq-m4-q7-package-4082134d8c6b-attempt-010'
readonly UNLAUNCHED_ATTEMPT010_ROOT='/home/ubuntu/wafer-qeq-m4-g12-4082134d8c6b-q7-attempt-010'
readonly UNLAUNCHED_ATTEMPT010_EVIDENCE="${UNLAUNCHED_ATTEMPT010_ROOT}/results/m4-run002-q7-preactivation-4082134d8c6b-attempt-010"
readonly UNLAUNCHED_ATTEMPT010_SCRATCH='/home/ubuntu/wafer-qeq-m4-g12-4082134d8c6b-q7-attempt-010-scratch'
readonly UNLAUNCHED_ATTEMPT010_UNBOUND='/home/ubuntu/waferqeq-q7-unbound-control-4082134d8c6b-attempt-010.txt'
readonly UNLAUNCHED_ATTEMPT010_Q7="${UNLAUNCHED_ATTEMPT010_ROOT}/${Q4_REL}"
readonly UNLAUNCHED_ATTEMPT010_RUN002_RESULTS="${UNLAUNCHED_ATTEMPT010_ROOT}/results/m4-v2-run-002"
readonly SUPERSEDED_G13_ATTEMPT011_PACKAGE='/home/ubuntu/wafer-qeq-m4-q7-package-63b7b66052e0-attempt-011'
readonly SUPERSEDED_G13_ATTEMPT011_ROOT='/home/ubuntu/wafer-qeq-m4-g13-63b7b66052e0-q7-attempt-011'
readonly SUPERSEDED_G13_ATTEMPT011_EVIDENCE="${SUPERSEDED_G13_ATTEMPT011_ROOT}/results/m4-run002-q7-preactivation-63b7b66052e0-attempt-011"
readonly SUPERSEDED_G13_ATTEMPT011_SCRATCH='/home/ubuntu/wafer-qeq-m4-g13-63b7b66052e0-q7-attempt-011-scratch'
readonly SUPERSEDED_G13_ATTEMPT011_UNBOUND='/home/ubuntu/waferqeq-q7-unbound-control-63b7b66052e0-attempt-011.txt'
readonly SUPERSEDED_G13_ATTEMPT011_Q7="${SUPERSEDED_G13_ATTEMPT011_ROOT}/${Q4_REL}"
readonly SUPERSEDED_G13_ATTEMPT011_RUN002_RESULTS="${SUPERSEDED_G13_ATTEMPT011_ROOT}/results/m4-v2-run-002"
'''
    value = replace_exact(value, constants_anchor, absence_constants, "unlaunched namespace constants")

    value = replace_section(
        value,
        "verify_package() {",
        "verify_bundle() {",
        package_verifier_section(),
        "package verifier",
    )
    value = replace_section(
        value,
        "verify_bundle() {",
        "verify_preserved_state() {",
        bundle_verifier_section(),
        "bundle verifiers",
    )
    begin = value.index("attempt008_state_digest() {")
    end = value.index("\nfailed_attempt009_absence_digest() {", begin)
    section = value[begin:end]
    section = replace_count(
        section,
        '"${BUNDLE}"',
        '"${PRIOR_G12_BUNDLE}"',
        2,
        "preserved Attempt008 G12 bundle",
    )
    value = value[:begin] + section + value[end:]

    remote_identity = '''verify_remote_host_identity() {
  local observed_addresses private_matches derived_hostname
  [[ "${EXPECTED_PUBLIC_IPV4}" =~ ^([0-9]{1,3}\\.){3}[0-9]{1,3}$ ]] \
    || die 'frozen public endpoint is malformed'
  derived_hostname="ip-${EXPECTED_PRIVATE_IPV4//./-}"
  [[ "${derived_hostname}" == "${EXPECTED_HOST}" ]] \
    || die 'private IPv4 and hostname contract are not concordant'
  [[ "$(/usr/bin/hostname)" == "${EXPECTED_HOST}" ]] \
    || die 'wrong remote hostname'
  observed_addresses="$(/usr/bin/hostname -I)" \
    || die 'could not inspect remote interface addresses'
  private_matches="$(/usr/bin/printf '%s\\n' "${observed_addresses}" | \
    /usr/bin/awk -v expected="${EXPECTED_PRIVATE_IPV4}" \
      '{ for (i = 1; i <= NF; i++) if ($i == expected) count++ } END { print count + 0 }')" \
    || die 'could not count expected private IPv4'
  [[ "${private_matches}" == '1' ]] \
    || die 'expected private IPv4 is not present exactly once'
  verify_bytes_sha /etc/machine-id \
    "${EXPECTED_MACHINE_ID_BYTES}" "${EXPECTED_MACHINE_ID_SHA256}"
}

'''
    value = replace_exact(
        value,
        "verify_host_python() {",
        remote_identity + "verify_host_python() {",
        "remote identity verifier insertion",
    )

    absence_functions = '''unlaunched_attempt010_absence_digest() {
  local path
  {
    for path in \
      "${UNLAUNCHED_ATTEMPT010_PACKAGE}" "${UNLAUNCHED_ATTEMPT010_ROOT}" \
      "${UNLAUNCHED_ATTEMPT010_EVIDENCE}" "${UNLAUNCHED_ATTEMPT010_SCRATCH}" \
      "${UNLAUNCHED_ATTEMPT010_UNBOUND}" "${UNLAUNCHED_ATTEMPT010_Q7}" \
      "${UNLAUNCHED_ATTEMPT010_RUN002_RESULTS}"; do
      /usr/bin/printf 'absent|%s|%s\\n' \
        "$([[ ! -e "${path}" && ! -L "${path}" ]] && /usr/bin/printf true || /usr/bin/printf false)" \
        "${path}"
    done
  } | /usr/bin/sha256sum | /usr/bin/awk '{print $1}'
}

verify_unlaunched_attempt010_absences() {
  local path
  for path in \
    "${UNLAUNCHED_ATTEMPT010_PACKAGE}" "${UNLAUNCHED_ATTEMPT010_ROOT}" \
    "${UNLAUNCHED_ATTEMPT010_EVIDENCE}" "${UNLAUNCHED_ATTEMPT010_SCRATCH}" \
    "${UNLAUNCHED_ATTEMPT010_UNBOUND}" "${UNLAUNCHED_ATTEMPT010_Q7}" \
    "${UNLAUNCHED_ATTEMPT010_RUN002_RESULTS}"; do
    assert_absent "${path}"
  done
}

superseded_g13_attempt011_absence_digest() {
  local path
  {
    for path in \
      "${SUPERSEDED_G13_ATTEMPT011_PACKAGE}" "${SUPERSEDED_G13_ATTEMPT011_ROOT}" \
      "${SUPERSEDED_G13_ATTEMPT011_EVIDENCE}" "${SUPERSEDED_G13_ATTEMPT011_SCRATCH}" \
      "${SUPERSEDED_G13_ATTEMPT011_UNBOUND}" "${SUPERSEDED_G13_ATTEMPT011_Q7}" \
      "${SUPERSEDED_G13_ATTEMPT011_RUN002_RESULTS}"; do
      /usr/bin/printf 'absent|%s|%s\\n' \
        "$([[ ! -e "${path}" && ! -L "${path}" ]] && /usr/bin/printf true || /usr/bin/printf false)" \
        "${path}"
    done
  } | /usr/bin/sha256sum | /usr/bin/awk '{print $1}'
}

verify_superseded_g13_attempt011_absences() {
  local path
  for path in \
    "${SUPERSEDED_G13_ATTEMPT011_PACKAGE}" "${SUPERSEDED_G13_ATTEMPT011_ROOT}" \
    "${SUPERSEDED_G13_ATTEMPT011_EVIDENCE}" "${SUPERSEDED_G13_ATTEMPT011_SCRATCH}" \
    "${SUPERSEDED_G13_ATTEMPT011_UNBOUND}" "${SUPERSEDED_G13_ATTEMPT011_Q7}" \
    "${SUPERSEDED_G13_ATTEMPT011_RUN002_RESULTS}"; do
    assert_absent "${path}"
  done
}

'''
    value = replace_exact(
        value,
        "failed_attempt009_absence_digest() {",
        absence_functions + "failed_attempt009_absence_digest() {",
        "historical absence verifier insertion",
    )

    # Keep the historical prior007 August timestamp rule; only the three live
    # Attempt011 windows move to Sep 2-4 UTC.
    old_window = "2026-08-(1[7-9]|2[0-9]|3[01])"
    new_window = "2026-09-(0[2-4])"
    begin = value.index("verify_utc_window() {")
    end = value.index("\nverify_package() {", begin)
    window_section = value[begin:end]
    window_section = replace_exact(
        window_section, old_window, new_window, "remote live UTC window"
    )
    value = value[:begin] + window_section + value[end:]
    begin = value.index("build_prewrite_diagnostic_frame() {")
    end = value.index("\nbuild_bracket_completion_frame() {", begin)
    prewrite_section = value[begin:end]
    historical_window = "2026-08-(?:1[7-9]|2[0-9]|3[01])"
    if prewrite_section.count(historical_window) != 2:
        fail("prewrite historical/live UTC window cardinality differs")
    live_window_offset = prewrite_section.rfind(historical_window)
    prewrite_section = (
        prewrite_section[:live_window_offset]
        + "2026-09-(?:0[2-4])"
        + prewrite_section[live_window_offset + len(historical_window) :]
    )
    value = value[:begin] + prewrite_section + value[end:]
    begin = value.index("build_bracket_completion_frame() {")
    end = value.index("\nemit_stable_q7_record() {", begin)
    completion_section = value[begin:end]
    completion_section = replace_exact(
        completion_section,
        "2026-08-(?:1[7-9]|2[0-9]|3[01])",
        "2026-09-(?:0[2-4])",
        "completion UTC window",
    )
    value = value[:begin] + completion_section + value[end:]

    # The diagnostic authenticates the preserved G12 bundle under its own
    # commit while binding the fresh qualification to G14.  It also carries
    # independently inspectable maps and exact digests for both namespaces
    # that must remain absent throughout this launch.
    value = replace_exact(
        value,
        '''    failed_attempt009_absence_digest,
    governance_commit,
    governance_tree,
''',
        '''    failed_attempt009_absence_digest,
    unlaunched_attempt010_absence_digest,
    expected_unlaunched_attempt010_absence_digest,
    superseded_g13_attempt011_absence_digest,
    expected_superseded_g13_attempt011_absence_digest,
    prior_bundle_commit,
    governance_commit,
    governance_tree,
''',
        "prewrite diagnostic digest arguments",
    )
    value = replace_exact(
        value,
        '+ governance_commit.encode("ascii")',
        '+ prior_bundle_commit.encode("ascii")',
        "preserved bundle header governance",
    )
    value = replace_exact(
        value,
        '"sole_ref_commit": governance_commit,',
        '"sole_ref_commit": prior_bundle_commit,',
        "preserved bundle sole-ref governance",
    )

    absence_validation_anchor = '''if [item["role"] for item in absences] != sorted(item["role"] for item in absences):
    fail("absence roles are not in canonical C order")
'''
    absence_validation = absence_validation_anchor + '''

def exact_absence_subset(prefix, expected_roles, digest_roles):
    selected = [item for item in absences if item["role"].startswith(prefix)]
    if [item["role"] for item in selected] != expected_roles:
        fail(f"{prefix} exact absence role map differs")
    if sorted(digest_roles) != expected_roles or len(set(digest_roles)) != 7:
        fail(f"{prefix} exact shell-order digest roles differ")
    selected_by_role = {item["role"]: item for item in selected}
    payload = "".join(
        "absent|true|{}\\n".format(selected_by_role[role]["path"])
        for role in digest_roles
    ).encode("ascii")
    return selected, hashlib.sha256(payload).hexdigest()


unlaunched_attempt010_absences, calculated_attempt010_absence_digest = (
    exact_absence_subset(
        "attempt010_",
        [
            "attempt010_control",
            "attempt010_evidence",
            "attempt010_package",
            "attempt010_q7",
            "attempt010_root",
            "attempt010_run002_results",
            "attempt010_scratch",
        ],
        [
            "attempt010_package",
            "attempt010_root",
            "attempt010_evidence",
            "attempt010_scratch",
            "attempt010_control",
            "attempt010_q7",
            "attempt010_run002_results",
        ],
    )
)
if (
    unlaunched_attempt010_absence_digest
    != expected_unlaunched_attempt010_absence_digest
    or calculated_attempt010_absence_digest
    != expected_unlaunched_attempt010_absence_digest
):
    fail("unlaunched attempt-010 exact absence digest differs")
superseded_g13_attempt011_absences, calculated_g13_attempt011_absence_digest = (
    exact_absence_subset(
        "superseded_g13_attempt011_",
        [
            "superseded_g13_attempt011_control",
            "superseded_g13_attempt011_evidence",
            "superseded_g13_attempt011_package",
            "superseded_g13_attempt011_q7",
            "superseded_g13_attempt011_root",
            "superseded_g13_attempt011_run002_results",
            "superseded_g13_attempt011_scratch",
        ],
        [
            "superseded_g13_attempt011_package",
            "superseded_g13_attempt011_root",
            "superseded_g13_attempt011_evidence",
            "superseded_g13_attempt011_scratch",
            "superseded_g13_attempt011_control",
            "superseded_g13_attempt011_q7",
            "superseded_g13_attempt011_run002_results",
        ],
    )
)
if (
    superseded_g13_attempt011_absence_digest
    != expected_superseded_g13_attempt011_absence_digest
    or calculated_g13_attempt011_absence_digest
    != expected_superseded_g13_attempt011_absence_digest
):
    fail("superseded G13 attempt-011 exact absence digest differs")
'''
    value = replace_exact(
        value,
        absence_validation_anchor,
        absence_validation,
        "diagnostic exact absence-map validation",
    )

    value = replace_exact(
        value,
        '''    "process_census": process_census,
}''',
        '''    "process_census": process_census,
    "superseded_g13_attempt011_absence_digest": superseded_g13_attempt011_absence_digest,
    "superseded_g13_attempt011_absences": superseded_g13_attempt011_absences,
    "unlaunched_attempt010_absence_digest": unlaunched_attempt010_absence_digest,
    "unlaunched_attempt010_absences": unlaunched_attempt010_absences,
}''',
        "bounded-state absence custody",
    )
    value = replace_exact(
        value,
        '''        "scoped_inventory_deltas_excluded_at_observation": True,
        "unscoped_remote_inventory_deltas_excluded": False,
''',
        '''        "scoped_inventory_deltas_excluded_at_observation": True,
        "superseded_g13_attempt011_absence_digest": superseded_g13_attempt011_absence_digest,
        "superseded_g13_attempt011_absences": superseded_g13_attempt011_absences,
        "superseded_g13_attempt011_absences_only": True,
        "unlaunched_attempt010_absence_digest": unlaunched_attempt010_absence_digest,
        "unlaunched_attempt010_absences": unlaunched_attempt010_absences,
        "unlaunched_attempt010_absences_only": True,
        "unscoped_remote_inventory_deltas_excluded": False,
''',
        "diagnostic absence custody",
    )
    value = replace_exact(
        value,
        '''        "and attempt-008 state, failed attempt-009 namespace absences, and fresh "
        "attempt-011 namespace absences; not a qualification, scientific, execution, "
''',
        '''        "and attempt-008 state, failed attempt-009 namespace absences, unlaunched "
        "attempt-010 namespace absences, superseded G13 attempt-011 namespace absences, "
        "and fresh G14 attempt-011 namespace absences; not a qualification, scientific, execution, "
''',
        "diagnostic observation scope",
    )

    value = replace_exact(
        value,
        '''    "${FAILED_ATTEMPT009_ABSENCE_BEFORE}" "${G12}" "${G12_TREE}" \\
''',
        '''    "${FAILED_ATTEMPT009_ABSENCE_BEFORE}" \\
    "${UNLAUNCHED_ATTEMPT010_ABSENCE_BEFORE}" "${EXPECTED_ATTEMPT010_ABSENCE_SHA256}" \\
    "${SUPERSEDED_G13_ATTEMPT011_ABSENCE_BEFORE}" "${EXPECTED_SUPERSEDED_G13_ATTEMPT011_ABSENCE_SHA256}" \\
    "${G12}" "${G14}" "${G14_TREE}" \\
''',
        "prewrite diagnostic bound identities",
    )
    value = replace_exact(
        value,
        '''    attempt009_scratch "${FAILED_ATTEMPT009_SCRATCH}" \\
    attempt010_control "${UNBOUND}" \\
''',
        '''    attempt009_scratch "${FAILED_ATTEMPT009_SCRATCH}" \\
    attempt010_control "${UNLAUNCHED_ATTEMPT010_UNBOUND}" \\
    attempt010_evidence "${UNLAUNCHED_ATTEMPT010_EVIDENCE}" \\
    attempt010_package "${UNLAUNCHED_ATTEMPT010_PACKAGE}" \\
    attempt010_q7 "${UNLAUNCHED_ATTEMPT010_Q7}" \\
    attempt010_root "${UNLAUNCHED_ATTEMPT010_ROOT}" \\
    attempt010_run002_results "${UNLAUNCHED_ATTEMPT010_RUN002_RESULTS}" \\
    attempt010_scratch "${UNLAUNCHED_ATTEMPT010_SCRATCH}" \\
    attempt011_control "${UNBOUND}" \\
''',
        "prewrite Attempt010 absence map",
    )
    for old_role, new_role, variable in (
        ("attempt010_evidence", "attempt011_evidence", "EVIDENCE"),
        ("attempt010_package", "attempt011_package", "PACKAGE"),
        ("attempt010_q7", "attempt011_q7", "Q4"),
        ("attempt010_root", "attempt011_root", "ROOT"),
        ("attempt010_run002_results", "attempt011_run002_results", "RUN002_RESULTS"),
    ):
        value = replace_exact(
            value,
            f'    {old_role} "${{{variable}}}"',
            f'    {new_role} "${{{variable}}}"',
            f"prewrite active {new_role} role",
        )
    value = replace_exact(
        value,
        '''    attempt010_scratch "${SCRATCH}" \\
    run002_claim "${RUN002_CLAIM}"
''',
        '''    attempt011_scratch "${SCRATCH}" \\
    run002_claim "${RUN002_CLAIM}" \\
    superseded_g13_attempt011_control "${SUPERSEDED_G13_ATTEMPT011_UNBOUND}" \\
    superseded_g13_attempt011_evidence "${SUPERSEDED_G13_ATTEMPT011_EVIDENCE}" \\
    superseded_g13_attempt011_package "${SUPERSEDED_G13_ATTEMPT011_PACKAGE}" \\
    superseded_g13_attempt011_q7 "${SUPERSEDED_G13_ATTEMPT011_Q7}" \\
    superseded_g13_attempt011_root "${SUPERSEDED_G13_ATTEMPT011_ROOT}" \\
    superseded_g13_attempt011_run002_results "${SUPERSEDED_G13_ATTEMPT011_RUN002_RESULTS}" \\
    superseded_g13_attempt011_scratch "${SUPERSEDED_G13_ATTEMPT011_SCRATCH}"
''',
        "prewrite superseded G13 absence map",
    )

    # Current G14 semantic bindings; preserved G12 literals remain untouched.
    value = replace_count(
        value,
        '\"governance_commit\":\"4082134d8c6b6a0137ae0dfb898d2bf026eb7d5e\"',
        f'\"governance_commit\":\"{G14}\"',
        2,
        "current governance evidence",
    )
    value = replace_count(
        value,
        "64abe59c8a5b1b19373adc0f754352706573405ec9e828417e61a30eae9875dc",
        "c10297e2423583124ba092c0c26e9b613e2c2bf38fcd46d8b6234739b2c6e6ee",
        2,
        "G14 unbound-control hash placeholder",
    )
    # SHA-256 of the exact 41-byte G14 control token including its final LF.
    value = replace_count(
        value,
        '"qualification_namespace":{"attempt":10,"series":"q7"}',
        '"qualification_namespace":{"attempt":11,"series":"q7"}',
        1,
        "Q7 post-success namespace grep",
    )
    value = replace_exact(
        value,
        '"attempt010_namespace_write_performed_before_observation": False,',
        '"attempt011_namespace_write_performed_before_observation": False,',
        "current prewrite namespace-write authority key",
    )
    value = replace_exact(
        value,
        '"schema": "waferqeq.m4-run002-q7-attempt010-integrated-readonly-prewrite.v1",',
        '"schema": "waferqeq.m4-run002-q7-attempt011-integrated-readonly-prewrite.v1",',
        "current prewrite diagnostic schema",
    )
    value = replace_exact(
        value,
        '"schema": "waferqeq.m4-run002-q7-attempt010-integrated-readonly-bracket-completion.v1",',
        '"schema": "waferqeq.m4-run002-q7-attempt011-integrated-readonly-bracket-completion.v1",',
        "current bracket-completion diagnostic schema",
    )
    value = replace_exact(
        value,
        'namespace.get("attempt") != 10',
        'namespace.get("attempt") != 11',
        "terminal Q7 namespace attempt scalar",
    )

    old_lineage_start = '''  [[ "$(git_ro -C "${ROOT}" rev-parse HEAD)" == "${G12}" ]] \\
    || die 'post-success HEAD is not G12'
'''
    old_lineage_end = '''  [[ "$(git_ro -C "${ROOT}" symbolic-ref --quiet HEAD)" == "${BRANCH_REF}" ]] \\
'''
    lineage = '''  [[ "$(git_ro -C "${ROOT}" rev-parse HEAD)" == "${G14}" ]] \
    || die 'post-success HEAD is not G14'
  [[ "$(git_ro -C "${ROOT}" rev-parse 'HEAD^{tree}')" == "${G14_TREE}" ]] \
    || die 'post-success tree is not the frozen G14 tree'
  [[ "$(git_ro -C "${ROOT}" rev-parse HEAD^)" == "${G13}" ]] \
    || die 'post-success G14 parent is not G13'
  [[ "$(git_ro -C "${ROOT}" rev-parse 'HEAD^^{tree}')" == "${G13_TREE}" ]] \
    || die 'post-success G13 tree differs'
  [[ "$(git_ro -C "${ROOT}" rev-parse HEAD^^)" == "${G12}" ]] \
    || die 'post-success G13 parent is not G12'
  [[ "$(git_ro -C "${ROOT}" rev-parse 'HEAD^^^{tree}')" == "${G12_TREE}" ]] \
    || die 'post-success G12 tree differs'
  [[ "$(git_ro -C "${ROOT}" rev-parse HEAD^^^)" == "${G11}" ]] \
    || die 'post-success G12 parent is not G11'
  [[ "$(git_ro -C "${ROOT}" rev-parse 'HEAD^^^^{tree}')" == "${G11_TREE}" ]] \
    || die 'post-success G11 tree differs'
  [[ "$(git_ro -C "${ROOT}" rev-parse HEAD^^^^)" == "${A}" ]] \
    || die 'post-success G11 parent is not prior activation A'
  [[ "$(git_ro -C "${ROOT}" rev-parse 'HEAD^^^^^{tree}')" == "${A_TREE}" ]] \
    || die 'post-success prior activation tree differs'
  [[ "$(git_ro -C "${ROOT}" rev-parse HEAD^^^^^)" == "${Q6}" ]] \
    || die 'post-success prior activation parent is not Q6'
  [[ "$(git_ro -C "${ROOT}" rev-parse 'HEAD^^^^^^{tree}')" == "${Q6_TREE}" ]] \
    || die 'post-success Q6 tree differs'
  [[ "$(git_ro -C "${ROOT}" rev-parse HEAD^^^^^^)" == "${G10}" ]] \
    || die 'post-success Q6 parent is not G10'
  [[ "$(git_ro -C "${ROOT}" rev-parse 'HEAD^^^^^^^{tree}')" == "${G10_TREE}" ]] \
    || die 'post-success G10 tree differs'
  [[ "$(git_ro -C "${ROOT}" rev-parse HEAD^^^^^^^)" == "${G9}" ]] \
    || die 'post-success G10 parent is not G9'
  [[ "$(git_ro -C "${ROOT}" rev-parse 'HEAD^^^^^^^^{tree}')" == "${G9_TREE}" ]] \
    || die 'post-success G9 tree differs'
  [[ "$(git_ro -C "${ROOT}" rev-parse HEAD^^^^^^^^)" == "${G8}" ]] \
    || die 'post-success G9 parent is not G8'
  [[ "$(git_ro -C "${ROOT}" rev-parse HEAD^^^^^^^^^)" == "${G7}" ]] \
    || die 'post-success G8 parent is not G7'
'''
    value = replace_section(
        value,
        old_lineage_start,
        old_lineage_end,
        lineage,
        "G14 post-success lineage",
    )

    value = replace_count(value, "verify_bundle", "verify_prior_g12_bundle", 5, "preserved bundle calls")
    value = replace_count(
        value,
        "\nverify_package\n",
        "\nverify_package\nverify_g14_bundle\n",
        3,
        "G14 bundle calls",
    )
    value = replace_exact(
        value,
        '"${PRIOR007_SCRATCH}" "${PRIOR008_PACKAGE}" "${BUNDLE}"',
        '"${PRIOR007_SCRATCH}" "${PRIOR008_PACKAGE}" "${PRIOR_G12_BUNDLE}"',
        "prewrite preserved G12 bundle argument",
    )
    value = replace_exact(
        value,
        '\' "${Q4}" "${G12}" "${EVIDENCE}" "${UNBOUND}"',
        '\' "${Q4}" "${G14}" "${EVIDENCE}" "${UNBOUND}"',
        "terminal Q7 G14 governance",
    )

    # Final evidence inventory differs by the G13 and G14 diff ledgers.
    for old, new, count, label in (
        ("exactly 89 entries", "exactly 93 entries", 1, "evidence total diagnostic"),
        ("== '89'", "== '93'", 1, "evidence total"),
        ("exactly 85 regular files", "exactly 89 regular files", 1, "evidence file diagnostic"),
        ("== '85'", "== '89'", 1, "evidence file total"),
        ("== '23'", "== '27'", 1, "evidence tmp total"),
        (
            "tmp count differs from twenty-three",
            "tmp count differs from twenty-seven",
            1,
            "evidence tmp diagnostic",
        ),
    ):
        value = replace_count(value, old, new, count, label)

    value = replace_exact(
        value,
        "g12-changes.actual\\ng12-changes.expected\\ng4-changes.actual",
        "g12-changes.actual\\ng12-changes.expected\\n"
        "g13-changes.actual\\ng13-changes.expected\\n"
        "g14-changes.actual\\ng14-changes.expected\\n"
        "g4-changes.actual",
        "G13/G14 retained tmp inventory",
    )

    value = replace_exact(
        value,
        '''[[ "$(/usr/bin/hostname)" == "${EXPECTED_HOST}" ]] || die 'wrong remote host'
verify_bytes_sha /etc/machine-id \\
  "${EXPECTED_MACHINE_ID_BYTES}" "${EXPECTED_MACHINE_ID_SHA256}"
''',
        '''verify_remote_host_identity
''',
        "initial endpoint/private/hostname/machine identity",
    )

    initial_absence_anchor = '''verify_host_python
verify_utc_window
assert_absent "${PACKAGE}"
'''
    initial_absence_checks = '''verify_host_python
verify_utc_window
verify_unlaunched_attempt010_absences
UNLAUNCHED_ATTEMPT010_ABSENCE_BEFORE="$(unlaunched_attempt010_absence_digest)" \\
  || die 'could not hash unlaunched attempt-010 namespace absences before attempt-011'
readonly UNLAUNCHED_ATTEMPT010_ABSENCE_BEFORE
[[ "${UNLAUNCHED_ATTEMPT010_ABSENCE_BEFORE}" == "${EXPECTED_ATTEMPT010_ABSENCE_SHA256}" ]] \\
  || die 'unlaunched attempt-010 exact absence digest differs before first write'
verify_superseded_g13_attempt011_absences
SUPERSEDED_G13_ATTEMPT011_ABSENCE_BEFORE="$(superseded_g13_attempt011_absence_digest)" \\
  || die 'could not hash superseded G13 attempt-011 namespace absences before fresh attempt-011'
readonly SUPERSEDED_G13_ATTEMPT011_ABSENCE_BEFORE
[[ "${SUPERSEDED_G13_ATTEMPT011_ABSENCE_BEFORE}" == "${EXPECTED_SUPERSEDED_G13_ATTEMPT011_ABSENCE_SHA256}" ]] \\
  || die 'superseded G13 attempt-011 exact absence digest differs before first write'
assert_absent "${PACKAGE}"
'''
    value = replace_exact(
        value,
        initial_absence_anchor,
        initial_absence_checks,
        "initial historical absence custody",
    )

    closing_anchor = '''[[ "$(failed_attempt009_absence_digest)" == "${FAILED_ATTEMPT009_ABSENCE_BEFORE}" ]] \\
  || die 'failed attempt-009 namespace absences changed during prewrite diagnostic construction'
verify_host_python
assert_absent "${PACKAGE}"
verify_no_prohibited_processes
'''
    closing_checks = '''[[ "$(failed_attempt009_absence_digest)" == "${FAILED_ATTEMPT009_ABSENCE_BEFORE}" ]] \\
  || die 'failed attempt-009 namespace absences changed during prewrite diagnostic construction'
verify_remote_host_identity
verify_host_python
verify_unlaunched_attempt010_absences
[[ "$(unlaunched_attempt010_absence_digest)" == "${UNLAUNCHED_ATTEMPT010_ABSENCE_BEFORE}" \\
    && "${UNLAUNCHED_ATTEMPT010_ABSENCE_BEFORE}" == "${EXPECTED_ATTEMPT010_ABSENCE_SHA256}" ]] \\
  || die 'unlaunched attempt-010 absences changed during prewrite diagnostic construction'
verify_superseded_g13_attempt011_absences
[[ "$(superseded_g13_attempt011_absence_digest)" == "${SUPERSEDED_G13_ATTEMPT011_ABSENCE_BEFORE}" \\
    && "${SUPERSEDED_G13_ATTEMPT011_ABSENCE_BEFORE}" == "${EXPECTED_SUPERSEDED_G13_ATTEMPT011_ABSENCE_SHA256}" ]] \\
  || die 'superseded G13 attempt-011 absences changed during prewrite diagnostic construction'
assert_absent "${PACKAGE}"
verify_no_prohibited_processes
'''
    value = replace_exact(
        value,
        closing_anchor,
        closing_checks,
        "last prewrite identity and absence checks",
    )

    prequal_anchor = '''[[ "$(failed_attempt009_absence_digest)" == "${FAILED_ATTEMPT009_ABSENCE_BEFORE}" ]] \\
  || die 'failed attempt-009 namespace absences changed during transport prelaunch'
verify_host_python
verify_no_prohibited_processes
verify_utc_window
/usr/bin/printf 'ATTEMPT011_PRELAUNCH_OK\\n'

QUALIFIER_INVOCATIONS='0'
[[ "${QUALIFIER_INVOCATIONS}" == '0' ]] || die 'qualifier invocation counter is not fresh'
QUALIFIER_INVOCATIONS='1'
readonly QUALIFIER_INVOCATIONS
'''
    prequal_checks = '''[[ "$(failed_attempt009_absence_digest)" == "${FAILED_ATTEMPT009_ABSENCE_BEFORE}" ]] \\
  || die 'failed attempt-009 namespace absences changed during transport prelaunch'
QUALIFIER_INVOCATIONS='0'
[[ "${QUALIFIER_INVOCATIONS}" == '0' ]] || die 'qualifier invocation counter is not fresh'
QUALIFIER_INVOCATIONS='1'
readonly QUALIFIER_INVOCATIONS
verify_remote_host_identity
verify_host_python
verify_unlaunched_attempt010_absences
[[ "$(unlaunched_attempt010_absence_digest)" == "${UNLAUNCHED_ATTEMPT010_ABSENCE_BEFORE}" \\
    && "${UNLAUNCHED_ATTEMPT010_ABSENCE_BEFORE}" == "${EXPECTED_ATTEMPT010_ABSENCE_SHA256}" ]] \\
  || die 'unlaunched attempt-010 absences changed before the sole qualifier call'
verify_superseded_g13_attempt011_absences
[[ "$(superseded_g13_attempt011_absence_digest)" == "${SUPERSEDED_G13_ATTEMPT011_ABSENCE_BEFORE}" \\
    && "${SUPERSEDED_G13_ATTEMPT011_ABSENCE_BEFORE}" == "${EXPECTED_SUPERSEDED_G13_ATTEMPT011_ABSENCE_SHA256}" ]] \\
  || die 'superseded G13 attempt-011 absences changed before the sole qualifier call'
verify_no_prohibited_processes
verify_utc_window
/usr/bin/printf 'ATTEMPT011_PRELAUNCH_OK\\n'
'''
    value = replace_exact(
        value,
        prequal_anchor,
        prequal_checks,
        "immediate prequalifier identity/time/process block",
    )

    post_anchor = '''[[ "${FAILED_ATTEMPT009_ABSENCE_AFTER}" == "${FAILED_ATTEMPT009_ABSENCE_BEFORE}" ]] \\
  || die 'failed attempt-009 namespace absences changed during attempt-011'
verify_superseded_absences
verify_host_python
'''
    post_checks = '''[[ "${FAILED_ATTEMPT009_ABSENCE_AFTER}" == "${FAILED_ATTEMPT009_ABSENCE_BEFORE}" ]] \\
  || die 'failed attempt-009 namespace absences changed during attempt-011'
verify_unlaunched_attempt010_absences
UNLAUNCHED_ATTEMPT010_ABSENCE_AFTER="$(unlaunched_attempt010_absence_digest)" \\
  || die 'could not hash unlaunched attempt-010 namespace absences after attempt-011'
readonly UNLAUNCHED_ATTEMPT010_ABSENCE_AFTER
[[ "${UNLAUNCHED_ATTEMPT010_ABSENCE_AFTER}" == "${UNLAUNCHED_ATTEMPT010_ABSENCE_BEFORE}" \\
    && "${UNLAUNCHED_ATTEMPT010_ABSENCE_AFTER}" == "${EXPECTED_ATTEMPT010_ABSENCE_SHA256}" ]] \\
  || die 'unlaunched attempt-010 namespace absences changed during attempt-011'
verify_superseded_g13_attempt011_absences
SUPERSEDED_G13_ATTEMPT011_ABSENCE_AFTER="$(superseded_g13_attempt011_absence_digest)" \\
  || die 'could not hash superseded G13 attempt-011 namespace absences after fresh attempt-011'
readonly SUPERSEDED_G13_ATTEMPT011_ABSENCE_AFTER
[[ "${SUPERSEDED_G13_ATTEMPT011_ABSENCE_AFTER}" == "${SUPERSEDED_G13_ATTEMPT011_ABSENCE_BEFORE}" \\
    && "${SUPERSEDED_G13_ATTEMPT011_ABSENCE_AFTER}" == "${EXPECTED_SUPERSEDED_G13_ATTEMPT011_ABSENCE_SHA256}" ]] \\
  || die 'superseded G13 attempt-011 namespace absences changed during fresh attempt-011'
verify_superseded_absences
verify_remote_host_identity
verify_host_python
'''
    value = replace_exact(
        value,
        post_anchor,
        post_checks,
        "postqualification absence and identity checks",
    )

    return value


def transform_controller(
    source: str,
    template_bytes: int,
    template_sha256: str,
    materialized_bytes: int,
    materialized_sha256: str,
) -> str:
    assert CORE_PACKAGE_TAR_NAME is not None
    assert CORE_PACKAGE_TAR_BYTES is not None
    assert CORE_PACKAGE_TAR_SHA256 is not None
    assert CORE_Q7_TEST_COUNT is not None

    value = replace_count(source, "ATTEMPT010", "ATTEMPT011", 18, "controller marker rename")
    value = replace_count(value, "attempt-010", "attempt-011", 11, "controller label rename")
    value = replace_count(value, "attempt010", "attempt011", 14, "controller schema/name rename")
    value = replace_count(
        value, "Q7_G12_ATTEMPT011", "Q7_G14_ATTEMPT011", 2, "controller payload marker"
    )
    value = replace_exact(
        value,
        "[long] $namespace['attempt'] -ne 10L",
        "[long] $namespace['attempt'] -ne 11L",
        "controller Q7 namespace attempt scalar",
    )

    replacements = (
        (
            "q7-attempt011-one-connection-driver-v1.template.sh",
            TEMPLATE.name,
            1,
            "controller template name",
        ),
        (
            "wafer-qeq-m4-q7-package-4082134d8c6b-attempt-011.tar",
            CORE_PACKAGE_TAR_NAME,
            1,
            "controller package name",
        ),
        (
            "q7-attempt011-one-connection-driver-v1.materialized-v1.sh",
            MATERIALIZED.name,
            1,
            "controller materialized name",
        ),
        (
            "m4_sparse_multicast_run002_preactivation_v7.attempt-011.retrieved-v1.json",
            "m4_sparse_multicast_run002_preactivation_v7.attempt-011.g14-retrieved-v1.json",
            1,
            "controller retrieved output name",
        ),
        ("150826L", f"{template_bytes}L", 1, "controller template bytes"),
        (
            "9b088df714d34c4bf9ab6814921af4ad3680514b757c6d162c5324ea0dd6a460",
            template_sha256,
            1,
            "controller template SHA-256",
        ),
        ("624640L", f"{CORE_PACKAGE_TAR_BYTES}L", 1, "controller package bytes"),
        (
            "45fcf9611c40269837746d582a25dca54e73c434167599054520e68217a164ff",
            CORE_PACKAGE_TAR_SHA256,
            1,
            "controller package SHA-256",
        ),
        ("95L", f"{KNOWN_HOSTS_BYTES}L", 1, "controller known-hosts bytes"),
        (
            "54a143596ae5edb071e560ae007781fe9618273be6a7c893f8159adb5412cebd",
            KNOWN_HOSTS_SHA256,
            1,
            "controller known-hosts SHA-256",
        ),
        ("994599L", f"{materialized_bytes}L", 1, "controller materialized bytes"),
        (
            "a2a617deacb8f020feb9e74603b1b17ee4a0f65642c1d397c657f84a9dbbba8f",
            materialized_sha256,
            1,
            "controller materialized SHA-256",
        ),
        (G12, G14, 1, "controller G14 governance"),
        (G12_TREE, G14_TREE, 1, "controller G14 tree"),
        (
            "/home/ubuntu/wafer-qeq-m4-q7-package-4082134d8c6b-attempt-011",
            "/home/ubuntu/wafer-qeq-m4-q7-package-dcddfd803a2a-attempt-011",
            1,
            "controller active package path",
        ),
        (
            "/home/ubuntu/wafer-qeq-m4-g12-4082134d8c6b-q7-attempt-011",
            "/home/ubuntu/wafer-qeq-m4-g14-dcddfd803a2a-q7-attempt-011",
            1,
            "controller active root",
        ),
        (
            "m4-run002-q7-preactivation-4082134d8c6b-attempt-011",
            "m4-run002-q7-preactivation-dcddfd803a2a-attempt-011",
            2,
            "controller active evidence",
        ),
        (
            "/home/ubuntu/waferqeq-q7-unbound-control-4082134d8c6b-attempt-011.txt",
            "/home/ubuntu/waferqeq-q7-unbound-control-dcddfd803a2a-attempt-011.txt",
            1,
            "controller active control",
        ),
        ("ubuntu@16.171.34.189", "ubuntu@13.60.31.131", 1, "controller endpoint"),
        ("HostKeyAlias=16.171.34.189", "HostKeyAlias=13.60.31.131", 1, "host-key alias"),
        ("583", str(CORE_Q7_TEST_COUNT), 2, "controller focused-test count"),
    )
    for old, new, count, label in replacements:
        value = replace_count(value, old, new, count, label)

    value = replace_exact(
        value,
        "# Q7 attempt-011 one-connection materializer v1.",
        "# Q7 attempt-011 one-connection materializer v4.",
        "controller forward version label",
    )

    old_constants = '''$ExpectedGovernance = 'dcddfd803a2a4a79b2e5f34eba4057dc243fb36f'
$ExpectedGovernanceTree = '3880bea4697b3eee88aec33a632a01f5bc4544aa'
$ExpectedBundlePath = '/home/ubuntu/wafer-qeq-m4-g12-4082134d8c6b.bundle'
'''
    new_constants = f'''$ExpectedGovernance = '{G14}'
$ExpectedGovernanceTree = '{G14_TREE}'
$ExpectedPriorGovernance = '{G12}'
$ExpectedPublicIpv4 = '13.60.31.131'
$ExpectedPrivateIpv4 = '172.31.47.234'
$ExpectedRemoteHostname = 'ip-172-31-47-234'
$ExpectedRemoteMachineIdBytes = 33L
$ExpectedRemoteMachineIdSha256 = 'b6d0813151d41a470e041e230e23b116bed3b452b88798b0fe7774c8b9acb968'
$ExpectedBundlePath = '/home/ubuntu/wafer-qeq-m4-g12-4082134d8c6b.bundle'
'''
    value = replace_exact(value, old_constants, new_constants, "controller identity constants")

    historical_anchor = (
        "$ExpectedFailed009AbsenceDigest = "
        "'04bb4fcc3b8a6cd947b5e3b4be93cb78c437b72ba8c8603799d1c0e9eb234de1'\n"
    )
    historical_constants = historical_anchor + f'''$ExpectedUnlaunched010Package = '/home/ubuntu/wafer-qeq-m4-q7-package-4082134d8c6b-attempt-010'
$ExpectedUnlaunched010Root = '/home/ubuntu/wafer-qeq-m4-g12-4082134d8c6b-q7-attempt-010'
$ExpectedUnlaunched010Scratch = $ExpectedUnlaunched010Root + '-scratch'
$ExpectedUnlaunched010Evidence = $ExpectedUnlaunched010Root + '/results/m4-run002-q7-preactivation-4082134d8c6b-attempt-010'
$ExpectedUnlaunched010Control = '/home/ubuntu/waferqeq-q7-unbound-control-4082134d8c6b-attempt-010.txt'
$ExpectedUnlaunched010Q7 = $ExpectedUnlaunched010Root + '/provenance/qualifications/m4_sparse_multicast_run002_preactivation_v7.json'
$ExpectedUnlaunched010Run002Results = $ExpectedUnlaunched010Root + '/results/m4-v2-run-002'
$ExpectedUnlaunched010AbsenceDigest = '{ATTEMPT010_ABSENCE_SHA256}'
$ExpectedSupersededG13Package = '/home/ubuntu/wafer-qeq-m4-q7-package-63b7b66052e0-attempt-011'
$ExpectedSupersededG13Root = '/home/ubuntu/wafer-qeq-m4-g13-63b7b66052e0-q7-attempt-011'
$ExpectedSupersededG13Scratch = $ExpectedSupersededG13Root + '-scratch'
$ExpectedSupersededG13Evidence = $ExpectedSupersededG13Root + '/results/m4-run002-q7-preactivation-63b7b66052e0-attempt-011'
$ExpectedSupersededG13Control = '/home/ubuntu/waferqeq-q7-unbound-control-63b7b66052e0-attempt-011.txt'
$ExpectedSupersededG13Q7 = $ExpectedSupersededG13Root + '/provenance/qualifications/m4_sparse_multicast_run002_preactivation_v7.json'
$ExpectedSupersededG13Run002Results = $ExpectedSupersededG13Root + '/results/m4-v2-run-002'
$ExpectedSupersededG13AbsenceDigest = '{SUPERSEDED_G13_ATTEMPT011_ABSENCE_SHA256}'
'''
    value = replace_exact(
        value, historical_anchor, historical_constants, "controller absence constants"
    )

    value = replace_exact(
        value,
        "$KnownHostsSha256Expected = '" + KNOWN_HOSTS_SHA256 + "'\n",
        "$KnownHostsSha256Expected = '" + KNOWN_HOSTS_SHA256 + "'\n"
        "$KnownHostsLineExpected = '13.60.31.131 ssh-ed25519 "
        "AAAAC3NzaC1lZDI1NTE5AAAAIJ5bcSVyYxaHP6WHqCk8mph+QzwZPh+N1j5HBSYHIzk5' + "
        "[string][char] 10\n"
        f"$IdentityBytesExpected = {PEM_BYTES}L\n"
        f"$IdentitySha256Expected = '{PEM_SHA256}'\n",
        "controller exact pin and PEM identities",
    )
    value = replace_exact(
        value,
        "    '-o', 'ConnectionAttempts=1',\n",
        "    '-o', 'ConnectionAttempts=1',\n    '-o', 'ConnectTimeout=15',\n",
        "controller connect timeout",
    )

    local_utc_function = '''function Assert-LocalLaunchUtc {
    param([Parameter(Mandatory = $true)][DateTime] $Utc)
    if ($Utc.Kind -ne [DateTimeKind]::Utc) {
        Stop-Materializer 'local launch time is not explicitly UTC'
    }
    $windowStart = [DateTime]::new(2026, 9, 2, 0, 0, 0, [DateTimeKind]::Utc)
    $windowEnd = [DateTime]::new(2026, 9, 5, 0, 0, 0, [DateTimeKind]::Utc)
    if ($Utc -lt $windowStart -or $Utc -ge $windowEnd) {
        Stop-Materializer 'local UTC is outside the frozen Sep 2-4 launch window'
    }
}

'''
    value = replace_exact(
        value,
        "function Assert-RegularNonReparseFile {",
        local_utc_function + "function Assert-RegularNonReparseFile {",
        "local UTC launch gate",
    )
    value = replace_exact(
        value,
        '''function Get-Sha256Hex {
''',
        '''if ($RemoteTarget -cne ('ubuntu@' + $ExpectedPublicIpv4)) {
    Stop-Materializer 'public endpoint and remote target are not concordant'
}
if (('ip-' + $ExpectedPrivateIpv4.Replace('.', '-')) -cne $ExpectedRemoteHostname) {
    Stop-Materializer 'private IPv4 and remote hostname are not concordant'
}

function Get-Sha256Hex {
''',
        "controller local endpoint concordance",
    )
    value = replace_exact(
        value,
        '''    Assert-RegularNonReparseFile $IdentityPath
    [void] (Read-AuthenticatedFile $KnownHostsPath $KnownHostsBytesExpected $KnownHostsSha256Expected)
    Assert-ReadOnlyFile $KnownHostsPath
''',
        '''    [void] (Read-AuthenticatedFile $IdentityPath $IdentityBytesExpected $IdentitySha256Expected)
    [byte[]] $knownHostsBytes = Read-AuthenticatedFile $KnownHostsPath $KnownHostsBytesExpected $KnownHostsSha256Expected
    if ($Utf8Strict.GetString($knownHostsBytes) -cne $KnownHostsLineExpected) {
        Stop-Materializer 'known-hosts is not the exact single-line pinned ED25519 key'
    }
    Assert-ReadOnlyFile $KnownHostsPath
''',
        "launch PEM and known-host pin authentication",
    )
    value = replace_exact(
        value,
        '''        # Sole SSH start: no probe, retry, fallback, cleanup, or second call.
        if (-not $process.Start()) {
''',
        '''        # Sole SSH start: no probe, retry, fallback, cleanup, or second call.
        # This local UTC rejection is the final operation before Process.Start.
        Assert-LocalLaunchUtc ([DateTime]::UtcNow)
        if (-not $process.Start()) {
''',
        "immediate local UTC gate before sole Process.Start",
    )
    value = replace_exact(
        value,
        '''        elseif ($exitCode -ne 0) {
            $failures.Add("exit code: $exitCode")
        }
        if ($failures.Count -gt 0) {
''',
        '''        elseif ($exitCode -ne 0) {
            $failures.Add("exit code: $exitCode")
        }
        if ($stderrBytes.LongLength -ne 0) {
            $failures.Add("stderr bytes on nominal success path: $($stderrBytes.LongLength)")
        }
        if ($failures.Count -gt 0) {
''',
        "successful stderr emptiness",
    )

    # Preserve the historical Attempt007 August date; only current prewrite,
    # completion, and the two live remote UTC markers move to Sep 2-4.
    old_date = "2026-08-(?:1[7-9]|2[0-9]|3[01])"
    new_date = "2026-09-(?:0[2-4])"
    for start, end, label in (
        ("function Assert-PrewriteDiagnosticPayload {", "function Assert-BracketCompletionPayload {", "controller prewrite UTC"),
        ("function Assert-BracketCompletionPayload {", "function Assert-Q7Payload {", "controller completion UTC"),
        ("function Assert-SuccessfulRemoteOutput {", "function Publish-CapturedSshStreams {", "controller remote UTC markers"),
    ):
        begin = value.index(start)
        finish = value.index(end, begin)
        section = value[begin:finish]
        section = replace_exact(section, old_date, new_date, label)
        value = value[:begin] + section + value[finish:]

    value = replace_exact(
        value,
        '''        'and attempt-008 state, failed attempt-009 namespace absences, and fresh ' +
        'attempt-011 namespace absences; not a qualification, scientific, execution, ' +
''',
        '''        'and attempt-008 state, failed attempt-009 namespace absences, unlaunched ' +
        'attempt-010 namespace absences, superseded G13 attempt-011 namespace absences, ' +
        'and fresh G14 attempt-011 namespace absences; not a qualification, scientific, execution, ' +
''',
        "controller diagnostic observation scope",
    )

    value = replace_exact(
        value,
        '''        'scoped_inventory_deltas_excluded_at_observation',
        'unscoped_remote_inventory_deltas_excluded'
''',
        '''        'scoped_inventory_deltas_excluded_at_observation',
        'superseded_g13_attempt011_absence_digest',
        'superseded_g13_attempt011_absences',
        'superseded_g13_attempt011_absences_only',
        'unlaunched_attempt010_absence_digest',
        'unlaunched_attempt010_absences',
        'unlaunched_attempt010_absences_only',
        'unscoped_remote_inventory_deltas_excluded'
''',
        "controller diagnostic absence keys",
    )
    value = replace_exact(
        value,
        '''        'scoped_inventory_deltas_excluded_at_observation'
''',
        '''        'scoped_inventory_deltas_excluded_at_observation',
        'superseded_g13_attempt011_absences_only',
        'unlaunched_attempt010_absences_only'
''',
        "controller true absence fields",
    )
    value = replace_exact(
        value,
        '''        'prior007_scratch_manifest_sha256'
''',
        '''        'prior007_scratch_manifest_sha256',
        'superseded_g13_attempt011_absence_digest',
        'unlaunched_attempt010_absence_digest'
''',
        "controller digest absence fields",
    )
    value = replace_exact(
        value,
        '''        'prewrite diagnostic failed-attempt009 absence digest'

    $scratchPaths = @(
''',
        '''        'prewrite diagnostic failed-attempt009 absence digest'
    Assert-ExactString $diagnostic['unlaunched_attempt010_absence_digest'] $ExpectedUnlaunched010AbsenceDigest 'prewrite diagnostic unlaunched-attempt010 absence digest'
    Assert-ExactString $diagnostic['superseded_g13_attempt011_absence_digest'] $ExpectedSupersededG13AbsenceDigest 'prewrite diagnostic superseded-G13-attempt011 absence digest'

    $scratchPaths = @(
''',
        "controller exact absence digests",
    )
    value = replace_exact(
        value,
        "Assert-ExactString $bundle['sole_ref_commit'] $ExpectedGovernance 'diagnostic G12 sole ref commit'",
        "Assert-ExactString $bundle['sole_ref_commit'] $ExpectedPriorGovernance 'diagnostic G12 sole ref commit'",
        "controller prior bundle governance",
    )

    absence_map_anchor = '''        attempt011_control = $ExpectedControlPath
        attempt011_evidence = $ExpectedEvidence
'''
    absence_map_prefix = '''        attempt010_control = $ExpectedUnlaunched010Control
        attempt010_evidence = $ExpectedUnlaunched010Evidence
        attempt010_package = $ExpectedUnlaunched010Package
        attempt010_q7 = $ExpectedUnlaunched010Q7
        attempt010_root = $ExpectedUnlaunched010Root
        attempt010_run002_results = $ExpectedUnlaunched010Run002Results
        attempt010_scratch = $ExpectedUnlaunched010Scratch
''' + absence_map_anchor
    value = replace_exact(
        value, absence_map_anchor, absence_map_prefix, "controller Attempt010 absence map"
    )
    value = replace_exact(
        value,
        '''        run002_claim = $ExpectedRun002Claim
    }
''',
        '''        run002_claim = $ExpectedRun002Claim
        superseded_g13_attempt011_control = $ExpectedSupersededG13Control
        superseded_g13_attempt011_evidence = $ExpectedSupersededG13Evidence
        superseded_g13_attempt011_package = $ExpectedSupersededG13Package
        superseded_g13_attempt011_q7 = $ExpectedSupersededG13Q7
        superseded_g13_attempt011_root = $ExpectedSupersededG13Root
        superseded_g13_attempt011_run002_results = $ExpectedSupersededG13Run002Results
        superseded_g13_attempt011_scratch = $ExpectedSupersededG13Scratch
    }
''',
        "controller superseded G13 absence map",
    )

    subset_validation_anchor = '''    $processCensus = $diagnostic['process_census']
'''
    subset_validation = '''    $expectedAttempt010Absences = [ordered]@{
        attempt010_control = $ExpectedUnlaunched010Control
        attempt010_evidence = $ExpectedUnlaunched010Evidence
        attempt010_package = $ExpectedUnlaunched010Package
        attempt010_q7 = $ExpectedUnlaunched010Q7
        attempt010_root = $ExpectedUnlaunched010Root
        attempt010_run002_results = $ExpectedUnlaunched010Run002Results
        attempt010_scratch = $ExpectedUnlaunched010Scratch
    }
    $expectedSupersededG13Absences = [ordered]@{
        superseded_g13_attempt011_control = $ExpectedSupersededG13Control
        superseded_g13_attempt011_evidence = $ExpectedSupersededG13Evidence
        superseded_g13_attempt011_package = $ExpectedSupersededG13Package
        superseded_g13_attempt011_q7 = $ExpectedSupersededG13Q7
        superseded_g13_attempt011_root = $ExpectedSupersededG13Root
        superseded_g13_attempt011_run002_results = $ExpectedSupersededG13Run002Results
        superseded_g13_attempt011_scratch = $ExpectedSupersededG13Scratch
    }
    foreach ($field in @(
        'unlaunched_attempt010_absences',
        'superseded_g13_attempt011_absences'
    )) {
        $expectedMap = if ($field -ceq 'unlaunched_attempt010_absences') {
            $expectedAttempt010Absences
        }
        else {
            $expectedSupersededG13Absences
        }
        [object[]] $observedMap = @($diagnostic[$field])
        if ($observedMap.Length -ne $expectedMap.Count) {
            Stop-Materializer "diagnostic $field cardinality differs"
        }
        [string[]] $mapRoles = @($expectedMap.Keys)
        for ($mapIndex = 0; $mapIndex -lt $observedMap.Length; $mapIndex++) {
            $item = $observedMap[$mapIndex]
            $mapRole = $mapRoles[$mapIndex]
            if ($item -isnot [Collections.IDictionary]) {
                Stop-Materializer "diagnostic $field entry is not an object: $mapRole"
            }
            Assert-ExactKeySet $item @('exists', 'path', 'role', 'symlink') "diagnostic $field.$mapRole"
            Assert-TypedBoolean $item['exists'] $false "diagnostic $field.$mapRole.exists"
            Assert-TypedBoolean $item['symlink'] $false "diagnostic $field.$mapRole.symlink"
            Assert-ExactString $item['role'] $mapRole "diagnostic $field.$mapRole.role"
            Assert-ExactString $item['path'] $expectedMap[$mapRole] "diagnostic $field.$mapRole.path"
        }
    }

''' + subset_validation_anchor
    value = replace_exact(
        value,
        subset_validation_anchor,
        subset_validation,
        "controller independent absence-map validation",
    )
    value = replace_exact(
        value,
        '''        process_census = $processCensus
    }
''',
        '''        process_census = $processCensus
        superseded_g13_attempt011_absence_digest = $diagnostic['superseded_g13_attempt011_absence_digest']
        superseded_g13_attempt011_absences = @($diagnostic['superseded_g13_attempt011_absences'])
        unlaunched_attempt010_absence_digest = $diagnostic['unlaunched_attempt010_absence_digest']
        unlaunched_attempt010_absences = @($diagnostic['unlaunched_attempt010_absences'])
    }
''',
        "controller bounded-state absence custody",
    )

    q7_status_anchor = '''    if ($record['status'] -cne 'compiler-free-run002-preactivation-passed') {
        Stop-Materializer 'retrieved Q7 status differs'
    }
'''
    q7_date_validation = q7_status_anchor + '''    if (
        $record['recorded_date_utc'] -isnot [string] -or
        $record['recorded_date_utc'] -cnotmatch '^2026-09-(?:0[2-4])T(?:[01][0-9]|2[0-3]):[0-5][0-9]:[0-5][0-9]Z$'
    ) {
        Stop-Materializer 'retrieved Q7 recorded UTC differs'
    }
'''
    value = replace_exact(
        value, q7_status_anchor, q7_date_validation, "controller Q7 recorded UTC"
    )
    q7_source_anchor = '''    if ($source['source_repair_commit'] -cne 'aac03152703fc91c3d9af7e5cb2ff291289f10a6') {
        Stop-Materializer 'retrieved Q7 source-repair commit differs'
    }

'''
    q7_environment_validation = q7_source_anchor + '''    $executionEnvironment = $record['execution_environment']
    if ($executionEnvironment -isnot [Collections.IDictionary]) {
        Stop-Materializer 'retrieved Q7 execution environment is not an object'
    }
    Assert-ExactKeySet $executionEnvironment @(
        'compiler_invoked',
        'cs_python_helper',
        'governance_python_launcher',
        'host',
        'host_machine_identity',
        'host_only_python_launcher',
        'hostname',
        'launcher_sha256',
        'physical_wse3_executed',
        'pytest_addopts_unset',
        'pytest_plugin_autoload_disabled',
        'pytest_plugins_unset',
        'pytest_python_launcher',
        'python_optimize_unset',
        'runtime_materialized',
        'sdk_artifact_path',
        'sdk_artifact_sha256',
        'simulator_invoked',
        'timing_observed',
        'wrapper_outer_env_i'
    ) 'Q7 execution environment'
    Assert-ExactString $executionEnvironment['host'] ('ubuntu@' + $ExpectedPublicIpv4) 'Q7 execution host endpoint'
    Assert-ExactString $executionEnvironment['hostname'] $ExpectedRemoteHostname 'Q7 execution hostname'
    if (('ip-' + $ExpectedPrivateIpv4.Replace('.', '-')) -cne $ExpectedRemoteHostname) {
        Stop-Materializer 'Q7 private IPv4 and hostname contract are not concordant'
    }
    foreach ($falseField in @(
        'compiler_invoked',
        'physical_wse3_executed',
        'runtime_materialized',
        'simulator_invoked',
        'timing_observed'
    )) {
        Assert-TypedBoolean $executionEnvironment[$falseField] $false "Q7 execution environment.$falseField"
    }
    foreach ($trueField in @(
        'pytest_addopts_unset',
        'pytest_plugin_autoload_disabled',
        'pytest_plugins_unset',
        'python_optimize_unset'
    )) {
        Assert-TypedBoolean $executionEnvironment[$trueField] $true "Q7 execution environment.$trueField"
    }
    Assert-ExactString $executionEnvironment['sdk_artifact_path'] '/home/ubuntu/software/cerebras/sdk/cs_sdk/sdk-cbcore-2.10.0-sdk-202604101435-4586d3f0d8.sif' 'Q7 SDK path'
    Assert-ExactString $executionEnvironment['sdk_artifact_sha256'] '4700f1f4544e0e30b7751840394c517b18ceaf6f35847790ac0bf46f0bfa6b6a' 'Q7 SDK SHA-256'
    Assert-ExactString $executionEnvironment['governance_python_launcher'] 'run_cs_python -I -B' 'Q7 governance Python launcher'
    Assert-ExactString $executionEnvironment['pytest_python_launcher'] 'run_cs_python -B' 'Q7 pytest Python launcher'
    Assert-ExactString $executionEnvironment['host_only_python_launcher'] 'run_cs_python -B' 'Q7 host-only Python launcher'
    $environmentMachine = $executionEnvironment['host_machine_identity']
    if ($environmentMachine -isnot [Collections.IDictionary]) {
        Stop-Materializer 'Q7 execution host machine identity is not an object'
    }
    Assert-ExactKeySet $environmentMachine @(
        'bytes',
        'container_path_equivalence_assumed',
        'path',
        'regular_non_symlink',
        'sha256',
        'symlink'
    ) 'Q7 execution host machine identity'
    Assert-IntegerValue $environmentMachine['bytes'] $ExpectedRemoteMachineIdBytes $ExpectedRemoteMachineIdBytes 'Q7 host machine-id bytes'
    Assert-ExactString $environmentMachine['path'] '/etc/machine-id' 'Q7 host machine-id path'
    Assert-ExactString $environmentMachine['sha256'] $ExpectedRemoteMachineIdSha256 'Q7 host machine-id SHA-256'
    Assert-TypedBoolean $environmentMachine['regular_non_symlink'] $true 'Q7 host machine-id regular flag'
    Assert-TypedBoolean $environmentMachine['symlink'] $false 'Q7 host machine-id symlink flag'
    Assert-TypedBoolean $environmentMachine['container_path_equivalence_assumed'] $false 'Q7 host machine-id container-equivalence flag'

'''
    value = replace_exact(
        value,
        q7_source_anchor,
        q7_environment_validation,
        "controller Q7 endpoint and machine identity",
    )
    host_evidence_anchor = '''    $hostEvidence = $qualification['host_machine_identity_evidence']
    if (
        $hostEvidence -isnot [Collections.IDictionary] -or
        $hostEvidence['path'] -cne $ExpectedHostEvidencePath
    ) {
        Stop-Materializer 'retrieved Q7 host-machine evidence path differs'
    }
'''
    host_evidence_validation = '''    $hostEvidence = $qualification['host_machine_identity_evidence']
    if ($hostEvidence -isnot [Collections.IDictionary]) {
        Stop-Materializer 'retrieved Q7 host-machine evidence binding is not an object'
    }
    Assert-ExactKeySet $hostEvidence @('bytes', 'host_rehashed', 'path', 'record', 'sha256') 'Q7 host-machine evidence binding'
    Assert-ExactString $hostEvidence['path'] $ExpectedHostEvidencePath 'Q7 host-machine evidence path'
    Assert-TypedBoolean $hostEvidence['host_rehashed'] $true 'Q7 host-machine evidence rehash flag'
    Assert-IntegerValue $hostEvidence['bytes'] 1 1000000 'Q7 host-machine evidence bytes'
    Assert-LowerSha256 $hostEvidence['sha256'] 'Q7 host-machine evidence SHA-256'
    $hostEvidenceRecord = $hostEvidence['record']
    if ($hostEvidenceRecord -isnot [Collections.IDictionary]) {
        Stop-Materializer 'retrieved Q7 host-machine evidence record is not an object'
    }
    Assert-ExactKeySet $hostEvidenceRecord @(
        'authority',
        'claim_boundary',
        'governance_commit',
        'host_machine_identity',
        'observation_scope',
        'observed_date_utc',
        'schema',
        'status',
        'version'
    ) 'Q7 host-machine evidence record'
    Assert-ExactString $hostEvidenceRecord['schema'] 'waferqeq.m4-run002-q4-host-machine-identity-evidence-v1' 'Q7 host-machine evidence schema'
    Assert-IntegerValue $hostEvidenceRecord['version'] 1 1 'Q7 host-machine evidence version'
    Assert-ExactString $hostEvidenceRecord['status'] 'host-machine-identity-authenticated' 'Q7 host-machine evidence status'
    Assert-ExactString $hostEvidenceRecord['governance_commit'] $ExpectedGovernance 'Q7 host-machine evidence governance'
    Assert-ExactString $hostEvidenceRecord['observation_scope'] 'Read-only point-in-time filesystem observation on the authorized host; not a global or future-state proof.' 'Q7 host-machine evidence scope'
    Assert-ExactString $hostEvidenceRecord['claim_boundary'] 'Host-only machine-identity evidence for compiler-free Q4 qualification; the contained /etc/machine-id path is not treated as host-equivalent and no compilation, simulator/runtime, timing, claim, or physical-WSE authority is granted.' 'Q7 host-machine evidence claim boundary'
    if (
        $hostEvidenceRecord['observed_date_utc'] -isnot [string] -or
        $hostEvidenceRecord['observed_date_utc'] -cnotmatch '^2026-09-(?:0[2-4])T(?:[01][0-9]|2[0-3]):[0-5][0-9]:[0-5][0-9]Z$' -or
        [String]::CompareOrdinal(
            [string] $hostEvidenceRecord['observed_date_utc'],
            [string] $record['recorded_date_utc']
        ) -gt 0
    ) {
        Stop-Materializer 'Q7 host-machine evidence chronology differs'
    }
    $evidenceAuthority = $hostEvidenceRecord['authority']
    if ($evidenceAuthority -isnot [Collections.IDictionary]) {
        Stop-Materializer 'Q7 host-machine evidence authority is not an object'
    }
    Assert-ExactKeySet $evidenceAuthority $authorityKeys 'Q7 host-machine evidence authority'
    foreach ($key in $authorityKeys) {
        Assert-TypedBoolean $evidenceAuthority[$key] $false "Q7 host-machine evidence authority.$key"
    }
    $evidenceMachine = $hostEvidenceRecord['host_machine_identity']
    if ($evidenceMachine -isnot [Collections.IDictionary]) {
        Stop-Materializer 'Q7 evidence machine identity is not an object'
    }
    Assert-ExactKeySet $evidenceMachine @(
        'bytes',
        'container_path_equivalence_assumed',
        'path',
        'regular_non_symlink',
        'sha256',
        'symlink'
    ) 'Q7 evidence machine identity'
    Assert-IntegerValue $evidenceMachine['bytes'] $ExpectedRemoteMachineIdBytes $ExpectedRemoteMachineIdBytes 'Q7 evidence machine-id bytes'
    Assert-ExactString $evidenceMachine['path'] '/etc/machine-id' 'Q7 evidence machine-id path'
    Assert-ExactString $evidenceMachine['sha256'] $ExpectedRemoteMachineIdSha256 'Q7 evidence machine-id SHA-256'
    Assert-TypedBoolean $evidenceMachine['regular_non_symlink'] $true 'Q7 evidence machine-id regular flag'
    Assert-TypedBoolean $evidenceMachine['symlink'] $false 'Q7 evidence machine-id symlink flag'
    Assert-TypedBoolean $evidenceMachine['container_path_equivalence_assumed'] $false 'Q7 evidence machine-id container-equivalence flag'
    [byte[]] $hostEvidenceRecordBytes = Get-CanonicalJsonBytes $hostEvidenceRecord $true
    if (
        $hostEvidenceRecordBytes.LongLength -ne $hostEvidence['bytes'] -or
        (Get-Sha256Hex $hostEvidenceRecordBytes) -cne $hostEvidence['sha256']
    ) {
        Stop-Materializer 'Q7 host-machine evidence binding does not match its record bytes'
    }
'''
    value = replace_exact(
        value,
        host_evidence_anchor,
        host_evidence_validation,
        "controller host-machine evidence validation",
    )
    value = replace_exact(
        value,
        '''    if (
        $hostControl -isnot [Collections.IDictionary] -or
        $hostControl['path'] -cne $ExpectedControlPath
    ) {
        Stop-Materializer 'retrieved Q7 contained-home control path differs'
    }
}
''',
        '''    if (
        $hostControl -isnot [Collections.IDictionary] -or
        $hostControl['path'] -cne $ExpectedControlPath
    ) {
        Stop-Materializer 'retrieved Q7 contained-home control path differs'
    }
    return $record
}
''',
        "controller Q7 parsed-record return",
    )
    value = replace_exact(
        value,
        '''    [byte[]] $decoded = $q7Payload.Bytes
    $declaredBytes = $decoded.LongLength
''',
        '''    [byte[]] $decoded = $q7Payload.Bytes
    $q7Record = Assert-Q7Payload $decoded
    $declaredBytes = $decoded.LongLength
''',
        "controller early Q7 validation",
    )
    value = replace_exact(
        value,
        '''        $completionUtc = [datetime]::ParseExact(
            [string] $completionRecord['completed_date_utc'],
            $dateFormat,
            [Globalization.CultureInfo]::InvariantCulture,
            $dateStyles
        )
''',
        '''        $q7Utc = [datetime]::ParseExact(
            [string] $q7Record['recorded_date_utc'],
            $dateFormat,
            [Globalization.CultureInfo]::InvariantCulture,
            $dateStyles
        )
        $completionUtc = [datetime]::ParseExact(
            [string] $completionRecord['completed_date_utc'],
            $dateFormat,
            [Globalization.CultureInfo]::InvariantCulture,
            $dateStyles
        )
''',
        "controller Q7 chronology parse",
    )
    value = replace_exact(
        value,
        '''        $prelaunchUtc -lt $prewriteUtc -or
        $completionUtc -lt $prelaunchUtc -or
        $completionUtc -le $prewriteUtc
''',
        '''        $prelaunchUtc -lt $prewriteUtc -or
        $q7Utc -lt $prelaunchUtc -or
        $completionUtc -lt $q7Utc -or
        $completionUtc -le $prewriteUtc
''',
        "controller Q7 chronology order",
    )
    value = replace_exact(
        value,
        '''    Assert-Q7Payload $decoded
    return ,$decoded
''',
        '''    return ,$decoded
''',
        "controller duplicate Q7 validation removal",
    )

    slow_equality = '''function Assert-ByteArraysEqual {
    param(
        [Parameter(Mandatory = $true)][byte[]] $Expected,
        [Parameter(Mandatory = $true)][byte[]] $Observed,
        [Parameter(Mandatory = $true)][string] $Label
    )
    if ($Expected.LongLength -ne $Observed.LongLength) {
        Stop-Materializer "$Label length differs: expected $($Expected.LongLength), observed $($Observed.LongLength)"
    }
    for ($index = 0L; $index -lt $Expected.LongLength; $index++) {
        if ($Expected[$index] -ne $Observed[$index]) {
            Stop-Materializer "$Label differs at byte offset $index"
        }
    }
}
'''
    fast_equality = '''function Assert-ByteArraysEqual {
    param(
        [Parameter(Mandatory = $true)][byte[]] $Expected,
        [Parameter(Mandatory = $true)][byte[]] $Observed,
        [Parameter(Mandatory = $true)][string] $Label
    )
    if ($Expected.LongLength -ne $Observed.LongLength) {
        Stop-Materializer "$Label length differs: expected $($Expected.LongLength), observed $($Observed.LongLength)"
    }
    if (-not [System.Linq.Enumerable]::SequenceEqual([byte[]]$Expected, [byte[]]$Observed)) {
        Stop-Materializer "$Label byte content differs"
    }
}
'''
    value = replace_exact(
        value,
        slow_equality,
        fast_equality,
        "controller cross-runtime fast byte equality",
    )

    return value


def render_harness(
    template_bytes: int,
    template_sha256: str,
    controller_bytes: int,
    controller_sha256: str,
    materialized_bytes: int,
    materialized_sha256: str,
) -> str:
    assert CORE_PACKAGE_TAR_NAME is not None
    assert CORE_PACKAGE_TAR_BYTES is not None
    assert CORE_PACKAGE_TAR_SHA256 is not None
    payload = r'''#Requires -Version 5.1

[CmdletBinding()]
param()

Set-StrictMode -Version Latest
$ErrorActionPreference = 'Stop'

# Zero-network static/deterministic audit for the frozen G14 Attempt011
# transport.  It never selects Materialize, Audit, or Launch and never starts
# any child process.
$HarnessControllerName = '%CONTROLLER_NAME%'
$HarnessTemplateName = '%TEMPLATE_NAME%'
$HarnessMaterializedName = '%MATERIALIZED_NAME%'
$HarnessPackageName = '%PACKAGE_NAME%'
$HarnessKnownHostsName = 'q7-attempt011-known-hosts-v1'
$HarnessControllerPath = [IO.Path]::GetFullPath((Join-Path $PSScriptRoot $HarnessControllerName))
$HarnessTemplatePath = [IO.Path]::GetFullPath((Join-Path $PSScriptRoot $HarnessTemplateName))
$HarnessMaterializedPath = [IO.Path]::GetFullPath((Join-Path $PSScriptRoot $HarnessMaterializedName))
$HarnessPackagePath = [IO.Path]::GetFullPath((Join-Path $PSScriptRoot $HarnessPackageName))
$HarnessKnownHostsPath = [IO.Path]::GetFullPath((Join-Path $PSScriptRoot $HarnessKnownHostsName))
$HarnessSelfPath = [IO.Path]::GetFullPath($PSCommandPath)
$HarnessUtf8 = New-Object Text.UTF8Encoding($false, $true)

function Stop-TransportHarness {
    param([Parameter(Mandatory = $true)][string] $Message)
    throw "Q7_ATTEMPT011_G14_TRANSPORT_HARNESS_ERROR: $Message"
}

function Get-TransportHarnessSha256 {
    param([Parameter(Mandatory = $true)][byte[]] $Bytes)
    $algorithm = [Security.Cryptography.SHA256]::Create()
    try {
        return ([BitConverter]::ToString($algorithm.ComputeHash($Bytes))).Replace('-', '').ToLowerInvariant()
    }
    finally {
        $algorithm.Dispose()
    }
}

function Read-TransportHarnessFile {
    param(
        [Parameter(Mandatory = $true)][string] $LiteralPath,
        [Parameter(Mandatory = $true)][long] $ExpectedBytes,
        [Parameter(Mandatory = $true)][string] $ExpectedSha256,
        [Parameter(Mandatory = $true)][string] $Label
    )
    if (-not [IO.File]::Exists($LiteralPath)) {
        Stop-TransportHarness "$Label is absent"
    }
    $attributes = [IO.File]::GetAttributes($LiteralPath)
    if (
        ($attributes -band [IO.FileAttributes]::Directory) -ne 0 -or
        ($attributes -band [IO.FileAttributes]::ReparsePoint) -ne 0 -or
        ($attributes -band [IO.FileAttributes]::ReadOnly) -eq 0
    ) {
        Stop-TransportHarness "$Label custody attributes differ"
    }
    [byte[]] $bytes = [IO.File]::ReadAllBytes($LiteralPath)
    if (
        $bytes.LongLength -ne $ExpectedBytes -or
        (Get-TransportHarnessSha256 $bytes) -cne $ExpectedSha256
    ) {
        Stop-TransportHarness "$Label authenticated identity differs"
    }
    return ,$bytes
}

function Assert-TransportHarnessBytesEqual {
    param(
        [Parameter(Mandatory = $true)][byte[]] $Expected,
        [Parameter(Mandatory = $true)][byte[]] $Observed,
        [Parameter(Mandatory = $true)][string] $Label
    )
    if ($Expected.LongLength -ne $Observed.LongLength) {
        Stop-TransportHarness "$Label byte length differs"
    }
    if (-not [System.Linq.Enumerable]::SequenceEqual([byte[]]$Expected, [byte[]]$Observed)) {
        Stop-TransportHarness "$Label byte content differs"
    }
}

function Assert-TransportHarnessCount {
    param(
        [Parameter(Mandatory = $true)][string] $Text,
        [Parameter(Mandatory = $true)][string] $Needle,
        [Parameter(Mandatory = $true)][int] $Expected,
        [Parameter(Mandatory = $true)][string] $Label
    )
    $count = 0
    $offset = 0
    while ($true) {
        $found = $Text.IndexOf($Needle, $offset, [StringComparison]::Ordinal)
        if ($found -lt 0) { break }
        $count++
        $offset = $found + $Needle.Length
    }
    if ($count -ne $Expected) {
        Stop-TransportHarness "$Label cardinality differs: $count/$Expected"
    }
}

[byte[]] $harnessSelfBefore = [IO.File]::ReadAllBytes($HarnessSelfPath)
$harnessSelfShaBefore = Get-TransportHarnessSha256 $harnessSelfBefore
[byte[]] $controllerBytes = Read-TransportHarnessFile $HarnessControllerPath %CONTROLLER_BYTES%L '%CONTROLLER_SHA256%' 'controller'
[byte[]] $templateBytes = Read-TransportHarnessFile $HarnessTemplatePath %TEMPLATE_BYTES%L '%TEMPLATE_SHA256%' 'template'
[byte[]] $materializedBytes = Read-TransportHarnessFile $HarnessMaterializedPath %MATERIALIZED_BYTES%L '%MATERIALIZED_SHA256%' 'materialized driver'
[byte[]] $packageBytes = Read-TransportHarnessFile $HarnessPackagePath %PACKAGE_BYTES%L '%PACKAGE_SHA256%' 'package tar'
[byte[]] $knownHostsBytes = Read-TransportHarnessFile $HarnessKnownHostsPath 94L '1b2480ab098d73b3d8c5729ca57f67d1fdc0c0e91cc16549be97b33661b77df2' 'known-hosts pin'
$expectedKnownHosts = '13.60.31.131 ssh-ed25519 AAAAC3NzaC1lZDI1NTE5AAAAIJ5bcSVyYxaHP6WHqCk8mph+QzwZPh+N1j5HBSYHIzk5' + [string][char] 10
if ($HarnessUtf8.GetString($knownHostsBytes) -cne $expectedKnownHosts) {
    Stop-TransportHarness 'known-hosts bytes are not the exact single-line ED25519 pin'
}

$controllerText = $HarnessUtf8.GetString($controllerBytes)
$templateText = $HarnessUtf8.GetString($templateBytes)
$materializedText = $HarnessUtf8.GetString($materializedBytes)
foreach ($contract in @(
    [PSCustomObject]@{ Text = $controllerText; Label = 'controller' },
    [PSCustomObject]@{ Text = $templateText; Label = 'template' },
    [PSCustomObject]@{ Text = $materializedText; Label = 'materialized driver' }
)) {
    if ($contract.Text.IndexOf([char] 0) -ge 0 -or $contract.Text.Contains("`r") -or -not $contract.Text.EndsWith("`n")) {
        Stop-TransportHarness "$($contract.Label) text framing differs"
    }
}

$tokens = $null
$parseErrors = $null
$controllerAst = [Management.Automation.Language.Parser]::ParseFile(
    $HarnessControllerPath,
    [ref] $tokens,
    [ref] $parseErrors
)
if ($parseErrors.Count -ne 0) {
    Stop-TransportHarness "controller parse failed: $($parseErrors[0])"
}
$harnessTokens = $null
$harnessParseErrors = $null
$harnessAst = [Management.Automation.Language.Parser]::ParseFile(
    $HarnessSelfPath,
    [ref] $harnessTokens,
    [ref] $harnessParseErrors
)
if ($harnessParseErrors.Count -ne 0) {
    Stop-TransportHarness "harness self-parse failed: $($harnessParseErrors[0])"
}
Assert-TransportHarnessCount $controllerText '$process.Start()' 1 'sole Process.Start'
Assert-TransportHarnessCount $controllerText '$process.WaitForExit()' 1 'sole WaitForExit'
Assert-TransportHarnessCount $controllerText '.CopyToAsync(' 2 'raw stream drains'
Assert-TransportHarnessCount $controllerText 'ReadToEndAsync' 0 'decoded stream capture'
Assert-TransportHarnessCount $controllerText '[IO.FileMode]::CreateNew' 2 'no-clobber publications'
Assert-TransportHarnessCount $controllerText "'-o', 'ConnectionAttempts=1'" 1 'one connection attempt'
Assert-TransportHarnessCount $controllerText "'-o', 'ConnectTimeout=15'" 1 'bounded connect timeout'
Assert-TransportHarnessCount $controllerText "'-o', 'HostKeyAlias=13.60.31.131'" 1 'pinned host-key alias'
Assert-TransportHarnessCount $controllerText "'ubuntu@13.60.31.131'" 1 'frozen public endpoint'
Assert-TransportHarnessCount $controllerText 'Assert-LocalLaunchUtc ([DateTime]::UtcNow)' 1 'local UTC gate call'
Assert-TransportHarnessCount $controllerText 'Invoke-SingleSsh $expectedMaterializedBytes' 1 'sole SSH invocation site'
Assert-TransportHarnessCount $controllerText 'SSH_INVOCATIONS=1' 1 'sole SSH result declaration'
Assert-TransportHarnessCount $controllerText '[System.Linq.Enumerable]::SequenceEqual([byte[]]$Expected, [byte[]]$Observed)' 1 'cross-runtime fast byte equality'

$zeroArgumentProcessStartPredicate = {
    param($node)
    $node -is [Management.Automation.Language.InvokeMemberExpressionAst] -and
        $node.Expression.Extent.Text -ceq '$process' -and
        $node.Member.Extent.Text -ceq 'Start' -and
        ($null -eq $node.Arguments -or @($node.Arguments).Count -eq 0)
}
$startAsts = @($controllerAst.FindAll($zeroArgumentProcessStartPredicate, $true))
$invokeFunctions = @(
    $controllerAst.FindAll(
        {
            param($node)
            $node -is [Management.Automation.Language.FunctionDefinitionAst] -and
                $node.Name -ceq 'Invoke-SingleSsh'
        },
        $true
    )
)
if (
    $startAsts.Count -ne 1 -or
    $startAsts[0].Extent.Text -cne '$process.Start()' -or
    $invokeFunctions.Count -ne 1 -or
    $startAsts[0].Extent.StartOffset -lt $invokeFunctions[0].Extent.StartOffset -or
    $startAsts[0].Extent.EndOffset -gt $invokeFunctions[0].Extent.EndOffset
) {
    Stop-TransportHarness 'controller AST does not confine exactly one zero-argument Process.Start to Invoke-SingleSsh'
}
$zeroStartTokens = $null
$zeroStartErrors = $null
$zeroStartVectorAst = [Management.Automation.Language.Parser]::ParseInput(
    '$process.Start()',
    [ref] $zeroStartTokens,
    [ref] $zeroStartErrors
)
$oneStartTokens = $null
$oneStartErrors = $null
$oneStartVectorAst = [Management.Automation.Language.Parser]::ParseInput(
    '$process.Start($true)',
    [ref] $oneStartTokens,
    [ref] $oneStartErrors
)
$zeroStartVectorMatches = @(
    $zeroStartVectorAst.FindAll($zeroArgumentProcessStartPredicate, $true)
)
$oneStartVectorMatches = @(
    $oneStartVectorAst.FindAll($zeroArgumentProcessStartPredicate, $true)
)
if (
    $zeroStartErrors.Count -ne 0 -or
    $oneStartErrors.Count -ne 0 -or
    $zeroStartVectorMatches.Count -ne 1 -or
    $zeroStartVectorMatches[0].Extent.Text -cne '$process.Start()' -or
    $oneStartVectorMatches.Count -ne 0
) {
    Stop-TransportHarness 'cross-runtime zero-argument Process.Start AST predicate vectors differ'
}
$invokeCommandAsts = @(
    $controllerAst.FindAll(
        {
            param($node)
            $node -is [Management.Automation.Language.CommandAst] -and
                $node.GetCommandName() -ceq 'Invoke-SingleSsh'
        },
        $true
    )
)
if ($invokeCommandAsts.Count -ne 1) {
    Stop-TransportHarness 'controller AST Invoke-SingleSsh call cardinality differs from one'
}

$equalityFunctions = @(
    $controllerAst.FindAll(
        {
            param($node)
            $node -is [Management.Automation.Language.FunctionDefinitionAst] -and
                $node.Name -ceq 'Assert-ByteArraysEqual'
        },
        $true
    )
)
$sequenceEqualAsts = @(
    $controllerAst.FindAll(
        {
            param($node)
            $node -is [Management.Automation.Language.InvokeMemberExpressionAst] -and
                $node.Static -and
                $node.Expression.Extent.Text -ceq '[System.Linq.Enumerable]' -and
                $node.Member.Extent.Text -ceq 'SequenceEqual' -and
                @($node.Arguments).Count -eq 2 -and
                $node.Arguments[0].Extent.Text -ceq '[byte[]]$Expected' -and
                $node.Arguments[1].Extent.Text -ceq '[byte[]]$Observed'
        },
        $true
    )
)
if (
    $equalityFunctions.Count -ne 1 -or
    $sequenceEqualAsts.Count -ne 1 -or
    $sequenceEqualAsts[0].Extent.StartOffset -lt $equalityFunctions[0].Extent.StartOffset -or
    $sequenceEqualAsts[0].Extent.EndOffset -gt $equalityFunctions[0].Extent.EndOffset
) {
    Stop-TransportHarness 'controller AST does not confine one exact Enumerable.SequenceEqual call to Assert-ByteArraysEqual'
}
$equalityLoops = @(
    $equalityFunctions[0].FindAll(
        { param($node) $node -is [Management.Automation.Language.ForStatementAst] },
        $true
    )
)
if ($equalityLoops.Count -ne 0) {
    Stop-TransportHarness 'controller byte equality retains a PowerShell per-byte for loop'
}
$harnessEqualityFunctions = @(
    $harnessAst.FindAll(
        {
            param($node)
            $node -is [Management.Automation.Language.FunctionDefinitionAst] -and
                $node.Name -ceq 'Assert-TransportHarnessBytesEqual'
        },
        $true
    )
)
$harnessSequenceEqualAsts = @(
    $harnessAst.FindAll(
        {
            param($node)
            $node -is [Management.Automation.Language.InvokeMemberExpressionAst] -and
                $node.Static -and
                $node.Expression.Extent.Text -ceq '[System.Linq.Enumerable]' -and
                $node.Member.Extent.Text -ceq 'SequenceEqual' -and
                @($node.Arguments).Count -eq 2 -and
                $node.Arguments[0].Extent.Text -ceq '[byte[]]$Expected' -and
                $node.Arguments[1].Extent.Text -ceq '[byte[]]$Observed'
        },
        $true
    )
)
if (
    $harnessEqualityFunctions.Count -ne 1 -or
    $harnessSequenceEqualAsts.Count -ne 1 -or
    $harnessSequenceEqualAsts[0].Extent.StartOffset -lt $harnessEqualityFunctions[0].Extent.StartOffset -or
    $harnessSequenceEqualAsts[0].Extent.EndOffset -gt $harnessEqualityFunctions[0].Extent.EndOffset
) {
    Stop-TransportHarness 'harness AST does not confine one exact Enumerable.SequenceEqual call to its byte-equality function'
}
$harnessEqualityLoops = @(
    $harnessEqualityFunctions[0].FindAll(
        { param($node) $node -is [Management.Automation.Language.ForStatementAst] },
        $true
    )
)
if ($harnessEqualityLoops.Count -ne 0) {
    Stop-TransportHarness 'harness byte equality retains a PowerShell per-byte for loop'
}

$utcOffset = $controllerText.IndexOf('Assert-LocalLaunchUtc ([DateTime]::UtcNow)', [StringComparison]::Ordinal)
$startOffset = $controllerText.IndexOf('$process.Start()', [StringComparison]::Ordinal)
if ($utcOffset -lt 0 -or $startOffset -le $utcOffset) {
    Stop-TransportHarness 'local UTC gate does not precede Process.Start'
}
$betweenUtcAndStart = $controllerText.Substring(
    $utcOffset + 'Assert-LocalLaunchUtc ([DateTime]::UtcNow)'.Length,
    $startOffset - ($utcOffset + 'Assert-LocalLaunchUtc ([DateTime]::UtcNow)'.Length)
)
if ($betweenUtcAndStart.Trim() -cne 'if (-not') {
    Stop-TransportHarness 'local UTC gate is not immediately before the sole Process.Start'
}

foreach ($requiredOption in @(
    "'-F', 'NUL'",
    "'IdentitiesOnly=yes'",
    "'IdentityAgent=none'",
    "'BatchMode=yes'",
    "'PasswordAuthentication=no'",
    "'KbdInteractiveAuthentication=no'",
    "'PreferredAuthentications=publickey'",
    "'NumberOfPasswordPrompts=0'",
    "'GlobalKnownHostsFile=NUL'",
    "'StrictHostKeyChecking=yes'",
    "'HostKeyAlgorithms=ssh-ed25519'",
    "'CheckHostIP=yes'",
    "'CanonicalizeHostname=no'",
    "'UpdateHostKeys=no'",
    "'VerifyHostKeyDNS=no'",
    "'ProxyCommand=none'",
    "'ProxyJump=none'",
    "'ProxyUseFdpass=no'",
    "'ControlMaster=no'",
    "'ControlPath=none'",
    "'ControlPersist=no'",
    "'ClearAllForwardings=yes'",
    "'ExitOnForwardFailure=yes'",
    "'ForwardAgent=no'",
    "'ForwardX11=no'",
    "'ForwardX11Trusted=no'",
    "'Tunnel=no'",
    "'PermitLocalCommand=no'",
    "'KnownHostsCommand=none'",
    "'RequestTTY=no'"
)) {
    Assert-TransportHarnessCount $controllerText $requiredOption 1 "SSH option $requiredOption"
}
foreach ($forbidden in @(
    'Start-Process',
    'Invoke-WebRequest',
    'Invoke-RestMethod',
    'Test-NetConnection',
    'ssh-keyscan',
    'scp.exe',
    'sftp.exe',
    'curl.exe',
    'wget.exe',
    '.Kill(',
    'Start-Sleep',
    'Remove-Item',
    '[IO.File]::Delete'
)) {
    Assert-TransportHarnessCount $controllerText $forbidden 0 "forbidden controller surface $forbidden"
}

$launchStart = $controllerText.IndexOf("    'Launch' {", [StringComparison]::Ordinal)
$launchEnd = $controllerText.IndexOf("`n    }`n}", $launchStart, [StringComparison]::Ordinal)
$materializeStart = $controllerText.IndexOf("    'Materialize' {", [StringComparison]::Ordinal)
$auditStart = $controllerText.IndexOf("    'Audit' {", [StringComparison]::Ordinal)
if ($launchStart -lt 0 -or $launchEnd -le $launchStart -or $materializeStart -lt 0 -or $auditStart -lt 0) {
    Stop-TransportHarness 'controller mode switch boundaries differ'
}
$launchText = $controllerText.Substring($launchStart, $launchEnd - $launchStart)
Assert-TransportHarnessCount $launchText 'Invoke-SingleSsh $expectedMaterializedBytes' 1 'Launch-only SSH call'
$preLaunchModes = $controllerText.Substring($materializeStart, $launchStart - $materializeStart)
Assert-TransportHarnessCount $preLaunchModes 'Invoke-SingleSsh' 0 'Materialize/Audit SSH calls'
if (
    $invokeCommandAsts[0].Extent.StartOffset -lt $launchStart -or
    $invokeCommandAsts[0].Extent.EndOffset -gt $launchEnd
) {
    Stop-TransportHarness 'controller AST does not confine the sole Invoke-SingleSsh call to Launch'
}

$marker = '__Q7_G14_ATTEMPT011_PACKAGE_TAR_PAYLOAD__'
$delimiter = '__Q7_G14_ATTEMPT011_PACKAGE_TAR_BASE64__'
Assert-TransportHarnessCount $templateText $marker 1 'template package marker'
Assert-TransportHarnessCount $materializedText $marker 0 'materialized package marker'
$flat = [Convert]::ToBase64String($packageBytes)
$builder = New-Object Text.StringBuilder
for ($offset = 0; $offset -lt $flat.Length; $offset += 76) {
    if ($offset -gt 0) { [void] $builder.Append("`n") }
    [void] $builder.Append($flat, $offset, [Math]::Min(76, $flat.Length - $offset))
}
$expectedMaterializedText = $templateText.Replace($marker, $builder.ToString())
if ($expectedMaterializedText -cne $materializedText) {
    Stop-TransportHarness 'materialized driver is not the exact template/package composition'
}
$opening = "<<'$delimiter'"
$anchor = "--keep-old-files --no-same-owner`n"
$openingOffset = $materializedText.IndexOf($opening, [StringComparison]::Ordinal)
$payloadOffset = $materializedText.IndexOf($anchor, [StringComparison]::Ordinal) + $anchor.Length
$closingOffset = $materializedText.IndexOf("`n$delimiter`n", $payloadOffset, [StringComparison]::Ordinal)
if ($openingOffset -lt 0 -or $payloadOffset -lt $anchor.Length -or $closingOffset -le $payloadOffset) {
    Stop-TransportHarness 'materialized heredoc boundaries differ'
}
$embeddedBase64 = $materializedText.Substring($payloadOffset, $closingOffset - $payloadOffset).Replace("`n", '')
try {
    [byte[]] $reverseDecoded = [Convert]::FromBase64String($embeddedBase64)
}
catch {
    Stop-TransportHarness "embedded package base64 is invalid: $($_.Exception.Message)"
}
Assert-TransportHarnessBytesEqual $packageBytes $reverseDecoded 'reverse-decoded package tar'

foreach ($requiredTemplateSurface in @(
    "readonly EXPECTED_PUBLIC_IPV4='13.60.31.131'",
    "readonly EXPECTED_PRIVATE_IPV4='172.31.47.234'",
    "readonly EXPECTED_HOST='ip-172-31-47-234'",
    "readonly EXPECTED_ATTEMPT010_ABSENCE_SHA256='efc0231a7a22558db677da41d72136c6bf46c9859547925ac2e63f92c984d3a4'",
    "readonly EXPECTED_SUPERSEDED_G13_ATTEMPT011_ABSENCE_SHA256='47398bfa9bc8bb86499afc78a199a99f9ff385575d81f82bf68986283db9a5c5'",
    "readonly G14='dcddfd803a2a4a79b2e5f34eba4057dc243fb36f'",
    "readonly G13='63b7b66052e047fbe867e852560dc030b9d99f19'",
    "readonly ROOT='/home/ubuntu/wafer-qeq-m4-g14-dcddfd803a2a-q7-attempt-011'",
    'verify_remote_host_identity() {',
    'verify_unlaunched_attempt010_absences() {',
    'verify_superseded_g13_attempt011_absences() {',
    'unlaunched_attempt010_absence_digest() {',
    'superseded_g13_attempt011_absence_digest() {',
    'unlaunched_attempt010_absences_only',
    'superseded_g13_attempt011_absences_only',
    'verify_g14_bundle',
    'verify_prior_g12_bundle',
    'ATTEMPT011_PREFLIGHT_OK',
    'ATTEMPT011_PRELAUNCH_OK',
    'ATTEMPT011_QUALIFICATION_COMPLETE'
)) {
    if (-not $templateText.Contains($requiredTemplateSurface)) {
        Stop-TransportHarness "template lacks required surface: $requiredTemplateSurface"
    }
}
$absenceDigestContracts = @(
    [PSCustomObject]@{
        Label = 'Attempt010'
        Expected = 'efc0231a7a22558db677da41d72136c6bf46c9859547925ac2e63f92c984d3a4'
        Paths = [string[]] @(
            '/home/ubuntu/wafer-qeq-m4-q7-package-4082134d8c6b-attempt-010',
            '/home/ubuntu/wafer-qeq-m4-g12-4082134d8c6b-q7-attempt-010',
            '/home/ubuntu/wafer-qeq-m4-g12-4082134d8c6b-q7-attempt-010/results/m4-run002-q7-preactivation-4082134d8c6b-attempt-010',
            '/home/ubuntu/wafer-qeq-m4-g12-4082134d8c6b-q7-attempt-010-scratch',
            '/home/ubuntu/waferqeq-q7-unbound-control-4082134d8c6b-attempt-010.txt',
            '/home/ubuntu/wafer-qeq-m4-g12-4082134d8c6b-q7-attempt-010/provenance/qualifications/m4_sparse_multicast_run002_preactivation_v7.json',
            '/home/ubuntu/wafer-qeq-m4-g12-4082134d8c6b-q7-attempt-010/results/m4-v2-run-002'
        )
    },
    [PSCustomObject]@{
        Label = 'superseded G13 Attempt011'
        Expected = '47398bfa9bc8bb86499afc78a199a99f9ff385575d81f82bf68986283db9a5c5'
        Paths = [string[]] @(
            '/home/ubuntu/wafer-qeq-m4-q7-package-63b7b66052e0-attempt-011',
            '/home/ubuntu/wafer-qeq-m4-g13-63b7b66052e0-q7-attempt-011',
            '/home/ubuntu/wafer-qeq-m4-g13-63b7b66052e0-q7-attempt-011/results/m4-run002-q7-preactivation-63b7b66052e0-attempt-011',
            '/home/ubuntu/wafer-qeq-m4-g13-63b7b66052e0-q7-attempt-011-scratch',
            '/home/ubuntu/waferqeq-q7-unbound-control-63b7b66052e0-attempt-011.txt',
            '/home/ubuntu/wafer-qeq-m4-g13-63b7b66052e0-q7-attempt-011/provenance/qualifications/m4_sparse_multicast_run002_preactivation_v7.json',
            '/home/ubuntu/wafer-qeq-m4-g13-63b7b66052e0-q7-attempt-011/results/m4-v2-run-002'
        )
    }
)
foreach ($contract in $absenceDigestContracts) {
    $digestPayload = New-Object Text.StringBuilder
    foreach ($path in $contract.Paths) {
        [void] $digestPayload.Append("absent|true|$path`n")
    }
    $observedDigest = Get-TransportHarnessSha256 ($HarnessUtf8.GetBytes($digestPayload.ToString()))
    if ($observedDigest -cne $contract.Expected) {
        Stop-TransportHarness "$($contract.Label) exact shell-order absence digest self-test differs"
    }
}
$attempt010DigestRoleNeedle = @'
        [
            "attempt010_package",
            "attempt010_root",
            "attempt010_evidence",
            "attempt010_scratch",
            "attempt010_control",
            "attempt010_q7",
            "attempt010_run002_results",
        ],
'@
$g13DigestRoleNeedle = @'
        [
            "superseded_g13_attempt011_package",
            "superseded_g13_attempt011_root",
            "superseded_g13_attempt011_evidence",
            "superseded_g13_attempt011_scratch",
            "superseded_g13_attempt011_control",
            "superseded_g13_attempt011_q7",
            "superseded_g13_attempt011_run002_results",
        ],
'@
Assert-TransportHarnessCount $templateText $attempt010DigestRoleNeedle 1 'Attempt010 exact shell-order digest roles'
Assert-TransportHarnessCount $templateText $g13DigestRoleNeedle 1 'G13 exact shell-order digest roles'
Assert-TransportHarnessCount $templateText '"attempt011_namespace_write_performed_before_observation": False,' 1 'current Attempt011 namespace-write authority key'
Assert-TransportHarnessCount $templateText '"schema": "waferqeq.m4-run002-q7-attempt011-integrated-readonly-prewrite.v1",' 1 'current Attempt011 prewrite schema'
Assert-TransportHarnessCount $templateText '"schema": "waferqeq.m4-run002-q7-attempt011-integrated-readonly-bracket-completion.v1",' 1 'current Attempt011 completion schema'
Assert-TransportHarnessCount $templateText '"qualification_namespace":{"attempt":11,"series":"q7"}' 1 'current Attempt011 post-success namespace grep'
Assert-TransportHarnessCount $templateText 'namespace.get("attempt") != 11' 1 'current Attempt011 terminal namespace scalar'
Assert-TransportHarnessCount $controllerText '[long] $namespace[''attempt''] -ne 11L' 1 'controller Attempt011 namespace scalar'
Assert-TransportHarnessCount $controllerText "`$namespace['series'] -cne 'q7'" 1 'controller Q7 namespace series'
foreach ($staleCurrentSurface in @(
    '"attempt010_namespace_write_performed_before_observation": False,',
    '"schema": "waferqeq.m4-run002-q7-attempt010-integrated-readonly-prewrite.v1",',
    '"schema": "waferqeq.m4-run002-q7-attempt010-integrated-readonly-bracket-completion.v1",',
    '"qualification_namespace":{"attempt":10,"series":"q7"}',
    'namespace.get("attempt") != 10'
)) {
    Assert-TransportHarnessCount $templateText $staleCurrentSurface 0 "stale current template surface $staleCurrentSurface"
}
Assert-TransportHarnessCount $controllerText '[long] $namespace[''attempt''] -ne 10L' 0 'stale controller namespace scalar'
foreach ($activeTemplateBinding in @(
    "readonly PACKAGE='/home/ubuntu/wafer-qeq-m4-q7-package-dcddfd803a2a-attempt-011'",
    "readonly ROOT='/home/ubuntu/wafer-qeq-m4-g14-dcddfd803a2a-q7-attempt-011'",
    'readonly EVIDENCE="${ROOT}/results/m4-run002-q7-preactivation-dcddfd803a2a-attempt-011"',
    "readonly UNBOUND='/home/ubuntu/waferqeq-q7-unbound-control-dcddfd803a2a-attempt-011.txt'"
)) {
    Assert-TransportHarnessCount $templateText $activeTemplateBinding 1 "active template namespace binding $activeTemplateBinding"
}
foreach ($activeControllerBinding in @(
    "`$RetrievedOutputName = 'm4_sparse_multicast_run002_preactivation_v7.attempt-011.g14-retrieved-v1.json'",
    "`$ExpectedPackagePath = '/home/ubuntu/wafer-qeq-m4-q7-package-dcddfd803a2a-attempt-011'",
    "`$ExpectedRoot = '/home/ubuntu/wafer-qeq-m4-g14-dcddfd803a2a-q7-attempt-011'",
    "`$ExpectedEvidence = `$ExpectedRoot + '/results/m4-run002-q7-preactivation-dcddfd803a2a-attempt-011'",
    "`$ExpectedHostEvidencePath = 'results/m4-run002-q7-preactivation-dcddfd803a2a-attempt-011/records/host-machine-identity.json'",
    "`$ExpectedControlPath = '/home/ubuntu/waferqeq-q7-unbound-control-dcddfd803a2a-attempt-011.txt'"
)) {
    Assert-TransportHarnessCount $controllerText $activeControllerBinding 1 "active controller namespace binding $activeControllerBinding"
}
Assert-TransportHarnessCount $templateText '/usr/bin/bash --noprofile --norc "${QUALIFIER}" "${BUILDER}"' 1 'sole qualifier call'
Assert-TransportHarnessCount $templateText 'verify_remote_host_identity' 5 'identity verifier definition/calls'
Assert-TransportHarnessCount $templateText 'verify_unlaunched_attempt010_absences' 5 'Attempt010 absence verifier definition/calls'
Assert-TransportHarnessCount $templateText 'verify_superseded_g13_attempt011_absences' 5 'G13 absence verifier definition/calls'

$firstWriteOffset = $templateText.IndexOf('/usr/bin/mkdir -m 700 -- "${PACKAGE}"', [StringComparison]::Ordinal)
$firstIdentityOffset = $templateText.IndexOf('[[ "$(/usr/bin/id -un)" == ''ubuntu'' ]]', [StringComparison]::Ordinal)
$firstRemoteIdentityOffset = $templateText.IndexOf("`nverify_remote_host_identity`n", $firstIdentityOffset, [StringComparison]::Ordinal)
$attempt010BeforeOffset = $templateText.IndexOf('UNLAUNCHED_ATTEMPT010_ABSENCE_BEFORE=', [StringComparison]::Ordinal)
$g13BeforeOffset = $templateText.IndexOf('SUPERSEDED_G13_ATTEMPT011_ABSENCE_BEFORE=', [StringComparison]::Ordinal)
if (
    $firstIdentityOffset -lt 0 -or
    $firstRemoteIdentityOffset -le $firstIdentityOffset -or
    $attempt010BeforeOffset -le $firstRemoteIdentityOffset -or
    $g13BeforeOffset -le $attempt010BeforeOffset -or
    $firstWriteOffset -le $g13BeforeOffset
) {
    Stop-TransportHarness 'prewrite identity/absence/first-write chronology differs'
}

$qualifierOffset = $templateText.IndexOf('/usr/bin/bash --noprofile --norc "${QUALIFIER}" "${BUILDER}"', [StringComparison]::Ordinal)
$prelaunchOffset = $templateText.LastIndexOf("/usr/bin/printf 'ATTEMPT011_PRELAUNCH_OK", [StringComparison]::Ordinal)
$secondIdentityOffset = $templateText.LastIndexOf("`nverify_remote_host_identity`n", $qualifierOffset, [StringComparison]::Ordinal)
$secondAttempt010Offset = $templateText.LastIndexOf("`nverify_unlaunched_attempt010_absences`n", $qualifierOffset, [StringComparison]::Ordinal)
$secondG13Offset = $templateText.LastIndexOf("`nverify_superseded_g13_attempt011_absences`n", $qualifierOffset, [StringComparison]::Ordinal)
$secondProcessOffset = $templateText.LastIndexOf("`nverify_no_prohibited_processes`n", $qualifierOffset, [StringComparison]::Ordinal)
$secondUtcOffset = $templateText.LastIndexOf("`nverify_utc_window`n", $qualifierOffset, [StringComparison]::Ordinal)
if (
    $qualifierOffset -lt 0 -or
    $secondIdentityOffset -lt $firstWriteOffset -or
    $secondAttempt010Offset -le $secondIdentityOffset -or
    $secondG13Offset -le $secondAttempt010Offset -or
    $secondProcessOffset -le $secondG13Offset -or
    $secondUtcOffset -le $secondProcessOffset -or
    $prelaunchOffset -le $secondUtcOffset -or
    $qualifierOffset -le $prelaunchOffset
) {
    Stop-TransportHarness 'immediate prequalifier identity/absence/process/time chronology differs'
}
$postAttempt010Offset = $templateText.IndexOf('UNLAUNCHED_ATTEMPT010_ABSENCE_AFTER=', $qualifierOffset, [StringComparison]::Ordinal)
$postG13Offset = $templateText.IndexOf('SUPERSEDED_G13_ATTEMPT011_ABSENCE_AFTER=', $qualifierOffset, [StringComparison]::Ordinal)
if ($postAttempt010Offset -le $qualifierOffset -or $postG13Offset -le $postAttempt010Offset) {
    Stop-TransportHarness 'postqualification historical absence checks differ'
}
foreach ($forbiddenMutation in @(
    '/usr/bin/mkdir -m 700 -- "${SUPERSEDED_G13_ATTEMPT011',
    '/usr/bin/rm ',
    'rm -',
    'scp ',
    'sftp ',
    'ssh '
)) {
    if ($templateText.Contains($forbiddenMutation)) {
        Stop-TransportHarness "template contains forbidden mutation/transport: $forbiddenMutation"
    }
}

# Dot-source definitions only. HarnessDefinitions returns before materialize,
# audit, Launch, file publication, or any Process.Start path.
. $HarnessControllerPath -Mode HarnessDefinitions

[byte[]] $equalityReference = [byte[]] (0..32)
[byte[]] $equalityCopy = $equalityReference.Clone()
Assert-TransportHarnessBytesEqual $equalityReference $equalityCopy 'harness equal-array acceptance'
Assert-ByteArraysEqual $equalityReference $equalityCopy 'controller equal-array acceptance'
$equalityImplementations = @(
    [PSCustomObject]@{
        Name = 'harness'
        Call = { param([byte[]] $Expected, [byte[]] $Observed, [string] $Label) Assert-TransportHarnessBytesEqual $Expected $Observed $Label }
        ContentError = 'byte content differs'
        LengthError = 'byte length differs'
    },
    [PSCustomObject]@{
        Name = 'controller'
        Call = { param([byte[]] $Expected, [byte[]] $Observed, [string] $Label) Assert-ByteArraysEqual $Expected $Observed $Label }
        ContentError = 'byte content differs'
        LengthError = 'length differs'
    }
)
foreach ($implementation in $equalityImplementations) {
    $rejectedContent = 0
    foreach ($target in @(0, 16, 32)) {
        [byte[]] $candidate = $equalityReference.Clone()
        $candidate[$target] = [byte] ($candidate[$target] -bxor 0xff)
        try {
            & $implementation.Call $equalityReference $candidate "$($implementation.Name) adversarial byte $target"
        }
        catch {
            if ($_.Exception.Message.IndexOf($implementation.ContentError, [StringComparison]::Ordinal) -lt 0) {
                Stop-TransportHarness "$($implementation.Name) unexpected content-mismatch failure: $($_.Exception.Message)"
            }
            $rejectedContent++
        }
    }
    if ($rejectedContent -ne 3) {
        Stop-TransportHarness "$($implementation.Name) did not reject first/middle/last byte changes"
    }
    [byte[]] $shortCandidate = $equalityReference[0..31]
    $rejectedLength = $false
    try {
        & $implementation.Call $equalityReference $shortCandidate "$($implementation.Name) adversarial length"
    }
    catch {
        if ($_.Exception.Message.IndexOf($implementation.LengthError, [StringComparison]::Ordinal) -lt 0) {
            Stop-TransportHarness "$($implementation.Name) unexpected length-mismatch failure: $($_.Exception.Message)"
        }
        $rejectedLength = $true
    }
    if (-not $rejectedLength) {
        Stop-TransportHarness "$($implementation.Name) did not reject a length mismatch"
    }
}
foreach ($accepted in @(
    [DateTime]::new(2026, 9, 2, 0, 0, 0, [DateTimeKind]::Utc),
    [DateTime]::new(2026, 9, 4, 23, 59, 59, [DateTimeKind]::Utc)
)) {
    Assert-LocalLaunchUtc $accepted
}
$rejected = 0
foreach ($rejectedValue in @(
    [DateTime]::new(2026, 9, 1, 23, 59, 59, [DateTimeKind]::Utc),
    [DateTime]::new(2026, 9, 5, 0, 0, 0, [DateTimeKind]::Utc),
    [DateTime]::new(2026, 9, 3, 12, 0, 0, [DateTimeKind]::Local),
    [DateTime]::new(2026, 9, 3, 12, 0, 0, [DateTimeKind]::Unspecified)
)) {
    try {
        Assert-LocalLaunchUtc $rejectedValue
    }
    catch {
        $rejected++
    }
}
if ($rejected -ne 4) {
    Stop-TransportHarness 'local UTC rejection matrix differs'
}

Assert-TransportHarnessBytesEqual $harnessSelfBefore ([IO.File]::ReadAllBytes($HarnessSelfPath)) 'harness self-custody'
if ((Get-TransportHarnessSha256 ([IO.File]::ReadAllBytes($HarnessSelfPath))) -cne $harnessSelfShaBefore) {
    Stop-TransportHarness 'harness self hash changed'
}
Assert-TransportHarnessBytesEqual $controllerBytes ([IO.File]::ReadAllBytes($HarnessControllerPath)) 'controller post-audit custody'
Assert-TransportHarnessBytesEqual $templateBytes ([IO.File]::ReadAllBytes($HarnessTemplatePath)) 'template post-audit custody'
Assert-TransportHarnessBytesEqual $materializedBytes ([IO.File]::ReadAllBytes($HarnessMaterializedPath)) 'materialized post-audit custody'
Assert-TransportHarnessBytesEqual $packageBytes ([IO.File]::ReadAllBytes($HarnessPackagePath)) 'package post-audit custody'
Assert-TransportHarnessBytesEqual $knownHostsBytes ([IO.File]::ReadAllBytes($HarnessKnownHostsPath)) 'known-hosts post-audit custody'

Write-Output 'Q7_ATTEMPT011_G14_TRANSPORT_LOCAL_HARNESS_PASS'
Write-Output 'SEQUENCE_EQUAL_BYTE_EQUALITY_ADVERSARIAL_PASS'
Write-Output 'ZERO_ARGUMENT_PROCESS_START_AST_ADVERSARIAL_PASS'
Write-Output 'NETWORK_ACCESSED=false'
Write-Output 'SSH_EXECUTED=false'
Write-Output 'PROCESS_STARTED=false'
'''
    replacements = {
        "%CONTROLLER_NAME%": CONTROLLER.name,
        "%TEMPLATE_NAME%": TEMPLATE.name,
        "%MATERIALIZED_NAME%": MATERIALIZED.name,
        "%PACKAGE_NAME%": CORE_PACKAGE_TAR_NAME,
        "%CONTROLLER_BYTES%": str(controller_bytes),
        "%CONTROLLER_SHA256%": controller_sha256,
        "%TEMPLATE_BYTES%": str(template_bytes),
        "%TEMPLATE_SHA256%": template_sha256,
        "%MATERIALIZED_BYTES%": str(materialized_bytes),
        "%MATERIALIZED_SHA256%": materialized_sha256,
        "%PACKAGE_BYTES%": str(CORE_PACKAGE_TAR_BYTES),
        "%PACKAGE_SHA256%": CORE_PACKAGE_TAR_SHA256,
    }
    for marker, rendered in replacements.items():
        if payload.count(marker) != 1:
            fail(f"harness marker cardinality differs: {marker}")
        payload = payload.replace(marker, rendered)
    return payload


def audit_rendered(
    template: bytes,
    controller: bytes,
    materialized: bytes,
    harness: bytes,
    package_tar: bytes,
    g14_bundle: bytes,
    frozen_slow_template: bytes,
    frozen_slow_controller: bytes,
    frozen_slow_harness: bytes,
) -> None:
    audit_absence_digest_contracts()
    assert CORE_QUALIFIER_NAME is not None
    assert CORE_QUALIFIER_BYTES is not None
    assert CORE_QUALIFIER_SHA256 is not None
    assert CORE_BUILDER_NAME is not None
    assert CORE_BUILDER_BYTES is not None
    assert CORE_BUILDER_SHA256 is not None
    assert CORE_PACKAGE_TAR_NAME is not None
    assert CORE_PACKAGE_TAR_BYTES is not None
    assert CORE_PACKAGE_TAR_SHA256 is not None

    texts: dict[str, str] = {}
    for label, payload in (
        ("template", template),
        ("controller", controller),
        ("materialized", materialized),
        ("harness", harness),
    ):
        texts[label] = strict_text(payload, f"rendered {label}")
        if re.search(r"%[A-Z][A-Z0-9_]+%", texts[label]):
            fail(f"unresolved render placeholder in {label}")

    template_text = texts["template"]
    controller_text = texts["controller"]
    materialized_text = texts["materialized"]
    harness_text = texts["harness"]
    frozen_slow_controller_text = strict_text(
        frozen_slow_controller, "frozen slow controller"
    )
    strict_text(frozen_slow_harness, "frozen slow harness")
    if template != frozen_slow_template:
        fail("fast successor changed the frozen v3 template bytes")
    if (
        len(materialized) != 6_017_227
        or sha256(materialized)
        != "88d715115c014ed339fba8c99f13c5b39f8c1f3c3388566de8428a8364cb2fd4"
    ):
        fail("fast successor changed the frozen v3 materialized payload identity")

    slow_equality = '''function Assert-ByteArraysEqual {
    param(
        [Parameter(Mandatory = $true)][byte[]] $Expected,
        [Parameter(Mandatory = $true)][byte[]] $Observed,
        [Parameter(Mandatory = $true)][string] $Label
    )
    if ($Expected.LongLength -ne $Observed.LongLength) {
        Stop-Materializer "$Label length differs: expected $($Expected.LongLength), observed $($Observed.LongLength)"
    }
    for ($index = 0L; $index -lt $Expected.LongLength; $index++) {
        if ($Expected[$index] -ne $Observed[$index]) {
            Stop-Materializer "$Label differs at byte offset $index"
        }
    }
}
'''
    fast_equality = '''function Assert-ByteArraysEqual {
    param(
        [Parameter(Mandatory = $true)][byte[]] $Expected,
        [Parameter(Mandatory = $true)][byte[]] $Observed,
        [Parameter(Mandatory = $true)][string] $Label
    )
    if ($Expected.LongLength -ne $Observed.LongLength) {
        Stop-Materializer "$Label length differs: expected $($Expected.LongLength), observed $($Observed.LongLength)"
    }
    if (-not [System.Linq.Enumerable]::SequenceEqual([byte[]]$Expected, [byte[]]$Observed)) {
        Stop-Materializer "$Label byte content differs"
    }
}
'''
    expected_fast_controller = frozen_slow_controller_text
    for old, new, count, label in (
        (
            "# Q7 attempt-011 one-connection materializer v3.",
            "# Q7 attempt-011 one-connection materializer v4.",
            1,
            "controller successor version",
        ),
        (
            "q7-attempt011-g14-one-connection-driver-v3.template.sh",
            TEMPLATE.name,
            1,
            "controller successor template name",
        ),
        (
            "q7-attempt011-g14-one-connection-driver-v3.materialized-v3.sh",
            MATERIALIZED.name,
            1,
            "controller successor materialized name",
        ),
        (slow_equality, fast_equality, 1, "controller successor byte equality"),
    ):
        expected_fast_controller = replace_count(
            expected_fast_controller, old, new, count, label
        )
    if controller_text != expected_fast_controller:
        fail("controller successor diff escapes names/version/byte-equality confinement")
    marker = "__Q7_G14_ATTEMPT011_PACKAGE_TAR_PAYLOAD__"
    delimiter = "__Q7_G14_ATTEMPT011_PACKAGE_TAR_BASE64__"
    if template_text.count(marker) != 1 or materialized_text.count(marker) != 0:
        fail("package payload marker materialization contract differs")
    expected_materialized = template_text.replace(marker, gnu_base64(package_tar), 1).encode(
        "utf-8"
    )
    if materialized != expected_materialized:
        fail("materialized bytes are not the exact template/package composition")
    if (
        template_text.count(f"<<'{delimiter}'") != 1
        or template_text.count(f"\n{delimiter}\n") != 1
        or materialized_text.count(f"<<'{delimiter}'") != 1
        or materialized_text.count(f"\n{delimiter}\n") != 1
    ):
        fail("package heredoc delimiter cardinality differs")

    if len(package_tar) != CORE_PACKAGE_TAR_BYTES or sha256(package_tar) != CORE_PACKAGE_TAR_SHA256:
        fail("package tar identity changed during rendered audit")
    expected_members = {name: (size, digest) for name, size, digest, _ in package_members()}
    try:
        with tarfile.open(fileobj=io.BytesIO(package_tar), mode="r:") as archive:
            members = archive.getmembers()
            observed_names = [member.name for member in members]
            if (
                len(members) != 17
                or len(set(observed_names)) != 17
                or set(observed_names) != set(expected_members)
            ):
                fail("package tar exact seventeen-member inventory differs")
            for member in members:
                if (
                    not member.isfile()
                    or member.issym()
                    or member.islnk()
                    or member.name.startswith("/")
                    or ".." in Path(member.name).parts
                    or member.mode != 0o400
                ):
                    fail(f"package tar member type/path/mode differs: {member.name}")
                stream = archive.extractfile(member)
                if stream is None:
                    fail(f"package tar member is unreadable: {member.name}")
                payload = stream.read()
                size, digest = expected_members[member.name]
                if len(payload) != size or sha256(payload) != digest:
                    fail(f"package tar member identity differs: {member.name}")
                if member.name == "wafer-qeq-m4-g14-dcddfd803a2a.bundle":
                    if payload != g14_bundle:
                        fail("packaged G14 bundle differs from authenticated local bundle")
    except (tarfile.TarError, OSError) as exc:
        fail(f"package tar audit failed: {exc}")

    controller_counts = (
        ("$process.Start()", 1, "Process.Start"),
        ("$process.WaitForExit()", 1, "WaitForExit"),
        (".CopyToAsync(", 2, "raw CopyToAsync"),
        ("ReadToEndAsync", 0, "decoded stream read"),
        ("[IO.FileMode]::CreateNew", 2, "CreateNew"),
        ("$captured = Invoke-SingleSsh $expectedMaterializedBytes", 1, "SSH invocation"),
        ("Assert-LocalLaunchUtc ([DateTime]::UtcNow)", 1, "local UTC gate"),
        ("'-o', 'ConnectionAttempts=1'", 1, "ConnectionAttempts"),
        ("'-o', 'ConnectTimeout=15'", 1, "ConnectTimeout"),
        ("'-o', 'HostKeyAlias=13.60.31.131'", 1, "HostKeyAlias"),
        ("$RemoteTarget = 'ubuntu@13.60.31.131'", 1, "remote target"),
        ("SSH_INVOCATIONS=1", 1, "SSH invocation result"),
        (
            "[System.Linq.Enumerable]::SequenceEqual([byte[]]$Expected, [byte[]]$Observed)",
            1,
            "cross-runtime fast byte equality",
        ),
        ("FixedTimeEquals", 0, "unsupported FixedTimeEquals"),
    )
    for needle, expected, label in controller_counts:
        if controller_text.count(needle) != expected:
            fail(f"controller {label} cardinality differs")
    equality_start = controller_text.index("function Assert-ByteArraysEqual {")
    equality_end = controller_text.index(
        "\n}\n\nfunction Get-ReverseDecodedHeredoc", equality_start
    ) + 2
    equality_section = controller_text[equality_start:equality_end]
    if (
        equality_section.count(
            "[System.Linq.Enumerable]::SequenceEqual([byte[]]$Expected, [byte[]]$Observed)"
        )
        != 1
        or "for (" in equality_section
        or "foreach (" in equality_section
        or "FixedTimeEquals" in equality_section
    ):
        fail("controller fast byte-equality implementation differs")
    immediate_start = (
        "Assert-LocalLaunchUtc ([DateTime]::UtcNow)\n"
        "        if (-not $process.Start())"
    )
    if controller_text.count(immediate_start) != 1:
        fail("local UTC gate is not immediately before the sole Process.Start")
    invoke_start = controller_text.index("function Invoke-SingleSsh {")
    invoke_end = controller_text.index(
        "\n}\n\nif ($Mode -ceq 'HarnessDefinitions')", invoke_start
    ) + 2
    invoke_section = controller_text[invoke_start:invoke_end]
    for needle, expected in (
        ("$process.Start()", 1),
        ("$process.WaitForExit()", 1),
        (".CopyToAsync(", 2),
        ("Assert-LocalLaunchUtc ([DateTime]::UtcNow)", 1),
    ):
        if invoke_section.count(needle) != expected:
            fail(f"Invoke-SingleSsh does not contain the exact {needle} contract")
    if controller_text[:invoke_start].count("$process.Start()") or controller_text[invoke_end:].count(
        "$process.Start()"
    ):
        fail("Process.Start occurs outside Invoke-SingleSsh")
    launch_start = controller_text.index("    'Launch' {")
    launch_end = controller_text.index("\n    }\n}", launch_start)
    launch_section = controller_text[launch_start:launch_end]
    if launch_section.count("$captured = Invoke-SingleSsh $expectedMaterializedBytes") != 1:
        fail("sole SSH invocation is not confined to Launch")
    if controller_text[:launch_start].count(
        "$captured = Invoke-SingleSsh $expectedMaterializedBytes"
    ) or controller_text[launch_end:].count(
        "$captured = Invoke-SingleSsh $expectedMaterializedBytes"
    ):
        fail("SSH invocation occurs outside Launch")

    for forbidden in (
        "Start-Process",
        "[Diagnostics.Process]::Start",
        "Process::Start",
        ".Kill(",
        "Remove-Item",
        "[IO.File]::Delete",
        "Invoke-WebRequest",
        "Invoke-RestMethod",
        "Test-NetConnection",
        "ssh-keyscan",
        "scp.exe",
        "sftp.exe",
        "curl.exe",
        "wget.exe",
        "Start-Sleep",
    ):
        if forbidden in controller_text:
            fail(f"controller contains forbidden surface: {forbidden}")
    for required in (
        "$SshPath = 'C:\\Windows\\System32\\OpenSSH\\ssh.exe'",
        "$IdentityPath = 'C:\\Users\\eyupa\\Desktop\\crbrs.pem'",
        f"$IdentityBytesExpected = {PEM_BYTES}L",
        f"$IdentitySha256Expected = '{PEM_SHA256}'",
        f"$KnownHostsBytesExpected = {KNOWN_HOSTS_BYTES}L",
        f"$KnownHostsSha256Expected = '{KNOWN_HOSTS_SHA256}'",
        "known-hosts is not the exact single-line pinned ED25519 key",
        "[byte[]] $knownHostsBytes = Read-AuthenticatedFile",
        "[void] (Read-AuthenticatedFile $IdentityPath",
        "stderr bytes on nominal success path",
        "SSH_STDOUT_BASE64=",
        "SSH_STDERR_BASE64=",
        "$ExpectedPublicIpv4 = '13.60.31.131'",
        "$ExpectedPrivateIpv4 = '172.31.47.234'",
        "$ExpectedRemoteHostname = 'ip-172-31-47-234'",
        f"$ExpectedUnlaunched010AbsenceDigest = '{ATTEMPT010_ABSENCE_SHA256}'",
        f"$ExpectedSupersededG13AbsenceDigest = '{SUPERSEDED_G13_ATTEMPT011_ABSENCE_SHA256}'",
        "unlaunched_attempt010_absences",
        "superseded_g13_attempt011_absences",
        "Q7 host-machine evidence binding does not match its record bytes",
        "retrieved Q7 recorded UTC differs",
        "$q7Utc -lt $prelaunchUtc",
        "$completionUtc -lt $q7Utc",
    ):
        if required not in controller_text:
            fail(f"controller lacks required surface: {required}")
    for option in (
        "'-F', 'NUL'",
        "'IdentitiesOnly=yes'",
        "'IdentityAgent=none'",
        "'BatchMode=yes'",
        "'PasswordAuthentication=no'",
        "'KbdInteractiveAuthentication=no'",
        "'NumberOfPasswordPrompts=0'",
        "'GlobalKnownHostsFile=NUL'",
        "'StrictHostKeyChecking=yes'",
        "'HostKeyAlgorithms=ssh-ed25519'",
        "'CheckHostIP=yes'",
        "'CanonicalizeHostname=no'",
        "'UpdateHostKeys=no'",
        "'VerifyHostKeyDNS=no'",
        "'ProxyCommand=none'",
        "'ProxyJump=none'",
        "'ProxyUseFdpass=no'",
        "'ControlMaster=no'",
        "'ControlPath=none'",
        "'ControlPersist=no'",
        "'ClearAllForwardings=yes'",
        "'ForwardAgent=no'",
        "'ForwardX11=no'",
        "'ForwardX11Trusted=no'",
        "'Tunnel=no'",
        "'PermitLocalCommand=no'",
        "'KnownHostsCommand=none'",
        "'RequestTTY=no'",
    ):
        if controller_text.count(option) != 1:
            fail(f"controller SSH option cardinality differs: {option}")

    qualifier_call = '/usr/bin/bash --noprofile --norc "${QUALIFIER}" "${BUILDER}"'
    if template_text.count(qualifier_call) != 1:
        fail("template sole qualifier call cardinality differs")
    for required in (
        f"readonly G14='{G14}'",
        f"readonly G14_TREE='{G14_TREE}'",
        f"readonly G13='{G13}'",
        f"readonly G12='{G12}'",
        f"readonly PACKAGE_TAR_NAME='{CORE_PACKAGE_TAR_NAME}'",
        f"readonly PACKAGE_TAR_BYTES='{CORE_PACKAGE_TAR_BYTES}'",
        f"readonly PACKAGE_TAR_SHA256='{CORE_PACKAGE_TAR_SHA256}'",
        f'readonly QUALIFIER="${{PACKAGE}}/{CORE_QUALIFIER_NAME}"',
        f'readonly BUILDER="${{PACKAGE}}/{CORE_BUILDER_NAME}"',
        CORE_QUALIFIER_SHA256,
        str(CORE_QUALIFIER_BYTES),
        CORE_BUILDER_SHA256,
        str(CORE_BUILDER_BYTES),
        f"readonly EXPECTED_ATTEMPT010_ABSENCE_SHA256='{ATTEMPT010_ABSENCE_SHA256}'",
        f"readonly EXPECTED_SUPERSEDED_G13_ATTEMPT011_ABSENCE_SHA256='{SUPERSEDED_G13_ATTEMPT011_ABSENCE_SHA256}'",
        "readonly EXPECTED_PUBLIC_IPV4='13.60.31.131'",
        "readonly EXPECTED_PRIVATE_IPV4='172.31.47.234'",
        "readonly EXPECTED_HOST='ip-172-31-47-234'",
        "verify_remote_host_identity() {",
        "verify_unlaunched_attempt010_absences() {",
        "verify_superseded_g13_attempt011_absences() {",
        "def exact_absence_subset(prefix, expected_roles, digest_roles):",
        'selected_by_role = {item["role"]: item for item in selected}',
        '"absent|true|{}\\n".format(selected_by_role[role]["path"])',
        'for role in digest_roles',
        "unlaunched_attempt010_absences_only",
        "superseded_g13_attempt011_absences_only",
        '[[ "${heads}" == "${G14} HEAD" ]]',
        "verify_g14_bundle",
        "verify_prior_g12_bundle",
        "ATTEMPT011_PREFLIGHT_OK",
        "ATTEMPT011_PRELAUNCH_OK",
        "ATTEMPT011_QUALIFICATION_COMPLETE",
    ):
        if required not in template_text:
            fail(f"template lacks required surface: {required}")
    for role_order in (
        (
            '        [\n'
            '            "attempt010_package",\n'
            '            "attempt010_root",\n'
            '            "attempt010_evidence",\n'
            '            "attempt010_scratch",\n'
            '            "attempt010_control",\n'
            '            "attempt010_q7",\n'
            '            "attempt010_run002_results",\n'
            '        ],\n'
        ),
        (
            '        [\n'
            '            "superseded_g13_attempt011_package",\n'
            '            "superseded_g13_attempt011_root",\n'
            '            "superseded_g13_attempt011_evidence",\n'
            '            "superseded_g13_attempt011_scratch",\n'
            '            "superseded_g13_attempt011_control",\n'
            '            "superseded_g13_attempt011_q7",\n'
            '            "superseded_g13_attempt011_run002_results",\n'
            '        ],\n'
        ),
    ):
        if template_text.count(role_order) != 1:
            fail("template exact shell-order absence digest role list differs")
    if 'for item in selected\n    ).encode("ascii")' in template_text:
        fail("template retains role-sorted absence digest computation")
    if "selected_by_role[role]['path']" in template_text:
        fail("template absence digest uses a shell-unsafe single-quoted Python key")
    python_command_open = "\"${HOST_PYTHON}\" -I -B -c '"
    python_command_offsets = [
        match.start()
        for match in re.finditer(re.escape(python_command_open), template_text)
    ]
    if len(python_command_offsets) != 4:
        fail("template embedded Python command cardinality differs")
    embedded_python: list[tuple[str, ast.Module]] = []
    for command_index, command_offset in enumerate(python_command_offsets, start=1):
        payload_start = command_offset + len(python_command_open)
        payload_end = template_text.find("\n'", payload_start)
        if payload_end < 0:
            fail(f"template embedded Python command {command_index} is unterminated")
        python_payload = template_text[payload_start:payload_end]
        if "'" in python_payload:
            fail(
                f"template embedded Python command {command_index} contains a "
                "shell-breaking single quote"
            )
        try:
            python_ast = ast.parse(
                python_payload, f"<rendered-embedded-python-{command_index}>", "exec"
            )
        except SyntaxError as exc:
            fail(f"template embedded Python command {command_index} does not compile: {exc}")
        embedded_python.append((python_payload, python_ast))
    prewrite_python_candidates = [
        (payload, tree)
        for payload, tree in embedded_python
        if "def exact_absence_subset(" in payload
    ]
    if len(prewrite_python_candidates) != 1:
        fail("template prewrite Python payload selection differs")
    _, prewrite_python_ast = prewrite_python_candidates[0]
    rendered_digest_calls = [
        node
        for node in ast.walk(prewrite_python_ast)
        if isinstance(node, ast.Call)
        and isinstance(node.func, ast.Name)
        and node.func.id == "exact_absence_subset"
    ]
    if len(rendered_digest_calls) != 2:
        fail("rendered prewrite absence-digest call cardinality differs")
    rendered_contracts = {
        "attempt010_": (
            ATTEMPT010_ABSENCE_SHELL_ORDER,
            ATTEMPT010_ABSENCE_SHA256,
        ),
        "superseded_g13_attempt011_": (
            SUPERSEDED_G13_ATTEMPT011_ABSENCE_SHELL_ORDER,
            SUPERSEDED_G13_ATTEMPT011_ABSENCE_SHA256,
        ),
    }
    observed_prefixes: set[str] = set()
    for call in rendered_digest_calls:
        if len(call.args) != 3 or call.keywords:
            fail("rendered prewrite absence-digest call shape differs")
        try:
            prefix = ast.literal_eval(call.args[0])
            expected_roles = ast.literal_eval(call.args[1])
            digest_roles = ast.literal_eval(call.args[2])
        except (ValueError, TypeError, SyntaxError) as exc:
            fail(f"rendered prewrite absence-digest constants differ: {exc}")
        if prefix not in rendered_contracts or prefix in observed_prefixes:
            fail("rendered prewrite absence-digest prefix differs")
        observed_prefixes.add(prefix)
        shell_order, expected_digest = rendered_contracts[prefix]
        path_by_role = {role: path for role, path in shell_order}
        if expected_roles != sorted(path_by_role) or digest_roles != list(path_by_role):
            fail(f"rendered {prefix} sorted-ledger/shell-order roles differ")
        rendered_payload = "".join(
            f"absent|true|{path_by_role[role]}\n" for role in digest_roles
        ).encode("ascii")
        if sha256(rendered_payload) != expected_digest:
            fail(f"rendered {prefix} exact shell-order digest differs")
    if observed_prefixes != set(rendered_contracts):
        fail("rendered prewrite absence-digest contract set differs")
    for required, expected, label in (
        (
            '"attempt011_namespace_write_performed_before_observation": False,',
            1,
            "current Attempt011 namespace-write authority key",
        ),
        (
            '"schema": "waferqeq.m4-run002-q7-attempt011-integrated-readonly-prewrite.v1",',
            1,
            "current Attempt011 prewrite schema",
        ),
        (
            '"schema": "waferqeq.m4-run002-q7-attempt011-integrated-readonly-bracket-completion.v1",',
            1,
            "current Attempt011 bracket-completion schema",
        ),
        (
            '"qualification_namespace":{"attempt":11,"series":"q7"}',
            1,
            "current Attempt011 post-success namespace grep",
        ),
        ('namespace.get("attempt") != 11', 1, "current Attempt011 terminal scalar"),
        (
            "readonly PACKAGE='/home/ubuntu/wafer-qeq-m4-q7-package-dcddfd803a2a-attempt-011'",
            1,
            "current package namespace",
        ),
        (
            "readonly ROOT='/home/ubuntu/wafer-qeq-m4-g14-dcddfd803a2a-q7-attempt-011'",
            1,
            "current root namespace",
        ),
        (
            'readonly EVIDENCE="${ROOT}/results/m4-run002-q7-preactivation-dcddfd803a2a-attempt-011"',
            1,
            "current evidence namespace",
        ),
        (
            "readonly UNBOUND='/home/ubuntu/waferqeq-q7-unbound-control-dcddfd803a2a-attempt-011.txt'",
            1,
            "current control namespace",
        ),
    ):
        if template_text.count(required) != expected:
            fail(f"template {label} cardinality differs")
    for stale in (
        '"attempt010_namespace_write_performed_before_observation": False,',
        '"schema": "waferqeq.m4-run002-q7-attempt010-integrated-readonly-prewrite.v1",',
        '"schema": "waferqeq.m4-run002-q7-attempt010-integrated-readonly-bracket-completion.v1",',
        '"qualification_namespace":{"attempt":10,"series":"q7"}',
        'namespace.get("attempt") != 10',
    ):
        if stale in template_text:
            fail(f"template retains stale current Attempt010 surface: {stale}")
    for required in (
        "[long] $namespace['attempt'] -ne 11L",
        "$namespace['series'] -cne 'q7'",
        "$ExpectedPackagePath = '/home/ubuntu/wafer-qeq-m4-q7-package-dcddfd803a2a-attempt-011'",
        "$RetrievedOutputName = 'm4_sparse_multicast_run002_preactivation_v7.attempt-011.g14-retrieved-v1.json'",
        "$ExpectedRoot = '/home/ubuntu/wafer-qeq-m4-g14-dcddfd803a2a-q7-attempt-011'",
        "$ExpectedEvidence = $ExpectedRoot + '/results/m4-run002-q7-preactivation-dcddfd803a2a-attempt-011'",
        "$ExpectedHostEvidencePath = 'results/m4-run002-q7-preactivation-dcddfd803a2a-attempt-011/records/host-machine-identity.json'",
        "$ExpectedControlPath = '/home/ubuntu/waferqeq-q7-unbound-control-dcddfd803a2a-attempt-011.txt'",
    ):
        if controller_text.count(required) != 1:
            fail(f"controller current namespace binding cardinality differs: {required}")
    if "[long] $namespace['attempt'] -ne 10L" in controller_text:
        fail("controller retains stale current Attempt010 namespace scalar")
    if template_text.count("verify_remote_host_identity") != 5:
        fail("template remote identity definition/call cardinality differs")
    if template_text.count("verify_unlaunched_attempt010_absences") != 5:
        fail("template Attempt010 absence definition/call cardinality differs")
    if template_text.count("verify_superseded_g13_attempt011_absences") != 5:
        fail("template G13 absence definition/call cardinality differs")
    main_start = template_text.index("# All checks through ATTEMPT011_PREFLIGHT_OK")
    first_write = template_text.index('/usr/bin/mkdir -m 700 -- "${PACKAGE}"', main_start)
    initial_identity = template_text.index("\nverify_remote_host_identity\n", main_start)
    initial_a10 = template_text.index("UNLAUNCHED_ATTEMPT010_ABSENCE_BEFORE=", main_start)
    initial_g13 = template_text.index("SUPERSEDED_G13_ATTEMPT011_ABSENCE_BEFORE=", main_start)
    if not (main_start < initial_identity < initial_a10 < initial_g13 < first_write):
        fail("template prewrite identity/absence chronology differs")
    qualifier_offset = template_text.index(qualifier_call, first_write)
    prequal_identity = template_text.rindex("\nverify_remote_host_identity\n", first_write, qualifier_offset)
    prequal_a10 = template_text.rindex(
        "\nverify_unlaunched_attempt010_absences\n", prequal_identity, qualifier_offset
    )
    prequal_g13 = template_text.rindex(
        "\nverify_superseded_g13_attempt011_absences\n", prequal_a10, qualifier_offset
    )
    prequal_process = template_text.rindex(
        "\nverify_no_prohibited_processes\n", prequal_g13, qualifier_offset
    )
    prequal_utc = template_text.rindex("\nverify_utc_window\n", prequal_process, qualifier_offset)
    prelaunch = template_text.rindex("ATTEMPT011_PRELAUNCH_OK", prequal_utc, qualifier_offset)
    if not (
        first_write
        < prequal_identity
        < prequal_a10
        < prequal_g13
        < prequal_process
        < prequal_utc
        < prelaunch
        < qualifier_offset
    ):
        fail("template immediate prequalifier identity/time/process chronology differs")
    post_a10 = template_text.index("UNLAUNCHED_ATTEMPT010_ABSENCE_AFTER=", qualifier_offset)
    post_g13 = template_text.index(
        "SUPERSEDED_G13_ATTEMPT011_ABSENCE_AFTER=", post_a10
    )
    if not qualifier_offset < post_a10 < post_g13:
        fail("template postqualification absence chronology differs")
    for forbidden in (
        '/usr/bin/mkdir -m 700 -- "${SUPERSEDED_G13_ATTEMPT011',
        "/usr/bin/rm ",
        "rm -",
        "scp ",
        "sftp ",
    ):
        if forbidden in template_text:
            fail(f"template contains forbidden mutation/transport: {forbidden}")

    dynamic_harness_surfaces = (
        f"$HarnessControllerName = '{CONTROLLER.name}'",
        f"$HarnessTemplateName = '{TEMPLATE.name}'",
        f"$HarnessMaterializedName = '{MATERIALIZED.name}'",
        f"$HarnessPackageName = '{CORE_PACKAGE_TAR_NAME}'",
        f"Read-TransportHarnessFile $HarnessControllerPath {len(controller)}L '{sha256(controller)}'",
        f"Read-TransportHarnessFile $HarnessTemplatePath {len(template)}L '{sha256(template)}'",
        f"Read-TransportHarnessFile $HarnessMaterializedPath {len(materialized)}L '{sha256(materialized)}'",
        f"Read-TransportHarnessFile $HarnessPackagePath {len(package_tar)}L '{sha256(package_tar)}'",
        "Q7_ATTEMPT011_G14_TRANSPORT_LOCAL_HARNESS_PASS",
        "SEQUENCE_EQUAL_BYTE_EQUALITY_ADVERSARIAL_PASS",
        "ZERO_ARGUMENT_PROCESS_START_AST_ADVERSARIAL_PASS",
        "NETWORK_ACCESSED=false",
        "SSH_EXECUTED=false",
        "PROCESS_STARTED=false",
    )
    for required in dynamic_harness_surfaces:
        if required not in harness_text:
            fail(f"harness lacks required surface: {required}")
    harness_equality_start = harness_text.index(
        "function Assert-TransportHarnessBytesEqual {"
    )
    harness_equality_end = harness_text.index(
        "\n}\n\nfunction Assert-TransportHarnessCount", harness_equality_start
    ) + 2
    harness_equality_section = harness_text[
        harness_equality_start:harness_equality_end
    ]
    if (
        harness_equality_section.count(
            "[System.Linq.Enumerable]::SequenceEqual([byte[]]$Expected, [byte[]]$Observed)"
        )
        != 1
        or "for (" in harness_equality_section
        or "foreach (" in harness_equality_section
        or "FixedTimeEquals" in harness_equality_section
    ):
        fail("harness fast byte-equality implementation differs")
    for required_vector_surface in (
        "foreach ($target in @(0, 16, 32))",
        "$candidate[$target] = [byte] ($candidate[$target] -bxor 0xff)",
        "[byte[]] $shortCandidate = $equalityReference[0..31]",
        "Assert-TransportHarnessBytesEqual $equalityReference $equalityCopy",
        "Assert-ByteArraysEqual $equalityReference $equalityCopy",
        "$rejectedContent -ne 3",
        "-not $rejectedLength",
        "'$process.Start($true)'",
        "$oneStartVectorMatches.Count -ne 0",
        "cross-runtime zero-argument Process.Start AST predicate vectors differ",
    ):
        if harness_text.count(required_vector_surface) != 1:
            fail(
                "harness byte-equality adversarial vector surface differs: "
                + required_vector_surface
            )
    for unsupported_ps51_surface in (
        ".Contains($implementation.ContentError, [StringComparison]::Ordinal)",
        ".Contains($implementation.LengthError, [StringComparison]::Ordinal)",
        "$node.Arguments.Count",
    ):
        if unsupported_ps51_surface in harness_text:
            fail(
                "harness retains unsupported PowerShell 5.1 two-argument Contains: "
                + unsupported_ps51_surface
            )
    for forbidden in (
        "-Mode Launch",
        "\nStart-Process ",
        "[Diagnostics.Process]::Start(",
        "Process::Start(",
        "& $SshPath",
        "& ssh",
    ):
        if forbidden in harness_text:
            fail(f"harness contains forbidden execution/network surface: {forbidden}")


def publish(path: Path, payload: bytes) -> None:
    flags = os.O_WRONLY | os.O_CREAT | os.O_EXCL
    if hasattr(os, "O_BINARY"):
        flags |= os.O_BINARY
    descriptor = os.open(path, flags, 0o400)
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
        fail(f"published bytes differ: {path.name}")


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--emit", action="store_true")
    args = parser.parse_args()
    qualifier, builder, package_tar = require_core()

    identities = dict(SOURCE_IDENTITIES)
    assert CORE_QUALIFIER_BYTES is not None and CORE_QUALIFIER_SHA256 is not None
    assert CORE_BUILDER_BYTES is not None and CORE_BUILDER_SHA256 is not None
    assert CORE_PACKAGE_TAR_BYTES is not None and CORE_PACKAGE_TAR_SHA256 is not None
    identities[qualifier] = (CORE_QUALIFIER_BYTES, CORE_QUALIFIER_SHA256)
    identities[builder] = (CORE_BUILDER_BYTES, CORE_BUILDER_SHA256)
    identities[package_tar] = (CORE_PACKAGE_TAR_BYTES, CORE_PACKAGE_TAR_SHA256)
    authenticated = {
        path: read_authenticated(path, size, digest)
        for path, (size, digest) in identities.items()
    }
    if authenticated[KNOWN_HOSTS] != KNOWN_HOSTS_LINE.encode("ascii"):
        fail("known-hosts differs from the exact single-line ED25519 pin")

    template_text = transform_template(
        strict_text(authenticated[SOURCE_TEMPLATE], "Attempt010 template")
    )
    template_payload = template_text.encode("utf-8")
    marker = "__Q7_G14_ATTEMPT011_PACKAGE_TAR_PAYLOAD__"
    if template_text.count(marker) != 1:
        fail("G14 package payload marker cardinality differs from one")
    materialized_text = template_text.replace(
        marker, gnu_base64(authenticated[package_tar]), 1
    )
    materialized_payload = materialized_text.encode("utf-8")
    controller_text = transform_controller(
        strict_text(authenticated[SOURCE_CONTROLLER], "Attempt010 controller"),
        len(template_payload),
        sha256(template_payload),
        len(materialized_payload),
        sha256(materialized_payload),
    )
    controller_payload = controller_text.encode("utf-8")
    harness_payload = render_harness(
        len(template_payload),
        sha256(template_payload),
        len(controller_payload),
        sha256(controller_payload),
        len(materialized_payload),
        sha256(materialized_payload),
    ).encode("utf-8")
    audit_rendered(
        template_payload,
        controller_payload,
        materialized_payload,
        harness_payload,
        authenticated[package_tar],
        authenticated[G14_BUNDLE],
        authenticated[FROZEN_SLOW_TEMPLATE],
        authenticated[FROZEN_SLOW_CONTROLLER],
        authenticated[FROZEN_SLOW_HARNESS],
    )

    print(
        "ATTEMPT011_G14_TRANSPORT_DRY_PASS "
        f"template={len(template_payload)}:{sha256(template_payload)} "
        f"controller={len(controller_payload)}:{sha256(controller_payload)} "
        f"materialized={len(materialized_payload)}:{sha256(materialized_payload)} "
        f"harness={len(harness_payload)}:{sha256(harness_payload)}"
    )
    if not args.emit:
        return
    collisions = [path.name for path in OUTPUTS if path.exists() or path.is_symlink()]
    if collisions:
        fail("forward-only output collision: " + ", ".join(collisions))
    for path, payload in (
        (TEMPLATE, template_payload),
        (CONTROLLER, controller_payload),
        (HARNESS, harness_payload),
    ):
        publish(path, payload)
    # The authenticated controller must exercise its exclusive-create
    # Materialize path to publish MATERIALIZED.  Keeping that path absent here
    # makes a real zero-network Materialize run possible without a collision.
    print(
        "ATTEMPT011_G14_TRANSPORT_INPUTS_EMITTED "
        "MATERIALIZED_PENDING=true SSH_EXECUTED=false"
    )


if __name__ == "__main__":
    main()
