#!/usr/bin/env python3
"""Fail-closed local scaffold for the G14 Attempt012 one-connection transport.

This file performs offline custody checks only.  It never imports a networking
library, never starts a process, and deliberately cannot emit transport files
until the independently audited Attempt012 core identities are filled into the
``ATTEMPT012_CORE`` block and the final renderer replaces this scaffold.

The final renderer's remote chronology is fixed here as a review contract:

1. authenticate the endpoint, host identity, preserved historical state, the
   exact 17-member G14 Attempt011 package, and six Attempt011 downstream
   absences;
2. repeat those checks immediately before the first Attempt012 write;
3. reverse-decode the embedded final Attempt012 tar to a no-clobber remote
   staging file, authenticate its byte length and SHA-256, then extract it to a
   fresh no-clobber Attempt012 package directory;
4. authenticate the extracted package and run its packaged shell-initializer
   verifier/regression against both the preserved failing Attempt011 v8
   qualifier and the repaired Attempt012 qualifier;
5. repeat all custody/identity/time/process gates immediately before the sole
   qualifier call; and
6. reauthenticate the preserved Attempt011 package and its six downstream
   absences after success.

The PowerShell controller must retain the frozen v4 full-stdin write contract,
one ``Process.Start`` in Launch only, one SSH connection, and no probe, retry,
fallback, cleanup, or second connection.
"""

from __future__ import annotations

import argparse
import hashlib
import io
import os
import stat
import tarfile
from pathlib import Path


ROOT = Path(__file__).resolve().parent

SOURCE_GENERATOR = ROOT / "build-q7-attempt011-g14-transport-local-v5.py"
SOURCE_TEMPLATE = ROOT / "q7-attempt011-g14-one-connection-driver-v4.template.sh"
SOURCE_CONTROLLER = ROOT / "q7-attempt011-g14-materialize-launch-v4.ps1"
SOURCE_MATERIALIZED = ROOT / "q7-attempt011-g14-one-connection-driver-v4.materialized-v4.sh"
SOURCE_HARNESS = ROOT / "q7-attempt011-g14-one-connection-transport-v4.local-harness.ps1"
SOURCE_ATTEMPT011_TAR = ROOT / "wafer-qeq-m4-q7-package-dcddfd803a2a-attempt-011-v5.tar"
KNOWN_HOSTS = ROOT / "q7-attempt011-known-hosts-v1"

SOURCE_IDENTITIES = {
    SOURCE_GENERATOR: (
        155_375,
        "eb26d88d0f9e68de3416a7c651f00b71d1d7f64c03071b3912da700642b3e604",
    ),
    SOURCE_TEMPLATE: (
        165_917,
        "5b37278a986b312124be0f9f78839c26604ec9142d3cf2316aa990baf0969044",
    ),
    SOURCE_CONTROLLER: (
        98_946,
        "47a7d65165534a8d142d80a604d446e30af959d3459c9d1a77805c4a0c1769e8",
    ),
    SOURCE_MATERIALIZED: (
        6_017_227,
        "88d715115c014ed339fba8c99f13c5b39f8c1f3c3388566de8428a8364cb2fd4",
    ),
    SOURCE_HARNESS: (
        33_957,
        "c1c89d5ed49ef06d0675a4dc18a3b9cc22f396c4cfc7b8936183712fa5f8a352",
    ),
    SOURCE_ATTEMPT011_TAR: (
        4_331_520,
        "0ded8bd71a9ed93e6b404c7c347556fe2bcc7e651a5465baacbe9d19bde19a14",
    ),
    KNOWN_HOSTS: (
        94,
        "1b2480ab098d73b3d8c5729ca57f67d1fdc0c0e91cc16549be97b33661b77df2",
    ),
}

PUBLIC_IPV4 = "13.60.31.131"
PRIVATE_IPV4 = "172.31.47.234"
REMOTE_HOSTNAME = "ip-172-31-47-234"
KNOWN_HOSTS_LINE = (
    "13.60.31.131 ssh-ed25519 "
    "AAAAC3NzaC1lZDI1NTE5AAAAIJ5bcSVyYxaHP6WHqCk8mph+QzwZPh+N1j5HBSYHIzk5\n"
)
PEM_PATH = Path(r"C:\Users\eyupa\Desktop\crbrs.pem")
PEM_BYTES = 1_674
PEM_SHA256 = "721239576fc543a7053ac5e227571a7a428ab59011b7658a4e8cec817456b3c3"

