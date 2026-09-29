#!/usr/bin/env python3
"""Offline adversarial harness for the attempt-004 transport template and driver."""

from __future__ import annotations

import base64
import hashlib
import importlib.util
import os
import re
import stat
import subprocess
import sys
import tempfile
from pathlib import Path


sys.dont_write_bytecode = True
ROOT = Path(__file__).resolve().parent
BUILDER = ROOT / "build-m4-run002-g16-science-attempt004-local-v1.py"
GIT_BASH = Path(r"C:\Program Files\Git\bin\bash.exe")
BUILDER_ID = (38_008, "4b9f1e0e880071991ef881ac7d978397b7919b1482bc6bca24c22773e5f71f30")
CORRECT = b"campaign-v4/m3-geometry-batching-campaign-v4-final-a13b264c1878.tar.gz:f\ncampaign-v4:d\n"
OLD = b"campaign-v4:d\ncampaign-v4/m3-geometry-batching-campaign-v4-final-a13b264c1878.tar.gz:f\n"


def fail(message: str) -> None:
    raise SystemExit(f"RUN002_ATTEMPT004_TRANSPORT_HARNESS_ERROR: {message}")


def digest(payload: bytes) -> str:
    return hashlib.sha256(payload).hexdigest()


def stable_read(path: Path, expected: tuple[int, str]) -> bytes:
    before = path.lstat()
    if stat.S_ISLNK(before.st_mode) or not stat.S_ISREG(before.st_mode) or before.st_nlink != 1:
        fail(f"unsafe input: {path}")
    payload = path.read_bytes()
    after = path.lstat()
    left = (before.st_dev, before.st_ino, before.st_mode, before.st_nlink, before.st_size, before.st_mtime_ns, before.st_ctime_ns)
    right = (after.st_dev, after.st_ino, after.st_mode, after.st_nlink, after.st_size, after.st_mtime_ns, after.st_ctime_ns)
    if left != right or (len(payload), digest(payload)) != expected:
        fail(f"input identity differs: {path}")
    return payload


def load_builder():
    spec = importlib.util.spec_from_file_location("attempt004_builder", BUILDER)
    if spec is None or spec.loader is None:
        fail("could not load builder spec")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def inventory(path: Path) -> bytes:
    completed = subprocess.run(
        [
            str(GIT_BASH), "--noprofile", "--norc", "-c",
            "export LC_ALL=C; test \"$LC_ALL\" = C; /usr/bin/find \"$1\" -mindepth 1 -printf '%P:%y\\n' | LC_ALL=C /usr/bin/sort",
            "attempt004-sort-regression", path.as_posix(),
        ],
        stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.PIPE, check=False,
    )
    if completed.returncode != 0 or completed.stderr:
        fail(f"GNU find/sort regression failed: rc={completed.returncode} stderr={completed.stderr!r}")
    return completed.stdout


def assert_gnu_sort_regression() -> None:
    with tempfile.TemporaryDirectory(prefix="run002-attempt004-sort-") as temporary:
        root = Path(temporary)
        campaign = root / "campaign-v4"
        campaign.mkdir()
        archive = campaign / "m3-geometry-batching-campaign-v4-final-a13b264c1878.tar.gz"
        archive.write_bytes(b"")
        intended = inventory(root)
        if intended != CORRECT or intended == OLD:
            fail(f"corrected GNU C-sort expectation differs: {intended!r}")
        archive.unlink()
        if inventory(root) == CORRECT:
            fail("missing-file inventory was accepted")
        archive.mkdir()
        if inventory(root) == CORRECT:
            fail("wrong-type inventory was accepted")
        archive.rmdir()
        archive.write_bytes(b"")
        (root / "extra").write_bytes(b"")
        if inventory(root) == CORRECT:
            fail("extra-entry inventory was accepted")


def independent_payload_audit(template: bytes, materialized: bytes, bindings: dict[Path, bytes], markers: dict[Path, bytes]) -> None:
    lines = materialized.splitlines()
    reconstructed = materialized
    for path, marker in markers.items():
        close_marker = marker.replace(b"_PAYLOAD__", b"_BASE64__")
        if marker in materialized or materialized.count(close_marker) != 2:
            fail(f"materialized marker count differs: {marker!r}")
        close = [index for index, line in enumerate(lines) if line == close_marker]
        if len(close) != 1:
            fail(f"closing marker count differs: {marker!r}")
        index = close[0] - 1
        body_lines: list[bytes] = []
        while index >= 0 and re.fullmatch(rb"[A-Za-z0-9+/=]+", lines[index]):
            body_lines.append(lines[index])
            index -= 1
        if not body_lines:
            fail(f"materialized body absent: {marker!r}")
        encoded_block = b"\n".join(reversed(body_lines))
        try:
            decoded = base64.b64decode(b"".join(reversed(body_lines)), validate=True)
        except ValueError as exc:
            fail(f"invalid materialized base64 ({path.name}): {exc}")
        if decoded != bindings[path]:
            fail(f"materialized payload differs: {path.name}")
        anchor = encoded_block + b"\n" + close_marker
        replacement = marker + b"\n" + close_marker
        if reconstructed.count(anchor) != 1:
            fail(f"reverse anchor differs: {path.name}")
        reconstructed = reconstructed.replace(anchor, replacement, 1)
    if reconstructed != template:
        fail("independent reverse materialization differs")


