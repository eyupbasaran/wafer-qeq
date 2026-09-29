#!/usr/bin/env python3
"""Build the frozen, one-process Attempt 011 SSH transport locally.

This is a forward-only/no-clobber generator.  It authenticates the preserved
Attempt 010 transport and the final Attempt 011 v6/v3 core, renders all new
transport bytes in memory, and only publishes after every static audit passes.
It never opens a network connection and never invokes the controller's Launch
mode.  The existing read-only known-hosts file is consumed, never republished.
"""

from __future__ import annotations

import argparse
import base64
import hashlib
import os
import re
import stat
import subprocess
import sys
import types
from pathlib import Path


ROOT = Path(__file__).resolve().parent

SOURCE_TEMPLATE = ROOT / "q7-attempt010-one-connection-driver-v1.template.sh"
SOURCE_CONTROLLER = ROOT / "q7-attempt010-materialize-launch-v1.ps1"

TEMPLATE = ROOT / "q7-attempt011-one-connection-driver-v1.template.sh"
CONTROLLER = ROOT / "q7-attempt011-materialize-launch-v1.ps1"
MATERIALIZED = ROOT / "q7-attempt011-one-connection-driver-v1.materialized-v1.sh"
HARNESS = ROOT / "q7-attempt011-one-connection-transport-v1.local-harness.ps1"

PACKAGE_TAR = ROOT / "wafer-qeq-m4-q7-package-63b7b66052e0-attempt-011-v3.tar"
KNOWN_HOSTS = ROOT / "q7-attempt011-known-hosts-v1"
BUILDER = ROOT / "m4-run002-q7-build-63b7b66052e0-v6.py"
QUALIFIER = ROOT / "m4-run002-q7-qualify-63b7b66052e0-attempt-011-v6.sh"

OUTPUTS = (TEMPLATE, CONTROLLER, MATERIALIZED, HARNESS)

G13 = "63b7b66052e047fbe867e852560dc030b9d99f19"
G13_TREE = "8812358521583a564222f47cc2614fce0b659ae8"
G12 = "4082134d8c6b6a0137ae0dfb898d2bf026eb7d5e"
G12_TREE = "b5205b43444c042836e550c5dd0378aaaa954ea5"

PACKAGE_TAR_SIZE = 4_321_280
PACKAGE_TAR_SHA = "c839ac137cfde367b9d69ef85ad61a2557b69c50ac1141fda45892ae08f625b7"
BUILDER_SIZE = 115_215
BUILDER_SHA = "63f77bd92f30d04b9af46cfa9a452a2ef910ac16cb37ec45a34cad657206048e"
QUALIFIER_SIZE = 203_703
QUALIFIER_SHA = "3c51da52c64ff65c2af108099b3a8d24817d9d1716fdc2a7c593e101cc445c67"
KNOWN_HOSTS_SIZE = 94
KNOWN_HOSTS_SHA = "1b2480ab098laug"
# Assigned below as adjacent string fragments so an accidental partial edit is
# caught by the authenticated-source audit rather than accepted as a hash.
KNOWN_HOSTS_SHA = (
    "1b2480ab098d73b3d8c5729ca57f67d1"
    "fdc0c0e91cc16549be97b33661b77df2"
)
KNOWN_HOSTS_LINE = (
    "13.60.31.131 ssh-ed25519 "
    "AAAAC3NzaC1lZDI1NTE5AAAAIJ5bcSVyYxaHP6WHqCk8mph+QzwZPh+N1j5HBSYHIzk5\n"
)
PEM_SIZE = 1_674
PEM_SHA = "721239576fc543a7053ac5e227571a7a428ab59011b7658a4e8cec817456b3c3"
ATTEMPT010_ABSENCE_SHA = (
    "efc0231a7a22558db677da41d72136c6"
    "bf46c9859547925ac2e63f92c984d3a4"
)

