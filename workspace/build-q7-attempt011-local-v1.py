#!/usr/bin/env python3
"""Create and freeze the local, no-network Q7 attempt-011 transport."""

from __future__ import annotations

import hashlib
import importlib.util
import io
import json
import os
import stat
import subprocess
import sys
import tarfile
from pathlib import Path


ROOT = Path(__file__).resolve().parent
OLD_IP = "16.171.34.189"
NEW_IP = "13.60.31.131"
PRIVATE_IP = "172.31.47.234"
HOST_KEY = "AAAAC3NzaC1lZDI1NTE5AAAAIJ5bcSVyYxaHP6WHqCk8mph+QzwZPh+N1j5HBSYHIzk5"
HOST_KEY_FINGERPRINT = "SHA256:OpC7SsbadtZ2PyaIADFzjbuw8aOFs/GmfqCpVbI1BDA"

OLD_DATE_PY = r"2026-08-(?:1[7-9]|2[0-9]|3[01])"
NEW_DATE_PY = r"2026-09-0[2-4]"
OLD_DATE_ERE = r"2026-08-(1[7-9]|2[0-9]|3[01])"
NEW_DATE_ERE = r"2026-09-0[2-4]"

QUALIFIER = "m4-run002-q7-qualify-4082134d8c6b-attempt-011-v4.sh"
REMOTE_BUILDER = "m4-run002-q7-build-4082134d8c6b-v4.py"
PACKAGE_BUILDER = "q7-attempt011-build-package-v1.py"
PACKAGE_TAR = "wafer-qeq-m4-q7-package-4082134d8c6b-attempt-011.tar"
TEMPLATE = "q7-attempt011-one-connection-driver-v1.template.sh"
KNOWN_HOSTS = "q7-attempt011-known-hosts-v1"
CONTROLLER = "q7-attempt011-materialize-launch-v1.ps1"
MATERIALIZED = "q7-attempt011-one-connection-driver-v1.materialized-v1.sh"
HARNESS = "q7-attempt011-one-connection-transport-v1.local-harness.ps1"
CLOSURE = "m4_run002_q7_attempt010_expired_endpoint_drift_closure_v1.json"
CLOSURE_VERIFIER = "verify_m4_run002_q7_attempt010_expired_endpoint_drift_closure.py"

TARGETS = (
    QUALIFIER,
    REMOTE_BUILDER,
    PACKAGE_BUILDER,
    PACKAGE_TAR,
    TEMPLATE,
    KNOWN_HOSTS,
    CONTROLLER,
    MATERIALIZED,
    HARNESS,
    CLOSURE,
    CLOSURE_VERIFIER,
)

ATTEMPT010_IDENTITIES = {
    "q7-attempt010-build-package-v1.py": (19390, "d4731a0379ef36ee31822a53fd7a3effa3539917d4dc9717ef14e59675935577"),
    "q7-attempt010-known-hosts-v1": (95, "54a143596ae5edb071e560ae007781fe9618273be6a7c893f8159adb5412cebd"),
    "q7-attempt010-materialize-launch-v1.ps1": (82093, "07306b8949b7da376a04c2ef2de00973b29949a4c85c310975c7888896d28242"),
    "q7-attempt010-one-connection-driver-v1.template.sh": (150826, "9b088df714d34c4bf9ab6814921af4ad3680514b757c6d162c5324ea0dd6a460"),
    "q7-attempt010-one-connection-driver-v1.materialized-v1.sh": (994599, "a2a617deacb8f020feb9e74603b1b17ee4a0f65642c1d397c657f84a9dbbba8f"),
    "q7-attempt010-one-connection-transport-v1.local-harness.ps1": (72910, "952f19e503e022d50678a76e49934492601d9a75dd667fb0d4a991de726f43db"),
    "m4-run002-q7-qualify-4082134d8c6b-attempt-010-v3.sh": (198025, "bcb9549b087d45aca8b00e57e794f69af071031d2735cc68bbd06aaa91425098"),
    "wafer-qeq-m4-q7-package-4082134d8c6b-attempt-010.tar": (624640, "45fcf9611c40269837746d582a25dca54e73c434167599054520e68217a164ff"),
}


def sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def read_exact(name: str, expected: tuple[int, str] | None = None) -> bytes:
    path = ROOT / name
    data = path.read_bytes()
    if expected and (len(data), sha256(data)) != expected:
        raise SystemExit(f"SOURCE_IDENTITY_ERROR: {name}")
    if b"\r" in data and path.suffix in {".py", ".ps1", ".sh", ".json"}:
        raise SystemExit(f"SOURCE_NOT_LF_ONLY: {name}")
    return data


def replace_exact(text: str, old: str, new: str, count: int | None = None) -> str:
    observed = text.count(old)
    if observed == 0 or (count is not None and observed != count):
        raise SystemExit(f"REPLACEMENT_CARDINALITY_ERROR: {old!r} observed={observed} expected={count}")
    return text.replace(old, new)


def active_transform(text: str, *, endpoint: bool = False) -> str:
    text = text.replace(
        "m4-run002-q7-qualify-4082134d8c6b-attempt-010-v3.sh", QUALIFIER
    )
    text = text.replace("m4-run002-q7-build-4082134d8c6b-v3.py", REMOTE_BUILDER)
    text = text.replace("ATTEMPT010", "ATTEMPT011")
    text = text.replace("Attempt-010", "Attempt-011")
    text = text.replace("attempt-010", "attempt-011")
    text = text.replace("attempt010", "attempt011")
    text = text.replace(OLD_DATE_PY, NEW_DATE_PY)
    text = text.replace(OLD_DATE_ERE, NEW_DATE_ERE)
    if endpoint:
        text = text.replace(OLD_IP, NEW_IP)
    return text


def canonical_json(value: object) -> bytes:
    return (json.dumps(value, sort_keys=True, indent=2, ensure_ascii=True) + "\n").encode("ascii")


def build_closure() -> bytes:
    artifacts = {}
    for name, identity in ATTEMPT010_IDENTITIES.items():
        data = read_exact(name, identity)
        attrs = getattr((ROOT / name).stat(), "st_file_attributes", 0)
        if not attrs & stat.FILE_ATTRIBUTE_READONLY:
            raise SystemExit(f"ATTEMPT010_NOT_READONLY: {name}")
        artifacts[name] = {
            "bytes": len(data),
            "path": name,
            "read_only": True,
            "sha256": sha256(data),
        }
    remote_paths = [
        "/home/ubuntu/wafer-qeq-m4-q7-package-4082134d8c6b-attempt-010",
        "/home/ubuntu/wafer-qeq-m4-g12-4082134d8c6b-q7-attempt-010",
        "/home/ubuntu/wafer-qeq-m4-g12-4082134d8c6b-q7-attempt-010-scratch",
        "/home/ubuntu/wafer-qeq-m4-g12-4082134d8c6b-q7-attempt-010/results/m4-run002-q7-preactivation-4082134d8c6b-attempt-010",
        "/home/ubuntu/wafer-qeq-m4-g12-4082134d8c6b-q7-attempt-010/provenance/qualifications/m4_sparse_multicast_run002_preactivation_v7.json",
        "/home/ubuntu/wafer-qeq-m4-g12-4082134d8c6b-q7-attempt-010/results/m4-v2-run-002",
        "/home/ubuntu/waferqeq-q7-unbound-control-4082134d8c6b-attempt-010.txt",
    ]
    return canonical_json({
        "authority": {
            "compile_authorized": False,
            "fabric_simulator_execution_authorized": False,
            "network_connection_authorized_while_constructing_closure": False,
            "physical_wse3_execution_authorized": False,
            "retained_timing_authorized": False,
        },
        "attempt": 10,
        "claim_boundary": (
            "Local transport closure only: attempt-010 was materialized but never launched; "
            "no remote state, qualification, compile, simulator/runtime, timing, chemistry, "
            "performance, or physical-WSE result is claimed."
        ),
        "endpoint_transition": {
            "new_public_ipv4": NEW_IP,
            "old_public_ipv4": OLD_IP,
            "private_ipv4": PRIVATE_IP,
            "source": "user-reported EC2 console values",
        },
        "frozen_attempt010_artifacts": artifacts,
        "host_key": {
            "algorithm": "ssh-ed25519",
            "base64": HOST_KEY,
            "fingerprint_sha256": HOST_KEY_FINGERPRINT,
            "reuse_basis": "previously authenticated host public key; no new network probe was made",
        },
        "network_activity": {
            "attempt010_ssh_connections": 0,
            "closure_construction_connections": 0,
        },
        "remote_namespace_contract": {
            "assert_absent_in_replacement_transport": True,
            "expected_absent_before_attempt011": True,
            "paths": remote_paths,
        },
        "schema": "waferqeq.m4-run002-q7-attempt010-expired-endpoint-drift-closure.v1",
        "status": "sealed-expired-unlaunched-endpoint-drift",
        "time_window": {
            "attempt010_expired_utc": "2026-08-31T23:59:59Z",
            "attempt011_end_utc": "2026-09-04T23:59:59Z",
            "attempt011_start_utc": "2026-09-02T00:00:00Z",
            "closure_date_utc": "2026-09-02",
        },
        "version": 1,
    })


