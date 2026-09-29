#!/usr/bin/env python3
"""Offline adversarial audit for the activated Run002 remote transport."""

from __future__ import annotations

import base64
import gzip
import hashlib
import io
import json
import re
import stat
import subprocess
import sys
import tarfile
import tempfile
from pathlib import Path


ROOT = Path(__file__).resolve().parent
TEMPLATE = ROOT / "m4-run002-g16-science-driver-v1.template.sh"
MATERIALIZED = ROOT / "m4-run002-g16-science-driver-v2.materialized.sh"
GENERATOR = ROOT / "build-m4-run002-g16-science-transport-local-v1.py"
BUNDLE = ROOT / "wafer-qeq-m4-run002-active-0cd4f62da6f2.bundle"
GIT_BASH = Path(r"C:\Program Files\Git\bin\bash.exe")
MARKER = b"__RUN002_A2_BUNDLE_PAYLOAD__"

INPUTS = {
    TEMPLATE: (36_603, "d721fa44b45e8182e5b0ce9a5df784115b2c3ce5579cf05f43999fb64cd87c1c"),
    MATERIALIZED: (5_056_318, "43d99d2013a5232072d49031f11fe6b58ebbf1aef787b9e678b0445babba83e2"),
    GENERATOR: (3_681, "1832e4dfcd40aea40bf889312d314abeed082db177d99a8d584c3d95f110bcc5"),
    BUNDLE: (3_715_914, "4732de605fbab2833b1f503f05803117d472f627b481900d4853106f93ad9c57"),
}


def fail(message: str) -> None:
    raise SystemExit(f"RUN002_SCIENCE_TRANSPORT_HARNESS_ERROR: {message}")


def digest(payload: bytes) -> str:
    return hashlib.sha256(payload).hexdigest()


def read_exact(path: Path) -> bytes:
    before = path.lstat()
    if stat.S_ISLNK(before.st_mode) or not stat.S_ISREG(before.st_mode) or before.st_nlink != 1:
        fail(f"unsafe input: {path}")
    payload = path.read_bytes(); after = path.lstat()
    a = (before.st_dev,before.st_ino,before.st_mode,before.st_nlink,before.st_size,before.st_mtime_ns,before.st_ctime_ns)
    b = (after.st_dev,after.st_ino,after.st_mode,after.st_nlink,after.st_size,after.st_mtime_ns,after.st_ctime_ns)
    if a != b or (len(payload), digest(payload)) != INPUTS[path]:
        fail(f"input identity/stability differs: {path}")
    return payload


def require_count(payload: bytes, token: bytes, count: int) -> None:
    observed = payload.count(token)
    if observed != count:
        fail(f"token count differs for {token!r}: expected={count} observed={observed}")


def inspect_archive(path: Path, *, fallback: bool = False) -> None:
    payload = path.read_bytes()
    try:
        tar_payload = gzip.decompress(payload)
        with tarfile.open(fileobj=io.BytesIO(tar_payload), mode="r:") as archive:
            members = {member.name: member for member in archive.getmembers()}
            required = {
                "transport/status.json", "transport/evidence-members.json",
                "transport/campaign-inventory.jsonl", "transport/wrapper-combined.log",
                "transport/wrapper-status.txt", "claim/claim.txt",
            }
            if not fallback:
                required.add("campaign/logs/failure.log")
            if not required.issubset(members):
                fail(f"synthetic evidence archive incomplete: {sorted(required.difference(members))}")
            if any(not member.isfile() for member in members.values()):
                fail("synthetic evidence archive contains a non-file member")
            status = json.load(archive.extractfile(members["transport/status.json"]))
            if status.get("wrapper_exit_status") != 2 or status.get("retry_performed") is not False:
                fail("synthetic terminal status differs")
    except (OSError, tarfile.TarError, json.JSONDecodeError) as exc:
        fail(f"synthetic evidence archive is invalid: {exc}")