SOURCE_IDENTITIES = {
    SOURCE_TEMPLATE: (
        150_826,
        "9b088df714d34c4bf9ab6814921af4ad3680514b757c6d162c5324ea0dd6a460",
    ),
    SOURCE_CONTROLLER: (
        82_093,
        "07306b8949b7da376a04c2ef2de00973b29949a4c85c310975c7888896d28242",
    ),
    PACKAGE_TAR: (PACKAGE_TAR_SIZE, PACKAGE_TAR_SHA),
    KNOWN_HOSTS: (KNOWN_HOSTS_SIZE, KNOWN_HOSTS_SHA),
    BUILDER: (BUILDER_SIZE, BUILDER_SHA),
    QUALIFIER: (QUALIFIER_SIZE, QUALIFIER_SHA),
}


def fail(message: str) -> None:
    raise SystemExit(f"ATTEMPT011_TRANSPORT_BUILD_ERROR: {message}")


def sha256(payload: bytes) -> str:
    return hashlib.sha256(payload).hexdigest()


def read_authenticated(path: Path, size: int, digest: str) -> bytes:
    try:
        before = path.lstat()
        payload = path.read_bytes()
        after = path.lstat()
    except OSError as exc:
        fail(f"could not read {path.name}: {exc}")
    key_before = (
        before.st_dev,
        before.st_ino,
        before.st_mode,
        before.st_nlink,
        before.st_size,
        before.st_mtime_ns,
    )
    key_after = (
        after.st_dev,
        after.st_ino,
        after.st_mode,
        after.st_nlink,
        after.st_size,
        after.st_mtime_ns,
    )
    if (
        key_before != key_after
        or stat.S_ISLNK(before.st_mode)
        or not stat.S_ISREG(before.st_mode)
        or before.st_nlink != 1
        or len(payload) != size
        or sha256(payload) != digest
    ):
        fail(f"authenticated identity differs: {path.name}")
    return payload


def text(payload: bytes, label: str) -> str:
    try:
        value = payload.decode("utf-8")
    except UnicodeDecodeError as exc:
        fail(f"{label} is not UTF-8: {exc}")
    if "\x00" in value or "\r" in value or not value.endswith("\n"):
        fail(f"{label} is not NUL-free LF-only text with a final LF")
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
    return "\n".join(flat[offset : offset + 76] for offset in range(0, len(flat), 76))


PACKAGE_MEMBERS = (
    ("m4-run002-q7-build-63b7b66052e0-v6.py", BUILDER_SIZE, BUILDER_SHA),
    (
        "m4-run002-q7-qualify-63b7b66052e0-attempt-011-v6.sh",
        QUALIFIER_SIZE,
        QUALIFIER_SHA,
    ),
    (
        "m4_run002_q4_attempt002_mount_probe_failure_closure_v1.json",
        26_816,
        "133b79012db7a67cc9118337514c05444961d5c63a802bc6c1077d0502e7df48",
    ),
    (
        "m4_run002_q4_attempt003_attempt002_replay_failure_closure_v1.json",
        17_802,
        "68a662e76457df255cc0ebf2f5f761c27dbf304711c2cb37f62a0f09b97384c1",
    ),
    (
        "m4_run002_q4_attempt004_contained_home_mount_failure_closure_v1.json",
        18_933,
        "53f01c0565a31714b21fa8fae3fd415a4940901dd62b46fe85f0e5d7e1e00e6b",
    ),
    (
        "m4_run002_q4_attempt005_run001_replay_failure_closure_v1.json",
        29_339,
        "e3e0e1c3fb46c293423f1dac8377cefa0958c5b1adf49b2e403c69f42126c46a",
    ),
    (
        "m4_run002_q4_attempt006_container_machine_id_failure_closure_v1.json",
        14_582,
        "38c94bed7c5fe08464426f890221ba4a1192f060e5d7e4bc0de64a2515148ea8",
    ),
    (
        "m4_run002_q7_attempt008_prior_attempt007_scratch_inventory_failure_closure_v1.json",
        14_847,
        "0db64175b108c8c59929c58ed08a59424ca5d2e1c97e46ade000d62fc0a578ee",
    ),
    (
        "m4_run002_q7_attempt009_prior_attempt007_post_builder_record_canonicalization_failure_closure_v1.json",
        14_874,
        "2724b03783661267ccf90df556cc88a2457c8fa3cc44df8db968f80996f04975",
    ),
    (
        "verify_m4_run002_q4_attempt002_mount_probe_failure_closure_v2.py",
        6_400,
        "086d88fb328075555ad6a1d5d74eae32b52eac00ab41838e6ec574e4c172862e",
    ),
    (
        "verify_m4_run002_q4_attempt003_attempt002_replay_failure_closure.py",
        16_408,
        "095b3accb0349af21a92e7c1886809eee9ce433cf777656499727e37246c0cc0",
    ),
    (
        "verify_m4_run002_q4_attempt004_contained_home_mount_failure_closure.py",
        21_189,
        "8ebd64521cf12f3a93af8d06e1a691b1ad81453013109d17d83ab01bab0f92c9",
    ),
    (
        "verify_m4_run002_q4_attempt005_run001_replay_failure_closure.py",
        32_906,
        "04fab6f5cc03d04d902def995adaa6d5341b8f3b38e4b6ad049cd9f2f13539b3",
    ),
    (
        "verify_m4_run002_q4_attempt006_container_machine_id_failure_closure.py",
        26_620,
        "416cda26dd181ce772a11269ea6d8a5fee0e083766e6f25875acf9b8bbd9bd10",
    ),
    (
        "verify_m4_run002_q7_attempt008_prior_attempt007_scratch_inventory_failure_closure.py",
        22_464,
        "ffe75fb48237c87a429863a10462dd836c8cf7ae77913401c8134ea1c865ac06",
    ),
    (
        "verify_m4_run002_q7_attempt009_prior_attempt007_post_builder_record_canonicalization_failure_closure.py",
        29_497,
        "6b3e8568bf16e8515248d6dd1e393a8bfe5b440db58bc7e4d4ce334c1272db87",
    ),
    (
        "wafer-qeq-m4-g13-63b7b66052e0.bundle",
        3_689_768,
        "edb36957e599b9b10ddd30ae0c46175f04b9cfc12cb042e59316a967490cd440",
    ),
)