def build_closure_verifier(closure: bytes) -> tuple[bytes, bytes]:
    result = {
        "closure_bytes": len(closure),
        "closure_sha256": sha256(closure),
        "network_connection_performed": False,
        "schema": "waferqeq.m4-run002-q7-attempt010-expired-endpoint-drift-closure-verification.v1",
        "status": "verified-sealed-expired-unlaunched-endpoint-drift",
        "version": 1,
    }
    result_bytes = (json.dumps(result, sort_keys=True, separators=(",", ":")) + "\n").encode("ascii")
    source = r'''#!/usr/bin/env python3
"""Verify the frozen attempt-010 endpoint-drift/expiration closure."""
from __future__ import annotations
import argparse
import hashlib
import json
from pathlib import Path

EXPECTED_BYTES = __EXPECTED_BYTES__
EXPECTED_SHA256 = "__EXPECTED_SHA256__"
EXPECTED_RESULT = __EXPECTED_RESULT__

def canonical(value: object) -> bytes:
    return (json.dumps(value, sort_keys=True, indent=2, ensure_ascii=True) + "\n").encode("ascii")

def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--closure", type=Path, required=True)
    args = parser.parse_args()
    data = args.closure.read_bytes()
    if len(data) != EXPECTED_BYTES or hashlib.sha256(data).hexdigest() != EXPECTED_SHA256:
        raise SystemExit("attempt-010 closure identity differs")
    if b"\r" in data or b"\0" in data or not data.endswith(b"\n"):
        raise SystemExit("attempt-010 closure encoding differs")
    record = json.loads(data.decode("ascii"))
    if canonical(record) != data:
        raise SystemExit("attempt-010 closure is not canonical")
    if record.get("status") != "sealed-expired-unlaunched-endpoint-drift":
        raise SystemExit("attempt-010 closure status differs")
    if record.get("network_activity") != {"attempt010_ssh_connections": 0, "closure_construction_connections": 0}:
        raise SystemExit("attempt-010 network boundary differs")
    if record.get("remote_namespace_contract", {}).get("assert_absent_in_replacement_transport") is not True:
        raise SystemExit("attempt-010 replacement assertion contract differs")
    print(EXPECTED_RESULT)

if __name__ == "__main__":
    main()
'''
    source = source.replace("__EXPECTED_BYTES__", str(len(closure)))
    source = source.replace("__EXPECTED_SHA256__", sha256(closure))
    source = source.replace("__EXPECTED_RESULT__", repr(result_bytes.decode("ascii").rstrip("\n")))
    return source.encode("ascii"), result_bytes


def add_package_members(text: str, closure: bytes, verifier: bytes) -> str:
    insertion = f'''    Member(
        Path("{CLOSURE}"),
        "{CLOSURE}",
        {len(closure):_},
        "{sha256(closure)}",
    ),
    Member(
        Path("{CLOSURE_VERIFIER}"),
        "{CLOSURE_VERIFIER}",
        {len(verifier):_},
        "{sha256(verifier)}",
    ),
'''
    needle = ")\n\n\ndef fail(message: str) -> None:"
    text = replace_exact(text, needle, insertion + ")\n\n\ndef fail(message: str) -> None:", 1)
    text = text.replace("sixteen-member", "eighteen-member")
    text = text.replace("!= 16", "!= 18")
    text = text.replace("exactly sixteen unique", "exactly eighteen unique")
    text = text.replace("members=16", "members=18")
    text = text.replace("physical_header_count != 18", "physical_header_count != 20")
    text = text.replace("differs from eighteen", "differs from twenty")
    return text