ATTEMPT011_PACKAGE = (
    "/home/ubuntu/wafer-qeq-m4-q7-package-dcddfd803a2a-attempt-011"
)
ATTEMPT011_QUALIFIER = (
    ATTEMPT011_PACKAGE + "/m4-run002-q7-qualify-dcddfd803a2a-attempt-011-v8.sh"
)

# Sorted inventory and exact bytes are the authoritative expected remote
# Attempt011 package.  Every member must be mode 0400, owned by ubuntu:ubuntu,
# regular/non-symlink, canonical, and have link count one.  The package
# directory itself must be canonical mode 0700 and owned by ubuntu:ubuntu.
ATTEMPT011_PACKAGE_MEMBERS = (
    (
        "m4-run002-q7-build-dcddfd803a2a-v7.py",
        117_525,
        "82519565f0c11557bd22d6e6782fc1a1e869bca163d0a04087307068780b5480",
    ),
    (
        "m4-run002-q7-qualify-dcddfd803a2a-attempt-011-v8.sh",
        205_826,
        "6bec9833bc603c7f7d22a66bb73bd6e9a7ea7c62dadce176ca01edce761b186d",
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
        "wafer-qeq-m4-g14-dcddfd803a2a.bundle",
        3_698_059,
        "8fdda32a892dfd06c0f888cc1b852b6cd8506949d509f073d31c2623c21aabf3",
    ),
)

ATTEMPT011_TAR_MEMBER_ORDER = (
    "m4-run002-q7-qualify-dcddfd803a2a-attempt-011-v8.sh",
    "m4-run002-q7-build-dcddfd803a2a-v7.py",
    "m4_run002_q4_attempt002_mount_probe_failure_closure_v1.json",
    "verify_m4_run002_q4_attempt002_mount_probe_failure_closure_v2.py",
    "m4_run002_q4_attempt003_attempt002_replay_failure_closure_v1.json",
    "verify_m4_run002_q4_attempt003_attempt002_replay_failure_closure.py",
    "m4_run002_q4_attempt004_contained_home_mount_failure_closure_v1.json",
    "verify_m4_run002_q4_attempt004_contained_home_mount_failure_closure.py",
    "m4_run002_q4_attempt005_run001_replay_failure_closure_v1.json",
    "verify_m4_run002_q4_attempt005_run001_replay_failure_closure.py",
    "m4_run002_q4_attempt006_container_machine_id_failure_closure_v1.json",
    "verify_m4_run002_q4_attempt006_container_machine_id_failure_closure.py",
    "m4_run002_q7_attempt008_prior_attempt007_scratch_inventory_failure_closure_v1.json",
    "verify_m4_run002_q7_attempt008_prior_attempt007_scratch_inventory_failure_closure.py",
    "m4_run002_q7_attempt009_prior_attempt007_post_builder_record_canonicalization_failure_closure_v1.json",
    "verify_m4_run002_q7_attempt009_prior_attempt007_post_builder_record_canonicalization_failure_closure.py",
    "wafer-qeq-m4-g14-dcddfd803a2a.bundle",
)

# Exact shell hashing order.  The package is intentionally not here: it must
# exist and pass ATTEMPT011_PACKAGE_MEMBERS.  These are the six paths proven
# absent at the Attempt011 shell-initialization failure boundary.
ATTEMPT011_DOWNSTREAM_ABSENCE_SHELL_ORDER = (
    (
        "attempt011_root",
        "/home/ubuntu/wafer-qeq-m4-g14-dcddfd803a2a-q7-attempt-011",
    ),
    (
        "attempt011_evidence",
        "/home/ubuntu/wafer-qeq-m4-g14-dcddfd803a2a-q7-attempt-011/results/"
        "m4-run002-q7-preactivation-dcddfd803a2a-attempt-011",
    ),
    (
        "attempt011_scratch",
        "/home/ubuntu/wafer-qeq-m4-g14-dcddfd803a2a-q7-attempt-011-scratch",
    ),
    (
        "attempt011_control",
        "/home/ubuntu/waferqeq-q7-unbound-control-dcddfd803a2a-attempt-011.txt",
    ),
    (
        "attempt011_q7",
        "/home/ubuntu/wafer-qeq-m4-g14-dcddfd803a2a-q7-attempt-011/"
        "provenance/qualifications/m4_sparse_multicast_run002_preactivation_v7.json",
    ),
    (
        "attempt011_run002_results",
        "/home/ubuntu/wafer-qeq-m4-g14-dcddfd803a2a-q7-attempt-011/"
        "results/m4-v2-run-002",
    ),
)
ATTEMPT011_DOWNSTREAM_ABSENCE_SHA256 = (
    "f498fb5f02844210d23a34e0743ff4e2f52823951247152ee681564f82fc1b54"
)