def package_verifier_section() -> str:
    inventory = "\\n".join(sorted(name for name, _, _ in PACKAGE_MEMBERS))
    checks = []
    variable_by_name = {
        "m4-run002-q7-build-63b7b66052e0-v6.py": "${BUILDER}",
        "m4-run002-q7-qualify-63b7b66052e0-attempt-011-v6.sh": "${QUALIFIER}",
        "m4_run002_q4_attempt002_mount_probe_failure_closure_v1.json": "${ATTEMPT002_CLOSURE}",
        "verify_m4_run002_q4_attempt002_mount_probe_failure_closure_v2.py": "${ATTEMPT002_VERIFIER_V2}",
        "m4_run002_q4_attempt003_attempt002_replay_failure_closure_v1.json": "${ATTEMPT003_CLOSURE}",
        "verify_m4_run002_q4_attempt003_attempt002_replay_failure_closure.py": "${ATTEMPT003_VERIFIER}",
        "m4_run002_q4_attempt004_contained_home_mount_failure_closure_v1.json": "${ATTEMPT004_CLOSURE}",
        "verify_m4_run002_q4_attempt004_contained_home_mount_failure_closure.py": "${ATTEMPT004_VERIFIER}",
        "m4_run002_q4_attempt005_run001_replay_failure_closure_v1.json": "${ATTEMPT005_CLOSURE}",
        "verify_m4_run002_q4_attempt005_run001_replay_failure_closure.py": "${ATTEMPT005_VERIFIER}",
        "m4_run002_q4_attempt006_container_machine_id_failure_closure_v1.json": "${ATTEMPT006_CLOSURE}",
        "verify_m4_run002_q4_attempt006_container_machine_id_failure_closure.py": "${ATTEMPT006_VERIFIER}",
        "m4_run002_q7_attempt008_prior_attempt007_scratch_inventory_failure_closure_v1.json": "${ATTEMPT008_CLOSURE}",
        "verify_m4_run002_q7_attempt008_prior_attempt007_scratch_inventory_failure_closure.py": "${ATTEMPT008_VERIFIER}",
        "m4_run002_q7_attempt009_prior_attempt007_post_builder_record_canonicalization_failure_closure_v1.json": "${ATTEMPT009_CLOSURE}",
        "verify_m4_run002_q7_attempt009_prior_attempt007_post_builder_record_canonicalization_failure_closure.py": "${ATTEMPT009_VERIFIER}",
        "wafer-qeq-m4-g13-63b7b66052e0.bundle": "${BUNDLE}",
    }
    for name, size, digest in PACKAGE_MEMBERS:
        checks.append(
            f'  assert_file "{variable_by_name[name]}" 400 {size} \\\n'
            f"    {digest}"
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
{chr(10).join(checks)}
}}