def render_tar(payloads: list[tuple[str, bytes]]) -> bytes:
    output = io.BytesIO()
    with tarfile.open(fileobj=output, mode="w:", format=tarfile.GNU_FORMAT) as archive:
        for name, payload in payloads:
            header = tarfile.TarInfo(name)
            header.size = len(payload)
            header.mode = 0o400
            header.uid = 0
            header.gid = 0
            header.uname = ""
            header.gname = ""
            header.mtime = 0
            header.type = tarfile.REGTYPE
            archive.addfile(header, io.BytesIO(payload))
    return output.getvalue()


def insert_inventory_member(text: str) -> str:
    old = (
        "m4_run002_q7_attempt009_prior_attempt007_post_builder_record_"
        "canonicalization_failure_closure_v1.json\\nverify_m4_run002_q4_attempt002"
    )
    new = (
        "m4_run002_q7_attempt009_prior_attempt007_post_builder_record_"
        f"canonicalization_failure_closure_v1.json\\n{CLOSURE}\\nverify_m4_run002_q4_attempt002"
    )
    text = replace_exact(text, old, new)
    old = (
        "verify_m4_run002_q7_attempt009_prior_attempt007_post_builder_record_"
        "canonicalization_failure_closure.py'"
    )
    new = old[:-1] + f"\\n{CLOSURE_VERIFIER}'"
    return replace_exact(text, old, new)


def closure_constants(prefix: str, closure: bytes, verifier: bytes) -> str:
    return (
        f"readonly ATTEMPT010_EXPIRATION_CLOSURE=\"${{{prefix}}}/{CLOSURE}\"\n"
        f"readonly ATTEMPT010_EXPIRATION_VERIFIER=\"${{{prefix}}}/{CLOSURE_VERIFIER}\"\n"
    )


def absence_constants() -> str:
    return '''readonly EXPIRED_ATTEMPT010_PACKAGE='/home/ubuntu/wafer-qeq-m4-q7-package-4082134d8c6b-attempt-010'
readonly EXPIRED_ATTEMPT010_ROOT='/home/ubuntu/wafer-qeq-m4-g12-4082134d8c6b-q7-attempt-010'
readonly EXPIRED_ATTEMPT010_SCRATCH='/home/ubuntu/wafer-qeq-m4-g12-4082134d8c6b-q7-attempt-010-scratch'
readonly EXPIRED_ATTEMPT010_EVIDENCE="${EXPIRED_ATTEMPT010_ROOT}/results/m4-run002-q7-preactivation-4082134d8c6b-attempt-010"
readonly EXPIRED_ATTEMPT010_UNBOUND='/home/ubuntu/waferqeq-q7-unbound-control-4082134d8c6b-attempt-010.txt'
readonly EXPIRED_ATTEMPT010_Q7="${EXPIRED_ATTEMPT010_ROOT}/${Q4_REL}"
readonly EXPIRED_ATTEMPT010_RUN002_RESULTS="${EXPIRED_ATTEMPT010_ROOT}/results/m4-v2-run-002"
'''


def absence_functions() -> str:
    return '''expired_attempt010_absence_digest() {
  local path
  {
    for path in \
      "${EXPIRED_ATTEMPT010_PACKAGE}" "${EXPIRED_ATTEMPT010_ROOT}" \
      "${EXPIRED_ATTEMPT010_EVIDENCE}" "${EXPIRED_ATTEMPT010_SCRATCH}" \
      "${EXPIRED_ATTEMPT010_UNBOUND}" "${EXPIRED_ATTEMPT010_Q7}" \
      "${EXPIRED_ATTEMPT010_RUN002_RESULTS}"; do
      /usr/bin/printf 'absent|%s|%s\n' \
        "$([[ ! -e "${path}" && ! -L "${path}" ]] && /usr/bin/printf true || /usr/bin/printf false)" \
        "${path}"
    done
  } | /usr/bin/sha256sum | /usr/bin/awk '{print $1}'
}

verify_expired_attempt010_absences() {
  local path
  for path in \
    "${EXPIRED_ATTEMPT010_PACKAGE}" "${EXPIRED_ATTEMPT010_ROOT}" \
    "${EXPIRED_ATTEMPT010_EVIDENCE}" "${EXPIRED_ATTEMPT010_SCRATCH}" \
    "${EXPIRED_ATTEMPT010_UNBOUND}" "${EXPIRED_ATTEMPT010_Q7}" \
    "${EXPIRED_ATTEMPT010_RUN002_RESULTS}"; do
    assert_absent "${path}"
  done
}

'''