def main() -> None:
    payloads = {path: read_exact(path) for path in INPUTS}
    template = payloads[TEMPLATE]; materialized = payloads[MATERIALIZED]; bundle = payloads[BUNDLE]
    require_count(template, MARKER, 1); require_count(materialized, MARKER, 0)
    match = re.search(
        rb"<<'__RUN002_A2_BUNDLE_BASE64__'.*?\n([A-Za-z0-9+/=\n]+)\n__RUN002_A2_BUNDLE_BASE64__\n",
        materialized, re.DOTALL,
    )
    if match is None:
        fail("embedded bundle frame is absent")
    encoded = match.group(1); compact = encoded.replace(b"\n", b"")
    try:
        decoded = base64.b64decode(compact, validate=True)
    except ValueError as exc:
        fail(f"embedded bundle base64 invalid: {exc}")
    if decoded != bundle or materialized.replace(encoded, MARKER, 1) != template:
        fail("embedded bundle or reverse materialization differs")

    for script in (TEMPLATE, MATERIALIZED):
        completed = subprocess.run(
            [str(GIT_BASH), "-n", script.as_posix()], stdin=subprocess.DEVNULL,
            stdout=subprocess.PIPE, stderr=subprocess.PIPE, check=False,
        )
        if completed.returncode != 0 or completed.stdout or completed.stderr:
            fail(f"quiet bash -n failed: {script.name}")

    evidence_match = re.search(
        rb"<<'__RUN002_EVIDENCE_PY__'\n(.*?)\n__RUN002_EVIDENCE_PY__\n",
        template, re.DOTALL,
    )
    if evidence_match is None:
        fail("embedded evidence builder is absent")
    evidence_code = evidence_match.group(1)
    compile(evidence_code, "remote-evidence-builder", "exec")
    fallback_match = re.search(
        rb"<<'__RUN002_FALLBACK_EVIDENCE_PY__'\n(.*?)\n__RUN002_FALLBACK_EVIDENCE_PY__\n",
        template, re.DOTALL,
    )
    if fallback_match is None:
        fail("embedded fallback evidence builder is absent")
    fallback_code = fallback_match.group(1)
    compile(fallback_code, "remote-fallback-evidence-builder", "exec")
    with tempfile.TemporaryDirectory(prefix="run002-science-harness-") as temp_s:
        temp = Path(temp_s); root = temp / "root"; scratch = temp / "scratch"; claim = temp / "claim"
        campaign = root / "results" / "m4-v2-run-002"; (campaign / "logs").mkdir(parents=True)
        scratch.mkdir(); claim.mkdir()
        (campaign / "logs" / "failure.log").write_bytes(b"synthetic failure\n")
        (scratch / "wrapper-combined.log").write_bytes(b"wrapper failed\n")
        (scratch / "wrapper-status.txt").write_bytes(b"wrapper_exit_status=2\n")
        (claim / "claim.txt").write_bytes(b"synthetic claim\n")
        archive_path = temp / "evidence.tar.gz"
        argv = [
            sys.executable, "-I", "-B", "-", str(root), str(scratch), str(claim),
            str(archive_path), "2", "0", "2026-09-03T00:00:00Z",
            "2026-09-03T00:00:01Z", "2026-09-03T00:00:02Z", "a" * 64, "a" * 64,
            "0cd4f62da6f207b18277af65913c65fb2d396487", "e" * 40,
            "a18a3485c14223382222d5ec99113ce6c3ba4ae4",
            "dcddfd803a2a4a79b2e5f34eba4057dc243fb36f", "3715914",
            "4732de605fbab2833b1f503f05803117d472f627b481900d4853106f93ad9c57",
        ]
        completed = subprocess.run(
            argv, input=evidence_code, stdout=subprocess.PIPE, stderr=subprocess.PIPE, check=False,
        )
        if completed.returncode != 0 or completed.stdout or completed.stderr:
            fail(f"synthetic evidence builder failed: rc={completed.returncode} stderr={completed.stderr!r}")
        inspect_archive(archive_path)
        fallback_path = temp / "fallback.tar.gz"
        fallback_argv = [
            sys.executable, "-I", "-B", "-", str(root), str(scratch), str(claim),
            str(fallback_path), "2", "99", "2026-09-03T00:00:00Z",
            "2026-09-03T00:00:01Z", "2026-09-03T00:00:02Z", "a" * 64,
            "unavailable", "1",
        ]
        completed = subprocess.run(
            fallback_argv, input=fallback_code, stdout=subprocess.PIPE,
            stderr=subprocess.PIPE, check=False,
        )
        if completed.returncode != 0 or completed.stdout or completed.stderr:
            fail(f"synthetic fallback builder failed: rc={completed.returncode} stderr={completed.stderr!r}")
        inspect_archive(fallback_path, fallback=True)

    required_counts = {
        b"/usr/bin/git clone --no-checkout --no-local": 1,
        b"WRAPPER_INVOCATIONS='1'": 1,
        b'/usr/bin/bash --noprofile --norc "${ROOT}/${WRAPPER_REL}"': 1,
        b"RUN002_EVIDENCE_BEGIN": 1,
        b"RUN002_EVIDENCE_END": 1,
        b"RUN002_TRANSPORT_COMPLETE": 1,
        b"retry_performed": 2,
        b"full_campaign_preserved_remote": 2,
        b"assert_absent \"${CLAIM}\"": 1,
    }
    for token, count in required_counts.items():
        require_count(template, token, count)
    first_write = template.index(b'/usr/bin/mkdir -m 700 -- "${PACKAGE}"')
    old_state = template.index(b'OLD_STATE_BEFORE="$(state_digest')
    pre_census = template.index(b'PRE_CENSUS="$(process_census)"')
    clone = template.index(b"/usr/bin/git clone --no-checkout --no-local")
    wrapper = template.index(b'/usr/bin/bash --noprofile --norc "${ROOT}/${WRAPPER_REL}"')
    archive = template.index(b"# Build a curated, failure-safe terminal evidence archive")
    terminal = template.index(b"RUN002_TRANSPORT_COMPLETE")
    if not (old_state < pre_census < first_write < clone < wrapper < archive < terminal):
        fail("remote transition chronology differs")
    text = template.decode("ascii")
    for command in ("ssh", "scp", "curl", "wget"):
        if re.search(rf"(?m)^[ \t]*(?:/usr/bin/)?{command}(?:[ \t]|$)", text):
            fail(f"forbidden nested transport command present: {command}")
    if re.search(r"(?mi)^[ \t]*while[ \t]+true[ \t]*;?[ \t]*do", text) or "for attempt in" in text.lower():
        fail("retry-loop token is present")
    print(
        "RUN002_SCIENCE_TRANSPORT_HARNESS_PASS "
        f"template={len(template)}:{digest(template)} "
        f"materialized={len(materialized)}:{digest(materialized)} "
        f"bundle={len(bundle)}:{digest(bundle)} embedded_exact=true reverse_exact=true "
        "bash_n=true synthetic_evidence=true synthetic_fallback=true one_wrapper=true network_used=false"
    )


if __name__ == "__main__":
    main()