'''


def bundle_verifier_section() -> str:
    return f'''verify_prior_g12_bundle() {{
  local heads verify_output
  assert_file "${{PRIOR_G12_BUNDLE}}" 400 "${{PRIOR_G12_BUNDLE_BYTES}}" "${{PRIOR_G12_BUNDLE_SHA256}}"
  [[ "$(/usr/bin/stat -c '%h' -- "${{PRIOR_G12_BSSAUNDLE}}")" == '1' ]] \\
    || die 'preserved G12 bundle link count differs from one'
  heads="$(git_ro bundle list-heads "${{PRIOR_G12_BUNDLE}}")" \\
    || die 'could not list preserved G12 bundle heads'
  [[ "${{heads}}" == "${{G12}} ${{BRANCH_REF}}" ]] \\
    || die 'preserved G12 bundle does not contain the sole frozen branch head'
  verify_output="$(git_ro -C "${{CANONICAL_ROOT}}" bundle verify "${{PRIOR_G12_BUNDLE}}" 2>&1)" \\
    || die 'preserved G12 bundle verification failed'
  [[ "${{verify_output}}" == *$'The bundle records a complete history.'* \\
      && "${{verify_output}}" == *"${{G12}} ${{BRANCH_REF}}"* \\
      && "${{verify_output}}" != *'prerequisite commit'* ]] \\
    || die 'preserved G12 bundle is not complete and prerequisite-free'
}}

verify_g13_bundle() {{
  local heads verify_output
  assert_file "${{BUNDLE}}" 400 "${{BUNDLE_BYTES}}" "${{BUNDLE_SHA256}}"
  heads="$(git_ro bundle list-heads "${{BUNDLE}}")" \\
    || die 'could not list G13 bundle heads'
  [[ "${{heads}}" == "${{G13}} HEAD" ]] \\
    || die 'G13 bundle does not contain exactly the sole frozen HEAD ref'
  verify_output="$(git_ro -C "${{CANONICAL_ROOT}}" bundle verify "${{BUNDLE}}" 2>&1)" \\
    || die 'G13 bundle verification failed'
  [[ "${{verify_output}}" == *$'The bundle records a complete history.'* \\
      && "${{verify_output}}" == *"${{G13}} HEAD"* \\
      && "${{verify_output}}" != *'prerequisite commit'* ]] \\
    || die 'G13 bundle is not complete and prerequisite-free'
}}

'''


def transform_template(source: str) -> str:
    value = source
    value = replace_count(value, "ATTEMPT010", "ATTEMPT011", 31, "active marker rename")
    value = replace_count(value, "attempt-010", "attempt-011", 41, "active label rename")
    value = replace_count(value, "Q7_G12_ATTEMPT011", "Q7_G13_ATTEMPT011", 2, "payload marker generation")

    for old, new, label in (
        ("ubuntu@16.171.34.189", "ubuntu@13.60.31.131", "public endpoint"),
        (
            "wafer-qeq-m4-q7-package-4082134d8c6b-attempt-011",
            "wafer-qeq-m4-q7-package-63b7b66052e0-attempt-011",
            "active package path",
        ),
        (
            "m4-run002-q7-qualify-4082134d8c6b-attempt-011-v3.sh",
            "m4-run002-q7-qualify-63b7b66052e0-attempt-011-v6.sh",
            "active qualifier",
        ),
        (
            "m4-run002-q7-build-4082134d8c6b-v3.py",
            "m4-run002-q7-build-63b7b66052e0-v6.py",
            "active builder",
        ),
        (
            "wafer-qeq-m4-q7-package-4082134d8c6b-attempt-011.tar",
            "wafer-qeq-m4-q7-package-63b7b66052e0-attempt-011-v3.tar",
            "active tar name",
        ),
        (
            "/home/ubuntu/wafer-qeq-m4-g12-4082134d8c6b-q7-attempt-011",
            "/home/ubuntu/wafer-qeq-m4-g13-63b7b66052e0-q7-attempt-011",
            "active root",
        ),
        (
            "m4-run002-q7-preactivation-4082134d8c6b-attempt-011",
            "m4-run002-q7-preactivation-63b7b66052e0-attempt-011",
            "active evidence",
        ),
        (
            "/home/ubuntu/waferqeq-q7-unbound-control-4082134d8c6b-attempt-011.txt",
            "/home/ubuntu/waferqeq-q7-unbound-control-63b7b66052e0-attempt-011.txt",
            "active control",
        ),
    ):
        if old not in value:
            fail(f"{label}: source token absent")
        value = value.replace(old, new)

    old_top = '''readonly EXPECTED_HOST='ip-172-31-47-234'