def inject_transport_contract(text: str, closure: bytes, verifier: bytes, *, qualifier: bool) -> str:
    if qualifier:
        anchor = 'readonly ATTEMPT009_PACKAGE_VERIFIER="${PACKAGE}/verify_m4_run002_q7_attempt009_prior_attempt007_post_builder_record_canonicalization_failure_closure.py"\n'
        text = replace_exact(text, anchor, anchor + closure_constants("PACKAGE", closure, verifier), 1)
        anchor = "readonly FAILED_ATTEMPT009_UNBOUND_CONTROL='/home/ubuntu/waferqeq-q7-unbound-control-4082134d8c6b-attempt-009.txt'\n"
    else:
        anchor = 'readonly ATTEMPT009_VERIFIER="${PACKAGE}/verify_m4_run002_q7_attempt009_prior_attempt007_post_builder_record_canonicalization_failure_closure.py"\n'
        text = replace_exact(text, anchor, anchor + closure_constants("PACKAGE", closure, verifier), 1)
        anchor = 'readonly FAILED_ATTEMPT009_RUN002_RESULTS="${FAILED_ATTEMPT009_ROOT}/results/m4-v2-run-002"\n'
    text = replace_exact(text, anchor, anchor + absence_constants(), 1)
    text = insert_inventory_member(text)
    text = text.replace("exact sixteen-file contract", "exact eighteen-file contract")
    text = text.replace("exactly sixteen regular files", "exactly eighteen regular files")
    text = text.replace("== '16'", "== '18'")
    verify_anchor = (
        'verify_file "${ATTEMPT009_PACKAGE_VERIFIER}" 29497 '
        "'6b3e8568bf16e8515248d6dd1e393a8bfe5b440db58bc7e4d4ce334c1272db87'"
        if qualifier else
        'assert_file "${ATTEMPT009_VERIFIER}" 400 29497 \\\n+    6b3e8568bf16e8515248d6dd1e393a8bfe5b440db58bc7e4d4ce334c1272db87'
    )
    if qualifier:
        extra = (
            verify_anchor + f'\nverify_file "${{ATTEMPT010_EXPIRATION_CLOSURE}}" {len(closure)} \'{sha256(closure)}\''
            f'\nverify_file "${{ATTEMPT010_EXPIRATION_VERIFIER}}" {len(verifier)} \'{sha256(verifier)}\''
        )
    else:
        extra = (
            verify_anchor + f'\n  assert_file "${{ATTEMPT010_EXPIRATION_CLOSURE}}" 400 {len(closure)} \\\n+    {sha256(closure)}'
            f'\n  assert_file "${{ATTEMPT010_EXPIRATION_VERIFIER}}" 400 {len(verifier)} \\\n+    {sha256(verifier)}'
        )
    text = replace_exact(text, verify_anchor, extra)
    fn_anchor = "failed_attempt009_absence_digest() {"
    start = text.index(fn_anchor)
    next_fn = text.index("\n}\n", start) + 3
    text = text[:next_fn] + "\n" + absence_functions() + text[next_fn:]
    # Bind absence checks into every existing active-namespace absence pass.
    if qualifier:
        first = "FAILED_ATTEMPT009_ABSENCE_BEFORE=\"$(failed_attempt009_absence_digest)\""
        check = (
            "verify_expired_attempt010_absences\n"
            "EXPIRED_ATTEMPT010_ABSENCE_BEFORE=\"$(expired_attempt010_absence_digest)\"\n"
            "readonly EXPIRED_ATTEMPT010_ABSENCE_BEFORE\n"
            "[[ \"${EXPIRED_ATTEMPT010_ABSENCE_BEFORE}\" =~ ^[0-9a-f]{64}$ ]] \\\n+  || die 'Expired attempt-010 absence digest is malformed.'\n"
        )
        text = replace_exact(text, first, check + first, 1)
        final = "FAILED_ATTEMPT009_ABSENCE_AFTER=\"$(failed_attempt009_absence_digest)\""
        check_after = (
            "verify_expired_attempt010_absences\n"
            "EXPIRED_ATTEMPT010_ABSENCE_AFTER=\"$(expired_attempt010_absence_digest)\"\n"
            "readonly EXPIRED_ATTEMPT010_ABSENCE_AFTER\n"
            "[[ \"${EXPIRED_ATTEMPT010_ABSENCE_AFTER}\" == \"${EXPIRED_ATTEMPT010_ABSENCE_BEFORE}\" ]] \\\n+  || die 'Expired attempt-010 namespace absences changed during attempt-011.'\n"
        )
        text = replace_exact(text, final, check_after + final, 1)
    else:
        anchor = "FAILED_ATTEMPT009_ABSENCE_BEFORE=\"$(failed_attempt009_absence_digest)\" \\\n+  || die 'could not hash failed attempt-009 namespace absences before attempt-011'"
        check = (
            "verify_expired_attempt010_absences\n"
            "EXPIRED_ATTEMPT010_ABSENCE_BEFORE=\"$(expired_attempt010_absence_digest)\" \\\n+  || die 'could not hash expired attempt-010 namespace absences before attempt-011'\n"
            "readonly EXPIRED_ATTEMPT010_ABSENCE_BEFORE\n"
            "[[ \"${EXPIRED_ATTEMPT010_ABSENCE_BEFORE}\" =~ ^[0-9a-f]{64}$ ]] \\\n+  || die 'expired attempt-010 absence digest is malformed'\n"
        )
        text = replace_exact(text, anchor, check + anchor, 1)
        anchor = "verify_failed_attempt009_absences\nFAILED_ATTEMPT009_ABSENCE_AFTER="
        check = (
            "verify_failed_attempt009_absences\n"
            "verify_expired_attempt010_absences\n"
            "EXPIRED_ATTEMPT010_ABSENCE_AFTER=\"$(expired_attempt010_absence_digest)\" \\\n+  || die 'could not hash expired attempt-010 namespace absences after attempt-011'\n"
            "readonly EXPIRED_ATTEMPT010_ABSENCE_AFTER\n"
            "[[ \"${EXPIRED_ATTEMPT010_ABSENCE_AFTER}\" == \"${EXPIRED_ATTEMPT010_ABSENCE_BEFORE}\" ]] \\\n+  || die 'expired attempt-010 namespace absences changed during attempt-011'\n"
            "FAILED_ATTEMPT009_ABSENCE_AFTER="
        )
        text = replace_exact(text, anchor, check, 1)
        text = replace_exact(
            text,
            "  verify_failed_attempt009_absences\n  verify_superseded_absences",
            "  verify_failed_attempt009_absences\n  verify_expired_attempt010_absences\n  verify_superseded_absences",
            1,
        )
    return text