def independent_writer_binding_audit(template: bytes, markers: dict[Path, bytes], expected: dict[Path, bytes]) -> None:
    lines = template.splitlines()
    for path, marker in markers.items():
        positions = [index for index, line in enumerate(lines) if line == marker]
        close_marker = marker.replace(b"_PAYLOAD__", b"_BASE64__")
        if len(positions) != 1:
            fail(f"template marker line count differs: {path.name}")
        index = positions[0]
        if index == 0 or index + 1 >= len(lines):
            fail(f"template marker framing differs: {path.name}")
        if lines[index - 1] != expected[path] or lines[index + 1] != close_marker:
            fail(f"payload writer binding differs: {path.name}")


def assert_writer_binding_mutations_rejected(template: bytes, markers: dict[Path, bytes], expected: dict[Path, bytes]) -> None:
    for path, writer_line in expected.items():
        if template.count(writer_line) != 1:
            fail(f"writer-line cardinality differs: {path.name}")
        mutated = template.replace(writer_line, writer_line + b"X", 1)
        try:
            independent_writer_binding_audit(mutated, markers, expected)
        except SystemExit:
            continue
        fail(f"writer-binding mutation was accepted: {path.name}")


def assert_bash_syntax(payload: bytes, label: str) -> None:
    completed = subprocess.run(
        [str(GIT_BASH), "--noprofile", "--norc", "-n", "-s"],
        input=payload, stdout=subprocess.PIPE, stderr=subprocess.PIPE, check=False,
    )
    if completed.returncode != 0 or completed.stdout or completed.stderr:
        fail(f"independent Bash syntax check failed ({label}): rc={completed.returncode} stderr={completed.stderr!r}")


def assert_embedded_python_compiles(template: bytes) -> None:
    expected_frames = {
        b"__RUN002_STATE_DIGEST_PY__",
        b"__RUN002_ATTEMPT003_GATE_E_READONLY_AUDIT_PY__",
        b"__RUN002_GATE_E_TAR_AUDIT_PY__",
        b"__RUN002_EVIDENCE_PY__",
        b"__RUN002_FALLBACK_EVIDENCE_PY__",
    }
    matches = re.findall(rb"<<'(__RUN002_[A-Z0-9_]+_PY__)'\n(.*?)\n\1(?:\n|$)", template, re.DOTALL)
    if len(matches) != 5 or {frame for frame, _ in matches} != expected_frames:
        fail("embedded Python heredoc framing differs")
    for frame, source in matches:
        try:
            compile(source.decode("utf-8"), frame.decode("ascii"), "exec")
        except (UnicodeDecodeError, SyntaxError) as exc:
            fail(f"embedded Python heredoc does not compile ({frame!r}): {exc}")
    writer_source = b'''import hashlib,os,sys
data=sys.stdin.buffer.read(); path=sys.argv[1]; expected_bytes=int(sys.argv[2]); expected_sha=sys.argv[3]
if len(data)!=expected_bytes or hashlib.sha256(data).hexdigest()!=expected_sha: raise SystemExit("embedded payload identity differs")
fd=os.open(path,os.O_WRONLY|os.O_CREAT|os.O_EXCL,0o400)
try:
    view=memoryview(data)
    while view:
        written=os.write(fd,view)
        if written<=0: raise OSError("short embedded-payload write")
        view=view[written:]
    os.fsync(fd)
finally: os.close(fd)'''
    if template.count(b"-c '" + writer_source + b"' ") != 10:
        fail("embedded payload-writer Python framing differs")
    bundle_writer_source = writer_source.replace(
        b'raise SystemExit("embedded payload identity differs")',
        b'raise SystemExit("bundle identity differs")',
    ).replace(b'raise OSError("short embedded-payload write")', b'raise OSError("short bundle write")')
    if template.count(b"-c '" + bundle_writer_source + b"' ") != 1:
        fail("embedded bundle-writer Python framing differs")
    try:
        compile(writer_source.decode("utf-8"), "embedded-payload-writer", "exec")
        compile(bundle_writer_source.decode("utf-8"), "embedded-bundle-writer", "exec")
    except (UnicodeDecodeError, SyntaxError) as exc:
        fail(f"embedded payload-writer Python does not compile: {exc}")