readonly EXPECTED_MACHINE_ID_BYTES='33'
readonly EXPECTED_MACHINE_ID_SHA256='b6d0813151d41a470e041e230e23b116bed3b452b88798b0fe7774c8b9acb968'
readonly HOST_PYTHON_LINK='/usr/bin/python3'
'''
    new_top = f'''readonly EXPECTED_PUBLIC_IPV4='13.60.31.131'
readonly EXPECTED_PRIVATE_IPV4='172.31.47.234'
readonly EXPECTED_HOST='ip-172-31-47-234'
readonly EXPECTED_MACHINE_ID_BYTES='33'
readonly EXPECTED_MACHINE_ID_SHA256='b6d0813151d41a470e041e230e23b116bed3b452b88798b0fe7774c8b9acb968'
readonly EXPECTED_ATTEMPT010_ABSENCE_SHA256='{ATTEMPT010_ABSENCE_SHA}'
readonly HOST_PYTHON_LINK='/usr/bin/python3'
'''
    value = replace_exact(value, old_top, new_top, "endpoint identity constants")

    old_artifacts = '''readonly PACKAGE_TAR_BYTES='624640'
readonly PACKAGE_TAR_SHA256='45fcf9611c40269837746d582a25dca54e73c434167599054520e68217a164ff'

readonly BUNDLE='/home/ubuntu/wafer-qeq-m4-g12-4082134d8c6b.bundle'
readonly BUNDLE_BYTES='3704752'
readonly BUNDLE_SHA256='535b9e56d33893730e11bbb86d7fe7ccda7172fe3946fa3ced6350147bbf4c90'

readonly G12='4082134d8c6b6a0137ae0dfb898d2bf026eb7d5e'
readonly G12_TREE='b5205b43444c042836e550c5dd0378aaaa954ea5'
'''
    new_artifacts = f'''readonly PACKAGE_TAR_BYTES='{PACKAGE_TAR_SIZE}'
readonly PACKAGE_TAR_SHA256='{PACKAGE_TAR_SHA}'

readonly BUNDLE="${{PACKAGE}}/wafer-qeq-m4-g13-63b7b66052e0.bundle"
readonly BUNDLE_BYTES='3689768'
readonly BUNDLE_SHA256='edb36957e599b9b10ddd30ae0c46175f04b9cfc12cb042e59316a967490cd440'
readonly PRIOR_G12_BUNDLE='/home/ubuntu/wafer-qeq-m4-g12-4082134d8c6b.bundle'
readonly PRIOR_G12_BUNDLE_BYTES='3704752'
readonly PRIOR_G12_BUNDLE_SHA256='535b9e56d33893730e11bbb86d7fe7ccda7172fe3946fa3ced6350147bbf4c90'

readonly G13='{G13}'
readonly G13_TREE='{G13_TREE}'
readonly G12='{G12}'
readonly G12_TREE='{G12_TREE}'
'''
    value = replace_exact(value, old_artifacts, new_artifacts, "G13 artifacts")

    failed_constants_end = '''readonly FAILED_ATTEMPT009_Q7="${FAILED_ATTEMPT009_ROOT}/${Q4_REL}"
readonly FAILED_ATTEMPT009_RUN002_RESULTS="${FAILED_ATTEMPT009_ROOT}/results/m4-v2-run-002"
'''
    attempt010_constants = failed_constants_end + '''readonly UNLAUNCHED_ATTEMPT010_PACKAGE='/home/ubuntu/wafer-qeq-m4-q7-package-4082134d8c6b-attempt-010'