# These values intentionally keep final transport publication blocked.  Fill
# them only after the final Attempt012 core/package is independently approved.
ATTEMPT012_CORE = {
    "qualifier_name": None,
    "qualifier_bytes": None,
    "qualifier_sha256": None,
    "builder_name": None,
    "builder_bytes": None,
    "builder_sha256": None,
    "package_tar_name": None,
    "package_tar_bytes": None,
    "package_tar_sha256": None,
    "package_member_count": None,
    "shell_initialization_verifier_name": None,
    "shell_initialization_verifier_bytes": None,
    "shell_initialization_verifier_sha256": None,
    "final_core_audit_approved": False,
}


def fail(message: str) -> None:
    raise SystemExit(f"ATTEMPT012_G14_TRANSPORT_SCAFFOLD_ERROR: {message}")


def sha256(payload: bytes) -> str:
    return hashlib.sha256(payload).hexdigest()


def read_authenticated(path: Path, size: int, digest: str) -> bytes:
    try:
        before = path.lstat()
        payload = path.read_bytes()
        after = path.lstat()
    except OSError as exc:
        fail(f"could not read {path.name}: {exc}")
    identity_before = (
        before.st_dev,
        before.st_ino,
        before.st_mode,
        before.st_nlink,
        before.st_size,
        before.st_mtime_ns,
    )
    identity_after = (
        after.st_dev,
        after.st_ino,
        after.st_mode,
        after.st_nlink,
        after.st_size,
        after.st_mtime_ns,
    )
    if (
        identity_before != identity_after
        or stat.S_ISLNK(before.st_mode)
        or not stat.S_ISREG(before.st_mode)
        or before.st_nlink != 1
        or len(payload) != size
        or sha256(payload) != digest
    ):
        fail(f"authenticated identity differs: {path.name}")
    return payload


def audit_attempt011_tar(payload: bytes) -> None:
    expected = {name: (size, digest) for name, size, digest in ATTEMPT011_PACKAGE_MEMBERS}
    if len(expected) != 17 or len(ATTEMPT011_PACKAGE_MEMBERS) != 17:
        fail("Attempt011 package member contract does not contain exactly 17 unique names")
    if len(ATTEMPT011_TAR_MEMBER_ORDER) != 17 or set(ATTEMPT011_TAR_MEMBER_ORDER) != set(expected):
        fail("Attempt011 exact tar order contract differs from its member set")
    try:
        with tarfile.open(fileobj=io.BytesIO(payload), mode="r:") as archive:
            members = archive.getmembers()
            if (
                len(members) != 17
                or tuple(member.name for member in members) != ATTEMPT011_TAR_MEMBER_ORDER
            ):
                fail("Attempt011 tar ordered inventory differs")
            for member in members:
                if (
                    not member.isfile()
                    or member.name.startswith("/")
                    or ".." in Path(member.name).parts
                    or member.linkname
                    or member.mode != 0o400
                    or member.uid != 0
                    or member.gid != 0
                ):
                    fail(f"Attempt011 tar metadata differs: {member.name}")
                extracted = archive.extractfile(member)
                if extracted is None:
                    fail(f"Attempt011 tar member is unreadable: {member.name}")
                member_payload = extracted.read()
                size, digest = expected[member.name]
                if len(member_payload) != size or sha256(member_payload) != digest:
                    fail(f"Attempt011 tar member identity differs: {member.name}")
    except (OSError, tarfile.TarError) as exc:
        fail(f"could not audit Attempt011 tar: {exc}")