def publish(name: str, data: bytes) -> None:
    path = ROOT / name
    if path.exists() or path.is_symlink():
        raise SystemExit(f"NO_CLOBBER_COLLISION: {name}")
    flags = os.O_WRONLY | os.O_CREAT | os.O_EXCL
    if hasattr(os, "O_BINARY"):
        flags |= os.O_BINARY
    fd = os.open(path, flags, 0o400)
    with os.fdopen(fd, "wb") as handle:
        handle.write(data)
        handle.flush()
        os.fsync(handle.fileno())
    os.chmod(path, stat.S_IREAD)
    if path.read_bytes() != data:
        raise SystemExit(f"PUBLISH_REHASH_ERROR: {name}")


def main() -> None:
    collisions = [name for name in TARGETS if (ROOT / name).exists() or (ROOT / name).is_symlink()]
    if collisions:
        raise SystemExit("NO_CLOBBER_COLLISIONS: " + ", ".join(collisions))

    closure = build_closure()
    verifier, verifier_result = build_closure_verifier(closure)

    remote_builder = active_transform(read_exact("m4-run002-q7-build-4082134d8c6b-v3.py").decode("ascii"))
    remote_builder = remote_builder.replace('{"attempt": 10, "series": "q7"}', '{"attempt": 11, "series": "q7"}')
    remote_builder_bytes = remote_builder.encode("ascii")

    qualifier = active_transform(read_exact("m4-run002-q7-qualify-4082134d8c6b-attempt-010-v3.sh").decode("ascii"))
    qualifier = qualifier.replace(
        "readonly EXPECTED_BUILDER_SHA256='4444380431860378554146b0875a1cef161edc7a17e7a3c16fa354f88a2bfdee'",
        f"readonly EXPECTED_BUILDER_SHA256='{sha256(remote_builder_bytes)}'",
    ).replace(
        "readonly EXPECTED_BUILDER_BYTES='113871'",
        f"readonly EXPECTED_BUILDER_BYTES='{len(remote_builder_bytes)}'",
    )
    qualifier = inject_transport_contract(qualifier, closure, verifier, qualifier=True)
    qualifier_bytes = qualifier.encode("ascii")

    # Reuse the exact old member ordering, replacing only the active qualifier/builder,
    # then append the attempt-010 closure pair.
    spec = importlib.util.spec_from_file_location("attempt010_package_builder", ROOT / "q7-attempt010-build-package-v1.py")
    if spec is None or spec.loader is None:
        raise SystemExit("could not load attempt-010 package builder")
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    payloads: list[tuple[str, bytes]] = []
    for member in module.MEMBERS:
        if member.archive_name.startswith("m4-run002-q7-qualify-4082134d8c6b-attempt-010"):
            payloads.append((QUALIFIER, qualifier_bytes))
        elif member.archive_name == "m4-run002-q7-build-4082134d8c6b-v3.py":
            payloads.append((REMOTE_BUILDER, remote_builder_bytes))
        else:
            payloads.append((member.archive_name, (ROOT / member.source).read_bytes()))
    payloads.extend(((CLOSURE, closure), (CLOSURE_VERIFIER, verifier)))
    package_tar = render_tar(payloads)

    package_builder = active_transform(read_exact("q7-attempt010-build-package-v1.py").decode("ascii"))
    package_builder = package_builder.replace("QUALIFIER_BYTES = 198_025", f"QUALIFIER_BYTES = {len(qualifier_bytes):_}")
    package_builder = package_builder.replace(
        'QUALIFIER_SHA256 = "bcb9549b087d45aca8b00e57e794f69af071031d2735cc68bbd06aaa91425098"',
        f'QUALIFIER_SHA256 = "{sha256(qualifier_bytes)}"',
    )
    package_builder = add_package_members(package_builder, closure, verifier)
    package_builder = package_builder.replace("EXPECTED_ARCHIVE_BYTES = 624_640", f"EXPECTED_ARCHIVE_BYTES = {len(package_tar):_}")
    package_builder = package_builder.replace(
        '"45fcf9611c40269837746d582a25dca54e73c434167599054520e68217a164ff"',
        f'"{sha256(package_tar)}"',
    )
    package_builder_bytes = package_builder.encode("ascii")

    template = active_transform(read_exact("q7-attempt010-one-connection-driver-v1.template.sh").decode("ascii"), endpoint=True)
    template = template.replace('"qualification_namespace":{"attempt":10,"series":"q7"}', '"qualification_namespace":{"attempt":11,"series":"q7"}')
    template = template.replace('namespace.get("attempt") != 10', 'namespace.get("attempt") != 11')
    template = template.replace("readonly PACKAGE_TAR_BYTES='624640'", f"readonly PACKAGE_TAR_BYTES='{len(package_tar)}'")
    template = template.replace(
        "readonly PACKAGE_TAR_SHA256='45fcf9611c40269837746d582a25dca54e73c434167599054520e68217a164ff'",
        f"readonly PACKAGE_TAR_SHA256='{sha256(package_tar)}'",
    )
    template = template.replace("assert_file \"${QUALIFIER}\" 400 198025", f"assert_file \"${{QUALIFIER}}\" 400 {len(qualifier_bytes)}")
    template = template.replace("bcb9549b087d45aca8b00e57e794f69af071031d2735cc68bbd06aaa91425098", sha256(qualifier_bytes))
    template = template.replace("113871", str(len(remote_builder_bytes)))
    template = template.replace("4444380431860378554146b0875a1cef161edc7a17e7a3c16fa354f88a2bfdee", sha256(remote_builder_bytes))
    template = inject_transport_contract(template, closure, verifier, qualifier=False)
    template_bytes = template.encode("ascii")
    known_hosts = f"{NEW_IP} ssh-ed25519 {HOST_KEY}\n".encode("ascii")
    marker = b"__Q7_G12_ATTEMPT011_PACKAGE_TAR_PAYLOAD__"
    if template_bytes.count(marker) != 1:
        raise SystemExit("template package marker cardinality differs")
    import base64
    flat = base64.b64encode(package_tar)
    wrapped = b"\n".join(flat[i:i+76] for i in range(0, len(flat), 76))
    materialized = template_bytes.replace(marker, wrapped)

    controller = active_transform(read_exact("q7-attempt010-materialize-launch-v1.ps1").decode("ascii"), endpoint=True)
    controller = controller.replace("-ne 10L", "-ne 11L")
    replacements = {
        "$TemplateBytesExpected = 150826L": f"$TemplateBytesExpected = {len(template_bytes)}L",
        "$TemplateSha256Expected = '9b088df714d34c4bf9ab6814921af4ad3680514b757c6d162c5324ea0dd6a460'": f"$TemplateSha256Expected = '{sha256(template_bytes)}'",
        "$PackageTarBytesExpected = 624640L": f"$PackageTarBytesExpected = {len(package_tar)}L",
        "$PackageTarSha256Expected = '45fcf9611c40269837746d582a25dca54e73c434167599054520e68217a164ff'": f"$PackageTarSha256Expected = '{sha256(package_tar)}'",
        "$KnownHostsBytesExpected = 95L": f"$KnownHostsBytesExpected = {len(known_hosts)}L",
        "$KnownHostsSha256Expected = '54a143596ae5edb071e560ae007781fe9618273be6a7c893f8159adb5412cebd'": f"$KnownHostsSha256Expected = '{sha256(known_hosts)}'",
        "$MaterializedBytesExpected = 994599L": f"$MaterializedBytesExpected = {len(materialized)}L",
        "$MaterializedSha256Expected = 'a2a617deacb8f020feb9e74603b1b17ee4a0f65642c1d397c657f84a9dbbba8f'": f"$MaterializedSha256Expected = '{sha256(materialized)}'",
    }
    for old, new in replacements.items():
        controller = replace_exact(controller, old, new, 1)
    controller_bytes = controller.encode("ascii")

    harness = active_transform(read_exact("q7-attempt010-one-connection-transport-v1.local-harness.ps1").decode("ascii"), endpoint=True)
    harness = harness.replace("2026-08-19T", "2026-09-02T")
    harness = harness.replace('"attempt":10', '"attempt":11')
    harness = harness.replace("$ControllerBytesExpected = 82093L", f"$ControllerBytesExpected = {len(controller_bytes)}L")
    harness = harness.replace(
        "$ControllerSha256Expected = '07306b8949b7da376a04c2ef2de00973b29949a4c85c310975c7888896d28242'",
        f"$ControllerSha256Expected = '{sha256(controller_bytes)}'",
    )
    harness = harness.replace("$knownHostsBytesBefore.LongLength -ne 95L", f"$knownHostsBytesBefore.LongLength -ne {len(known_hosts)}L")
    harness = harness.replace("$KnownHostsBytesExpected = 95L", f"$KnownHostsBytesExpected = {len(known_hosts)}L")
    harness = harness.replace("54a143596ae5edb071e560ae007781fe9618273be6a7c893f8159adb5412cebd", sha256(known_hosts))
    harness = harness.replace("$inMemoryMaterialized.LongLength -ne 994599L", f"$inMemoryMaterialized.LongLength -ne {len(materialized)}L")
    harness = harness.replace("a2a617deacb8f020feb9e74603b1b17ee4a0f65642c1d397c657f84a9dbbba8f", sha256(materialized))
    harness_bytes = harness.encode("ascii")

    for name, data in (
        (CLOSURE, closure),
        (CLOSURE_VERIFIER, verifier),
        (REMOTE_BUILDER, remote_builder_bytes),
        (QUALIFIER, qualifier_bytes),
        (PACKAGE_BUILDER, package_builder_bytes),
        (PACKAGE_TAR, package_tar),
        (TEMPLATE, template_bytes),
        (KNOWN_HOSTS, known_hosts),
        (CONTROLLER, controller_bytes),
        (HARNESS, harness_bytes),
    ):
        publish(name, data)

    verifier_run = subprocess.run(
        [sys.executable, "-I", "-B", str(ROOT / CLOSURE_VERIFIER), "--closure", str(ROOT / CLOSURE)],
        cwd=ROOT, check=True, capture_output=True,
    )
    if verifier_run.stdout != verifier_result or verifier_run.stderr:
        raise SystemExit("closure verifier output differs")

    print("ATTEMPT011_LOCAL_BUILD_COMPLETE")
    for name in TARGETS:
        path = ROOT / name
        if path.exists():
            data = path.read_bytes()
            print(f"{name}\t{len(data)}\t{sha256(data)}")
    print("SSH_EXECUTED=false")


if __name__ == "__main__":
    main()