def main() -> None:
    stable_read(BUILDER, BUILDER_ID)
    builder = load_builder()
    payloads = {path: builder.stable_read(path, identity) for path, identity in builder.IDS.items()}
    builder.validate_authorization(payloads[builder.ATTEMPT004_AUTHORIZATION])
    builder.validate_gate_e(payloads[builder.GATE_E])
    template = builder.build_template(payloads[builder.SOURCE_TEMPLATE], payloads)
    materialized = builder.materialize(template, payloads)
    writer_bindings = {
        builder.BUNDLE: b'''finally: os.close(fd)' "${BUNDLE}" "${BUNDLE_BYTES}" "${BUNDLE_SHA256}''' + b'"',
        builder.DATASET / "arrays.npz": b'''finally: os.close(fd)' "${ROOT}/${DATASET_REL}/arrays.npz" '1485578' '1303dd841cb78e24ce14300e4df5a538e0df7814da482f3f78cc1ebfe507ef83''' + b"'",
        builder.DATASET / "manifest.json": b'''finally: os.close(fd)' "${ROOT}/${DATASET_REL}/manifest.json" '7098' '2e39c85718e8e5ce04aca92c3b80147a6d16f76b3bf7956e844ec5b93605d42b''' + b"'",
        builder.DATASET / "source-evidence.npz": b'''finally: os.close(fd)' "${ROOT}/${DATASET_REL}/source-evidence.npz" '1746382' '9f11bf576310804b3456802f37249a2e504bcb299e47447d96686a48f0d6df74''' + b"'",
        builder.GATE_E: b'''finally: os.close(fd)' "${ROOT}/${GATE_E_REL}" '30082067' 'd0f4f741c5fe6071ff7b55e1bd2544248d423a0fcc95976aa755a9e4839e297f''' + b"'",
        builder.ATTEMPT001_CLOSURE: b'''finally: os.close(fd)' "${SCRATCH}/attempt001-failure-closure.json" '4128' 'ccd2c9219af35916908d5fdc2020709cc4b2910b73bc565017accdf0b08bc284''' + b"'",
        builder.ATTEMPT002_AUTHORIZATION: b'''finally: os.close(fd)' "${SCRATCH}/attempt002-manual-retry-authorization.json" '1418' 'c702f7e94180fc6cb2d1338a47873cf6a3b71c6a77ef03cf2268c513668b3c41''' + b"'",
        builder.ATTEMPT002_CLOSURE: b'''finally: os.close(fd)' "${SCRATCH}/attempt002-failure-closure.json" '5287' 'eeab9c2a773b02e76815b6487a88ba0a4113a66a0aaf140dab667f95abf9ca32''' + b"'",
        builder.ATTEMPT003_AUTHORIZATION: b'''finally: os.close(fd)' "${SCRATCH}/attempt003-manual-retry-authorization.json" '4965' 'b45fed031c1d52f328ca03314fc4e83ce9dbc9a7bcbfaecf90638acf71605804''' + b"'",
        builder.ATTEMPT003_CLOSURE: b'''finally: os.close(fd)' "${SCRATCH}/attempt003-failure-closure.json" '10929' 'd16bc008f20e198c7d1f8e6d5bbe8e1764e95c1eb6044da6fd2e9a3d359a6e54''' + b"'",
        builder.ATTEMPT004_AUTHORIZATION: b'''finally: os.close(fd)' "${SCRATCH}/manual-retry-authorization.json" '9008' '5f55a1b37288956a5a7a51fb2a0a5dd1e7d58330edd2b458fd7d60a0951e26cc''' + b"'",
    }
    if set(writer_bindings) != set(builder.PAYLOAD_MARKERS):
        fail("writer-binding key set differs")
    independent_writer_binding_audit(template, builder.PAYLOAD_MARKERS, writer_bindings)
    assert_writer_binding_mutations_rejected(template, builder.PAYLOAD_MARKERS, writer_bindings)
    independent_payload_audit(template, materialized, payloads, builder.PAYLOAD_MARKERS)
    assert_gnu_sort_regression()
    assert_embedded_python_compiles(template)
    assert_bash_syntax(template, "template")
    assert_bash_syntax(materialized, "materialized driver")

    corrected = b"$'campaign-v4/m3-geometry-batching-campaign-v4-final-a13b264c1878.tar.gz:f\ncampaign-v4:d'"
    reversed_old = b"$'campaign-v4:d\ncampaign-v4/m3-geometry-batching-campaign-v4-final-a13b264c1878.tar.gz:f'"
    if template.count(corrected) != 2 or reversed_old in template:
        fail("corrected inventory literals differ")
    if template.count(b"readonly GIT_OPTIONAL_LOCKS='0'") != 1 or template.count(b"export PATH LC_ALL LANG GIT_OPTIONAL_LOCKS") != 1:
        fail("read-only Git safeguard differs")
    if template.count(b"readonly TAG='run002-a2-0cd4f62da6f2-science-v4'") != 1:
        fail("fresh v4 namespace differs")
    if template.count(b"RUN002_SCIENCE_ATTEMPT004_PREFLIGHT_OK") != 1 or template.count(b"RUN002_SCIENCE_ATTEMPT004_PRELAUNCH_OK") != 1:
        fail("v4 preflight/prelaunch markers differ")
    if template.count(b'/usr/bin/bash --noprofile --norc "${ROOT}/${WRAPPER_REL}" </dev/null') != 1:
        fail("wrapper invocation count differs")
    if template.count(b"WRAPPER_INVOCATIONS='1'") != 1:
        fail("wrapper counter differs")
    for forbidden in (b"/usr/bin/rm", b"/bin/rm", b"/usr/bin/mv", b"/bin/mv", b"trap ", b"/usr/bin/ssh", b"/usr/bin/scp", b"/usr/bin/rsync", b"/usr/bin/curl", b"/usr/bin/wget"):
        if forbidden in template:
            fail(f"forbidden cleanup/network surface exists: {forbidden!r}")

    preflight = template.index(b"RUN002_SCIENCE_ATTEMPT004_PREFLIGHT_OK")
    first_write = template.index(b"# First write in the new science namespace.")
    v3_check = template.index(b"attempt003 Gate-E read-only tar audit failed")
    legacy_entry = template.index(b"legacy state differs from attempt003 preflight observation")
    unchanged_check = template.index(b"read-only preflight checks changed preserved state")
    wrapper = template.index(b'/usr/bin/bash --noprofile --norc "${ROOT}/${WRAPPER_REL}" </dev/null')
    if not (legacy_entry < v3_check < unchanged_check < preflight < first_write < wrapper):
        fail("preflight/write/wrapper chronology differs")
    absence_loop = b'for path in "${PACKAGE}" "${BUNDLE}" "${ROOT}" "${SCRATCH}" "${TERMINAL_ARCHIVE}" "${TERMINAL_ARCHIVE_FALLBACK}" "${CAMPAIGN}" "${CLAIM}" "${CANONICAL_OLD_RESULTS}"; do\n  assert_absent "${path}"\ndone'
    if template.count(absence_loop) != 1 or template.index(absence_loop) > preflight:
        fail("fresh namespace/global claim absence gate differs")
    if template.count(b'"${ATTEMPT003_PACKAGE}" "${ATTEMPT003_ROOT}" "${ATTEMPT003_SCRATCH}"') != 4:
        fail("attempt003 preserved-state fingerprint cardinality differs")
    if template.count(b"assert_absent \"${ATTEMPT003_ARCHIVE}\"") != 2 or template.count(b"assert_absent \"${ATTEMPT003_FALLBACK_ARCHIVE}\"") != 2:
        fail("attempt003 archive preservation checks differ")
    if template.count(b"prior_attempt_wrapper_exit_status\": None") != 1 or template.count(b"prior_attempt_wrapper_exit_status\":None") != 1:
        fail("attempt003 null wrapper-exit terminal custody differs")
    if b"prior_attempt_wrapper_exit_status\": 1" in template or b"prior_attempt_wrapper_exit_status\":1" in template:
        fail("attempt003 driver exit was mislabeled as wrapper exit")

    source = payloads[builder.SOURCE_TEMPLATE]
    wrapper_start = b'''WRAPPER_STARTED_UTC="$(/usr/bin/date -u '+%Y-%m-%dT%H:%M:%SZ')"'''
    wrapper_end = b'''PIPE_STATUSES=("${PIPESTATUS[@]}")'''
    source_slice = source[source.index(wrapper_start):source.index(wrapper_end) + len(wrapper_end)]
    template_slice = template[template.index(wrapper_start):template.index(wrapper_end) + len(wrapper_end)]
    if source_slice != template_slice:
        fail("unchanged wrapper invocation block differs from attempt003")

    print(
        "RUN002_ATTEMPT004_TRANSPORT_HARNESS_PASS "
        f"builder={BUILDER_ID[0]}:{BUILDER_ID[1]} template={len(template)}:{digest(template)} "
        f"driver={len(materialized)}:{digest(materialized)} payloads=11 reverse_exact=true "
        "gnu_find_sort_exact=true missing_extra_wrong_type_rejected=true writer_bindings=11 mutation_rejected=true embedded_python=7 bash_syntax=true v3_preservation_bound=true "
        "one_wrapper=true no_retry_cleanup_network=true"
    )


if __name__ == "__main__":
    main()
