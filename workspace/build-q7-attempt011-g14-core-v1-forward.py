#!/usr/bin/env python3
"""Forward-only deterministic G14 regeneration of the Attempt011 Q7 core.

This local generator performs no network operation.  It authenticates the frozen
G14 repository and sole-HEAD bundle, transforms the read-only G13 v6 core in
memory, publishes new no-clobber v7/v4 artifacts, and invokes the generated
package builder to create and self-audit the deterministic GNU tar.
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
REPO = ROOT / "wafer-qeq-m4"

G13 = "63b7b66052e047fbe867e852560dc030b9d99f19"
G13_TREE = "8812358521583a564222f47cc2614fce0b659ae8"
G14 = "dcddfd803a2a4a79b2e5f34eba4057dc243fb36f"
G14_TREE = "3880bea4697b3eee88aec33a632a01f5bc4544aa"
P13 = G13[:12]
P14 = G14[:12]

BUNDLE_NAME = f"wafer-qeq-m4-g14-{P14}.bundle"
BUNDLE = ROOT / BUNDLE_NAME
BUNDLE_BYTES = 3_698_059
BUNDLE_SHA256 = "8fdda32a892dfd06c0f888cc1b852b6cd8506949d509f073d31c2623c21aabf3"

SOURCE_BUILDER_NAME = f"m4-run002-q7-build-{P13}-v6.py"
SOURCE_QUALIFIER_NAME = f"m4-run002-q7-qualify-{P13}-attempt-011-v6.sh"
SOURCE_PACKAGE_BUILDER_NAME = "q7-attempt011-build-package-v3.py"
SOURCE_BUILDER = ROOT / SOURCE_BUILDER_NAME
SOURCE_QUALIFIER = ROOT / SOURCE_QUALIFIER_NAME
SOURCE_PACKAGE_BUILDER = ROOT / SOURCE_PACKAGE_BUILDER_NAME

BUILDER_NAME = f"m4-run002-q7-build-{P14}-v7.py"
QUALIFIER_NAME = f"m4-run002-q7-qualify-{P14}-attempt-011-v7.sh"
PACKAGE_BUILDER_NAME = "q7-attempt011-build-package-v4.py"
PACKAGE_TAR_NAME = f"wafer-qeq-m4-q7-package-{P14}-attempt-011-v4.tar"
BUILDER = ROOT / BUILDER_NAME
QUALIFIER = ROOT / QUALIFIER_NAME
PACKAGE_BUILDER = ROOT / PACKAGE_BUILDER_NAME
PACKAGE_TAR = ROOT / PACKAGE_TAR_NAME
TARGETS = (BUILDER, QUALIFIER, PACKAGE_BUILDER, PACKAGE_TAR)

SOURCE_IDENTITIES = {
    SOURCE_BUILDER_NAME: (
        115_215,
        "63f77bd92f30d04b9af46cfa9a452a2ef910ac16cb37ec45a34cad657206048e",
    ),
    SOURCE_QUALIFIER_NAME: (
        203_703,
        "3c51da52c64ff65c2af108099b3a8d24817d9d1716fdc2a7c593e101cc445c67",
    ),
    SOURCE_PACKAGE_BUILDER_NAME: (
        19_611,
        "b8c62d92c17c16388b6CCECA36B90E8ED91AC115868B931A59A0C8A4C504EAF0".lower(),
    ),
}

GATE_RELATIVE = "experiments/006_cho105_sparse_wse/m4_run002_activation_gate.py"
WRAPPER_RELATIVE = (
    "experiments/006_cho105_sparse_wse/commands_m4_sparse_multicast_run002.sh"
)
POST_ACTIVATION_ERRATUM_RELATIVE = (
    "experiments/006_cho105_sparse_wse/"
    "M4_RUN002_POST_ACTIVATION_TEST_FIXTURE_ERRATUM_2026-09-02.md"
)
HISTORICAL_FIXTURE_RELATIVE = (
    "tests/fixtures/"
    "m4_run002_activation_repair_g13_63b7b66052e0_inactive_v1.json"
)
POST_ACTIVATION_TEST_RELATIVE = (
    "tests/test_experiment006_m4_run002_post_activation_focused_suite.py"
)
ACTIVATION_GATE_TEST_RELATIVE = "tests/test_experiment006_m4_run002_activation_gate.py"
ACTIVATION_RECEIPT_TEST_RELATIVE = (
    "tests/test_experiment006_m4_run002_activation_receipt_provenance_erratum.py"
)
WRAPPER_TEST_RELATIVE = "tests/test_experiment006_m4_run002_wrapper.py"

G14_CHANGES = (
    ("A", POST_ACTIVATION_ERRATUM_RELATIVE),
    ("M", WRAPPER_RELATIVE),
    ("M", GATE_RELATIVE),
    ("A", HISTORICAL_FIXTURE_RELATIVE),
    ("M", ACTIVATION_GATE_TEST_RELATIVE),
    ("M", ACTIVATION_RECEIPT_TEST_RELATIVE),
    ("A", POST_ACTIVATION_TEST_RELATIVE),
    ("M", WRAPPER_TEST_RELATIVE),
)

GOVERNANCE_TEST_RELATIVES = (
    "tests/test_experiment006_m4_preregistration_amendment_3.py",
    ACTIVATION_GATE_TEST_RELATIVE,
    "tests/test_experiment006_m4_run002_container_bind_repair_addendum.py",
    "tests/test_experiment006_m4_run002_q4_attempt002_failure_closure.py",
    "tests/test_experiment006_m4_run002_mount_denial_semantics_erratum.py",
    "tests/test_experiment006_m4_run002_q4_attempt003_failure_closure.py",
    "tests/test_experiment006_m4_run002_python_isolation_semantics_erratum.py",
    "tests/test_experiment006_m4_run002_q4_attempt004_failure_closure.py",
    "tests/test_experiment006_m4_run002_home_containment_semantics_erratum.py",
    "tests/test_experiment006_m4_run002_q4_attempt005_failure_closure.py",
    "tests/test_experiment006_m4_run002_run001_replay_isolation_semantics_erratum.py",
    "tests/test_experiment006_m4_run002_q4_attempt006_failure_closure.py",
    "tests/test_experiment006_m4_run002_container_machine_id_semantics_erratum.py",
    ACTIVATION_RECEIPT_TEST_RELATIVE,
    POST_ACTIVATION_TEST_RELATIVE,
    WRAPPER_TEST_RELATIVE,
)


def fail(message: str) -> None:
    raise SystemExit(f"ATTEMPT011_G14_CORE_ERROR: {message}")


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


def replace_span(
    text: str, start_marker: str, end_marker: str, replacement: str, label: str
) -> str:
    if text.count(start_marker) != 1 or text.count(end_marker) != 1:
        fail(f"{label}: span markers are not unique")
    start = text.index(start_marker)
    end = text.index(end_marker, start)
    return text[:start] + replacement + text[end:]


def run(argv: list[str], *, cwd: Path = ROOT) -> subprocess.CompletedProcess[bytes]:
    return subprocess.run(
        argv,
        cwd=cwd,
        check=False,
        stdin=subprocess.DEVNULL,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
    )


def require_git(argv: list[str], expected: bytes, label: str) -> None:
    completed = run(["git", "-C", os.fspath(REPO), *argv])
    if completed.returncode != 0 or completed.stdout != expected:
        fail(
            f"{label}: status={completed.returncode} "
            f"stdout={completed.stdout!r} stderr={completed.stderr!r}"
        )


def authenticated_bytes(path: Path, size: int, sha256: str) -> bytes:
    try:
        before = path.lstat()
        payload = path.read_bytes()
        after = path.lstat()
    except OSError as exc:
        fail(f"could not authenticate {path.name}: {exc}")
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
        or digest(payload) != sha256
    ):
        fail(f"authenticated identity differs: {path.name}")
    return payload


def strict_text(payload: bytes, label: str) -> str:
    if b"\0" in payload or b"\r" in payload or not payload.endswith(b"\n"):
        fail(f"{label} is not canonical LF text")
    try:
        return payload.decode("ascii")
    except UnicodeDecodeError as exc:
        fail(f"{label} is not strict ASCII: {exc}")


def repository_payload(relative: str) -> bytes:
    path = REPO / relative
    try:
        before = path.lstat()
        payload = path.read_bytes()
        after = path.lstat()
    except OSError as exc:
        fail(f"could not read frozen G14 path {relative}: {exc}")
    if (
        stat.S_ISLNK(before.st_mode)
        or not stat.S_ISREG(before.st_mode)
        or before.st_nlink != 1
        or (before.st_dev, before.st_ino, before.st_size, before.st_mtime_ns)
        != (after.st_dev, after.st_ino, after.st_size, after.st_mtime_ns)
    ):
        fail(f"frozen G14 path changed while read: {relative}")
    shown = run(["git", "-C", os.fspath(REPO), "show", f"{G14}:{relative}"])
    if shown.returncode != 0 or shown.stdout != payload:
        fail(f"working-tree payload differs from frozen G14 blob: {relative}")
    return payload


def validate_frozen_inputs() -> dict[str, bytes]:
    require_git(["status", "--porcelain=v1", "--untracked-files=all"], b"", "clean G14")
    require_git(["rev-parse", "HEAD"], f"{G14}\n".encode(), "G14 HEAD")
    require_git(
        ["rev-parse", "HEAD^{tree}"], f"{G14_TREE}\n".encode(), "G14 tree"
    )
    require_git(["rev-parse", "HEAD^"], f"{G13}\n".encode(), "G14 parent")
    require_git(
        ["rev-parse", f"{G13}^{{tree}}"],
        f"{G13_TREE}\n".encode(),
        "G13 tree",
    )
    expected_changes = "".join(
        f"{status}\t{relative}\n" for status, relative in G14_CHANGES
    ).encode()
    require_git(
        [
            "diff-tree",
            "--no-commit-id",
            "--name-status",
            "--no-renames",
            "-r",
            G13,
            G14,
        ],
        expected_changes,
        "exact G14 eight-path ledger",
    )

    authenticated_bytes(BUNDLE, BUNDLE_BYTES, BUNDLE_SHA256)
    attributes = getattr(BUNDLE.stat(), "st_file_attributes", 0)
    if hasattr(stat, "FILE_ATTRIBUTE_READONLY") and not (
        attributes & stat.FILE_ATTRIBUTE_READONLY
    ):
        fail("G14 bundle is not read-only")
    heads = run(["git", "bundle", "list-heads", os.fspath(BUNDLE)])
    if heads.returncode != 0 or heads.stdout != f"{G14} HEAD\n".encode():
        fail("G14 bundle is not the exact sole-HEAD contract")
    verified = run(
        ["git", "-C", os.fspath(REPO), "bundle", "verify", os.fspath(BUNDLE)]
    )
    combined = verified.stdout + verified.stderr
    if (
        verified.returncode != 0
        or f"{G14} HEAD".encode() not in combined
        or b"complete history" not in combined
    ):
        fail("G14 bundle is not verified complete and prerequisite-free")

    payloads: dict[str, bytes] = {}
    for relative in {
        GATE_RELATIVE,
        WRAPPER_RELATIVE,
        POST_ACTIVATION_ERRATUM_RELATIVE,
        HISTORICAL_FIXTURE_RELATIVE,
        *GOVERNANCE_TEST_RELATIVES,
    }:
        payloads[relative] = repository_payload(relative)
    fixture = payloads[HISTORICAL_FIXTURE_RELATIVE]
    if len(fixture) != 9_511 or digest(fixture) != (
        "2c219412acb02d5e8e2bb155e773fd930ae828c6891427f06d4b2ad19f0045ec"
    ):
        fail("historical G13 fixture identity differs")
    return payloads


def transform_builder(source: str, repo_payloads: dict[str, bytes]) -> bytes:
    gate = repo_payloads[GATE_RELATIVE]
    wrapper = repo_payloads[WRAPPER_RELATIVE]
    old_governance = '''GOVERNANCE_COMMIT = "63b7b66052e047fbe867e852560dc030b9d99f19"
GOVERNANCE_TREE = "8812358521583a564222f47cc2614fce0b659ae8"
GOVERNANCE_PARENT_COMMIT = "4082134d8c6b6a0137ae0dfb898d2bf026eb7d5e"
GOVERNANCE_BUNDLE_NAME = "wafer-qeq-m4-g13-63b7b66052e0.bundle"
GOVERNANCE_BUNDLE_BYTES = 3689768
GOVERNANCE_BUNDLE_SHA256 = (
    "edb36957e599b9b10ddd30ae0c46175f04b9cfc12cb042e59316a967490cd440"
)
G12_COMMIT = GOVERNANCE_PARENT_COMMIT
G11_COMMIT = "46a24df40d176eef849b004d0426399073ddb784"
'''
    new_governance = f'''GOVERNANCE_COMMIT = "{G14}"
GOVERNANCE_TREE = "{G14_TREE}"
GOVERNANCE_PARENT_COMMIT = "{G13}"
GOVERNANCE_BUNDLE_NAME = "{BUNDLE_NAME}"
GOVERNANCE_BUNDLE_BYTES = {BUNDLE_BYTES}
GOVERNANCE_BUNDLE_SHA256 = (
    "{BUNDLE_SHA256}"
)
G13_COMMIT = GOVERNANCE_PARENT_COMMIT
G12_COMMIT = "4082134d8c6b6a0137ae0dfb898d2bf026eb7d5e"
G11_COMMIT = "46a24df40d176eef849b004d0426399073ddb784"
'''
    text = replace_exact(source, old_governance, new_governance, "builder governance")
    text = replace_exact(
        text,
        "        GOVERNANCE_COMMIT,\n        G12_COMMIT,",
        "        GOVERNANCE_COMMIT,\n        G13_COMMIT,\n        G12_COMMIT,",
        "builder lineage insertion",
    )
    text = replace_exact(
        text,
        "GOVERNANCE_PARENT_COMMIT != G12_COMMIT",
        "GOVERNANCE_PARENT_COMMIT != G13_COMMIT",
        "builder parent check",
    )
    text = replace_exact(
        text,
        'f"wafer-qeq-m4-g13-{GOVERNANCE_COMMIT[:12]}.bundle"',
        'f"wafer-qeq-m4-g14-{GOVERNANCE_COMMIT[:12]}.bundle"',
        "builder bundle pattern",
    )
    text = replace_exact(
        text,
        "GATE_BYTES = 125151\n"
        'GATE_SHA256 = "52cfa3bdbbb515beb72b1da036b13a5d79dc15087e1215de89a983531d3398a3"\n'
        "WRAPPER_BYTES = 115985\n"
        'WRAPPER_SHA256 = "94d49244383bd337a0b5eb3dc8f1b261691049fe6433e54e93118aa596ca7a03"',
        f"GATE_BYTES = {len(gate)}\n"
        f'GATE_SHA256 = "{digest(gate)}"\n'
        f"WRAPPER_BYTES = {len(wrapper)}\n"
        f'WRAPPER_SHA256 = "{digest(wrapper)}"',
        "builder gate/wrapper identities",
    )
    text = replace_exact(
        text,
        f'BUILDER_NAME = "{SOURCE_BUILDER_NAME}"',
        f'BUILDER_NAME = "{BUILDER_NAME}"',
        "builder name",
    )
    text = replace_exact(
        text,
        f'REPOSITORY_ROOT_PATH = Path("/home/ubuntu/wafer-qeq-m4-g13-{P13}-q7-attempt-011")',
        f'REPOSITORY_ROOT_PATH = Path("/home/ubuntu/wafer-qeq-m4-g14-{P14}-q7-attempt-011")',
        "builder root namespace",
    )
    text = replace_exact(
        text,
        f'EVIDENCE_RELATIVE = Path("results/m4-run002-q7-preactivation-{P13}-attempt-011")',
        f'EVIDENCE_RELATIVE = Path("results/m4-run002-q7-preactivation-{P14}-attempt-011")',
        "builder evidence namespace",
    )
    text = replace_exact(
        text,
        f'    "/home/ubuntu/waferqeq-q7-unbound-control-{P13}-attempt-011.txt"',
        f'    "/home/ubuntu/waferqeq-q7-unbound-control-{P14}-attempt-011.txt"',
        "builder control namespace",
    )
    text = replace_exact(
        text,
        f'b"waferqeq-q7-unbound-control-{P13}\\n"',
        f'b"waferqeq-q7-unbound-control-{P14}\\n"',
        "builder control payload",
    )

    current_labels = (
        ("G13 governance {label} is malformed", "G14 governance {label} is malformed"),
        ("G13 governance lineage is inconsistent", "G14 governance lineage is inconsistent"),
        ("G13 governance bundle name differs", "G14 governance bundle name differs"),
        ("G13 governance bundle identity is malformed", "G14 governance bundle identity is malformed"),
        ("G13 builder name differs", "G14 builder name differs"),
        ("namespace differs from the G13 commit prefix", "namespace differs from the G14 commit prefix"),
        ("G13 activation-gate identity differs", "G14 activation-gate identity differs"),
        ("_waferqeq_frozen_g13_gate", "_waferqeq_frozen_g14_gate"),
        ("cannot load frozen G13 activation gate", "cannot load frozen G14 activation gate"),
        ("G13 focused-test count is not frozen", "G14 focused-test count is not frozen"),
        ("probe governance commit differs from frozen G13", "probe governance commit differs from frozen G14"),
        ("G13 container-bind ledger schema differs", "G14 container-bind ledger schema differs"),
        ("G13 container-bind role is malformed", "G14 container-bind role is malformed"),
        ("packed G13 branch reference differs", "packed G14 branch reference differs"),
        ("repository HEAD is neither detached G13 nor a branch reference", "repository HEAD is neither detached G14 nor a branch reference"),
        ("repository HEAD differs from frozen G13", "repository HEAD differs from frozen G14"),
        ("G13 wrapper identity differs", "G14 wrapper identity differs"),
        ("G13 governance-test identity differs", "G14 governance-test identity differs"),
        ("build governance commit differs from frozen G13", "build governance commit differs from frozen G14"),
    )
    for old, new in current_labels:
        text = replace_exact(text, old, new, f"builder diagnostic {old}")

    text = replace_exact(
        text,
        '        "g13-changes.actual",\n        "g13-changes.expected",',
        '        "g14-changes.actual",\n'
        '        "g14-changes.expected",\n'
        '        "g13-changes.actual",\n'
        '        "g13-changes.expected",',
        "builder G14 tmp inventory",
    )
    g14_entries = '''    g14_entries = (
        ("A", "experiments/006_cho105_sparse_wse/M4_RUN002_POST_ACTIVATION_TEST_FIXTURE_ERRATUM_2026-09-02.md"),
        ("M", "experiments/006_cho105_sparse_wse/commands_m4_sparse_multicast_run002.sh"),
        ("M", "experiments/006_cho105_sparse_wse/m4_run002_activation_gate.py"),
        ("A", "tests/fixtures/m4_run002_activation_repair_g13_63b7b66052e0_inactive_v1.json"),
        ("M", "tests/test_experiment006_m4_run002_activation_gate.py"),
        ("M", "tests/test_experiment006_m4_run002_activation_receipt_provenance_erratum.py"),
        ("A", "tests/test_experiment006_m4_run002_post_activation_focused_suite.py"),
        ("M", "tests/test_experiment006_m4_run002_wrapper.py"),
    )
'''
    text = replace_exact(
        text,
        "    g13_entries = (\n",
        g14_entries + "    g13_entries = (\n",
        "builder G14 ledger entries",
    )
    text = replace_exact(
        text,
        '    g13 = "".join(f"{status}\\t{path}\\n" for status, path in g13_entries).encode("utf-8")',
        '    g14 = "".join(f"{status}\\t{path}\\n" for status, path in g14_entries).encode("utf-8")\n'
        '    g13 = "".join(f"{status}\\t{path}\\n" for status, path in g13_entries).encode("utf-8")',
        "builder G14 ledger bytes",
    )
    old_comparison = '''    if (
        ev["tmp/g13-changes.actual"].data != g13
        or ev["tmp/g13-changes.expected"].data != g13
    ):
        fail(f"G13 exact five-path endpoint/window repair ledger differs from parent {G12_COMMIT}")
'''
    new_comparison = '''    if (
        ev["tmp/g14-changes.actual"].data != g14
        or ev["tmp/g14-changes.expected"].data != g14
    ):
        fail(f"G14 exact eight-path post-activation fixture repair ledger differs from parent {G13_COMMIT}")
''' + old_comparison
    text = replace_exact(
        text, old_comparison, new_comparison, "builder G14 ledger comparison"
    )

    text = replace_exact(
        text,
        '        "endpoint_window_erratum": gate.ENDPOINT_AND_Q7_WINDOW_ERRATUM_RELATIVE,',
        '        "endpoint_window_erratum": gate.ENDPOINT_AND_Q7_WINDOW_ERRATUM_RELATIVE,\n'
        '        "post_activation_fixture_erratum": gate.POST_ACTIVATION_TEST_FIXTURE_ERRATUM_RELATIVE,\n'
        '        "historical_g13_fixture": gate.HISTORICAL_G13_INACTIVE_REPAIR_FIXTURE_RELATIVE,',
        "builder new source relatives",
    )
    text = replace_exact(
        text,
        '        "endpoint_window_erratum": (gate.KNOWN_ENDPOINT_AND_Q7_WINDOW_ERRATUM_BINDING),',
        '        "endpoint_window_erratum": (gate.KNOWN_ENDPOINT_AND_Q7_WINDOW_ERRATUM_BINDING),\n'
        '        "post_activation_fixture_erratum": (gate.KNOWN_POST_ACTIVATION_TEST_FIXTURE_ERRATUM_BINDING),\n'
        '        "historical_g13_fixture": (gate.KNOWN_HISTORICAL_G13_INACTIVE_REPAIR_FIXTURE_BINDING),',
        "builder new fixed bindings",
    )
    endpoint_input = '''        "endpoint_and_q7_window_erratum": binding(
            snaps["endpoint_window_erratum"],
            gate.ENDPOINT_AND_Q7_WINDOW_ERRATUM_RELATIVE,
        ),
'''
    new_inputs = endpoint_input + '''        "post_activation_test_fixture_erratum": binding(
            snaps["post_activation_fixture_erratum"],
            gate.POST_ACTIVATION_TEST_FIXTURE_ERRATUM_RELATIVE,
        ),
        "historical_g13_inactive_activation_repair_fixture": binding(
            snaps["historical_g13_fixture"],
            gate.HISTORICAL_G13_INACTIVE_REPAIR_FIXTURE_RELATIVE,
        ),
'''
    text = replace_exact(text, endpoint_input, new_inputs, "builder new record inputs")
    endpoint_call = '''            endpoint_and_q7_window_erratum_snapshot=gate_snapshot(
                gate, src["endpoint_window_erratum"]
            ),
'''
    new_call = endpoint_call + '''            post_activation_test_fixture_erratum_snapshot=gate_snapshot(
                gate, src["post_activation_fixture_erratum"]
            ),
            historical_g13_inactive_repair_fixture_snapshot=gate_snapshot(
                gate, src["historical_g13_fixture"]
            ),
'''
    text = replace_exact(text, endpoint_call, new_call, "builder new gate arguments")

    identities = []
    for relative in GOVERNANCE_TEST_RELATIVES:
        payload = repo_payloads[relative]
        identities.append((len(payload), digest(payload)))
    expected_block = "    governance_test_expected = (\n" + "".join(
        f'        ({size}, "{sha256}"),\n' for size, sha256 in identities
    ) + "    )\n"
    text = replace_span(
        text,
        "    governance_test_expected = (\n",
        "    tests: list[Snapshot] = []\n",
        expected_block,
        "builder governance test identities",
    )
    payload = text.encode("ascii")
    try:
        compile(payload, BUILDER_NAME, "exec")
    except SyntaxError as exc:
        fail(f"generated builder syntax error: {exc}")
    return payload


def replace_verify(
    text: str,
    expression: str,
    old_size: int,
    old_sha256: str,
    new_payload: bytes,
    label: str,
) -> str:
    old = f'''verify_file "${{ROOT}}/{expression}" {old_size} \\
  '{old_sha256}'
'''
    new = f'''verify_file "${{ROOT}}/{expression}" {len(new_payload)} \\
  '{digest(new_payload)}'
'''
    return replace_exact(text, old, new, label)


def transform_qualifier(
    source: str, builder: bytes, repo_payloads: dict[str, bytes]
) -> bytes:
    text = replace_count(
        source,
        SOURCE_QUALIFIER_NAME,
        QUALIFIER_NAME,
        2,
        "qualifier name",
    )
    text = replace_count(
        text, SOURCE_BUILDER_NAME, BUILDER_NAME, 2, "builder name in qualifier"
    )
    text = replace_count(
        text,
        f"wafer-qeq-m4-q7-package-{P13}-attempt-011",
        f"wafer-qeq-m4-q7-package-{P14}-attempt-011",
        1,
        "qualifier package namespace",
    )
    text = replace_count(
        text,
        f"wafer-qeq-m4-g13-{P13}.bundle",
        BUNDLE_NAME,
        3,
        "qualifier bundle name",
    )
    text = replace_count(
        text,
        f"wafer-qeq-m4-g13-{P13}-q7-attempt-011",
        f"wafer-qeq-m4-g14-{P14}-q7-attempt-011",
        2,
        "qualifier root/scratch namespace",
    )
    text = replace_count(
        text,
        f"m4-run002-q7-preactivation-{P13}-attempt-011",
        f"m4-run002-q7-preactivation-{P14}-attempt-011",
        4,
        "qualifier evidence namespace",
    )
    text = replace_count(
        text,
        f"waferqeq-q7-unbound-control-{P13}",
        f"waferqeq-q7-unbound-control-{P14}",
        2,
        "qualifier control namespace/payload",
    )
    old_control_sha = "9809f31e6e32c4874f6e7f9166c39a09ed62d4293c7452b52ab9c1adcba9d1b0"
    new_control_sha = digest(f"waferqeq-q7-unbound-control-{P14}\n".encode())
    text = replace_count(
        text, old_control_sha, new_control_sha, 3, "qualifier control hash"
    )
    text = replace_exact(
        text,
        f"readonly G13='{G13}'\nreadonly G13_TREE='{G13_TREE}'",
        f"readonly G13='{G13}'\nreadonly G13_TREE='{G13_TREE}'\n"
        f"readonly G14='{G14}'\nreadonly G14_TREE='{G14_TREE}'",
        "qualifier G14 constants",
    )
    text = replace_count(
        text, "3689768", str(BUNDLE_BYTES), 3, "qualifier bundle bytes"
    )
    text = replace_count(
        text,
        "edb36957e599b9b10ddd30ae0c46175f04b9cfc12cb042e59316a967490cd440",
        BUNDLE_SHA256,
        3,
        "qualifier bundle hash",
    )
    text = replace_exact(
        text,
        "readonly EXPECTED_BUILDER_SHA256='63f77bd92f30d04b9af46cfa9a452a2ef910ac16cb37ec45a34cad657206048e'\n"
        "readonly EXPECTED_BUILDER_BYTES='115215'",
        f"readonly EXPECTED_BUILDER_SHA256='{digest(builder)}'\n"
        f"readonly EXPECTED_BUILDER_BYTES='{len(builder)}'",
        "qualifier builder identity",
    )
    text = replace_exact(
        text,
        "readonly EXPECTED_BUILDER_TMP_COUNT='25'",
        "readonly EXPECTED_BUILDER_TMP_COUNT='27'",
        "qualifier builder tmp count",
    )
    text = replace_exact(
        text,
        "# Compiler-free Q7 attempt-011 qualification for the exact G13 governance commit.",
        "# Compiler-free Q7 attempt-011 qualification for the exact G14 governance commit.",
        "qualifier header",
    )

    for old, new in (
        ("G13 worktree has a visible change.", "G14 worktree has a visible change."),
        ("G13 worktree has an unstaged tracked change.", "G14 worktree has an unstaged tracked change."),
        ("G13 worktree has a staged tracked change.", "G14 worktree has a staged tracked change."),
        ("G13 bundle mode differs from 0400.", "G14 bundle mode differs from 0400."),
        ("G13 bundle owner or link count differs.", "G14 bundle owner or link count differs."),
        ("Could not enumerate G13 bundle heads.", "Could not enumerate G14 bundle heads."),
        ("G13 bundle does not contain exactly the sole frozen HEAD ref.", "G14 bundle does not contain exactly the sole frozen HEAD ref."),
        ("Could not re-enumerate G13 bundle heads after local branch creation.", "Could not re-enumerate G14 bundle heads after local branch creation."),
        ("G13 sole-HEAD bundle identity changed during clone.", "G14 sole-HEAD bundle identity changed during clone."),
        ("authenticated local G13 branch.", "authenticated local G14 branch."),
        ("these tracked G13 members above.", "these tracked G14 members above."),
        ("Dataset destination is not ignored by frozen G13.", "Dataset destination is not ignored by frozen G14."),
        ("Gate-E destination is not ignored by frozen G13.", "Gate-E destination is not ignored by frozen G14."),
        ("Attempt-011 Q7 evidence destination is not ignored by frozen G13.", "Attempt-011 Q7 evidence destination is not ignored by frozen G14."),
    ):
        text = replace_exact(text, old, new, f"qualifier diagnostic {old}")

    text = replace_count(
        text, '${G13} HEAD', '${G14} HEAD', 2, "qualifier sole-HEAD bindings"
    )
    text = replace_exact(
        text,
        '/usr/bin/git -C "${ROOT}" checkout -b "${BRANCH}" "${G13}"',
        '/usr/bin/git -C "${ROOT}" checkout -b "${BRANCH}" "${G14}"',
        "qualifier checkout",
    )
    old_lineage = '''[[ "$(/usr/bin/git -C "${ROOT}" rev-parse HEAD)" == "${G13}" ]] || die 'Local branch HEAD is not G13.'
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
    new_lineage = '''[[ "$(/usr/bin/git -C "${ROOT}" rev-parse HEAD)" == "${G14}" ]] || die 'Local branch HEAD is not G14.'
[[ "$(/usr/bin/git -C "${ROOT}" rev-parse 'HEAD^{tree}')" == "${G14_TREE}" ]] || die 'G14 source tree differs.'
[[ "$(/usr/bin/git -C "${ROOT}" rev-parse HEAD^)" == "${G13}" ]] || die 'G14 parent is not G13.'
[[ "$(/usr/bin/git -C "${ROOT}" rev-parse "${G13}^{tree}")" == "${G13_TREE}" ]] || die 'G13 tree differs.'
[[ "$(/usr/bin/git -C "${ROOT}" rev-parse 'HEAD^^')" == "${G12}" ]] || die 'G14 lineage does not contain G12 at depth two.'
[[ "$(/usr/bin/git -C "${ROOT}" rev-parse "${G12}^{tree}")" == "${G12_TREE}" ]] || die 'G12 tree differs.'
[[ "$(/usr/bin/git -C "${ROOT}" rev-parse 'HEAD^^^')" == "${G11}" ]] || die 'G14 lineage does not contain G11 at depth three.'
[[ "$(/usr/bin/git -C "${ROOT}" rev-parse 'HEAD^^^^')" == "${A}" ]] || die 'G14 lineage does not contain A at depth four.'
[[ "$(/usr/bin/git -C "${ROOT}" rev-parse 'HEAD^^^^^')" == "${Q6}" ]] || die 'G14 lineage does not contain Q6 at depth five.'
[[ "$(/usr/bin/git -C "${ROOT}" rev-parse 'HEAD^^^^^^')" == "${G10}" ]] || die 'G14 lineage does not contain G10 at depth six.'
[[ "$(/usr/bin/git -C "${ROOT}" rev-parse 'HEAD^^^^^^^')" == "${G9}" ]] || die 'G14 lineage does not contain G9 at depth seven.'
[[ "$(/usr/bin/git -C "${ROOT}" rev-parse 'HEAD^^^^^^^^')" == "${G8}" ]] || die 'G14 lineage does not contain G8 at depth eight.'
[[ "$(/usr/bin/git -C "${ROOT}" rev-parse 'HEAD^^^^^^^^^')" == "${G7}" ]] || die 'G14 lineage does not contain G7 at depth nine.'
[[ "$(/usr/bin/git -C "${ROOT}" rev-parse 'HEAD^^^^^^^^^^')" == "${G6}" ]] || die 'G14 lineage does not contain G6 at depth ten.'
[[ "$(/usr/bin/git -C "${ROOT}" rev-parse 'HEAD^^^^^^^^^^^')" == "${G5}" ]] || die 'G14 lineage does not contain G5 at depth eleven.'
[[ "$(/usr/bin/git -C "${ROOT}" rev-parse 'HEAD^^^^^^^^^^^^')" == "${G4R}" ]] || die 'G14 lineage does not contain G4R at depth twelve.'
[[ "$(/usr/bin/git -C "${ROOT}" rev-parse 'HEAD^^^^^^^^^^^^^')" == "${G4}" ]] || die 'G14 lineage does not contain G4 at depth thirteen.'
[[ "$(/usr/bin/git -C "${ROOT}" rev-parse 'HEAD^^^^^^^^^^^^^^')" == "${G3}" ]] || die 'G14 lineage does not contain G3 at depth fourteen.'
[[ "$(/usr/bin/git -C "${ROOT}" rev-parse 'HEAD^^^^^^^^^^^^^^^')" == "${R}" ]] || die 'G14 lineage does not contain R at depth fifteen.'
[[ "$(/usr/bin/git -C "${ROOT}" rev-parse 'HEAD^^^^^^^^^^^^^^^^')" == "${F}" ]] || die 'G14 lineage does not contain F at depth sixteen.'
'''
    text = replace_exact(text, old_lineage, new_lineage, "qualifier G14 lineage")
    text = replace_exact(
        text,
        '[[ "${SOURCE_REF_INVENTORY}" == "${G13} refs/heads/${BRANCH}" ]]',
        '[[ "${SOURCE_REF_INVENTORY}" == "${G14} refs/heads/${BRANCH}" ]]',
        "qualifier local ref inventory",
    )

    g13_diff = '''/usr/bin/git -C "${ROOT}" diff-tree --no-commit-id --name-status --no-renames -r "${G12}" "${G13}" >"${EVIDENCE}/tmp/g13-changes.actual"
'''
    g14_diff = '''/usr/bin/git -C "${ROOT}" diff-tree --no-commit-id --name-status --no-renames -r "${G13}" "${G14}" >"${EVIDENCE}/tmp/g14-changes.actual"
printf '%s' $'A\\texperiments/006_cho105_sparse_wse/M4_RUN002_POST_ACTIVATION_TEST_FIXTURE_ERRATUM_2026-09-02.md\\nM\\texperiments/006_cho105_sparse_wse/commands_m4_sparse_multicast_run002.sh\\nM\\texperiments/006_cho105_sparse_wse/m4_run002_activation_gate.py\\nA\\ttests/fixtures/m4_run002_activation_repair_g13_63b7b66052e0_inactive_v1.json\\nM\\ttests/test_experiment006_m4_run002_activation_gate.py\\nM\\ttests/test_experiment006_m4_run002_activation_receipt_provenance_erratum.py\\nA\\ttests/test_experiment006_m4_run002_post_activation_focused_suite.py\\nM\\ttests/test_experiment006_m4_run002_wrapper.py\\n' >"${EVIDENCE}/tmp/g14-changes.expected"
/usr/bin/cmp -s -- "${EVIDENCE}/tmp/g14-changes.expected" "${EVIDENCE}/tmp/g14-changes.actual" || die 'G14 diff is not the exact eight-path post-activation test-fixture repair allowlist.'

'''
    text = replace_exact(text, g13_diff, g14_diff + g13_diff, "qualifier G14 ledger")

    text = replace_exact(
        text,
        "readonly ENDPOINT_AND_Q7_WINDOW_ERRATUM_REL='experiments/006_cho105_sparse_wse/M4_RUN002_ENDPOINT_AND_Q7_WINDOW_ERRATUM_2026-09-02.md'",
        "readonly ENDPOINT_AND_Q7_WINDOW_ERRATUM_REL='experiments/006_cho105_sparse_wse/M4_RUN002_ENDPOINT_AND_Q7_WINDOW_ERRATUM_2026-09-02.md'\n"
        "readonly POST_ACTIVATION_TEST_FIXTURE_ERRATUM_REL='experiments/006_cho105_sparse_wse/M4_RUN002_POST_ACTIVATION_TEST_FIXTURE_ERRATUM_2026-09-02.md'\n"
        "readonly HISTORICAL_G13_INACTIVE_REPAIR_FIXTURE_REL='tests/fixtures/m4_run002_activation_repair_g13_63b7b66052e0_inactive_v1.json'",
        "qualifier new source constants",
    )
    endpoint_verify = '''verify_file "${ROOT}/${ENDPOINT_AND_Q7_WINDOW_ERRATUM_REL}" 2256 \\
  '4bacbb1585064d4a59d57b0d83cad26e7554ab855f0bb5a69fd633bfab1c3b33'
'''
    new_verify = endpoint_verify + (
        f'''verify_file "${{ROOT}}/${{POST_ACTIVATION_TEST_FIXTURE_ERRATUM_REL}}" {len(repo_payloads[POST_ACTIVATION_ERRATUM_RELATIVE])} \\
  '{digest(repo_payloads[POST_ACTIVATION_ERRATUM_RELATIVE])}'
verify_file "${{ROOT}}/${{HISTORICAL_G13_INACTIVE_REPAIR_FIXTURE_REL}}" {len(repo_payloads[HISTORICAL_FIXTURE_RELATIVE])} \\
  '{digest(repo_payloads[HISTORICAL_FIXTURE_RELATIVE])}'
'''
    )
    text = replace_exact(text, endpoint_verify, new_verify, "qualifier new source verifies")

    text = replace_verify(
        text,
        "${WRAPPER_REL}",
        115_985,
        "94d49244383bd337a0b5eb3dc8f1b261691049fe6433e54e93118aa596ca7a03",
        repo_payloads[WRAPPER_RELATIVE],
        "qualifier wrapper identity",
    )
    text = replace_verify(
        text,
        "${GATE_REL}",
        125_151,
        "52cfa3bdbbb515beb72b1da036b13a5d79dc15087e1215de89a983531d3398a3",
        repo_payloads[GATE_RELATIVE],
        "qualifier gate identity",
    )
    text = replace_verify(
        text,
        "tests/test_experiment006_m4_run002_activation_gate.py",
        69_553,
        "0c293f48a9e25ecf1dd6aaad43bb848991f7e7a7ba8feb299f2e8b8134b066d4",
        repo_payloads[ACTIVATION_GATE_TEST_RELATIVE],
        "qualifier activation-gate test identity",
    )
    text = replace_verify(
        text,
        "tests/test_experiment006_m4_run002_wrapper.py",
        45_640,
        "27857004d4ab5f3d02f3261af9efb2fb690e252ff7f96ffebd28e8e8d3020a6b",
        repo_payloads[WRAPPER_TEST_RELATIVE],
        "qualifier wrapper test identity",
    )
    receipt_test_old = '''verify_file "${ROOT}/tests/test_experiment006_m4_run002_activation_receipt_provenance_erratum.py" 5020 \\
  'e09121c14f10df943968b379e6ea136536c634e7ed802eb2c87f5cb708949a71'
'''
    receipt_payload = repo_payloads[ACTIVATION_RECEIPT_TEST_RELATIVE]
    meta_payload = repo_payloads[POST_ACTIVATION_TEST_RELATIVE]
    receipt_test_new = f'''verify_file "${{ROOT}}/tests/test_experiment006_m4_run002_activation_receipt_provenance_erratum.py" {len(receipt_payload)} \\
  '{digest(receipt_payload)}'
verify_file "${{ROOT}}/tests/test_experiment006_m4_run002_post_activation_focused_suite.py" {len(meta_payload)} \\
  '{digest(meta_payload)}'
'''
    text = replace_exact(
        text,
        receipt_test_old,
        receipt_test_new,
        "qualifier receipt/meta test identities",
    )

    text = replace_exact(
        text,
        'for revision in "${A}" "${G11}" "${G12}" "${G13}"; do',
        'for revision in "${A}" "${G11}" "${G12}" "${G13}" "${G14}"; do',
        "qualifier active amendment history",
    )
    text = replace_exact(
        text,
        'for revision in "${G4}" "${G4R}" "${G5}" "${G6}" "${G7}" "${G8}" "${G9}" "${G10}" "${Q6}" "${A}" "${G11}" "${G12}" "${G13}"; do',
        'for revision in "${G4}" "${G4R}" "${G5}" "${G6}" "${G7}" "${G8}" "${G9}" "${G10}" "${Q6}" "${A}" "${G11}" "${G12}" "${G13}" "${G14}"; do',
        "qualifier addendum history",
    )
    text = replace_exact(
        text,
        '    "${G13}" "${EVIDENCE_REL}" "${observed_utc}" <<\'PY\'',
        '    "${G14}" "${EVIDENCE_REL}" "${observed_utc}" <<\'PY\'',
        "qualifier host identity governance",
    )
    text = replace_count(
        text,
        '--governance-commit "${G13}"',
        '--governance-commit "${G14}"',
        2,
        "qualifier builder governance args",
    )
    text = replace_count(
        text,
        '"${G13}" "${G13_TREE}"',
        '"${G14}" "${G14_TREE}"',
        2,
        "qualifier result governance/tree",
    )
    text = replace_exact(
        text,
        '  "${CS_PYTHON_BINDPATH}" "${G13}" "${CONTROL_AFTER_DEVICE_INODE}"',
        '  "${CS_PYTHON_BINDPATH}" "${G14}" "${CONTROL_AFTER_DEVICE_INODE}"',
        "qualifier home evidence governance",
    )
    text = replace_exact(
        text,
        '  "${Q_BYTES}" "${Q_SHA}" "${Q_BYTES}" "${Q_SHA}" "${G13}" >"${HOST_PARITY}"',
        '  "${Q_BYTES}" "${Q_SHA}" "${Q_BYTES}" "${Q_SHA}" "${G14}" >"${HOST_PARITY}"',
        "qualifier parity governance",
    )
    text = replace_exact(
        text,
        '  "${G13}" "${POST_ONE_SHOT}" "${PRE_ONE_SHOT}" >"${ONE_SHOT_RECORD}"',
        '  "${G14}" "${POST_ONE_SHOT}" "${PRE_ONE_SHOT}" >"${ONE_SHOT_RECORD}"',
        "qualifier one-shot governance",
    )
    text = replace_exact(
        text,
        "g13-changes.actual\\ng13-changes.expected\\ng4-changes.actual",
        "g13-changes.actual\\ng13-changes.expected\\ng14-changes.actual\\ng14-changes.expected\\ng4-changes.actual",
        "qualifier exact tmp inventory",
    )
    text = replace_exact(
        text,
        "exact twenty-five-file contract.",
        "exact twenty-seven-file contract.",
        "qualifier tmp inventory diagnostic",
    )
    text = replace_exact(
        text,
        "Pre-builder tmp count differs from 25.",
        "Pre-builder tmp count differs from 27.",
        "qualifier tmp count diagnostic",
    )

    payload = text.encode("ascii")
    if b"\r" in payload or not payload.endswith(b"\n"):
        fail("generated qualifier is not canonical LF text")
    return payload


def render_archive_identity(package_source: str) -> tuple[int, str]:
    module_name = "_attempt011_g14_package_v4_identity"
    module = types.ModuleType(module_name)
    module.__file__ = str(PACKAGE_BUILDER)
    sys.modules[module_name] = module
    try:
        exec(compile(package_source, str(PACKAGE_BUILDER), "exec"), module.__dict__)
        payloads = []
        for member in module.MEMBERS:
            if member.archive_name == QUALIFIER_NAME:
                payload = _RENDER_QUALIFIER
            elif member.archive_name == BUILDER_NAME:
                payload = _RENDER_BUILDER
            elif member.archive_name == BUNDLE_NAME:
                payload = authenticated_bytes(BUNDLE, BUNDLE_BYTES, BUNDLE_SHA256)
            else:
                payload = member.source.read_bytes()
                if len(payload) != member.size or digest(payload) != member.sha256:
                    fail(f"fixed package member identity differs: {member.archive_name}")
            payloads.append((member, payload, None))
        rendered = module.render_gnu_archive(payloads)
        module.audit_raw_gnu_archive(rendered, payloads)
    finally:
        sys.modules.pop(module_name, None)
    return len(rendered), digest(rendered)


_RENDER_BUILDER = b""
_RENDER_QUALIFIER = b""


def transform_package_builder(
    source: str, builder: bytes, qualifier: bytes
) -> tuple[bytes, int, str]:
    global _RENDER_BUILDER, _RENDER_QUALIFIER
    _RENDER_BUILDER = builder
    _RENDER_QUALIFIER = qualifier
    text = replace_exact(
        source,
        f'OUTPUT = Path("wafer-qeq-m4-q7-package-{P13}-attempt-011-v3.tar")',
        f'OUTPUT = Path("{PACKAGE_TAR_NAME}")',
        "package output",
    )
    text = replace_exact(
        text,
        "QUALIFIER_BYTES = 203703",
        f"QUALIFIER_BYTES = {len(qualifier)}",
        "package qualifier size",
    )
    text = replace_exact(
        text,
        'QUALIFIER_SHA256 = "3c51da52c64ff65c2af108099b3a8d24817d9d1716fdc2a7c593e101cc445c67"',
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
    text = replace_count(
        text, SOURCE_BUILDER_NAME, BUILDER_NAME, 2, "package builder name"
    )
    text = replace_exact(
        text,
        "        115215,\n"
        '        "63f77bd92f30d04b9af46cfa9a452a2ef910ac16cb37ec45a34cad657206048e",',
        f"        {len(builder)},\n        \"{digest(builder)}\",",
        "package builder identity",
    )
    text = replace_count(
        text,
        f"wafer-qeq-m4-g13-{P13}.bundle",
        BUNDLE_NAME,
        2,
        "package bundle name",
    )
    text = replace_exact(
        text,
        "        3_689_768,\n"
        '        "edb36957e599b9b10ddd30ae0c46175f04b9cfc12cb042e59316a967490cd440",',
        f"        {BUNDLE_BYTES:_},\n        \"{BUNDLE_SHA256}\",",
        "package bundle identity",
    )
    text = replace_exact(
        text,
        "EXPECTED_ARCHIVE_BYTES = 4321280",
        "EXPECTED_ARCHIVE_BYTES = 0",
        "package archive size placeholder",
    )
    text = replace_exact(
        text,
        '    "c839ac137cfde367b9d69ef85ad61a2557b69c50ac1141fda45892ae08f625b7"',
        f'    "{"0" * 64}"',
        "package archive hash placeholder",
    )
    archive_size, archive_sha256 = render_archive_identity(text)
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
        fail(f"generated package builder syntax error: {exc}")
    final_size, final_sha256 = render_archive_identity(text)
    if (final_size, final_sha256) != (archive_size, archive_sha256):
        fail("final package-builder render identity changed")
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


def main() -> None:
    os.chdir(ROOT)
    collisions = [path.name for path in TARGETS if path.exists() or path.is_symlink()]
    if collisions:
        fail(f"forward-only target collision: {', '.join(collisions)}")

    repo_payloads = validate_frozen_inputs()
    source_builder = strict_text(
        authenticated_bytes(SOURCE_BUILDER, *SOURCE_IDENTITIES[SOURCE_BUILDER_NAME]),
        SOURCE_BUILDER_NAME,
    )
    source_qualifier = strict_text(
        authenticated_bytes(
            SOURCE_QUALIFIER, *SOURCE_IDENTITIES[SOURCE_QUALIFIER_NAME]
        ),
        SOURCE_QUALIFIER_NAME,
    )
    source_package = strict_text(
        authenticated_bytes(
            SOURCE_PACKAGE_BUILDER,
            *SOURCE_IDENTITIES[SOURCE_PACKAGE_BUILDER_NAME],
        ),
        SOURCE_PACKAGE_BUILDER_NAME,
    )

    builder = transform_builder(source_builder, repo_payloads)
    qualifier = transform_qualifier(source_qualifier, builder, repo_payloads)
    package_builder, archive_size, archive_sha256 = transform_package_builder(
        source_package, builder, qualifier
    )

    publish(BUILDER, builder)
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
        fail("published archive identity differs")
    PACKAGE_TAR.chmod(stat.S_IREAD)

    print(
        "ATTEMPT011_G14_CORE_CREATED "
        f"builder={BUILDER_NAME}:{len(builder)}:{digest(builder)} "
        f"qualifier={QUALIFIER_NAME}:{len(qualifier)}:{digest(qualifier)} "
        f"package_builder={PACKAGE_BUILDER_NAME}:{len(package_builder)}:"
        f"{digest(package_builder)} "
        f"tar={PACKAGE_TAR_NAME}:{archive_size}:{archive_sha256}"
    )
    print("NETWORK_EXECUTED=false SSH_EXECUTED=false")


if __name__ == "__main__":
    main()