def audit_absence_digest() -> None:
    roles = [role for role, _ in ATTEMPT011_DOWNSTREAM_ABSENCE_SHELL_ORDER]
    paths = [path for _, path in ATTEMPT011_DOWNSTREAM_ABSENCE_SHELL_ORDER]
    if len(roles) != 6 or len(set(roles)) != 6 or len(set(paths)) != 6:
        fail("Attempt011 downstream absence contract does not contain six unique roles/paths")
    payload = "".join(f"absent|true|{path}\n" for path in paths).encode("ascii")
    if sha256(payload) != ATTEMPT011_DOWNSTREAM_ABSENCE_SHA256:
        fail("Attempt011 downstream absence shell-order digest differs")


def audit_source_contracts(authenticated: dict[Path, bytes]) -> None:
    if authenticated[KNOWN_HOSTS] != KNOWN_HOSTS_LINE.encode("ascii"):
        fail("known-hosts is not the exact pinned single-line ED25519 key")
    if PUBLIC_IPV4 != KNOWN_HOSTS_LINE.split(" ", 1)[0]:
        fail("public endpoint and known-host key alias differ")
    if "ip-" + PRIVATE_IPV4.replace(".", "-") != REMOTE_HOSTNAME:
        fail("private IPv4 and hostname contract differ")

    template = authenticated[SOURCE_TEMPLATE].decode("utf-8")
    controller = authenticated[SOURCE_CONTROLLER].decode("utf-8")
    materialized = authenticated[SOURCE_MATERIALIZED].decode("utf-8")
    harness = authenticated[SOURCE_HARNESS].decode("utf-8")
    for label, text in (
        ("template", template),
        ("controller", controller),
        ("materialized", materialized),
        ("harness", harness),
    ):
        if "\x00" in text or "\r" in text or not text.endswith("\n"):
            fail(f"frozen {label} is not strict LF-only UTF-8 text")

    marker = "__Q7_G14_ATTEMPT011_PACKAGE_TAR_PAYLOAD__"
    if template.count(marker) != 1 or marker in materialized:
        fail("frozen template/materialized payload marker contract differs")
    if controller.count("Invoke-SingleSsh $expectedMaterializedBytes") != 1:
        fail("frozen controller sole-SSH call contract differs")
    if controller.count("while ($confirmedBytes -lt $InputBytes.LongLength)") != 1:
        fail("frozen controller full-stdin loop contract differs")
    if template.count('/usr/bin/bash --noprofile --norc "${QUALIFIER}" "${BUILDER}"') != 1:
        fail("frozen template sole qualifier call contract differs")
    for forbidden in ("ssh-keyscan", "StrictHostKeyChecking=no", "ConnectionAttempts=2"):
        # The static harness names these tokens only to assert their absence
        # from executable artifacts; that review text is not execution surface.
        if forbidden in controller:
            fail(f"frozen local transport contains forbidden surface: {forbidden}")


def require_final_core() -> None:
    missing = [key for key, value in ATTEMPT012_CORE.items() if value is None]
    if missing or ATTEMPT012_CORE["final_core_audit_approved"] is not True:
        fail(
            "final Attempt012 core is not frozen; renderer publication remains blocked"
            + (": " + ", ".join(missing) if missing else "")
        )


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--emit",
        action="store_true",
        help="deliberately blocked in this v0 scaffold",
    )
    args = parser.parse_args()

    authenticated = {
        path: read_authenticated(path, size, digest)
        for path, (size, digest) in SOURCE_IDENTITIES.items()
    }
    audit_attempt011_tar(authenticated[SOURCE_ATTEMPT011_TAR])
    audit_absence_digest()
    audit_source_contracts(authenticated)
    print(
        "ATTEMPT012_G14_TRANSPORT_SCAFFOLD_PASS "
        "network_used=false process_started=false outputs_emitted=false "
        "attempt011_package_members=17 attempt011_downstream_absences=6 "
        f"attempt011_downstream_absence_sha256={ATTEMPT011_DOWNSTREAM_ABSENCE_SHA256}"
    )
    if args.emit:
        require_final_core()
        fail("v0 scaffold has no renderer; replace it with the audited final generator")


if __name__ == "__main__":
    main()