readonly UNLAUNCHED_ATTEMPT010_ROOT='/home/ubuntu/wafer-qeq-m4-g12-4082134d8c6b-q7-attempt-010'
readonly UNLAUNCHED_ATTEMPT010_EVIDENCE="${UNLAUNCHED_ATTEMPT010_ROOT}/results/m4-run002-q7-preactivation-4082134d8c6b-attempt-010"
readonly UNLAUNCHED_ATTEMPT010_SCRATCH='/home/ubuntu/wafer-qeq-m4-g12-4082134d8c6b-q7-attempt-010-scratch'
readonly UNLAUNCHED_ATTEMPT010_UNBOUND='/home/ubuntu/waferqeq-q7-unbound-control-4082134d8c6b-attempt-010.txt'
readonly UNLAUNCHED_ATTEMPT010_Q7="${UNLAUNCHED_ATTEMPT010_ROOT}/${Q4_REL}"
readonly UNLAUNCHED_ATTEMPT010_RUN002_RESULTS="${UNLAUNCHED_ATTEMPT010_ROOT}/results/m4-v2-run-002"
'''
    value = replace_exact(value, failed_constants_end, attempt010_constants, "Attempt010 absence constants")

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

    # The preserved Attempt 008 state includes the preserved shared G12 bundle,
    # never the fresh G13 bundle nested in the not-yet-created package.
    begin = value.index("attempt008_state_digest() {")
    end = value.index("\nfailed_attempt009_absence_digest() {", begin)
    section = value[begin:end]
    section = replace_count(section, '"${BUNDLE}"', '"${PRIOR_G12_BUNDLE}"', 2, "Attempt008 G12 bundle")
    value = value[:begin] + section + value[end:]

    return value


def transform_controller(
    source: str,
    template_size: int,
    template_sha: str,
    materialized_size: int,
    materialized_sha: str,
) -> str:
    # Filled in by the next forward-only patch before this generator may emit.
    fail("controller transform is not yet complete")


def render_harness(
    template_size: int,
    template_sha: str,
    controller_size: int,
    controller_sha: str,
    materialized_size: int,
    materialized_sha: str,
) -> str:
    fail("harness render is not yet complete")


def audit_rendered(template: bytes, controller: bytes, materialized: bytes, harness: bytes) -> None:
    fail("rendered audit is not yet complete")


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
        fail(f"published bytes differ: {path.name}")


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--emit", action="store_true")
    args = parser.parse_args()

    authenticated = {
        path: read_authenticated(path, size, digest)
        for path, (size, digest) in SOURCE_IDENTITIES.items()
    }
    if authenticated[KNOWN_HOSTS] != KNOWN_HOSTS_LINE.encode("ascii"):
        fail("known-hosts is not the exact pinned single-line ED25519 record")

    source_template = text(authenticated[SOURCE_TEMPLATE], "Attempt010 template")
    source_controller = text(authenticated[SOURCE_CONTROLLER], "Attempt010 controller")
    template_value = transform_template(source_template)
    template_payload = template_value.encode("utf-8")
    marker = "__Q7_G13_ATTEMPT011_PACKAGE_TAR_PAYLOAD__"
    if template_value.count(marker) != 1:
        fail("Attempt011 package marker cardinality differs from one")
    materialized_value = template_value.replace(
        marker, gnu_base64(authenticated[PACKAGE_TAR]), 1
    )
    materialized_payload = materialized_value.encode("utf-8")
    controller_value = transform_controller(
        source_controller,
        len(template_payload),
        sha256(template_payload),
        len(materialized_payload),
        sha256(materialized_payload),
    )
    controller_payload = controller_value.encode("utf-8")
    harness_payload = render_harness(
        len(template_payload),
        sha256(template_payload),
        len(controller_payload),
        sha256(controller_payload),
        len(materialized_payload),
        sha256(materialized_payload),
    ).encode("utf-8")
    audit_rendered(template_payload, controller_payload, materialized_payload, harness_payload)

    print(
        "ATTEMPT011_TRANSPORT_DRY_PASS "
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
        (MATERIALIZED, materialized_payload),
        (HARNESS, harness_payload),
    ):
        publish(path, payload)
    print("ATTEMPT011_TRANSPORT_EMITTED SSH_EXECUTED=false")


if __name__ == "__main__":
    main()
